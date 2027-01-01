from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.core import DB
from app.http import create_app
from app.paper import demo, jobs, journal
from app.paper.examples import NOW, example, example_snapshot
from app.recommendations.analytics import (
    Options,
    compare,
    correlation,
    exposure,
    statistics,
    window,
)
from app.recommendations.inputs import adapter, composition, sample, validate
from app.recommendations.outcomes import bridge, response
from app.recommendations.service import generate
from app.storage import store


def test_boundary():
    first = sample(1)
    assert adapter(first, NOW, first)["repeat"]
    assert not adapter(sample(2), NOW, first)["repeat"]
    for bad in [
        first | {"snapshot": first["snapshot"] | {"total": "49999.999"}},
        first | {"mapping": ["a", "a", "c"]},
        first | {"snapshot": first["snapshot"] | {"available": True}},
        first | {"snapshot": first["snapshot"] | {"available": 1.0}},
    ]:
        with pytest.raises(ValueError):
            adapter(bad, NOW)
    with pytest.raises(ValueError):
        adapter(first, NOW, sample(2))
    with pytest.raises(ValueError):
        adapter(first, NOW - timedelta(days=1))
    c = composition(2)
    for bad in [c | {"rights": False}, c | {"rows": c["rows"] * 2}, c | {"rows": c["rows"][:-1]}]:
        with pytest.raises(ValueError):
            validate(bad, NOW)
    with pytest.raises(ValueError):
        validate(c, NOW - timedelta(days=7))


def test_partition():
    for rev in (1, 2):
        file = validate(composition(rev), NOW)
        x = exposure(file, [D(40000), D(10000), D(0)], D(0))
        assert x["issuers"]["meridian"] == {"CHIPS": 4000, "WORLD": 3200}
        assert x["totals"]["atlas"] == 2800 and x["shared_usd"] == 10000
        assert x["overlap"] == D(".10")
        file.rows.reverse()
        assert x == exposure(file, [D(40000), D(10000), D(0)], D(0))
        if rev == 2:
            assert x["countries"]["US"] == 31500 and x["rank"]["largest"] == D(".144")
            assert x["chips"] == {"WORLD": 4000, "CHIPS": 10000}
        else:
            assert x["rank"] is None and x["sectors"]["unknown"] == 500
    with pytest.raises(ValueError):
        exposure(file, [1, 1, 1], -1)


def test_statistics():
    a = [D(".2"), D("-.25"), D(".2")]
    stats = statistics(a, [1, 2, 3, 4])
    assert abs(stats.pop("vol") - (D(".0675") * 252).sqrt()) < D("1e-20")
    assert stats == dict(peak=2, trough=3, loss=D(".25"), net=D(".08"))
    assert correlation(a, [D(0)] * 3) is None
    assert abs(correlation(a, a) - 1) < D("1e-20") and abs(correlation(a, [-i for i in a]) + 1) < D(
        "1e-20"
    )
    h = example()
    assert window(h, NOW.date(), NOW)[0]["eligible"] == 60
    h.bars[-61].known = NOW + timedelta(days=1)
    assert window(h, NOW.date(), NOW)[0]["eligible"] == 59
    h.bars.pop(-30)
    assert not window(h, NOW.date(), NOW)[1]


