"""Additional consumers on the existing queue. No live source or mail capability."""

from datetime import date

from ..config import enqueue, latest
from ..core import DB, clean, digest, market
from ..paper.jobs import wall
from ..paper.journal import local_only, require
from ..worker import Stale, fence, finish, lease
from . import investigation, screen
from .history import append, confirm, events, head, identity, instant, now
from .targeted import fixtures


def schedule(db, reports=True):
    db.lock()
    at = now(db)
    spec = head(db, "coverage", "suppliers")
    if not spec:
        return
    known = db.visible_through(at)
    config = spec["body"]
    question = latest(db, config["question"], known)
    watch = latest(db, config["watch"], known)
    if (
        question
        and watch
        and question["spec"]["watchlist"] == config["watch"]
        and watch["spec"]["issuer"] == config["focal"]
        and (question["rev"], watch["rev"]) != (config["revision"], config["watch_rev"])
    ):
        # Owner edits fork the descriptive scope. Do not transfer relationships to a different issuer.
        config = investigation.specification(question, watch)
        spec = append(db, "coverage", "suppliers", config)
    cache = investigation.basis(db, config, known)
    last = head(db, "investigate", "suppliers")
    prior = last.get("body", {}).get("output", {})
    if cache and cache[config["focal"]["cik"]]["state"] == "verified":
        trigger = digest([spec["digest"], cache])
        repeat = prior.get("trigger") == trigger
        due = prior.get("next_check")
        if not repeat or (due and instant(due) <= at):
            key = "investigate:" + trigger + (":" + due if repeat else "")
            enqueue(
                db,
                "investigate",
                key,
                wall(db),
                dict(
                    name="suppliers",
                    spec=config,
                    version=spec["digest"],
                    known=known,
                    cache=cache,
                    trigger=trigger,
                    previous=last.get("digest"),
                    prior=prior.get("change"),
                    engine=identity(),
                ),
                priority=7,
            )
    universes = events(db, "universe", known)
    for tape in events(db, "tape", known):
        universe = tape_universe(universes, tape)
        if universe:
            name = f"{universe['rev']}-{tape['name']}"
            if universe["at"] <= tape["at"] and not head(db, "screen", name):
                enqueue(
                    db,
                    "screen",
                    "screen:" + name,
                    wall(db),
                    dict(
                        name=name,
                        known=known,
                        spec=universe["body"],
                        version=universe["digest"],
                        tape=tape["body"],
                        source=tape["digest"],
                        engine=identity(),
                    ),
                    priority=8,
                )
    if reports:
        from .weekly import schedule as weekly

        weekly(db, at)


def tape_universe(universes, tape):
    # A late tape cannot use membership learned after that session closed.
    day = date.fromisoformat(tape["body"]["day"])
    if not market.is_session(day):
        return None
    cutoff = min(market.close(day), tape["confirmed"])
    return next(
        (
            u
            for u in reversed(universes)
            if u["name"] == "liquid"
            and u["seq"] < tape["seq"]
            and u["confirmed"] <= cutoff
            and u["body"]["effective"] <= str(day) <= u["body"]["through"]
        ),
        None,
    )


def valid(db, kind, p):
    at = now(db)
    if p["engine"] != identity():
        return False
    if kind == "investigate":
        return (
            head(db, "coverage", "suppliers")["digest"] == p["version"]
            and head(db, "coverage", "suppliers")["body"] == p["spec"]
            and digest([p["version"], p["cache"]]) == p["trigger"]
            and head(db, kind, p["name"]).get("digest") == p["previous"]
            and investigation.basis(db, p["spec"], db.visible_through(at)) == p["cache"]
        )
    if kind == "screen":
        known = instant(p["known"])
        tape = next((r for r in events(db, "tape", known) if r["digest"] == p["source"]), None)
        universe = tape_universe(events(db, "universe", known), tape) if tape else None
        return (
            universe is not None
            and universe["digest"] == p["version"]
            and universe["body"] == p["spec"]
            and head(db, "tape", p["tape"]["day"])["body"] == p["tape"]
            and head(db, "tape", p["tape"]["day"])["digest"] == p["source"]
        )
    from .weekly import valid as current

    return current(db, p)


