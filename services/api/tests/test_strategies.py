from datetime import datetime
from decimal import Decimal as D
from decimal import localcontext

import pytest

from app.core import clean, digest
from app.history import corpus, reader, snapshots
from app.paper import simulation
from app.strategies import adapter, engine, registry


@pytest.fixture(scope="module")
def frozen():
    from datetime import date

    rows = []
    chunks = {}
    for k, batch in corpus.files():
        chunks[k] = dict(
            visible="2026-12-31T00:00:00+00:00",
            plan=dict(rights=dict(export=True, expires="2100-01-01T00:00:00Z")),
        )
        for r in batch:
            rows.append(
                dict(
                    r,
                    ref=digest(r),
                    chunk=k,
                    day=date.fromisoformat(r["day"]),
                    published=datetime.fromisoformat(r["published"]),
                )
            )
    return (chunks, rows), reader.Decision(
        day=corpus.END, cutoff=datetime.fromisoformat("2026-01-03T00:00:00Z")
    )


def test_parity(frozen):
    data, q = frozen
    _, _, h = snapshots.export(data, q)
    spec = dict(
        start=str(corpus.START),
        end=str(corpus.END),
        capital="50000",
        netting=True,
        lookthrough=False,
        downside=".05",
        sacrifice=".01",
        sample="exploratory",
    )
    rule = registry.Rule(snapshot="a" * 64, family="trend")
    tape = adapter.outcomes(data, q, rule.assets(), q.day)
    books = []

    class Capture(simulation.Ledger):
        def metrics(self):
            books.append(self)
            return super().metrics()

    from unittest.mock import patch

    with patch.object(simulation, "Ledger", Capture):
        old = simulation.run(dict(spec=spec, forward=False), h, {})
    with localcontext() as ctx:
        ctx.prec = 44
        frames = [adapter.features(data, d, rule.mode, rule.assets()) for d in adapter.schedule()]
        assert len(frames) == 48
        for bp in (5, 0, 20):
            for delay in (0, 1):
                for name in simulation.PATHS if (bp, delay) == (5, 0) else simulation.POLICIES:
                    original = books.pop(0)
                    if name == "discretionary":
                        continue
                    book, trace, _ = engine.simulate(
                        rule,
                        name if name in ("higher", "lower") else "trend",
                        frames,
                        tape,
                        corpus.days(),
                        60,
                        bp,
                        delay,
                        name == "delayed",
                    )
                    for t, s in zip(trace, old["signals"], strict=True):
                        assert str(t["day"]) == s["day"]
                        if s["status"] == "blocked":
                            assert t["status"] == "blocked"
                        elif name == "model":
                            assert t["weights"]["CHIP"] == D(s["signal"]["sector"])
                    for x, y in zip(book.values, original.values, strict=True):
                        assert clean(x) == clean(y), (bp, delay, name, x["day"])
                    assert book.events == [
                        {k: v for k, v in e.items() if k != "sector"} for e in original.events
                    ]
                    assert book.metrics() == original.metrics()


def test_cutoffs(frozen):
    data, q = frozen
    assets = ("NOVA", "ARCH", "WORLD", "BILL")
    early = adapter.schedule()[-5]
    prior = adapter.features(data, early, "reconstructed", assets)
    assert prior[0]["NOVA"]["yoy"] == D("-.15")
    late = (data[0], [r for r in data[1] if r["day"] <= early])
    assert adapter.features(late, early, "reconstructed", assets) == prior
    assert not adapter.features(data, early, "observed", assets)[0]
    v, t = adapter.features(data, q.day, "reconstructed", assets)
    assert "return_60" not in v["NOVA"] and t["members"]["NOVA"]["gaps"] == ["2025-12-30"]
    assert adapter.schedule(True)[-1] < q.day
    with pytest.raises(TypeError):
        v["NOVA"]["close"] = 1


