from datetime import date, datetime, timedelta
from decimal import Decimal as D

import pytest
from fastapi import HTTPException

from app.core import DB, encode, market
from app.history import corpus as c
from app.history import intake as sync
from app.history import metrics as m
from app.history.reader import Decision, calculate, panel, select
from app.history.snapshots import bridge, export, freeze, verify
from app.integrations.policy import Denied


def decision(at="2026-01-02T15:00Z", day="2025-12-31", **kwargs):
    return Decision(day=date.fromisoformat(day), cutoff=datetime.fromisoformat(at), **kwargs)


def member(data, q, asset="NOVA"):
    return next(x for x in calculate(data, q)["members"] if x["security"] == asset)


def test_financial():
    fs = [c.filing("NOVA", i, 100, 100, "2025-01-01T00:00:00Z") for i in range(5)]
    result = m.financial(fs, D(25))
    assert [
        result[k]
        for k in "ttm_sales ttm_gross_margin ttm_operating_margin ttm_income_margin ttm_fcf market_cap pe ps pfcf roic".split()
    ] == list(map(D, "400 .4 .2 .1 50 500 12.5 1.25 10 .2".split()))
    assert fs[1]["body"]["quarter"] == 1
    assert m.financial(fs, D(25), None).get("roic") is None
    assert m.financial(fs[:3] + fs[4:], D(25))["pe"] is None
    assert m.financial(fs[:3] + fs[2:3] + fs[4:], D(25))["pe"] is None
    values = fs[-1]["body"]["facts"]["us-gaap"]
    sales = values["sales"]["units"]["USD"]
    sales[0].update(scale=3, val=100000)
    assert m.parse(fs[-1])["sales"] == 100
    sales.append(sales[0] | dict(val=101000))
    assert "sales" not in m.parse(fs[-1])
    values["income"]["units"]["USD"][0]["val"] = -50
    assert m.financial(fs, D(25))["pe"] is None
    values["cash"]["units"] = {"EUR": []}
    assert m.financial(fs, D(25))["roic"] is None
    assert m.ratio(5, 0) is None


def test_cumulative():
    q1 = dict(
        fy=2024,
        start=date(2023, 4, 1),
        end=date(2023, 6, 30),
        quarter=1,
        unit="USD",
        scope="group",
        basis="ytd",
        revision="paired",
        value=30,
    )
    half = q1 | dict(end=date(2023, 9, 30), quarter=2, value=75)
    ocf = m.standalone("ocf", half, q1)
    assert ocf == 45
    for k in ("eps", "shares", "diluted"):
        with pytest.raises(Denied):
            m.standalone(k, half, q1)
    for diff in [dict(unit="EUR"), dict(revision="other"), dict(end=date(2023, 10, 20))]:
        with pytest.raises(Denied):
            m.standalone("ocf", half | diff, q1)
    f = c.filing("NOVA", 2, 100, 100, "2024-01-01T00:00:00Z")
    values = f["body"]["facts"]["us-gaap"]
    del values["sales"]
    values["ocf"]["units"]["USD"][0]["val"] = ocf
    values["capex"]["units"]["USD"][0]["val"] = 15
    x = m.financial([f], None)
    assert x["fcf"] == 30 and x["fcf_margin"] is None


def test_market():
    first = dict(close="100", basis="raw-actions", action=None)
    split = first | dict(close="51", action=dict(kind="split", value="2"))
    ex = first | dict(close="98", action=dict(kind="dividend", value="2"))
    assert m.returns([first, split]) == [D(".02")]
    assert m.returns([first, ex]) == [0]
    assert m.drawdown(list(map(D, [100, 120, 90, 120]))) == (D("-.25"), 3, 0)
    assert m.drawdown(list(map(D, [100, 90])))[1] is None
    assert m.correlation([D(1)] * 3, [D(2)] * 3) is None
    with pytest.raises(Denied):
        m.returns([first, ex | dict(basis="adjusted")])
    bars = [first] * 99 + [None]
    assert not m.market_metrics(bars, bars, bars, (20, 60)).get("return_20")


