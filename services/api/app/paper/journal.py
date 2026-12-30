"""Serialized append-only owner commands. File IO and simulations live outside this module."""

from datetime import datetime
from functools import cache
from pathlib import Path
from uuid import uuid4

from ..config import enqueue
from ..core import CALENDAR, DB, EAST, clean, digest, encode, market, month_end, next_session
from .inputs import Review, Snapshot, Transition, Trial
from .rules import POLICY, evaluate, hydrate


class Conflict(Exception):
    def __init__(self, message, status=409):
        self.message = message
        self.status = status


def require(condition, message, status=409):
    if not condition:
        raise Conflict(message, status)


def found(row):
    require(row, "Resource unavailable", 404)
    return row


def match(actual, expected):
    require(
        str(actual) == str(expected).strip('"'), "Changed elsewhere. Refresh and review again.", 412
    )


def local_only(db: DB):
    require(db.one("select mode from workspace").get("mode") in ("test", "demo"), "Local only")


def now(db: DB):
    return db.one("select coalesce(paper_time,clock_timestamp()) t from workspace")["t"]


def confirm(db: DB):
    local_only(db)
    # Separate transaction only. Never use a supplied snapshot date as knowledge time.
    db.run("""update paper_visibility set confirmed=greatest(written,
       coalesce((select paper_time from workspace),clock_timestamp())) where confirmed is null""")


def known(db, row, at):
    return bool(
        row
        and db.one(
            "select stamp from paper_visibility where stamp=:s and confirmed<=:t",
            s=row["stamp"],
            t=at,
        )
    )


@cache
def identity():
    root = Path(__file__).parent
    return dict(
        engine="paper-1",
        calendar=CALENDAR,
        seed="fixed",
        code=digest({p.name: p.read_text() for p in [*root.glob("*.py"), root.parent / "core.py"]}),
        dependencies=digest((root.parents[1] / "uv.lock").read_text()),
    )


def dataset(db, ident):
    return found(db.one("select * from dataset where id=:i", i=ident))


def latest(db, stream):
    return db.one("select * from dataset where stream=:s order by rev desc", s=stream)


def collect(db, at, prepared):
    local_only(db)
    info, key, generation = prepared
    prior = latest(db, info["stream"])
    if prior and prior["digest"] == key:
        return dict(id=prior["id"])
    require(info["revision"] == prior.get("rev", 0) + 1, "Supply the next sequential revision")
    if prior:
        old = prior["info"]
        require(
            all(
                info[k] == old[k]
                for k in ("universe", "source", "vintage", "basis", "lag_minutes", "start")
            )
            and info["end"] >= old["end"],
            "Keep the universe, basis, start and timing fixed. Extend coverage or fork.",
        )
    require(datetime.fromisoformat(info["last_ready"]) <= at, "Future or unpublished session", 422)
    return db.one(
        """insert into dataset(stream,rev,at,digest,generation,info)
          values(:s,:r,:t,:k,:g,cast(:b as jsonb)) returning id""",
        s=info["stream"],
        r=info["revision"],
        t=at,
        k=key,
        g=generation,
        b=encode(info),
    )


def head(db, portfolio):
    return db.one(
        """select h.*,d.body,d.fictional,d.digest,v.confirmed from holding h join draft d using(id)
        join paper_visibility v on v.stamp=h.stamp where h.portfolio=:p order by h.rev desc""",
        p=portfolio,
    )


def preview(db, at, body: Snapshot, fictional=False):
    local_only(db)
    prior = head(db, body.portfolio)
    require(body.as_of <= at, "Snapshot is in the future", 422)
    require(
        illustrative(body.portfolio) == fictional,
        "Practice names are reserved for generated portfolios",
        422,
    )
    require(
        not prior or list(body.universe) == prior["body"]["universe"],
        "Instrument mapping changed",
        422,
    )
    require(
        not prior or body.as_of >= Snapshot.model_validate(prior["body"]).as_of,
        "Older than current holdings",
    )
    require(
        not db.one(
            "select id from holding where portfolio=:p and source_rev=:r",
            p=body.portfolio,
            r=body.source_revision,
        ),
        "Source revision already confirmed",
    )
    payload = body.model_dump()
    return db.one(
        """insert into draft(portfolio,at,prior,fictional,body,digest)
      values(:p,:t,:r,:f,cast(:b as jsonb),:d) returning id""",
        p=body.portfolio,
        t=at,
        r=prior.get("rev", 0),
        f=fictional,
        b=encode(payload),
        d=digest(payload),
    )


