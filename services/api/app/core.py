import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from functools import cache
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo

import exchange_calendars as xc
from sqlalchemy import Connection, Engine, create_engine, make_url, text

type Row = dict[str, Any]
PACIFIC = ZoneInfo("America/Los_Angeles")
EAST = ZoneInfo("America/New_York")
CALENDAR = "XNYS-" + xc.__version__
ROOT = Path(__file__).resolve().parents[3]


def iso(value):
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    return str(value)


def encode(obj) -> str:
    return json.dumps(obj, sort_keys=True, default=iso, separators=(",", ":"), allow_nan=False)


def clean(obj):
    return json.loads(encode(obj))


def digest(obj) -> str:
    return hashlib.sha256(encode(obj).encode()).hexdigest()


class Clock(Protocol):
    def __call__(self) -> datetime: ...


def utc() -> datetime:
    return datetime.now(UTC)


class Sessions(Protocol):
    def is_session(self, d: date) -> bool: ...
    def close(self, d: date) -> datetime: ...


class Exchange:
    @staticmethod
    @cache
    def calendar():
        return xc.get_calendar("XNYS", start="2020-01-01", end="2035-12-31")

    @staticmethod
    @cache
    def is_session(d: date) -> bool:
        return Exchange.calendar().is_session(str(d))

    @staticmethod
    @cache
    def close(d: date) -> datetime:
        return Exchange.calendar().session_close(str(d)).to_pydatetime()


market: Sessions = Exchange()


def previous_session(session: date) -> date:
    prev = session - timedelta(days=1)
    while not market.is_session(prev):
        prev -= timedelta(days=1)
    return prev


def expected(now: datetime, calendar: Sessions = market) -> date:
    d = now.astimezone(EAST).date()
    # Allow the vendor window even on shortened sessions.
    while not calendar.is_session(d) or now < max(
        calendar.close(d) + timedelta(minutes=90), datetime.combine(d, time(17, 30), EAST)
    ):
        d -= timedelta(days=1)
    return d


def cutoff(d: date, zone: str, hour: str) -> datetime:
    local = datetime.combine(d, time.fromisoformat(hour), ZoneInfo(zone))
    return local.astimezone(UTC)


@dataclass(frozen=True, repr=False)
class Settings:
    mode: str
    url: str
    objects: Path
    role: str = "api"
    env: dict[str, str] = field(default_factory=dict)

    @property
    def hosted(self):
        return self.env.get("HOSTED") == "1"

    @classmethod
    def load(cls, role="api"):
        e = dict(os.environ)
        mode = e.get("MODE", "demo")
        url = e.get(
            "DATABASE_URL", "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_demo"
        )
        s = cls(mode, url, Path(e.get("OBJECTS", ROOT / ".private" / mode)).resolve(), role, e)
        db = make_url(url)
        if mode not in {"demo", "test", "connected"} or db.drivername != "postgresql+psycopg":
            raise RuntimeError("Expected MODE and PostgreSQL psycopg URL")
        if not s.hosted and (
            db.host not in {"127.0.0.1", "localhost", "::1"}
            or bool(db.query)
            or not (db.database or "").endswith("_" + mode)
        ):
            raise RuntimeError("Use a local database ending in _MODE")
        if s.objects.is_relative_to(ROOT / "apps") or s.objects.is_relative_to(Path("/srv/web")):
            raise RuntimeError("Storage must be private")
        if s.hosted and (mode != "connected" or db.query.get("sslmode") != "verify-full"):
            raise RuntimeError("Hosted use requires connected mode with verified TLS")
        if e.get("K_SERVICE") and not s.hosted:
            raise RuntimeError("Cloud Run requires hosted configuration")
        if (
            s.hosted
            and role == "worker"
            and (bool(e.get("MAIL_KEY")) != (e.get("EMAIL_ENABLED") == "1"))
        ):
            raise RuntimeError("Inconsistent mail configuration")
        if e.get("MAIL_KEY") and (not s.hosted or role != "worker" or e.get("K_SERVICE") is None):
            raise RuntimeError("Mail transport restricted to hosted worker")
        required = []
        if mode == "connected" and role in {"worker", "poll"}:
            required += ["SEC_ID", "TIINGO_TOKEN"]
            if not re.fullmatch(r"[ -~]+ [^\s@]+@[^\s@]+\.[a-zA-Z]+", e.get("SEC_ID", "")):
                raise RuntimeError("Configure SEC_ID with organization and contact email")
        if s.hosted and role in ("verify", "replay", "reset-demo", "seed"):
            raise RuntimeError("Local operation only")
        if s.hosted and role != "migration":
            if e.get("OWNER_EMAIL") and not re.fullmatch(
                r"[^@,;\s<>]+@[^@,;\s<>]+", e["OWNER_EMAIL"]
            ):
                raise RuntimeError("Configure a single owner address")
            required += ["BUCKET"]
            if role == "api":
                required += ["IAP_AUDIENCE", "OWNER_SUB", "OWNER_EMAIL", "ORIGIN"]
            if role in {"worker", "watchdog"}:
                required += ["SERVICE_AUD", "SERVICE_SUB"]
            if e.get("MAIL_KEY"):
                required += ["MAIL_FROM", "OWNER_EMAIL", "ORIGIN"]
            if "ORIGIN" in required and not re.fullmatch(r"https://[\w.-]+", e.get("ORIGIN", "")):
                raise RuntimeError("Set a private HTTPS origin")
        for key in required:
            if not e.get(key):
                raise RuntimeError(f"Missing {key}")
        return s