def test_all_templates(frozen):
    from typing import get_args

    data, q = frozen
    assets = (*registry.BASE, "GRID", "NOVA", "ARCH")
    d = adapter.schedule()[-4]
    frame = adapter.features(data, d, "reconstructed", assets)
    tape = adapter.outcomes(data, q, assets, q.day)
    for name in get_args(registry.Family):
        rule = registry.Rule(snapshot="f" * 64, family=name)
        book, trace, _ = engine.simulate(rule, name, [frame], tape, [d, engine.next_session(d)])
        assert book.acted == 1, (name, trace)
        assert engine.decision(rule, name, ({}, frame[1]), 60)["status"] == "blocked"
        with pytest.raises(ValueError):
            registry.decide(name, {})
    x = {
        a: dict(
            return_60=D("-.1"),
            return_5=D(0),
            slope_bp=D(0),
            fast=D(1),
            slow=D(1),
            months=[D(1)] * 10,
            volatility_60=D(".24"),
            decline=D(".05"),
            acceleration_pp=D(0),
            ttm_sales=D(10),
            ttm_operating_margin=D(".1"),
            pe=D(1),
        )
        for a in assets
    }

    def pick(name):
        return registry.decide(name, x)["sleeve"]

    for name in ("rotation", "dual", "absolute", "macro", "crossover"):
        assert not any(pick(name).values())
    for name in registry.ISSUER:
        assert pick(name) == {"ARCH": 1}
    assert pick("relative") == pick("reversion") == {"CHIP": 1}
    assert pick("trend") == pick("accumulation") == pick("volatility") == {"CHIP": D(".5")}
    x["CHIP"].update(decline=D(".1"), return_60=D(".05"), slope_bp=D(1), fast=D(2))
    for name in ("rotation", "dual", "absolute", "macro", "crossover", "accumulation"):
        assert pick(name) == {"CHIP": 1}
    limits = registry.Rule(snapshot="a" * 64, family="blend", group=10)
    result = registry.targets(limits, registry.decide("blend", x))
    assert result["raw"]["CHIP"] == D(".15") and result["weights"]["CHIP"] == D(".10")
    x["CHIP"]["volatility_60"] = 0
    x["NOVA"]["pe"] = 0
    for name in ("value", "volatility", "blend"):
        with pytest.raises(ValueError):
            pick(name)


def test_math():
    from app.paper.ledger import Ledger
    from app.strategies.evaluation import select
    from app.strategies.statistics import holm, measures, paired

    book = Ledger(["X"], D(0), [D(1)])
    for day, p in zip(corpus.days()[:3], [100, 80, 100], strict=True):
        engine.mark(book, day, [D(p)])
    m = measures(book, [], 0)
    assert m["net"] == 0 and m["drawdown"] == D(".2") and m["tail_mean"] is None
    assert m["sortino"] == pytest.approx(0.025 * 252**0.5 / (0.04 / 2) ** 0.5)
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    assert holm([None, 0.01, 0.01]) == [None, 0.03, 0.03]
    seq = [0.01, -0.02, 0.03] * 150
    assert paired(seq, seq, 21, 100, 7) == dict(low=0.0, high=0.0, p=None, length=21, blocks=21)
    assert paired(seq[:5], seq[:5], 21, 100, 7) is None
    assert paired(seq, [0] * 450, 21, 2000, 7)["p"] == 1 / 2001
    candidates = [
        dict(eligible=True, mean_pp=1, turnover=t, window=n)
        for t, n in [(2, 20), (1, 120), (1, 60)]
    ]
    assert select(candidates) == 60 and select([]) is None


