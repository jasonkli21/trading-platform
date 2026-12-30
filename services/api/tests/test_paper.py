from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal as D
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core import DB, clean
from app.http import create_app
from app.paper import journal as j
from app.paper.examples import NOW, example, example_snapshot
from app.paper.inputs import Pending
from app.paper.rules import evaluate, hydrate


@pytest.fixture
def desk(setup):
    engine, s = setup
    with engine.begin() as c:
        DB(c).run("update workspace set paper_time=:t", t=NOW)
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 123)
    ) as client:
        yield engine, client


def post(client, path, body=None, version=0, key=None, status=200):
    r = client.post(
        "/v1/" + path,
        json=body,
        headers={
            "X-Research": "1",
            "If-Match": str(version),
            "Idempotency-Key": key or str(uuid4()),
        },
    )
    assert r.status_code == status, r.text[:500]
    return r.json()


def sweep(engine):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        for t in db.all("select * from trial where portfolio is not null"):
            j.schedule(db, j.now(db), t)


def setup_card(engine, client):
    d = post(client, "practice")
    post(client, f"portfolio-imports/{d['id']}/confirm")
    data = post(client, "datasets", example().model_dump(mode="json"))
    post(
        client,
        "experiments",
        dict(
            dataset=data["id"],
            portfolio="Practice",
            start="2026-01-02",
            end="2026-10-30",
            sample="exploratory",
            downside=".05",
            sacrifice=".01",
            sandbox=True,
        ),
        status=202,
    )
    sweep(engine)
    sweep(engine)
    cards = client.get("/v1/paper").json()["proposals"]
    assert len(cards) == 1
    return cards[0]


def test_import(desk):
    engine, client = desk
    body = example_snapshot().model_dump(mode="json")
    body["portfolio"] = "External"
    for invalid in [
        dict(total=4),
        dict(universe=["WORLD", "CHIPS", "world"]),
        dict(currency="EUR"),
        dict(positions=body["positions"] * 2),
        dict(pending=None),
        dict(as_of="2027-01-01T12:00Z"),
    ]:
        post(client, "portfolio-imports", body | invalid, status=422)
    one, two = [post(client, "portfolio-imports", body) for _ in range(2)]
    path = f"portfolio-imports/{one['id']}/confirm"
    assert post(client, path, key="same") == post(client, path, key="same")
    post(client, path, status=412)
    post(client, f"portfolio-imports/{two['id']}/confirm", key="same", status=409)
    post(client, f"portfolio-imports/{two['id']}/confirm", status=412)
    post(
        client,
        "portfolio-imports",
        body | dict(as_of="2026-09-01T12:00Z", source_revision="2", positions=[], total="0"),
        status=409,
    )
    assert not client.get("/v1/paper").json()["holdings"][0]["fictional"]


def test_rules():
    info = hydrate(clean(example().info()))
    snap = example_snapshot()

    def run(stage="paper", **opts):
        return evaluate(
            info, snap, dict(netting=True, lookthrough=False) | opts, stage, NOW.date(), NOW
        )

    assert run("shadow")["status"] == "watch"
    assert run(lookthrough=True)["status"] == "blocked"
    snap.pending = [Pending(asset="CHIPS", value=D(-1000))]
    plan = run()["plan"]
    assert plan["legs"][1]["desired"] == -4000 and plan["legs"][2]["feasible"] < 4000
    assert run(netting=False)["plan"]["legs"][2]["feasible"] == 0
    snap.pending = []
    for r in info["months"].values():
        r["level"] = "100"
    assert run()["signal"]["sector"] == D(".1")
    info["months"]["2026-10-30"]["level"] = "101"
    assert run()["status"] == "hold"
    snap.positions[1].asset = "CASHX"
    assert run()["plan"]["legs"][2]["action"] == "exit"
    del info["months"]["2026-03-31"]
    assert run()["status"] == "blocked"