def compute(kind, p, raw):
    if kind == "screen":
        return screen.evaluate(p)
    if kind == "investigate":
        return investigation.evaluate(p, raw)
    from .weekly import render

    return render(p)


def once(engine, reports=True, send=None):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        local_only(db)
        job = lease(db, wall(db), ["investigate", "screen"] + (["weekly"] if reports else []))
        if not job:
            return False
        kind = job["kind"]
        p = job["payload"]
        if not valid(db, kind, p):
            finish(db, job, wall(db), "Inputs changed", "cancelled")
            return True
    try:
        raw = (
            investigation.retrieve(engine, job, send or fixtures()) if kind == "investigate" else {}
        )
        output = compute(kind, p, raw)
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            fence(db, job, wall(db))
            if not valid(db, kind, p):
                finish(db, job, wall(db), "Inputs changed", "cancelled")
                return True
            record = append(
                db, kind, p["name"], dict(job=job["key"], inputs=p, raw=raw, output=output)
            )
            if kind == "weekly":
                from .weekly import publish

                publish(db, record)
            fence(db, job, wall(db))
            finish(db, job, wall(db))
    except Stale:
        return True
    except Exception as exc:
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            try:
                fence(db, job, wall(db))
            except Stale:
                return True
            finish(db, job, wall(db), "Review failed · " + type(exc).__name__)
    return True


def tick(engine, reports=True):
    confirm(engine)
    with engine.begin() as c:
        schedule(DB(c), reports)
    for _ in range(32):
        if not once(engine, reports):
            break
    confirm(engine)


def verify(db):
    from .history import verify_history

    count = verify_history(db)
    require(
        not db.one("""select key from work w where kind in ('investigate','weekly','screen')
      and state='done' and not exists(select 1 from review_event where body->>'job'=w.key)"""),
        "Missing review publication",
    )
    for kind in ("investigate", "screen", "weekly"):
        for row in events(db, kind):
            b = row["body"]
            p = b["inputs"]
            require(p["engine"] == identity(), "Restore the pinned review engine and lockfile")
            if kind == "investigate":
                for item in p["cache"].values():
                    for proof in item["proofs"]:
                        source = db.one(
                            "select digest,data from evidence where id=:i", i=proof["id"]
                        )
                        require(
                            source and source["digest"] == proof["hash"] == digest(source["data"]),
                            "Evidence link changed",
                        )
            if kind == "weekly":
                for ref in p["runs"] + p["screens"] + p["books"]:
                    require(
                        db.one(
                            """select seq from review_event join review_visibility using(seq)
                        where digest=:d and confirmed<=:cut""",
                            d=ref["ref"],
                            cut=instant(p["known"]),
                        ),
                        "Missing weekly reference",
                    )
                for table, items, key in (
                    ("report", p["reports"], "id"),
                    ("paper_result", p["trials"], "run"),
                    ("proposal", p["decisions"], "id"),
                ):
                    for item in items:
                        require(
                            db.one(f"select digest from {table} where {key}=:i", i=item["id"]).get(
                                "digest"
                            )
                            == item["digest"],
                            "Changed weekly source",
                        )
            require(clean(compute(kind, p, b["raw"])) == b["output"], "Review replay mismatch")
            require(
                db.one("select payload from work where key=:k and state='done'", k=b["job"]).get(
                    "payload"
                )
                == p,
                "Missing publication",
            )
    from . import activity, sandbox

    for row in events(db, "book"):
        b = row["body"]
        require(
            activity.view({k: b[k] for k in ("entries", "links", "spec")}) == b,
            "Economic replay mismatch",
        )
        for r in b["entries"]:
            item = head(db, "execution", row["name"] + "/" + activity.key(r))
            require(item and item["body"] == r, "Execution reference missing")
    sandbox.reconcile(sandbox.history(db, sandbox.SESSION))
    return count
