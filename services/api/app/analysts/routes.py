from typing import Literal

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

from ..core import clean, utc
from ..integrations.policy import need
from ..review import history
from ..strategies.registry import Hash
from . import historical
from . import service as svc
from .recordings import GATES


class AnalysisAction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["queue", "cancel", "run"]
    id: int = Field(ge=1, le=2147483647)
    mode: Literal["off", "recorded", "reject"] = "off"


class RunInfo(BaseModel):
    id: int
    revision: int
    state: str
    preview: str
    mode: str
    expired: bool | None


class Boundary(BaseModel):
    revision: int
    cutoff: str
    preview: str
    documents: int
    question: int
    remaining: int
    summary: str


class AnalystStatus(BaseModel):
    runs: list[RunInfo]
    boundaries: list[Boundary]
    paused: bool
    reserved: int
    external: int = 0
    gates: dict[str, str]
    profile: str
    routes: list[str]


class Statement(BaseModel):
    analyst: str
    text: str
    refs: list[str]


class EvidenceField(BaseModel):
    ref: str
    role: str
    source: str
    issuer: str
    accession: str
    period: str
    locator: str
    published: str
    visible: str
    value: str | None = None
    quote: str | None = None
    hash: str


class NoteView(BaseModel):
    generated: str
    cards: list[Statement]
    items: list[EvidenceField]
    change: str
    due: str
    gaps: list[str]
    status: str
    checks: list[str]
    decision: str
    cutoff: str


class HistoryPoint(BaseModel):
    text: str
    cutoff: str
    field: str
    refs: list[dict[str, str]]


class Benchmark(BaseModel):
    path: str
    pp: str
    net: str
    blocks: int


class StudyNote(BaseModel):
    history: list[HistoryPoint]
    generated: str
    snapshot: str
    proofs: list[dict[str, str]]
    controls: list[Benchmark]
    net: str
    paired: int
    changes: int
    coverage: str
    blocked: dict[str, str]
    bp: int
    delay: int


def view(b):
    p = b["packet"]
    a = p["progress"]
    d = b["decision"]
    return dict(
        generated=b["generated"],
        cards=b["cards"],
        items=[
            dict(
                x,
                issuer=next(
                    (
                        entity["name"]
                        for entity in [p["scope"]["focal"], *p["scope"]["peers"]]
                        if x["source"] == "sec:" + entity["cik"]
                    ),
                    x["role"],
                ),
            )
            for x in p["items"]
        ],
        cutoff=p["cutoff"],
        change=p["change"],
        due=p["due"],
        gaps=p["gaps"],
        status=f"{a['completed']}/{a['required']} checks · {a['families']} independent sources · {a['stop']}",
        checks=[
            f"Round {r['round']} · {r['check']} · " + ("available" if r["complete"] else "missing")
            for r in a["checks"]
        ],
        decision=" · ".join(
            filter(
                None,
                [
                    "Cached recording"
                    if d["cached"]
                    else "Recorded simulation"
                    if d["reason"] != "off"
                    else "Deterministic",
                    d["provider"],
                    d["reason"],
                    *d["skipped"],
                ],
            )
        ),
    )


def mount(app, engine, s):
    from ..http import Key, Match

    @app.get("/v1/analysts", response_model=AnalystStatus)
    def status(offset: int = Query(0, ge=0, le=100000)):
        with svc.session(engine, s) as db:
            policy = svc.policy(db)
            runs = db.all(
                "select *,lease<=clock_timestamp() expired from analyst_job order by id desc limit 32 offset :o",
                o=offset,
            )
            boundaries = []
            for r in svc.inventory(db, history.now(db))[-8:]:
                p = svc.packet(db, r["rev"])
                boundaries.append(
                    dict(
                        revision=r["rev"],
                        cutoff=p["cutoff"],
                        preview=svc.preview(db, r["rev"]),
                        documents=len({x["accession"] for x in p["items"]}),
                        question=p["scope"]["revision"],
                        remaining=max(
                            0,
                            2
                            - db.one(
                                "select count(*) n from extraction_reservation where investigation=:i",
                                i=p["investigation"],
                            )["n"],
                        ),
                        summary=svc.render(p, None)[0]["text"],
                    )
                )
            count = db.one(
                "select count(*) n from extraction_reservation where at>clock_timestamp()-interval '24 hours'"
            )["n"]
            return clean(
                dict(
                    runs=runs,
                    boundaries=boundaries,
                    paused=s.env.get("PAPER") == "off",
                    reserved=count,
                    gates=GATES,
                    routes=svc.availability(db),
                    profile="Fixture proof active"
                    if 0 <= (utc() - policy["proof"]).total_seconds() < 86400
                    and policy["rights"].get("model") is True
                    else "Recording unavailable",
                )
            )

    @app.get("/v1/analysts/link/{ref}", response_model=int | None)
    def companion(ref: Hash):
        with svc.session(engine, s) as db:
            svc.policy(db)
            row = db.one(
                """select job,revision from analyst_note join analyst_job on job=id
                where body->'packet'->>'source'=:r or exists
                (select 1 from jsonb_array_elements(body->'proofs') proof where proof->>'id'=:r)
                order by job desc limit 1""",
                r=ref,
            )
            if not row:
                return None
            ident = row["job"]
            if row["revision"]:
                need(svc.replay(db, ident)["packet"]["source"] == ref, "Finding unavailable")
            else:
                need(
                    any(item["id"] == ref for item in historical.read(db, s, ident)["proofs"]),
                    "Study unavailable",
                )
            return ident

    @app.post("/v1/analysts", response_model=int)
    def execute(m: AnalysisAction, key: Key, match: Match):
        if m.action == "queue":
            return svc.command(engine, s, key, match, m.id, m.mode)
        with svc.session(engine, s) as db:
            j = svc.job(db, m.id)
            need(j["preview"] == match and j["revision"] > 0, "Stale analysis")
        if m.action == "cancel":
            return svc.command(engine, s, key, match, j["revision"], cancel=m.id)
        return svc.run(engine, s, m.id)

    @app.get("/v1/analysts/{ident}", response_model=NoteView)
    def note(ident: int):
        with svc.session(engine, s) as db:
            return view(svc.replay(db, ident))

    @app.get("/v1/analysts/{ident}/study", response_model=StudyNote)
    def study_note(ident: int):
        with svc.session(engine, s) as db:
            return historical.read(db, s, ident)

    @app.get("/v1/analysts/{ident}/verify", response_model=bool)
    def verify_note(ident: int):
        with svc.session(engine, s) as db:
            if svc.job(db, ident)["revision"]:
                svc.replay(db, ident)
            else:
                historical.read(db, s, ident, True)
            return True
