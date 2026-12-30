from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest

from app.config import PREF, Preferences, enqueue, save
from app.core import DB
from app.delivery import Capture, queue_mail
from app.demo import ETF, MAIN, OTHER, PEER, bar, fact, notice, seed, stamp
from app.health import checked, incidents
from app.reporting import replay, schedule
from app.research import capture
from app.storage import prepare, store
from app.worker import Stale, Worker, lease, watchdog


class Source:
    def __init__(self):
        self.calls = []

    def fetch(self, kind, src, at, payload):
        self.calls.append(kind)
        if kind == "poll":
            return [notice()]
        if self.calls.count("facts") == 1:
            return []
        return [fact()]


def test_pending_lag_and_worker_restart(setup):
    engine, s = setup
    seed(engine, s, "setup")
    now = stamp("08-04T20:05")
    src = Source()
    w = Worker(engine, lambda: now, store(s), src, Capture(), False)
    with engine.begin() as c:
        enqueue(DB(c), "poll", "one", now, {"source": MAIN})
    assert w.once()
    assert w.once()
    with engine.connect() as c:
        db = DB(c)
        assert (
            db.one("select body from thesis order by seq desc")["body"]["main"]["state"]
            == "pending"
        )
        assert db.one("select checkpoint from poll order by seq desc")["checkpoint"]
    now = stamp("08-04T20:08")
    assert Worker(engine, lambda: now, store(s), src, Capture(), False).once()
    with engine.connect() as c:
        db = DB(c)
        assert (
            float(db.one("select body from thesis order by seq desc")["body"]["main"]["change"])
            == -10
        )
        assert not db.one("select * from report")
        assert src.calls == ["poll", "facts", "facts"]


def test_two_workers_duplicate_and_stale_lease(setup):
    e, s = setup
    seed(e, s, "pending")
    at = stamp("08-04T20:08")
    barrier = Barrier(2, timeout=5)

    class Concurrent:
        def fetch(self, *args):
            barrier.wait()
            return [fact()]

    w = Worker(e, lambda: at, store(s), Concurrent(), Capture())
    with e.begin() as c:
        for key in ("one", "two"):
            enqueue(DB(c), "facts", key, at, {"source": MAIN, "notices": [notice()]})
    with ThreadPoolExecutor(2) as pool:
        assert all(pool.map(lambda _: w.once(), range(2)))
    with e.begin() as c:
        db = DB(c)
        assert len(db.all("select * from work where state='done'")) == 2
        assert len(db.all("select * from evidence where kind='fact' and source=:s", s=MAIN)) == 2
        assert len(db.all("select * from thesis where body->>'followup' is not null")) == 1
        enqueue(db, "poll", "stalled", at, {"source": MAIN})
        old = lease(db, at, ["poll"])
        at += timedelta(seconds=91)
        new = lease(db, at, ["poll"])
        assert new["token"] != old["token"]
    w.source = Source()
    with pytest.raises(Stale):
        w.execute(old)
    w.execute(new)


def test_crash_after_object(setup):
    e, s = setup
    seed(e, s, "setup")
    at = stamp("08-04T20:05")
    with e.begin() as c:
        enqueue(DB(c), "poll", "page", at, {"source": MAIN})
        lease(DB(c), at, ["poll"])
    data = prepare(store(s), [notice()])
    with pytest.raises(RuntimeError), e.begin() as c:
        capture(DB(c), data, at)
        raise RuntimeError("process lost")
    with e.connect() as c:
        assert not DB(c).one("select * from evidence where kind='notice'")
        assert not DB(c).one("select * from poll where checkpoint is not null")
    at += timedelta(minutes=2)
    Worker(e, lambda: at, store(s), Source(), Capture()).once()
    with e.connect() as c:
        assert DB(c).one("select * from poll where checkpoint is not null")


def test_late_render_duplicate_cutoff_capture(setup):
    e, s = setup
    seed(e, s, "repeat")
    cutoff = stamp("08-05T01:15")
    price = prepare(store(s), [bar("04", 51)])
    peer = prepare(store(s), [fact(OTHER, 2025, 100), fact(OTHER, 2026, 96)])
    with e.begin() as c:
        db = DB(c)
        save(db, cutoff - timedelta(hours=1), "preferences", Preferences(email=True), PREF)
        capture(db, price, cutoff)
        for src in (MAIN, OTHER, PEER, ETF):
            checked(db, src, cutoff, "updated")
        schedule(db, cutoff)
        schedule(db, cutoff)
        capture(db, peer, stamp("08-05T01:18"))
    now = stamp("08-05T01:24")
    w = Worker(e, lambda: now, store(s), None, Capture())
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: w.tick(), range(2)))
    w.tick()
    with e.begin() as c:
        db = DB(c)
        assert len(db.all("select * from inbox")) == 1
        assert len(db.all("select * from delivery")) == 1
        attempt = db.one("select * from attempt")
        assert attempt["status"] == "captured"
        assert "semiconductor" not in str(attempt["capture"])
        r = db.one("select * from report")
        assert r["cutoff"] == cutoff
        assert r["artifact"]["sections"][0]["body"]["observed"] == 1
        assert db.one("select * from thesis order by seq desc")["body"]["observed"] == 2
        assert watchdog(db, now)["on_time"] == 1
    replay(r, store(s))


