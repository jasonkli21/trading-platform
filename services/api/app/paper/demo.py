from datetime import date, timedelta
from decimal import Decimal as D

from ..core import DB, market
from . import journal as j
from .examples import NOW, example, example_snapshot
from .inputs import Trial
from .routes import package


def seed(engine, storage, step):
    j.require(step in (None, "correct", "close"), "Use correct or close")
    close = step == "close"
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        j.local_only(db)
        prior = j.latest(db, "October")
        if not step and prior:
            return
        if step:
            j.require(
                prior
                and db.one("select paper_time from workspace")["paper_time"]
                and prior["info"]["vintage"] == "synthetic",
                "Run paper-demo first",
            )
            if close and prior["info"]["end"] == "2026-11-02":
                return
            if not close and prior["rev"] > 1:
                return
        else:
            j.require(
                not db.one(
                    "select id from trial union select id from dataset union select id from draft"
                ),
                "Use a fresh paper demo",
            )
        at = (
            market.close(date(2026, 11, 2)) + timedelta(hours=1)
            if close
            else NOW + timedelta(hours=int(bool(step)))
        )
        db.run("update workspace set paper_time=:t", t=at)
    series = [
        example(
            revision=prior.get("rev", 0) + 1,
            correct=step == "correct" or prior.get("rev", 0) > 1,
            through=date(2026, 11, 2) if close else NOW.date(),
        )
    ]
    if not step:
        series.append(example(True))
    prepared = [package(storage, h) for h in series]
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        ids = [j.collect(db, at, item)["id"] for item in prepared]
        if not step:
            draft = j.preview(db, at, example_snapshot(), True)
            j.commit(db, at, draft["id"], 0)
    with engine.begin() as c:
        j.confirm(DB(c))
    if step:
        return
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        for i, h in enumerate(series):
            body = Trial(
                dataset=ids[i],
                start=h.bars[0].day,
                end=h.bars[-1].day,
                portfolio=None if i else "Practice",
                sample="exploratory",
                sandbox=i == 0,
                downside=D(".05"),
                sacrifice=D(".01"),
            )
            result = j.register(db, at, body)
            if i:
                j.register(
                    db, at, body.model_copy(update={"parent": result["id"], "lookthrough": True})
                )
