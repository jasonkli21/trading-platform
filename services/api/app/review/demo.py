"""Explicitly advance the separate synthetic review clock. Never rewind an existing scenario."""

from decimal import Decimal as D

from ..core import DB, clean
from ..demo import MAIN, seed, stamp
from ..paper import jobs as paper_jobs
from ..paper import journal
from ..paper.demo import seed as paper_seed
from ..paper.inputs import Review
from ..paper.journal import require
from ..storage import store
from . import activity, investigation, jobs, sandbox, screen
from .examples import example, lab
from .history import append, confirm, head, now


def advance(engine, t):
    confirm(engine)
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        journal.local_only(db)
        db.run("update workspace set review_time=greatest(review_time,:t)", t=stamp(t))


def start(engine, s):
    with engine.connect() as c:
        db = DB(c)
        state = db.check(s)
        if head(db, "coverage", "suppliers"):
            return
        require(
            not state["simulated"]
            and not db.one(
                "select id from version union select id from trial union select id from draft"
            ),
            "Use a fresh fictional demo database",
        )
    seed(engine, s, "setup")
    advance(engine, "08-04T02:00")
    with engine.begin() as c:
        db = DB(c)
        q = db.one("select * from version where kind='question'")
        w = db.one("select * from version where kind='watchlist'")
        require(w["spec"]["issuer"]["cik"] == MAIN[4:], "Unknown fixture")
        append(db, "coverage", "suppliers", investigation.specification(q, w))
        append(db, "universe", "liquid", screen.universe())
        for name, claim, due in (
            ("demand", "Revenue remains below last year after the amendment", "08-05T15:00"),
            ("update", "North Foundry reports by next review", "08-14T16:00"),
        ):
            append(
                db,
                "prediction",
                name,
                dict(
                    claim=claim,
                    prediction=True,
                    due=stamp(due),
                    resolver="Independent filing check",
                    criterion="Latest verified quarter below prior"
                    if name == "demand"
                    else "Eligible filing by cutoff",
                ),
            )


def ingest(engine, kind):
    with engine.connect() as c:
        body = activity.preview(DB(c), *activity.parse(example(kind)))
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        draft = activity.stage(db, body)
        activity.commit(db, draft["name"], body["prior"])


def match_all(engine):
    with engine.connect() as c:
        b = head(DB(c), "book", "Lab")["body"]
    for r in b["active"]:
        if not r["suggestions"] or r["event"] in b["links"]:
            continue
        with engine.connect() as c:
            db = DB(c)
            rev = head(db, "book", "Lab")["rev"]
            after = activity.allocate(db, "Lab", r["event"], "Lab-10", rev)
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            activity.save_links(db, "Lab", rev, after)


def practice(engine, s):
    storage = store(s)

    def drain():
        paper_jobs.sweep(engine)
        while paper_jobs.once(engine, storage):
            pass

    paper_seed(engine, storage, None)
    drain()
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        card = db.one("select * from proposal order by at desc")
        if (
            not journal.journal(db, card["id"])
            and journal.state(db, card, journal.now(db))["status"] == "action"
        ):
            # The initial forward manifest already owns the previous instant.
            # Use the same strict ordering as the M2 HTTP review command.
            db.run("update workspace set paper_time=paper_time+interval '1 microsecond'")
            journal.decide(
                db,
                journal.now(db),
                card["id"],
                1,
                Review(choice="resize", target_weight=D(".12"), reason="Synthetic review"),
            )
    drain()
    paper_seed(engine, storage, "close")
    drain()
    with engine.connect() as c:
        db = DB(c)
        run = db.one("select * from paper_run where forward order by at desc")
        event = journal.journal(db, card["id"])
        decision = event[-1] if event else {}
        invalid = journal.invalidated(db, card, journal.now(db))
    paper_jobs.verify_run(engine, storage, run["id"])
    output = paper_jobs.read_result(engine, storage, run["id"])
    paths = output["paths"]
    paths["selected"] = paths.pop("discretionary")
    plan = decision.get("body", {}).get("plan") or card["body"]["plan"]
    spec = dict(
        portfolio="Practice",
        assets=["WORLD", "CHIPS", "CASHX"],
        complete=True,
        opening=dict(cash="0", total="50000", positions=dict(WORLD="400", CHIPS="100", CASHX="0")),
        control=dict(
            cash="3920",
            quantity=["400", "60", "0"],
            flow="0",
            nav="49800",
            unsettled="0",
            receivable="0",
        ),
        actions=[],
        choice=decision.get("choice", "silence"),
        run=run["id"],
        paths=paths,
        invalidated=[str(card["id"])] if invalid else [],
        silent=decision.get("choice") in (None, "defer"),
        proposals=[
            dict(
                id=str(card["id"]),
                asset=leg["asset"],
                side="sell" if D(leg["units"]) < 0 else "buy",
                quantity=abs(D(leg["units"])),
                ready=card["at"],
                expires=card["expires"],
            )
            for leg in plan["legs"]
            if D(leg["units"])
        ],
        bars=[
            dict(
                day="2026-10-30", open=["100", "101", "100"], close=["100", "100", "100"], flow="0"
            ),
            dict(day="2026-11-02", open=["100", "99", "100"], close=["100", "98", "100"], flow="0"),
        ],
    )
    with engine.begin() as c:
        if not head(DB(c), "book", "Practice"):
            activity.initialize(DB(c), clean(spec))


