"""Raw-price accounting. Every posting has a second, independently checked side."""

from collections import defaultdict
from decimal import Decimal as D
from statistics import stdev

from ..core import market, session_open
from .rules import size


class InvalidRun(ValueError):
    """Safe reason to show for an unavailable comparison."""


class Ledger:
    def __init__(self, universe, cash, qty, unsettled=D(0)):
        self.assets = universe
        self.cash = cash
        self.qty = list(qty)
        self.due = unsettled
        self.receivable = D(0)
        self.payments: dict = defaultdict(D)
        self.rights: dict = {}
        self.cost = D(0)
        self.volume = D(0)
        self.events: list[dict] = []
        self.values: list[dict] = []
        self.returns: list[D] = []
        self.wealth = self.peak = D(1)
        self.under = self.longest = 0
        self.worst = D(0)
        self.checked = 0
        self.audit = list(qty)
        self.balance = cash + unsettled
        self.prior = D(0)
        self.acted = 0
        self.blocked = 0

    def begin(self, day, actions):
        splits = []
        for a in actions:
            i = self.assets.index(a.asset)
            if a.kind == "split":
                splits.append((i, a.value))
            elif a.kind == "dividend":
                self.rights[day, i] = self.qty[i]
                amount = self.qty[i] * a.value
                self.receivable += amount
                self.payments[a.payment] += amount
                self.events.append(
                    dict(
                        day=day,
                        kind="entitlement",
                        asset=a.asset,
                        amount=amount,
                        shares=self.qty[i],
                        rate=a.value,
                        payment=a.payment,
                    )
                )
            else:
                if (a.original, i) not in self.rights:
                    raise InvalidRun("Missing original entitlement")
                diff = self.rights[a.original, i] * a.value
                self.cash += diff
                self.events.append(
                    dict(
                        day=day,
                        kind="adjustment",
                        asset=a.asset,
                        original=a.original,
                        amount=diff,
                        rate=a.value,
                    )
                )
        payment = self.payments.pop(day, D(0))
        self.receivable -= payment
        if payment or self.due:
            self.events.append(dict(kind="settlement", day=day, dividend=payment, sales=self.due))
        self.cash += payment + self.due
        self.due = D(0)
        for i, ratio in splits:
            self.qty[i] *= ratio
            self.events.append(dict(kind="split", day=day, asset=self.assets[i], ratio=ratio))

    def rebalance(self, b, close, sector, fee, spec, observed):
        day = b.day
        marks = b.close if close else b.open
        try:
            plan = size(
                self.assets,
                self.qty,
                marks,
                self.cash,
                self.due + self.receivable,
                [D(0)] * 3,
                sector,
                fee,
                spec["netting"],
                spec["lookthrough"],
            )
        except ValueError as exc:
            self.blocked += 1
            self.events.append(dict(day=day, kind="blocked", reason=str(exc)))
            return
        moved = False
        for i, leg in enumerate(plan["legs"]):
            if not leg["units"]:
                continue
            moved = True
            self.qty[i] += leg["units"]
            net = -leg["feasible"] - leg["fee"]
            if net > 0 and not spec["netting"]:
                self.due += net
            else:
                self.cash += net
            self.cost += leg["fee"]
            self.volume += abs(leg["feasible"])
            self.events.append(
                dict(
                    kind="fill",
                    day=day,
                    asset=leg["asset"],
                    sector=sector,
                    at=market.close(day) if close else session_open(day),
                    observed=observed,
                    units=leg["units"],
                    price=marks[i],
                    fee=leg["fee"],
                    amount=net,
                )
            )
        self.acted += int(moved)

    def mark(self, b, opening=False):
        # Deposits occur after close. Exclude them from today's numerator, include tomorrow.
        flow = D(0) if opening else b.flow
        if flow:
            self.cash += flow
            self.events.append(dict(kind="deposit", day=b.day, amount=flow))
        for event in self.events[self.checked :]:
            kind = event["kind"]
            if "asset" in event:
                i = self.assets.index(event["asset"])
            if kind == "split":
                self.audit[i] *= event["ratio"]
            elif kind == "fill":
                self.audit[i] += event["units"]
                net = -event["units"] * event["price"] - event["fee"]
                if net != event["amount"]:
                    raise InvalidRun("Unbalanced fill")
                self.balance += net
            elif kind == "entitlement":
                self.balance += self.audit[i] * event["rate"]
            elif kind in ("deposit", "adjustment"):
                self.balance += event["amount"]
        self.checked = len(self.events)
        nav = (
            self.cash
            + self.due
            + self.receivable
            + sum(q * p for q, p in zip(self.qty, b.close, strict=True))
        )
        check = self.balance + sum(self.audit[i] * b.close[i] for i in range(3))
        if (
            min(*self.qty, self.cash, self.due, self.receivable) < 0
            or self.audit != self.qty
            or abs(check - nav) > D(".00000001")
            or nav <= flow
        ):
            raise InvalidRun("Ledger reconciliation failed")
        if self.prior:
            factor = (nav - flow) / self.prior
            self.returns.append(factor - 1)
            self.wealth *= factor
        self.prior = nav
        self.peak = max(self.peak, self.wealth)
        drawdown = 1 - self.wealth / self.peak
        self.under = self.under + 1 if drawdown else 0
        self.longest = max(self.longest, self.under)
        self.worst = max(self.worst, drawdown)
        self.values.append(
            dict(
                day=b.day,
                nav=nav,
                wealth=self.wealth,
                drawdown=drawdown,
                cash=self.cash,
                unsettled=self.due,
                receivable=self.receivable,
                quantity=self.qty.copy(),
                marks=b.close,
                flow=flow,
            )
        )

    def metrics(self):
        n = len(self.returns)
        avg = sum((v["nav"] for v in self.values), D(0)) / len(self.values)
        return dict(
            net=self.wealth - 1 if n else None,
            growth=self.wealth ** (D(252) / n) - 1 if n >= 252 else None,
            volatility=stdev(self.returns) * D(252).sqrt() if n >= 2 else None,
            drawdown=self.worst if n else None,
            underwater=self.longest if n else None,
            turnover=self.volume / avg if n else None,
            cost=self.cost,
            acted=self.acted,
            blocked=self.blocked,
            ending=self.prior,
        )
