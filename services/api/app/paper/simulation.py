"""Deterministic offline monthly experiment. No database, network or ambient clock."""

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal as D
from decimal import localcontext

from ..core import clean, digest, market, next_session, session_open
from .inputs import Snapshot, signal
from .ledger import InvalidRun, Ledger
from .rules import hydrate

POLICIES = ("higher", "lower", "model")
PATHS = (*POLICIES, "delayed", "discretionary")


def opportunities(history, m):
    if m["forward"]:
        for card in m["cards"]:
            if digest(card["body"]) != card["digest"]:
                raise InvalidRun("Changed proposal")
            body = card["body"]
            yield dict(
                day=card["day"],
                ready=card["at"],
                status=body["status"],
                invalidated=card["invalidated"],
                signal=body.get("signal"),
                reason=body["reason"],
                decisions=card["decisions"],
                expired=card["day"] in m["expired"],
            )
        return
    if history.vintage == "observed":
        # The opening observation establishes a baseline only.
        return
    months = hydrate(clean(history.info()))["months"]
    for index, (day, row) in enumerate(sorted(months.items())):
        if not m["spec"]["start"] <= day <= m["spec"]["end"]:
            continue
        d = date.fromisoformat(day)
        try:
            if row["ready"] >= market.close(next_session(d)):
                raise ValueError("Publication missed review window")
            feature = signal(months, d, row["ready"])
        except ValueError as exc:
            yield dict(day=day, status="blocked", reason=str(exc), warmup=index < 9)
            continue
        yield clean(
            dict(
                day=day,
                ready=row["ready"],
                signal=feature,
                status="action",
                decisions=[],
                expired=False,
            )
        )


def orders(signals, path, delay, forward):
    close = path in ("delayed", "discretionary")
    orders: dict = {}
    index = 0
    for n, s in enumerate(signals):
        if s["status"] not in ("action", "watch", "hold"):
            continue
        index += 1
        day = date.fromisoformat(s["day"])
        ready = datetime.fromisoformat(s["ready"])
        sector = D(s["signal"]["sector"])
        if path == "higher":
            sector = D(".20")
        if path == "lower":
            sector = D(".15")
        if path == "discretionary":
            if not forward:
                if index % 3 == 0:
                    continue
            else:
                if not s["decisions"]:
                    continue
                event = s["decisions"][-1]
                if event["choice"] not in ("resize", "follow"):
                    continue
                ready = max(ready, datetime.fromisoformat(event["confirmed"]))
                if event["choice"] == "resize":
                    sector = D(event["body"]["target_weight"])
        fill = next_session(day)
        if close:
            if market.close(fill) <= ready:
                continue
        elif session_open(fill) <= ready:
            fill = next_session(fill)
        if delay:
            fill = next_session(fill)
        # A superseding review cancels only unexecuted work. Never replace a posted fill.
        at = market.close(fill) if close else session_open(fill)
        if s.get("invalidated") and datetime.fromisoformat(s["invalidated"]) <= at:
            continue
        if (
            n + 1 < len(signals)
            and signals[n + 1]["day"] == s["day"]
            and datetime.fromisoformat(signals[n + 1]["ready"]) < at
        ):
            continue
        if any(source == day for source, _ in orders.values()):
            continue
        orders[fill] = (day, sector)
    return orders


def run(manifest, history, tape):
    with localcontext() as ctx:
        ctx.prec = 44
        return calculate(manifest, history, tape)