def database(s: Settings) -> Engine:
    return create_engine(
        s.url,
        pool_size=3,
        max_overflow=2,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5, "prepare_threshold": None},
    )


class DB:
    def __init__(self, c: Connection):
        self.c = c

    def run(self, sql: str, **params):
        return self.c.execute(text(sql), params)

    def one(self, sql: str, **params) -> Row:
        return dict(next(self.run(sql, **params).mappings(), {}))

    def all(self, sql: str, **params) -> list[Row]:
        return [dict(row) for row in self.run(sql, **params).mappings()]

    def lock(self):
        # Serialize short writes for this single-owner workspace, never I/O.
        self.run("select pg_advisory_xact_lock(826607)")

    def confirm(self):
        # Call from a later transaction. Seeing a row bounds its commit time
        # from above, including when a worker died immediately after commit.
        self.run("""update availability set confirmed=greatest(written,clock_timestamp())
                    where confirmed is null""")

    def visible_through(self, cutoff: datetime) -> datetime:
        # Serialized workspace writers form a prefix. Never include a write
        # whose durability was not established at this information boundary.
        row = self.one(
            """select min(written) - interval '1 microsecond' as t
                     from availability where tstzrange(written,confirmed) @> cast(:cutoff as timestamptz)""",
            cutoff=cutoff,
        )
        return row["t"] or cutoff

    def check(self, s: Settings):
        row = self.one("select * from workspace")
        if row.get("mode") != s.mode:
            raise RuntimeError("Wrong workspace")
        return row


def clock(engine: Engine, s: Settings) -> Clock:
    with engine.connect() as c:
        DB(c).check(s)
    if s.mode == "connected":
        return utc

    def now():
        with engine.connect() as c:
            return DB(c).check(s)["simulated"] or utc()

    return now


@cache
def session_open(d: date) -> datetime:
    return Exchange.calendar().session_open(str(d)).to_pydatetime()


@cache
def next_session(d: date) -> date:
    return Exchange.calendar().next_session(str(d)).date()


@cache
def month_end(d: date) -> date:
    from calendar import monthrange

    last = d.replace(day=monthrange(d.year, d.month)[1])
    return Exchange.calendar().date_to_session(str(last), direction="previous").date()