def test_scenarios():
    def run(o):
        return compare(
            example_snapshot(),
            dict(netting=True, lookthrough=False),
            [100] * 3,
            D(".10"),
            validate(composition(2), NOW),
            example(),
            NOW.date(),
            NOW,
            o,
        )["cases"]

    a, b, c = run(Options())
    assert a["plan"] is None and a["impacts"]["ideal"]["wrapper"]["delta"] == -3000
    assert [x["impacts"]["ideal"]["sector"]["delta"] for x in (a, b, c)] == [-4200, -3000, -2700]
    assert [x["impacts"]["ideal"]["rebound"]["delta"] for x in (a, b, c)] == [2800, 2000, 1800]
    assert c["impacts"]["ideal"]["rates"]["months"] == [-25] * 3
    assert c["plan"]["cost"] == D("4.9975012") and c["plan"]["sale_net"] == D("4997.5")
    assert c["plan"]["legs"][2]["units"] == D("49.950024")
    assert c["funded"]["cash"] == D(".0000988") and c["funded"]["nav"] == D("49995.0024988")
    assert c["impacts"]["funded"]["sector"]["delta"] == D("-2704.9975012")
    assert (
        run(Options(shock_bp=-10000, chips_bp=1300))[1]["impacts"]["ideal"]["sector"]["delta"]
        == -10500
    )
    assert run(Options(shock_bp=0))[0]["impacts"]["funded"]["sector"]["delta"] == 0
    for bad in (True, 1.1, 2001, -1, "2"):
        with pytest.raises(ValueError):
            Options(chips_bp=bad)


def test_groups():
    for status, label in [
        ("follow", "followed"),
        ("resize", "modified"),
        ("skip", "rejected"),
        ("expired", "ignored"),
        ("action", "open"),
        ("blocked", "blocked"),
    ]:
        events = [dict(choice=status, at=NOW)] if status in ("skip", "follow", "resize") else []
        c = dict(status=status, events=events, expires=NOW)
        assert response(c, NOW)["terminal"] == label
        c["events"] = [dict(choice="defer", at=NOW - timedelta(minutes=5)), *events]
        assert response(c, NOW)["elapsed"] == [300]
        if status == "expired":
            assert response(c, NOW)["terminal"] == "defer expired"
    paths = {
        k: dict(equity=v)
        for k, v in zip(
            ["higher", "model", "delayed", "selected", "observed"],
            [100, 97, 99, 98, 95],
            strict=True,
        )
    }
    assert bridge(paths, 95)["higher"] == dict(
        strategy=-3, timing=2, owner=-1, execution=-3, total=-5
    )


@pytest.fixture
def practice(setup):
    e, s = setup
    demo.seed(e, store(s), None)
    jobs.sweep(e)
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 123)
    ) as client:
        yield e, s, client


@pytest.mark.parametrize("choice", ["resize", "skip", "defer", "follow"])
def test_review(practice, choice):
    e, s, client = practice
    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(lambda _: generate(e, s), range(2)))
    assert ids[0] == ids[1]
    path = f"/v1/recommendations/{ids[0]}"
    headers = {"X-Research": "1", "If-Match": "1", "Idempotency-Key": "abc"}
    with e.connect() as c:
        prior = journal.now(DB(c))
    options = dict(choice=choice)
    preview = client.post(path + "/compare", json=options, headers=headers)
    assert preview.status_code == 200, preview.text
    with e.connect() as c:
        assert prior == journal.now(DB(c))
    body = dict(token=preview.json()["token"], options=options, reason="private test")

    def submit(key):
        return client.post(
            path + "/review", json=body, headers=headers | {"Idempotency-Key": key}
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(submit, ["abc", "abc"])) == [200, 200]
    assert submit("def") == 412
    body["reason"] = "changed"
    assert submit("abc") == 409
    with e.connect() as c:
        assert DB(c).one("select count(*) n from decision")["n"] == 1
        assert not DB(c).one("select seq from review_event where kind='execution'")
    assert client.get(path + "/outcome").status_code == 200


def test_replacement(practice):
    e, s, client = practice
    i = generate(e, s, 1)
    path = f"/v1/recommendations/{i}"
    d = client.get(path).json()
    assert d["analysis"]["cases"][0]["funded"]["rank"] is None
    latest = generate(e, s)
    assert not client.get(path).json()["allowed"]
    path = f"/v1/recommendations/{latest}"
    d = client.get(path).json()
    demo.seed(e, store(s), "correct")
    jobs.sweep(e)
    hold = generate(e, s)
    assert client.get(f"/v1/recommendations/{hold}").json()["card"]["status"] == "hold"
    assert client.get(path).json()["card"]["body"]["signal"]["last"] == "97"
    r = client.post(
        path + "/review",
        json=dict(token=d["token"], options={}),
        headers={"X-Research": "1", "If-Match": "1", "Idempotency-Key": "abc"},
    )
    assert r.status_code == 412