@pytest.mark.parametrize(
    "bad",
    [
        dict(family="eval"),
        dict(search=True, family="trend"),
        dict(draws=2001),
        dict(cap=-5),
        dict(mode="latest"),
        dict(capital=float("nan")),
        dict(lookthrough=True),
        dict(horizon=0),
    ],
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        registry.Rule(snapshot="b" * 64, **bad)


def test_workflow(setup, monkeypatch, frozen):
    import socket

    from app.core import DB
    from app.history import intake
    from app.integrations.policy import Denied
    from app.strategies import service as svc

    dbengine, s = setup
    intake.sync(dbengine, s)
    ident = snapshots.freeze(dbengine, s, frozen[1])["id"]
    rule = registry.Rule(snapshot=ident, mode="observed")

    def denied(*args, **kwargs):
        raise AssertionError("Provider access")

    monkeypatch.setattr(socket, "create_connection", denied)
    v = svc.preview(dbengine, s, rule)
    i = v["id"]

    def confirm():
        return svc.change(dbengine, s, "once", str(v["version"]), "confirm", i, rule)

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=2) as workers:
        a, b = workers.submit(confirm), workers.submit(confirm)
        assert a.result() == b.result() == {"id": i, "state": "registered"}
    from dataclasses import replace

    with pytest.raises(Denied):
        svc.preview(dbengine, replace(s, url=s.url + "wrong"), rule)
    with pytest.raises(Denied, match="queue full"):
        with monkeypatch.context() as patch:
            patch.setattr(svc, "capacity", lambda db: 0)
            draft = svc.preview(dbengine, s, rule)
            svc.change(dbengine, s, "full", str(draft["version"]), "confirm", i, rule)
    assert svc.claim(dbengine, s, i, "1", "first") == 1
    with dbengine.begin() as c:
        DB(c).run("update study set lease=clock_timestamp()-interval '1 second'")

    def full(*args):
        raise OSError("disk")

    with monkeypatch.context() as patch:
        patch.setattr(svc, "stage", full)
        with pytest.raises(OSError):
            svc.tick(dbengine, s, i, "2", "second")
    with svc.read(dbengine, s) as db:
        row = svc.get(db, i)
        assert row["state"] == "failed"
        with pytest.raises(Denied):
            svc.fence(db, s, i, 1)
    svc.change(dbengine, s, "again", str(row["rev"]), "retry", i)
    svc.tick(dbengine, s, i, str(row["rev"] + 1), "third")
    monkeypatch.setenv("PAPER", "off")
    with pytest.raises(Denied):
        svc.change(dbengine, s, "denied", "1", "cancel", i)
    before = set(s.objects.iterdir())
    with svc.read(dbengine, s) as db:
        assert svc.verify(db, s) == [i]
        assert not db.one("select * from provider_attempt")
        assert set(s.objects.iterdir()) == before
        row = svc.get(db, i)
        (s.objects / row["result"]).write_bytes(b"broken")
        with pytest.raises(Denied, match="Damaged"):
            svc.artifact(s, row)
    monkeypatch.delenv("PAPER")
    fork = rule.model_copy(update=dict(parent=i, cap=10))
    draft = svc.preview(dbengine, s, fork)
    j = draft["id"]
    svc.change(dbengine, s, "fork", str(draft["version"]), "confirm", j, fork)

    def cancel_after_staging(settings, obj):
        ref = intake.stage(settings, obj)
        with svc.read(dbengine, s) as db:
            current = svc.get(db, j)
            assert not current["result"]
        svc.change(dbengine, s, "cancel", str(current["rev"]), "cancel", j)
        return ref

    monkeypatch.setattr(svc, "stage", cancel_after_staging)
    with pytest.raises(Denied, match="Lost lease"):
        svc.tick(dbengine, s, j, "1", "lost")
    with svc.read(dbengine, s) as db:
        cancelled = svc.get(db, j)
        assert cancelled["state"] == "cancelled" and not cancelled["result"]
    with svc.read(dbengine, s) as db, pytest.raises(Denied):
        svc.fence(db, s, j, 1)