def test_ranges():
    chunks = list(c.plan(c.START, c.END, "daily", c.TRIPLE))
    assert all((r["end"] - r["start"]).days <= 366 for r in chunks)
    assert sum(r["sessions"] for r in chunks) == len(c.days())
    assert [
        r["slots"] for r in c.plan(date(2025, 11, 28), date(2025, 12, 1), "bars-minute", ["CHIP"])
    ] == [210, 390]
    assert market.close(date(2025, 3, 7)).hour != market.close(date(2025, 3, 10)).hour


def test_recovery(setup):
    e, s = setup
    batches = list(c.files())[1:4]
    with pytest.raises(Denied):
        sync.sync(e, s, batches, lambda n, r: r[:-1] if n == "2022-1" else r)
    assert sync.sync(e, s, batches[2:])["through"]["visible"] == "2022-06-30"
    assert sync.sync(e, s, batches)["through"]["visible"] == "2023-06-30"
    assert sync.sync(e, s, batches)["added"] == 0
    n, rows = next(c.files())
    plan = sync.describe(rows)
    token = sync.claim(e, s, n, plan)
    with pytest.raises(Denied):
        sync.claim(e, s, n, plan)
    with e.begin() as conn:
        DB(conn).run(
            "update history_chunk set lease=now()-interval '1 second' where name='reference'"
        )
    new = sync.claim(e, s, n, plan)
    with pytest.raises(Denied):
        sync.publish(e, s, n, token, rows, plan)
    sync.publish(e, s, n, new, rows, plan)
    with e.connect() as conn:
        assert n not in sync.load(DB(conn), s)[0]
    sync.confirm(e, s)
    with e.connect() as conn:
        data = sync.load(DB(conn), s)
    at = datetime.fromisoformat(data[0][n]["visible"])
    for delta in (-1, 0, 1):
        q = Decision(day=c.END, cutoff=at + timedelta(microseconds=delta), mode="observed")
        assert (("NOVA", "listing", c.START) in select(data, q)) == (delta >= 0)


def test_panel_and_repair(setup):
    e, s = setup
    batches = list(c.files())
    # Hold back only publications later than the initial cutoff. WATT's
    # 2024 correction already belongs to this reconstructed information set.
    future = {"pending", "amended", "restated", "repair"}
    sync.sync(e, s, [(k, v) for k, v in batches if k not in future])
    q = decision("2025-08-04T23:00Z", "2025-08-04")
    early = panel(e, s, [q])[0]
    sync.sync(e, s, [(k, v) for k, v in batches if k in future])
    with e.connect() as conn:
        data = sync.load(DB(conn), s)
    qs = [
        q,
        decision("2025-08-05T14:57Z", "2025-08-04"),
        decision("2025-08-05T15:00Z", "2025-08-04"),
        decision("2025-08-06T15:00Z", "2025-08-04"),
    ]
    result = panel(e, s, qs)
    assert encode(early) == encode(result[0])
    assert result == [calculate(data, x) for x in qs]
    assert [r["members"][4]["values"].get("yoy") for r in result] == ["-0.1", None, "0.02", "-0.15"]
    assert result[-1]["members"][4]["values"]["original_prior"] == "100"
    assert member(data, q.model_copy(update={"mode": "latest"}))["values"]["yoy"] == "-0.15"
    assert not calculate(data, q.model_copy(update={"mode": "observed"}))["members"]
    assert (
        member(data, decision("2025-02-20T23:00Z", "2025-02-20"))["values"]["unemployment"] == "3.1"
    )
    assert (
        member(data, decision("2025-03-03T23:00Z", "2025-03-03"))["values"]["unemployment"] == "2.9"
    )
    missing = member(data, decision("2025-12-31T23:00Z"))
    repaired = member(data, decision())
    assert "return_20" not in missing["values"] and missing["valid"] + 1 == missing["expected"]
    assert (
        repaired["values"]["close"] == missing["values"]["close"]
        and repaired["values"]["return_20"]
    )
    assert repaired["values"]["slope_bp"] == "50" and repaired["values"]["money"] is None
    assert member(data, decision(day="2022-12-30"), "LENS")["symbol"] == "BEAM"
    assert member(data, decision("2023-04-04T23:00Z", "2023-04-04"), "FUSE")["status"] == "outside"
    assert member(data, q, "FUSE")["symbol"] == "BEAM"
    assert member(data, q, "VOLT")["reasons"] == ["missing delisting payoff"]
    assert member(data, decision(day="2025-11-28", frequency="minute"), "CHIP")["valid"] == 210
    with e.begin() as conn:
        DB(conn).run("truncate history_chunk cascade")
    sync.sync(e, s)
    assert panel(e, s, [decision()])[0]["members"][4] == repaired


