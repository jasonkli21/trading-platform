from decimal import Decimal

import pytest

from app.config import PREF, Preferences, Watchlist, save, versions
from app.core import DB
from app.delivery import Capture
from app.demo import MAIN, fact, seed, stamp
from app.health import checked, coverage
from app.providers import facts
from app.reporting import render, schedule, snapshot
from app.research import CONCEPT, capture, compare, investigate, validate
from app.storage import prepare, store
from app.worker import Worker, watchdog


def test_comparative_in_current_accession(setup):
    e, s = setup
    seed(e, s, "pending")
    a = fact()
    row = dict(
        start=a["start"],
        end=a["period"],
        accn=a["accession"],
        form="10-Q",
        fp="Q2",
        fy=2026,
        val=90000000,
    )
    rows = [row, row | dict(start="2025-04-01", end="2025-06-30", val=80000000)]
    data = dict(cik=MAIN[4:], facts={"us-gaap": {CONCEPT: {"units": {"USD": rows}}}})
    at = stamp("08-04T20:08")
    batch = prepare(store(s), facts(MAIN[4:], data, [a]))
    with e.begin() as c:
        capture(DB(c), batch, at)
        result = compare(DB(c), MAIN, at, 120)
        # +12.5% using the current filing vs -10% using the old one. Abstain.
        assert result["state"] == "unresolved", result
        assert "comparative" in result["reason"].lower()


def test_incompatible_length():
    assert validate(fact() | {"start": "2026-04-08"}, fact(year=2025))


def test_misses_at_close(setup):
    e, s = setup
    seed(e, s, "verified")
    at = stamp("08-05T01:31")
    with e.begin() as c:
        db = DB(c)
        checked(db, MAIN, stamp("08-05T01:09"), "checked, unchanged")
        h = next(x for x in coverage(db, at) if x["source"] == MAIN)
        assert h["overdue"], h


def test_preference_change_during_outage(setup):
    e, s = setup
    seed(e, s, "repeat")
    now = stamp("08-05T01:24")
    with e.begin() as c:
        db = DB(c)
        save(db, now, "preferences", Preferences(hour="19:15", email=True), PREF)
        schedule(db, now)
        assert db.one("select cutoff from scheduled").get("cutoff") == stamp("08-05T01:15")
    Worker(e, lambda: now, store(s), None, Capture()).tick()
    with e.connect() as c:
        assert not DB(c).one("select * from delivery")


def test_reordered_amendment(setup):
    e, s = setup
    seed(e, s, "brief")
    at = stamp("08-05T16:00")
    second = fact(amend=True, millions=110) | {
        "accession": "SYN-2",
        "published": stamp("08-05T15:20").isoformat(),
    }
    batch = prepare(store(s), [second, fact(amend=True, millions=102)])
    with e.begin() as c:
        db = DB(c)
        capture(db, batch, at)
        assert Decimal(compare(db, MAIN, at, 120)["change"]) == 10
        assert [
            r["val"]
            for r in db.all(
                "select e.data->>'value' val from correction c join evidence e on e.id=c.input"
            )
        ] == ["110000000"]


def test_peer_manifest_and_membership(setup):
    e, s = setup
    seed(e, s, "brief")
    at = stamp("08-05T16:00")
    with e.begin() as c:
        db = DB(c)
        original = db.one("select * from report")
        w = versions(db, "watchlist", at)[0]
        save(db, at, "watchlist", Watchlist(**(w["spec"] | {"peers": [], "funds": []})), w["id"], 1)
        investigate(db, at)
        manifest = snapshot(db, "2026-08-04")
        assert manifest == original["manifest"]
        assert render(manifest) == original["artifact"]
        manifest["items"][0]["claim"]["body"]["observed"] = 2
        with pytest.raises(ValueError):
            render(manifest)


def test_watchdog_long_outage(setup):
    e, s = setup
    seed(e, s, "verified")
    with e.begin() as c:
        m = watchdog(DB(c), stamp("08-19T17:00"))
        assert m["stalled"] and m["missing"] == 11, m