def illustrative(name):
    return name.startswith("Practice")


def commit(db, at, ident, expected):
    local_only(db)
    draft = found(db.one("select * from draft where id=:i", i=ident))
    match(draft["prior"], expected)
    p = draft["portfolio"]
    match(head(db, p).get("rev", 0), expected)
    require(digest(draft["body"]) == draft["digest"], "Preview has changed")
    return db.one(
        """insert into holding(id,portfolio,rev,source_rev,at)
      values(:i,:p,:r,:s,:t) returning id""",
        i=ident,
        p=p,
        r=draft["prior"] + 1,
        s=draft["body"]["source_revision"],
        t=at,
    )


def stage(db, ident):
    return found(db.one("select * from stage where trial=:i order by rev desc", i=ident))


def trial(db, ident):
    return found(db.one("select * from trial where id=:i", i=ident))


def evidence_key(result):
    return result["run"], result["digest"], digest(result["summary"])


def transition(db, at, ident, expected, body: Transition, verified=frozenset()):
    local_only(db)
    t = trial(db, ident)
    prior = stage(db, ident)
    match(prior["rev"], expected)
    current = prior["name"]
    if body.stage not in ("suspended", "retired"):
        require(t["spec"]["identity"] == identity(), "Restore the pinned engine first")
    require(current != "retired", "Retirement is permanent")
    name = body.stage
    if name == "resume":
        require(current == "suspended", "Only suspended versions can resume")
        name = db.one(
            "select name from stage where trial=:i and name<>'suspended' order by rev desc", i=ident
        )["name"]
    elif name not in ("suspended", "retired"):
        require(
            (current, name) in (("exploratory", "shadow"), ("shadow", "paper")),
            "Connected and manual activation are on hold",
        )
        result = db.one(
            """select p.run,p.digest,p.summary from paper_run r join paper_result p on p.run=r.id
                         where r.trial=:i and not forward""",
            i=ident,
        )
        require(
            result
            and evidence_key(result) in verified
            and result["summary"]["verdict"] == "met"
            and t["spec"]["sample"] == "held-out"
            and t["spec"]["info"]["vintage"] in ("observed", "reconstructed")
            and t["portfolio"],
            "Require a reconciled qualifying held-out trial and fictional portfolio",
        )
        current_data = latest(db, t["spec"]["info"]["stream"])
        require(known(db, current_data, at) and known(db, prior, at), "Awaiting confirmed inputs")
        require(
            name == "paper" or current_data["id"] == t["dataset"],
            "Revalidate on the current dataset",
        )
        if name == "paper":
            shadow = db.one(
                """select p.run,p.digest,p.summary from paper_run r left join paper_result p on p.run=r.id
                where r.trial=:i and forward and r.dataset=:data
                  and (r.manifest->>'stage_rev')::int=:rev
                  order by r.at desc limit 1""",
                i=ident,
                data=current_data["id"],
                rev=prior["rev"],
            )
            require(
                shadow
                and shadow["run"]
                and evidence_key(shadow) in verified
                and shadow["summary"]["returns"] >= 20
                and shadow["summary"]["eligible"] > 0
                and not shadow["summary"]["blocked"]
                and shadow["summary"]["unchanged"]
                and not any(m["blocked"] for m in shadow["summary"]["metrics"].values()),
                "Review at least 20 shadow returns first",
            )
    require(name != current, "Already in this stage")
    db.run(
        """insert into stage(trial,rev,name,at,reason,evidence)
              values(:i,:r,:n,:t,:reason,:e)""",
        i=ident,
        r=prior["rev"] + 1,
        n=name,
        t=at,
        reason=body.reason,
        e=body.evidence,
    )
    return dict(id=ident)


