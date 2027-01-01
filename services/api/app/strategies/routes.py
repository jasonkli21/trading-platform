from datetime import date
from typing import Literal

from fastapi import Query
from pydantic import BaseModel, Field

from ..config import Spec
from ..core import clean, encode
from ..history.reader import Decision
from ..integrations.policy import Denied, need
from . import service as svc
from .adapter import features, pin, supports
from .registry import Hash, Rule


class Mutation(Spec):
    action: Literal["confirm", "tick", "retry", "cancel", "rejected", "suspended", "retired"]
    id: Hash
    rule: Rule | None = None
    reason: str = Field(default="", max_length=240)


class Preview(BaseModel):
    id: str
    version: int
    protocol: dict
    remaining: int
    warning: str


class Study(BaseModel):
    id: str
    state: str
    lifecycle: str
    rev: int
    expired: bool | None
    reason: str | None
    rule: Rule
    attempt: int
    verdict: str | None
    available: bool
    trials: dict[str, str]


class Catalog(BaseModel):
    snapshots: list[str]
    studies: list[Study]


def catalog(db):
    studies = []
    for r in db.all("select *,lease<=clock_timestamp() expired from study order by created desc"):
        try:
            svc.rights(db, r["snapshot"])
        except Denied as exc:
            r.update(available=False, reason=str(exc), verdict=None, trials={})
        else:
            attempt = db.one(
                "select trials from study_attempt where study=:i and attempt=:a",
                i=r["id"],
                a=r["attempt"],
            )
            r.update(
                available=True,
                verdict=(r["summary"] or {}).get("verdict"),
                trials=attempt.get("trials", {}),
            )
        studies.append(dict(r, rule=r["protocol"]["rule"]))
    snapshots = []
    for row in db.all("select id,request from history_snapshot order by created desc"):
        if supports(Decision.model_validate(row["request"])):
            try:
                svc.rights(db, row["id"])
            except Denied:
                continue
            snapshots.append(row["id"])
    return Catalog(snapshots=snapshots, studies=[Study.model_validate(r) for r in studies])


def execute(engine, s, key, match, m):
    if m.action == "tick":
        return svc.tick(engine, s, m.id, match, key)
    return svc.change(engine, s, key, match, m.action, m.id, m.rule, m.reason)


def mount(app, engine, s):
    from ..http import Key, Match

    @app.get("/v1/strategies", response_model=Catalog)
    def studies():
        with svc.read(engine, s) as db:
            return catalog(db)

    @app.post("/v1/strategies/preview", response_model=Preview)
    def draft(rule: Rule):
        return svc.preview(engine, s, rule)

    @app.post("/v1/strategies")
    def change(m: Mutation, key: Key, match: Match):
        return execute(engine, s, key, match, m)

    @app.get("/v1/strategies/{ident}/verify")
    def replay(ident: Hash):
        with svc.read(engine, s) as db:
            return svc.verify(db, s, ident)

    @app.get("/v1/strategies/{ident}/attempts")
    def attempts(ident: Hash):
        with svc.read(engine, s) as db:
            row = svc.get(db, ident)
            svc.rights(db, row["snapshot"])
            return clean(
                db.all("select * from study_attempt where study=:i order by attempt", i=ident)
            )

    @app.get("/v1/strategies/{ident}/evidence")
    def evidence(ident: Hash, day: date, path: str = Query(max_length=24)):
        with svc.read(engine, s) as db:
            row = svc.get(db, ident)
            rule = svc.check(db, row)
            out = svc.artifact(s, row)
            need(path in out["paths"], "Path unavailable")
            trace = next((r for r in out["paths"][path]["trace"] if r["day"] == str(day)), None)
            if trace is None:
                raise Denied("Date unavailable in this path")
            data, _ = pin(db, s, rule.snapshot)
            _, proof = features(data, day, rule.mode, rule.assets())
            need(trace["view"] == proof["view"], "Decision evidence changed")
            return clean(dict(origin="synthetic", snapshot=rule.snapshot, evidence=proof))

    @app.get("/v1/strategies/{ident}")
    def result(
        ident: Hash,
        offset: int = Query(0, ge=0, le=1024),
        path: str = Query("", max_length=24),
        part: Literal["summary", "trace", "values", "events"] = "summary",
    ):
        with svc.read(engine, s) as db:
            row = svc.get(db, ident)
            svc.check(db, row)
            svc.rights(db, row["snapshot"], "process")
            svc.rights(db, row["snapshot"], "export")
            svc.rights(db, row["snapshot"])
            out = svc.artifact(s, row)
            if part == "summary":
                response = dict(
                    paths=[n for n in row["protocol"]["paths"] if n in out["paths"]]
                    + [n for n in out["paths"] if n not in row["protocol"]["paths"]],
                    protocol=row["protocol"],
                    summary=out["summary"],
                    checkpoint=row["selection"],
                    artifact=row["result"],
                    attempts=db.all(
                        "select * from study_attempt where study=:i order by attempt", i=ident
                    ),
                )
            else:
                need(path in out["paths"], "Path unavailable")
                items = out["paths"][path][part]
                response = dict(total=len(items), rows=items[offset : offset + 20])
            need(len(encode(response)) < 1000000, "Response too large")
            return clean(dict(response, id=ident, origin="synthetic"))
