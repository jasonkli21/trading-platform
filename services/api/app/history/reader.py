"""Phase 7 entry point. One independent knowledge boundary per decision."""

from datetime import date, datetime
from decimal import Decimal as D
from decimal import localcontext
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, model_validator

from ..config import Spec
from ..core import DB, clean, digest, iso, market, session_open
from ..integrations.policy import need
from .corpus import ASSETS, CATALOG, END, MINUTE, START, days
from .intake import guard, load
from .metrics import financial, growth, market_metrics, ratio


class Decision(Spec):
    day: date = Field(ge=START, le=END)
    cutoff: AwareDatetime
    mode: Literal["observed", "reconstructed", "latest"] = "reconstructed"
    start: date = START
    calendar: Literal["XNYS"] = "XNYS"
    frequency: Literal["day", "minute"] = "day"
    source: Literal["fictional files"] = "fictional files"
    basis: Literal["raw-actions"] = "raw-actions"
    missing: Literal["block"] = "block"
    instrument: str | None = None
    metrics: list[Annotated[str, Field(pattern=r"^[a-zA-Z0-9_]{1,48}$")]] = Field(
        default_factory=list, max_length=80
    )
    windows: tuple[int, int] = (20, 60)

    @model_validator(mode="after")
    def valid(self):
        if (
            not START <= self.start <= self.day
            or not 2 <= self.windows[0] < self.windows[1] <= 252
            or self.instrument not in [None, *ASSETS]
        ):
            raise ValueError("Invalid range, windows or instrument")
        return self


def select(data, q):
    chunks, rows = data
    selected: dict = {}
    visible = {k: datetime.fromisoformat(v["visible"]) for k, v in chunks.items()}
    for r in rows:
        if r["entity"] == "loopback" or r["day"] > q.day:
            continue
        ready = r["published"]
        if q.mode == "observed":
            ready = max(ready, visible[r["chunk"]])
        if q.mode != "latest" and ready > q.cutoff:
            continue
        key = r["entity"], r["series"], r["day"]
        prior = selected.get(key)
        need(not prior or prior["published"] != r["published"], "Ambiguous revision")
        if not prior or prior["published"] < r["published"]:
            selected[key] = r | dict(ready=ready)
    return selected


def macro(selected, day):
    out: dict = {}
    for k in CATALOG:
        rows = sorted((d, r) for (a, t, d), r in selected.items() if a == k and t == "macro")
        if not rows:
            continue
        d, r = rows[-1]
        age = (day - d).days
        value = r["body"]["value"]
        v = D(value) if value is not None and age <= (225 if k == "GDP" else 80) else None
        out[k] = v
        out[k + "_age_days"] = age
        if len(rows) > 1 and v is not None:
            prior = (
                selected.get((k, "macro", d.replace(year=d.year - 1)))
                if k == "CPI"
                else rows[-2][1]
            )
            if prior and prior["body"]["value"] is not None:
                p = D(prior["body"]["value"])
                if k == "CPI":
                    out["inflation_yoy"] = growth(v, p)
                elif CATALOG[k] == "%":
                    out[k + "_change_bp"] = (v - p) * 100
                else:
                    out[k + "_change"] = v - p
    if out.get("10Y") is not None and out.get("2Y") is not None:
        out["slope_bp"] = (out["10Y"] - out["2Y"]) * 100
    return out


def unit(k):
    if k in CATALOG:
        return CATALOG[k]
    if k.endswith("_bp"):
        return "bp"
    if k.endswith("_pp"):
        return "pp"
    if k.endswith("_days"):
        return "days"
    if k in ("shares", "diluted"):
        return "M shares"
    if k.startswith("volume"):
        return "shares"
    if k in ("eps", "close"):
        return "USD/share"
    if (
        k.removeprefix("ttm_")
        in "sales gross operating income ocf capex cash short long equity assets liabilities debt net_debt market_cap prior original_prior fcf".split()
    ):
        return "USD M"
    if k == "recovery_index":
        return "session index"
    if k.endswith("_change") and k[:-7] in CATALOG:
        return CATALOG[k[:-7]]
    return "ratio"


def display(v):
    return (
        format(v.quantize(D(".00000001")), "f").rstrip("0").rstrip(".")
        if isinstance(v, D)
        else str(v)
        if v is not None
        else None
    )


def calculate(data, q):
    with localcontext() as ctx:
        ctx.prec = 44
        return _calculate(data, q)