def test_page_boundary_and_backfill(setup, frozen):
    from app.history import intake
    from app.strategies import service as svc

    database, s = setup
    batches = dict(corpus.files())
    intake.sync(
        database,
        s,
        [(k, v) for k, v in batches.items() if k not in ("amended", "pending", "restated")],
    )
    old = snapshots.freeze(database, s, frozen[1])["id"]
    with svc.read(database, s) as db:
        original, _ = adapter.pin(db, s, old)
    queries = [
        reader.Decision(day=d, cutoff=adapter.cutoff(d), instrument="NOVA")
        for d in adapter.schedule()[-37:-4]
    ]
    before = [reader.calculate(original, q) for q in queries]
    assert reader.panel(database, s, queries[:32]) == before[:32]
    intake.sync(database, s, [("amended", batches["amended"])])
    assert reader.panel(database, s, queries[-1:])[0] != before[-1]
    with svc.read(database, s) as db:
        pinned, _ = adapter.pin(db, s, old)
    assert reader.calculate(pinned, queries[-1]) == before[-1]
    assert adapter.features(pinned, queries[-1].day, "reconstructed", ("NOVA",))[0]["NOVA"][
        "yoy"
    ] == D("-.1")
    restricted = snapshots.freeze(
        database, s, frozen[1].model_copy(update=dict(instrument="CHIP"))
    )["id"]
    with svc.read(database, s) as db, pytest.raises(ValueError, match="full reconstructed"):
        adapter.pin(db, s, restricted)


def test_selection_boundary(monkeypatch, frozen):
    from app.strategies import evaluation, protocol

    data, q = frozen
    rule = registry.Rule(snapshot="d" * 64, search=True, draws=100, capital=50025)
    row = dict(
        id="x",
        protocol=protocol.protocol(
            rule, dict(economic="test", request=clean(q.model_dump()), sources={}), "test"
        ),
    )
    locked = []

    def checkpoint(choice):
        locked.append(choice)
        return dict(choice=choice, prior=None)

    def controlled(data, day, mode, assets):
        assert day.year < 2025 or locked
        v = {
            a: dict(
                close=D(1),
                months=(D(1),) * 10,
                return_20=D(0),
                return_60=D(0),
                return_120=D(0),
                volatility_60=D(".1"),
            )
            for a in assets
        }
        return v, dict(day=day, ready=adapter.cutoff(day))

    def flat(data, q, assets, end):
        assert end.year < 2025 or locked
        return {
            (d, a): dict(body=dict(open="100", close="100", action=None), ready=adapter.cutoff(d))
            for d in corpus.days()
            if d <= end
            for a in assets
        }

    monkeypatch.setattr(evaluation, "features", controlled)
    monkeypatch.setattr(evaluation, "outcomes", flat)
    result = evaluation.evaluate(row, data, q, checkpoint, lambda: None)
    assert locked[0]["winner"] == 20
    assert result["summary"]["test"] == "opened"
    assert result["summary"]["verdict"] == "insufficient evidence"
    assert result["summary"]["excess_pp"] == 0

    def changed_test(data, q, assets, end):
        tape = flat(data, q, assets, end)
        if end.year == 2025:
            key = next((d, "CHIP") for d in corpus.days() if d.year == 2025)
            tape[key]["body"]["open"] = "200"
            tape[key]["body"]["close"] = "200"
        return tape

    monkeypatch.setattr(evaluation, "outcomes", changed_test)
    second = evaluation.evaluate(row, data, q, checkpoint, lambda: None)
    assert locked[0] == locked[1]
    assert {k: v for k, v in result["paths"].items() if k.startswith("202")} == {
        k: v for k, v in second["paths"].items() if k.startswith("202")
    }
    assert result["summary"]["economic"] != second["summary"]["economic"]


def test_small_book():
    from app.paper.inputs import Action
    from app.paper.ledger import Ledger

    days = corpus.days()[:4]
    book = Ledger(["CHIP"], D(0), [D(10)])
    engine.mark(book, days[0], [D(100)])
    book.begin(days[1], [Action(asset="CHIP", kind="split", day=days[1], value=D(2))])
    engine.mark(book, days[1], [D(50)])
    assert book.qty == [20] and book.prior == 1000
    book = Ledger(["CHIP"], D(0), [D(10)])
    book.begin(
        days[1], [Action(asset="CHIP", kind="dividend", day=days[1], value=D(2), payment=days[3])]
    )
    engine.mark(book, days[1], [D(98)])
    assert book.receivable == 20 and book.cash == 0
    book.events.append(dict(kind="fill", units=-10, amount=980, price=98, fee=0, asset="CHIP"))
    book.qty = [D(0)]
    book.cash = D(980)
    engine.mark(book, days[2], [D(98)])
    book.begin(days[3], [])
    engine.mark(book, days[3], [D(98)])
    assert book.receivable == 0 and book.cash == 1000
    assert 2 * D(1000) * 5 / 10000 == 1


