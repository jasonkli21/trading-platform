"""Fenced private imports. Each chunk is a complete, independently expected file."""

import hashlib
import json
import os
from contextlib import contextmanager
from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import make_url

from ..core import DB, clean, digest, encode, iso, utc
from ..integrations import alpaca, fred, story, tape
from ..integrations.disclosures import Disclosures
from ..integrations.peer import Peer
from ..integrations.policy import Denied, Profile, history_scope, local_proof, need, profile
from ..storage import prepare, store
from .corpus import MINUTE, check_daily_coverage, fact, files


def guard(db, s):
    db.check(s)
    need(
        (s.mode == "test" or history_scope(s))
        and db.one("select current_database() name")["name"] == make_url(s.url).database
        and os.getenv("ROLE", "api") in ("api", s.role)
        and not s.hosted
        and not s.env.get("K_SERVICE")
        and not os.getenv("K_SERVICE")
        and os.getenv("HOSTED") != "1"
        and os.getenv("MODE", "demo") == s.mode
        and profile(s, "files") == Profile.LOCAL
        and not db.one("select proof from provider_demo"),
        "Dedicated local history only",
    )


@contextmanager
def transaction(engine, s):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        guard(db, s)
        yield db
        guard(db, s)


def capture(engine, s):
    with transaction(engine, s) as db:
        if db.one("select source from history_chunk where name='capture' and source is not null"):
            return
        need(db.one("select count(*) n from provider_result")["n"] <= 505, "Archive workspace")
    with Peer(story.Issuer()) as peer:
        client = Disclosures(engine, s, peer)
        at = story.stamp("08-04T20:08")
        notices = client.fetch("poll", story.MAIN, at, {})
        client.fetch("facts", story.MAIN, at, dict(notices=notices))
        client.daily("FABX", date(2026, 8, 3), date(2026, 8, 4))
    with Peer(fred.synthetic) as peer:
        fred.sample(engine, s, peer)
    t = tape.OPEN
    scripted = tape.Tape([], [100] * 9)
    with Peer(scripted.page) as peer:
        alpaca.History(engine, s, peer).fetch(
            alpaca.Bars(("FABX",), t, t + 8 * MINUTE, t.date()), t + 10 * MINUTE
        )
    with engine.connect() as c:
        rows = captures(DB(c), s)
    sync(engine, s, [("capture", rows)])


def captures(db, s, ids=None):
    out = []
    for r in db.all("select * from provider_result order by id"):
        if ids is not None and r["id"] not in ids:
            continue
        op = r["operation"]
        need(
            profile(s, op) == Profile.LOCAL
            and r["policy"] == digest(vars(local_proof(op)))
            and r["visible"]
            and r["received"] <= r["visible"]
            and r["origin"] == "loopback"
            and digest(r["body"]) == r["digest"],
            "Invalid provider evidence",
        )
        out.append(
            fact("loopback", op + "/" + str(r["id"]), r["received"].date(), r["visible"], **r)
        )
    need(
        {r["series"].split("/")[0] for r in out}
        == {"bars", "submissions", "facts", "daily", "observations"},
        "Incomplete provider proof",
    )
    provider_checks(out)
    return out


def stage(s, obj):
    key = digest(obj)
    path = s.objects / key
    need(not path.is_symlink() and len(encode(obj).encode()) <= 4194304, "Private object limit")
    if path.exists():
        need(filesafe(s, key) == encode(obj).encode(), "Damaged private object")
        return key
    return prepare(store(s), [obj])[0][1]


def filesafe(s, key):
    import re

    from ..integrations.files import private

    need(re.fullmatch("[a-f0-9]{64}", key), "Invalid object reference")
    try:
        return private(s.objects / key)
    except OSError as exc:
        raise Denied("Missing private object") from exc


def rights(rows):
    # Synthetic files belong to the owner. Captured protocols never grant export.
    captured = rows[0]["entity"] == "loopback"
    return dict(
        store=True,
        process=True,
        display=True,
        export=not captured,
        expires="2100-01-01T00:00:00+00:00",
    )


def allowed(plan, action):
    rights = plan["rights"]
    need(
        rights.get(action) is True and utc() < datetime.fromisoformat(rights["expires"]),
        "Evidence rights expired or denied",
    )


