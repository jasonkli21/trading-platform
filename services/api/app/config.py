from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .core import DB, encode


class Spec(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Issuer(Spec):
    name: str = Field(min_length=1, max_length=160)
    cik: str = Field(pattern=r"^[0-9]{1,10}$")

    @model_validator(mode="after")
    def normalize(self) -> Self:
        if int(self.cik) == 0:
            raise ValueError("Enter a positive CIK")
        self.cik = self.cik.zfill(10)
        return self


class Watchlist(Spec):
    title: str = Field(min_length=1, max_length=100)
    issuer: Issuer
    peers: list[Issuer] = Field(max_length=10)
    funds: list[Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9.-]{0,9}$")]] = Field(max_length=10)
    paused: bool = False

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({i.cik for i in [self.issuer, *self.peers]}) != len(self.peers) + 1 or len(
            set(self.funds)
        ) != len(self.funds):
            raise ValueError("Use each issuer and fund only once")
        return self


class Question(Spec):
    title: str = Field(min_length=3, max_length=300)
    watchlist: UUID
    method: Literal["quarterly-revenue"] = "quarterly-revenue"
    supports: Literal["decline", "growth"] = "decline"
    cadence: int = Field(default=10, ge=5, le=15)
    horizon: int = Field(default=60, ge=1, le=180)
    expiry: int = Field(default=120, ge=1, le=365)
    paused: bool = False


class Preferences(Spec):
    zone: str = "America/Los_Angeles"
    hour: str = Field(default="18:15", pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    email: bool = False

    @model_validator(mode="after")
    def valid(self) -> Self:
        try:
            if (
                "/" not in self.zone
                and self.zone not in {"UTC", "GMT"}
                or self.zone.startswith(("posix/", "right/"))
            ):
                raise ValueError("Unsupported timezone")
            ZoneInfo(self.zone)
        except (ZoneInfoNotFoundError, ValueError) as e:
            raise ValueError("Use an IANA timezone") from e
        return self


PREF = "00000000-0000-0000-0000-000000000001"


def versions(db: DB, kind: str, at: datetime):
    return db.all(
        """select distinct on(id) * from version where kind=:kind and at<=:at
    order by id,rev desc""",
        kind=kind,
        at=at,
    )


def latest(db: DB, ident, at):
    return db.one("select * from version where id=:i and at<=:at order by rev desc", i=ident, at=at)


def prefs(db: DB, at):
    return latest(db, PREF, at) or {"id": PREF, "spec": Preferences().model_dump(), "rev": 0}


def sources(w):
    return ["sec:" + x["cik"] for x in [w["issuer"], *w["peers"]]] + [
        "etf:" + x for x in w["funds"]
    ]


def active(db: DB, at):
    for q in versions(db, "question", at):
        w = latest(db, q["spec"]["watchlist"], at)
        if not q["spec"]["paused"] and not w["spec"]["paused"]:
            yield q, w


def scopes(db: DB, at):
    result: dict[str, int] = {}
    for q, w in active(db, at):
        for src in sources(w["spec"]):
            result[src] = min(result.get(src, 15), q["spec"]["cadence"])
    return result


def save(db: DB, at, kind, spec: Spec, ident=None, rev=0, recipient=None):
    row = db.one(
        """insert into version values (:id,:kind,:rev,:at,cast(:spec as jsonb),:recipient) returning *""",
        id=ident or uuid4(),
        kind=kind,
        rev=rev + 1,
        at=at,
        spec=spec.model_dump_json(),
        recipient=recipient,
    )
    if kind == "watchlist":
        for src in sources(row["spec"]):
            db.run("insert into entity(source) values(:s) on conflict do nothing", s=src)
    return row


def enqueue(db: DB, kind, key, at, payload, due=None, priority=5):
    return db.run(
        """insert into work(key,kind,payload,created,due,priority)
        values(:k,:kind,cast(:p as jsonb),:t,:d,:pri) on conflict do nothing""",
        k=key,
        kind=kind,
        p=encode(payload),
        t=at,
        d=due or at,
        pri=priority,
    ).rowcount
