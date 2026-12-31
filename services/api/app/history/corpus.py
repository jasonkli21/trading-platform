"""Deterministic fictional private files. Dates are scenario releases, never app receipts."""

from calendar import monthrange
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D
from functools import cache

from ..core import clean, market, session_open
from ..integrations.policy import need
from ..paper.inputs import sessions

START = date(2022, 1, 3)
END = date(2025, 12, 31)
TRIPLE = ["WORLD", "CHIP", "BILL"]
ASSETS = TRIPLE + ["GRID", "NOVA", "MICA", "LENS", "ARCH", "WATT", "CELL", "VOLT", "FUSE"]
MINUTE = timedelta(minutes=1)
EX = date(2024, 6, 3)
SPLIT = date(2024, 6, 5)
GAP = date(2025, 12, 30)
CATALOG = {
    "policy": "%",
    "2Y": "%",
    "10Y": "%",
    "CPI": "index",
    "unemployment": "%",
    "GDP": "USD bn real",
    "money": "index",
    "spread": "%",
}
FLOWS = "sales gross operating income ocf capex".split()
STOCKS = "cash short long equity assets liabilities shares".split()
FIELDS = FLOWS + STOCKS + ["eps", "diluted"]


@cache
def days():
    return sessions(START, END)


def fact(entity, series, day, published, **body):
    return clean(dict(entity=entity, series=series, day=day, published=published, body=body))


def listings():
    for i, a in enumerate(ASSETS):
        sector = "chips" if i in (1, 4, 5, 6, 7) else "power" if i >= 3 else "benchmark"

        def change(day, status, symbol, announced, i=i, a=a, sector=sector):
            return fact(
                a,
                "listing",
                day,
                announced + "T12:00:00+00:00",
                symbol=symbol,
                venue="XNYS",
                status=status,
                sector=sector,
                issuer=f"{9000000000 + i}",
                security=a,
                kind="ETF" if i < 4 else "equity",
            )

        yield change(
            START,
            "outside" if a == "FUSE" else "active",
            "BEAM" if a == "LENS" else a,
            "2021-12-20",
        )
        if a == "LENS":
            yield change("2023-03-01", "active", "LENS", "2023-02-22")
        if a == "FUSE":
            yield change("2023-04-03", "active", "BEAM", "2023-04-05")
        if a == "CELL":
            yield change("2024-05-01", "suspended", a, "2024-05-01")
            yield change("2024-05-06", "active", a, "2024-05-06")
        if a == "VOLT":
            yield change("2025-03-03", "delisted", a, "2025-02-24")


def bar(a, d, n):
    i = ASSETS.index(a)
    cycle = n % 360
    price = (
        D(100 + i)
        + D(
            n * (1 + i % 3)
            + (0 if a == "BILL" else (min(cycle, 180) - max(0, cycle - 180)) * (8 + i))
        )
        / 100
    )
    if a == "CHIP" and d >= SPLIT:
        price /= 2
    return fact(
        a,
        "daily",
        d,
        market.close(d) + 90 * MINUTE,
        open=price - D(".05"),
        close=price,
        high=price + 1,
        low=price - 1,
        volume=10000 + n + i,
        basis="raw-actions",
        currency="USD",
        action=None
        if a != "CHIP" or d not in (EX, SPLIT)
        else dict(
            asset=a,
            day=d,
            kind="split" if d == SPLIT else "dividend",
            value="2",
            payment=None if d == SPLIT else "2024-06-10",
        ),
    )


def daily(start, end):
    for n, d in enumerate(days()):
        if start <= d <= end:
            for a in ASSETS:
                if (a == "VOLT" and d >= date(2025, 3, 3)) or (
                    a == "CELL" and date(2024, 5, 1) <= d < date(2024, 5, 6)
                ):
                    continue
                if a == "NOVA" and d == GAP:
                    yield fact(
                        a, "daily", d, market.close(d) + 90 * MINUTE, missing="missing close"
                    )
                else:
                    yield bar(a, d, n)


def minutes():
    for d in (date(2025, 11, 28), date(2025, 12, 1)):
        t = session_open(d)
        while t < market.close(d):
            yield fact(
                "CHIP",
                "minute/" + t.strftime("%H%M"),
                d,
                t + MINUTE,
                start=t,
                feed="fictional IEX",
                final=True,
                close="51",
                currency="USD",
            )
            t += MINUTE


def filing(a, q, sales, prior, release, suffix=""):
    # Fiscal Q1 ends June. Single class, consolidated, all amounts in millions except EPS.
    year = 2022 + q // 4
    m = 3 * (q % 4 + 1)
    end = date(year, m, monthrange(year, m)[1])
    start = end.replace(month=m - 2, day=1)
    cik = str(9000000000 + ASSETS.index(a))
    acc = f"{cik}-{year % 100}-{q:06}" + suffix
    values = [sales, 40, 20, 10, "17.5", 5, 30, 20, 60, 250, 120, 60, 20, "0.5", 21]
    facts = {}
    for name, v in zip(FIELDS, values, strict=True):
        unit = (
            "shares" if name in ("shares", "diluted") else "USD/share" if name == "eps" else "USD"
        )
        facts[name] = {
            "units": {
                unit: [
                    dict(
                        accn=acc,
                        start=None if name in STOCKS else start,
                        end=end,
                        val=v,
                        scale=0 if name == "eps" else 6,
                        scope="consolidated",
                    )
                ]
            }
        }
    return fact(
        a,
        "filing",
        end,
        release,
        accession=acc,
        cik=cik,
        form=("10-K" if m == 3 else "10-Q") + ("/A" if suffix else ""),
        fy=year + int(m != 3),
        quarter=(q - 1) % 4 + 1,
        locator=acc + "/report.htm",
        facts={"us-gaap": facts},
        comparative=prior,
        context="standalone quarter",
    )