STEPS = [
    "original",
    "amended",
    "missing",
    "unmatched",
    "reconciled",
    "weekly",
    "correction",
    "restored",
    "catchup",
]


def demo(engine, s, step=None):
    require(s.mode in ("test", "demo") and not s.hosted, "Isolated demo only")
    step = step or "weekly"
    require(step in STEPS, "Choose " + " ".join(STEPS))
    start(engine, s)
    for stage in STEPS[: STEPS.index(step) + 1]:
        with engine.connect() as c:
            db = DB(c)
            db.check(s)
            if head(db, "milestone", stage):
                continue
        if stage == "original":
            seed(engine, s, "verified")
            advance(engine, "08-04T20:09")
            with engine.begin() as c:
                append(DB(c), "tape", "2026-08-04", screen.sample("2026-08-04"), once=True)
        elif stage == "amended":
            seed(engine, s, "corrected")
            advance(engine, "08-05T15:01")
            with engine.begin() as c:
                db = DB(c)
                # Independent label from cited amounts, without consulting the investigation output.
                main = investigation.compare(db, MAIN, now(db), 120)
                require(main["state"] == "verified", "Label lacks verified evidence")
                values = [
                    db.one("select data->>'value' value from evidence where id=:i", i=i)["value"]
                    for i in main["ids"]
                ]
                append(
                    db,
                    "label",
                    "demand",
                    dict(
                        value=D(values[0]) < D(values[1]),
                        source="Independent filing check",
                        ids=main["ids"],
                    ),
                    once=True,
                )
        elif stage == "missing":
            seed(engine, s, "quiet")
            advance(engine, "08-07T22:00")
            with engine.begin() as c:
                db = DB(c)
                for day in ["05", "06", "07"]:
                    name = "2026-08-" + day
                    append(db, "tape", name, screen.sample(name), once=True)
                if not head(db, "book", "Lab"):
                    activity.initialize(db, lab())
            ingest(engine, "missing")
        elif stage == "unmatched":
            ingest(engine, "complete")
        elif stage == "reconciled":
            match_all(engine)
        elif stage == "weekly":
            sandbox.run(engine, sandbox.RUNNER, True, sandbox.Exchange())
            advance(engine, "08-08T16:00")
        elif stage in ("correction", "restored"):
            advance(engine, "08-10T17:00" if stage == "correction" else "08-10T18:00")
            ingest(engine, "correction" if stage == "correction" else "restore")
            match_all(engine)
        else:
            require(s.env.get("PAPER") != "off", "Paper work paused")
            advance(engine, "11-02T22:01")
            practice(engine, s)
            advance(engine, "11-07T19:00")
        jobs.tick(engine, s.env.get("REPORTS") != "off")
        with engine.begin() as c:
            db = DB(c)
            require(
                not db.one(
                    "select key from work where kind in ('investigate','screen','weekly') and state in ('failed','ready') and reason is not null"
                ),
                "Review work incomplete",
            )
            append(db, "milestone", stage, {}, once=True)
    jobs.tick(engine, s.env.get("REPORTS") != "off")