def queue(db, at, t, data, forward, inputs):
    local_only(db)
    m = clean(dict(spec=t["spec"], data=data["digest"], forward=forward, **inputs))
    key = digest(m)
    if db.one("select id from paper_run where trial=:i and digest=:k", i=t["id"], k=key):
        return
    run = uuid4()
    job = "paper:" + str(run)
    # Operational leases use the database clock even when the demo clock is stopped.
    enqueue(db, "paper", job, db.one("select clock_timestamp() t")["t"], dict(run=run))
    db.run(
        """insert into paper_run(id,trial,dataset,forward,at,manifest,digest,job)
        values(:id,:i,:d,:f,:t,cast(:m as jsonb),:k,:j)""",
        id=run,
        i=t["id"],
        d=data["id"],
        f=forward,
        t=at,
        m=encode(m),
        k=key,
        j=job,
    )


def register(db, at, body: Trial):
    local_only(db)
    data = dataset(db, body.dataset)
    info = data["info"]
    require(known(db, data, at), "Dataset awaiting confirmation")
    require(
        info["start"] <= str(body.start) <= str(body.end) <= info["end"],
        "Dates outside coverage",
        422,
    )
    if body.parent:
        trial(db, body.parent)
    if body.sample == "held-out":
        require(
            not db.one(
                """select t.id from trial t join dataset d on d.id=t.dataset
                where (d.stream=:s or lower(d.info->'universe'->>1)=lower(:sector))
                  and (
                    ((t.spec->>'start')::date<=:end and (t.spec->>'end')::date>=:start)
                    or exists (
                        select 1 from proposal c where c.trial=t.id
                          and c.session between :start and :end
                          and c.body->>'status' in ('action', 'watch', 'hold')
                    )
                    or exists (
                        select 1 from paper_run r join paper_result p on p.run=r.id
                        where r.trial=t.id and r.forward
                          and (p.summary->>'start')::date<=:end
                          and (p.summary->>'end')::date>=:start
                    )
                  )""",
                s=data["stream"],
                sector=info["universe"][1],
                start=body.start,
                end=body.end,
            ),
            "This sample overlaps an earlier trial for this sector. Choose a new period or mark it exploratory.",
        )
    if body.portfolio:
        require(
            latest(db, data["stream"])["id"] == data["id"],
            "Use the newest revision for forward work",
        )
        h = head(db, body.portfolio)
        require(
            h and h["fictional"] and h["body"]["universe"] == info["universe"] and known(db, h, at),
            "Choose matching confirmed fictional holdings",
        )
    if body.sandbox:
        require(
            body.portfolio and info["vintage"] == "synthetic",
            "Sandbox requires synthetic data and generated holdings",
        )
    if info["vintage"] == "latest":
        require(body.sample == "exploratory", "Latest data is exploratory only")
    # A downloaded archive cannot establish historic observation times.
    require(
        info["vintage"] != "observed" or body.start == body.end,
        "Start observed tracking with one opening snapshot. Use reconstructed history for backtests.",
        422,
    )
    spec = clean(
        dict(
            body.model_dump(exclude={"parent", "dataset"}),
            policy=POLICY,
            identity=identity(),
            info={k: v for k, v in info.items() if k != "months"},
        )
    )
    t = db.one(
        """insert into trial(parent,dataset,portfolio,at,spec,digest)
        values(:p,:d,:h,:t,cast(:s as jsonb),:k) returning *""",
        p=body.parent,
        d=body.dataset,
        h=body.portfolio,
        t=at,
        s=encode(spec),
        k=digest(spec),
    )
    db.run(
        """insert into stage(trial,rev,name,at,reason,evidence) values(:i,1,:n,:t,:r,:e)""",
        i=t["id"],
        n="paper" if body.sandbox else "exploratory",
        t=at,
        r="Isolated practice" if body.sandbox else "Registered",
        e=data["digest"],
    )
    queue(db, at, t, data, False, dict(cards=[]))
    return dict(id=t["id"])


def dependencies(db, t):
    return stage(db, t["id"]), latest(db, t["spec"]["info"]["stream"]), head(db, t["portfolio"])


