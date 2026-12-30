from datetime import datetime, time, timedelta

from .config import active, scopes, sources
from .core import DB, PACIFIC, expected, market, previous_session
from .delivery import notify
from .research import observations, pct


def interval(src, at, cadence):
    local = at.astimezone(PACIFIC)
    if not market.is_session(local.date()):
        return 120
    if src.startswith("etf:"):
        return 30 if market.close(local.date()) <= at and local.time() <= time(18, 30) else 120
    return cadence if time(5) <= local.time() <= time(18, 30) else 120


def next_check(src, at, cadence):
    minutes = interval(src, at, cadence)
    due = at + timedelta(minutes=minutes)
    # A slow overnight cadence must not skip the first in-session check.
    local_day = due.astimezone(PACIFIC).date()
    if minutes == 120 and market.is_session(local_day):
        opening = (
            market.close(local_day)
            if src.startswith("etf:")
            else datetime.combine(local_day, time(5), PACIFIC)
        )
        if at < opening < due:
            return opening
    return due


def checked(db: DB, src, at, status, ok=True, checkpoint=None, due=None):
    cadence = scopes(db, at).get(src, 10)
    db.run(
        """insert into poll(source,at,status,ok,due,checkpoint) values (:s,:t,:st,:ok,:due,:cp)""",
        s=src,
        t=at,
        st=status,
        ok=ok,
        due=due or next_check(src, at, cadence),
        cp=checkpoint,
    )


def price_context(rows, session):
    prev = previous_session(session)
    bars = [next((r for r in rows if r["period"] == d), None) for d in (session, prev)]
    result = {
        "session": str(session),
        "previous_session": str(prev),
        "ids": [str(b["id"]) for b in bars if b],
    }
    if any(not b or b["kind"] != "bar" for b in bars):
        return {**result, "gap": "Missing daily bar for " + str(session if not bars[0] else prev)}
    a, b = bars
    assert a and b
    return {
        **result,
        "close": a["data"]["close"],
        "change": str(pct(a["data"]["adjClose"], b["data"]["adjClose"])),
    }


def coverage(db: DB, at, *, known=None):
    known = known or at
    names = {}
    starts: dict[str, datetime] = {}
    for q, w in active(db, known):
        watch = w["spec"]
        for issuer in [watch["issuer"], *watch["peers"]]:
            names["sec:" + issuer["cik"]] = issuer["name"]
        for src in sources(watch):
            starts[src] = min(starts.get(src, at), max(q["at"], w["at"]))
    for src, cadence in scopes(db, known).items():
        polls = db.all(
            "select * from poll where source=:s and at<=:t order by at desc,seq desc limit 2",
            s=src,
            t=known,
        )
        last = polls[0] if polls else {}
        success = db.one(
            "select at,checkpoint,status from poll where source=:s and ok and at<=:t order by at desc,seq desc",
            s=src,
            t=known,
        )
        rows = observations(db, src, known)
        minutes = interval(src, at, cadence)
        gap = None
        context = None
        if src.startswith("etf:"):
            context = price_context(rows, expected(at))
            gap = context.get("gap")
            if not gap and success.get("status", "").startswith("Missing expected"):
                gap = success["status"]
                context = {"session": context["session"], "ids": [], "gap": gap}
        pending_late = False
        if src.startswith("sec:") and rows:
            # A new notice can block either side of the current comparison.
            latest: dict = {}
            for row in rows:
                if (
                    row["period"] == rows[0]["period"]
                    or 357 <= (rows[0]["period"] - row["period"]).days <= 373
                ):
                    latest.setdefault(row["period"], row)
            for row in latest.values():
                if row["kind"] == "notice":
                    gap = "Pending structured facts"
                    pending_late |= at >= next_check(
                        src, next_check(src, row["recorded"], cadence), cadence
                    )
        due = last.get("due", starts[src])
        if last and last["ok"]:
            due = min(last["due"], next_check(src, last["at"], cadence))
        second = next_check(src, due, cadence)
        overdue = at >= (second if last else next_check(src, second, cadence))
        failed = not last.get("ok")
        status = "overdue" if overdue else last.get("status", "awaiting check")
        if gap and not failed and not overdue:
            status = gap
        yield dict(
            source=src,
            name=names.get(src, src[4:]),
            attempt=last.get("at"),
            success=success.get("at"),
            newest=rows[0]["period"] if rows else None,
            status=status,
            delay="After close · 17:30 ET" if context else f"Every {minutes} min",
            due=due,
            gap=gap,
            price=context,
            healthy=not (failed or gap or overdue),
            overdue=overdue,
            alert=overdue
            or pending_late
            or (
                len(polls) == 2
                and (
                    all(not p["ok"] for p in polls)
                    or (
                        gap
                        and context is not None
                        and all(p["at"].astimezone(PACIFIC).date() >= expected(at) for p in polls)
                        and all(p["status"].startswith("Missing") for p in polls)
                    )
                )
            ),
        )


def incidents(db: DB, at):
    for item in coverage(db, at):
        src = item["source"]
        if item["alert"]:
            row = db.one(
                """insert into incident(source,opened,reason) values(:s,:at,:r)
                on conflict do nothing returning id""",
                s=src,
                at=at,
                r=item["status"],
            )
            if row:
                notify(db, at, "open:" + str(row["id"]), "Coverage interrupted · " + src)
        elif item["healthy"]:
            row = db.one(
                "update incident set closed=:t where source=:s and closed is null returning id",
                s=src,
                t=at,
            )
            if row:
                notify(db, at, "close:" + str(row["id"]), "Coverage restored · " + src)
