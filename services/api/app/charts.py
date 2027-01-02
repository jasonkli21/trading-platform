"""Bounded local display, using a single authorized inventory or study artifact."""

from datetime import date
from decimal import Decimal, localcontext
from typing import Literal

from fastapi import Query
from pydantic import AwareDatetime, BaseModel

from .core import DB, clean
from .history.corpus import ASSETS, END, START, days
from .history.intake import allowed, guard, load
from .history.metrics import financial
from .history.reader import Decision, display, select, share_basis
from .history.snapshots import generation, replay
from .integrations.policy import need
from .strategies import service
from .strategies.registry import Hash


class Observation(BaseModel):
    day: date
    value: str | None
    event: str
    source: str | None
    released: AwareDatetime | None
    confirmed: AwareDatetime | None
    fields: dict[str, str | None]


class Series(BaseModel):
    asset: str
    version: int
    prices: list[Observation]
    quarters: list[Observation]


class Mark(BaseModel):
    day: date
    nav: str
    drawdown: str
    cash: str
    receivable: str
    unsettled: str


class PathView(BaseModel):
    study: str
    artifact: str
    snapshot: str
    mode: str
    paths: dict[str, list[Mark]]
    decisions: dict[str, str]


def series(data, q, asset, version):
    chunks, _ = data
    need(generation(chunks) == version, "Inventory changed. Refresh the dated view.")
    for chunk in chunks.values():
        allowed(chunk["plan"], "display")
    chosen = select(data, q)

    def observation(day, r, value, event, fields):
        return dict(
            day=day,
            source=r.get("ref"),
            released=r.get("published"),
            confirmed=chunks[r["chunk"]]["visible"] if r else None,
            value=value,
            event=event,
            fields=fields,
        )

    mappings = sorted((d, r) for (a, k, d), r in chosen.items() if a == asset and k == "listing")
    need(mappings, "Listing unavailable")
    prices = []
    for day in [d for d in days() if q.start <= d <= q.day][-252:]:
        listing = next((r for d, r in reversed(mappings) if d <= day), None)
        if not listing or listing["body"]["status"] == "outside":
            continue
        info = listing["body"]
        if info["status"] != "active":
            prices.append(
                observation(day, listing, None, info["status"], {"symbol": info["symbol"]})
            )
            continue
        row = chosen.get((asset, "daily", day), {})
        bar = row.get("body", {})
        action = bar.get("action")
        event = (
            (action["kind"] + " " + action["value"])
            if action
            else ("Missing close" if "close" not in bar else "")
        )
        if listing["day"] == day:
            event += " Listing " + info["symbol"]
        prices.append(
            observation(
                day,
                row,
                bar.get("close"),
                event,
                dict(symbol=info["symbol"], listing=listing["ref"], open=bar.get("open")),
            )
        )
    filings = sorted((d, r) for (a, k, d), r in chosen.items() if a == asset and k == "filing")
    quarters = []
    with localcontext() as ctx:
        ctx.prec = 44
        for i, (day, row) in enumerate(filings):
            session = next((d for d in reversed(days()) if d <= day), None)
            mark = chosen.get((asset, "daily", session), {})
            close = mark.get("body", {}).get("close")
            issue = share_basis(chosen, asset, day, q.day)
            inputs = [r for _, r in filings[max(0, i - 4) : i + 1]]
            values = financial(clean(inputs), Decimal(close) if close and not issue else None)
            fields = {
                k: display(values.get(k))
                for k in (
                    "prior",
                    "operating_margin",
                    "pe",
                    "ps",
                    "shares",
                    "ttm_income",
                    "operating",
                )
            }
            fields.update(
                close=close,
                price_session=str(session),
                price_ref=mark.get("ref"),
                accession=row["body"].get("accession"),
                locator=row["body"].get("locator"),
                inputs=" · ".join(x["ref"] for x in inputs),
            )
            reason = (
                row["body"].get("missing")
                or issue
                or (
                    "P/E unavailable · check trailing income and price"
                    if values.get("pe") is None
                    else ""
                )
            )
            quarters.append(observation(day, row, display(values.get("sales")), reason, fields))
    return dict(asset=asset, version=version, prices=prices, quarters=quarters[-16:])


def mount(app, engine, s):
    @app.get("/v1/dashboard/series", response_model=Series)
    def market_series(
        day: date,
        cutoff: AwareDatetime,
        mode: Literal["reconstructed", "latest", "observed"],
        asset: str,
        version: int = Query(ge=0, lt=2**48),
        frozen: Hash | None = None,
    ):
        need(START <= day <= END and asset in ASSETS, "Unknown session or security")
        with engine.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read, read only")
            guard(db, s)
            q = Decision(day=day, cutoff=cutoff, mode=mode)
            if frozen:
                row = db.one("select * from history_snapshot where id=:i", i=frozen)
                need(row, "Unknown snapshot")
                data, pinned = replay(db, s, row)
                need(pinned == q, "Different snapshot selection")
            else:
                data = load(db, s, audit=True)
            result = series(data, q, asset, version)
            guard(db, s)
            return result

    @app.get("/v1/dashboard/paths/{ident}", response_model=PathView)
    def paths(ident: Hash):
        with service.read(engine, s) as db:
            row = service.get(db, ident)
            rule = service.check(db, row)
            for operation in ("display", "export", "process"):
                service.rights(db, row["snapshot"], operation)
            result = service.artifact(s, row)
            need(result["summary"].get("test") != "sealed", "Search test sealed")
            paths = {
                k: result["paths"][k] for k in row["protocol"]["paths"] if k in result["paths"]
            }
            need(
                1 < len(paths) <= 10 and all(len(p["values"]) <= 1024 for p in paths.values()),
                "Paths unavailable",
            )
            trace = paths[row["protocol"]["paths"][0]]["trace"]
            return dict(
                study=ident,
                artifact=row["result"],
                snapshot=row["snapshot"],
                mode=rule.mode,
                paths={name: p["values"] for name, p in paths.items()},
                decisions={r["day"]: r["status"] for r in trace},
            )
