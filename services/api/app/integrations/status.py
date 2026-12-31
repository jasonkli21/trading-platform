from datetime import datetime

from pydantic import BaseModel

from ..core import DB, Settings
from .policy import readiness


class Status(BaseModel):
    provider: str
    operation: str
    profile: str
    configured: bool
    scope: str
    interval: str
    basis: str
    vintage: str
    rights: str
    blocker: str
    attempt: datetime | None = None
    success: datetime | None = None
    reason: str | None = None
    retry: datetime | None = None
    age_seconds: int | None = None
    freshness: str = "unknown"
    used: int | None = None
    reserved: int | None = None
    circuit: str = "unknown"


def doctor(s: Settings, db: DB | None = None):
    rows = readiness(s)
    if db:
        db.check(s)
        for row in rows:
            op = row["operation"]
            if op == "files":
                row.update(db.one("select max(received) success from provider_file"))
                continue
            row.update(
                db.one(
                    """select count(*) used,count(*) filter(where outcome in ('uncertain','dispatching')) reserved
              from provider_attempt where account=:a and at>=date_trunc('day',now(),'UTC')""",
                    a="synthetic/" + row["provider"],
                )
            )
            row.update(
                db.one(
                    """select max(at) filter(where outcome='success' and (operation='stream' or exists(select from provider_result r where r.logical=provider_attempt.logical and r.visible<=now()))) success,max(at) attempt
              from provider_attempt where operation=:op""",
                    op=op,
                )
            )
            row.update(
                db.one(
                    """select case when outcome='dispatching' then 'uncertain' when outcome='success' then null when outcome in ('authentication','temporary','invalid','uncertain') then outcome else 'unknown' end reason,retry,
              case when retry>now() then 'cooldown' else 'ready locally' end circuit
              from provider_attempt where operation=:op order by id desc limit 1""",
                    op=op,
                )
            )
            row.update(
                db.one(
                    """select extract(epoch from now()-received)::int age_seconds,
              case when visible<=now() and now()<expires then 'cached' else 'expired' end freshness
              from provider_result where operation=:op order by id desc limit 1""",
                    op=op,
                )
            )
            active = db.one(
                "select max(retry) until from provider_attempt where operation=:op and retry>now()",
                op=op,
            )
            if active["until"]:
                row.update(circuit="cooldown", retry=active["until"])
            if row["profile"] != "offline":
                row.update(circuit="blocked", freshness="unavailable")
            elif row.get("reason"):
                row["freshness"] = "last read failed"
    return [Status(**row) for row in rows]
