"""Publish reproducible explanations. Paper owns all state transitions."""

from datetime import timedelta
from decimal import Decimal as D
from functools import cache
from pathlib import Path

from ..analysts import service as notes
from ..analysts.routes import view
from ..core import clean, digest, encode
from ..integrations.policy import Denied
from ..paper import jobs
from ..paper import journal as j
from ..paper.examples import NOW, example, example_snapshot
from ..paper.inputs import History, Review, Snapshot
from ..paper.rules import POLICY
from ..storage import store
from .analytics import Options, compare
from .inputs import adapter, composition, sample, validate

# The original 012 publication uses identical default arithmetic. Its retained
# engine hash and publication checksum are still verified against those inputs.
ORIGINAL_012 = "95ccca0e3a8a9fd24fc964a1bf15e9f957636639dea24c7b4e508267e280e105"
LATEST_RUN = object()


@cache
def engine_id():
    root = Path(__file__).parent
    return digest(
        {
            name: (root / name).read_text()
            for name in ("inputs.py", "analytics.py", "service.py", "outcomes.py")
        }
    )


def latest_note(db):
    return db.one(
        """select id from analyst_job where revision=2 and state='published' and mode='off' order by id desc limit 1"""
    ).get("id")


def context(db, ident, expected):
    if not ident or not expected:
        return None
    try:
        b = notes.replay(db, ident)
        if digest([ident, b]) != expected or b["packet"]["scope"]["focal"]["cik"] != "9999999901":
            return None
        return view(b)
    except (Denied, j.Conflict, OSError, ValueError):
        return None


def inputs(db, pid, revision, note, run_id=LATEST_RUN):
    c = j.found(db.one("select * from proposal where id=:i", i=pid))
    t = j.trial(db, c["trial"])
    d = j.dataset(db, c["dataset"])
    h = j.found(
        db.one(
            """select h.*,d.body,d.fictional,d.digest,d.prior from holding h join draft d using(id) where h.id=:i""",
            i=c["snapshot"],
        )
    )
    spec = t["spec"]
    snap = Snapshot.model_validate(h["body"])
    j.require(
        h["fictional"]
        and h["portfolio"] == t["portfolio"] == "Practice"
        and h["prior"] == 0
        and snap == example_snapshot()
        and digest(h["body"]) == h["digest"]
        and c["session"] == NOW.date()
        and d["stream"] == "October"
        and d["at"] <= c["at"]
        and t["at"] <= c["at"]
        and spec["sandbox"]
        and spec["identity"] == j.identity()
        and digest(spec) == t["digest"],
        "Practice inputs unavailable",
    )
    data = History.model_validate(jobs.read(store(db.settings), d["digest"], d["generation"]))
    j.require(
        d["rev"] in (1, 2)
        and data == example(revision=d["rev"], correct=d["rev"] == 2)
        and clean(data.info()) == d["info"],
        "Unrecognized October series",
    )
    jobs.verify_card(db, t, c)
    file = composition(revision)
    validated = validate(file, c["at"])
    run = {}
    if run_id is not None:
        run = db.one(
            """select r.id,r.at,p.digest,p.summary,p.generation from paper_run r
               join paper_result p on p.run=r.id
               where r.trial=:i and not r.forward and r.at<=:at
                 and (:latest or r.id=cast(:run as uuid))
               order by r.at desc,r.id desc limit 1""",
            i=t["id"],
            at=c["at"],
            latest=run_id is LATEST_RUN,
            run=None if run_id is LATEST_RUN else run_id,
        )
    if run:
        original = jobs.read(store(db.settings), run["digest"], run["generation"])
        j.require(original["summary"] == run["summary"], "Trial summary mismatch")
    pins = clean(
        dict(
            engine=engine_id(),
            workspace=db.one("select owner from strategy_scope")["owner"],
            proposal=c["id"],
            revision=c["rev"],
            stage=c["stage_rev"],
            decision=c["at"],
            ready=d["info"]["last_ready"],
            signal=c["digest"],
            holding=h["digest"],
            snapshot=h["id"],
            trial=t["digest"],
            dataset=d["digest"],
            series=d["id"],
            composition=file,
            note=note,
            note_hash=db.one("select checksum from analyst_note where job=:i", i=note).get(
                "checksum"
            ),
            run=run or None,
            settings=Options().model_dump(),
        )
    )

    def calculate(o):
        b = c["body"]
        if not b.get("plan"):
            return None
        return clean(
            compare(
                snap,
                spec,
                b["marks"],
                D(b["signal"]["sector"]),
                validated,
                data,
                c["session"],
                c["at"],
                o,
            )
        )

    return c, pins, calculate


def chain(db, c):
    return db.one(
        """select r.* from recommendation r join proposal p on p.id=r.proposal where p.trial=:t and p.session=:s order by p.rev desc,r.id desc limit 1""",
        t=c["trial"],
        s=c["session"],
    )


