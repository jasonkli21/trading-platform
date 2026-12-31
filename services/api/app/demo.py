"""Fictional input events. All calculations and publication use application services."""

from datetime import datetime

from .config import Issuer, Question, Watchlist, save
from .core import DB, Settings
from .delivery import Capture
from .health import checked, incidents
from .reporting import schedule
from .research import CONCEPT, capture
from .storage import prepare, store
from .worker import Worker


def stamp(instant):
    return datetime.fromisoformat("2026-" + instant + "+00:00")


MAIN = "sec:9999999901"
PEER = "sec:9999999902"
OTHER = "sec:9999999903"
ETF = "etf:FABX"


def fact(src=MAIN, year=2026, millions=90, amend=False):
    published = (
        "2026-08-05T14:56:00+00:00"
        if amend
        else f"{year}-08-04T20:03:00+00:00"
        if src == MAIN
        else f"{year}-08-02T14:00:00+00:00"
    )
    return dict(
        kind="fact",
        source=src,
        accession=f"SYN-{src[-2:]}-{year}" + ("-A" if amend else ""),
        period=f"{year}-06-30",
        start=f"{year}-04-01",
        year=year,
        quarter="Q2",
        published=published,
        concept=CONCEPT,
        unit="USD",
        basis="us-gaap",
        scope="consolidated",
        currency="USD",
        value=str(millions * 1000000),
        form="10-Q/A" if amend else "10-Q",
    )


def notice(amend=False):
    a = fact(amend=amend)
    return {
        **{k: a[k] for k in ("source", "period", "published", "accession", "form")},
        "kind": "notice",
    }


def bar(day, close):
    return dict(
        source=ETF,
        period="2026-08-" + day,
        kind="bar",
        close=str(close),
        adjClose=str(close),
        splitFactor="1",
        divCash="0",
        currency="USD",
        series="split and dividend adjusted",
    )


STAGES = {
    "setup": (
        "08-04T02:00",
        [fact(MAIN, 2025, 100), fact(PEER, 2025, 100), fact(PEER, 2026, 104), bar("03", 50)],
    ),
    "pending": ("08-04T20:05", [notice()]),
    "verified": ("08-04T20:08", [fact()]),
    "repeat": ("08-04T20:10", [notice(), fact()]),
    "brief": ("08-05T01:15", [bar("04", 51)]),
    "amending": ("08-05T14:57", [notice(True)]),
    "corrected": ("08-05T15:00", [fact(millions=102, amend=True)]),
    "interrupted": ("08-06T01:05", []),
    "partial": ("08-06T01:15", []),
    "recovered": ("08-06T01:22", [bar("05", 52)]),
    "quiet": ("08-07T01:15", [bar("06", 52)]),
}


def seed(engine, s: Settings, stage="corrected", *, events=None):
    if s.mode not in {"demo", "test"} or stage not in STAGES:
        raise ValueError("Demo only")
    storage = store(s)
    for name, (instant, items) in STAGES.items():
        at = stamp(instant)
        prepared = prepare(storage, events[name] if events is not None else items)
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            prior = db.check(s)["simulated"]
            if not prior or prior < at:
                if name == "setup":
                    if db.one("select id from version where kind='question'"):
                        raise ValueError("Seed an empty workspace")
                    w = save(
                        db,
                        at,
                        "watchlist",
                        Watchlist(
                            title="Chip suppliers",
                            issuer=Issuer(name="Meridian Silicon", cik=MAIN[4:]),
                            peers=[
                                Issuer(name="Cobalt Logic", cik=PEER[4:]),
                                Issuer(name="Atlas Microsystems", cik=OTHER[4:]),
                            ],
                            funds=["FABX"],
                        ),
                    )
                    save(
                        db,
                        at,
                        "question",
                        Question(
                            title="Is demand weakening among semiconductor suppliers?",
                            watchlist=w["id"],
                        ),
                    )
                changed = capture(db, prepared, at)
                for src in (MAIN, PEER, OTHER, ETF):
                    if name in ("interrupted", "partial") and src == MAIN:
                        checked(db, src, at, "Provider unavailable", False)
                    else:
                        checked(db, src, at, "updated" if src in changed else "checked, unchanged")
                incidents(db, at)
                db.run("update workspace set simulated=:t", t=at)
                if name in ("brief", "partial", "quiet"):
                    schedule(db, at)
        if name in ("brief", "partial", "quiet"):
            # A crash between scheduling and rendering is recovered by the same drain.
            worker = Worker(
                engine, lambda at=at, prior=prior: max(prior or at, at), storage, None, Capture()
            )
            for _ in range(25):
                if not worker.once():
                    break
        if name == stage:
            break
