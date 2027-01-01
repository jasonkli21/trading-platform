from typing import Annotated, Any

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field

from ..analysts import service as notes
from ..analysts.routes import NoteView
from ..config import Spec
from ..paper.views import Plan, Proposal, Ref, Summary
from ..review.history import instant
from ..review.jobs import verify as verify_review
from ..review.views import Balance
from ..review.weekly import score
from .analytics import Options
from .outcomes import cohort, outcome
from .service import context, detail, get, review

Identifier = Annotated[int, Path(gt=0, le=9223372036854775807)]


class Confirmation(Spec):
    options: Options
    reason: str = Field(max_length=500, default="")
    token: str = Field(pattern="^[0-9a-f]{64}$")


class Concentration(BaseModel):
    top: list[str]
    largest: str
    five: str
    hhi: str
    effective: str


class Exposure(BaseModel):
    nav: str
    cash: str
    unsettled: str | None = None
    funds: dict[str, str]
    direct: dict[str, str]
    chips: dict[str, str]
    chip_weight: str
    sectors: dict[str, str]
    countries: dict[str, str]
    equity: str
    issuers: dict[str, dict[str, str]]
    totals: dict[str, str]
    shared: dict[str, str]
    overlap: str
    shared_usd: str
    rank: Concentration | None
    coverage: str


class Impact(BaseModel):
    covered: str
    shock: str
    delta: str
    fraction: str
    end: str
    difference: str | None
    months: list[str]


class Scenario(BaseModel):
    name: str
    ideal: Exposure
    funded: Exposure
    plan: Plan | None
    turnover: str
    risk: dict[str, str] | None
    impacts: dict[str, dict[str, Impact]]


class Window(BaseModel):
    days: list[str]
    gaps: list[str]
    eligible: int
    correlations: dict[str, str | None]


class Analysis(BaseModel):
    cases: list[Scenario]
    window: Window


class TrialProof(BaseModel):
    id: str
    at: str
    digest: str
    summary: Summary


class Pins(BaseModel):
    engine: str
    ready: str
    stage: int
    decision: str
    dataset: str
    holding: str
    trial: str
    signal: str
    composition: dict[str, Any]
    note: int | None
    run: TrialProof | None


class Explanation(BaseModel):
    id: int
    prior: int | None
    next: int | None
    analyzed: str
    current: bool
    allowed: bool
    error: str
    token: str | None
    card: Proposal
    analysis: Analysis | None
    policy: dict[str, str]
    dependencies: Pins
    context: NoteView | None
    adapter: dict[str, Any]


class Cohort(BaseModel):
    at: str
    rows: list[dict[str, Any]]
    totals: dict[str, int]
    horizons: dict[str, dict[str, dict[str, int]]]


class OutcomeBook(BaseModel):
    marks: list[str]
    observed: list[dict[str, str]]
    checksum: str
    revision: int
    at: str
    run: str
    matched: bool
    frozen: str | None
    terms: dict[str, dict[str, str]]
    result: Balance
    simulated: list[dict[str, Any]]


class ResearchScore(BaseModel):
    cutoff: str
    issue: str
    claim: str
    counts: dict[str, int | str | None]
    demand: dict[str, int | str | None]


def research_score(db, ident):
    """Use only the weekly issue that actually cited this verified finding."""
    pins = get(db, ident)["inputs"]
    job = pins["note"]
    if not context(db, job, pins["note_hash"]):
        return None
    issue = db.one(
        """
      select e.digest,e.body from analyst_note a join review_event e on e.kind='weekly'
      where a.job=:job and exists (
        select 1 from jsonb_array_elements(e.body->'inputs'->'runs') r
        where r->>'ref'=a.body->'packet'->>'source')
      order by e.seq limit 1""",
        job=job,
    )
    if not issue:
        return None
    verify_review(db)
    inputs = issue["body"]["inputs"]
    output = issue["body"]["output"]
    claims = [c for c in inputs["claims"] if c["name"] == "demand"]
    if len(claims) != 1:
        return None
    return dict(
        issue=issue["digest"],
        cutoff=output["cutoff"],
        counts=output["accuracy"],
        claim=claims[0]["body"]["claim"],
        demand=score(claims, inputs["labels"], instant(output["cutoff"])),
    )


class Outcome(BaseModel):
    research: ResearchScore | None
    books: list[OutcomeBook]
    cohort: Cohort


def mount(app, engine, s):
    from ..http import Key, Match

    router = APIRouter(prefix="/v1/recommendations")

    @router.get("", response_model=list[int])
    def listing(before: int = Query(9223372036854775807, gt=0, le=9223372036854775807)):
        with engine.connect() as c:
            db = notes.AnalystDB(c, s)
            if not db.one("select to_regclass('recommendation') t")["t"] or not db.one(
                "select id from recommendation"
            ):
                return []
            notes.guard(db, s)
            return [
                x["id"]
                for x in db.all(
                    "select id from recommendation where id<:i order by id desc limit 32", i=before
                )
            ]

    @router.get("/cohort", response_model=Cohort)
    def responses():
        with notes.session(engine, s) as db:
            return cohort(db)

    @router.get("/{ident}", response_model=Explanation)
    def read(ident: Identifier):
        with notes.session(engine, s) as db:
            return detail(db, ident, Options())

    @router.post("/{ident}/compare", response_model=Explanation)
    def compare(ident: Identifier, body: Options):
        with notes.session(engine, s) as db:
            return detail(db, ident, body)

    @router.post("/{ident}/review", response_model=Ref)
    def decide(ident: Identifier, body: Confirmation, key: Key, match: Match):
        return review(engine, s, ident, body, key, match)

    @router.get("/{ident}/outcome", response_model=Outcome)
    def results(ident: Identifier):
        with notes.session(engine, s) as db:
            return dict(outcome(engine, db, ident), research=research_score(db, ident))

    app.include_router(router)
