from contextlib import contextmanager
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

import httpx
import pytest

from app.core import DB, cutoff, expected, market
from app.demo import ETF, MAIN, bar, fact, seed, stamp
from app.health import coverage
from app.providers import FIELDS, Fault, Live, bars, facts, submissions
from app.reporting import replay
from app.research import CONCEPT, capture, compare, validate
from app.storage import prepare, store


@pytest.mark.parametrize(
    "change",
    [
        {"unit": "shares"},
        {"basis": "ifrs"},
        {"scope": "segment"},
        {"currency": "EUR"},
        {"quarter": "Q3"},
        {"start": "2026-01-01"},
        {"year": 2024},
        {"concept": "other"},
    ],
)
def test_reject_incompatible(change):
    assert validate(fact() | change, fact(year=2025))


def test_zero_base():
    assert validate(fact(), fact(year=2025, millions=0))


def test_exchange():
    assert market.close(date(2026, 11, 27)) == stamp("11-27T18:00")
    assert not market.is_session(date(2026, 11, 26))
    assert expected(stamp("11-27T20:00")) == date(2026, 11, 25)
    assert expected(stamp("11-27T22:30")) == date(2026, 11, 27)
    assert cutoff(date(2026, 3, 6), "America/Los_Angeles", "18:15") == stamp("03-07T02:15")
    assert cutoff(date(2026, 3, 9), "America/Los_Angeles", "18:15") == stamp("03-10T01:15")
    assert cutoff(date(2026, 11, 27), "America/New_York", "18:15") == stamp("11-27T23:15")


def test_sec_and_tiingo_http(setup, monkeypatch):
    e, s = setup
    cik = MAIN[4:]
    acc = "0000000001-26-000001"
    recent = dict(
        form=["10-Q"],
        primaryDocument=["q.htm"],
        reportDate=["2026-06-30"],
        accessionNumber=[acc],
        acceptanceDateTime=["2026-08-04T20:03:00Z"],
    )
    sub = {"cik": cik, "filings": {"recent": recent}}
    base = dict(
        start="2026-04-01", end="2026-06-30", fp="Q2", fy=2026, form="10-Q", accn=acc, val=90000000
    )
    values = [
        base,
        base,
        base | {"start": "2026-01-01", "val": 500},
        base | {"segment": "A", "val": 100},
    ]
    company = {"cik": int(cik), "facts": {"us-gaap": {CONCEPT: {"units": {"USD": values}}}}}
    daily = [{**dict.fromkeys(FIELDS, 1), "date": "2026-08-04T00:00:00Z"}]
    calls = []

    @contextmanager
    def stream(method, url, headers, **opts):
        assert method == "GET" and "secret" not in url and opts["follow_redirects"] is False
        calls.append(url)
        if "tiingo.com" in url:
            assert headers == {"Authorization": "Token secret"}
            yield httpx.Response(200, json=daily)
        else:
            assert headers == {"User-Agent": "Research contact@example.invalid"}
            yield httpx.Response(200, json=company if "companyfacts" in url else sub)

    monkeypatch.setattr(httpx, "stream", stream)
    monkeypatch.setattr("app.providers.release", lambda: None)  # captured transport only
    monkeypatch.setattr("app.providers.sleep", lambda _: None)
    adapter = Live(
        e,
        replace(
            s,
            role="worker",
            mode="connected",
            env={"SEC_ID": "Research contact@example.invalid", "TIINGO_TOKEN": "secret"},
        ),
    )
    at = stamp("08-05T01:15")
    notices = adapter.fetch("poll", MAIN, at, {})
    assert notices[0]["url"].endswith("/000000000126000001/q.htm")
    assert adapter.fetch("facts", MAIN, at, {"notices": notices})[0]["value"] == "90000000"
    assert adapter.fetch("poll", "etf:SPY", at, {})[0]["adjClose"] == "1"
    values.append(base | {"val": 1})
    assert facts(cik, company, notices)[0]["error"] == "Conflicting candidates"
    values.clear()
    assert facts(cik, company, notices) == []
    recent["primaryDocument"] = ["https://bad.invalid/"]
    with pytest.raises(Fault):
        submissions(cik, sub)
    assert bars("SPY", daily, date(2026, 8, 3)) == []
    with pytest.raises(Fault):
        bars("SPY", daily * 2, date(2026, 8, 4))
    with pytest.raises(Fault):
        adapter.fetch("poll", "etf:../", at, {})


def test_revision_withdrawal_and_restatement(setup):
    e, s = setup
    seed(e, s)
    at = stamp("08-05T16:00")
    old = fact(year=2025, millions=120, amend=True)
    data = prepare(store(s), [old, bar("04", 52)])
    with e.begin() as c:
        db = DB(c)
        capture(db, data, at)
        assert Decimal(compare(db, MAIN, at, 120)["change"]) == -15
        assert Decimal(compare(db, MAIN, at - timedelta(minutes=30), 120)["change"]) == 2
        h = next(h for h in coverage(db, at) if h["source"] == ETF)
        assert Decimal(h["price"]["change"]) == 4
        r = db.one("select * from report")
        assert len(db.all("select * from correction")) == 3
        assert compare(db, MAIN, at + timedelta(days=130), 120)["state"] == "stale"
    assert replay(r, store(s))["coverage"]
    withdrawal = prepare(
        store(s),
        [dict(kind="withdrawal", source=MAIN, period="2026-06-30", published=at.isoformat())],
    )
    with e.begin() as c:
        db = DB(c)
        capture(db, withdrawal, at)
        assert compare(db, MAIN, at, 120)["reason"] == "Evidence withdrawn"