def test_exact_deadlines_and_delay(practice):
    e, s, client = practice
    i = generate(e, s)
    path = f"/v1/recommendations/{i}"
    d = client.get(path).json()
    from datetime import datetime

    expires = datetime.fromisoformat(d["card"]["expires"])
    opts = {"choice": "defer"}
    headers = {"X-Research": "1", "If-Match": "1", "Idempotency-Key": "defer"}
    preview = client.post(path + "/compare", json=opts, headers=headers).json()
    r = client.post(
        path + "/review", json=dict(token=preview["token"], options=opts), headers=headers
    )
    assert r.status_code == 200
    for micro in (-1, 0, 1):
        with e.begin() as c:
            DB(c).run(
                "update workspace set paper_time=:at", at=expires + timedelta(microseconds=micro)
            )
        d = client.get(path).json()
        assert d["allowed"] == (micro < 0)
        assert d["card"]["status"] == ("action" if micro < 0 else "expired")
    cohort = client.get("/v1/recommendations/cohort").json()
    assert cohort["totals"] == {"defer expired": 1}
    assert cohort["horizons"]["1"]["delayed"]["missing"] == 1
    assert cohort["horizons"]["21"]["delayed"]["censored"] == 1


def test_pause_scope_integrity(practice):
    from dataclasses import replace

    from app.integrations.policy import Denied
    from app.recommendations.service import verify

    e, s, client = practice
    i = generate(e, s)
    path = f"/v1/recommendations/{i}"
    assert client.get(path + "99").status_code == 404
    d = client.get(path).json()
    with pytest.raises(Denied):
        generate(e, replace(s, role="worker"))
    s.env["PAPER"] = "off"
    with pytest.raises(Denied):
        generate(e, s)
    assert (
        client.post(
            path + "/review",
            json=dict(token=d["token"], options={}),
            headers={"X-Research": "1", "If-Match": "1", "Idempotency-Key": "off"},
        ).status_code
        >= 400
    )
    with e.begin() as c:
        db = DB(c)
        db.run("set transaction read only")
        assert len(verify(db, s)) == 1
    with e.begin() as c:
        db = DB(c)
        assert not db.one("select seq from decision")
        db.run("update recommendation set checksum='tampered'")
    with e.begin() as c:
        db = DB(c)
        db.run("set transaction read only")
        with pytest.raises(journal.Conflict):
            verify(db, s)
    assert client.get(path).status_code == 409


def test_actions():
    from app.paper.inputs import Action

    h = example()
    h.basis = "raw-actions"
    for b in h.bars:
        b.level = None
    h.bars[-3].close = (D(50), D(100), D(100))
    h.bars[-2].close = (D(49), D(100), D(100))
    h.bars[-1].close = (D(49), D(100), D(100))
    h.actions = [
        Action(day=h.bars[-3].day, kind="split", value=D(2), asset="WORLD"),
        Action(
            day=h.bars[-2].day, kind="dividend", value=D(1), payment=h.bars[-1].day, asset="WORLD"
        ),
    ]
    _, series = window(h, NOW.date(), NOW)
    assert series["WORLD"] == [0] * 60


