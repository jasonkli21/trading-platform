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
