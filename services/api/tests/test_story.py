import pytest

from app.core import DB
from app.demo import MAIN, seed, stamp
from app.reporting import replay
from app.research import compare
from app.storage import store


def test_dated_evidence(setup):
    e, s = setup
    seed(e, s, "verified")
    with e.connect() as c:
        db = DB(c)
        assert not db.one("select * from report")
        assert not db.one("select * from work where kind='report'")
        assert compare(db, MAIN, stamp("08-04T20:04"), 120)["period"] == "2025-06-30"
        assert compare(db, MAIN, stamp("08-04T20:07"), 120)["state"] == "pending"
        assert float(compare(db, MAIN, stamp("08-04T20:08"), 120)["change"]) == -10
        body = db.one("select body from thesis order by seq desc")["body"]
        assert [p["signal"] for p in body["peers"]] == ["contradicts", "missing"]
    seed(e, s, "amending")
    with e.connect() as c:
        assert compare(DB(c), MAIN, stamp("08-05T14:58"), 120)["state"] == "pending"
    seed(e, s)
    seed(e, s)
    with e.connect() as c:
        db = DB(c)
        reports = db.all("select * from report")
        assert len(reports) == 1
        r = reports[0]
        assert len(db.all("select * from correction")) == 1
        assert len(db.all("select * from thesis")) == 5
        body = db.one("select body from thesis order by seq desc")["body"]
        assert float(body["delta"]) == 12
        assert float(body["main"]["change"]) == 2
        art = replay(r, store(s))
        assert art["status"] == "complete"
        assert float(art["sections"][0]["body"]["main"]["change"]) == -10
        (s.objects / r["manifest"]["inputs"][0]["digest"]).unlink()
        with pytest.raises(ValueError, match="Unavailable evidence"):
            replay(r, store(s))