def active(db, t, at):
    st, data, h = dependencies(db, t)
    if st["name"] in ("suspended", "retired") or any(not known(db, r, at) for r in (st, data, h)):
        return None
    return st, data, h


def cards(db, ident):
    return db.all("select * from proposal where trial=:i order by session,rev", i=ident)


def journal(db, ident):
    return db.all(
        """select d.*,v.confirmed from decision d join paper_visibility v using(stamp)
                     where proposal=:i order by seq""",
        i=ident,
    )


def invalidated(db, c, at):
    # Recovery may happen after expiration. A correction seen before the
    # deadline still cancels outstanding simulated work even without a new card.
    return db.one(
        """select min(v.confirmed) as changed from paper_visibility v
       where confirmed<=:at and confirmed<:expiry and stamp in (
         select d.stamp from dataset d join dataset old on d.stream=old.stream
           where old.id=:d and d.rev>old.rev
         union all select h.stamp from holding h join holding old on old.portfolio=h.portfolio
           where old.id=:h and h.rev>old.rev
         union all select stamp from stage where trial=:i and rev>:r
       )""",
        at=at,
        expiry=c["expires"],
        d=c["dataset"],
        h=c["snapshot"],
        i=c["trial"],
        r=c["stage_rev"],
    )["changed"]


def freeze_card(db, c, at, replay=False):
    events = journal(db, c["id"])
    if replay:
        events = [e for e in events if e["confirmed"] and e["confirmed"] <= at]
    if any(not d["confirmed"] or d["confirmed"] > at for d in events):
        return None
    return dict(
        day=c["session"],
        at=c["at"],
        expires=c["expires"],
        body=c["body"],
        digest=c["digest"],
        source=dataset(db, c["dataset"])["digest"],
        rev=c["rev"],
        invalidated=invalidated(db, c, at),
        stage_rev=c["stage_rev"],
        snapshot=found(db.one("select digest from draft where id=:i", i=c["snapshot"]))["digest"],
        decisions=[{k: d[k] for k in ("choice", "at", "body", "confirmed")} for d in events],
    )


def schedule(db, at, t):
    local_only(db)
    if t["spec"]["identity"] != identity():
        return
    inputs = active(db, t, at)
    if not inputs:
        return
    st, data, h = inputs
    info = hydrate(data["info"])
    day = month_end(t["at"].astimezone(EAST).date())
    history = cards(db, t["id"])
    last = {c["session"]: c for c in history}
    # Do not reconstruct missed decisions from later receipts.
    while day.year * 100 + day.month <= 203510 and day.replace(day=1) <= at.astimezone(EAST).date():
        old = last.get(day)
        expires = market.close(next_session(day))
        if not old or (
            (old["body"]["status"] == "pending" and at >= market.close(day))
            or market.close(day) <= at < expires
            and (old["stage_rev"], old["dataset"], old["snapshot"])
            != (st["rev"], data["id"], h["id"])
        ):
            body = evaluate(
                info, Snapshot.model_validate(h["body"]), t["spec"], st["name"], day, at
            )
            card = db.one(
                """insert into proposal(trial,session,rev,stage_rev,dataset,snapshot,at,expires,body,digest)
              values(:i,:day,:r,:stage,:d,:h,:t,:e,cast(:b as jsonb),:k) returning *""",
                i=t["id"],
                day=day,
                r=old["rev"] + 1 if old else 1,
                stage=st["rev"],
                d=data["id"],
                h=h["id"],
                t=at,
                e=expires,
                b=encode(body),
                k=digest(body),
            )
            history.append(card)
        day = month_end(next_session(day))
    first_forward = db.one(
        "select min(rev) first from stage where trial=:i and name in ('shadow','paper')", i=t["id"]
    )["first"]
    if first_forward is None:
        return
    history = sorted(
        (
            c
            for c in history
            if c["body"]["status"] != "pending" and c["stage_rev"] >= first_forward
        ),
        key=lambda c: (c["session"], c["rev"]),
    )
    # Keep missed decisions in the record, but never mark today's holdings
    # back to a blocked, possibly months-old, first session.
    opening = next((c for c in history if c["body"]["status"] != "blocked"), None)
    if st["name"] not in ("paper", "shadow") or not opening:
        return
    frozen = []
    for c in history:
        record = freeze_card(db, c, at)
        if record is None:
            return
        frozen.append(record)
    tape = db.all(
        """select digest,confirmed from dataset join paper_visibility using(stamp)
                where stream=:s and rev between :first and :r order by rev""",
        first=t["spec"]["info"]["revision"],
        s=info["stream"],
        r=data["rev"],
    )
    queue(
        db,
        at,
        t,
        data,
        True,
        dict(
            cards=frozen,
            tape=tape,
            stage_rev=st["rev"],
            opening=found(db.one("select body from draft where id=:i", i=opening["snapshot"]))[
                "body"
            ],
            expired=[c["day"] for c in frozen if at >= c["expires"]],
        ),
    )