def describe(rows):
    return dict(
        expected=len(rows),
        digest=digest(rows),
        start=min(r["day"] for r in rows),
        end=max(r["day"] for r in rows),
        bytes=len(encode(rows).encode()),
        policy="private synthetic v1",
        rights=rights(rows),
    )


def claim(engine, s, name, plan):
    allowed(plan, "store")
    token = uuid4()
    with transaction(engine, s) as db:
        need(
            db.one("select count(*) n from history_chunk where name<>:n", n=name)["n"] < 32,
            "Chunk limit",
        )
        need(
            db.one(
                "select count(*) n from history_chunk where name<>:n and lease>clock_timestamp()",
                n=name,
            )["n"]
            < 2,
            "Worker capacity",
        )
        db.run(
            "insert into history_chunk(name,plan) values(:n,cast(:p as jsonb)) on conflict do nothing",
            n=name,
            p=encode(plan),
        )
        row = db.one("select * from history_chunk where name=:n", n=name)
        need(row["plan"] == plan, "Changed source requires a new revision")
        if row["source"]:
            return None
        need(
            db.run(
                """update history_chunk set token=:t,attempts=attempts+1,attempted=clock_timestamp(),error=null,lease=clock_timestamp()+interval '2 minutes'
        where name=:n and (lease is null or lease<clock_timestamp())""",
                t=token,
                n=name,
            ).rowcount,
            "Busy until lease expiry",
        )
    return token


def publish(engine, s, name, token, rows, plan):
    received = utc()
    need(
        0 < len(rows) <= 3000 and describe(rows) == plan and plan["bytes"] <= 4194304,
        "Incomplete or changed file",
    )
    check_daily_coverage(name, rows)
    with engine.connect() as conn:
        guard(DB(conn), s)
    allowed(plan, "store")
    key = stage(s, rows)
    payload = encode([r | dict(ref=digest(r)) for r in rows])
    with transaction(engine, s) as db:
        allowed(plan, "store")
        need(db.one("select count(*) n from history_chunk")["n"] <= 32, "Chunk limit")
        need(
            db.run(
                """update history_chunk set source=:k,bytes=:b,received=:r,validated=clock_timestamp(),lease=null,token=null
        where name=:n and token=:t and lease>clock_timestamp() and plan=cast(:p as jsonb)""",
                n=name,
                k=key,
                b=plan["bytes"],
                t=token,
                r=received,
                p=encode(plan),
            ).rowcount,
            "Lost lease",
        )
        db.run(
            """insert into history_fact select :n,x.* from jsonb_to_recordset(cast(:rows as jsonb))
          x(entity text,series text,day date,published timestamptz,body jsonb,ref text)""",
            n=name,
            rows=payload,
        )


def confirm(engine, s):
    with transaction(engine, s) as db:
        db.run(
            "update history_chunk set visible=greatest(validated,clock_timestamp()) where source is not null and visible is null"
        )


def sync(engine, s, batches=None, read=None):
    added = skipped = 0
    confirm(engine, s)
    for name, rows in files() if batches is None else batches:
        need(rows, "Missing source rows")
        check_daily_coverage(name, rows)
        plan = describe(rows)
        token = claim(engine, s, name, plan)
        if not token:
            skipped += 1
            continue
        try:
            publish(engine, s, name, token, rows if read is None else read(name, rows), plan)
        except Exception:
            with transaction(engine, s) as db:
                db.run(
                    "update history_chunk set error='file rejected',lease=null,token=null where name=:n and token=:t",
                    n=name,
                    t=token,
                )
            raise
        confirm(engine, s)
        added += len(rows)
    with engine.connect() as c:
        guard(DB(c), s)
        return dict(added=added, unchanged=skipped, **progress(DB(c)))


def progress(db):
    rows = db.all(
        "select name,attempts,attempted,received,validated,visible,lease,error,bytes,plan from history_chunk order by name"
    )
    by_name = {r["name"]: r for r in rows}
    marks: dict = {}
    for state in ("attempted", "received", "validated", "visible"):
        marks[state] = None
        for year in range(2022, 2026):
            for half in (0, 1):
                row = by_name.get(f"{year}-{half}")
                if not row or not row[state]:
                    break
                marks[state] = row["plan"]["end"]
            else:
                continue
            break
    return dict(
        chunks=rows,
        through=marks,
        bytes=sum(r["bytes"] or 0 for r in rows),
        calls=db.one("select count(*) n from provider_attempt")["n"],
    )


