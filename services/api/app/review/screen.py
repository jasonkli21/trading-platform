"""Session-bound discovery. No price fallback across gaps or adjustment vintages."""

from datetime import date
from decimal import Decimal as D

from ..config import Watchlist, save
from ..core import clean, market, previous_session
from ..paper.journal import found, match, require
from .history import append, head, instant, now


def universe():
    return dict(
        basis="Owner-approved fictional liquidity sample · incomplete before August 3",
        effective="2026-08-03",
        through="2026-08-07",
        rule="sector spread v1",
        forms={"8-K": ["2.02", "2.05"], "10-Q/A": ["revenue"]},
        members=[
            dict(
                id=f"I{i:02}",
                cik=str(9999999910 + i),
                symbol=f"LAB{i}",
                proxy="FABX" if i < 6 else "POWER",
                start="2026-08-03",
                end="2026-08-06" if i in (10, 11) else None,
                exit="delisted" if i == 11 else "removed" if i == 10 else None,
                rename={"day": "2026-08-05", "symbol": "WEST"} if i == 2 else None,
            )
            for i in range(12)
        ],
    )


def sample(day):
    prev = str(previous_session(date.fromisoformat(day)))
    prices: dict = {
        k: dict(
            days=[prev, day], closes=["100", "102"], basis="synthetic-adjusted/v1", actions=True
        )
        for k in ["FABX", "POWER", *(f"I{i:02}" for i in range(10))]
    }
    filings: dict = {f"I{i:02}": [] for i in range(11)}
    if day == "2026-08-04":
        prices["I00"]["closes"][1] = "105"
        for i in (0, 10):
            filings[f"I{i:02}"] = [
                dict(revision=f"SYN-{i}-1", form="8-K", item="2.02", session=day)
            ]
    return dict(day=day, prices=prices, filings=filings)


def spread(pair, proxy, day):
    for row in (pair, proxy):
        if (
            not row
            or not row["actions"]
            or row["basis"] != "synthetic-adjusted/v1"
            or row["days"] != [str(previous_session(day)), str(day)]
        ):
            return None
        if len(row["closes"]) != 2 or any(not D(n).is_finite() or D(n) <= 0 for n in row["closes"]):
            return None
    a, b = map(D, pair["closes"])
    c, d = map(D, proxy["closes"])
    return (b * c - a * d) * 100 / (a * c)


def evaluate(p):
    spec, tape = p["spec"], p["tape"]
    day = tape["day"]
    session = date.fromisoformat(day)
    require(
        market.is_session(session)
        and market.close(session) <= instant(p["known"])
        and spec["effective"] <= day <= spec["through"],
        "Session incomplete",
    )
    rows = []
    counts = {
        k: dict(searched=len(spec["members"]), eligible=0, checked=0, missing=0, flagged=0)
        for k in ("prices", "filings")
    }
    for m in spec["members"]:
        if day < m["start"] or m["end"] and day >= m["end"]:
            continue
        key = m["id"]
        reasons = []
        value = spread(tape["prices"].get(key), tape["prices"].get(m["proxy"]), session)
        reports = tape["filings"].get(key)
        hits = sorted(
            {
                r["form"] + " · " + r["item"] + " · " + r["revision"]
                for r in reports or []
                if r["session"] == day and r["item"] in spec["forms"].get(r["form"], [])
            }
        )
        if value is not None and abs(value) >= 3:
            reasons.append(f"{value:+.2f} pp vs {m['proxy']}")
        for source, available, hit in (
            ("prices", value is not None, bool(reasons)),
            ("filings", reports is not None, bool(hits)),
        ):
            count = counts[source]
            count["eligible"] += 1
            count["checked" if available else "missing"] += 1
            count["flagged"] += int(hit)
        if reasons or hits:
            rename = m["rename"]
            symbol = rename["symbol"] if rename and day >= rename["day"] else m["symbol"]
            rows.append(
                dict(
                    id=key,
                    cik=m["cik"],
                    symbol=symbol,
                    reasons=reasons + hits,
                    spread=value,
                    proxy=m["proxy"],
                )
            )
    rows.sort(key=lambda r: (-len(r["reasons"]), -abs(r["spread"] or 0), r["id"]))
    return clean(dict(day=day, counts=counts, candidates=rows, basis=spec["basis"]))


def choose(db, name, ident, expected, choice, reason):
    at = now(db)
    run = found(head(db, "screen", name))
    candidate = found(
        next((r for r in run["body"]["output"]["candidates"] if r["id"] == ident), None)
    )
    prior = head(db, "choice", ident)
    match(prior.get("rev", 0), expected)
    require(not prior or prior["body"]["action"] != "add", "Already added")
    require(
        choice in ("dismiss", "snooze", "add") and (choice != "dismiss" or reason.strip()),
        "Give a dismissal reason",
        422,
    )
    from datetime import timedelta

    body = dict(
        action=choice,
        reason=reason,
        run=name,
        until=at + timedelta(days=7) if choice == "snooze" else None,
    )
    if choice == "add":
        # Independent watch. An off-list issuer must not silently join the peer denominator.
        row = save(
            db,
            at,
            "watchlist",
            Watchlist.model_validate(
                dict(
                    title=candidate["symbol"] + " · discovery",
                    issuer=dict(name=candidate["symbol"], cik=candidate["cik"]),
                    peers=[],
                    funds=[candidate["proxy"]],
                )
            ),
        )
        body.update(watch=row["id"], effective=at)
    return append(db, "choice", ident, body)