def statements():
    for a in ASSETS[4:]:
        for q in range(15):
            if a == "MICA" and q == 12:
                continue
            release = date(2022 + q // 4, (q % 4) * 3 + 1, 1) + timedelta(days=125)
            special = a == "NOVA" and q == 13
            yield filing(
                a,
                q,
                90 if special else 100,
                100 if q >= 4 else None,
                "2025-08-04T20:00:00+00:00" if special else release.isoformat() + "T20:00:00+00:00",
            )


def macro():
    for i in range(48):
        d = date(2022 + i // 12, i % 12 + 1, 1)
        for k, v in zip(
            CATALOG,
            [
                "4.00" if i < 36 else "4.50",
                "4.00",
                "4.50",
                D(230) + D(i * 10 // 12),
                "4",
                20000 + i,
                100 + i,
                "1.5",
            ],
            strict=True,
        ):
            if k == "GDP" and d.month % 3 != 1:
                continue
            release = d + timedelta(days=121 if k == "GDP" else 45)
            yield fact(
                k,
                "macro",
                d,
                datetime.combine(release, datetime.min.time(), UTC),
                value="3.1"
                if k == "unemployment" and i == 36
                else None
                if k == "money" and i == 46
                else v,
                unit=CATALOG[k],
                frequency="quarter" if k == "GDP" else "month",
                seasonal="unadjusted",
                precision="following UTC midnight",
            )
    yield fact(
        "unemployment",
        "macro",
        "2025-01-01",
        "2025-03-02T00:00:00+00:00",
        value="2.9",
        unit="%",
        frequency="month",
        seasonal="unadjusted",
        precision="following UTC midnight",
    )


def files():
    yield "reference", [*listings(), *statements(), *macro(), *minutes()]
    for year in range(2022, 2026):
        for half, m in enumerate((1, 7)):
            yield (
                f"{year}-{half}",
                list(daily(date(year, m, 1), date(year, m + 5, 30 if m == 1 else 31))),
            )
    yield (
        "pending",
        [
            fact(
                "NOVA",
                "filing",
                "2025-06-30",
                "2025-08-05T14:57:00+00:00",
                missing="amendment pending",
                accession="NOVA-A",
            )
        ],
    )
    yield "amended", [filing("NOVA", 13, 102, 100, "2025-08-05T15:00:00+00:00", "A")]
    yield "restated", [filing("NOVA", 13, 102, 120, "2025-08-06T15:00:00+00:00", "B")]
    # One action per security/session. Corrections replace the whole raw bar,
    # leaving the earlier ex-date entitlement inspectable at the old cutoff.
    event = date(2024, 4, 2)
    original = bar("WATT", event, days().index(event))
    revisions = []
    for day, amount in [(3, "1"), (4, "2"), (5, None)]:
        action = (
            dict(day=str(event), asset="WATT", kind="dividend", payment="2024-04-10", value=amount)
            if amount
            else None
        )
        revisions.append(
            original
            | dict(
                published=f"2024-04-0{day}T14:00:00+00:00",
                body=original["body"] | dict(action=action),
            )
        )
    revisions.append(
        fact(
            "ARCH",
            "filing",
            "2025-09-30",
            "2025-12-01T14:00:00+00:00",
            missing="withdrawn",
            accession="ARCH-retraction",
        )
    )
    yield "corrections", revisions
    yield (
        "repair",
        [bar("NOVA", GAP, days().index(GAP)) | dict(published="2026-01-02T15:00:00+00:00")],
    )


def check_daily_coverage(name, rows):
    ranges = {
        f"{year}-{half}": (date(year, m, 1), date(year, m + 5, end))
        for year in range(START.year, END.year + 1)
        for half, (m, end) in enumerate(((1, 30), (7, 31)))
    }
    if name not in ranges:
        return
    start, end = ranges[name]
    listing_events: dict[str, list] = {asset: [] for asset in ASSETS}
    for change in listings():
        listing_events[change["entity"]].append((change["day"], change["body"]["status"]))
    expected = {
        (asset, day)
        for d in days()
        if start <= d <= end
        for day in [str(d)]
        for asset, events in listing_events.items()
        if max(status for status in events if status[0] <= day)[1] not in ("suspended", "delisted")
    }
    actual = {(r["entity"], r["day"]) for r in rows if r["series"] == "daily"}
    need(len(rows) == len(actual) and actual == expected, "Incomplete daily session coverage")


def plan(start, end, operation, assets):
    limits = {"daily": 366, "bars-day": 31, "bars-minute": 0, "observations": 3660, "file": 182}
    need(
        operation in limits
        and START <= start <= end <= END
        and set(assets) <= set(ASSETS)
        and 0 < len(set(assets)) == len(assets),
        "Unsupported scope",
    )
    while start <= end:
        last = min(end, start + timedelta(days=limits[operation]))
        ds = sessions(start, last)
        count = (
            sum(int((market.close(d) - session_open(d)) / MINUTE) for d in ds)
            if operation == "bars-minute"
            else len(ds)
        )
        if ds or operation == "observations":
            yield dict(
                start=start,
                end=last,
                sessions=len(ds),
                slots=count * len(assets) if operation != "observations" else None,
                calls=0 if operation == "file" else 16 if operation.startswith("bars") else 1,
                estimated_bytes=400 * count * len(assets),
            )
        start = last + timedelta(days=1)