def calculate(m, h, tape):
    spec = m["spec"]
    forward = m["forward"]
    if spec["lookthrough"]:
        raise InvalidRun("Required fund overlap data unavailable")
    signals = list(opportunities(h, m))
    actions: dict = defaultdict(list)
    observed = {}
    cash = D(spec["capital"])
    qty = [D(0)] * 3
    due = D(0)
    unchanged = True
    if forward:
        snap = Snapshot.model_validate(m["opening"])
        if snap.pending or snap.unsettled:
            raise InvalidRun("Resolve outstanding activity before forward simulation")
        cash = snap.available
        qty = [next((p.quantity for p in snap.positions if p.asset == a), D(0)) for a in h.universe]
        start = next(s["day"] for s in signals if s["status"] != "blocked")
        # First recorded raw tape wins. Revised signals are separate. Paid event
        # corrections enter the tape as dated, linked adjustments.
        by_day = {}
        for ref in m["tape"]:
            source = tape[ref["digest"]]
            if source.revision < h.revision:
                unchanged &= source.bars == h.bars[: len(source.bars)]
                # Keep corrected signals, but never join old quantities to a
                # restated price/action basis or silently drop a revised flow.
                prior_actions = [a for a in h.actions if a.day <= source.bars[-1].day]
                if source.actions != prior_actions or any(
                    (old.open, old.close, old.flow) != (new.open, new.close, new.flow)
                    for old, new in zip(source.bars, h.bars, strict=False)
                    if str(old.day) >= start
                ):
                    raise InvalidRun("Revised economic history requires a separate study")
            seen = datetime.fromisoformat(ref["confirmed"])
            fresh = set()
            for b in source.bars:
                if str(b.day) >= start and b.day not in by_day:
                    by_day[b.day] = b
                    observed[b.day] = seen
                    fresh.add(b.day)
            for a in source.actions:
                if a.day in fresh:
                    actions[a.day].append(a)
        bars = list(by_day.values())
    else:
        bars = [b for b in h.bars if spec["start"] <= str(b.day) <= spec["end"]]
        for b in bars:
            observed[b.day] = h.ready(b)
        for a in h.actions:
            actions[a.day].append(a)
    if not bars or forward and str(bars[0].day) != start:
        raise InvalidRun("Opening session unavailable")
    paths = {}
    metrics = {}
    cells = []
    for bp in (5, 0, 20):
        for delay in (0, 1):
            base = bp == 5 and not delay
            for name in PATHS if base else POLICIES:
                orders_for_path = orders(signals, name, delay, forward)
                book = Ledger(h.universe, cash, qty, due)
                for i, b in enumerate(bars):
                    if i:
                        book.begin(b.day, actions[b.day])
                        if b.day in orders_for_path:
                            _, target = orders_for_path[b.day]
                            book.rebalance(
                                b,
                                name in ("delayed", "discretionary"),
                                target,
                                D(bp) / 10000,
                                spec,
                                observed[b.day],
                            )
                    book.mark(b, opening=i == 0)
                stats = book.metrics()
                if base:
                    metrics[name] = stats
                    paths[name] = dict(events=book.events, values=book.values)
                if name in POLICIES:
                    cells.append(dict(policy=name, bp=bp, delay=delay, metrics=stats))
    last = {s["day"]: s for s in signals}
    eligible = sum(s["status"] != "blocked" for s in last.values())
    gaps = any(s["status"] == "blocked" and not s.get("warmup") for s in last.values())
    comparisons: dict = {}
    model = metrics["model"]
    for ref in POLICIES[:2]:
        other = metrics[ref]
        if gaps or eligible < 12 or model["growth"] is None or model["blocked"] or other["blocked"]:
            comparisons[ref] = None
        else:
            reduction = other["drawdown"] - model["drawdown"]
            loss = other["growth"] - model["growth"]
            comparisons[ref] = dict(
                reduction=reduction,
                loss=loss,
                met=reduction >= D(spec["downside"]) and loss <= D(spec["sacrifice"]),
            )
    expired = sum(
        s.get("expired", False)
        and s["status"] == "action"
        and not s.get("invalidated")
        and not any(e["choice"] != "defer" for e in s["decisions"])
        for s in last.values()
    )
    if None in comparisons.values():
        verdict = "insufficient"
    elif all(r["met"] for r in comparisons.values()):
        verdict = "met"
    else:
        verdict = "rejected"
    summary = dict(
        verdict=verdict,
        unchanged=unchanged,
        metrics=metrics,
        comparisons=comparisons,
        start=bars[0].day,
        end=bars[-1].day,
        sample="prospective" if forward else spec["sample"],
        vintage=h.vintage,
        eligible=eligible,
        expired=expired,
        blocked=len(last) - eligible,
        returns=len(bars) - 1,
        decisions=digest(signals),
        ledger=digest(paths),
        measurement=digest([metrics, cells, comparisons]),
    )
    return clean(dict(summary=summary, paths=paths, cells=cells, signals=signals))