def _calculate(data, q):
    selected = select(data, q)
    ds = [d for d in days() if q.start <= d <= q.day]
    bars = {a: [selected.get((a, "daily", d), {}).get("body") for d in ds] for a in ASSETS}
    context = macro(selected, q.day)
    members = []
    symbols = set()
    eligible = observed = excluded = unresolved = 0
    for a in ASSETS:
        mappings = sorted((d, r) for (e, k, d), r in selected.items() if e == a and k == "listing")
        if not mappings:
            unresolved += 1
            continue
        effective, listing = mappings[-1]
        info = listing["body"]
        status = info["status"]
        reasons = []
        if status == "active":
            need(info["symbol"] not in symbols, "Ambiguous XNYS symbol")
            symbols.add(info["symbol"])
            eligible += 1
        else:
            excluded += 1
            reasons.append("missing delisting payoff" if status == "delisted" else status)
        filings = [
            r
            for d, r in sorted(
                (d, r) for (e, k, d), r in selected.items() if e == a and k == "filing"
            )
        ][-5:]
        bs = bars[a]
        dates = ds
        if status == "outside":
            dates, bs = [], []
        elif status in ("delisted", "suspended"):
            dates = [d for d in ds if d < effective]
            bs = bs[: len(dates)]
        elif status == "active":
            first_active = next(d for d, r in mappings if r["body"]["status"] == "active")
            dates = [d for d in ds if d >= first_active]
            bs = bs[len(ds) - len(dates) :]
        gaps = [str(d) for d, b in zip(dates, bs, strict=True) if not b or "close" not in b]
        values: dict = {}
        if q.frequency == "minute" and status == "active":
            start = session_open(q.day) if market.is_session(q.day) else None
            dates = (
                []
                if not start
                else [
                    start + i * MINUTE for i in range(int((market.close(q.day) - start) / MINUTE))
                ]
            )
            minute = [selected.get((a, "minute/" + d.strftime("%H%M"), q.day)) for d in dates]
            gaps = [iso(d) for d, r in zip(dates, minute, strict=True) if not r]
            if minute and minute[-1]:
                values["close"] = D(minute[-1]["body"]["close"])
        elif status == "active":
            offset = len(ds) - len(bs)
            values = market_metrics(
                bs,
                bars["WORLD"][offset:],
                bars["GRID" if info["sector"] == "power" else "CHIP"][offset:],
                q.windows,
            )
            if filings:
                values.update(financial(clean(filings), values.get("close")))
                if filings[-1]["body"].get("missing"):
                    reasons.append(filings[-1]["body"]["missing"])
                elif "ttm_sales" not in values:
                    reasons.append("incomplete trailing periods")
            elif info["kind"] == "equity":
                reasons.append("no eligible filing")
            else:
                reasons.append("fund statements unsupported")
        if gaps:
            reasons.append("missing sessions" if q.frequency == "day" else "missing minutes")
        if not dates and status == "active":
            reasons.append("no regular session")
        if status == "active" and values.get("close") is not None:
            observed += 1
        if q.instrument and a != q.instrument:
            continue
        values.update(context)
        if status == "active" and q.frequency == "day":
            for w in q.windows:
                if len(bs) < w + 1:
                    reasons.append(f"need {w + 1} closes")
                elif f"return_{w}" not in values:
                    reasons.append(f"gap in {w}-session return")
        if q.metrics:
            reasons.extend("unavailable: " + k for k in q.metrics if values.get(k) is None)
            values = {k: values.get(k) for k in q.metrics}
        refs = [
            r
            for (e, k, d), r in selected.items()
            if (e in (a, "WORLD", "GRID" if info["sector"] == "power" else "CHIP") or e in CATALOG)
            and (k != "daily" or d >= q.start)
        ]
        members.append(
            dict(
                **info,
                effective=effective,
                eligible_at=max(r["ready"] for r in refs),
                inputs=digest(sorted(r["ref"] for r in refs)),
                listing=listing["ref"],
                filing=filings[-1]["ref"] if filings else None,
                expected=len(dates),
                valid=len(dates) - len(gaps),
                coverage=display(ratio(D(len(dates) - len(gaps)), len(dates))) if dates else None,
                gaps=gaps[:5],
                reasons=reasons,
                values={k: display(v) for k, v in values.items()},
            )
        )
    refs = sorted(r["ref"] for r in selected.values())
    return clean(
        dict(
            origin="synthetic",
            request=q.model_dump(),
            formula="history/1",
            eligible=eligible,
            observed=observed,
            excluded=excluded,
            unresolved=unresolved,
            members=members,
            units={k: unit(k) for m in members for k in m["values"]},
            inputs=refs,
            snapshot=digest([q.model_dump(), refs]),
        )
    )


def panel(engine, s, decisions):
    need(0 < len(decisions) <= 32, "Page limit")
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read, read only")
        guard(db, s)
        data = load(db, s, audit=True)
        guard(db, s)
    return [calculate(data, q) for q in sorted(decisions, key=lambda q: (q.day, q.cutoff))]