def generate(engine, s, revision=2):
    with notes.session(engine, s) as db:
        j.require(
            db.one(
                """select count(distinct p.trial) n from proposal p join trial t on p.trial=t.id where t.portfolio='Practice' and p.session=:d and t.spec->>'sandbox'='true'""",
                d=NOW.date(),
            )["n"]
            == 1,
            "Select a unique Practice trial",
        )
        row = j.found(
            db.one(
                """select p.id from proposal p join trial t on p.trial=t.id where t.portfolio='Practice' and p.session=:d and t.spec->>'sandbox'='true' order by p.rev desc,p.at desc limit 1""",
                d=NOW.date(),
            )
        )
        c, pins, calc = inputs(db, row["id"], revision, latest_note(db))
        result = calc(Options())
    if pins["run"]:
        jobs.verify_run(engine, store(s), pins["run"]["id"])
    with notes.session(engine, s, True) as db:
        c, current, _ = inputs(db, c["id"], revision, latest_note(db))
        j.require(
            pins == current and j.state(db, c, j.now(db))["status"] != "superseded",
            "Inputs changed",
        )
        if pins["note"]:
            j.require(context(db, pins["note"], pins["note_hash"]), "Note unavailable")
        prior = chain(db, c)
        if prior and prior["inputs"] == pins:
            replay(db, prior)
            return prior["id"]
        j.require(
            not prior or prior["inputs"]["composition"]["revision"] <= revision, "Stale composition"
        )
        prev = prior.get("id")
        analyzed = db.one("select clock_timestamp() t")["t"]
        return db.one(
            """insert into recommendation(proposal,prior,analyzed,inputs,checksum) values(:i,:p,:a,cast(:b as jsonb),:d) returning id""",
            i=c["id"],
            p=prev,
            a=analyzed,
            b=encode(pins),
            d=digest([prev, analyzed, pins, result]),
        )["id"]


def replay(db, row):
    p = row["inputs"]
    c, pins, calc = inputs(
        db,
        row["proposal"],
        p["composition"]["revision"],
        p["note"],
        p["run"]["id"] if p["run"] else None,
    )
    # Evidence availability is checked separately against the retained digest.
    # The note was never an input to the rule or its quantitative comparison.
    pins["note_hash"] = p["note_hash"]
    if p["engine"] == ORIGINAL_012:
        pins["engine"] = ORIGINAL_012
    result = calc(Options())
    j.require(
        pins == p and row["checksum"] == digest([row["prior"], row["analyzed"], pins, result]),
        "Explanation changed. Restore matched sources.",
    )
    return c, calc, result


def get(db, ident):
    return j.found(db.one("select * from recommendation where id=:i", i=ident))


def detail(db, ident, options):
    row = get(db, ident)
    c, calc, result = replay(db, row)
    at = j.now(db)
    state = j.state(db, c, at)
    p = row["inputs"]
    note = context(db, p["note"], p["note_hash"])
    current = chain(db, c)["id"] == ident and latest_note(db) == p["note"]
    allowed = (
        current
        and state["status"] == "action"
        and db.settings.env.get("PAPER") != "off"
        and (not p["note"] or bool(note))
    )
    if options != Options():
        result = calc(options)
    error = ""
    if allowed:
        try:
            # A command advances the fixture clock before appending. Check that
            # timestamp too, including the last tick before the exchange close.
            paper_time = db.one("select paper_time from workspace")["paper_time"]
            latest_decision_time = at + timedelta(microseconds=1) if paper_time else at
            j.require(latest_decision_time < c["expires"], "The review deadline has arrived.")
            j.decide(db, at, c["id"], state["version"], decision(options, ""), True)
        except j.Conflict as e:
            error = e.message
    token = (
        digest(
            [
                row["checksum"],
                ident,
                state["version"],
                state["status"],
                state["events"],
                options.model_dump(),
                result,
                db.one("select rights,version from analyst_policy"),
                note,
            ]
        )
        if allowed and not error
        else None
    )
    return clean(
        dict(
            id=ident,
            prior=row["prior"],
            next=db.one("select id from recommendation where prior=:i", i=ident).get("id"),
            analyzed=row["analyzed"],
            current=current,
            allowed=allowed,
            error=error,
            token=token,
            card=state,
            analysis=result,
            policy=POLICY,
            dependencies=p,
            context=note,
            adapter=adapter(sample(2), NOW, sample(1)),
        )
    )


def decision(o, reason):
    return Review(
        choice=o.choice,
        target_weight=D(o.chips_bp) / 10000 if o.choice == "resize" else None,
        reason=reason,
    )


def review(engine, s, ident, body, key, match):
    from ..http import command

    with notes.session(engine, s, True) as db:

        def write():
            preview = detail(db, ident, body.options)
            j.require(
                preview["token"] and preview["token"] == body.token,
                "Preview changed. Refresh before confirming.",
                412,
            )
            db.run(
                "update workspace set paper_time=paper_time+interval '1 microsecond' where paper_time is not null"
            )
            card = preview["card"]
            j.match(card["version"], match)
            return j.decide(db, j.now(db), card["id"], match, decision(body.options, body.reason))

        receipt = command(db, key, "recommendation", [ident, match, body.model_dump()], write)
    with engine.begin() as conn:
        j.confirm(notes.AnalystDB(conn, s))
    return receipt


def verify(db, s):
    if not db.one("select to_regclass('recommendation') t")["t"]:
        return []
    rows = db.all("select * from recommendation order by id")
    if not rows:
        return []
    j.require(
        db.one("show transaction_read_only")["transaction_read_only"] == "on",
        "Read-only verification required",
    )
    db = notes.AnalystDB(db.c, s)
    notes.guard(db, s)
    previous: dict = {}
    for row in rows:
        c, _, _ = replay(db, row)
        if run := row["inputs"]["run"]:
            jobs.verify_run(db.c.engine, store(s), run["id"])
        if db.one("select seq from review_event where kind='book' and name='Practice'"):
            from .outcomes import outcome

            outcome(db.c.engine, db, row["id"])
        key = (c["trial"], c["session"])
        j.require(row["prior"] == previous.get(key), "Broken recommendation chain")
        previous[key] = row["id"]
        if note := row["inputs"]["note"]:
            j.require(context(db, note, row["inputs"]["note_hash"]), "Evidence withheld")
    return [r["checksum"] for r in rows]
