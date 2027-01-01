"""Serialized commands, short fenced publication and private immutable evidence."""

import base64
import json
import os
import zlib
from contextlib import contextmanager
from hashlib import sha256
from time import monotonic

from ..core import DB, clean, digest, encode
from ..history.intake import allowed, filesafe, guard, stage, transaction
from ..integrations.policy import Denied, need
from .adapter import pin
from .protocol import protocol
from .registry import Rule


def enabled(s):
    need(s.env.get("PAPER") != "off" and os.getenv("PAPER") != "off", "Paper work paused")


@contextmanager
def read(engine, s):
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        guard(db, s)
        yield db
        guard(db, s)


def get(db, ident):
    row = db.one("select *, lease<=clock_timestamp() expired from study where id=:i", i=ident)
    need(row, "Unknown study")
    return row


def rights(db, snapshot, action="display"):
    row = db.one("select * from history_snapshot where id=:i", i=snapshot)
    need(row, "Snapshot missing")
    for name, v in row["sources"].items():
        if name != "capture":
            allowed(v["plan"], action)
    return row


def definition(db, rule):
    owner = db.one("select owner from strategy_scope")["owner"]
    return protocol(rule, rights(db, rule.snapshot, "process"), owner)


def check(db, row):
    rule = Rule.model_validate(row["protocol"]["rule"])
    need(
        row["protocol"] == definition(db, rule)
        and digest(row["protocol"]) == row["id"]
        and row["snapshot"] == rule.snapshot
        and row["parent"] == rule.parent,
        "Protocol, source or engine changed",
    )
    return rule


def version(db):
    return int(
        digest(
            [
                db.all("select id,rev from study order by id"),
                db.all("select id from history_snapshot order by id"),
            ]
        )[:12],
        16,
    )


def capacity(db):
    return db.one(
        "select least(40-count(*),6-count(*) filter(where state in ('registered','running'))) n from study"
    )["n"]


def preview(engine, s, rule):
    with read(engine, s) as db:
        data, _ = pin(db, s, rule.snapshot)
        from .adapter import features, schedule
        from .engine import decision

        # A preview only inspects warm-up inputs, including for a sealed test.
        day = next(d for d in reversed(schedule(rule.family == "reversion")) if d.year == 2022)
        x = features(data, day, rule.mode, rule.assets())
        first = decision(rule, rule.family, x, rule.horizon)
        if rule.parent:
            need(
                get(db, rule.parent)["protocol"]["rule"]
                != rule.model_dump() | {"parent": get(db, rule.parent)["parent"]},
                "Change a parameter before forking",
            )
        p = definition(db, rule)
        return dict(
            id=digest(p),
            protocol=p,
            version=version(db),
            remaining=capacity(db),
            warning="Historical local confirmation unavailable. Expect blocks."
            if rule.mode == "observed"
            else f"Warm-up check {day} · "
            + first.get("reason", "inputs eligible")
            + ". Incomplete features block dependent dates.",
        )


def change(engine, s, key, match, action, ident, rule=None, reason=""):
    from ..http import command, conditional

    enabled(s)
    if action == "confirm" and rule:
        with read(engine, s) as db:
            if not db.one("select key from command where key=:k", k=key):
                pin(db, s, rule.snapshot)
    with transaction(engine, s) as db:

        def apply():
            if action == "confirm":
                need(rule is not None, "Missing rule")
                conditional(version(db), match)
                p = definition(db, rule)
                need(digest(p) == ident and capacity(db) > 0, "Stale preview or queue full")
                if rule.parent:
                    parent = get(db, rule.parent)
                    need(
                        parent["protocol"]["rule"]
                        != rule.model_dump() | {"parent": parent["parent"]},
                        "Change a parameter",
                    )
                need(not db.one("select id from study where id=:i", i=ident), "Already registered")
                db.run(
                    "insert into study(id,snapshot,parent,protocol) values(:i,:s,:p,cast(:v as jsonb))",
                    i=ident,
                    s=rule.snapshot,
                    p=rule.parent,
                    v=encode(p),
                )
            else:
                r = get(db, ident)
                conditional(r["rev"], match)
                check(db, r)
                need(r["lifecycle"] == "active", "Inactive version")
                state = r["state"]
                life = "active"
                if action == "retry":
                    need(
                        state == "failed"
                        and r["attempt"] < 3
                        and db.one(
                            "select count(*) n from study where state in ('registered','running')"
                        )["n"]
                        < 6,
                        "Retry unavailable",
                    )
                    state = "registered"
                elif action == "cancel":
                    need(state in ("registered", "running"), "Cannot cancel")
                    state = "cancelled"
                else:
                    need(
                        action in ("rejected", "suspended", "retired")
                        and 0 < len(reason.strip()) <= 240,
                        "Document the reason",
                    )
                    life = action
                    if state in ("registered", "running"):
                        state = "cancelled"
                db.run(
                    "update study set rev=rev+1,state=:st,lifecycle=:l,reason=:r,lease=null where id=:i",
                    i=ident,
                    st=state,
                    l=life,
                    r=reason,
                )
                db.run(
                    "update study_attempt set outcome='cancelled' where study=:i and outcome is null",
                    i=ident,
                )
            enabled(s)
            return dict(id=ident, state=get(db, ident)["state"])

        return command(
            db,
            key,
            "strategy",
            [action, ident, match, rule.model_dump() if rule else None, reason],
            apply,
        )


