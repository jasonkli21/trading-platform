from datetime import timedelta

import pytest

from app.integrations.alpaca import Bars, History, Subscription
from app.integrations.peer import Peer
from app.integrations.policy import Denied
from app.integrations.tape import OPEN, Tape, frame, stream, wire


@pytest.mark.parametrize("gap", [True, False])
def test_repair(setup, gap):
    result = stream(*setup, gap)
    assert result["status"] == "healthy" and result["recoveries"] == 1
    assert gap or result["duplicates"] >= 1


@pytest.mark.parametrize("fail", ["denied", "empty", "missing", "conflict", "loop", "feed"])
def test_block(setup, fail):
    assert stream(*setup, True, fail)["status"] == "quarantined"


def test_symbols(setup):
    with Tape(
        [frame(wire(0, symbol="ABC"), wire(0, symbol="XYZ"))], [], symbols=["ABC", "XYZ"]
    ) as peer:
        sub = Subscription(*setup, peer)
        with sub.open(peer.symbols) as receive:
            with pytest.raises(Denied):
                with sub.open(["ABC"]):
                    pass
            assert len(receive(OPEN + timedelta(minutes=1))) == 2
    with Tape([], [], "ack") as peer, pytest.raises(Denied):
        with Subscription(*setup, peer).open(["FABX"]):
            pass


def test_day(setup):
    start = OPEN.replace(hour=4, minute=0)
    row = dict(t=start.isoformat(), o=10, h=10, l=10, c=10, v=10)
    with Peer(lambda p, q, h: (200, dict(bars={"ABC": [row]}, next_page_token=None), {})) as peer:
        data = History(*setup, peer).fetch(
            Bars(("ABC",), start, start, start.date(), "1Day"), start + timedelta(days=1)
        )
        assert data["rows"][0]["close"] == "10"


def test_resubscribe(setup, monkeypatch):
    events = []
    monkeypatch.setattr("app.integrations.alpaca.time.sleep", lambda _: None)
    with Tape([frame(wire(0))], []) as peer, pytest.raises(Denied, match="Disconnected"):
        Subscription(*setup, peer).consume(
            ["FABX"], lambda: OPEN + timedelta(minutes=1), lambda rows, n: events.append(n)
        )
    assert events == [0, 1, 2]


def test_changed_tail_during_real_page(setup):
    from app.core import iso
    from app.stream.delivery import drain
    from app.stream.fixtures import clock, exchange
    from app.stream.journal import Collector, control, transaction
    from app.stream.recovery import recover
    from app.stream.wire import MIN

    c = Collector(*setup)
    c.connect(["FABX", "LAB0"], OPEN, exchange)
    for i in range(6):
        c.receive(frame(wire(i), wire(i, symbol="LAB0")), clock(i))
    c.suspend("FABX", clock(6), "delayed")
    drain(*setup)

    class Racing(Tape):
        def page(self, path, q, h):
            if not q.get("page_token"):
                c.receive(frame(wire(6, 98), wire(6, symbol="LAB0")), clock(6))
            return super().page(path, q, h)

    truth = {iso(OPEN + i * MIN): "100" if i < 6 else "98" for i in range(7)}
    with Racing([], [100] * 6 + [98]) as peer:
        recover(c, "FABX", clock(6), None, truth, adapter=History(*setup, peer))
    drain(*setup)
    with transaction(*setup, False) as db:
        series = control(db)["state"]["series"]
        assert series["FABX"]["reason"] == "tail changed · retry"
        assert series["LAB0"]["status"] == "healthy"
        assert not db.one("select 1 from stream_attempt")


def test_wait_for_history_access(setup):
    from app.core import DB
    from app.integrations.status import doctor

    with Tape([], [100] * 7, "denied") as peer:
        client = History(*setup, peer)
        req = Bars(("FABX",), OPEN, OPEN + timedelta(minutes=6), OPEN.date())
        at = OPEN + timedelta(minutes=7)
        with pytest.raises(Denied, match="Access denied"):
            client.fetch(req, at)
        peer.fail = ""
        with pytest.raises(Denied, match="Cooldown"):
            client.fetch(req, at)
        with setup[0].begin() as c:
            db = DB(c)
            status = next(d for d in doctor(setup[1], db) if d.operation == "bars")
            assert status.retry and status.reason == "authentication" and not status.success
            assert not db.one("select 1 from provider_result")
            db.run("update provider_attempt set retry=now()-interval '1 second'")
        assert len(client.fetch(req, at)["rows"]) == 7 and len(peer.calls) == 4
