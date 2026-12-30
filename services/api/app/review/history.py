"""Short serialized writes and later-transaction visibility for the local scenario."""

from datetime import UTC, datetime
from functools import cache
from pathlib import Path

from ..core import CALENDAR, DB, digest, encode
from ..paper.journal import identity as paper_identity
from ..paper.journal import local_only, require


@cache
def identity():
    root = Path(__file__).parent
    files = [
        *root.glob("*.py"),
        *(root.parent / f"{n}.py" for n in ("research", "providers", "config", "worker")),
    ]
    return dict(
        schema="005",
        rules="review/1",
        calendar=CALENDAR,
        extraction="off",
        paper=paper_identity(),
        code=digest({p.name: p.read_text() for p in files}),
    )


def instant(value):
    return datetime.fromisoformat(value).astimezone(UTC)


def now(db: DB):
    local_only(db)
    return db.one("select coalesce(review_time,clock_timestamp()) t from workspace")["t"]


def confirm(engine):
    with engine.begin() as c:
        db = DB(c)
        local_only(db)
        db.lock()
        db.confirm()
        if head(db, "coverage", "suppliers"):
            # M1 demo publications and M2 outputs lack a review-clock commit stamp.
            # Record first observation in a later transaction, even on late recovery.
            for row in db.all("""
                select src.* from (
                    select 'proposal' kind,id::text id,digest from proposal
                    union all select 'result',run::text,digest from paper_result
                    union all select 'report',id::text,digest from report
                    union all select 'decision',proposal::text || '/' || seq::text,digest from decision
                ) src where not exists (select 1 from review_event e where e.kind='seen'
                  and e.name=src.kind || '/' || src.id)
                order by kind,id"""):
                append(
                    db, "seen", row["kind"] + "/" + row["id"], dict(digest=row["digest"]), once=True
                )
        db.run("""update review_visibility set confirmed=greatest(written,
          coalesce((select review_time from workspace),clock_timestamp())) where confirmed is null""")


def head(db: DB, kind, name):
    return db.one(
        "select * from review_event where kind=:k and name=:n order by rev desc", k=kind, n=name
    )


def events(db: DB, kind, at=None):
    local_only(db)
    if at is None:
        return db.all("select * from review_event where kind=:k order by seq", k=kind)
    return db.all(
        """select e.*,confirmed from review_event e join review_visibility using(seq)
         where kind=:k and confirmed<=:at and at<=:at order by seq""",
        k=kind,
        at=db.visible_through(at),
    )


def append(db: DB, kind, name, body, *, once=False):
    db.lock()
    at = now(db)
    last = head(db, kind, name)
    if once and last:
        require(digest(last["body"]) == digest(body), "Conflicting retained identity")
        return last
    rev = last.get("rev", 0) + 1
    seq = db.one("insert into review_visibility(written) values(:at) returning seq", at=at)["seq"]
    return db.one(
        """insert into review_event values (:seq,:k,:n,:r,:at,cast(:b as jsonb),:h)
        returning *""",
        seq=seq,
        k=kind,
        n=name,
        r=rev,
        at=at,
        b=encode(body),
        h=digest([kind, name, rev, at, body, last.get("digest")]),
    )


def verify_history(db):
    local_only(db)
    prior: dict = {}
    for row in db.all("select * from review_event order by seq"):
        k, n, r, at, b = (row[i] for i in ("kind", "name", "rev", "at", "body"))
        prev = prior.get((k, n), {})
        require(
            r == prev.get("rev", 0) + 1
            and row["digest"] == digest([k, n, r, at, b, prev.get("digest")]),
            "Review history changed",
        )
        prior[k, n] = row
    return len(prior)