def load(db, s, sources=None, audit=False):
    """Read on one repeatable-read snapshot. Keep whole response evidence out of the UI."""
    db.check(s)
    need(
        s.mode in ("demo", "test") and not s.hosted and profile(s, "files") == Profile.LOCAL,
        "Private files unavailable",
    )
    chunks = {
        r["name"]: clean(r)
        for r in db.all(
            "select name,source,received,validated,visible,plan from history_chunk where visible is not null order by name"
        )
    }
    if sources is not None:
        need(
            sources and all(chunks.get(k) == v for k, v in sources.items()),
            "Source lineage changed",
        )
        chunks = sources
    for item in chunks.values():
        allowed(item["plan"], "process")
    rows = db.all(
        "select * from history_fact where chunk=any(:names) order by entity,series,day,published",
        names=list(chunks),
    )
    if audit:
        expected = dict(files())
        for name, m in chunks.items():
            raw = filesafe(s, m["source"])
            need(len(raw) <= 4194304, "File limit")
            need(hashlib.sha256(raw).hexdigest() == m["source"], "Source bytes changed")
            data = json.loads(raw)
            check_daily_coverage(name, data)
            truth = (
                expected.get(name)
                if name != "capture"
                else captures(db, s, {x["body"]["id"] for x in data})
            )
            need(
                data == truth
                and describe(data) == m["plan"]
                and digest(data) == m["source"]
                and raw == encode(data).encode(),
                "Source bytes changed",
            )
            stored = [r for r in rows if r["chunk"] == name]
            need(
                len(data) == len(stored)
                and {digest(r) for r in data} == {r["ref"] for r in stored}
                and all(
                    digest({k: v for k, v in r.items() if k not in ("ref", "chunk")}) == r["ref"]
                    for r in stored
                ),
                "Economic inventory changed",
            )
    for item in chunks.values():
        allowed(item["plan"], "process")
    return chunks, rows


def provider_checks(rows):
    """Inspect complete captures separately. No imputation from another feed."""
    from decimal import Decimal as D

    from ..integrations.disclosures import comparison
    from .metrics import growth

    evidence = [r["body"] for r in rows]
    by_op = {r["operation"]: r["body"] for r in evidence}
    pair = by_op["daily"]
    adjusted = comparison(pair, date(2026, 8, 4))
    a, b = sorted(pair, key=lambda r: r["period"])
    raw = growth(D(b["close"]) * D(b["splitFactor"]) + D(b["divCash"]), D(a["close"]))
    need(raw == D(adjusted["percent"]) / 100 == D(".02"), "Adjusted return discrepancy")
    facts = by_op["facts"]
    need(
        {f["accession"] for f in facts} == {n["accession"] for n in by_op["submissions"]},
        "Unmatched filing",
    )
    latest = max(facts, key=lambda f: f["period"])
    sales = growth(D(latest["value"]), D(latest["comparative_value"]))
    minutes = by_op["bars"]
    need(
        minutes["request"]["feed"] == "iex"
        and minutes["request"]["adjustment"] == "raw"
        and [(r["symbol"], r["start"], D(r["close"])) for r in minutes["rows"]]
        == [("FABX", iso(tape.OPEN + i * MINUTE), D(100)) for i in range(9)]
        and sales == D("-.1"),
        "Capture coverage",
    )
    runs = [
        dict(
            body=r["body"],
            received=datetime.fromisoformat(r["received"]),
            visible=datetime.fromisoformat(r["visible"]),
        )
        for r in evidence
        if r["operation"] == "observations" and r["body"]["series"] == "LABGDP"
    ]
    vintage = [
        fred.inspect(runs, max(r["visible"] for r in runs), date(2026, m, 15))["rows"][0]["value"]
        for m in (2, 3)
    ]
    need(vintage == ["3.1", "2.9"], "Inconsistent vintage")
    return dict(
        origin="loopback",
        sales_yoy=sales,
        split_return=raw,
        iex_minutes=len(minutes["rows"]),
        vintages=vintage,
    )
