from concurrent.futures import ThreadPoolExecutor

from app.config import PREF, Preferences, save
from app.core import DB
from app.delivery import Capture
from app.demo import stamp
from app.review import demo, jobs, weekly
from app.review.history import events
from app.storage import store
from app.worker import Worker


def test_dst():
    for month, hours in (("03", 167), ("11", 169)):
        assert hours in [
            (b - a).total_seconds() / 3600
            for a, b in weekly.slots(stamp(month + "-01T00:00"), stamp(month + "-25T00:00"))
        ]


def test_issue(setup):
    e, s = setup
    demo.demo(e, s, "reconciled")
    with e.begin() as c:
        db = DB(c)
        save(
            db,
            stamp("08-07T22:00"),
            "preferences",
            Preferences(email=True),
            PREF,
            recipient="capture",
        )
    demo.advance(e, "08-08T16:00")
    jobs.tick(e, False)
    with e.connect() as c:
        assert not events(DB(c), "weekly")
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: jobs.tick(e), range(2)))
    demo.demo(e, s, "restored")
    demo.demo(e, s, "restored")
    with e.connect() as c:
        db = DB(c)
        records = events(db, "weekly")
        assert len(records) == 3, db.all("select key,state,reason from work")
        output = records[0]["body"]["output"]
        assert len(output["runs"]) == 2 and output["accuracy"]["incorrect"] == 1
        assert output["accuracy"]["unresolved"] == 1
        assert output["books"][0]["equity"] == "1048"
        assert records[1]["body"]["output"]["correction"]["result"]["gaps"]
        assert not records[2]["body"]["output"]["correction"]["result"]["gaps"]
        assert len(db.all("select key from delivery where key like 'weekly:%'")) == 1
        assert jobs.verify(db)
    worker = Worker(e, lambda: stamp("08-10T19:00"), store(s), None, Capture())
    assert worker.once()
    with e.connect() as c:
        assert (
            DB(c).one("select status from delivery where key like 'weekly:%'")["status"]
            == "captured"
        )


def test_catchup(setup):
    from app.paper.jobs import verify_all

    e, s = setup
    demo.demo(e, s, "catchup")
    assert verify_all(e, store(s)) == 5
    with e.connect() as c:
        db = DB(c)
        records = events(db, "weekly")
        assert len(set(r["name"] for r in records)) == 14
        assert records[-1]["body"]["output"]["decisions"]
        missed = next(r["body"]["output"] for r in records if r["name"].startswith("2026-08-22"))
        assert missed["status"] == "partial"
        assert any("Investigation overdue" in g for g in missed["gaps"])
        assert jobs.verify(db)


def test_late_commit_is_in_next_window(setup):
    from app.review.history import append, confirm

    e, s = setup
    demo.demo(e, s, "reconciled")
    with e.begin() as c:
        db = DB(c)
        append(db, "gap", "late", dict(reason="Late source"))
    with e.begin() as c:
        DB(c).run("update workspace set review_time=:t", t=stamp("08-08T16:01"))
    confirm(e)
    demo.advance(e, "08-15T16:00")
    jobs.tick(e)
    with e.connect() as c:
        rows = events(DB(c), "weekly")
        assert "Late source" not in rows[0]["body"]["output"]["gaps"]
        assert "Late source" in rows[1]["body"]["output"]["gaps"]


def test_observed_against_forward_run(setup):
    from app.review import activity
    from app.review.history import head

    e, s = setup
    demo.demo(e, s, "catchup")
    with e.begin() as c:
        db = DB(c)
        row = head(db, "book", "Practice")
        b = row["body"]
        event = "1,Practice,Tape,A,F1,CHIPS,sell,fill,2026-11-02T10:00:00-05:00,40,40,98,USD,0,2026-11-02,,incremental"
        text = ",".join(activity.Entry.model_fields) + "\n" + event
        staged = activity.stage(db, activity.preview(db, *activity.parse(text)))
        activity.commit(db, staged["name"], row["rev"])
        linked = activity.allocate(
            db, "Practice", "Tape/F1", b["spec"]["proposals"][0]["id"], row["rev"] + 1
        )
        assert not linked["result"]["gaps"]
        assert linked["result"]["equity"] == "49800"
        assert "higher" in linked["result"]["paths"]


def test_restart_retry_tampered_record(setup):
    import pytest

    from app.paper.journal import Conflict

    e, s = setup
    demo.demo(e, s, "reconciled")
    with e.begin() as c:
        save(
            DB(c),
            stamp("08-07T21:45"),
            "preferences",
            Preferences(email=True),
            PREF,
            recipient="capture",
        )
    demo.advance(e, "08-08T16:00")
    with e.begin() as c:
        jobs.schedule(DB(c))
    assert jobs.once(e)
    jobs.tick(e)

    class RetryOnce(Capture):
        attempts = 0

        def send(self, key):
            self.attempts += 1
            return ("retry", None) if self.attempts == 1 else super().send(key)

    transport = RetryOnce()
    for time in ("08-08T16:00", "08-08T16:05"):
        assert Worker(e, lambda time=time: stamp(time), store(s), None, transport).once()
    with e.begin() as c:
        db = DB(c)
        assert len(events(db, "weekly")) == 1
        assert len(db.all("select * from attempt where key like 'weekly:%'")) == 2
        assert (
            db.one("select status from delivery where key like 'weekly:%'")["status"] == "captured"
        )
        db.run("update review_event set body='{}' where kind='weekly'")
        with pytest.raises(Conflict):
            jobs.verify(db)


def test_late_prediction_and_withdrawn_label():
    claim = dict(
        name="x",
        at="2026-08-04T12:00Z",
        confirmed="2026-08-06T12:00Z",
        body=dict(prediction=True, due="2026-08-05T12:00Z", resolver="audit"),
    )
    label = dict(name="x", at="2026-08-07T12:00Z", body=dict(value=True, source="audit"))
    cut = stamp("08-08T16:00")
    result = weekly.score([claim], [label], cut)
    assert result["unscorable"] == 1 and result["accuracy"] is None
    claim["confirmed"] = claim["at"]
    result = weekly.score([claim], [label, dict(label, body=dict(value=None, source="audit"))], cut)
    assert result["unscorable"] == result["revised"] == 1


def test_late_paper_publication(setup):
    e, s = setup
    demo.demo(e, s, "reconciled")
    demo.advance(e, "11-07T17:01")
    demo.practice(e, s)
    jobs.tick(e)
    with e.connect() as c:
        issues = events(DB(c), "weekly")
        assert all(
            not r["body"]["output"]["trials"] and not r["body"]["output"]["decisions"]
            for r in issues
        )
    demo.advance(e, "11-14T17:00")
    jobs.tick(e)
    with e.connect() as c:
        out = events(DB(c), "weekly")[-1]["body"]["output"]
        assert out["trials"] and out["decisions"]


def test_quiet_without_due_work(setup):
    e, s = setup
    demo.demo(e, s, "reconciled")
    with e.connect() as c:
        # A synthetic empty interval ends before the next required check.
        p = weekly.snapshot(DB(c), stamp("08-04T02:00"), stamp("08-07T23:00"), stamp("08-08T16:00"))
        assert weekly.render(p)["status"] == "quiet"