def test_session_boundaries_and_missing_outcomes(frozen):
    from app.core import market, next_session, session_open
    from app.paper.ledger import InvalidRun

    data, q = frozen
    rule = registry.Rule(snapshot="0" * 64)
    d = adapter.schedule()[-4]
    x, t = adapter.features(data, d, rule.mode, rule.assets())
    tape = adapter.outcomes(data, q, rule.assets(), q.day)
    first = next_session(d)
    second = next_session(first)
    dates = [d, first, second]
    _, trace, _ = engine.simulate(
        rule, "rotation", [(x, t | dict(ready=session_open(first)))], tape, dates
    )
    assert trace[0]["due"] == session_open(second)
    _, trace, _ = engine.simulate(
        rule, "rotation", [(x, t | dict(ready=market.close(first)))], tape, dates, close=True
    )
    assert trace[0]["due"] == market.close(second)
    missing = tape.copy()
    del missing[first, "WORLD"]
    _, trace, _ = engine.simulate(rule, "rotation", [(x, t)], missing, dates)
    assert trace[0]["status"] == "blocked"
    _, trace, _ = engine.simulate(rule, "rotation", [(x, t)], tape, dates[:2], delay=1)
    assert trace[0]["status"] == "expired"
    revised = tape.copy()
    key = first, "WORLD"
    revised[key] = tape[key] | dict(body=tape[key]["body"] | dict(open="999"))
    _, gap, _ = engine.simulate(rule, "rotation", [(x, t)], revised, dates)
    _, base, _ = engine.simulate(rule, "rotation", [(x, t)], tape, dates)
    assert gap[0]["weights"] == base[0]["weights"]
    assert gap[0]["fills"][0]["price"] == 999
    del revised[second, "WORLD"]
    with pytest.raises(InvalidRun, match="Missing held mark"):
        engine.simulate(rule, "rotation", [(x, t)], revised, dates)
    ex = corpus.EX
    key = ex, "CHIP"
    b = tape[key]["body"]
    tape[key] = tape[key] | dict(body=b | dict(action=b["action"] | dict(payment=None)))
    with pytest.raises(InvalidRun, match="distribution"):
        engine.simulate(rule, "rotation", [], tape, [ex])


def test_real_search_seals(frozen, monkeypatch):
    from app.strategies import evaluation, protocol

    data, q = frozen
    rule = registry.Rule(snapshot="d" * 64, search=True, draws=100)
    p = protocol.protocol(
        rule, dict(economic="test", request=clean(q.model_dump()), sources={}), "test"
    )
    called = []

    def bounded(data, q, assets, end):
        assert end.year < 2025
        return adapter.outcomes(data, q, assets, end)

    monkeypatch.setattr(evaluation, "outcomes", bounded)

    def checkpoint(choice):
        called.append(choice)
        return dict(choice=choice, prior=None)

    result = evaluation.evaluate(dict(id="x", protocol=p), data, q, checkpoint, lambda: None)
    assert result["summary"]["test"] == "sealed"
    assert len(called) == 1
    assert [v["folds"][2]["stats"]["completed"] for v in called[0]["variants"]] == [5, 5, 5]


def test_cost_and_turnover():
    from app.paper.ledger import Ledger

    book = Ledger(["WORLD", "CHIP", "GRID", "BILL"], D(1000), [D(80), D(10), D(0), D(0)])
    rule = registry.Rule(snapshot="c" * 64)
    weights = dict(WORLD=D(".8"), GRID=D(".1"), BILL=D(0))
    nav, legs = engine.plan(rule, book, [D(100)] * 4, weights, 5)
    assert sum(c for _, _, c in legs) == D(1) and nav == 10000
    book.qty = [D(0), D(100), D(0), D(0)]
    with pytest.raises(ValueError, match="Turnover"):
        engine.plan(rule, book, [D(100)] * 4, weights, 5)