def test_verified_context_and_observed(setup):
    from app.analysts.service import command, preview, run, session
    from app.recommendations.cli import sale
    from app.recommendations.outcomes import outcome
    from app.recommendations.routes import research_score
    from app.recommendations.service import detail
    from app.review.demo import demo as investigation

    e, s = setup
    investigation(e, s)
    with session(e, s) as db:
        token = preview(db, 2)
    ident = run(e, s, command(e, s, "weekly", token, 2, "off"))
    investigation(e, s, "catchup")
    i = generate(e, s)
    with session(e, s) as db:
        d = detail(db, i, Options())
        assert d["dependencies"]["note"] == ident and "+2.00%" in d["context"]["cards"][0]["text"]
        assert not outcome(e, db, i)["books"][-1]["terms"]
        score = research_score(db, i)
        assert score["counts"]["resolved"] == 1 and score["counts"]["unresolved"] == 1
        assert score["demand"]["incorrect"] == 1
    sale(e, s, i)
    with session(e, s) as db:
        result = outcome(e, db, i)
        book = result["books"][-1]
        assert result["cohort"]["horizons"]["1"]["modified"]["matched"] == 1
        assert book["result"]["quantity"] == ["400", "60", "0"] and book["result"]["cash"] == "3920"
        assert book["observed"][0]["quantity"] == "40"
        assert book["simulated"][1]["units"] == "-39.020408"
        assert {k: D(v) for k, v in book["terms"]["unchanged"].items()} == dict(
            strategy=D("44.6084528295"),
            timing=D("-49.5859640065"),
            owner=D(".995502235"),
            execution=D("3.982008942"),
            total=D(0),
        )
        outcome_at = journal.now(db)
    # The book is still confirmed in review time, but the market window has
    # not completed at this paper cutoff.
    with e.begin() as c:
        DB(c).run("update workspace set paper_time=:at", at=NOW)
    with session(e, s) as db:
        assert not outcome(e, db, i)["books"]
    with e.begin() as c:
        DB(c).run("update workspace set paper_time=:at", at=outcome_at)
        DB(c).run("""update analyst_policy set rights=rights || '{"display": false}'::jsonb""")
    with session(e, s) as db:
        assert detail(db, i, Options())["context"] is None
        assert research_score(db, i) is None


def test_non_netting_and_mixed_returns():
    h = example()
    # 58 flat returns then (+10%, -5%) and (-10%, +20%) in the equities.
    for bar in h.bars:
        bar.level = D(100)
    h.bars[-2].level = D(95)
    h.bars[-1].level = D(114)
    h.bars[-2].close = (D(110), D(95), D(100))
    h.bars[-1].close = (D(99), D(114), D(100))
    a, _, c = compare(
        example_snapshot(),
        dict(netting=False, lookthrough=False),
        [100] * 3,
        D(".10"),
        validate(composition(2), NOW),
        h,
        NOW.date(),
        NOW,
        Options(),
    )["cases"]
    assert c["funded"]["funds"]["CASHX"] == 0
    assert c["funded"]["cash"] == 0
    assert c["funded"]["unsettled"] == D("4997.50")
    assert c["funded"]["nav"] == D("49997.50")
    # 80/20 daily mix yields +7% then -4%. Sample variance via raw moments.
    variance = (D(".0065") - D(".03") ** 2 / 60) / 59
    assert abs(a["risk"]["vol"] - (variance * 252).sqrt()) < D("1e-20")
    assert a["risk"]["loss"] == D(".04")
    assert a["risk"]["net"] == D(".0272")


def test_identical_disjoint_and_ambiguous():
    original = composition(2)

    def row(fund, issuer):
        return dict(fund=fund, issuer=issuer, country="US", sector="chips", weight="1")

    for other, overlap in (("one", 1), ("two", 0)):
        rows = [row("WORLD", "one"), row("CHIPS", other), original["rows"][-1]]
        file = validate(original | dict(rows=rows), NOW)
        assert exposure(file, [D(1)] * 3, D(0))["overlap"] == overlap
    for change in (dict(country="CA"), dict(weight=True), dict(weight="NaN"), dict(issuer="world")):
        rows = [row("WORLD", "one"), row("CHIPS", "one") | change, original["rows"][-1]]
        with pytest.raises(ValueError):
            validate(original | dict(rows=rows), NOW)


