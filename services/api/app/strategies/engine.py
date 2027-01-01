"""USD raw-price book. Reuse audited action/settlement transitions, generalize sizing and reconciliation."""

from collections import defaultdict
from decimal import ROUND_DOWN
from decimal import Decimal as D
from random import Random

from ..core import market, next_session, session_open
from ..paper.inputs import Action
from ..paper.ledger import InvalidRun, Ledger
from ..paper.rules import LOT
from .registry import decide, targets


def decision(rule, name, frame, n):
    x, trace = frame
    r = trace.copy()
    try:
        for a in rule.assets():
            if not x.get(a) or "close" not in x[a]:
                raise ValueError(
                    f"{a} missing eligible close or membership"
                    + (" — no local confirmation by cutoff" if rule.mode == "observed" else "")
                )
        if rule.family == "trend" and len(x["CHIP"].get("months", ())) != 10:
            raise ValueError("Need ten complete month ends")
        signal = decide(name, x, n, rule.rotation_share)
        r.update(signal, **targets(rule, signal))
        if r["limited"]:
            r["constraint"] = "Tactical caps applied. Excess funded in BILL."
        world = x["WORLD"]
        if "return_60" in world and "volatility_60" in world:
            r["regime"] = ("positive" if world["return_60"] > 0 else "negative or flat") + (
                " high" if world["volatility_60"] >= D(".12") else " low"
            )
    except ValueError as exc:
        r.update(status="blocked", reason=str(exc))
    return r


def plan(rule, book, marks, weights, bp):
    fee = D(bp) / 10000
    current = [q * p for q, p in zip(book.qty, marks, strict=True)]
    nav = book.cash + book.receivable + book.due + sum(current)
    desired = [weights.get(a, 0) * nav - v for a, v in zip(book.assets, current, strict=True)]
    if sum(map(abs, desired)) > nav * rule.turnover / 100:
        raise ValueError("Turnover ceiling")
    free = book.cash
    requested = sum(max(v, 0) for v in desired)
    trades = []
    for side in (-1, 1):
        scale = min(D(1), free / (1 + fee) / requested) if requested else D(1)
        for i, v in enumerate(desired):
            if (v < 0) != (side < 0):
                continue
            price = marks[i]
            q = (
                ((v if v < 0 else v * scale) / price).quantize(LOT, rounding=ROUND_DOWN)
                if v
                else D(0)
            )
            if abs(q * price) < max(rule.minimum, nav * rule.band / 10000):
                q = D(0)
            cost = abs(q * price) * fee
            if q >= 0 or rule.netting:
                free -= q * price + cost
            trades.append((i, q, cost))
    risky = D(0)
    for i, q, _ in trades:
        a = book.assets[i]
        after = (book.qty[i] + q) * marks[i]
        if free < 0 or after < 0:
            raise ValueError("Insufficient funds")
        if a not in ("WORLD", "BILL"):
            risky += after
            if after > nav * rule.cap / 100 + LOT * marks[i]:
                raise ValueError("Per-asset cap after rounding")
    if sum(abs(q * marks[i]) for i, q, _ in trades) > nav * rule.turnover / 100:
        raise ValueError("Rounded turnover ceiling")
    if risky > nav * rule.group / 100 + LOT * sum(marks):
        raise ValueError("Group cap after rounding")
    if any(desired) and not any(q for _, q, _ in trades) and not (rule.minimum or rule.band):
        raise ValueError("Insufficient funding or below minimum lot")
    return nav, sorted(trades)


def mark(book, d, prices):
    for e in book.events[book.checked :]:
        kind = e["kind"]
        if kind in ("settlement", "blocked"):
            continue
        i = book.assets.index(e["asset"])
        if kind == "split":
            book.audit[i] *= e["ratio"]
        elif kind == "entitlement":
            book.balance += book.audit[i] * e["rate"]
        elif kind == "fill":
            if e["amount"] != -e["units"] * e["price"] - e["fee"]:
                raise InvalidRun("Unbalanced fill")
            book.audit[i] += e["units"]
            book.balance -= e["units"] * e["price"] + e["fee"]
        else:
            raise InvalidRun("Unresolved action")
    book.checked = len(book.events)
    held = sum(q * p for q, p in zip(book.qty, prices, strict=True) if p is not None)
    nav = book.cash + book.due + book.receivable + held
    if (
        book.audit != book.qty
        or min(book.cash, book.receivable, book.due, *book.qty) < 0
        or abs(book.balance + held - nav) > D("1e-8")
        or nav <= 0
    ):
        raise InvalidRun("Unreconciled mark")
    if book.prior:
        factor = nav / book.prior
        book.returns.append(factor - 1)
        book.wealth *= factor
    book.prior = nav
    book.peak = max(book.peak, book.wealth)
    dd = 1 - book.wealth / book.peak
    book.under = book.under + 1 if dd else 0
    book.longest = max(book.longest, book.under)
    book.worst = max(book.worst, dd)
    book.values.append(
        dict(
            day=d,
            nav=nav,
            wealth=book.wealth,
            drawdown=dd,
            cash=book.cash,
            unsettled=book.due,
            receivable=book.receivable,
            quantity=book.qty.copy(),
            marks=prices,
            flow=D(0),
        )
    )