def test_outcome_withdrawal_is_not_a_fill(frozen):
    from datetime import timedelta

    data, q = frozen
    d = adapter.schedule()[-4]
    fill = engine.next_session(d)
    r = next(r for r in data[1] if (r["entity"], r["series"], r["day"]) == ("WORLD", "daily", fill))
    withdrawal = r | dict(
        published=r["published"] + timedelta(seconds=1),
        body={"missing": "withdrawn"},
        ref="withdrawn",
    )
    rule = registry.Rule(snapshot="a" * 64)
    pinned = adapter.outcomes(data, q, rule.assets(), q.day)
    revised = adapter.outcomes((data[0], [*data[1], withdrawal]), q, rule.assets(), q.day)
    assert (fill, "WORLD") in pinned
    assert (fill, "WORLD") not in revised


def test_cutoff_equality_and_local_confirmation(frozen):
    from datetime import timedelta

    data, _ = frozen
    d = adapter.schedule()[-4]
    at = adapter.cutoff(d)
    bar = next(r for r in data[1] if (r["entity"], r["series"], r["day"]) == ("WORLD", "daily", d))
    confirmed = at + timedelta(microseconds=1)
    chunks = data[0] | dict(revision=dict(visible=confirmed.isoformat()))
    candidates = [r for r in data[1] if r is not bar]
    for offset, admitted in [(-1, True), (0, True), (1, False)]:
        r = bar | dict(
            published=at + timedelta(microseconds=offset), chunk="revision", ref="revision"
        )
        pinned = (chunks, [*candidates, r])
        x, _ = adapter.features(pinned, d, "reconstructed", ("WORLD",))
        assert ("close" in x["WORLD"]) is admitted
        x, _ = adapter.features(pinned, d, "observed", ("WORLD",))
        assert not x
        q = reader.Decision(day=d, cutoff=confirmed, mode="observed")
        assert reader.select(pinned, q)[("WORLD", "daily", d)]["ready"] == confirmed
    with pytest.raises(ValueError, match="Latest"):
        adapter.features(data, d, "latest", ("WORLD",))


def test_unused_asset_open_does_not_block_funded_order():
    dates = corpus.days()[:2]
    rule = registry.Rule(snapshot="a" * 64)
    values = dict.fromkeys(rule.assets(), {"close": D(100)})
    frame = (values, dict(day=dates[0], ready=adapter.cutoff(dates[0])))
    tape = {
        (d, a): dict(body=dict(open="100", close="100"), ready=adapter.cutoff(d))
        for d in dates
        for a in rule.assets()
        if a != "GRID"
    }
    _, trace, _ = engine.simulate(rule, "higher", [frame], tape, dates)
    assert trace[0]["status"] == "filled"
    assert {f["asset"] for f in trace[0]["fills"]} == {"WORLD", "CHIP"}


def test_trend_ignores_gap_before_its_required_lookback(frozen):
    data, q = frozen
    rule = registry.Rule(snapshot="a" * 64, family="trend")
    rows = [
        r
        for r in data[1]
        if (r["entity"], r["series"], r["day"]) != ("CHIP", "daily", corpus.START)
    ]
    original = adapter.features(data, q.day, rule.mode, rule.assets())
    edited = adapter.features((data[0], rows), q.day, rule.mode, rule.assets())
    assert edited[0]["CHIP"]["months"] == original[0]["CHIP"]["months"]
    assert (
        engine.decision(rule, "trend", edited, 60)["weights"]
        == engine.decision(rule, "trend", original, 60)["weights"]
    )


def test_one_return_is_descriptive_only():
    from app.paper.ledger import Ledger
    from app.strategies.statistics import measures, paired

    book = Ledger(["CHIP"], D(0), [D(1)])
    for d, price in zip(corpus.days()[:2], (100, 80), strict=True):
        engine.mark(book, d, [D(price)])
    stats = measures(book, [], 0)
    assert stats["net"] == D("-.2")
    assert stats["sharpe"] is None
    assert paired([0], [0], 1, 100, 4)["p"] is None