def test_resize(desk):
    engine, client = desk
    c = setup_card(*desk)
    assert c["status"] == "action" and c["body"]["signal"]["mean"] == "100"
    assert c["body"]["model_open"] == "2026-11-02T14:30:00Z"
    assert datetime.fromisoformat(c["expires"]) == datetime.fromisoformat("2026-11-02T21:00:00Z")
    plan = c["body"]["plan"]
    assert D(plan["indicative_cost"]) == 5
    assert [D(leg["feasible"]) for leg in plan["legs"]] == [0, -5000, D("4995.0024")]
    path = f"proposals/{c['id']}/"
    body = dict(choice="resize", target_weight=".12")
    for weight in ("-.01", ".21"):
        post(client, path + "decisions", body | dict(target_weight=weight), 1, status=422)
    preview = post(client, path + "preview", body, 1)
    assert D(preview["legs"][1]["desired"]) == -4000
    post(client, path + "decisions", dict(choice="defer"), 1)
    assert client.get("/v1/proposals").json()[0]["expires"] == c["expires"]
    for _ in range(2):
        post(client, path + "decisions", body, 2, "repeat")
    post(client, path + "decisions", body, 1, "repeat", 409)
    post(client, path + "decisions", body, 3, status=409)
    latest = client.get("/v1/proposals").json()[0]
    assert latest["events"][-1]["body"]["plan"] == preview and latest["body"]["plan"] == plan


@pytest.mark.parametrize("cause", ["new", "expiry", "suspend", "correction", "race"])
def test_stale(desk, cause):
    engine, client = desk
    c = setup_card(*desk)
    path = f"proposals/{c['id']}/decisions"
    if cause == "new":
        d = post(client, "practice")
        post(client, f"portfolio-imports/{d['id']}/confirm", version=1)
    if cause == "expiry":
        with engine.begin() as conn:
            DB(conn).run("update workspace set paper_time=:t", t=c["expires"])
    if cause == "suspend":
        body = dict(stage="suspended", reason="Review data", evidence="new release")
        route = f"experiments/{c['trial']}/stage"
        post(client, route, body | dict(stage="manual"), 1, status=409)
        post(client, route, body, 1)
        post(client, route, body, 1, status=412)
    if cause == "correction":
        post(client, "datasets", example(revision=2, correct=True).model_dump(mode="json"))
        sweep(engine)
        cards = client.get("/v1/proposals").json()
        assert [r["body"]["signal"]["mean"] for r in cards] == ["101", "100"]
    if cause == "race":

        def send(choice):
            return client.post(
                "/v1/" + path,
                json=dict(choice=choice),
                headers={"X-Research": "1", "If-Match": "1", "Idempotency-Key": choice},
            ).status_code

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(send, ["follow", "skip"])) == [200, 412]
        return
    post(client, path, dict(choice="follow"), 1, status=409)


@pytest.mark.parametrize("choice", ["follow", "resize", "skip", "defer", None])
def test_forward(desk, setup, choice):
    from datetime import date

    from app.paper import jobs
    from app.storage import store

    engine, client = desk
    s = setup[1]
    storage = store(s)
    card = setup_card(*desk)
    if choice:
        post(
            client,
            f"proposals/{card['id']}/decisions",
            dict(choice=choice, target_weight=".12" if choice == "resize" else None),
            1,
        )
    with engine.begin() as c:
        DB(c).run("update workspace set paper_time='2026-11-02T22:00Z'")
    post(client, "datasets", example(revision=2, through=date(2026, 11, 2)).model_dump(mode="json"))
    jobs.sweep(engine)
    for _ in range(3):
        assert jobs.once(engine, storage)
    assert not jobs.once(engine, storage)
    assert jobs.verify_all(engine, storage) == 3
    trial = client.get("/v1/experiments/" + card["trial"]).json()
    latest = trial["runs"][0]
    assert latest["forward"] and latest["summary"]["expired"] == int(choice in (None, "defer"))
    r = client.get("/v1/runs/" + latest["id"])
    assert r.headers["cache-control"] == "no-store"
    result = r.json()
    model = result["paths"]["model"]
    assert model["events"][0]["at"] == "2026-11-02T14:30:00+00:00"
    assert model["events"][0]["observed"] == "2026-11-02T22:00:00.000001+00:00"
    assert all(D(path["values"][0]["nav"]) == 50000 for path in result["paths"].values())
    human = result["paths"]["discretionary"]
    if choice in ("skip", "defer", None):
        assert not human["events"] and D(human["values"][-1]["nav"]) == 49800
    else:
        assert human["events"][0]["at"] == "2026-11-02T21:00:00+00:00"
        assert D(human["events"][0]["sector"]) == D(".12" if choice == "resize" else ".1")
    if choice == "follow":
        assert human == result["paths"]["delayed"]
        with engine.begin() as c:
            DB(c).run("update paper_result set summary='{}' where run=:i", i=latest["id"])
        with pytest.raises(j.Conflict, match="digest"):
            jobs.verify_run(engine, storage, latest["id"])
    if choice == "skip":
        with engine.connect() as c:
            obj = j.dataset(DB(c), card["dataset"])
        (s.objects / obj["digest"]).write_bytes(b"broken")
        with pytest.raises(j.Conflict, match="corrupt"):
            jobs.verify_run(engine, storage, latest["id"])


