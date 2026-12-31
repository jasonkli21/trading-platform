"""Pinned source inventory, independently recalculated views and synthetic M2 bridge."""

from decimal import Decimal as D
from pathlib import Path

from ..core import DB, clean, digest, encode, market
from ..integrations import files
from ..integrations.policy import need
from ..paper import jobs, journal
from ..paper.inputs import Trial
from ..storage import store
from .corpus import MINUTE, START, TRIPLE, days
from .intake import allowed, filesafe, guard, load, stage, transaction
from .metrics import levels, returns
from .reader import Decision, calculate, select


def identity():
    root = Path(__file__).parent
    return dict(
        paper=journal.identity(),
        history=digest(
            {
                p.name: p.read_text()
                for p in [*root.glob("*.py"), root.parent / "integrations/files.py"]
            }
        ),
        seed="fixed-1",
        precision="decimal44 / half even 8",
        clock="UTC",
        membership="last effective XNYS event",
        schema=1,
    )


def artifact(data, q):
    view = calculate(data, q)
    need(view["members"], "No eligible history")
    economic = digest(
        [
            {k: v for k, v in r.items() if k not in ("eligible_at", "listing", "filing", "inputs")}
            for r in view["members"]
        ]
    )
    return dict(identity=identity(), sources=data[0], economic=economic, view=view)


def generation(chunks):
    return int(digest(chunks)[:12], 16)


def freeze(engine, s, q, version=None, key=None):
    from ..http import command, conditional

    request = q.model_dump()
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        guard(db, s)
        if key and db.one("select key from command where key=:k", k=key):
            return command(db, key, "history", request, lambda: None)
        data = load(db, s, audit=True)
        guard(db, s)
    if version is not None:
        conditional(generation(data[0]), version)
    obj = artifact(data, q)
    ident = stage(s, obj)
    with transaction(engine, s) as db:

        def insert():
            current = db.all(
                "select name,source,received,validated,visible,plan from history_chunk where visible is not null"
            )
            need({r["name"]: clean(r) for r in current} == data[0], "Sources changed")
            for r in current:
                allowed(r["plan"], "process")
            if version is not None:
                conditional(generation(data[0]), version)
            parent = db.one(
                """select id from history_snapshot where request-'cutoff' = cast(:q as jsonb)-'cutoff'
                   order by created desc limit 1""",
                q=encode(request),
            )
            need(
                db.one("select count(*) n from history_snapshot")["n"] < 100
                or db.one("select id from history_snapshot where id=:i", i=ident),
                "Snapshot limit",
            )
            db.run(
                """insert into history_snapshot(id,economic,request,sources,parent)
            values(:i,:e,cast(:q as jsonb),cast(:s as jsonb),:p) on conflict do nothing""",
                i=ident,
                e=obj["economic"],
                q=encode(request),
                s=encode(data[0]),
                p=parent.get("id"),
            )
            return dict(id=ident, economic=obj["economic"])

        return command(db, key, "history", request, insert) if key else insert()


def replay(db, s, row, data=None):
    need(row, "Snapshot missing")
    if data is None:
        data = load(db, s, row["sources"], audit=True)
    q = Decision.model_validate(row["request"])
    obj = artifact(data, q)
    need(
        obj["economic"] == row["economic"]
        and digest(obj) == row["id"]
        and filesafe(s, row["id"]) == encode(obj).encode(),
        "Snapshot, engine or evidence mismatch",
    )
    return data, q