def test_blocked_world_regime_does_not_crash_a_control():
    rule = registry.Rule(snapshot="a" * 64, family="absolute")
    values = {a: {"close": D(100), "return_60": D(".1")} for a in rule.assets()}
    trace = engine.decision(rule, "absolute", (values, {}), 60)
    assert trace["weights"]["CHIP"] == D(".2")
    assert "regime" not in trace


def test_two_asset_cash_oracle_with_unsettled_sale(monkeypatch):
    from app.paper.ledger import InvalidRun

    ds = corpus.days()[:6]
    rule = registry.Rule(snapshot="a" * 64, family="absolute", capital=2000, netting=False)
    marks = [100, 100, 50, 48, 48, 48]
    actions = {
        ds[2]: dict(asset="WORLD", day=ds[2], kind="split", value="2"),
        ds[3]: dict(asset="WORLD", day=ds[3], kind="dividend", value="2", payment=ds[5]),
    }
    tape = {
        (d, a): dict(
            ready=adapter.cutoff(d),
            body=dict(
                open=str(price if a == "WORLD" else 100),
                close=str(price if a == "WORLD" else 100),
                action=actions.get(d) if a == "WORLD" else None,
            ),
        )
        for d, price in zip(ds, marks, strict=True)
        for a in rule.assets()
    }
    monkeypatch.setattr(engine, "decision", lambda rule, name, frame, n: frame.copy())
    frames = [
        dict(day=d, ready=adapter.cutoff(d), weights={a: D(".5")})
        for d, a in [(ds[0], "WORLD"), (ds[2], "BILL")]
    ]
    book, trace, _ = engine.simulate(rule, "absolute", frames, tape, ds)
    expected = [
        ("2000", "0", "0", 0, "0", "2000"),
        ("999.50", "0", "0", 10, "0", "1999.50"),
        ("999.50", "0", "0", 20, "0", "1999.50"),
        (".0000998", "959.52", "40", 0, "9.990004", "1998.5204998"),
        ("959.5200998", "0", "40", 0, "9.990004", "1998.5204998"),
        ("999.5200998", "0", "0", 0, "9.990004", "1998.5204998"),
    ]
    for row, amounts in zip(book.values, expected, strict=True):
        assert (
            row["cash"],
            row["unsettled"],
            row["receivable"],
            row["quantity"][0],
            row["quantity"][2],
            row["nav"],
        ) == tuple(map(D, amounts))
    assert [e["fee"] for step in trace for e in step["fills"]] == list(
        map(D, (".5", ".48", ".4995002"))
    )
    original = book.values[3]["cash"]
    book.values[3]["cash"] = original + 1
    book.values[3]["unsettled"] -= 1  # Equity still balances, funding does not.
    with pytest.raises(InvalidRun, match="Cash accounts"):
        engine.reconcile_cash(book, rule.capital)


def test_paired_bootstrap_oracle():
    from fractions import Fraction
    from math import ceil, prod
    from random import Random

    from app.strategies.statistics import holm, paired

    a = [0.02, -0.01, 0.04, 0.01, -0.02] * 5
    b = [0, 0.01, -0.015, 0.025, 0.005] * 5
    x = [Fraction(str(v)) for v in a]
    y = [Fraction(str(v)) for v in b]
    excess = sum(x) - sum(y)
    oracle = []
    outcomes = []
    rng = Random(92)
    for _ in range(207):
        indices = []
        while len(indices) < len(a):
            start = rng.randrange(len(a))
            indices.extend([start, (start + 1) % len(a)])
        indices = indices[: len(a)]
        outcomes.append(sum(x[i] - y[i] for i in indices) - excess >= excess)
        oracle.append(100 * (prod(1 + a[i] for i in indices) - prod(1 + b[i] for i in indices)))
    oracle.sort()
    answer = paired(a, b, 2, 207, 92)
    assert answer["low"] == pytest.approx(oracle[ceil(0.025 * 207) - 1])
    assert answer["high"] == pytest.approx(oracle[ceil(0.975 * 207) - 1])
    assert answer["p"] == (sum(outcomes) + 1) / 208
    assert answer["blocks"] == 12
    assert paired(a, b, 2, 207, 93) != answer
    assert paired(a, b, 2, 207, 92) == answer
    assert holm([0.70, 0.03, None, 0.01, 0.03]) == [1, 0.12, None, 0.05, 0.12]