def test_blocked_writer_and_undrained_queue(setup):
    from datetime import timedelta

    from app.config import enqueue
    from app.worker import dispatch

    e, _ = setup
    now = stamp("08-05T01:24")
    with e.begin() as writer, e.begin() as independent:
        DB(writer).lock()
        m = watchdog(DB(independent), now)
        assert m["stalled"] and "timeout" in m["reason"]
    with e.begin() as c:
        db = DB(c)
        enqueue(db, "poll", "abandoned", now - timedelta(minutes=7), {"source": MAIN})
        dispatch(db, now, False, False)
        m = watchdog(db, now)
        assert not m["stalled"] and m["stuck"] == 1


def test_price_pair_must_be_reconciled_together(setup):
    from app.config import enqueue
    from app.demo import ETF, bar

    e, s = setup
    seed(e, s, "brief")
    at = stamp("08-05T01:20")

    class Prices:
        items = [bar("04", 54)]

        def fetch(self, *args):
            return self.items

    source = Prices()
    worker = Worker(e, lambda: at, store(s), source, Capture())

    def poll(key):
        with e.begin() as c:
            enqueue(DB(c), "poll", key, at, {"source": ETF})
        assert worker.once()
        with e.connect() as c:
            return next(h for h in coverage(DB(c), at) if h["source"] == ETF)

    first = poll("only-new")
    assert not first["healthy"] and "change" not in first["price"]
    at = stamp("08-05T01:22")
    source.items = []
    assert "empty" in poll("empty")["status"]
    at = stamp("08-05T01:23")
    source.items = [bar("04", 54), bar("03", 50)]
    h = poll("full")
    assert h["healthy"] and Decimal(h["price"]["change"]) == 8
    with e.connect() as c:
        incidents = DB(c).all("select * from incident where source=:s", s=ETF)
        assert len(incidents) == 1 and incidents[0]["closed"] == at


def test_older_response_cannot_roll_back_comparator(setup):
    e, s = setup
    seed(e, s, "brief")
    late = prepare(store(s), [fact(year=2025, millions=85)])
    fresh = prepare(store(s), [fact(year=2025, millions=120)])
    with e.begin() as c:
        db = DB(c)
        capture(db, fresh, stamp("08-05T02:04"), stamp("08-05T02:03"))
        capture(db, late, stamp("08-05T02:05"), stamp("08-05T02:02"))
        assert Decimal(compare(db, MAIN, stamp("08-05T02:06"), 120)["change"]) == -25
        assert len(db.all("select * from correction")) == 1


def test_revision_proof_and_no_recursive_correction(setup):
    e, s = setup
    seed(e, s, "partial")
    with e.connect() as c:
        db = DB(c)
        m = db.one("select manifest from report order by cutoff desc")["manifest"]
        assert len(db.all("select * from correction")) == 1
        body = m["items"][0]["claim"]["body"]
        assert Decimal(body["previous_result"]["change"]) == -10
        assert Decimal(body["delta"]) == 12
        body["delta"] = "500"
        with pytest.raises(ValueError, match="revision"):
            render(m)


def test_early_close_recovery(setup):
    from app.config import Issuer, Question
    from app.demo import ETF
    from app.health import next_check

    e, s = setup
    at = stamp("11-25T23:00")
    with e.begin() as c:
        db = DB(c)
        w = save(
            db,
            at,
            "watchlist",
            Watchlist(
                title="Early close",
                issuer=Issuer(name="Sample", cik=MAIN[4:]),
                peers=[],
                funds=[ETF[4:]],
            ),
        )
        save(db, at, "question", Question(title="Revenue change?", watchlist=w["id"]))
        assert next_check(ETF, stamp("11-27T17:21"), 10) == stamp("11-27T18:00")
        assert next_check(MAIN, stamp("11-27T12:57"), 10) == stamp("11-27T13:00")
    at = stamp("11-28T02:24")
    worker = Worker(e, lambda: at, store(s), None, Capture())
    worker.tick()
    worker.tick()
    with e.connect() as c:
        db = DB(c)
        rows = db.all("select * from report order by cutoff")
        assert [r["artifact"]["run"]["session"] for r in rows] == ["2026-11-25", "2026-11-27"]
        assert rows[-1]["cutoff"] == stamp("11-28T02:15")
        assert rows[-1]["artifact"]["status"] == "partial"
        price = next(h["price"] for h in rows[-1]["artifact"]["coverage"] if h["source"] == ETF)
        assert price["previous_session"] == "2026-11-25"