def claim(engine, s, ident, match, key):
    from ..http import command, conditional

    enabled(s)
    with transaction(engine, s) as db:

        def apply():
            r = get(db, ident)
            conditional(r["rev"], match)
            check(db, r)
            need(
                r["lifecycle"] == "active" and (r["state"] == "registered" or r["expired"]),
                "Work unavailable",
            )
            need(
                not db.one(
                    "select id from study where state='running' and lease>clock_timestamp()"
                ),
                "Worker busy",
            )
            if r["expired"]:
                db.run(
                    "update study_attempt set outcome='expired' where study=:i and outcome is null",
                    i=ident,
                )
            if r["attempt"] >= 3:
                db.run(
                    "update study set state='failed',lease=null,reason='Attempts exhausted',rev=rev+1 where id=:i",
                    i=ident,
                )
                return dict(id=ident, attempt=0)
            db.run(
                """update study set state='running',lease=clock_timestamp()+interval '180 seconds',
                attempt=attempt+1,rev=rev+1,reason=null where id=:i""",
                i=ident,
            )
            db.run(
                "insert into study_attempt(study,attempt) select id,attempt from study where id=:i",
                i=ident,
            )
            return dict(id=ident, attempt=r["attempt"] + 1)

        duplicate = db.one("select key from command where key=:k", k=key)
        response = command(db, key, "strategy-run", [ident, match], apply)
        return 0 if duplicate else response["attempt"]


def fence(db, s, ident, attempt):
    enabled(s)
    r = get(db, ident)
    need(
        r["state"] == "running"
        and r["attempt"] == attempt
        and not r["expired"]
        and r["lifecycle"] == "active",
        "Lost lease or cancelled",
    )
    check(db, r)
    return r


def lock_choice(engine, s, ident, attempt, selection):
    with transaction(engine, s) as db:
        r = fence(db, s, ident, attempt)
        if r["selection"] is not None:
            need(r["selection"]["choice"] == clean(selection), "Selection changed")
            return r["selection"]
        prior = db.one("select id from study where exposed is not null order by exposed,id limit 1")
        checkpoint = dict(choice=selection, prior=prior.get("id"))
        db.run(
            """update study set selection=cast(:v as jsonb),rev=rev+1,
            exposed=case when :open then clock_timestamp() end where id=:i""",
            i=ident,
            v=encode(checkpoint),
            open=selection["winner"] is not None,
        )
        return clean(checkpoint)


def record_trial(engine, s, ident, attempt, label, status):
    with transaction(engine, s) as db:
        fence(db, s, ident, attempt)
        db.run(
            """update study_attempt set trials=trials || jsonb_build_object(cast(:label as text),cast(:status as text))
            where study=:i and attempt=:a""",
            label=label,
            status=status,
            i=ident,
            a=attempt,
        )


def pack(result):
    raw = encode(result).encode()
    need(len(raw) <= 24000000, "Result too large")
    return dict(
        origin="synthetic",
        digest=sha256(raw).hexdigest(),
        data=base64.b64encode(zlib.compress(raw)).decode(),
    )


