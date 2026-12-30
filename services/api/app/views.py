"""Response contracts are also used to generate the TypeScript client."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from .config import Preferences, Question, Watchlist
from .core import Row


class Version[T](BaseModel):
    id: UUID
    spec: T
    rev: int
    at: datetime | None = None


class Result(BaseModel):
    state: str
    source: str | None = None
    period: str | None = None
    reason: str | None = None
    ids: list[str]
    value: str | None = None
    base: str | None = None
    change: str | None = None
    name: str | None = None
    signal: str | None = None
    expires: str | None = None


class Body(BaseModel):
    main: Result
    peers: list[Result] = []
    method: str = ""
    interpretation: str | None = None
    followup: str | None = None
    observed: int = 0
    delta: str | None = None
    previous: str | None = None
    previous_result: Result | None = None
    list_rev: int | None = None


class Claim(BaseModel):
    id: UUID
    question: UUID
    at: datetime
    rev: int
    seq: int
    body: Body
    superseded: bool = False


class Price(BaseModel):
    session: str
    ids: list[str]
    close: str | None = None
    change: str | None = None


class Health(BaseModel):
    name: str | None = None
    source: str
    attempt: datetime | None
    success: datetime | None
    newest: str | None
    status: str
    delay: str
    due: datetime | None
    gap: str | None
    price: Price | None
    healthy: bool
    overdue: bool


class Section(BaseModel):
    issuer: str | None = None
    title: str
    id: UUID
    funds: list[str]
    body: Body


class Artifact(BaseModel):
    status: str
    sections: list[Section]
    summary: str
    note: str
    coverage: list[Health]
    run: dict[str, str | int]
    previous: str | None


class Correction(BaseModel):
    at: datetime
    input: UUID
    claim: UUID | None
    body: Body | None


class Report(BaseModel):
    id: UUID
    created: datetime
    cutoff: datetime
    artifact: Artifact
    corrections: list[Correction]
    digest: str


class ReportLine(BaseModel):
    id: UUID
    known: datetime | None = None
    cutoff: datetime
    status: str
    corrected: bool
    session: str


class Message(BaseModel):
    key: str
    at: datetime
    message: str
    ref: UUID | None


class Today(BaseModel):
    now: datetime
    mode: str
    capture: bool
    channel_available: bool
    preferences: Version[Preferences]
    questions: list[Version[Question]]
    watchlists: list[Version[Watchlist]]
    claims: list[Claim]
    reports: list[ReportLine]
    coverage: list[Health]
    inbox: list[Message]
    jobs: list[Row]
    heartbeat: datetime | None


class Evidence(BaseModel):
    id: UUID
    source: str
    kind: str
    data: dict[str, str | int]
    seen: datetime
    published: datetime | None
    verified: datetime | None
    recorded: datetime
    digest: str
    predecessor: UUID | None
    successors: list[UUID]
