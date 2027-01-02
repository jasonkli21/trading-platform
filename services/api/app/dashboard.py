"""Small, local-only projections. The journal and verified publications own eligibility."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from .analysts import service as notes
from .history.intake import guard as history_guard
from .integrations.policy import Denied
from .paper import journal
from .recommendations.analytics import Options
from .recommendations.service import chain, detail


class Opportunity(BaseModel):
    proposal: UUID
    explanation: int | None = None
    status: str
    expires: datetime
    ready: bool
    reason: str
    direct: str | None = None
    target: str | None = None
    exposure: str | None = None
    alternative: str | None = None
    fees: str | None = None


class Dashboard(BaseModel):
    paper: datetime
    enabled: bool
    items: list[Opportunity]
    published: list[UUID]
    more: bool
    weekly: str | None
    investigation: str | None
    history: bool
    analysts: bool


def opportunity(db, row, at, enabled):
    card = journal.state(db, row, at)
    publication = chain(db, row)
    result = Opportunity(
        proposal=row["id"],
        status=card["status"],
        expires=row["expires"],
        ready=enabled and card["status"] == "action",
        reason=card["body"].get("reason") or "",
    )
    if not publication:
        return result
    result.ready = False
    result.explanation = publication["id"]
    if publication["proposal"] != row["id"]:
        result.reason = "The proposal changed. Awaiting a replacement explanation."
        return result
    try:
        notes.guard(db, db.settings)
        d = detail(db, publication["id"], Options())
    except (journal.Conflict, ValueError, OSError):
        result.reason = "Could not verify the publication. Check its inputs."
        return result
    result.ready = bool(d["allowed"] and d["token"])
    if not result.ready and result.status == "action":
        result.reason = d["error"] or (
            "Paper work paused" if not enabled else "Check current evidence and publication rights."
        )
    if d["analysis"]:
        current, _, rule = d["analysis"]["cases"]
        result.direct = current["ideal"]["direct"]["CHIPS"]
        result.target = rule["ideal"]["direct"]["CHIPS"]
        if current["ideal"]["rank"] and rule["ideal"]["rank"]:
            result.exposure = current["ideal"]["chip_weight"]
            result.alternative = rule["ideal"]["chip_weight"]
        if rule["plan"]:
            result.fees = rule["plan"]["cost"]
    return result


def mount(app, engine, s):
    @app.get("/v1/dashboard", response_model=Dashboard)
    def dashboard():
        with engine.connect() as c:
            db = notes.AnalystDB(c, s)
            db.run("set transaction isolation level repeatable read, read only")
            db.check(s)
            at = journal.now(db)
            enabled = s.env.get("PAPER") != "off"
            rows = db.all(
                """select * from (
               select distinct on(trial,session) * from proposal where at<=:at
               order by trial,session,rev desc) p
               order by (expires>:at and body->>'status'='action') desc,
               case when expires>:at then expires end, at desc,id limit 33""",
                at=at,
            )

            def recent(kind):
                return db.one(
                    "select digest from review_event where kind=:k order by seq desc limit 1",
                    k=kind,
                ).get("digest")

            def supported(guard):
                try:
                    guard(db, s)
                    return True
                except Denied:
                    return False

            return dict(
                paper=at,
                enabled=enabled,
                items=[opportunity(db, row, at, enabled) for row in rows[:32]],
                published=[
                    x["id"]
                    for x in db.all("""select p.id from (
                   select id,trial,session from proposal order by at desc,rev desc,id limit 100
                   ) p where exists
                   (select 1 from recommendation r join proposal q on q.id=r.proposal
                    where q.trial=p.trial and q.session=p.session)""")
                ],
                more=len(rows) > 32,
                weekly=recent("weekly"),
                investigation=recent("investigate"),
                history=supported(history_guard)
                and bool(db.one("select 1 from history_chunk where visible is not null limit 1")),
                analysts=supported(notes.guard),
            )