def test_replay(setup, monkeypatch):
    e, s = setup
    sync.sync(e, s)
    q = decision()
    frozen = freeze(e, s, q)
    assert freeze(e, s, q) == frozen
    before = set(s.objects.iterdir())
    with pytest.raises(HTTPException):
        freeze(e, s, decision(day="2025-12-29"), "0", "stale")
    assert set(s.objects.iterdir()) == before
    with e.connect() as conn:
        db = DB(conn)
        db.run("set transaction read only")
        assert verify(db, s)["snapshots"] == 1
        data = sync.load(db, s)
        _, _, h = export(data, q)
        assert h.actions[0].payment > h.actions[1].day and h.vintage == "synthetic"
        with pytest.raises(Denied):
            export(data, decision(mode="latest"))
    monkeypatch.setenv("PAPER", "off")
    with pytest.raises(Denied):
        bridge(e, s, frozen["id"])
    assert panel(e, s, [q])[0]["members"]
    path = s.objects / frozen["id"]
    raw = path.read_bytes()
    path.write_bytes(b"bad")
    with e.connect() as conn, pytest.raises(Denied):
        db = DB(conn)
        db.run("set transaction read only")
        verify(db, s)
    path.write_bytes(raw)
    with e.begin() as conn:
        DB(conn).run("delete from history_fact where series='listing' and entity='NOVA'")
    with e.connect() as conn, pytest.raises(Denied):
        db = DB(conn)
        db.run("set transaction read only")
        verify(db, s)


def test_action_replacement_and_retraction(setup):
    e, s = setup
    batches = dict(c.files())
    sync.sync(e, s, [(k, batches[k]) for k in ("reference", "2024-0", "corrections")])
    with e.connect() as conn:
        data = sync.load(DB(conn), s)
    for d, amount in [(2, None), (3, "1"), (4, "2"), (5, None)]:
        q = decision(f"2024-04-0{d}T23:00Z", "2024-04-02")
        action = select(data, q)["WATT", "daily", date(2024, 4, 2)]["body"]["action"]
        assert (action and action["value"]) == amount
    assert "withdrawn" in member(data, decision(), "ARCH")["reasons"]
    assert "withdrawn" not in member(data, decision("2025-11-29T00:00Z"), "ARCH")["reasons"]
    assert (
        member(data, decision("2025-02-20T23:00Z", "2025-02-20"))["values"]["policy_change_bp"]
        == "50"
    )
    assert (
        member(data, decision("2025-02-20T23:00Z", "2025-02-20"))["values"]["inflation_yoy"]
        == "0.04"
    )


def test_capture_and_guard(setup, monkeypatch):
    e, s = setup
    monkeypatch.setenv("TIINGO_TOKEN", "unused-fictional")
    sync.capture(e, s)
    sync.capture(e, s)
    with e.connect() as conn:
        data = sync.load(DB(conn), s, audit=True)
        assert len(data[1]) == 7
        assert sync.provider_checks(data[1])["iex_minutes"] == 9
        bars = next(r for r in data[1] if r["body"]["operation"] == "bars")
        bars["body"]["body"]["rows"][4]["close"] = "101"
        with pytest.raises(Denied, match="Capture coverage"):
            sync.provider_checks(data[1])
    monkeypatch.setenv("HOSTED", "1")
    with pytest.raises(Denied):
        sync.sync(e, s, [])