def test_ambiguous_send_and_crash(setup):
    e, s = setup
    at = stamp("08-05T01:15")

    class Lost:
        calls = 0

        def send(self, key):
            self.calls += 1
            if self.calls == 1:
                return "retry", None
            if self.calls == 2:
                raise TimeoutError()
            raise KeyboardInterrupt()

    adapter = Lost()
    w = Worker(e, lambda: at, store(s), None, adapter)
    with e.begin() as c:
        queue_mail(DB(c), at, "test:1")
    w.once()
    at += timedelta(minutes=5)
    w.once()
    with e.begin() as c:
        queue_mail(DB(c), at, "test:2")
    with pytest.raises(KeyboardInterrupt):
        w.once()
    at += timedelta(minutes=5)
    assert not w.once()
    assert adapter.calls == 3
    with e.connect() as c:
        assert len(DB(c).all("select * from delivery where status='uncertain'")) == 2
        assert len(DB(c).all("select * from attempt")) == 3


def test_partial_quiet_and_incidents(setup):
    e, s = setup
    seed(e, s)
    at = stamp("08-06T01:15")
    with e.begin() as c:
        db = DB(c)
        for i in [3, 2, 1]:
            t = at - timedelta(minutes=i)
            checked(db, MAIN, t, "outage", False)
            incidents(db, t)
        assert len(db.all("select * from incident where source=:s", s=MAIN)) == 1
        assert watchdog(db, at + timedelta(minutes=11))["missing"] == 1
    at += timedelta(minutes=11)
    w = Worker(e, lambda: at, store(s), None, Capture())
    w.tick()
    prices = prepare(store(s), [bar("05", 52), bar("06", 52)])
    at = stamp("08-07T01:15")
    with e.begin() as c:
        db = DB(c)
        assert (
            db.one("select * from report order by cutoff desc")["artifact"]["status"] == "partial"
        )
        capture(db, prices, at)
        for src in (MAIN, OTHER, PEER, ETF):
            checked(db, src, at, "checked, unchanged")
        incidents(db, at)
        incidents(db, at)
        assert db.one("select * from incident where source=:s", s=MAIN)["closed"]
        assert len(db.all("select * from inbox where message like :m", m="%restored%" + MAIN)) == 1
    w.tick()
    with e.connect() as c:
        a = DB(c).one("select * from report order by cutoff desc")["artifact"]
        assert a["summary"] == "No material research changes"


def test_report_failure_retries_same_cutoff_and_watchdog(setup, monkeypatch):
    e, s = setup
    seed(e, s, "repeat")
    at = stamp("08-05T01:15")
    worker = Worker(e, lambda: at, store(s), None, Capture())

    def broken(_manifest):
        raise ValueError("Unrenderable")

    with monkeypatch.context() as m:
        m.setattr("app.worker.render", broken)
        for _ in range(6):
            worker.tick()
            at += timedelta(hours=1)
    with e.begin() as c:
        db = DB(c)
        assert db.one("select * from work where kind='report'")["state"] == "failed"
        assert not db.one("select * from report")
        assert watchdog(db, at)["stalled"]
        assert watchdog(db, at)["missing"] == 1
        db.run(
            "update work set state='ready',attempts=0,due=:at where kind='report' and state='failed'",
            at=at,
        )
    worker.tick()
    with e.begin() as c:
        db = DB(c)
        assert db.one("select * from report")["cutoff"] == stamp("08-05T01:15")
        assert watchdog(db, at)["on_time"] == 0
        assert watchdog(db, at)["missing"] == 0


def test_cutoff_rebuilt_after_amendment(setup):
    from app.reporting import render, snapshot

    e, s = setup
    seed(e, s)
    with e.connect() as c:
        db = DB(c)
        original = db.one("select * from report")
        manifest = snapshot(db, "2026-08-04")
        assert manifest == original["manifest"]
        assert render(manifest) == original["artifact"]
        manifest["items"][0]["claim"]["body"]["main"]["change"] = "500"
        with pytest.raises(ValueError, match="Unproven"):
            render(manifest)


def test_unmatched_amendment_and_pause(setup):
    from app.config import Question, versions
    from app.research import investigate

    e, s = setup
    seed(e, s, "brief")
    at = stamp("08-05T16:00")
    batch = prepare(store(s), [fact(amend=True) | {"start": "2026-04-04"}])
    with e.begin() as c:
        db = DB(c)
        q = versions(db, "question", at)[0]
        save(db, at, "question", Question(**(q["spec"] | {"paused": True})), q["id"], 1)
        capture(db, batch, at)
        assert db.one("select * from thesis order by seq desc")["rev"] == 1
        assert not db.one("select * from correction")
        save(db, at, "question", Question(**q["spec"]), q["id"], 2)
        investigate(db, at)
        t = db.one("select * from thesis order by seq desc")
        assert t["rev"] == 3 and t["body"]["main"]["reason"] == "Unmatched amendment context"
