from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..config import Spec
from ..core import Row


class Citation(BaseModel):
    id: str | None = None
    source: str
    accession: str
    period: str
    published: str
    family: str
    locator: str
    value: str | None = None
    quote: str | None = None
    hash: str
    url: str | None = None


class Finding(BaseModel):
    ref: str | None = None
    title: str
    known: str
    previous: str | None
    change: str | None
    delta: str | None
    peers: list[Row]
    eligible: int
    declining: int
    citations: list[Citation]
    steps: list[Row]
    families: int
    gaps: list[str]
    stop: str
    next_check: str


class Candidate(BaseModel):
    id: str
    cik: str
    symbol: str
    proxy: str
    reasons: list[str]
    spread: str | None


class Counts(BaseModel):
    searched: int
    eligible: int
    checked: int
    missing: int
    flagged: int


class Screen(BaseModel):
    ref: str | None = None
    day: str
    basis: str
    counts: dict[str, Counts]
    candidates: list[Candidate]


class Choice(Spec):
    action: Literal["dismiss", "snooze", "add"]
    reason: str = Field(default="", max_length=240)


class Link(Spec):
    event: str = Field(max_length=100)
    proposal: str = Field(max_length=80)


class Note(Spec):
    text: str = Field(min_length=1, max_length=500)


class Balance(BaseModel):
    portfolio: str | None = None
    rev: int | None = None
    start: str
    end: str
    cash: str
    equity: str
    unsettled: str
    receivable: str
    quantity: list[str]
    gaps: list[str]
    paths: dict[str, Row]
    comparisons: list[Row]
    events: list[Row]


class Execution(BaseModel):
    event: str
    order: str
    kind: str
    side: str
    asset: str
    quantity: str
    executed: str
    price: str
    fee: str
    suggestions: list[str]


class Book(BaseModel):
    result: Balance
    active: list[Execution]
    links: dict[str, str]
    entries: list[Row]
    spec: Row


class Batch(BaseModel):
    id: str
    prior: int
    portfolio: str
    rows: list[Row]
    errors: list[str]
    duplicates: list[str]
    before: Balance
    after: Book | None


class Correction(BaseModel):
    portfolio: str
    rev: int
    at: str
    result: Balance


class Weekly(BaseModel):
    claims: list[Row]
    cutoff: str
    start: str
    status: str
    known: str
    runs: list[Finding]
    screens: list[Screen]
    books: list[Balance]
    accuracy: dict[str, int | str | None]
    gaps: list[str]
    trials: list[Row]
    decisions: list[Row]
    catalysts: list[Row]
    reports: list[Row]
    correction: Correction | None


class Record[T](BaseModel):
    name: str
    rev: int
    at: datetime
    digest: str
    body: T


class ReviewDesk(BaseModel):
    now: datetime
    enabled: bool
    investigations: list[Record[Finding]]
    screens: list[Record[Screen]]
    choices: dict[str, Record[Row]]
    issues: list[Record[Weekly]]
    books: list[Record[Book]]
    sandbox: Row
    notes: dict[str, Record[Row]]
    policy: Row
