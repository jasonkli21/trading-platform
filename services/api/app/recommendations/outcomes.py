"""Read the existing journal and dated Phase 3 books, never infer a trade."""

from collections import Counter
from datetime import date
from decimal import Decimal as D
from decimal import localcontext

from ..core import clean, digest, market, next_session
from ..paper import jobs
from ..paper import journal as j
from ..review import history
from ..review.economics import post
from ..review.jobs import verify as verify_books
from ..storage import store
from .service import get, replay


def response(card, at):
    events = card["events"]
    delays = [e["at"] for e in events if e["choice"] == "defer"]
    status = card["status"]
    terminal = {
        "follow": "followed",
        "resize": "modified",
        "skip": "rejected",
        "expired": "defer expired" if delays else "ignored",
        "action": "open",
    }.get(status, status)
    end = (
        card["expires"]
        if status == "expired"
        else events[-1]["at"]
        if status in ("follow", "skip", "resize")
        else at
    )
    return dict(
        terminal=terminal,
        delays=delays,
        elapsed=[(end - t).total_seconds() for t in delays],
        invalidated=len(events) if status == "superseded" else 0,
    )


def horizons(rows, at, matched):
    """One observation per eligible opportunity. Delay is an overlapping flag."""
    groups = ("followed", "modified", "rejected", "ignored", "defer expired", "open", "delayed")
    counts = {}
    for n in (1, 21):
        totals = {k: dict(eligible=0, matched=0, missing=0, censored=0) for k in groups}
        for r in rows:
            if not r["counted"] or r["terminal"] not in groups:
                continue
            day = r["session"]
            for _ in range(n):
                day = next_session(day)
            status = (
                "censored"
                if market.close(day) > at
                else "matched"
                if (str(r["id"]), str(r["session"]), str(day)) in matched
                else "missing"
            )
            for key in [r["terminal"]] + (["delayed"] if r["delays"] else []):
                totals[key]["eligible"] += 1
                totals[key][status] += 1
        counts[str(n)] = totals
    return counts


def activity_books(db, paper_cutoff):
    """Apply the independent review visibility and market outcome cutoffs."""
    books = [
        row for row in history.events(db, "book", history.now(db)) if row["name"] == "Practice"
    ]
    if books:
        verify_books(db)
    return [
        b
        for b in books
        if market.close(date.fromisoformat(b["body"]["result"]["end"])) <= paper_cutoff
    ]


def cohort(db, books=None):
    at = j.now(db)
    rows: list = []
    for c in db.all(
        """select p.* from proposal p
           where p.at<=:at and exists (
             select 1 from recommendation r join proposal published on published.id=r.proposal
             where published.trial=p.trial and published.session=p.session
           )
           order by trial,session,rev desc""",
        at=at,
    ):
        state = j.state(db, c, at)
        first = not rows or (rows[-1]["trial"], rows[-1]["session"]) != (c["trial"], c["session"])
        rows.append(
            dict(
                id=c["id"],
                trial=c["trial"],
                session=c["session"],
                revision=c["rev"],
                counted=first,
                **response(state, at),
            )
        )
    if books is None:
        books = activity_books(db, at) if rows else []
    latest = {}
    for row in books:
        b = row["body"]
        latest[b["result"]["start"], b["result"]["end"]] = b
    matched = {
        (ident, start, end)
        for (start, end), book in latest.items()
        if not book["result"]["gaps"]
        for ident in book["links"].values()
        if ident != "unrelated"
    }
    return clean(
        dict(
            at=at,
            rows=rows,
            horizons=horizons(rows, at, matched),
            totals=Counter(r["terminal"] for r in rows if r["counted"]),
        )
    )


def bridge(paths, unchanged):
    nav = {k: D(p["equity"]) for k, p in paths.items()} | {"unchanged": unchanged}

    def terms(ref):
        values = [nav[k] for k in [ref, "model", "delayed", "selected", "observed"]]
        steps = [v - u for u, v in zip(values, values[1:], strict=False)]
        j.require(sum(steps) == values[-1] - values[0], "Unreconciled bridge")
        return dict(
            strategy=steps[0], timing=steps[1], owner=steps[2], execution=steps[3], total=sum(steps)
        )

    return {k: terms(k) for k in ("higher", "lower", "unchanged") if k in nav}


def outcome(engine, db, ident):
    c, _, _ = replay(db, get(db, ident))
    books = activity_books(db, j.now(db))
    history_rows = []
    storage = store(db.settings)
    verified = {}
    for row in books:
        b = row["body"]
        spec = b["spec"]
        if not any(x["id"] == str(c["id"]) for x in spec["proposals"]):
            continue
        run = spec["run"]
        if run not in verified:
            j.require(
                db.one(
                    "select id from paper_run where id=:r and trial=:t and forward",
                    r=run,
                    t=c["trial"],
                ),
                "Different trial",
            )
            jobs.verify_run(engine, storage, run)
            paths = jobs.read_result(engine, storage, run)["paths"]
            paths["selected"] = paths.pop("discretionary")
            verified[run] = paths
        j.require(verified[run] == spec["paths"], "Unverified paths")
        result = b["result"]
        values = spec["paths"]["model"]["values"]
        matched = str(c["id"]) in b["links"].values() and not result["gaps"]
        with localcontext() as ctx:
            ctx.prec = 44
            frozen = post(spec, [])["values"][-1]["nav"] if matched else None
            terms = bridge(result["paths"], frozen) if frozen is not None else {}
        history_rows.append(
            dict(
                revision=row["rev"],
                checksum=digest([row["digest"], terms, frozen, "bridge/1"]),
                observed=[
                    {
                        k: r[k]
                        for k in ("asset", "side", "quantity", "price", "executed", "fee", "kind")
                    }
                    for r in b["active"]
                ],
                at=row["at"],
                run=run,
                matched=matched,
                frozen=frozen,
                terms=terms,
                result=result,
                marks=values[-1]["marks"],
                simulated=spec["paths"]["selected"]["events"],
            )
        )
    return clean(dict(books=history_rows, cohort=cohort(db, books)))
