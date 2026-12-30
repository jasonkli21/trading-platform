"""Bounded private JSON contracts. Triples are always broad, sector, bills."""

from datetime import date, timedelta
from decimal import Decimal as D
from decimal import localcontext
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from ..config import Spec
from ..core import Exchange, market, month_end, next_session

Name = Annotated[str, Field(pattern=r"^[A-Za-z0-9._-]{1,48}$")]
Amount = Annotated[D, Field(max_digits=20, decimal_places=8, allow_inf_nan=False)]
Price = Annotated[Amount, Field(gt=0, le=10000000)]
Cash = Annotated[Amount, Field(ge=0)]
Prices = tuple[Price, Price, Price]
Universe = tuple[Name, Name, Name]


def sessions(start, end):
    if not date(2020, 1, 2) <= start <= end <= date(2035, 10, 31):
        raise ValueError("Use ordered XNYS dates from January 2020 through October 2035")
    return [d.date() for d in Exchange.calendar().sessions_in_range(str(start), str(end))]


class Bar(Spec):
    day: date
    open: Prices
    close: Prices
    level: Price | None = None
    known: AwareDatetime | None = None
    flow: Cash = D(0)


class Action(Spec):
    day: date
    asset: Name
    kind: Literal["split", "dividend", "adjustment"]
    value: Amount
    payment: date | None = None
    original: date | None = None


class History(Spec):
    stream: Name
    revision: int = Field(ge=1, le=1000000)
    source: str = Field(min_length=3, max_length=160)
    currency: Literal["USD"]
    universe: Universe
    vintage: Literal["synthetic", "reconstructed", "latest", "observed"]
    basis: Literal["raw-actions", "single-vintage-total-return"]
    lag_minutes: int = Field(ge=1, le=1440)
    bars: list[Bar] = Field(min_length=1, max_length=4200)
    actions: list[Action] = Field(max_length=1000)

    @model_validator(mode="after")
    def validate_history(self) -> Self:
        if len({name.casefold() for name in self.universe}) != 3:
            raise ValueError("Map three distinct instruments")
        days = [b.day for b in self.bars]
        if days != sessions(days[0], days[-1]):
            raise ValueError("Supply exactly one ordered row per XNYS session, including endpoints")
        indexed = self.basis != "raw-actions"
        if self.vintage == "reconstructed" and indexed:
            raise ValueError("Reconstruct total returns from raw closes and explicit events")
        for b in self.bars:
            if (b.level is not None) != indexed:
                raise ValueError("Supply every sector level only for a single adjusted vintage")
            if b.known and b.known < market.close(b.day):
                raise ValueError("A completed bar cannot be available before close")
        seen: set[tuple] = set()
        for a in self.actions:
            key = (a.day, a.asset)
            if a.asset not in self.universe or a.day not in days or key in seen:
                raise ValueError("Unknown or overlapping action")
            seen.add(key)
            if a.kind == "dividend":
                if not a.payment or a.payment < a.day or not sessions(a.payment, a.payment):
                    raise ValueError("Supply an explicit payment session on or after entitlement")
            elif a.payment:
                raise ValueError("Payment applies only to dividends")
            if a.kind == "adjustment":
                if not any(
                    p.day == a.original
                    and p.asset == a.asset
                    and p.kind == "dividend"
                    and p.payment
                    and p.payment <= a.day
                    for p in self.actions
                ):
                    raise ValueError("Link adjustment per share to an earlier paid distribution")
            elif (
                a.original or a.value <= 0 or (a.kind == "split" and not D(".01") <= a.value <= 100)
            ):
                raise ValueError("Invalid split or cash distribution")
        return self

    def ready(self, b):
        close = market.close(b.day)
        return max(close + timedelta(minutes=self.lag_minutes), b.known or close)

    def features(self):
        # Journal projections and simulation must use the same precision.
        with localcontext() as ctx:
            ctx.prec = 44
            return self._features()

    def _features(self):
        # Apply each event once. A late observation delays dependent features too.
        factors = D(1)
        ends = {}
        rights = {}
        known = self.ready(self.bars[0])
        events = {a.day: a for a in self.actions if a.asset == self.universe[1]}
        for b in self.bars:
            known = max(known, self.ready(b))
            a = events.get(b.day)
            if a:
                if a.kind == "split":
                    factors *= a.value
                elif a.kind == "dividend":
                    rights[b.day] = factors
                    factors += factors * a.value / b.close[1]
                else:
                    # The correction is per original ex-date share, even after
                    # intervening splits and reinvestment of the first payment.
                    assert a.original is not None
                    factors += rights[a.original] * a.value / b.close[1]
                if factors <= 0:
                    raise ValueError("Invalid adjusted history")
            if b.day == month_end(b.day):
                ends[str(b.day)] = dict(
                    level=b.level or b.close[1] * factors, ready=known, close=b.close
                )
        return ends

    def info(self):
        return dict(
            self.model_dump(exclude={"bars", "actions"}),
            start=self.bars[0].day,
            end=self.bars[-1].day,
            count=len(self.bars),
            events=len(self.actions),
            months=self.features(),
            last_ready=max(map(self.ready, self.bars)),
        )


