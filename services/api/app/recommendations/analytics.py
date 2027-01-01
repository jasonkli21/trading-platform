"""Dollars and fractions throughout. Costs enter through funded cash exactly once."""

from collections import defaultdict
from decimal import Decimal as D
from itertools import combinations, pairwise
from statistics import mean, stdev
from typing import Literal

from pydantic import Field, StrictInt

from ..config import Spec
from ..core import previous_session
from ..paper.examples import FUNDS
from ..paper.rules import allocate
from .inputs import check


class Options(Spec):
    chips_bp: StrictInt = Field(default=1200, ge=0, le=2000)
    shock_bp: StrictInt = Field(default=-3000, ge=-10000, le=10000)
    rate_bp: StrictInt = Field(default=200, ge=-1000, le=1000)
    choice: Literal["resize", "follow", "defer", "skip"] = "resize"


def exposure(file, values, cash, unsettled=D(0)):
    nav = sum(values) + cash + unsettled
    check(nav > 0 and min(*values, cash, unsettled) >= 0)
    funds = dict(zip(FUNDS, values, strict=True))
    issuers: dict[str, dict] = defaultdict(dict)
    sectors: dict[str, D] = defaultdict(D)
    countries: dict[str, D] = defaultdict(D)
    chips: dict[str, D] = defaultdict(D)
    weights: dict[str, dict] = defaultdict(dict)
    for r in file.rows:
        value = funds[r.fund] * D(r.weight)
        sectors[r.sector] += value
        if r.sector == "chips":
            chips[r.fund] += value
        if r.sector in ("bills", "unknown"):
            continue
        countries[r.country] += value
        issuers[r.issuer][r.fund] = value
        weights[r.issuer][r.fund] = D(r.weight)
    totals = {i: sum(p.values(), D(0)) for i, p in issuers.items()}
    shared = {i: min(p.values()) for i, p in weights.items() if len(p) == 2}
    equity = sum(totals.values(), D(0))
    unknown = sectors["unknown"]
    check(
        sum(sectors.values()) + cash + unsettled == nav
        and equity == sum(countries.values()) == nav - cash - unsettled - unknown - sectors["bills"]
    )
    rank = None
    if equity and not unknown:
        top = sorted(totals, key=lambda i: (-totals[i], i))[:5]
        hhi = sum((v / equity) ** 2 for v in totals.values())
        rank = dict(
            top=top,
            largest=totals[top[0]] / equity,
            five=sum(totals[i] for i in top) / equity,
            hhi=hhi,
            effective=1 / hhi,
        )
    return dict(
        nav=nav,
        cash=cash,
        funds=funds,
        direct={k: v / nav for k, v in funds.items()},
        chips=chips,
        chip_weight=sectors["chips"] / nav,
        sectors=sectors,
        countries=countries,
        equity=equity,
        issuers=issuers,
        totals=totals,
        shared=shared,
        overlap=sum(shared.values(), D(0)),
        shared_usd=sum((totals[i] for i in shared), D(0)),
        rank=rank,
        coverage=1 - unknown / nav,
        **({"unsettled": unsettled} if unsettled else {}),
    )


def statistics(returns, days):
    peak = wealth = D(1)
    high = start = end = days[0]
    loss = D(0)
    for day, r in zip(days[1:], returns, strict=True):
        wealth *= 1 + r
        if wealth > peak:
            peak, high = wealth, day
        if 1 - wealth / peak > loss:
            loss, start, end = 1 - wealth / peak, high, day
    return dict(
        vol=stdev(returns) * D(252).sqrt(), loss=loss, peak=start, trough=end, net=wealth - 1
    )


def correlation(a, b):
    x, y = mean(a), mean(b)
    den = stdev(a) * stdev(b) * (len(a) - 1)
    return sum((u - x) * (v - y) for u, v in zip(a, b, strict=True)) / den if den else None


def window(h, day, at):
    days = [day]
    for _ in range(60):
        days.insert(0, previous_session(days[0]))
    bars = {b.day: b for b in h.bars if h.ready(b) <= at}
    gaps = [d for d in days if d not in bars]
    info = dict(
        days=days,
        gaps=gaps,
        eligible=sum(a in bars and b in bars for a, b in pairwise(days)),
        correlations={},
    )
    if gaps:
        return info, {}
    actions = {(a.day, a.asset): a for a in h.actions}
    returns: dict[str, list] = defaultdict(list)
    for a, b in pairwise(days):
        for i, f in enumerate(FUNDS):
            before, after = bars[a].close[i], bars[b].close[i]
            if i == 1 and h.basis == "single-vintage-total-return":
                before, after = bars[a].level, bars[b].level
            elif event := actions.get((b, f)):
                check(event.kind in ("split", "dividend"))
                after = after * event.value if event.kind == "split" else after + event.value
            returns[f].append(after / before - 1)
    info["correlations"] = {
        a + "/" + b: correlation(returns[a], returns[b]) for a, b in combinations(FUNDS, 2)
    }
    return info, returns


def compare(snap, spec, marks, sector, file, h, day, at, options):
    info, series = window(h, day, at)
    cases = []
    baseline: dict = {}
    for name, target in [
        ("Unchanged", None),
        ("Resize", D(options.chips_bp) / 10000),
        ("Rule", sector),
    ]:
        plan = allocate(snap, marks, sector if target is None else target, spec)
        nav = plan["nav"]

        def mix(key, cash, unsettled=D(0), plan=plan):
            return exposure(file, [leg[key] for leg in plan["legs"]], cash, unsettled)

        if target is None:
            ideal = funded = mix("current", snap.available, snap.unsettled)
        else:
            ideal = mix("target", D(0))
            # Non-netted sales remain assets but cannot fund purchases.
            unsettled = plan["other"] + (D(0) if plan["netting"] else plan["sale_net"])
            funded = mix("after", plan["free"], unsettled)
            check(funded["nav"] == nav - plan["cost"])
        risk = None
        if series:
            daily = [sum(funded["direct"][k] * v[i] for k, v in series.items()) for i in range(60)]
            risk = statistics(daily, info["days"])
        impacts = {}
        for key, x in [("ideal", ideal), ("funded", funded)]:
            losses = {}
            for event, value, bp in [
                ("sector", x["sectors"]["chips"], options.shock_bp),
                ("rebound", x["sectors"]["chips"], 2000),
                ("wrapper", x["funds"]["CHIPS"], options.shock_bp),
                ("rates", x["sectors"]["bills"], -D(".25") * options.rate_bp),
            ]:
                if event in ("sector", "rebound") and x["coverage"] < 1:
                    continue
                shock = value * bp / 10000
                delta = x["nav"] + shock - nav
                if target is None:
                    baseline[key, event] = delta
                ref = baseline.get((key, event))
                losses[event] = dict(
                    covered=value,
                    shock=shock,
                    delta=delta,
                    fraction=delta / nav,
                    end=nav + delta,
                    difference=delta - ref if ref is not None else None,
                    months=[shock] * 3 if event == "rates" else [],
                )
            impacts[key] = losses
        cases.append(
            dict(
                name=name,
                ideal=ideal,
                funded=funded,
                plan=plan if target is not None else None,
                risk=risk,
                impacts=impacts,
                turnover=sum(abs(leg["feasible"]) for leg in plan["legs"]) / nav
                if target is not None
                else D(0),
            )
        )
    return dict(window=info, cases=cases)