def test_held_writer(setup):
    from app.paper.routes import package
    from app.storage import store

    engine, s = setup
    prepared = package(store(s), example())
    with engine.begin() as writer:
        db = DB(writer)
        db.lock()
        at = j.now(db)
        ident = j.collect(db, at, prepared)["id"]
        h = j.preview(db, at, example_snapshot(), True)
        j.commit(db, at, h["id"], 0)
        with engine.begin() as other:
            j.confirm(DB(other))
            cutoff = j.now(DB(other))
    with engine.begin() as c:
        db = DB(c)
        rows = [j.dataset(db, ident), j.head(db, "Practice")]
        assert not any(j.known(db, r, j.now(db)) for r in rows)
        j.confirm(db)
        assert not any(j.known(db, r, cutoff) for r in rows)
        assert all(j.known(db, r, j.now(db)) for r in rows)


def test_fenced_publication_and_suspension(desk, setup, monkeypatch):
    from app.paper import jobs
    from app.storage import store
    from app.worker import Stale, fence, lease

    engine, client = desk
    storage = store(setup[1])
    card = setup_card(*desk)
    with engine.begin() as c:
        db = DB(c)
        lost = lease(db, jobs.wall(db), ["paper"])
        db.run("update work set until_at=clock_timestamp() where key=:k", k=lost["key"])
    assert jobs.once(engine, storage)
    with engine.begin() as c, pytest.raises(Stale):
        fence(DB(c), lost, jobs.wall(DB(c)))
    compute = jobs.compute
    route = f"experiments/{card['trial']}/stage"

    def change(name, rev, status=200):
        return post(
            client,
            route,
            dict(stage=name, reason="Change of policy", evidence="New evidence"),
            rev,
            status=status,
        )

    def pause(*args):
        change("suspended", 1)
        return compute(*args)

    monkeypatch.setattr(jobs, "compute", pause)
    assert jobs.once(engine, storage)
    with engine.connect() as c:
        db = DB(c)
        assert len(db.all("select * from paper_result")) == 1
        assert db.one("select * from work where state='cancelled'")
    change("resume", 2)
    change("retired", 3)
    change("resume", 4, 409)


def test_hold_and_authorization(desk, setup):
    from dataclasses import replace

    engine, client = desk
    s = setup[1]
    assert all(
        "/paper" not in r.path and "/proposals" not in r.path
        for r in create_app(replace(s, mode="connected")).routes
        if hasattr(r, "path")
    )
    assert client.post("/v1/practice").status_code == 403
    with TestClient(
        create_app(replace(s, env={"PAPER": "off"})),
        base_url="http://localhost",
        client=("127.0.0.1", 123),
    ) as other:
        post(other, "practice", status=409)
        assert not other.get("/v1/paper").json()["enabled"]
    snap = example_snapshot().model_dump(mode="json") | dict(portfolio="private-name")
    d = post(client, "portfolio-imports", snap)
    post(client, f"portfolio-imports/{d['id']}/confirm")
    data = post(client, "datasets", example().model_dump(mode="json"))
    post(
        client,
        "experiments",
        dict(
            dataset=data["id"],
            portfolio="private-name",
            start="2026-01-02",
            end="2026-10-30",
            sample="exploratory",
            downside=".05",
            sacrifice=".01",
            sandbox=True,
        ),
        status=409,
    )
    with engine.connect() as c:
        assert not DB(c).one("select * from command where result::text like '%private-name%'")


