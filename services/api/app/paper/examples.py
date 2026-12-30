from datetime import date, datetime
from decimal import Decimal as D

from .inputs import Action, Bar, History, Position, Snapshot, sessions

FUNDS = ("WORLD", "CHIPS", "CASHX")
NOW = datetime.fromisoformat("2026-10-30T21:00:00+00:00")


def example_snapshot(at=NOW):
    return Snapshot(
        portfolio="Practice",
        source_revision="v1",
        as_of=at,
        currency="USD",
        universe=FUNDS,
        available=D(0),
        unsettled=D(0),
        pending=[],
        total=D(50000),
        positions=[
            Position(asset=a, quantity=D(q), mark=D(100), marked=at)
            for a, q in zip(FUNDS[:2], [400, 100], strict=True)
        ],
    )


def example(long=False, revision=1, correct=False, through=date(2026, 10, 30)):
    rows = []
    actions = []
    for i, day in enumerate(sessions(date(2021 if long else 2026, 1, 4 if long else 2), through)):
        if long:
            x = i % 320
            wave = min(x, 320 - x)
            sector = D(100) + D(wave) / 2
            broad = (D(100) + D(i) / 20 - D(max(0, wave - 90)) / 3) / (2 if i >= 420 else 1)
            if i == 420:
                actions.append(Action(day=day, asset=FUNDS[0], kind="split", value=D(2)))
            if i == 573:
                actions.append(
                    Action(day=day, asset=FUNDS[1], kind="dividend", value=D(1), payment=day)
                )
            level = None
        else:
            broad = D(100)
            level = D(100 if day.month < 9 else 103 if day.month == 9 else 107 if correct else 97)
            sector = level * 100 / 97 if day.month < 10 else D(100 if day.month == 10 else 98)
        prices = (broad.quantize(D(".0001")), sector.quantize(D(".0001")), D(100))
        rows.append(
            Bar(
                day=day,
                open=(prices[0], prices[1] + 1, prices[2]),
                close=prices,
                level=level,
                flow=D(1000 if i == 600 else 0),
            )
        )
    return History(
        stream="Cycle" if long else "October",
        revision=revision,
        source="Fictional daily series v1",
        currency="USD",
        universe=FUNDS,
        vintage="synthetic",
        lag_minutes=30,
        basis="raw-actions" if long else "single-vintage-total-return",
        bars=rows,
        actions=actions,
    )
