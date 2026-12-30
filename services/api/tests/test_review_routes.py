from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.http import create_app
from app.review.demo import demo
from app.review.examples import example


def test_ui_contract(setup):
    e, s = setup
    demo(e, s, "missing")
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 123)
    ) as client:

        def post(path, body, version=0, key=None, status=200):
            r = client.post(
                "/v1/" + path,
                json=body,
                headers={
                    "X-Research": "1",
                    "Idempotency-Key": key or str(uuid4()),
                    "If-Match": str(version),
                },
            )
            assert r.status_code == status, r.text[:150]
            return r.json()

        desk = client.get("/v1/review").json()
        assert desk["enabled"] and len(desk["investigations"]) == 2
        path = "fills/imports"
        draft = post(path, {"csv_text": example()}, key="a")
        assert post(path, {"csv_text": example()}, key="a") == draft
        post(path, {"csv_text": example("missing")}, key="a", status=409)
        post(path, {"csv_text": "bad"}, status=422)
        confirm = path + "/" + draft["id"] + "/confirm"
        book = post(confirm, {}, draft["prior"], "b")
        assert post(confirm, {}, draft["prior"], "b") == book
        post(confirm, {}, draft["prior"], status=412)
        link = dict(event="Tape/F1", proposal="Lab-10")
        path = "portfolios/Lab/matches"
        post(path, link, book["rev"])
        post(path, link, book["rev"], status=412)
        assert len(client.get("/v1/portfolios/Lab/attribution").json()) == 4
        post("screens/1-2026-08-04/I00", dict(action="add"))
        post("screens/1-2026-08-04/I00", dict(action="dismiss", reason="late"), status=412)
        assert not client.get("/v1/paper-differences").json()["executions"]
    paths = create_app(replace(s, mode="connected")).openapi()["paths"]
    assert not any(
        p in paths for p in ("/v1/review", "/v1/weekly", "/v1/fills/imports", "/v1/proposals")
    )


def test_no_live_transport_on_demo_or_replay(setup, monkeypatch):
    from app.core import DB
    from app.delivery import Resend
    from app.providers import Live
    from app.review import extraction, jobs

    def denied(*args, **kwargs):
        raise AssertionError("Unexpected transport")

    monkeypatch.setattr(Live, "__init__", denied)
    monkeypatch.setattr(Resend, "send", denied)
    monkeypatch.setattr(extraction.Recording, "post", denied)
    for key in (
        "SEC_ID",
        "TIINGO_TOKEN",
        "MAIL_KEY",
        "GROQ_API_KEY",
        "CLOUDFLARE_API_TOKEN",
        "GEMINI_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    demo(*setup)
    monkeypatch.setattr(jobs, "fixtures", denied)
    with setup[0].connect() as c:
        db = DB(c)
        db.run("set transaction read only")
        assert jobs.verify(db)
        assert not db.one("select key from extraction_reservation")


def test_resumed_local_api_refuses_changed_mode(setup):
    from app.core import DB

    e, s = setup
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 123)
    ) as client:
        try:
            with e.begin() as c:
                DB(c).run("update workspace set mode='connected'")
            for path in ("paper", "review", "weekly", "fills/examples/complete"):
                assert client.get("/v1/" + path).status_code == 403
        finally:
            with e.begin() as c:
                DB(c).run("update workspace set mode='test'")
