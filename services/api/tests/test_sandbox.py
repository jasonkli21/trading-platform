import pytest

from app.core import DB
from app.paper.journal import Conflict
from app.review import sandbox as sb


def test_timeout_and_reconnect(setup):
    e, s = setup
    exchange = sb.Exchange()
    with pytest.raises(Conflict):
        sb.run(e, "api", True, exchange)
    with pytest.raises(Conflict):
        sb.call(exchange, "POST", "/v2/orders", {}, "https://example.org")
    sb.run(e, sb.RUNNER, True, exchange)
    sb.run(e, sb.RUNNER, True, exchange)
    assert [m for m, u in exchange.calls].count("POST") == 1
    assert any("by_client_order_id" in u for m, u in exchange.calls)
    with e.connect() as c:
        data = sb.history(DB(c), sb.SESSION)
        result = sb.reconcile(data)
        assert (result["cash"], result["quantity"], result["open"], result["executions"]) == (
            "600",
            "4",
            "0",
            1,
        )
        assert [d["resolved"] for d in result["differences"]] == [True, True, False]
        assert sb.reconcile(data + [dict(kind="accepted")]) == result


def test_ambiguous_never_resends(setup, monkeypatch):
    e, s = setup
    ex = sb.Exchange()
    original = sb.call

    def fail(exchange, method, path, body):
        if "by_client_order_id" in path:
            raise TimeoutError
        return original(exchange, method, path, body)

    monkeypatch.setattr(sb, "call", fail)
    for _ in range(2):
        with pytest.raises(TimeoutError):
            sb.run(e, sb.RUNNER, True, ex)
    assert len([m for m, u in ex.calls if m == "POST"]) == 1


def test_identity_and_out_of_order(setup):
    e, _ = setup
    exchange = sb.Exchange()
    exchange.profile["live"] = True
    with pytest.raises(Conflict):
        sb.run(e, sb.RUNNER, True, exchange)
    assert not exchange.orders
    events = [
        dict(kind="intent", manual=True, request=dict(qty="10", side="buy", symbol="FABX")),
        dict(kind="dispatch"),
        dict(kind="accepted"),
    ]
    assert sb.reconcile([*events, dict(kind="rejected")])["open"] == "0"
    cancel = dict(kind="cancel", quantity="6")
    fill = dict(kind="execution", quantity="4", price="100", execution="E")
    assert sb.reconcile([*events, cancel, fill, fill]) == sb.reconcile([*events, fill, cancel])
    with pytest.raises(Conflict):
        sb.reconcile([*events, dict(fill, cumulative="4")])


def test_unknown_identity_types(setup):
    exchange = sb.Exchange()
    exchange.profile.update(paper=1, live=0)
    with pytest.raises(Conflict):
        sb.run(setup[0], sb.RUNNER, True, exchange)
    assert not exchange.orders