class Position(Spec):
    asset: Name
    quantity: Price
    mark: Price | None = None
    marked: AwareDatetime | None = None


class Pending(Spec):
    asset: Name
    value: Amount


class Snapshot(Spec):
    portfolio: Name
    source_revision: Name
    as_of: AwareDatetime
    currency: Literal["USD"]
    available: Cash
    unsettled: Cash
    positions: list[Position] = Field(max_length=3)
    pending: list[Pending] = Field(max_length=3)
    total: Cash | None = None
    universe: Universe

    @model_validator(mode="after")
    def validate_snapshot(self) -> Self:
        if len({name.casefold() for name in self.universe}) != 3:
            raise ValueError("Use distinct identifiers")
        for rows in (self.positions, self.pending):
            if len({p.asset for p in rows}) != len(rows) or any(
                p.asset not in self.universe for p in rows
            ):
                raise ValueError("Unknown or duplicate asset. Review all positions.")
        if any(
            (p.mark is None) != (p.marked is None) or p.marked and p.marked > self.as_of
            for p in self.positions
        ):
            raise ValueError("Supply marks with dates through the snapshot time")
        if self.total is not None:
            if any(p.mark is None for p in self.positions) or abs(
                self.available
                + self.unsettled
                + sum(p.quantity * (p.mark or 0) for p in self.positions)
                - self.total
            ) > D(".01"):
                raise ValueError("Check marks and total against positions and cash")
        if any(not a.value for a in self.pending):
            raise ValueError("Activity must be signed and nonzero")
        holdings = {p.asset: p for p in self.positions}
        for order in self.pending:
            pos = holdings.get(order.asset)
            if order.value < 0 and (not pos or pos.mark and -order.value > pos.quantity * pos.mark):
                raise ValueError("Pending sale exceeds marked holdings")
        if sum((max(p.value, D(0)) for p in self.pending), D(0)) > self.available:
            raise ValueError("Pending purchases exceed available cash")
        return self


class Trial(Spec):
    dataset: UUID
    parent: UUID | None = None
    portfolio: Name | None = None
    rule: Literal["monthly-trend-v1"] = "monthly-trend-v1"
    start: date
    end: date
    sample: Literal["exploratory", "held-out"]
    downside: Annotated[Amount, Field(ge=0, le=1)]
    sacrifice: Annotated[Amount, Field(ge=0, le=1)]
    capital: Price = D(50000)
    netting: bool = True
    lookthrough: bool = False
    sandbox: bool = False

    @model_validator(mode="after")
    def dates(self) -> Self:
        if (
            not sessions(self.start, self.start)
            or not sessions(self.end, self.end)
            or self.end < self.start
        ):
            raise ValueError("Select ordered trading sessions")
        return self


class Review(Spec):
    choice: Literal["follow", "skip", "resize", "defer"]
    reason: str = Field(default="", max_length=500)
    target_weight: Amount | None = None

    @model_validator(mode="after")
    def weight(self) -> Self:
        if (self.choice == "resize") != (self.target_weight is not None):
            raise ValueError("Specify a sector weight for resize only")
        return self


class Transition(Spec):
    stage: Literal["shadow", "paper", "manual", "suspended", "retired", "resume"]
    reason: str = Field(min_length=5, max_length=500)
    evidence: str = Field(min_length=8, max_length=500)


def signal(months, day, at):
    levels = {}
    cursor = day
    for _ in range(10):
        row = months.get(str(cursor))
        if not row or row["ready"] > at:
            raise ValueError(f"Missing eligible sector level for {cursor}")
        levels[str(cursor)] = D(row["level"])
        if len(levels) < 10:
            prev = cursor.replace(day=1) - timedelta(days=1)
            if prev.year < 2020:
                raise ValueError("Need ten consecutive month ends")
            cursor = month_end(prev)
    with localcontext() as ctx:
        ctx.prec = 50
        mean = sum(levels.values()) / 10
    last = levels[str(day)]
    return dict(
        levels=levels,
        mean=mean,
        last=last,
        sector=D(".20" if last > mean else ".10"),
        next_review=month_end(next_session(day)),
    )