def test_suspension_and_state_change(practice):
    e, s, client = practice
    ident = generate(e, s)
    path = f"/v1/recommendations/{ident}"
    d = client.get(path).json()
    headers = {"X-Research": "1", "If-Match": "1", "Idempotency-Key": "stage"}
    r = client.post(
        "/v1/experiments/" + d["card"]["trial"] + "/stage",
        json=dict(stage="suspended", reason="Verify evidence", evidence="New revision"),
        headers=headers,
    )
    assert r.status_code == 200
    assert (
        client.post(
            path + "/review",
            json=dict(token=d["token"], options={}),
            headers=headers | {"Idempotency-Key": "later"},
        ).status_code
        == 412
    )
    with e.connect() as c:
        assert not DB(c).one("select seq from decision")


def test_delayed_follow_and_correction(practice):
    e, s, client = practice
    ident = generate(e, s)
    path = f"/v1/recommendations/{ident}"
    for version, choice in enumerate(["defer", "follow"], 1):
        opts = {"choice": choice}
        headers = {"X-Research": "1", "If-Match": str(version), "Idempotency-Key": choice}
        d = client.post(path + "/compare", json=opts, headers=headers).json()
        r = client.post(
            path + "/review", json=dict(token=d["token"], options=opts), headers=headers
        )
        assert r.status_code == 200
    cohort = client.get("/v1/recommendations/cohort").json()
    assert cohort["totals"] == {"followed": 1}
    assert cohort["horizons"]["1"]["delayed"]["censored"] == 1
    demo.seed(e, store(s), "correct")
    jobs.sweep(e)
    replacement = generate(e, s)
    assert not client.get(f"/v1/recommendations/{replacement}").json()["card"]["events"]
    cohort = client.get("/v1/recommendations/cohort").json()
    assert cohort["totals"] == {"hold": 1} and cohort["rows"][-1]["invalidated"] == 2
    assert len(client.get(path).json()["card"]["events"]) == 2


def test_no_remote_work_or_damaged_input(practice, monkeypatch):
    from app.analysts.cli import counters
    from app.recommendations.service import verify

    e, s, client = practice
    monkeypatch.setenv("GROQ_API_KEY", "invalid-test-key")
    before = counters(e, s)
    ident = generate(e, s)
    path = f"/v1/recommendations/{ident}"
    d = client.get(path).json()
    assert (
        client.post(
            path + "/compare", json=dict(chips_bp=1200), headers={"X-Research": "1"}
        ).status_code
        == 200
    )
    assert client.post(path + "/compare", json=dict(chips_bp=1200)).status_code == 403
    assert client.get(path).headers["cache-control"] == "no-store"
    with e.begin() as c:
        db = DB(c)
        db.run("set transaction read only")
        verify(db, s)
    assert counters(e, s) == before
    obj = s.objects / d["dependencies"]["dataset"]
    obj.write_bytes(b"damaged")
    assert client.get(path).status_code == 409
    with e.begin() as c:
        db = DB(c)
        db.run("set transaction read only")
        with pytest.raises(journal.Conflict):
            verify(db, s)
    assert obj.read_bytes() == b"damaged"


def test_partial_composition_does_not_invent_unchanged_comparator():
    unchanged, exit_chips, _ = compare(
        example_snapshot(),
        dict(netting=True, lookthrough=False),
        [100] * 3,
        D(".10"),
        validate(composition(1), NOW),
        example(),
        NOW.date(),
        NOW,
        Options(chips_bp=0),
    )["cases"]
    assert "sector" not in unchanged["impacts"]["funded"]
    sector = exit_chips["impacts"]["funded"]["sector"]
    assert sector["shock"] == -1200
    assert sector["difference"] is None


def test_cohort_does_not_disclose_unpublished_practice_trials(practice):
    e, s, client = practice
    path = "/v1/recommendations/cohort"
    assert client.get(path).json()["rows"] == []
    ident = generate(e, s)
    card = client.get(f"/v1/recommendations/{ident}").json()["card"]
    assert [r["id"] for r in client.get(path).json()["rows"]] == [card["id"]]


