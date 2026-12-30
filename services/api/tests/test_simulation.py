from datetime import date, datetime
from decimal import Decimal as D

import pytest

from app.core import clean, market, session_open
from app.paper.examples import FUNDS, NOW, example
from app.paper.inputs import Action, Bar, History
from app.paper.ledger import InvalidRun, Ledger
from app.paper.simulation import orders, run

FIRST = date(2026, 11, 2)
SECOND = date(2026, 11, 3)
THIRD = date(2026, 11, 4)
POLICY = dict(netting=True, lookthrough=False)


def row(day, price=100, flow=0):
    return Bar(day=day, open=(100, price, 100), close=(100, price, 100), flow=flow)


def test_entries_split_dividend_and_cash():
    book = Ledger(FUNDS, D(0), [0, 10, 0])
    book.mark(row(NOW.date()))
    split = Action(day=FIRST, kind="split", asset=FUNDS[1], value=2)
    book.begin(FIRST, [split])
    book.mark(row(FIRST, 50))
    assert book.qty[1] == 20 and book.prior == 1000 and book.worst == 0
    book.mark(row(SECOND, 50, 1000))
    assert book.prior == 2000 and book.metrics()["net"] == 0
    book.cash += 1
    with pytest.raises(InvalidRun):
        book.mark(row(THIRD, 50))
    ex = Action(day=FIRST, kind="dividend", asset=FUNDS[1], value=1, payment=SECOND)
    adjustment = Action(day=THIRD, kind="adjustment", asset=FUNDS[1], original=FIRST, value="-.25")
    for shares in (0, 10):
        # Rebalance out of (or into) sector at the ex-date open.
        b = Ledger(FUNDS, D(0 if shares else 1000), [40, shares, 0])
        b.begin(FIRST, [ex])
        b.rebalance(row(FIRST, 99), False, D(0 if shares else ".2"), D(0), POLICY, NOW)
        assert b.receivable == shares and bool(b.qty[1]) != bool(shares)
        before = b.cash
        b.mark(row(FIRST, 99))
        b.begin(SECOND, [])
        assert b.cash == before + shares and b.receivable == 0
        b.begin(THIRD, [adjustment])
        b.mark(row(THIRD, 99))
        assert b.cash == before + D(".75") * shares


def test_strict_does_not_spend_unsettled_sales():
    book = Ledger(FUNDS, D(0), [400, 100, 0])
    book.begin(FIRST, [])
    book.rebalance(row(FIRST), False, D(".1"), D(".0005"), dict(POLICY, netting=False), NOW)
    assert book.due == D("4997.50") and book.cash == 0 and book.qty == [400, 50, 0]
    book.mark(row(FIRST))
    book.begin(SECOND, [])
    assert book.cash == D("4997.50") and book.due == 0


def historical(h):
    spec = dict(
        POLICY,
        capital="50000",
        downside=".05",
        sacrifice=".01",
        start=str(h.bars[0].day),
        end=str(h.bars[-1].day),
        sample="exploratory",
    )
    return run(dict(forward=False, spec=spec), h, {})


def test_long_history():
    data = example(True)
    result = historical(data)
    assert result["summary"]["verdict"] == "rejected"
    assert (
        len(result["cells"])
        == len({(r["policy"], r["bp"], r["delay"]) for r in result["cells"]})
        == 18
    )
    assert len(result["paths"]) == 5
    for path in result["paths"].values():
        assert len(path["values"]) == len(data.bars)
        assert [v["flow"] for v in path["values"] if D(v["flow"])] == ["1000"]
        assert sum(e["kind"] == "split" for e in path["events"]) == 1
        assert sum(e["kind"] == "entitlement" for e in path["events"]) == 1
        assert all(D(v["cash"]) >= 0 for v in path["values"])
    metrics = result["summary"]["metrics"]
    assert D(metrics["higher"]["cost"]) > 0
    assert all(D(c["metrics"]["cost"]) == 0 for c in result["cells"] if c["bp"] == 0)
    assert 0 < D(metrics["model"]["drawdown"]) < 1 and metrics["model"]["underwater"] > 0


def test_timing_and_future_change():
    data = example(through=SECOND)
    result = historical(data)
    model = result["paths"]["model"]
    assert datetime.fromisoformat(model["events"][0]["at"]) == session_open(FIRST) > NOW
    assert datetime.fromisoformat(result["paths"]["delayed"]["events"][0]["at"]) == market.close(
        FIRST
    )
    assert list(orders(result["signals"], "model", 1, False)) == [SECOND]
    data.bars[-1].close = (D(1),) * 3
    later = historical(data)
    assert later["signals"] == result["signals"]
    assert later["paths"]["model"]["values"][:-1] == model["values"][:-1]
    data.bars[-3].known = session_open(FIRST)
    assert historical(data)["paths"]["model"]["events"][0]["day"] == str(SECOND)
    data.bars[-3].known = market.close(FIRST)
    assert not historical(data)["paths"]["model"]["events"]


