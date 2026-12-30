"""Shared allocation and funding. Negative amounts are sales."""

from datetime import datetime, timedelta
from decimal import ROUND_DOWN
from decimal import Decimal as D

from ..core import market, next_session, session_open
from .inputs import Snapshot, signal

LOT = D(".000001")
FEE = D(".0005")
POLICY = dict(
    question="Does monthly timing reduce drawdown within the growth budget?",
    rationale="Weak relative trend may persist.",
    contrary="A rebound may favor staying invested. Lower constant exposure may suffice.",
    rule="Ten consecutive completed sector total-return levels. Strictly above their mean selects 20%, otherwise 10%.",
    controls="80% broad. Fixed sector weights 20% and 15%. Remainder in bills.",
    funding="Fully funded USD, lot 0.000001 rounded toward zero. Reserve pending buys plus fees. No pending sale credit.",
    limits="Direct target caps 80/20/20%, gross turnover up to 110% per rebalance. No overlapping exposure data.",
    timing="XNYS final close plus publication lag. First later open vs following session close proxy. Monthly drift rebalance.",
    freshness="Same month-end close. Snapshot including pending activity within 24h of signal close. Expires next close.",
    cost="5 bp each side including entry. Stress 0/5/20 bp and one additional session.",
    objective="Compare drawdown reduction and annualized net growth loss against BOTH controls. Require 252 returns, 12 eligible months and no missed evaluations after warm-up.",
    script="Historical discretionary path skips every third signal. No observed attribution.",
    accounting="Daily raw close. Ex before trade, payment then split. External deposits after close. Strict sales settle next session.",
)


def size(
    universe, qty, marks, cash, other, pending, sector, fee=FEE, netting=True, lookthrough=False
):
    if lookthrough:
        raise ValueError("Required fund overlap data unavailable")
    if not D(0) <= sector <= D(".20"):
        raise ValueError("Sector target must be between 0 and 20%")
    weights = [D(".8"), sector, D(".2") - sector]
    nav = cash + other + sum(q * p for q, p in zip(qty, marks, strict=True))
    if nav <= 0:
        raise ValueError("No positive portfolio value")
    reserved = sum(max(v, 0) for v in pending) * (1 + fee)
    if reserved > cash:
        raise ValueError("Outstanding purchases exceed free cash")
    legs = []
    for i, name in enumerate(universe):
        value = qty[i] * marks[i]
        committed = value + pending[i]
        if committed < 0:
            raise ValueError("Pending sale would short a position")
        desired = weights[i] * nav - committed
        if (pending[i] > 0 and desired < 0) or (pending[i] < 0 and desired > 0):
            raise ValueError("Resolve opposing pending activity first")
        legs.append(
            dict(
                asset=name,
                mark=marks[i],
                quantity=qty[i],
                current=value,
                pending=pending[i],
                weight=weights[i],
                target=weights[i] * nav,
                desired=desired,
            )
        )
    gross = sum(abs(leg["desired"]) for leg in legs)
    if gross + sum(abs(v) for v in pending) > nav * D("1.10"):
        raise ValueError("Gross turnover exceeds 110%")
    free = cash - reserved
    proceeds = D(0)
    requested = sum(max(leg["desired"], 0) for leg in legs)
    constraints = []
    if reserved:
        constraints.append("Pending purchases reserved")
    if min(pending) < 0:
        constraints.append("Pending sales unavailable")
    for side in (-1, 1):
        budget = free / (1 + fee)
        scale = min(D(1), budget / requested) if requested else D(1)
        if side == 1 and scale < 1:
            constraints.append("Cash and costs limit purchases")
        for i, leg in enumerate(legs):
            amount = leg["desired"]
            if (amount < 0) != (side < 0):
                continue
            raw = (amount if amount < 0 else amount * scale) / leg["mark"]
            units = raw.quantize(LOT, rounding=ROUND_DOWN)
            if raw != units and "Fractional lot" not in constraints:
                constraints.append("Fractional lot")
            trade = units * leg["mark"]
            cost = abs(trade) * fee
            if trade < 0:
                proceeds += -trade - cost
                if netting:
                    free += -trade - cost
            else:
                free -= trade + cost
            after = leg["current"] + trade + leg["pending"]
            if (
                free < 0
                or after < 0
                or qty[i] + units < 0
                or after > nav * weights[i] + leg["mark"] * LOT
            ):
                raise ValueError("Infeasible cash or position after rounding")
            leg.update(
                units=units,
                feasible=trade,
                after=after,
                fee=cost,
                shortfall=amount - trade,
                action="increase"
                if units > 0
                else "hold"
                if not units
                else "exit"
                if not after
                else "reduce",
            )
    if gross and not any(leg["units"] for leg in legs):
        raise ValueError("Insufficient funding or below minimum lot")
    return dict(
        nav=nav,
        legs=legs,
        free=free,
        reserved=reserved,
        available=cash,
        other=other,
        sale_net=proceeds,
        netting=netting,
        indicative_cost=gross * fee,
        cost=sum(leg["fee"] for leg in legs),
        constraints=constraints,
    )


def allocate(snapshot: Snapshot, marks, sector, spec):
    positions = {p.asset: p.quantity for p in snapshot.positions}
    outstanding = {p.asset: p.value for p in snapshot.pending}
    return size(
        snapshot.universe,
        [positions.get(a, D(0)) for a in snapshot.universe],
        list(map(D, marks)),
        snapshot.available,
        snapshot.unsettled,
        [outstanding.get(a, D(0)) for a in snapshot.universe],
        sector,
        netting=spec["netting"],
        lookthrough=spec["lookthrough"],
    )


def evaluate(info, snapshot, spec, stage, day, at, resize=None):
    close = market.close(day)
    expires = market.close(next_session(day))
    out = dict(status="blocked", reason="", expires=expires)
    if at < close:
        return dict(out, status="pending", reason="Waiting for the final close")
    try:
        feature = signal(info["months"], day, at)
        out.update(signal=feature, ready=at, marks=info["months"][str(day)]["close"])
        if abs(snapshot.as_of - close) > timedelta(hours=24) or snapshot.as_of > at:
            raise ValueError("Refresh holdings and activity within 24h of month-end close")
        if list(snapshot.universe) != list(info["universe"]):
            raise ValueError("Instrument mapping changed")
        plan = allocate(
            snapshot, out["marks"], feature["sector"] if resize is None else resize, spec
        )
        out.update(plan=plan)
        if snapshot.pending or snapshot.unsettled:
            raise ValueError("Resolve outstanding activity before paper review")
        if at >= expires:
            raise ValueError("Review window missed")
        if stage != "paper" or info["vintage"] == "latest":
            return dict(out, status="watch", reason="Research only")
        if not any(leg["units"] for leg in plan["legs"]):
            return dict(out, status="hold", reason="At target after commitments")
        first = next_session(day)
        if session_open(first) <= at:
            first = next_session(first)
        return dict(out, status="action", model_open=session_open(first))
    except ValueError as exc:
        return dict(out, reason=str(exc))


def hydrate(info):
    return dict(
        info,
        months={
            d: dict(r, ready=datetime.fromisoformat(r["ready"])) for d, r in info["months"].items()
        },
    )