def test_entitlement_through_split():
    from app.paper.inputs import Action
    from app.paper.ledger import Ledger

    book = Ledger(c.TRIPLE, D(0), [0, 10, 0])
    pay = date(2024, 6, 10)
    book.begin(c.EX, [Action(asset="CHIP", day=c.EX, kind="dividend", value=2, payment=pay)])
    assert book.receivable == 20 and book.cash == 0
    book.begin(c.SPLIT, [Action(asset="CHIP", day=c.SPLIT, kind="split", value=2)])
    assert book.qty[1] == 20 and book.receivable == 20
    book.begin(pay, [])
    book.begin(date(2024, 6, 11), [])
    assert book.cash == 20 and book.receivable == 0


def test_expiry_and_interruption(setup, monkeypatch):
    from app.storage import Files

    e, s = setup
    batch = [next(c.files())]

    def full(*args):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(Files, "put", full)
        with pytest.raises(OSError):
            sync.sync(e, s, batch)
    with e.connect() as conn:
        assert not sync.load(DB(conn), s)[1]
        assert sync.progress(DB(conn))["chunks"][0]["error"] == "file rejected"
    sync.sync(e, s, batch)
    with e.begin() as conn:
        DB(conn).run(
            """update history_chunk set plan=jsonb_set(plan,'{rights,expires}',to_jsonb('2020-01-01T00:00:00+00:00'::text))"""
        )
    with pytest.raises(Denied, match="expired"):
        panel(e, s, [decision()])


def test_frozen_before_amendment_and_duplicate_conflict(setup):
    from sqlalchemy.exc import IntegrityError

    e, s = setup
    batches = dict(c.files())
    sync.sync(e, s, [("reference", batches["reference"])])
    q = decision("2025-08-05T15:00Z", "2025-08-04", instrument="NOVA")
    old = freeze(e, s, q)
    old_bytes = (s.objects / old["id"]).read_bytes()
    sync.sync(e, s, [("amended", batches["amended"])])
    new = freeze(e, s, q)
    assert new["economic"] != old["economic"]
    assert old_bytes == (s.objects / old["id"]).read_bytes()
    with e.connect() as conn:
        db = DB(conn)
        db.run("set transaction isolation level repeatable read,read only")
        assert verify(db, s)["snapshots"] == 2
    conflicting = [c.filing("NOVA", 13, 109, 100, "2025-08-05T15:00:00+00:00", "C")]
    with pytest.raises(IntegrityError):
        sync.sync(e, s, [("bad", conflicting)])
    with e.connect() as conn:
        db = DB(conn)
        assert not db.one("select ref from history_fact where chunk='bad'")
        assert db.one("select error from history_chunk where name='bad'")["error"]


def test_coverage_and_independent_return():
    from app.core import digest

    # Build 100 expected sessions and independently compare the raw price ratio.
    days = c.days()[:100]
    rows = []
    for item in [*c.listings(), *c.macro(), *c.daily(days[0], days[-1])]:
        rows.append(
            dict(
                item,
                ref=digest(item),
                day=date.fromisoformat(item["day"]),
                published=datetime.fromisoformat(item["published"]),
                chunk="sample",
            )
        )
    data = ({"sample": dict(visible="2026-01-01T00:00:00Z")}, rows)
    q = decision(day=str(days[-1]), instrument="NOVA")
    values = member(data, q)["values"]
    # NOVA has 0.14 USD/day in this initial increasing segment.
    assert D(values["return_20"]) == ((D("117.86") / D("115.06")) - 1).quantize(D(".00000001"))
    rows[:] = [r for r in rows if not (r["entity"] == "NOVA" and r["day"] == days[-1])]
    incomplete = member(data, q)
    assert incomplete["coverage"] == "0.99" and "return_20" not in incomplete["values"]
    assert incomplete["values"]["slope_bp"] == "50"
