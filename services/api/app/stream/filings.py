"""Consume committed M1 thesis revisions only. The stream never advances a research clock."""

from decimal import Decimal

from ..core import clean, utc
from ..research import RULE, compare, pct
from .journal import CAPACITY, append, control, transaction


def observation(db, row):
    at = row["at"]
    body = row["body"]
    new = body["main"]
    proof = dict(at=at, status=new["state"], rule="filing-reversal/1", claim=str(row["id"]))
    if new["state"] != "verified" or "previous_result" not in body:
        return clean(proof)
    old = body["previous_result"]
    previous = db.one(
        "select * from thesis where id=:i and question=:q and seq<:n",
        i=body["previous"],
        q=row["question"],
        n=row["seq"],
    )
    current = db.one("select * from evidence where id=:i", i=new["ids"][0])

    def verified(m, t):
        calculated = compare(db, m["source"], t, 365)
        return (
            calculated["state"] == "verified"
            and all(calculated[k] == m[k] for k in ("ids", "period", "value", "base", "change"))
            and pct(m["value"], m["base"]) == Decimal(m["change"])
        )

    if (
        body["method"] != RULE
        or not previous
        or previous["body"]["main"] != old
        or old["ids"][1] != new["ids"][1]
        or not current
        or current["data"].get("form") != "10-Q/A"
        or any(not verified(m, t) for m, t in ((old, previous["at"]), (new, at)))
    ):
        return clean(dict(proof, status="unresolved"))
    if Decimal(old["change"]) * Decimal(new["change"]) < 0:
        proof.update(
            status="reversal",
            source_id=str(current["id"]),
            before=old,
            after=new,
            previous=body["previous"],
            prior_at=previous["at"],
            delta=str(Decimal(new["change"]) - Decimal(old["change"])),
        )
    return clean(proof)


def poll(engine, s):
    with transaction(engine, s) as db:
        c = control(db)
        if not c or c["head"] - c["projected"] >= CAPACITY:
            return False
        row = db.one(
            """select t.*,w.simulated,p.thesis_boundary from thesis t
                    cross join workspace w join stream_policy p on p.rev=:r
                    where t.seq>:n and t.at<=w.simulated
                    order by seq limit 1""",
            n=c["thesis"],
            r=c["policy"],
        )
        if not row:
            return False
        append(
            db,
            c,
            dict(
                kind="filing",
                facts=observation(db, row),
                pre_edit=row["seq"] <= (row["thesis_boundary"] or 0),
            ),
            max(row["simulated"], c["clock"]),
            utc(),
        )
        db.run("update stream_control set thesis=:t", t=row["seq"])
        return True