def export(data, q):
    need(
        q.mode == "reconstructed"
        and q.start == START
        and q.frequency == "day"
        and not q.instrument,
        "Use a reconstructed daily universe from inception",
    )
    selected = select(data, q)
    for a in TRIPLE:
        changes = sorted(
            (day, r) for (e, k, day), r in selected.items() if e == a and k == "listing"
        )
        need(
            changes
            and changes[0][0] == START
            and all(
                r["body"]["status"] == "active" and r["ready"] <= market.close(d)
                for d, r in changes
            ),
            "Unconfirmed membership",
        )
        for _, listing in changes:
            allowed(data[0][listing["chunk"]]["plan"], "export")
    ds = [d for d in days() if d <= q.day]
    need(ds and ds[-1] == q.day, "Choose a session close")
    rows = []
    actions = []
    sector = []
    for d in ds:
        known = market.close(d) + 90 * MINUTE
        for a in TRIPLE:
            r = selected.get((a, "daily", d))
            need(
                r
                and r["ready"] == known
                and r["body"].get("basis") == "raw-actions"
                and "action" in r["body"],
                "Missing or late bar or action",
            )
            allowed(data[0][r["chunk"]]["plan"], "export")
            b = r["body"]
            if b["action"]:
                need(
                    b["action"]["asset"] == a and b["action"]["day"] == str(d),
                    "Action identity differs from its bar",
                )
                actions.append(b["action"])
            if a == TRIPLE[1]:
                sector.append(b)
            rows.append(dict(asset=a, day=d, open=b["open"], close=b["close"], known=known))
    manifest = dict(
        version=1,
        stream="History" + q.day.strftime("%Y%m%d"),
        revision=1,
        source="Fictional history",
        universe=TRIPLE,
        currency="USD",
        vintage="synthetic",
        basis="raw-actions",
        lag_minutes=90,
        start=START,
        end=q.day,
        actions=actions,
    )
    raw = encode(rows).encode()
    meta = encode(manifest).encode()
    h = files.normalize(meta, raw, "json")
    months = h.features()
    for day, level in zip(ds, levels(returns(sector)), strict=True):
        if str(day) in months:
            need(
                abs(months[str(day)]["level"] - level * D(sector[0]["close"])) < D("1e-18"),
                "M2 month mismatch",
            )
    return meta, raw, h


def bridge(engine, s, ident, confirm=None):
    files.allowed(s)
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        guard(db, s)
        meta, raw, h = export(
            *replay(db, s, db.one("select * from history_snapshot where id=:i", i=ident))
        )
    result = files.intake(engine, s, meta, raw, "json", confirm)
    if not confirm:
        return {k: v for k, v in result.items() if k != "coverage"} | dict(
            sessions=len(h.bars), actions=len(h.actions), assets=TRIPLE
        )
    with transaction(engine, s) as db:
        files.allowed(s)
        dataset = result["dataset"]
        existing = db.one(
            "select trial from history_bridge where dataset=:d and trial is not null", d=dataset
        )
        trial = existing.get("trial")
        if not trial:
            spec = Trial(
                dataset=dataset,
                start=h.bars[0].day,
                end=h.bars[-1].day,
                sample="exploratory",
                downside=D(".05"),
                sacrifice=D(".01"),
            )
            trial = journal.register(db, journal.now(db), spec)["id"]
        db.run(
            "insert into history_bridge values(:i,:d,:t) on conflict do nothing",
            i=ident,
            d=dataset,
            t=trial,
        )
    files.allowed(s)
    with engine.connect() as c:
        already = DB(c).one(
            "select p.run from paper_run r join paper_result p on p.run=r.id where r.trial=:t",
            t=trial,
        )
    if not already:
        jobs.once(engine, store(s))
    runs = jobs.verify_all(engine, store(s))
    with engine.connect() as c:
        summary = DB(c).one(
            "select p.summary from paper_run r join paper_result p on p.run=r.id where r.trial=:t",
            t=trial,
        )
        need(summary, "Trial pending or failed. Inspect Experiments.")
    return dict(dataset=dataset, trial=trial, runs=runs, verdict=summary["summary"]["verdict"])


def verify(db, s):
    need(
        db.one("show transaction_read_only")["transaction_read_only"] == "on",
        "Use read-only replay",
    )
    snapshots = db.all("select * from history_snapshot order by created")
    need(snapshots, "No snapshots")
    data = load(db, s, audit=True)
    need(
        not db.one("""select b.snapshot from history_bridge b left join trial t on t.id=b.trial
        where t.dataset is distinct from b.dataset"""),
        "Broken trial link",
    )
    need(
        not db.one("""select d.id from dataset d where d.info->>'source'='Fictional history'
        and not exists(select from history_bridge b where b.dataset=d.id)"""),
        "Missing snapshot link",
    )
    for row in snapshots:
        frozen, q = replay(db, s, row, data if data[0] == row["sources"] else None)
        link = db.one(
            """select d.digest,t.dataset,t.id from history_bridge b join dataset d on b.dataset=d.id
         join trial t on b.trial=t.id and t.dataset=d.id where b.snapshot=:i""",
            i=row["id"],
        )
        if link:
            _, _, h = export(frozen, q)
            need(
                digest(h.model_dump()) == link["digest"]
                and db.one(
                    "select p.run from paper_result p join paper_run r on p.run=r.id where r.trial=:t",
                    t=link["id"],
                ),
                "Missing paper proof",
            )
    return dict(snapshots=len(snapshots), facts=len(data[1]), latest=snapshots[-1]["id"])