def test_import_validation():
    d = clean(example().model_dump())
    rows = d["bars"]
    for change in [
        dict(bars=rows[:10] + rows[11:]),
        dict(bars=rows + rows[-1:]),
        dict(currency="GBP"),
        dict(bars=[rows[0] | dict(level="NaN")]),
        dict(bars=[rows[0] | dict(day="2019-01-02")]),
        dict(actions=[dict(day=rows[0]["day"], asset="WORLD", kind="dividend", value="1")]),
        dict(vintage="reconstructed"),
    ]:
        with pytest.raises(ValueError):
            History.model_validate(d | change)


def test_adjustment_after_split_uses_original_shares():
    h = example(through=date(2026, 11, 30))
    h.basis = "raw-actions"
    for b in h.bars:
        b.level = None
    h.actions = [
        Action(day=FIRST, kind="dividend", asset=FUNDS[1], value=1, payment=FIRST),
        Action(day=SECOND, kind="split", asset=FUNDS[1], value=2),
        Action(day=THIRD, kind="adjustment", asset=FUNDS[1], value=1, original=FIRST),
    ]
    # One original share gets $1 reinvested at $100, then splits to 2.02.
    # The second $1 buys .02 more shares at $50, for a final index of 102.
    for b in h.bars:
        if b.day < FIRST:
            continue
        b.close = (D(100), D(100 if b.day == FIRST else 50), D(100))
    assert h.features()["2026-11-30"]["level"] == 102


def test_independent_funding_and_missed_close():
    from app.paper.rules import size

    # $10k at 80/20. Sell ten $100 shares. $999.50 buys 9.990004 lots
    # of bills after the second fee. Remaining cash is $0.0000998.
    plan = size(FUNDS, [D(80), D(20), D(0)], [D(100)] * 3, D(0), D(0), [D(0)] * 3, D(".1"))
    assert [x["units"] for x in plan["legs"]] == [0, -10, D("9.990004")]
    assert plan["free"] == D(".0000998")
    order = dict(
        status="action",
        day="2026-10-30",
        ready=NOW.isoformat(),
        signal=dict(sector=".1"),
        decisions=[dict(choice="follow", confirmed="2026-11-02T21:00:00Z")],
    )
    assert not orders([order], "discretionary", 0, True)
    order["decisions"][0]["confirmed"] = "2026-11-02T20:59:59Z"
    assert orders([order], "discretionary", 0, True) == {FIRST: (NOW.date(), D(".1"))}


def test_late_gap_prevents_comparison():
    data = example(True, through=FIRST)
    data.bars[-2].known = market.close(FIRST)
    summary = historical(data)["summary"]
    assert summary["eligible"] > 12 and summary["verdict"] == "insufficient"
    assert all(v is None for v in summary["comparisons"].values())


def test_rebuild_cycle_from_postings():
    """Independent float accounting from the raw series and individual trades."""
    import math
    import statistics
    from collections import defaultdict

    h = example(True)
    result = historical(h)
    for name, path in result["paths"].items():
        cash = 50000.0
        positions = dict.fromkeys(FUNDS, 0.0)
        navs = []
        daily = []
        longest = below = 0
        peak = wealth = 1.0
        volume = fees = worst = 0.0
        fills = defaultdict(list)
        for event in path["events"]:
            if event["kind"] == "fill":
                fills[event["day"]].append(event)
        for i, (bar, mark) in enumerate(zip(h.bars, path["values"], strict=True)):
            if i == 420:
                positions[FUNDS[0]] *= 2
            if i == 573:
                cash += positions[FUNDS[1]]
            for e in fills.get(str(bar.day), []):
                asset = e["asset"]
                px = (bar.close if name in ("delayed", "discretionary") else bar.open)[
                    FUNDS.index(asset)
                ]
                signed = float(px) * float(e["units"])
                cost = abs(signed) / 2000
                assert float(e["fee"]) == pytest.approx(cost)
                positions[asset] += float(e["units"])
                cash -= signed + cost
                volume += abs(signed)
                fees += cost
            nav = cash + sum(positions[a] * float(p) for a, p in zip(FUNDS, bar.close, strict=True))
            if navs:
                daily.append(nav / navs[-1] - 1)
                wealth *= 1 + daily[-1]
                peak = max(peak, wealth)
                below = below + 1 if wealth < peak else 0
                longest = max(longest, below)
                worst = max(worst, 1 - wealth / peak)
            deposit = 1000 if i == 600 else 0
            cash += deposit
            navs.append(nav + deposit)
            assert float(mark["cash"]) == pytest.approx(cash, abs=1e-7)
            assert float(mark["nav"]) == pytest.approx(navs[-1], abs=1e-7)
        expected = dict(
            net=wealth - 1,
            growth=wealth ** (252 / len(daily)) - 1,
            volatility=statistics.stdev(daily) * math.sqrt(252),
            drawdown=worst,
            underwater=longest,
            turnover=volume / statistics.mean(navs),
            cost=fees,
            acted=len(fills),
        )
        stats = result["summary"]["metrics"][name]
        for k, v in expected.items():
            assert float(stats[k]) == pytest.approx(v, abs=1e-9)
