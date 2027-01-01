from decimal import Decimal as D
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Hash = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]
Family = Literal[
    "trend",
    "rotation",
    "absolute",
    "relative",
    "dual",
    "crossover",
    "reversion",
    "volatility",
    "fundamental",
    "quality",
    "value",
    "macro",
    "accumulation",
    "blend",
]
ISSUER = ("fundamental", "quality", "value")
EQUITY = ("NOVA", "ARCH")
SECTORS = ("CHIP", "GRID")
BASE = ("WORLD", "CHIP", "BILL")
GRID = (20, 60, 120)


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    snapshot: Hash
    family: Family = "rotation"
    mode: Literal["observed", "reconstructed"] = "reconstructed"
    parent: Hash | None = None
    capital: int = Field(default=50000, ge=1000, le=1000000)
    horizon: Literal[20, 60, 120] = 60
    search: bool = False
    comparison: Literal["default", "lower", "higher", "price", "equal"] = "default"
    cap: int = Field(default=20, ge=1, le=20)
    group: int = Field(default=20, ge=1, le=20)
    turnover: int = Field(default=110, ge=100, le=110)
    minimum: int = Field(default=0, ge=0, le=500)
    band: int = Field(default=0, ge=0, le=100)
    draws: int = Field(default=2000, ge=100, le=2000)
    rotation_share: int = Field(default=50, ge=1, le=99)
    netting: bool = True

    @model_validator(mode="after")
    def compatible(self):
        if self.search and (
            self.family != "rotation" or self.comparison != "default" or self.horizon != 60
        ):
            raise ValueError("Search requires rotation with default control and grid")
        if self.horizon != 60 and self.family not in (
            "absolute",
            "relative",
            "dual",
            "rotation",
            "blend",
        ):
            raise ValueError("This rule has fixed windows")
        if self.family != "blend" and self.rotation_share != 50:
            raise ValueError("Choose blend to set sleeve budgets")
        allowed = (
            ("price", "equal")
            if self.family in ISSUER
            else ("lower", "higher")
            if self.family != "reversion"
            else ()
        )
        if self.comparison != "default" and self.comparison not in allowed:
            raise ValueError("Incompatible control")
        return self

    def paths(self):
        controls = {
            "rotation": ["equal", "lower", "higher", "trend"],
            "blend": ["equal", "rotation", "volatility"],
            "trend": ["lower", "higher"],
            "relative": ["mix"],
            "dual": ["relative", "mix"],
            "reversion": ["equal", "opposite"],
            "macro": ["higher", "absolute"],
            "crossover": ["higher", "trend"],
        }
        names = (
            ["price", "issuer_equal"]
            if self.family in ISSUER
            else controls.get(self.family, ["higher", "lower"])
        )
        if self.comparison != "default":
            names = [("issuer_equal" if self.comparison == "equal" else self.comparison), *names]
        return list(dict.fromkeys([self.family, *names]))

    def assets(self):
        if self.family in ISSUER:
            return ("WORLD", "BILL", *EQUITY)
        return (*BASE, "GRID") if self.family in ("rotation", "reversion", "blend") else BASE


def decide(name, x, n=60, share=50):
    used: dict = {}
    ranks = []

    def get(a, k):
        value = x.get(a, {}).get(k)
        if value is None:
            raise ValueError(f"{a} missing {k}")
        used[a + " " + k] = value
        return value

    def rank(pair, k, low=False):
        ranks.extend(sorted(pair, key=lambda a: (get(a, k) * (1 if low else -1), a)))
        return ranks[0]

    def sleeve():
        k = f"return_{n}"
        if name == "trend":
            xs = get("CHIP", "months")
            if len(xs) != 10:
                raise ValueError("Need ten complete month ends")
            return {"CHIP": D(1) if xs[-1] > sum(xs) / 10 else D(".5")}
        if name in ("higher", "lower"):
            return {"CHIP": D(1 if name == "higher" else ".75")}
        if name in ("mix", "equal", "issuer_equal"):
            pair = {"mix": ("WORLD", "CHIP"), "equal": SECTORS, "issuer_equal": EQUITY}[name]
            return dict.fromkeys(pair, D(".5"))
        if name in ("relative", "dual", "rotation"):
            a = rank(SECTORS if name == "rotation" else ("CHIP", "WORLD"), k)
            return (
                {a: D(1)}
                if name == "relative"
                or get(a, k) > get("WORLD" if name == "rotation" else "BILL", k)
                else {}
            )
        if name in ("opposite", "reversion"):
            return {rank(SECTORS, "return_5", name == "reversion"): D(1)}
        if name in (*ISSUER, "price"):
            field = {
                "price": "return_60",
                "fundamental": "acceleration_pp",
                "value": "pe",
                "quality": "ttm_operating_margin",
            }[name]
            for a in EQUITY:
                if name == "value" and get(a, field) <= 0:
                    raise ValueError(f"{a} nonpositive P/E")
                if name == "quality" and get(a, "ttm_sales") <= 0:
                    raise ValueError(f"{a} nonpositive sales")
            return {rank(EQUITY, field, name == "value"): D(1)}
        if name == "absolute":
            fraction = D(get("CHIP", k) > 0)
        elif name == "macro":
            fraction = D(get("CHIP", "slope_bp") > 0)
        elif name == "crossover":
            fraction = D(get("CHIP", "fast") > get("CHIP", "slow"))
        elif name == "volatility":
            vol = get("CHIP", "volatility_60")
            if vol <= 0:
                raise ValueError("Nonpositive volatility")
            fraction = min(D(1), D(".12") / vol)
        elif name == "accumulation":
            loss = get("CHIP", "decline")
            fraction = D(1 if loss >= D(".1") else ".5" if loss >= D(".05") else 0)
        elif name == "blend":
            parts = [decide(p, x, n) for p in ("rotation", "volatility")]
            used["components"] = parts
            return {
                a: sum(
                    p["sleeve"].get(a, 0) * D(w) / 100
                    for p, w in zip(parts, (share, 100 - share), strict=True)
                )
                for a in SECTORS
            }
        else:
            raise ValueError("Unknown rule")
        return {"CHIP": fraction}

    result = sleeve()
    return dict(sleeve=result, operands=used, ranks=ranks)


def targets(rule, signal):
    raw = {"WORLD": D(".8")}
    for a, w in signal["sleeve"].items():
        raw[a] = raw.get(a, D(0)) + D(".2") * w
    raw["BILL"] = D(1) - sum(raw.values())
    risky = [a for a in raw if a not in ("BILL", "WORLD")]
    weights = raw.copy()
    for a in risky:
        weights[a] = min(raw[a], D(rule.cap) / 100)
    group = sum(weights[a] for a in risky)
    if group > D(rule.group) / 100:
        for a in risky:
            weights[a] *= D(rule.group) / 100 / group
    weights["BILL"] = D(1) - sum(w for a, w in weights.items() if a != "BILL")
    if min(weights.values()) < 0 or sum(weights.values()) > 1:
        raise ValueError("Unfunded portfolio")
    return dict(raw=raw, weights=weights, limited=raw != weights)