def test_caps_still_apply_when_trade_filter_suppresses_reduction():
    from app.paper.ledger import Ledger

    rule = registry.Rule(snapshot="a" * 64, family="rotation", cap=10, group=10, minimum=500)
    book = Ledger(rule.assets(), D(8900), [D(0), D(11), D(0), D(0)])
    with pytest.raises(ValueError, match="cap after rounding"):
        engine.plan(rule, book, [D(100)] * 4, {"CHIP": D(".1")}, 5)


def test_search_keeps_attempts_when_a_fold_has_missing_payoff(setup, monkeypatch, frozen):
    from dataclasses import replace

    from app.core import DB
    from app.history import intake
    from app.integrations.policy import Denied
    from app.paper.ledger import InvalidRun
    from app.strategies import evaluation
    from app.strategies import service as svc

    dbengine, s = setup
    intake.sync(dbengine, s)
    snapshot = snapshots.freeze(dbengine, s, frozen[1])["id"]
    rule = registry.Rule(snapshot=snapshot, search=True, draws=100)
    with pytest.raises(Denied):
        svc.preview(dbengine, replace(s, env=s.env | {"HOSTED": "1"}), rule)
    with pytest.raises(RuntimeError, match="Wrong workspace"):
        svc.preview(dbengine, replace(s, mode="connected"), rule)
    draft = svc.preview(dbengine, s, rule)
    ident = draft["id"]
    svc.change(dbengine, s, "register", str(draft["version"]), "confirm", ident, rule)
    evaluate = evaluation.evaluate

    def interrupt(row, data, q, checkpoint, progress, record):
        def stop(label, status):
            record(label, status)
            raise OSError("interrupted")

        return evaluate(row, data, q, checkpoint, progress, stop)

    with monkeypatch.context() as patch:
        patch.setattr(evaluation, "evaluate", interrupt)
        with pytest.raises(OSError):
            svc.tick(dbengine, s, ident, "1", "crash")
    with svc.read(dbengine, s) as db:
        row = svc.get(db, ident)
        assert row["state"] == "failed"
        assert db.one("select trials from study_attempt where study=:i", i=ident)["trials"] == {
            "2023 H1 equal": "started"
        }
    svc.change(dbengine, s, "retry", str(row["rev"]), "retry", ident)

    def missing(data, q, assets, end):
        assert end.year < 2025
        if end.year == 2023 and end.month == 6:
            raise InvalidRun("Missing held mark or payoff")
        return adapter.outcomes(data, q, assets, end)

    monkeypatch.setattr(evaluation, "outcomes", missing)
    svc.tick(dbengine, s, ident, str(row["rev"] + 1), "resumed")
    with svc.read(dbengine, s) as db:
        row = svc.get(db, ident)
        result = svc.artifact(s, row)
        assert result["summary"]["test"] == "sealed"
        assert len(row["selection"]["choice"]["variants"]) == 3
        assert [v["folds"][0]["excess_pp"] for v in row["selection"]["choice"]["variants"]] == [
            None
        ] * 3
        attempt = db.one("select trials from study_attempt where study=:i and attempt=2", i=ident)
        assert len(attempt["trials"]) == 16
        assert attempt["trials"]["2023 H1 20"] == "Missing held mark or payoff"
    with dbengine.begin() as conn:
        DB(conn).run(
            """
            update history_snapshot set sources=jsonb_set(sources,
                '{reference,plan,rights,display}', 'false')
            where id=:i
            """,
            i=snapshot,
        )
    with svc.read(dbengine, s) as db, pytest.raises(Denied, match="rights"):
        svc.rights(db, snapshot)
