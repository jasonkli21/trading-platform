import pytest
from fastapi.testclient import TestClient

from app.charts import series
from app.core import DB
from app.history import intake
from app.history.reader import Decision
from app.history.snapshots import generation
from app.http import create_app
from app.integrations.policy import Denied
from app.paper import demo, jobs
from app.recommendations.service import generate
from app.storage import store


def local(s):
    return TestClient(create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 123))


def test_summary_boundary_and_replacement(setup):
    engine, s = setup
    demo.seed(engine, store(s), None)
    jobs.sweep(engine)
    with local(s) as client:
        url = "/v1/dashboard"
        scope = client.get("/v1/today").headers["x-workspace"]
        assert len(scope) == 24
        assert client.get(url, headers={"X-Workspace": "foreign"}).status_code == 403
        assert client.get(url, headers={"Host": "foreign"}).status_code == 403
        assert not client.get(url).json()["published"]
        ident = generate(engine, s)
        result = client.get(url, headers={"X-Workspace": scope})
        assert result.headers["cache-control"] == "no-store"
        assert "token" not in result.text and "events" not in result.text
        (item,) = result.json()["items"]
        assert item["ready"] and item["explanation"] == ident
        demo.seed(engine, store(s), "correct")
        jobs.sweep(engine)
        assert not client.get(url).json()["items"][0]["ready"]
        amended = generate(engine, s)
        assert amended != ident
        (item,) = client.get(url).json()["items"]
        assert item["explanation"] == amended and item["status"] == "hold"
        assert not item["ready"]
        assert client.get(url + "/paths/" + "0" * 64).status_code == 409


def test_published_opportunity_cannot_use_legacy_confirmation(setup):
    engine, s = setup
    demo.seed(engine, store(s), None)
    jobs.sweep(engine)
    with local(s) as client:
        (card,) = client.get("/v1/proposals").json()
        generate(engine, s)
        r = client.post(
            f"/v1/proposals/{card['id']}/decisions",
            json={"choice": "resize", "target_weight": "0.13", "reason": "Fictional control"},
            headers={
                "Origin": "http://127.0.0.1",
                "X-Research": "1",
                "If-Match": str(card["version"]),
                "Idempotency-Key": "legacy-after-publication",
            },
        )
        assert r.status_code == 412, r.text
        assert client.get("/v1/proposals").json()[0]["events"] == []


def test_inventory_and_gaps(setup):
    engine, s = setup
    intake.sync(engine, s)
    with engine.connect() as conn:
        data = intake.load(DB(conn), s, audit=True)
    v = generation(data[0])
    args = dict(day="2025-12-31", mode="reconstructed", cutoff="2025-12-31T23:00Z")
    with local(s) as client:

        def market(**kw):
            return client.get(
                "/v1/dashboard/series", params=dict(args, version=v, asset="NOVA") | kw
            )

        view = market().json()
        assert len(view["prices"]) == 252
        assert view["prices"][-2]["value"] is None
        assert view["prices"][-2]["day"] == "2025-12-30"
        assert market(version=v + 1).status_code == 409
        assert market(asset="CHIPS").status_code == 409
        assert market(mode="invalid").status_code == 422
        assert market(cutoff="2026-01-02T15:00Z").json()["prices"][-2]["value"]
        quarters = view["quarters"]
        assert len({r["day"] for r in quarters}) == len(quarters) > 4
        assert all(r["fields"]["pe"] is None for r in quarters)
        assert "missing share-basis evidence" in quarters[-1]["event"]
        repaired = market(cutoff="2026-01-02T15:00Z").json()
        assert any(r["fields"]["pe"] for r in repaired["quarters"])
        assert not market(asset="CHIP").json()["quarters"]
        assert market(mode="observed").json().get("prices", []) == []
    next(iter(data[0].values()))["plan"]["rights"]["display"] = False
    with pytest.raises(Denied):
        series(data, Decision(**args), "NOVA", generation(data[0]))
