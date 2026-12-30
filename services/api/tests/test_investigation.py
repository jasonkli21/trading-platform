from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core import DB
from app.demo import seed, stamp
from app.paper.journal import Conflict
from app.providers import Fault
from app.review import investigation, jobs, screen, targeted
from app.review.history import append, events, head


def initialize(e, s):
    seed(e, s, "verified")
    with e.begin() as c:
        db = DB(c)
        db.run("update workspace set review_time=simulated")
        q = db.one("select * from version where kind='question'")
        w = db.one("select * from version where kind='watchlist'")
        append(db, "coverage", "suppliers", investigation.specification(q, w))
        append(db, "universe", "liquid", screen.universe())
        append(db, "tape", "2026-08-04", screen.sample("2026-08-04"))


def test_followup(setup):
    e, s = setup
    initialize(e, s)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: jobs.tick(e, False), range(2)))
    with e.begin() as c:
        db = DB(c)
        row = head(db, "investigate", "suppliers")
        assert row, db.all("select key,state,reason from work")
        out = row["body"]["output"]
        assert (out["change"], out["declining"], len(out["peers"]), out["eligible"]) == (
            "-10.0",
            1,
            2,
            3,
        )
        assert len(events(db, "attempt")) == 7 and out["stop"] == "Conflicting accounts"
        assert any("companyfacts" in r.get("url", "") for r in out["steps"])
        run = events(db, "screen")[0]
        result = run["body"]["output"]
        assert result["counts"]["prices"]["missing"] == 2
        assert result["candidates"][0]["spread"] == "3"
        assert len(result["candidates"]) == 2 and len(result["candidates"][0]["reasons"]) == 2
        screen.choose(db, run["name"], "I00", 0, "add", "")
        with pytest.raises(Conflict):
            screen.choose(db, run["name"], "I00", 0, "snooze", "")
    seed(e, s, "corrected")
    with e.begin() as c:
        DB(c).run("update workspace set review_time=simulated")
    jobs.tick(e, False)
    jobs.tick(e, False)
    with e.connect() as c:
        db = DB(c)
        a, b = events(db, "investigate")
        assert b["body"]["output"]["previous"] == a["digest"]
        assert float(b["body"]["output"]["delta"]) == 12
        assert jobs.verify(db)


def test_reference_and_alignment():
    with pytest.raises(Fault):
        targeted.target(
            targeted.ATLAS,
            "document",
            dict(
                source="sec:" + targeted.ATLAS,
                accession="9999999903-26-000001",
                url="https://elsewhere.test/x",
            ),
        )
    pair = screen.sample("2026-08-04")["prices"]["I00"]
    for changes in (
        dict(days=["2026-07-31", "2026-08-04"]),
        dict(actions=False),
        dict(basis="raw"),
    ):
        assert screen.spread(pair, dict(pair, **changes), stamp("08-04T21:00").date()) is None


def test_mode_flip_and_lease(setup):
    from app.paper.jobs import wall
    from app.review.history import confirm
    from app.worker import Stale, lease

    e, s = setup
    initialize(e, s)
    confirm(e)
    with e.begin() as c:
        db = DB(c)
        jobs.schedule(db, False)
        job = lease(db, wall(db), ["investigate"])
        db.run(
            "update work set until_at=clock_timestamp()-interval '1 second' where key=:k",
            k=job["key"],
        )
    with pytest.raises(Stale):
        investigation.reserve(e, job, "fixture")

    def flip(*args, **kwargs):
        with e.begin() as c:
            DB(c).run("update workspace set mode='connected'")
        return targeted.fixtures()(*args, **kwargs)

    assert jobs.once(e, False, flip)
    with pytest.raises(Conflict):
        jobs.once(e)
    with e.begin() as c:
        db = DB(c)
        assert not db.one("select seq from review_event where kind='investigate'")
        with pytest.raises(Conflict):
            append(db, "choice", "anything", {})
        db.run("update workspace set mode='test'")


def test_crash_budget_and_amendment_during_compute(setup):
    from app.paper.jobs import wall
    from app.review.history import confirm
    from app.worker import lease

    e, s = setup
    initialize(e, s)
    confirm(e)
    with e.begin() as c:
        db = DB(c)
        jobs.schedule(db, False)
        job = lease(db, wall(db), ["investigate"])
    for _ in range(12):
        assert not investigation.reserve(e, job, "retry")
    assert investigation.reserve(e, job, "retry") == "Budget exhausted"
    with e.begin() as c:
        DB(c).run(
            "update work set until_at=clock_timestamp()-interval '1 second' where key=:k",
            k=job["key"],
        )
    jobs.once(e)
    with e.begin() as c:
        db = DB(c)
        assert head(db, "investigate", "suppliers")["body"]["output"]["stop"] == "Budget exhausted"
        db.run("update workspace set review_time=review_time+interval '8 days'")
        jobs.schedule(db, False)

    def amend(*args, **kwargs):
        seed(e, s, "corrected")
        return targeted.fixtures()(*args, **kwargs)

    jobs.once(e, False, amend)
    with e.connect() as c:
        db = DB(c)
        assert len(events(db, "investigate")) == 1
        assert db.one("select state from work where kind='investigate' and state='cancelled'")


def test_citation_tamper_and_mirror(setup):
    from copy import deepcopy

    initialize(*setup)
    jobs.tick(setup[0], False)
    with setup[0].connect() as c:
        b = events(DB(c), "investigate")[0]["body"]
    raw = deepcopy(b["raw"])
    raw["found"][targeted.ATLAS].append(raw["found"][targeted.ATLAS][0])
    assert investigation.evaluate(b["inputs"], raw) == b["output"]
    raw["found"][targeted.CUSTOMER][0]["span"][0] = 4
    with pytest.raises(Conflict):
        investigation.evaluate(b["inputs"], raw)
