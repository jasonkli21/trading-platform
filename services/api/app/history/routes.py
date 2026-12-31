"""Bounded local owner surface. Never expose provider response bodies."""

import os
from datetime import date
from typing import Literal

from fastapi import Query
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel

from ..core import DB, clean, digest
from ..integrations.policy import Denied, need
from .corpus import CATALOG, END, START
from .intake import allowed, guard, load, progress
from .metrics import parse
from .reader import Decision, calculate, select
from .snapshots import export, freeze, generation, replay


class Member(BaseModel):
    security: str
    symbol: str
    sector: str
    status: str
    issuer: str
    effective: str
    valid: int
    expected: int
    gaps: list[str]
    reasons: list[str]
    values: dict[str, str | None]


class Source(BaseModel):
    series: str
    entity: str
    day: str
    published: str
    ready: str
    ref: str
    details: str


class HistoryView(BaseModel):
    version: int
    files: int
    eligible: int
    observed: int
    excluded: int
    unresolved: int
    members: list[Member]
    units: dict[str, str]
    frozen: list[str]
    through: str | None
    failures: list[str]
    evidence: list[Source]


class HistoryFreeze(BaseModel):
    id: str
    economic: str


class PaperPreview(BaseModel):
    sessions: int
    actions: int
    assets: list[str]
    digest: str


def mount(app, engine, s):
    from ..core import encode
    from ..http import Key, Match

    @app.exception_handler(Denied)
    async def problem(request, exc):
        return JSONResponse({"detail": {"message": str(exc)}}, 409)

    @app.get("/v1/history", response_model=HistoryView)
    def history(
        day: date,
        cutoff: AwareDatetime,
        mode: Literal["observed", "reconstructed", "latest"],
        asset: str = "NOVA",
        offset: int = Query(0, ge=0, le=20000),
    ):
        need(START <= day <= END, "Choose a date from January 3, 2022 through December 31, 2025")
        q = Decision(day=day, cutoff=cutoff, mode=mode)
        with engine.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            guard(db, s)
            data = load(db, s, audit=True)
            for item in data[0].values():
                allowed(item["plan"], "display")
            guard(db, s)
            runs = progress(db)
            frozen = db.all("select id from history_snapshot order by created desc limit 10")
        view = calculate(data, q)
        evidence = []
        rows = [
            r
            for (a, k, d), r in select(data, q).items()
            if (a == asset and k in ("listing", "daily", "filing")) or a in CATALOG
        ]
        rows.sort(key=lambda r: r["published"], reverse=True)
        for r in rows[offset : offset + 25]:
            body = r["body"]
            if r["series"] == "filing" and not body.get("missing"):
                body = dict(
                    accession=body["accession"],
                    form=body["form"],
                    locator=body["locator"],
                    **parse(clean(r)),
                )
            evidence.append(dict(r, details=encode(body)))
        return clean(
            dict(
                view,
                evidence=evidence,
                version=generation(data[0]),
                files=len(data[0]),
                through=runs["through"]["visible"],
                failures=[r["name"] for r in runs["chunks"] if r["error"]],
                frozen=[r["id"] for r in frozen],
            )
        )

    @app.post("/v1/history", response_model=HistoryFreeze)
    def save(q: Decision, key: Key, match: Match):
        with engine.connect() as c:
            guard(DB(c), s)
        return freeze(engine, s, q, match, key)

    @app.get("/v1/history/{ident}/preview", response_model=PaperPreview)
    def preview(ident: str):
        need(os.getenv("PAPER") != "off" and s.env.get("PAPER") != "off", "Paper work paused")
        with engine.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            guard(db, s)
            _, _, h = export(
                *replay(db, s, db.one("select * from history_snapshot where id=:i", i=ident))
            )
        return dict(
            sessions=len(h.bars),
            actions=len(h.actions),
            assets=h.universe,
            digest=digest(h.model_dump()),
        )