def test_reviewed_promotion_on_append_only_history(desk, setup):
    """Controlled loss trend exercises the reconstructed contract, never live evidence."""
    from datetime import date

    from app.paper import jobs
    from app.storage import store

    engine, client = desk
    storage = store(setup[1])

    def history(rev, end):
        h = example(True, rev, through=end)
        h.actions = []
        h.vintage = "reconstructed"
        for i, b in enumerate(h.bars):
            b.open = b.close = (D(100), D(2000 - i) / 10, D(100))
        return post(client, "datasets", h.model_dump(mode="json"))

    d = post(client, "practice")
    post(client, f"portfolio-imports/{d['id']}/confirm")
    data = history(1, NOW.date())
    spec = dict(
        dataset=data["id"],
        portfolio="Practice",
        start="2024-01-02",
        end="2026-10-30",
        sample="held-out",
        downside=".01",
        sacrifice=".01",
    )
    trial = post(client, "experiments", spec, status=202)
    post(client, "experiments", spec | dict(sacrifice=".2"), status=409)
    path = f"experiments/{trial['id']}/stage"
    body = dict(stage="shadow", reason="Review limits", evidence="Controlled test of promotion")
    post(client, path, body, 1, status=409)
    assert jobs.once(engine, storage)
    # An intact summary is insufficient when the underlying ledger is missing.
    with engine.connect() as c:
        key = DB(c).one("select digest from paper_result")["digest"]
    obj = setup[1].objects / key
    data_bytes = obj.read_bytes()
    obj.write_bytes(b"corrupt")
    post(client, path, body, 1, status=409)
    obj.write_bytes(data_bytes)
    post(client, path, body, 1)
    jobs.sweep(engine)
    assert client.get("/v1/proposals").json()[0]["status"] == "watch"
    post(client, path, body | dict(stage="paper"), 2, status=409)
    with engine.begin() as c:
        DB(c).run("update workspace set paper_time='2026-11-30T22:00Z'")
    history(2, date(2026, 11, 30))
    # A fresh fictional head is explicitly reviewed at the new month-end.
    d = post(client, "practice")
    post(client, f"portfolio-imports/{d['id']}/confirm", version=1)
    jobs.sweep(engine)
    for _ in range(2):
        assert jobs.once(engine, storage)
    post(client, path, body | dict(stage="paper"), 2)
    post(client, path, body | dict(stage="manual"), 3, status=409)
    jobs.sweep(engine)
    assert client.get("/v1/proposals").json()[0]["status"] == "action"
    assert jobs.verify_all(engine, storage) == 3


def test_correction_on_worker_outage(desk, setup):
    from datetime import date

    from app.paper import jobs
    from app.storage import store

    engine, client = desk
    card = setup_card(*desk)
    post(client, f"proposals/{card['id']}/decisions", dict(choice="follow"), 1)
    post(client, "datasets", example(revision=2, correct=True).model_dump(mode="json"))
    with engine.begin() as c:
        DB(c).run("update workspace set paper_time='2026-11-02T22:00Z'")
    post(
        client,
        "datasets",
        example(revision=3, correct=True, through=date(2026, 11, 2)).model_dump(mode="json"),
    )
    jobs.sweep(engine)
    for _ in range(3):
        assert jobs.once(engine, store(setup[1]))
    latest = client.get("/v1/experiments/" + card["trial"]).json()["runs"][0]
    result = client.get("/v1/runs/" + latest["id"]).json()
    assert not result["paths"]["discretionary"]["events"]
    assert client.get("/v1/proposals").json()[-1]["status"] == "superseded"
    assert jobs.verify_all(engine, store(setup[1])) == 3


def test_pending_reservation_and_stale_snapshot(desk):
    engine, client = desk
    d = post(client, "practice?pending=true")
    post(client, f"portfolio-imports/{d['id']}/confirm")
    data = post(client, "datasets", example().model_dump(mode="json"))
    spec = dict(
        dataset=data["id"],
        portfolio="Practice-pending",
        start="2026-01-02",
        end="2026-10-30",
        sample="exploratory",
        downside=".05",
        sacrifice=".01",
        sandbox=True,
    )
    post(client, "experiments", spec, status=202)
    sweep(engine)
    c = client.get("/v1/proposals").json()[0]
    assert c["status"] == "blocked" and "outstanding" in c["body"]["reason"]
    assert D(c["body"]["plan"]["legs"][1]["desired"]) == -4000
    assert D(c["body"]["plan"]["legs"][2]["feasible"]) == D("3996.0019")
    post(
        client,
        f"proposals/{c['id']}/decisions",
        dict(choice="resize", target_weight=".12"),
        1,
        status=409,
    )
    assert not client.get("/v1/proposals").json()[0]["events"]
    with engine.begin() as conn:
        DB(conn).run("update workspace set paper_time='2026-11-02T16:00Z'")
    old = post(client, "practice")
    post(client, f"portfolio-imports/{old['id']}/confirm")
    post(client, "experiments", spec | dict(portfolio="Practice"), status=202)
    # A November registration cannot recover the October opportunity.
    sweep(engine)
    assert client.get("/v1/proposals").json()[0]["status"] == "pending"


