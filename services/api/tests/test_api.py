import socket

import pytest
from fastapi.testclient import TestClient
from pytest_socket import SocketConnectBlockedError

from app.core import Settings
from app.demo import seed
from app.http import create_app


@pytest.fixture
def client(setup):
    with TestClient(
        create_app(setup[1]),
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 9999),
        headers={"X-Research": "1"},
    ) as client:
        yield client


def test_reads_and_version_checks(setup, client):
    seed(*setup)
    today = client.get("/v1/today").json()
    q = today["questions"][0]
    w = today["watchlists"][0]
    path = "/v1/questions/" + q["id"]
    timeline = path + "/timeline"
    first = client.get(timeline, params={"as_of": "2026-08-04T20:07:00Z"}).json()
    assert first[0]["body"]["main"]["state"] == "pending"
    assert client.get(timeline, params={"as_of": "2026-08-04T20:07:00"}).status_code == 422
    late = client.get(timeline, params={"limit": 1}).json()[0]
    before = client.get(timeline, params={"cursor": late["seq"]}).json()
    assert before[0]["body"]["main"]["state"] == "pending"
    assert before[1]["superseded"]
    assert client.get("/v1/watchlists/" + q["id"]).status_code == 404
    assert client.get("/v1/reports/" + today["reports"][0]["id"]).json()["corrections"]
    assert client.get("/v1/evidence/" + late["body"]["main"]["ids"][0]).json()["predecessor"]
    headers = {"Idempotency-Key": "example"}
    body = q["spec"] | {"title": "A second question"}
    a = client.post("/v1/questions", headers=headers, json=body)
    assert a.status_code == 201
    assert client.post("/v1/questions", headers=headers, json=body).json() == a.json()
    assert client.post("/v1/questions", headers=headers, json=q["spec"]).status_code == 409
    assert client.post("/v1/questions", json=body).status_code == 422
    assert client.patch(path, json=body, headers={"If-Match": "2"}).status_code == 412
    assert (
        client.patch(path, json=body | {"expiry": 0}, headers={"If-Match": "1"}).status_code == 422
    )
    assert (
        client.patch(path, json=body | {"paused": True}, headers={"If-Match": "1"}).status_code
        == 200
    )
    assert len(client.get(path).json()) == 2
    assert (
        client.patch(
            "/v1/watchlists/" + w["id"],
            json=w["spec"] | {"paused": True},
            headers={"If-Match": "1"},
        ).status_code
        == 200
    )
    assert client.get("/v1/coverage").json() == []
    assert (
        client.patch(
            "/v1/watchlists/" + w["id"], json=w["spec"], headers={"If-Match": "2"}
        ).status_code
        == 200
    )
    assert client.get("/v1/coverage").json()
    assert (
        client.get(
            "/v1/questions/" + a.json()["id"] + "/timeline",
            params={"as_of": "2026-08-05T01:15:00Z"},
        ).status_code
        == 404
    )


def test_private(client, setup):
    assert client.get("/v1/today", headers={"host": "attacker.invalid"}).status_code == 403
    assert (
        client.post(
            "/v1/notifications/test",
            headers={"Origin": "https://evil.invalid", "Idempotency-Key": "x"},
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/v1/preferences", json={"zone": "Mars", "email": True}, headers={"If-Match": "0"}
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/v1/preferences", json={"to": "other", "email": True}, headers={"If-Match": "0"}
        ).status_code
        == 422
    )
    assert client.get("/v1/evidence/00000000-0000-0000-0000-000000000001").status_code == 404
    with TestClient(
        create_app(setup[1]), base_url="http://127.0.0.1", client=("10.0.0.1", 1)
    ) as remote:
        assert remote.get("/v1/today").status_code == 403
    with pytest.warns(UserWarning), pytest.raises(SocketConnectBlockedError):
        socket.create_connection(("192.0.2.1", 443), timeout=0.1)


def test_unsafe_modes(monkeypatch):
    monkeypatch.setenv("MAIL_KEY", "fake")
    with pytest.raises(RuntimeError):
        Settings.load()
    monkeypatch.delenv("MAIL_KEY")
    monkeypatch.setenv("MODE", "connected")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/research_connected")
    monkeypatch.delenv("SEC_ID", raising=False)
    with pytest.raises(RuntimeError, match="SEC_ID"):
        Settings.load("worker")
    monkeypatch.setenv("HOSTED", "1")
    with pytest.raises(RuntimeError, match="TLS"):
        Settings.load()


def test_identity_boundaries(setup, monkeypatch):
    from dataclasses import replace

    from starlette.requests import Request

    from app.auth import authorize
    from app.core import DB
    from app.delivery import Resend, queue_mail
    from app.demo import stamp
    from app.storage import store
    from app.worker import Worker

    e, s = setup
    env = dict(
        HOSTED="1",
        OWNER_EMAIL="a@example.invalid",
        OWNER_SUB="owner",
        IAP_AUDIENCE="app",
        SERVICE_SUB="scheduler",
        SERVICE_AUD="worker",
    )
    hosted = replace(s, env=env)
    r = Request({"type": "http", "headers": [(b"x-goog-iap-jwt-assertion", b"mock")]})
    assert not authorize(r, replace(hosted, role="worker"))
    claims = {"iss": "https://cloud.google.com/iap", "sub": "wrong", "email": "a@example.invalid"}
    monkeypatch.setattr("app.auth.id_token.verify_token", lambda *args, **kwargs: claims)
    assert not authorize(r, hosted)
    claims["sub"] = "owner"
    assert authorize(r, hosted)
    service = Request({"type": "http", "headers": [(b"authorization", b"Bearer mock")]})
    monkeypatch.setattr(
        "app.auth.id_token.verify_oauth2_token",
        lambda *a, **kw: {"sub": "scheduler", "email_verified": True},
    )
    assert authorize(service, replace(hosted, role="worker"))
    assert not authorize(service, hosted)
    at = stamp("08-05T01:15")
    with e.begin() as c:
        queue_mail(DB(c), at, "test:mismatch", "other")
    sender = Resend(hosted)
    monkeypatch.setattr(sender, "send", lambda key: pytest.fail("Wrong destination"))
    Worker(e, lambda: at, store(s), None, sender).once()
    with e.connect() as c:
        assert DB(c).one("select status from delivery")["status"] == "cancelled"
