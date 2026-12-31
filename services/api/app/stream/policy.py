from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, model_validator

SYMBOLS = ["FABX", *[f"LAB{i}" for i in range(9)]]
type Channel = Literal["inbox", "capture", "foreground"]


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    market: bool = True
    filings: bool = True
    symbols: list[str] = Field(default_factory=lambda: SYMBOLS[:1], max_length=10)
    drop_bp: int = Field(default=200, ge=2, le=5000)
    reset_bp: int = Field(default=100, ge=0, le=4999)
    minimum: Literal["important", "critical"] = "important"
    quiet: bool = True
    start: str = Field(default="22:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end: str = Field(default="07:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    zone: str = Field(default="America/Los_Angeles", max_length=64)
    cooldown: int = Field(default=15, ge=0, le=1440)
    validity: int = Field(default=120, ge=10, le=120)
    channel: Channel = "inbox"
    stopped: bool = False

    @model_validator(mode="after")
    def valid(self):
        if len(set(self.symbols)) != len(self.symbols) or set(self.symbols) - set(SYMBOLS):
            raise ValueError("Choose distinct simulated instruments")
        if self.reset_bp >= self.drop_bp:
            raise ValueError("Rearm must be closer to zero than entry")
        if self.quiet and self.start == self.end:
            raise ValueError("Use different times or disable quiet hours")
        try:
            ZoneInfo(self.zone)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            raise ValueError("Choose an IANA timezone") from None
        return self


def quiet(p: dict, at: datetime) -> bool:
    t = at.astimezone(ZoneInfo(p["zone"])).strftime("%H:%M")
    a, b = p["start"], p["end"]
    return p["quiet"] and (a <= t < b if a < b else t >= a or t < b)


def blocked(p, at, symbol, critical):
    if p["stopped"]:
        return "emergency stop"
    if not (p["filings"] if symbol == "SEC" else p["market"] and symbol in p["symbols"]):
        return "muted"
    if not critical and p["minimum"] == "critical":
        return "minimum urgency"
    if quiet(p, at):
        return "quiet hours"
    if p["channel"] == "inbox":
        return "history only"
    return None
