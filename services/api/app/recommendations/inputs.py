"""Local examples only. No file, upload or remote address is accepted by the API."""

from datetime import datetime
from decimal import Decimal as D
from typing import Literal

from pydantic import AwareDatetime, Field, StrictInt, StrictStr

from ..config import Spec
from ..core import clean, digest, encode
from ..paper.examples import FUNDS, NOW, example_snapshot
from ..paper.inputs import Snapshot

IDS = ["p01", "p02", "p03"]


def check(condition):
    if not condition:
        raise ValueError("Invalid, incomplete or unavailable synthetic input")


class Export(Spec):
    format: Literal["pi/1"]
    revision: StrictInt = Field(gt=0, le=1000)
    released: AwareDatetime
    mapping: list[StrictStr] = Field(max_length=3)
    snapshot: Snapshot


def sample(rev):
    s = example_snapshot()
    s.source_revision = f"v{rev}"
    s.portfolio = "sample"
    if rev == 2:
        s.positions[1].quantity = D(99)
        s.available = D(100)
    return clean(
        dict(format="pi/1", revision=rev, released=NOW, mapping=IDS, snapshot=s.model_dump())
    )


def adapter(raw, at, prior=None):
    check(len(encode(raw)) <= 4096)
    x = Export.model_validate(raw)
    s = x.snapshot
    check(
        raw == sample(x.revision)
        and x.revision in (1, 2)
        and s.as_of <= x.released <= at
        and x.mapping == IDS
    )
    check(
        s.total
        == s.available + s.unsettled + sum(p.quantity * (p.mark or D(0)) for p in s.positions)
    )
    if prior:
        adapter(prior, at)
        check(x.revision > prior["revision"] or digest(raw) == digest(prior))
    return dict(repeat=digest(raw) == digest(prior), previous=prior, current=raw, eligible=False)


class Slice(Spec):
    fund: Literal["WORLD", "CHIPS", "CASHX"]
    issuer: str = Field(pattern="^[a-z0-9-]{1,30}$")
    sector: Literal["chips", "other", "bills", "unknown"]
    country: Literal["US", "CA", "unknown"]
    weight: StrictStr = Field(pattern=r"^(0\.\d{1,8}|1)$")


class File(Spec):
    source: Literal["fictional/1"]
    basis: Literal["USD fraction"]
    effective: AwareDatetime
    released: AwareDatetime
    confirmed: AwareDatetime
    revision: StrictInt
    supersedes: int | None
    rights: bool = Field(strict=True)
    rows: list[Slice] = Field(max_length=100)


def composition(rev):
    check(rev in (1, 2))
    rows = []

    def add(f, i, s, c, w):
        rows.append(dict(fund=f, issuer=i, sector=s, country=c, weight=str(D(w) / 100)))

    for f, m, a in [("WORLD", 8, 2), ("CHIPS", 40, 20)]:
        add(f, "meridian", "chips", "US", m)
        add(f, "atlas", "chips", "US", a)
    for i in range(45):
        add("WORLD", f"w{i}", "other", "US" if i < 25 else "CA", 2)
    for i in range(8):
        if not i and rev == 1:
            add("CHIPS", "unknown", "unknown", "unknown", 5)
        else:
            add("CHIPS", f"c{i}", "chips", "US" if i < 3 else "CA", 5)
    add("CASHX", "treasury", "bills", "US", 100)
    return dict(
        source="fictional/1",
        basis="USD fraction",
        effective="2026-10-01T00:00:00Z",
        released="2026-10-25T00:00:00Z",
        confirmed=f"2026-10-2{5 + rev}T00:00:00Z",
        revision=rev,
        supersedes=1 if rev == 2 else None,
        rights=True,
        rows=rows,
    )


def validate(raw, at: datetime):
    check(len(encode(raw)) <= 16384)
    x = File.model_validate(raw)
    check(
        x.rights
        and x.effective <= x.released <= x.confirmed <= at
        and x.revision in (1, 2)
        and x.supersedes == (x.revision - 1 or None)
    )
    names: dict = {}
    for r in x.rows:
        check(
            r.issuer.upper() not in FUNDS
            and D(r.weight) > 0
            and (r.sector == "unknown") == (r.country == "unknown") == (r.issuer == "unknown")
        )
        check((r.fund == "CASHX") == (r.sector == "bills"))
        check(names.setdefault(r.issuer, (r.country, r.sector)) == (r.country, r.sector))
    check(len({(r.fund, r.issuer) for r in x.rows}) == len(x.rows))
    for f in FUNDS:
        check(sum(D(r.weight) for r in x.rows if r.fund == f) == 1)
    return x
