from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from email.utils import format_datetime

import pytest

from app.core import DB, utc
from app.integrations.gateway import Gateway, wait_seconds
from app.integrations.peer import Peer
from app.integrations.policy import REGISTRY, Denied, local_proof

path = REGISTRY["bars"].path


def load(r):
    return r.get(path, {}, lambda x: x["value"])


def test_one_slot(setup):
    e, s = setup
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:
        g = Gateway(e, s, "bars", peer=peer, proof=replace(local_proof("bars"), day=1))

        def run(i):
            try:
                return g.read(path, i, load)
            except Denied:
                return 0

        with ThreadPoolExecutor(2) as pool:
            assert sum(pool.map(run, [0, 1])) == 1
        assert len(peer.calls) == 1


def test_retry_cache_and_revocation(setup, monkeypatch):
    e, s = setup
    statuses = iter([503, 200, 200, 200, 503, 503, 503])
    with Peer(lambda *_: (next(statuses), {"value": [1]}, {})) as peer:
        g = Gateway(e, s, "bars", peer=peer)
        g.read(path, 1, load).append(2)
        assert g.read(path, 1, load) == [1] and len(peer.calls) == 2
        g.read(path, 2, load)
        g.read(path, 1, load, 0)
        with pytest.raises(Denied):
            g.read(path, 3, load)
        with pytest.raises(Denied, match="Cooldown"):
            g.read(path, 4, load)
        assert len(peer.calls) == 7
        monkeypatch.setenv("PROVIDER_ALPACA", "disabled")
        with pytest.raises(Denied):
            g.read(path, 1, load)
    assert wait_seconds(format_datetime(utc() + timedelta(seconds=20))) > 18


@pytest.mark.parametrize(
    "status,body,headers",
    [
        (302, {}, {"Location": "https://example.invalid"}),
        (401, {}, {}),
        (429, {}, {"Retry-After": 60}),
        (200, b"bad", {}),
        (200, {}, {"Content-Encoding": "gzip"}),
        (200, b"x" * 4200000, {}),
    ],
)
def test_reject(setup, status, body, headers):
    with Peer(lambda *_: (status, body, headers)) as peer:
        with pytest.raises(Denied):
            Gateway(*setup, "bars", peer=peer).read(path, 1, load)
        assert len(peer.calls) == 1


def test_takeover(setup):
    e, s = setup
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:
        g = Gateway(e, s, "bars", peer=peer)

        def steal(r):
            result = load(r)
            with e.begin() as c:
                DB(c).run("update provider_lease set expires=now()")
            return result

        with pytest.raises(Denied, match="Lease"):
            g.read(path, 1, steal)
        assert g.read(path, 1, load) == 1
        assert len(peer.calls) == 2


def test_crash_clock_and_circuit_probe(setup):
    e, s = setup
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:
        g = Gateway(e, s, "bars", peer=peer, proof=replace(local_proof("bars"), day=1))
        with g.lease("crash", path) as read:
            read.reserve(path, {})
        with pytest.raises(Denied, match="Quota"):
            g.read(path, 1, load)
        with e.begin() as c:
            DB(c).run("update provider_attempt set at=now()+interval '1 minute'")
        with pytest.raises(Denied, match="rollback"):
            g.read(path, 1, load)
        assert not peer.calls


def test_one_probe(setup):
    e, s = setup
    statuses = iter([503, 503, 503, 200])
    with Peer(lambda *_: (next(statuses), {"value": 1}, {})) as peer:
        g = Gateway(e, s, "bars", peer=peer)
        with pytest.raises(Denied):
            g.read(path, 1, load)
        with e.begin() as c:
            DB(c).run("update provider_attempt set retry=now()-interval '1 second'")
        with g.lease("probe", path) as read:
            attempt = read.reserve(path, {})
            with pytest.raises(Denied, match="Probe"):
                g.read(path, 2, load)
            read.finish(attempt, "success")
        assert g.read(path, 3, load) == 1


def test_profiles_with_peer(setup, monkeypatch):
    from app.integrations.policy import Profile

    e, s = setup
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:
        for mode, allocation in [
            (Profile.FREE, "dedicated nonbillable"),
            (Profile.BUDGET, "enforced cap"),
        ]:
            monkeypatch.setenv("PROVIDER_ALPACA", mode.value)
            settings = replace(s, env=dict(s.env, PROVIDER_ALPACA=mode.value))
            cost = int(mode == Profile.BUDGET)
            p = replace(
                local_proof("bars"),
                profile=mode,
                allocation=allocation,
                budget=cost,
                unit_cost=cost,
            )
            assert Gateway(e, settings, "bars", peer=peer, proof=p).read(path, 1, load) == 1
            with pytest.raises(Denied):
                Gateway(e, settings, "bars", proof=p).read(path, 1, load)
        with pytest.raises(Denied, match="Quota"):
            Gateway(e, settings, "bars", peer=peer, proof=p).read(path, 2, load)
        assert len(peer.calls) == 2


def test_identical_lease(setup):
    from threading import Event

    started = Event()
    done = Event()

    def serve(*_):
        started.set()
        done.wait(2)
        return 200, {"value": 1}, {}

    with Peer(serve) as peer, ThreadPoolExecutor(1) as pool:
        g = Gateway(*setup, "bars", peer=peer)
        future = pool.submit(g.read, path, 1, load)
        assert started.wait(2)
        with pytest.raises(Denied, match="active"):
            g.read(path, 1, load)
        done.set()
        assert future.result() == g.read(path, 1, load) == 1 and len(peer.calls) == 1


def test_no_external_transport_or_reservation(setup, monkeypatch):
    from app.integrations.alpaca import Subscription

    def reject(*args, **kwargs):
        pytest.fail("External connection attempted")

    monkeypatch.setattr("app.integrations.gateway.HTTPSConnection", reject)
    monkeypatch.setattr("app.integrations.alpaca.connect", reject)
    with pytest.raises(Denied):
        Gateway(*setup, "bars").read(path, 1, load)
    with pytest.raises(Denied):
        with Subscription(*setup).open(["ABC"]):
            pass
    with setup[0].connect() as c:
        assert not DB(c).one("select id from provider_attempt")


def test_runtime_change_before_publication(setup, monkeypatch):
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:

        def revoke(read):
            value = load(read)
            monkeypatch.setenv("K_SERVICE", "unexpected")
            return value

        with pytest.raises(Denied):
            Gateway(*setup, "bars", peer=peer).read(path, 1, revoke)
        with setup[0].connect() as c:
            assert not DB(c).one("select id from provider_result")


def test_timeout_after_reservation(setup, monkeypatch):
    timeouts = []

    def fail(conn):
        timeouts.append(conn.timeout)
        raise TimeoutError("FAKEsecret")

    monkeypatch.setattr("app.integrations.gateway.HTTPConnection.connect", fail)
    with Peer(lambda *_: (200, {"value": 1}, {})) as peer:
        with pytest.raises(Denied, match="Provider unavailable") as exc:
            Gateway(*setup, "bars", peer=peer).read(path, 1, load)
        assert "FAKEsecret" not in str(exc.value) and timeouts == [4, 4, 4]
    with setup[0].connect() as c:
        assert (
            DB(c).one("select count(*) n from provider_attempt where outcome='temporary'")["n"] == 3
        )
