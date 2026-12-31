from datetime import date, datetime, timedelta
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.core import DB, digest, market
from app.history import corpus, intake, metrics
from app.history.reader import Decision, calculate, panel
from app.history.snapshots import export, freeze, verify
from app.integrations.policy import Denied


def query(day, cutoff="2026-01-02T15:00Z", **kwargs):
    return Decision(day=day, cutoff=cutoff, **kwargs)


def inputs(*batches):
    sources = {}
    rows = []
    for name, visible, batch in batches:
        sources[name] = dict(visible=visible, plan=intake.describe(batch))
        rows.extend(
            r
            | dict(
                chunk=name,
                ref=digest(r),
                day=date.fromisoformat(r["day"]),
                published=datetime.fromisoformat(r["published"]),
            )
            for r in batch
        )
    return sources, rows


def test_independent_cutoffs(setup):
    engine, settings = setup
    reference = next(corpus.files())
    intake.sync(engine, settings, [reference])
    early = query("2025-08-04", "2025-08-05T15:00Z", instrument="NOVA")
    observed_before = query("2025-08-04", "2025-08-05T15:00Z", instrument="NOVA", mode="observed")
    old = [panel(engine, settings, [q])[0] for q in (early, observed_before)]
    amended = dict(corpus.files())["amended"]
    plan = intake.describe(amended)
    token = intake.claim(engine, settings, "amended", plan)
    intake.publish(engine, settings, "amended", token, amended, plan)
    assert [panel(engine, settings, [q])[0] for q in (early, observed_before)] == old
    intake.confirm(engine, settings)
    with engine.connect() as conn:
        visible = DB(conn).one("select visible from history_chunk where name='amended'")["visible"]
    observed = [
        query("2025-08-04", t, instrument="NOVA", mode="observed")
        for t in (visible - timedelta(microseconds=1), visible)
    ]
    requests = [observed_before, early, *observed]
    combined = panel(engine, settings, requests)
    assert combined == [panel(engine, settings, [q])[0] for q in requests]
    assert combined[0]["unresolved"] >= 1
    assert [view["members"][0]["values"]["yoy"] for view in combined[1:]] == [
        "0.02",
        "-0.1",
        "0.02",
    ]


def test_scoped_query_ignores_unrelated_revisions():
    base = ("reference", "2026-01-01T00:00:00Z", list(corpus.listings()))
    late = ("new", "2026-01-01T00:00:00Z", dict(corpus.files())["corrections"][:1])
    q = query("2025-08-04", instrument="NOVA")
    early = calculate(inputs(base), q)
    assert calculate(inputs(base, late), q) == early


def test_absent_first_close_cannot_establish_level():
    assert "level" not in metrics.market_metrics([None], [], [], (20, 60))


def test_benchmark_cannot_use_the_target_as_an_independent_reference():
    sessions = corpus.days()[:6]
    data = inputs(
        (
            "sample",
            "2026-01-01T00:00:00Z",
            [*corpus.listings(), *corpus.daily(sessions[0], sessions[-1])],
        )
    )
    view = calculate(data, query(sessions[-1], instrument="CHIP", windows=(2, 4)))
    values = view["members"][0]["values"]
    assert "return_2" in values and "corr_broad_2" in values
    assert "corr_sector_2" not in values and "relative_sector_2" not in values


def test_macro_change_and_slope_require_matching_periods_and_units():
    def rate(series, day, value, unit="%"):
        return corpus.fact(series, "macro", day, "2025-04-20T00:00:00Z", value=value, unit=unit)

    rows = [
        *corpus.listings(),
        rate("10Y", "2025-04-01", "4.50"),
        rate("2Y", "2025-03-01", "4"),
        rate("2Y", "2025-01-01", "3"),
        rate("policy", "2025-03-01", "450", "bp"),
    ]
    view = calculate(
        inputs(("sample", "2026-01-01T00:00:00Z", rows)), query("2025-04-20", instrument="NOVA")
    )
    values = view["members"][0]["values"]
    assert values.get("slope_bp") is None and values.get("2Y_change_bp") is None
    assert values.get("policy") is None


def test_unsupported_financial_period_is_not_added_to_ttm():
    rows = [corpus.filing("NOVA", i, 100, 100, "2024-01-01T00:00:00Z") for i in range(5)]
    # Each duration is individually plausible, but this quarter double-counts six days of Q1.
    rows[2]["body"]["facts"]["us-gaap"]["sales"]["units"]["USD"][0]["start"] = "2022-06-25"
    values = metrics.financial(rows, D(25))
    assert values["sales"] == 100
    assert "ttm_sales" not in values and values["ps"] is None


def test_daily_chunk_rejects_whole_interior_session(setup):
    engine, settings = setup
    rows = dict(corpus.files())["2022-0"]
    day = str(corpus.days()[12])
    truncated = [row for row in rows if row["day"] != day]
    with pytest.raises(Denied, match="coverage"):
        intake.sync(engine, settings, [("2022-0", truncated)])
    with engine.connect() as conn:
        assert intake.progress(DB(conn))["through"]["visible"] is None
    assert intake.sync(engine, settings, [("2022-0", rows)])["through"]["visible"] == "2022-06-30"


def test_snapshot_fails_when_retained_source_disappears(setup):
    engine, settings = setup
    intake.sync(engine, settings, [next(corpus.files())])
    freeze(engine, settings, query("2025-08-04"))
    with engine.connect() as conn:
        db = DB(conn)
        db.run("set transaction read only")
        assert verify(db, settings)["snapshots"] == 1
        key = db.one("select source from history_chunk")["source"]
        (settings.objects / key).unlink()
        with pytest.raises(Denied, match="Missing private object"):
            verify(db, settings)


def test_export_checks_action_assignment_on_all_assets():
    ds = corpus.days()[:3]
    rows = [*corpus.listings(), *corpus.daily(ds[0], ds[-1])]
    bar = next(r for r in rows if r["entity"] == "WORLD" and r["day"] == str(ds[-1]))
    known = market.close(ds[-1]) + timedelta(minutes=90)
    bar["body"]["action"] = dict(
        asset="BILL",
        day=str(ds[-1]),
        kind="split",
        value="2",
        payment=None,
    )
    data = inputs(("sample", "2026-01-01T00:00:00Z", rows))
    with pytest.raises(Denied, match="Action identity"):
        export(data, query(ds[-1], known))


def test_history_endpoint_replays_the_pinned_decision(setup):
    from app.http import create_app

    engine, settings = setup
    intake.sync(engine, settings, [next(corpus.files())])
    q = query("2025-08-04", "2025-08-05T15:00Z")
    pinned = freeze(engine, settings, q)
    intake.sync(engine, settings, [("amended", dict(corpus.files())["amended"])])
    with TestClient(
        create_app(settings), base_url="http://127.0.0.1:8059", client=("127.0.0.1", 50000)
    ) as client:
        response = client.get("/v1/history/" + pinned["id"])
    assert response.status_code == 200
    payload = response.json()
    assert payload["request"]["mode"] == "reconstructed"
    assert next(m for m in payload["members"] if m["security"] == "NOVA")["values"]["yoy"] == "-0.1"