def state(db, c, at):
    events = journal(db, c["id"])
    t = trial(db, c["trial"])
    st, data, h = dependencies(db, t)
    superseded = db.one(
        "select id from proposal where trial=:i and session=:s and rev>:r",
        i=c["trial"],
        s=c["session"],
        r=c["rev"],
    )
    stale = bool(
        superseded
        or (
            market.close(c["session"]) <= at < c["expires"]
            and (st["rev"], data["id"], h["id"]) != (c["stage_rev"], c["dataset"], c["snapshot"])
        )
        or invalidated(db, c, at)
    )
    status = c["body"]["status"]
    if stale:
        status = "superseded"
    elif (
        status == "action"
        and (not events or events[-1]["choice"] == "defer")
        and at < c["expires"]
        and t["spec"]["identity"] != identity()
    ):
        status = "blocked"
        c = dict(c, body=dict(c["body"], reason="Restore the pinned engine to review"))
    elif events and events[-1]["choice"] != "defer":
        status = events[-1]["choice"]
    elif at >= c["expires"] and status == "action":
        status = "expired"
    return dict(
        c,
        status=status,
        events=events,
        version=len(events) + 1,
        stage=db.one(
            "select name from stage where trial=:i and rev=:r", i=c["trial"], r=c["stage_rev"]
        )["name"],
        portfolio=h["portfolio"],
    )


def decide(db, at, ident, expected, body: Review, preview_only=False):
    local_only(db)
    c = state(db, found(db.one("select * from proposal where id=:i", i=ident)), at)
    match(c["version"], expected)
    require(
        c["status"] == "action" and at < c["expires"],
        "Proposal closed or changed. Review the latest inputs.",
    )
    t = trial(db, c["trial"])
    inputs = active(db, t, at)
    require(inputs, "Awaiting committed inputs")
    st, data, h = inputs
    require(
        h["fictional"] and st["name"] == "paper" and t["spec"]["identity"] == identity(),
        "Paper version unavailable",
    )
    args = (
        hydrate(data["info"]),
        Snapshot.model_validate(h["body"]),
        t["spec"],
        st["name"],
        c["session"],
        c["at"],
    )
    require(
        digest(evaluate(*args)) == c["digest"] == digest(c["body"])
        and digest(h["body"]) == h["digest"],
        "Proposal changed",
    )
    revised = evaluate(*args, resize=body.target_weight)
    require(revised["status"] == "action", revised["reason"] or "No executable change", 422)
    plan = revised["plan"]
    if body.choice == "resize":
        require(
            not any(
                abs(leg["desired"] - leg["feasible"])
                > plan["indicative_cost"] + leg["mark"] / 1000000
                for leg in plan["legs"]
            ),
            "Resize is not funded",
            422,
        )
    if preview_only:
        return plan
    event = dict(
        reason=body.reason,
        target_weight=body.target_weight,
        plan=plan if body.choice in ("resize", "follow") else None,
    )
    db.run(
        """insert into decision(proposal,seq,at,choice,body,digest)
           values(:i,:r,:t,:ch,cast(:b as jsonb),:d)""",
        i=ident,
        r=c["version"],
        t=at,
        ch=body.choice,
        b=encode(event),
        d=digest([body.choice, at, event]),
    )
    return dict(id=ident)
