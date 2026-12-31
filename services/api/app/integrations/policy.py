"""Fixed operations. Profiles can narrow the local simulation, never authorize egress."""

import os
import re
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from ..core import Settings, utc


class Denied(ValueError):
    pass


def need(ok, reason="Invalid response"):
    if not ok:
        raise Denied(reason)


class Profile(StrEnum):
    OFF = "disabled"
    LOCAL = "offline"
    FREE = "strict-free"
    BUDGET = "budgeted"


@dataclass(frozen=True)
class Capability:
    provider: str
    origin: str
    path: str
    auth: tuple[str, ...]
    scope: str
    interval: str
    basis: str
    vintage: str
    retry: bool = True
    permissions: str = "synthetic storage, processing and local display only"
    windows: tuple[str, ...] = ("account minute", "account UTC day", "operation minute")


SEC = "https://data.sec.gov"
APCA = ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY")
REGISTRY = MappingProxyType(
    {
        "submissions": Capability(
            "SEC",
            SEC,
            r"/submissions/CIK[0-9]{10}(?:-submissions-[0-9]+)?\.json",
            ("SEC_ID",),
            "issuer",
            "filing",
            "as filed",
            "acceptance",
        ),
        "facts": Capability(
            "SEC",
            SEC,
            r"/api/xbrl/companyfacts/CIK[0-9]{10}\.json",
            ("SEC_ID",),
            "issuer",
            "quarter",
            "USD consolidated",
            "accession",
        ),
        "daily": Capability(
            "Tiingo",
            "https://api.tiingo.com",
            r"/tiingo/daily/[A-Z][A-Z0-9.-]{0,9}/prices",
            ("TIINGO_TOKEN",),
            "ETF",
            "day",
            "raw and adjusted",
            "retrieval",
        ),
        "bars": Capability(
            "Alpaca",
            "https://data.alpaca.markets",
            "/v2/stocks/bars",
            APCA,
            "iex",
            "1Min or 1Day",
            "raw",
            "asof symbol",
        ),
        "stream": Capability(
            "Alpaca",
            "wss://stream.data.alpaca.markets",
            "/v2/iex",
            APCA,
            "iex",
            "1Min",
            "raw",
            "updatedBars",
            False,
        ),
        "observations": Capability(
            "FRED",
            "https://api.stlouisfed.org",
            "/fred/series/observations",
            ("FRED_API_KEY",),
            "series",
            "original",
            "lin",
            "real-time window",
        ),
        "files": Capability(
            "Local",
            "private",
            "",
            (),
            "ordered triple",
            "day",
            "raw-actions",
            "manifest",
            False,
            "private owner import",
            (),
        ),
    }
)


@dataclass(frozen=True)
class Proof:
    operation: str
    profile: Profile
    effective: int
    expires: int
    rights: tuple[str, ...]
    territory: str
    allocation: str
    remaining: int
    minute: int
    day: int
    endpoint: int
    budget: int = 0
    unit_cost: int = 0
    retain: int = 86400
    purpose: str = "private simulation"
    entitlement: str = ""


def local_proof(op):
    need(op in REGISTRY, "Unknown operation")
    return Proof(
        op,
        Profile.LOCAL,
        0,
        4102444800,
        ("store", "display", "process"),
        "local",
        "synthetic",
        300,
        30,
        300,
        30,
        entitlement=REGISTRY[op].scope,
    )


def profile(s, op):
    need(op in REGISTRY, "Unknown operation")
    key = "PROVIDER_" + REGISTRY[op].provider.upper()
    value = s.env.get(key, "offline")
    need(os.getenv(key, "offline") == value, "Configuration changed")
    try:
        return Profile(value)
    except ValueError:
        raise Denied("Unknown profile") from None


def admit(p: Proof, now, origin, path):
    need(type(p) is Proof and p.operation in REGISTRY, "Missing evidence")
    cap = REGISTRY[p.operation]
    need(origin == cap.origin and re.fullmatch(cap.path, path), "Destination denied")
    need(type(p.profile) is Profile and p.profile != Profile.OFF, "Disabled")
    need(
        all(
            type(v) is int and 0 <= v <= 10**10
            for v in (
                p.remaining,
                p.minute,
                p.day,
                p.endpoint,
                p.effective,
                p.expires,
                p.unit_cost,
                p.budget,
                p.retain,
            )
        )
        and p.effective <= now < p.expires
        and min(p.remaining, p.minute, p.day, p.endpoint, p.retain) > 0,
        "Expired or unknown limits",
    )
    need(p.rights == ("store", "display", "process") and p.territory == "local", "Rights denied")
    need(p.purpose == "private simulation" and p.entitlement == cap.scope, "Entitlement denied")
    if p.profile == Profile.BUDGET:
        need(p.allocation == "enforced cap" and 0 < p.unit_cost <= p.budget, "Budget denied")
    else:
        need(
            p.allocation == ("dedicated nonbillable" if p.profile == Profile.FREE else "synthetic")
            and p.unit_cost == p.budget == 0,
            "Overage risk",
        )
    return cap


def guard(s: Settings, p, origin, path, *, loopback=False):
    cap = admit(p, utc().timestamp(), origin, path)
    need(
        s.mode in ("demo", "test")
        and os.getenv("MODE", "demo") == s.mode
        and not s.hosted
        and not s.env.get("K_SERVICE")
        and os.getenv("HOSTED") != "1"
        and not os.getenv("K_SERVICE")
        and os.getenv("ROLE", "api") in ("api", s.role)
        and (
            s.role == "provider-demo"
            or (
                s.role == "history-demo"
                and history_scope(s)
                and p.profile == Profile.LOCAL
                and p.operation != "stream"
            )
            or (s.role == "provider-import" and p.operation == "files")
            or (s.mode == "test" and s.role == "api")
        ),
        "Workspace denied",
    )
    need(profile(s, p.operation) == p.profile, "Profile denied")
    need(loopback is True or p.operation == "files", "External release held")
    return cap


def readiness(s):
    rows = []
    for op, c in REGISTRY.items():
        try:
            mode = profile(s, op).value
        except Denied:
            mode = "invalid"
        rows.append(
            dict(
                provider=c.provider,
                operation=op,
                profile=mode,
                configured=all(bool(s.env.get(k)) for k in c.auth),
                scope=c.scope,
                interval=c.interval,
                basis=c.basis,
                vintage=c.vintage,
                rights=c.permissions,
                blocker=(
                    "disabled or missing proof"
                    if mode != "offline"
                    else "external hold"
                    if c.auth
                    else "local only"
                ),
            )
        )
    return rows


def history_scope(s):
    from sqlalchemy import make_url

    local = (None, "", "127.0.0.1", "::1")
    return (
        s.mode == "demo"
        and make_url(s.url).database in ("history_demo", "research_browser_demo")
        and s.env.get("PGHOSTADDR") in local
        and os.getenv("PGHOSTADDR") in local
        and not s.env.get("PGSERVICE")
        and not os.getenv("PGSERVICE")
    )
