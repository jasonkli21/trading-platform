from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from .inputs import Snapshot


class Ref(BaseModel):
    id: UUID


class Metric(BaseModel):
    net: str | None
    growth: str | None
    volatility: str | None
    drawdown: str | None
    turnover: str | None
    underwater: int | None
    cost: str
    ending: str
    acted: int
    blocked: int


class Comparison(BaseModel):
    reduction: str
    loss: str
    met: bool


class Summary(BaseModel):
    verdict: str
    unchanged: bool
    metrics: dict[str, Metric]
    comparisons: dict[str, Comparison | None]
    start: date
    end: date
    sample: str
    vintage: str
    eligible: int
    expired: int
    blocked: int
    returns: int
    decisions: str
    ledger: str
    measurement: str


class Value(BaseModel):
    day: date
    nav: str
    wealth: str
    drawdown: str
    cash: str
    unsettled: str
    receivable: str
    flow: str
    quantity: list[str]
    marks: list[str]


class LedgerView(BaseModel):
    values: list[Value]
    events: list[dict[str, Any]]


class Sensitivity(BaseModel):
    policy: str
    delay: int
    bp: int
    metrics: Metric


class Results(BaseModel):
    summary: Summary
    paths: dict[str, LedgerView]
    cells: list[Sensitivity]
    signals: list[dict[str, Any]]


class Stage(BaseModel):
    name: str
    rev: int
    reason: str
    evidence: str
    at: datetime
    actor: str


class CoverageInfo(BaseModel):
    source: str
    count: int
    events: int
    start: date
    end: date
    universe: list[str]
    vintage: str
    basis: str
    lag_minutes: int
    last_ready: datetime
    stream: str
    revision: int


class Frozen(BaseModel):
    start: date
    end: date
    sample: str
    rule: str
    capital: str
    downside: str
    sacrifice: str
    netting: bool
    sandbox: bool
    lookthrough: bool
    portfolio: str | None
    info: CoverageInfo
    policy: dict[str, str]
    identity: dict[str, str]


class Dataset(Ref):
    stream: str
    rev: int
    at: datetime
    digest: str
    info: CoverageInfo


class Holding(Ref):
    body: Snapshot
    fictional: bool
    rev: int
    confirmed: datetime | None
    digest: str


class Draft(Ref):
    body: Snapshot
    fictional: bool
    prior: int
    previous: Snapshot | None
    digest: str


class Leg(BaseModel):
    asset: str
    mark: str
    quantity: str
    current: str
    pending: str
    weight: str
    target: str
    desired: str
    units: str
    feasible: str
    after: str
    fee: str
    shortfall: str
    action: str


class Plan(BaseModel):
    nav: str
    legs: list[Leg]
    free: str
    reserved: str
    available: str
    other: str
    sale_net: str
    netting: bool
    indicative_cost: str
    cost: str
    constraints: list[str]


class Signal(BaseModel):
    mean: str
    last: str
    levels: dict[str, str]
    next_review: date
    sector: str


class Evaluation(BaseModel):
    status: str
    reason: str
    signal: Signal | None = None
    plan: Plan | None = None
    model_open: datetime | None = None


class Event(BaseModel):
    at: datetime
    choice: str
    body: dict[str, Any]


class Proposal(Ref):
    session: date
    rev: int
    stage_rev: int
    trial: UUID
    portfolio: str
    stage: str
    status: str
    version: int
    events: list[Event]
    at: datetime
    expires: datetime
    dataset: UUID
    snapshot: UUID
    body: Evaluation


class Run(Ref):
    forward: bool
    at: datetime
    state: str
    reason: str | None
    summary: Summary | None
    digest: str


class Experiment(Ref):
    parent: UUID | None
    dataset: UUID
    at: datetime
    spec: Frozen
    stages: list[Stage]
    runs: list[Run]


class Desk(BaseModel):
    now: datetime
    enabled: bool
    datasets: list[Dataset]
    holdings: list[Holding]
    trials: list[Experiment]
    proposals: list[Proposal]
    policy: dict[str, str]