def test_last_clock_tick_does_not_offer_unusable_confirmation(practice):
    from datetime import datetime

    e, s, client = practice
    path = f"/v1/recommendations/{generate(e, s)}"
    expiry = datetime.fromisoformat(client.get(path).json()["card"]["expires"])
    with e.begin() as conn:
        DB(conn).run("update workspace set paper_time=:t", t=expiry - timedelta(microseconds=1))
    result = client.post(path + "/compare", json={}, headers={"X-Research": "1"}).json()
    assert result["card"]["status"] == "action"
    assert result["token"] is None


def test_damaged_note_does_not_hide_independent_arithmetic(setup):
    from app.analysts.service import command, preview, run, session
    from app.recommendations.service import detail, verify
    from app.review.demo import demo as investigation

    e, s = setup
    investigation(e, s)
    with session(e, s) as db:
        token = preview(db, 2)
    note = run(e, s, command(e, s, "weekly", token, 2, "off"))
    demo.seed(e, store(s), None)
    jobs.sweep(e)
    ident = generate(e, s)
    with session(e, s) as db:
        original = detail(db, ident, Options())
        assert original["context"] and original["token"]
    with e.begin() as conn:
        DB(conn).run("update analyst_note set checksum='damaged' where job=:i", i=note)
    with session(e, s) as db:
        current = detail(db, ident, Options())
        assert current["context"] is None and current["token"] is None
        assert current["analysis"] == original["analysis"]
        with pytest.raises(journal.Conflict):
            verify(db, s)


def test_competing_targets_after_composition_replacement(practice):
    e, s, client = practice
    old = generate(e, s, 1)
    headers = {"X-Research": "1", "If-Match": "1"}

    def preview(ident, target):
        options = {"chips_bp": target}
        r = client.post(f"/v1/recommendations/{ident}/compare", json=options, headers=headers)
        assert r.status_code == 200 and r.json()["token"]
        return dict(token=r.json()["token"], options=options)

    def submit(ident, body, key):
        return client.post(
            f"/v1/recommendations/{ident}/review",
            json=body,
            headers=headers | {"Idempotency-Key": key},
        ).status_code

    stale = preview(old, 1200)
    current = generate(e, s, 2)
    assert submit(old, stale, "stale") == 412
    alternatives = [preview(current, target) for target in (1200, 1300)]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda i: submit(current, alternatives[i], f"choice-{i}"), (0, 1)))
    assert sorted(results) == [200, 412]
    winner = results.index(200)
    with e.connect() as conn:
        db = DB(conn)
        assert [
            D(row["target"]) for row in db.all("select body->>'target_weight' target from decision")
        ] == [D(".12") if winner == 0 else D(".13")]
        assert not db.one("select seq from review_event where kind='execution'")


def test_private_and_malformed_imports_do_not_enter_phase9(practice):
    e, s, client = practice
    snap = example_snapshot().model_dump(mode="json")
    path = "/v1/portfolio-imports"
    for i, (body, status) in enumerate(
        [
            (snap | {"portfolio": "Practice-owner"}, 422),
            (snap | {"portfolio": "Private", "fictional": True}, 422),
            (snap | {"portfolio": "Private", "currency": "EUR"}, 422),
            (snap | {"portfolio": "Private", "positions": [snap["positions"][0]] * 2}, 422),
            (snap | {"portfolio": "Private", "total": "49999.989"}, 422),
            (snap | {"portfolio": "Private", "total": "49999.99"}, 200),
        ]
    ):
        result = client.post(
            path, json=body, headers={"X-Research": "1", "Idempotency-Key": f"import-{i}"}
        )
        assert result.status_code == status, result.text
    assert result.json()["fictional"] is False
    assert client.get("/v1/recommendations/cohort").json()["rows"] == []
    assert client.get("/v1/recommendations", headers={"Host": "example.invalid"}).status_code == 403
    with e.connect() as conn:
        assert not DB(conn).one("select id from holding where portfolio='Private'")