def reconcile_cash(book, capital):
    """Replay the cash accounts from postings and independently check each close."""
    cash, receivable, unsettled = D(capital), D(0), D(0)
    postings = defaultdict(list)
    payments: dict = defaultdict(D)
    for event in book.events:
        postings[event["day"]].append(event)
    for value in book.values:
        day = value["day"]
        payment, sale = payments.pop(day, D(0)), unsettled
        for event in postings[day]:
            if event["kind"] == "entitlement":
                amount = event["shares"] * event["rate"]
                if event["amount"] != amount:
                    raise InvalidRun("Unbalanced entitlement")
                if event["payment"] == day:
                    payment += amount
                else:
                    payments[event["payment"]] += amount
                receivable += amount
        settlement = [
            (e["dividend"], e["sales"]) for e in postings[day] if e["kind"] == "settlement"
        ]
        if settlement != ([(payment, sale)] if payment or sale else []):
            raise InvalidRun("Unbalanced settlement")
        cash += payment + sale
        receivable -= payment
        unsettled = D(0)
        for event in postings[day]:
            if event["kind"] == "fill":
                if event.get("unsettled"):
                    unsettled += event["amount"]
                else:
                    cash += event["amount"]
        if any(
            abs(actual - value[key]) > D("1e-8")
            for key, actual in (
                ("cash", cash),
                ("receivable", receivable),
                ("unsettled", unsettled),
            )
        ):
            raise InvalidRun("Cash accounts do not reconcile")


def simulate(rule, name, frames, tape, ds, n=60, bp=5, delay=0, close=False, seed=None):
    assets = rule.assets()
    book = Ledger(assets, D(rule.capital), [D(0)] * len(assets))
    orders: dict = {}
    trace = []
    rng = Random(seed or 0)
    turnover = D(0)
    for frame in frames:
        lag = delay if seed is None else rng.randrange(2)
        r = decision(rule, name, frame, n)
        trace.append(r)
        d = next_session(r["day"])
        clock = market.close if close else session_open
        while clock(d) <= r["ready"]:
            d = next_session(d)
        if lag:
            d = next_session(d)
        r.update(due=clock(d), delay=lag, in_window=d <= ds[-1])
        if "weights" not in r:
            continue
        r["status"] = "expired"
        if d in orders:
            raise InvalidRun("Order collision")
        orders[d] = r
    for i, d in enumerate(ds):
        rows = [tape.get((d, a), {}) for a in assets]
        bars = [row.get("body", {}) for row in rows]
        prices = [D(b["close"]) if "close" in b else None for b in bars]
        actions = [Action.model_validate(b["action"]) for b in bars if b.get("action")]
        if any(
            a.day != d
            or a.asset not in assets
            or a.value <= 0
            or not bars[assets.index(a.asset)].get("action")
            or a.kind == "dividend"
            and (not a.payment or a.payment < d or not market.is_session(a.payment))
            for a in actions
        ):
            raise InvalidRun("Unresolved distribution or action")
        if i:
            book.begin(d, actions)
        if any(q and p is None for q, p in zip(book.qty, prices, strict=True)):
            raise InvalidRun(f"Missing held mark or payoff {d}")
        if d in orders:
            r = orders[d]
            try:
                marks = []
                for a, b, q, p in zip(assets, bars, book.qty, prices, strict=True):
                    key = "close" if close else "open"
                    required = q or r["weights"].get(a, 0)
                    if required and (key not in b or p is None or D(b[key]) <= 0):
                        raise ValueError(f"{a} missing {key} or closing mark")
                    marks.append(D(b[key]) if required else D(0))
                nav, trades = plan(rule, book, marks, r["weights"], bp)
            except (KeyError, ValueError) as exc:
                book.blocked += 1
                book.events.append(dict(day=d, kind="blocked", reason=str(exc)))
                r.update(status="blocked", reason=f"Order expired: {exc}")
            else:
                r["feasible"] = {
                    assets[j]: (book.qty[j] + q) * marks[j] / nav for j, q, _ in trades
                }
                r["residual"] = 1 - sum(r["feasible"].values())
                fills = []
                for j, q, cost in trades:
                    if not q:
                        continue
                    net = -q * marks[j] - cost
                    book.qty[j] += q
                    if q < 0 and not rule.netting:
                        book.due += net
                    else:
                        book.cash += net
                    book.cost += cost
                    book.volume += abs(q * marks[j])
                    turnover += abs(q * marks[j]) / nav / 2
                    fills.append(
                        dict(
                            kind="fill",
                            day=d,
                            asset=assets[j],
                            at=r["due"],
                            observed=rows[j]["ready"],
                            units=q,
                            price=marks[j],
                            fee=cost,
                            amount=net,
                            **({"unsettled": True} if q < 0 and not rule.netting else {}),
                        )
                    )
                book.acted += int(bool(fills))
                book.events.extend(fills)
                r.update(status="filled" if fills else "hold", fills=fills, pretrade=nav)
                if not fills:
                    r["reason"] = "No change after sizing and trade filters"
        mark(book, d, prices)
        if d in orders:
            orders[d]["mark"] = book.values[-1]
    if any(day <= ds[-1] and value for day, value in book.payments.items()):
        raise InvalidRun("Unpaid distribution")
    reconcile_cash(book, rule.capital)
    return book, trace, turnover