def test_stale_and_late():
    from datetime import timedelta

    info = hydrate(clean(example().info()))
    policy = dict(netting=True, lookthrough=False)
    stale = evaluate(
        info, example_snapshot(NOW - timedelta(days=2)), policy, "paper", NOW.date(), NOW
    )
    assert stale["status"] == "blocked" and "holdings" in stale["reason"]
    late = datetime.fromisoformat("2026-11-02T15:00Z")
    assert evaluate(info, example_snapshot(), policy, "paper", NOW.date(), late)[
        "model_open"
    ] == datetime.fromisoformat("2026-11-03T14:30Z")
    assert (
        evaluate(info, example_snapshot(), policy, "paper", NOW.date(), late + timedelta(hours=6))[
            "status"
        ]
        == "blocked"
    )


def test_direct_connected_commands(desk):
    from app.paper.inputs import Review

    engine, client = desk
    card = setup_card(engine, client)
    with engine.connect() as conn:
        db = DB(conn)
        db.run("update workspace set mode='connected'")
        with pytest.raises(j.Conflict, match="Local only"):
            j.decide(db, j.now(db), card["id"], 1, Review(choice="follow"))
        with pytest.raises(j.Conflict, match="Local only"):
            j.schedule(db, j.now(db), j.trial(db, card["trial"]))


def test_renamed_holdout(desk):
    engine, client = desk
    setup_card(engine, client)
    other = example().model_dump(mode="json") | dict(stream="NewName")
    data = post(client, "datasets", other)
    post(
        client,
        "experiments",
        dict(
            dataset=data["id"],
            start="2026-01-02",
            end="2026-10-30",
            sample="held-out",
            downside="0",
            sacrifice="1",
        ),
        status=409,
    )


def test_racing_snapshot_heads(desk):
    engine, client = desk
    paths = [f"portfolio-imports/{post(client, 'practice')['id']}/confirm" for _ in range(2)]

    def commit(path):
        return client.post(
            "/v1/" + path,
            json={},
            headers={"X-Research": "1", "If-Match": "0", "Idempotency-Key": str(uuid4())},
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(commit, paths)) == [200, 412]
    assert len(client.get("/v1/paper").json()["holdings"]) == 1


def test_past_raw_revision_cannot_splice(desk, setup):
    from datetime import date

    from app.paper import jobs
    from app.storage import store

    engine, client = desk
    card = setup_card(engine, client)
    with engine.begin() as c:
        DB(c).run("update workspace set paper_time='2026-11-02T22:00Z'")
    h = example(revision=2, through=date(2026, 11, 2)).model_dump(mode="json")
    h["actions"] = [dict(day="2026-10-30", asset="WORLD", kind="split", value="2")]
    for b in h["bars"][-2:]:
        b["open"][0] = b["close"][0] = "50"
    post(client, "datasets", h)
    jobs.sweep(engine)
    for _ in range(3):
        assert jobs.once(engine, store(setup[1]))
    latest = client.get("/v1/experiments/" + card["trial"]).json()["runs"][0]
    assert latest["state"] == "failed" and "economic" in latest["reason"]


