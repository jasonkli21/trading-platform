"""Synthetic controls supplied independently of the import under test."""

from .activity import export


def lab():
    return dict(
        portfolio="Lab",
        assets=["FABX", "WORLD", "CASHX"],
        complete=True,
        opening=dict(cash="1000", total="1000", positions=dict(FABX="0", WORLD="0", CASHX="0")),
        control=dict(
            cash="388",
            quantity=["6", "0", "0"],
            flow="0",
            nav="1048",
            unsettled="0",
            receivable="0",
        ),
        target=10,
        selected=10,
        actions=[],
        choice="Fictional ten-share selection · skip is hypothetical",
        proposals=[
            dict(
                id="Lab-10",
                asset="FABX",
                side="buy",
                quantity="10",
                ready="2026-08-03T20:05:00Z",
                expires="2026-08-05T20:00:00Z",
            )
        ],
        bars=[
            dict(
                day=f"2026-08-0{day}",
                open=[str(price), "100", "100"],
                close=[str(close), "100", "100"],
                flow="0",
            )
            for day, price, close in [(3, 100, 100), (4, 100, 101), (5, 102, 105), (6, 110, 110)]
        ],
    )


def example(kind="complete"):
    rows = [
        dict(
            version="1",
            portfolio="Lab",
            source="Tape",
            order="A",
            event=name,
            asset="FABX",
            side="buy",
            kind="fill" if price else "cancel",
            executed=f"2026-08-0{day}T{hour}:00:00-04:00",
            quantity=str(qty),
            total="10",
            price=str(price),
            currency="USD",
            fee="1" if price else "0",
            settlement=f"2026-08-0{day + int(bool(price))}",
            reference="",
            convention="incremental",
        )
        for name, day, hour, qty, price in [
            ("F1", 4, 10, 4, 101),
            ("F2", 5, 11, 2, 103),
            ("C1", 5, 12, 4, 0),
        ]
    ]
    if kind == "missing":
        return export(rows[:1])
    if kind in ("correction", "restore"):
        return export(
            [
                dict(
                    rows[1],
                    kind="correct",
                    event="F3" if kind == "correction" else "F4",
                    fee="2" if kind == "correction" else "1",
                    reference="F2" if kind == "correction" else "F3",
                )
            ]
        )
    return export(rows)