def artifact(s, row):
    need(row["result"], "No completed evidence")
    raw = filesafe(s, row["result"])
    need(sha256(raw).hexdigest() == row["result"], "Damaged study object")
    obj = json.loads(raw)
    data = zlib.decompressobj().decompress(base64.b64decode(obj["data"]), 24000001)
    need(
        len(data) <= 24000000 and sha256(data).hexdigest() == obj["digest"],
        "Result checksum mismatch",
    )
    result = json.loads(data)
    need(
        result["summary"] == row["summary"]
        and result["id"] == row["id"]
        and result["checkpoint"] == row["selection"],
        "Study lineage mismatch",
    )
    return result


def tick(engine, s, ident, match, key):
    from .evaluation import evaluate

    attempt = claim(engine, s, ident, match, key)
    if attempt:
        start = monotonic()
        try:
            with read(engine, s) as db:
                r = fence(db, s, ident, attempt)
                data, q = pin(db, s, r["snapshot"], "store")

            last_poll = start

            def progress():
                nonlocal last_poll
                if monotonic() - last_poll > 1:
                    with read(engine, s) as db:
                        fence(db, s, ident, attempt)
                    last_poll = monotonic()
                need(monotonic() - start < 180, "Time budget exceeded")
                enabled(s)

            result = evaluate(
                r,
                data,
                q,
                lambda selection: lock_choice(engine, s, ident, attempt, selection),
                progress,
                lambda label, status: record_trial(engine, s, ident, attempt, label, status),
            )
            progress()
            with read(engine, s) as db:
                fence(db, s, ident, attempt)
            obj = pack(result)
            ref = stage(s, obj)
            with transaction(engine, s) as db:
                pin(db, s, r["snapshot"], "store")
                need(filesafe(s, ref) == encode(obj).encode(), "Staging mismatch")
                current = fence(db, s, ident, attempt)
                need(current["selection"] == result["checkpoint"], "Checkpoint changed")
                db.run(
                    """update study set result=:key,summary=cast(:v as jsonb),state='completed',
                    lease=null,rev=rev+1 where id=:i""",
                    i=ident,
                    key=ref,
                    v=encode(result["summary"]),
                )
                db.run(
                    "update study_attempt set outcome='completed' where study=:i and attempt=:a",
                    i=ident,
                    a=attempt,
                )
        except Exception as exc:
            enabled(s)
            with transaction(engine, s) as db:
                reason = str(exc) if isinstance(exc, Denied) else type(exc).__name__
                if db.one(
                    """update study set state='failed',reason=:r,lease=null,rev=rev+1
                    where id=:i and state='running' and attempt=:a and lease>clock_timestamp() returning id""",
                    i=ident,
                    r=reason,
                    a=attempt,
                ):
                    db.run(
                        "update study_attempt set outcome=:r where study=:i and attempt=:a",
                        i=ident,
                        r=reason,
                        a=attempt,
                    )
            raise
    with read(engine, s) as db:
        return dict(id=ident, state=get(db, ident)["state"])


def verify(db, s, ident=None):
    from .evaluation import evaluate

    need(
        db.one("show transaction_read_only")["transaction_read_only"] == "on", "Read-only required"
    )
    verified = []
    exposures = db.all("select id from study where exposed is not null order by exposed,id")
    first = exposures[0]["id"] if exposures else None
    for r in db.all("select * from study order by created"):
        if ident and ident != r["id"]:
            continue
        check(db, r)
        if r["selection"] is not None:
            opened = r["selection"]["choice"]["winner"] is not None
            need(opened == (r["exposed"] is not None), "Test exposure changed")
            if opened:
                need(
                    r["selection"]["prior"] == (None if r["id"] == first else first),
                    "Prior exposure changed",
                )
        data, q = pin(db, s, r["snapshot"])
        need(bool(r["result"]) == (r["state"] == "completed"), "Missing result")
        if not r["result"]:
            need(not ident, "No completed study")
            continue
        saved = artifact(s, r)

        def locked(choice, row=r):
            need(clean(choice) == row["selection"]["choice"], "Selection mismatch")
            return row["selection"]

        need(clean(evaluate(r, data, q, locked, lambda: None)) == saved, "Study replay differs")
        verified.append(r["id"])
    need(not ident or verified, "Unknown study")
    return verified