def test_no_backdated_opening_during_catchup(desk):
    from datetime import date

    engine, client = desk
    with engine.begin() as conn:
        DB(conn).run("update workspace set paper_time='2026-09-30T22:00Z'")
    d = post(client, "practice")
    post(client, f"portfolio-imports/{d['id']}/confirm")
    h = example(through=date(2026, 9, 30))
    data = post(client, "datasets", h.model_dump(mode="json"))
    post(
        client,
        "experiments",
        dict(
            dataset=data["id"],
            portfolio="Practice",
            start="2026-01-02",
            end="2026-09-30",
            sample="exploratory",
            downside=".05",
            sacrifice=".01",
            sandbox=True,
        ),
        status=202,
    )
    with engine.begin() as conn:
        DB(conn).run("update workspace set paper_time=:t", t=NOW)
    d = post(client, "practice")
    post(client, f"portfolio-imports/{d['id']}/confirm", version=1)
    post(client, "datasets", example(revision=2).model_dump(mode="json"))
    sweep(engine)
    with engine.connect() as conn:
        m = DB(conn).one("select manifest from paper_run where forward")["manifest"]
    assert [c["body"]["status"] for c in m["cards"]] == ["blocked", "action"]
    from app.paper.simulation import run

    h2 = example(revision=2)
    tape = dict(zip([r["digest"] for r in m["tape"]], [h, h2], strict=True))
    result = run(m, h2, tape)
    assert result["summary"]["start"] == "2026-10-30"
    assert result["summary"]["blocked"] == 1
    # October was outside the September registration, but already shown forward.
    newest = client.get("/v1/paper").json()["datasets"][0]
    post(
        client,
        "experiments",
        dict(
            dataset=newest["id"],
            start="2026-10-01",
            end="2026-10-30",
            sample="held-out",
            downside=".01",
            sacrifice=".01",
        ),
        status=409,
    )


def test_interrupted_after_object_write(desk, setup, monkeypatch):
    from app.paper import jobs
    from app.storage import store
    from app.worker import watchdog

    engine, client = desk
    setup_card(*desk)
    storage = store(setup[1])
    original = jobs.prepare

    def interrupt(*args):
        original(*args)
        with engine.begin() as conn:
            db = DB(conn)
            db.run("set local lock_timeout='1s'")
            watchdog(db, NOW)
        raise SystemExit

    with monkeypatch.context() as patch:
        patch.setattr(jobs, "prepare", interrupt)
        with pytest.raises(SystemExit):
            jobs.once(engine, storage)
    with engine.begin() as conn:
        db = DB(conn)
        assert not db.one("select * from paper_result")
        db.run("update work set until_at=clock_timestamp() where state='leased' and kind='paper'")
    jobs.sweep(engine)
    while jobs.once(engine, storage):
        pass
    assert jobs.verify_all(engine, storage) == 2


def test_self_consistent_forged_result_still_fails_replay(desk, setup):
    from app.paper import jobs
    from app.storage import prepare, store

    engine, client = desk
    setup_card(engine, client)
    storage = store(setup[1])
    assert jobs.once(engine, storage)
    with engine.connect() as conn:
        ident = DB(conn).one("select run from paper_result")["run"]
    forged = jobs.read_result(engine, storage, ident)
    forged["paths"]["model"]["values"][0]["nav"] = "999999"
    _, key, generation = prepare(storage, [forged])[0]
    with engine.begin() as conn:
        DB(conn).run(
            "update paper_result set digest=:k,generation=:g where run=:i",
            k=key,
            g=generation,
            i=ident,
        )
    with pytest.raises(j.Conflict, match="Replay mismatch in paths"):
        jobs.verify_run(engine, storage, ident)


def test_held_stage_cannot_cross_cutoff(desk):
    from app.paper.inputs import Transition

    engine, client = desk
    card = setup_card(engine, client)
    with engine.begin() as conn:
        DB(conn).run("update workspace set paper_time=null")
    with engine.begin() as writer:
        db = DB(writer)
        db.lock()
        j.transition(
            db,
            j.now(db),
            card["trial"],
            1,
            Transition(stage="suspended", reason="Check timing", evidence="New information"),
        )
        with engine.begin() as reader:
            other = DB(reader)
            j.confirm(other)
            assert j.stage(other, card["trial"])["name"] == "paper"
            cutoff = j.now(other)
    with engine.begin() as conn:
        db = DB(conn)
        st = j.stage(db, card["trial"])
        assert st["name"] == "suspended"
        j.confirm(db)
        assert not j.known(db, st, cutoff)
        assert j.known(db, st, j.now(db))
        assert not j.active(db, j.trial(db, card["trial"]), j.now(db))
