"""Separate paper consumer of the existing durable queue."""

import json

from ..core import DB, clean, digest, encode
from ..storage import prepare
from ..worker import Stale, fence, finish, lease
from . import journal as j
from .inputs import History, Snapshot
from .ledger import InvalidRun
from .rules import evaluate, hydrate
from .simulation import run


def read(storage, key, generation):
    try:
        raw = storage.read(key, generation)
        body = json.loads(raw)
        if encode(body).encode() != raw or digest(body) != key:
            raise ValueError
        return body
    except (ValueError, OSError):
        raise j.Conflict(f"Unavailable or corrupt paper object {key[:12]}") from None


def verify_card(db, t, card):
    data = j.dataset(db, card["dataset"])
    h = db.one(
        "select h.*,d.body from holding h join draft d using(id) where h.id=:i",
        i=card["snapshot"],
    )
    st = db.one("select * from stage where trial=:i and rev=:r", i=t["id"], r=card["stage_rev"])
    j.require(
        all(j.known(db, r, card["at"]) for r in (data, h, st)),
        "Input unconfirmed at decision cutoff",
    )
    args = (
        hydrate(data["info"]),
        Snapshot.model_validate(h["body"]),
        t["spec"],
        st["name"],
        card["session"],
        card["at"],
    )
    fresh = evaluate(*args)
    j.require(
        digest(fresh) == card["digest"] == digest(card["body"]),
        "Signal or sizing mismatch",
    )
    for event in j.journal(db, card["id"]):
        body = event["body"]
        j.require(
            digest([event["choice"], event["at"], body]) == event["digest"]
            and card["at"] <= event["at"] < card["expires"],
            "Decision changed",
        )
        if body["plan"]:
            from decimal import Decimal

            weight = Decimal(body["target_weight"]) if body["target_weight"] else None
            j.require(
                clean(evaluate(*args, resize=weight)["plan"]) == body["plan"],
                "Review mismatch",
            )


def check_lineage(db, row, sources):
    m = row["manifest"]
    if not m["forward"]:
        return
    trial = j.trial(db, row["trial"])
    tape = [
        dict(digest=d["digest"], confirmed=d["confirmed"])
        for d in sorted(sources, key=lambda v: v["rev"])
    ]
    j.require(clean(tape) == m["tape"], "Observation proof changed")
    for record in m["cards"]:
        card = j.found(
            db.one(
                "select * from proposal where trial=:i and session=:s and rev=:r",
                i=row["trial"],
                s=record["day"],
                r=record["rev"],
            )
        )
        verify_card(db, trial, card)
        j.require(
            card["at"] <= row["at"]
            and clean(j.freeze_card(db, card, row["at"], replay=True)) == record,
            "Decision history changed at cutoff",
        )
    opening = next((r for r in m["cards"] if r["body"]["status"] != "blocked"), None)
    j.require(opening and opening["snapshot"] == digest(m["opening"]), "Opening holdings changed")


def load(engine, ident):
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        row = j.found(
            db.one(
                """select r.*,p.summary,p.digest result,p.generation
        from paper_run r left join paper_result p on r.id=p.run where r.id=:i""",
                i=ident,
            )
        )
        m = row["manifest"]
        j.require(
            digest(m) == row["digest"]
            and m["data"] == j.dataset(db, row["dataset"])["digest"]
            and m["spec"] == j.trial(db, row["trial"])["spec"],
            "Manifest mismatch",
        )
        refs = {m["data"]} | {r["digest"] for r in m.get("tape", [])}
        sources = db.all(
            """select d.*,v.confirmed from dataset d join paper_visibility v using(stamp)
                       where digest=any(:refs)""",
            refs=list(refs),
        )
        for src in sources:
            j.require(
                src["confirmed"] and src["confirmed"] <= row["at"],
                "Dataset unavailable at run cutoff",
            )
        j.require(len(sources) == len(refs), "Missing input revision")
        check_lineage(db, row, sources)
        return row, sources


def compute(storage, row, sources):
    m = row["manifest"]
    j.require(
        j.identity() == m["spec"]["identity"],
        "Restore the pinned engine and lockfile before replay",
    )
    inputs = {}
    for src in sources:
        h = History.model_validate(read(storage, src["digest"], src["generation"]))
        j.require(clean(h.info()) == src["info"], "Dataset features changed")
        inputs[src["digest"]] = h
    return run(m, inputs[m["data"]], inputs)


def read_result(engine, storage, ident):
    row, _ = load(engine, ident)
    j.require(row["result"], "Result unavailable")
    return read(storage, row["result"], row["generation"])


def verify_run(engine, storage, ident):
    row, sources = load(engine, ident)
    j.require(row["result"], "No completed run")
    original = read(storage, row["result"], row["generation"])
    current = compute(storage, row, sources)
    for section in ("signals", "paths", "cells", "summary"):
        j.require(current[section] == original[section], f"Replay mismatch in {section}")
    j.require(
        row["summary"] == current["summary"] and digest(current) == row["result"],
        "Result digest mismatch",
    )
    return dict(verified=True, digest=row["result"])


def verify_all(engine, storage):
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        runs = db.all("select run from paper_result")
        j.require(
            not db.one("""select r.id from paper_run r join work w on r.job=w.key
            left join paper_result p on p.run=r.id where (w.state='done')<>(p.run is not null)"""),
            "Missing or partial publication",
        )
        for pending in db.all("select * from paper_run"):
            j.require(digest(pending["manifest"]) == pending["digest"], "Manifest mismatch")
        datasets = db.all("select * from dataset")
        for d in db.all("select * from draft"):
            j.require(digest(d["body"]) == d["digest"], "Draft mismatch")
        for t in db.all("select * from trial"):
            j.require(digest(t["spec"]) == t["digest"], "Rule mismatch")
            for card in j.cards(db, t["id"]):
                verify_card(db, t, card)
    for data in datasets:
        history = History.model_validate(read(storage, data["digest"], data["generation"]))
        j.require(clean(history.info()) == data["info"], "Dataset projection mismatch")
    for row in runs:
        verify_run(engine, storage, row["run"])
    return len(runs)


def wall(db):
    return db.one("select clock_timestamp() t")["t"]


def sweep(engine):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        j.confirm(db)
        ids = db.all("select id from trial where portfolio is not null")
    for t in ids:
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            j.schedule(db, j.now(db), j.trial(db, t["id"]))


def once(engine, storage):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        j.local_only(db)
        job = lease(db, wall(db), ["paper"])
    if not job:
        return False
    try:
        row, sources = load(engine, job["payload"]["run"])
        output = compute(storage, row, sources)
        _, key, generation = prepare(storage, [output])[0]
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            at = wall(db)
            fence(db, job, at)
            stage = j.stage(db, row["trial"])
            if stage["name"] in ("suspended", "retired") or stage["rev"] != row["manifest"].get(
                "stage_rev", 1
            ):
                finish(db, job, at, "Stage changed", "cancelled")
            else:
                db.run(
                    """insert into paper_result values(:i,:t,cast(:b as jsonb),:k,:g)""",
                    i=row["id"],
                    t=j.now(db),
                    b=encode(output["summary"]),
                    k=key,
                    g=generation,
                )
                finish(db, job, at)
    except Stale:
        return True
    except Exception as exc:
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            at = wall(db)
            try:
                fence(db, job, at)
            except Stale:
                return True
            if isinstance(exc, InvalidRun):
                finish(db, job, at, str(exc), "failed")
            elif isinstance(exc, j.Conflict):
                finish(db, job, at, exc.message)
            else:
                finish(db, job, at, "Paper calculation failed · " + type(exc).__name__)
    return True