def test_today_expires_without_worker(setup):
    from fastapi.testclient import TestClient

    from app.http import create_app

    e, s = setup
    seed(e, s, "brief")
    with e.begin() as c:
        DB(c).run("update workspace set simulated=:t", t=stamp("12-20T03:00"))
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 9999)
    ) as client:
        today = client.get("/v1/today").json()
        main = today["claims"][0]["body"]["main"]
        assert main["state"] == "stale" and not main["change"]
        path = "/v1/reports/" + today["reports"][0]["id"]
        original = client.get(path).json()["artifact"]["sections"][0]["body"]["main"]
        assert original["state"] == "verified" and Decimal(original["change"]) == -10
        response = client.get("/v1/evidence/" + main["ids"][0])
        assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
        assert (
            client.get(
                "/v1/evidence/" + main["ids"][0], headers={"Host": "other.invalid"}
            ).status_code
            == 403
        )


def test_skipped_brief_does_not_hide_findings(setup):
    from app.demo import ETF, OTHER, PEER, bar

    e, s = setup
    seed(e, s, "repeat")
    at = stamp("08-06T01:15")
    prepared = prepare(store(s), [bar("04", 51), bar("05", 52)])
    with e.begin() as c:
        db = DB(c)
        schedule(db, at)
        capture(db, prepared, at)
        for source in (MAIN, PEER, OTHER, ETF):
            checked(db, source, at, "checked, unchanged")
        artifact = render(snapshot(db, "2026-08-05"))
        assert artifact["summary"] == "Research updated"
        assert Decimal(artifact["sections"][0]["body"]["main"]["change"]) == -10


def test_one_notice_for_many_affected_reports(setup):
    e, s = setup
    seed(e, s, "quiet")
    at = stamp("08-07T15:00")
    batch = prepare(store(s), [fact(year=2025, millions=120, amend=True)])
    with e.begin() as c:
        db = DB(c)
        save(db, at, "preferences", Preferences(email=True), PREF)
        capture(db, batch, at)
        capture(db, batch, at)
        assert len(db.all("select * from correction where at=:at", at=at)) == 3
        assert len(db.all("select * from inbox where at=:at", at=at)) == 1
        assert len(db.all("select * from delivery")) == 1


def test_confirmation_across_cutoff(setup):
    """A crashed writer can first be confirmed well after the scheduled cutoff."""
    from app.demo import OTHER

    e, s = setup
    seed(e, s, "repeat")
    late = prepare(store(s), [fact(OTHER, 2025, 100), fact(OTHER, 2026, 96)])
    written = stamp("08-05T01:14:59")
    cutoff = stamp("08-05T01:15")
    with e.begin() as c:
        schedule(DB(c), cutoff)
    with e.begin() as writer:
        db = DB(writer)
        capture(db, late, written)
        # Simulated workspaces have no automatic markers. Model the connected
        # trigger explicitly while retaining deterministic fixture dates.
        db.run("insert into availability(written) values(:at)", at=written)
        with e.connect() as reader:
            before = render(snapshot(DB(reader), "2026-08-04"))
    with e.begin() as c:
        db = DB(c)
        assert render(snapshot(db, "2026-08-04")) == before
        db.run(
            "update availability set confirmed=:at where written=:w",
            at=stamp("08-05T01:18"),
            w=written,
        )
        after = render(snapshot(db, "2026-08-04"))
        schedule(db, stamp("08-06T01:15"))
        tomorrow = render(snapshot(db, "2026-08-05"))
        assert after == before
        assert after["sections"][0]["body"]["observed"] == 1
        assert tomorrow["sections"][0]["body"]["observed"] == 2
        db.run("delete from availability where written=:at", at=written)
