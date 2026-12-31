from datetime import timedelta
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..core import clean, iso
from ..paper.journal import found, match, require
from .delivery import dispatch
from .journal import (
    CAPACITY,
    MAX_BYTES,
    MAX_RECEIPTS,
    configure,
    control,
    coverage,
    isolated,
    policy,
    transaction,
)
from .policy import Policy, quiet
from .recovery import quota


class CloseBar(BaseModel):
    start: str
    close: str | None
    revision: int
    seq: int


class Calculation(BaseModel):
    ids: list[str]
    value: str
    base: str
    change: str
    period: str


class Proof(BaseModel):
    rule: str
    bars: list[CloseBar] | None = None
    settings: list[int] | None = None
    action: str | None = None
    percent: str | None = None
    age_seconds: int | None = None
    end: str | None = None
    verified: int | None = None
    source: str | None = None
    before: Calculation | None = None
    after: Calculation | None = None
    delta: str | None = None
    prior_at: str | None = None
    at: str | None = None


class Attempt(BaseModel):
    at: str
    status: str
    reason: str | None


class Alert(BaseModel):
    id: str
    position: int
    kind: str
    symbol: str
    observed: str
    expires: str
    expired: bool
    critical: bool
    channel: str
    policy: int
    spec: Policy
    proof: Proof
    earlier: int | None
    later: int | None
    status: str
    reason: str | None
    action: str | None
    acknowledged: str | None
    received: str
    decided: str
    attempts: list[Attempt]


class Page(BaseModel):
    cursor: int
    items: list[Alert]


class Pulse(BaseModel):
    run: str | None
    cursor: int
    boundary: int
    revision: int
    reset: bool
    ids: list[int]


class AlertPreferences(BaseModel):
    rev: int
    spec: Policy
    symbols: list[str]
    preview: str


class Coverage(BaseModel):
    status: str
    reason: str | None
    watermark: str | None = None
    audited: str | None = None
    incidents: int
    recoveries: int
    duplicates: int
    dropped: int
    retry: str | None = None
    mismatch: dict | None = None


class StreamHealth(BaseModel):
    mode: str
    connected: bool
    clock: str
    last_frame: str | None
    retry: str | None
    coverage: dict[str, Coverage]
    research: str
    queue: int
    oldest: float | None
    skew: float | None
    quota: dict[str, int]
    capacity: int
    retained: int
    limit: int
    receipts: int
    receipt_limit: int
    accepted: int
    lost: int
    total: int
    p95: float | None


def preferences(db, c):
    spec = policy(db, c["policy"])
    at = c["clock"]
    preview = "Quiet hours disabled"
    if spec["quiet"]:
        muted = quiet(spec, at)
        t = at.replace(second=0, microsecond=0)
        for _ in range(60 * 48):
            t += timedelta(minutes=1)
            if quiet(spec, t) != muted:
                break
        preview = ("Quiet ends " if muted else "Quiet begins ") + t.astimezone(
            ZoneInfo(spec["zone"])
        ).strftime("%b %d %H:%M %Z")
    return dict(rev=c["policy"], spec=spec, symbols=c["symbols"], preview=preview)


def alerts(db, c, before=None, position=None):
    return [
        dict(r["body"], **{k: v for k, v in r.items() if k != "body"})
        for r in db.all(
            """
        select a.position,a.body,p.spec,d.status,d.reason,r.action,r.at acknowledged,i.received,s.decided,
        (a.deadline<=clock_timestamp() or cast(a.body->>'expires' as timestamptz)<=:clock
         or (a.body->>'symbol'='SEC' and cast(a.body->>'expires' as timestamptz)<=coalesce((select simulated from workspace),:clock))) expired,
        prev.position earlier,nxt.position later,
        coalesce((select jsonb_agg(jsonb_build_object('status',x.status,'reason',x.reason,'at',x.at) order by x.n)
        from stream_attempt x where x.id=a.id),'[]') attempts
        from stream_alert a join stream_intent d using(id) join stream_input i using(seq)
        join stream_step s using(seq) join stream_policy p on p.rev=i.policy
        left join lateral (select action,at from stream_read where id=a.id
                           order by at desc limit 1) r on true left join stream_alert prev on prev.id=a.previous
        left join stream_alert nxt on nxt.previous=a.id
        where a.position<:before and (:pos=0 or a.position=:pos)
        order by a.position desc limit 40""",
            clock=c["clock"],
            before=before or 2**63 - 1,
            pos=position or 0,
        )
    ]


def mount(app, engine, s):
    from ..http import Key, Match, command

    isolated(s)
    router = APIRouter(prefix="/v1")

    def read(fn):
        with transaction(engine, s, False) as db:
            return clean(fn(db, found(control(db))))

    def write(key, route, data, fn):
        with transaction(engine, s) as db:
            db.lock()
            c = found(control(db))
            return command(db, key, "stream/" + route, data, lambda: fn(db, c))

    @router.get("/alerts/stream", response_model=Pulse)
    def pulse(cursor: Annotated[int, Query(ge=0, le=2**53 - 1)] = 0, run: UUID | None = None):
        with transaction(engine, s, False) as db:
            c = db.one("select run,projected,head,policy from stream_control")
            if not c:
                return dict(run=None, cursor=0, boundary=0, revision=0, reset=True, ids=[])
            high = db.one("select coalesce(max(position),0) n from stream_alert")["n"]
            # Sequence values survive demo resets and aborted writes. Bound
            # catch-up by actual revisions, never by distance between IDs.
            reset = (
                run != c["run"]
                or cursor > high
                or (
                    high - cursor > 40
                    and bool(
                        db.one(
                            "select 1 from stream_alert where position>:n order by position offset 40 limit 1",
                            n=cursor,
                        )
                    )
                )
            )
            ids = (
                []
                if reset or c["head"] != c["projected"]
                else db.all(
                    """select a.position from stream_alert a join stream_intent d using(id)
              join stream_step s using(seq) where a.position>:n and d.status='queued' and d.channel='foreground'
              and s.decided>clock_timestamp()-interval '5 seconds' order by a.position""",
                    n=cursor,
                )
            )
            return dict(
                run=str(c["run"]),
                cursor=high if reset or c["head"] == c["projected"] else cursor,
                boundary=c["projected"],
                revision=c["policy"],
                reset=reset,
                ids=[r["position"] for r in ids],
            )

    @router.get("/alerts", response_model=Page)
    def listing(before: Annotated[int, Query(gt=0, le=2**53 - 1)] | None = None):
        def page(db, c):
            rows = alerts(db, c, before)
            return dict(items=rows, cursor=rows[-1]["position"] if len(rows) == 40 else 0)

        return read(page)

    @router.get("/alerts/{position}", response_model=Alert)
    def detail(position: int):
        return read(
            lambda db, c: found(
                next(iter(alerts(db, c, position=position)), None) if 0 < position < 2**53 else None
            )
        )

    @router.post("/alerts/{position}/receive")
    def receive(position: int, key: Key, run: UUID):
        # Idempotency replays confirm the stored command, but never grant
        # permission to display the same interruption again.
        first = False

        def claim(db, c):
            nonlocal first
            first = True
            require(c["run"] == run, "Expired stream cursor")
            row = found(
                db.one(
                    """select id,decided>clock_timestamp()-interval '5 seconds' timely
                    from stream_alert join stream_step using(seq) where position=:p""",
                    p=position,
                )
            )
            return dict(accepted=row["timely"] and bool(dispatch(db, "foreground", row["id"])))

        result = write(key, "receive", [position, run], claim)
        return dict(accepted=first and result["accepted"])

    @router.post("/alerts/{position}/acknowledge")
    def acknowledge(position: int, key: Key, action: Literal["read", "dismissed"] = "read"):
        def ack(db, c):
            row = found(db.one("select id from stream_alert where position=:p", p=position))
            db.run(
                """insert into stream_read(id,action) values(:i,:a)
                   on conflict do nothing""",
                i=row["id"],
                a=action,
            )
            return db.one(
                "select action from stream_read where id=:i order by at desc", i=row["id"]
            )

        return write(key, "ack", [position, action], ack)

    @router.get("/alert-preferences", response_model=AlertPreferences)
    def get_policy():
        return read(preferences)

    @router.put("/alert-preferences", response_model=AlertPreferences)
    def save(body: Policy, expected: Match, key: Key):
        def update(db, c):
            match(c["policy"], expected)
            configure(db, c, body)
            return preferences(db, control(db))

        return write(key, "policy", [expected, body.model_dump()], update)

    @router.post("/alert-preferences/stop", response_model=AlertPreferences)
    def stop(key: Key):
        def emergency(db, c):
            p = Policy(**policy(db, c["policy"]))
            p.stopped = True
            configure(db, c, p)
            return preferences(db, control(db))

        return write(key, "stop", {}, emergency)

    @router.post("/alert-preferences/test")
    def test(key: Key):
        def capture(db, c):
            require(c["mode"] == "interactive", "Shadow only")
            return dict(
                message="Open your private inbox", at=iso(db.one("select clock_timestamp() t")["t"])
            )

        return write(key, "test", {}, capture)

    @router.get("/stream/health", response_model=StreamHealth)
    def health():
        def query(db, c):
            stats = db.one("""select count(*) total,count(*) filter(where status='accepted') accepted,
                percentile_disc(0.95) within group(order by extract(epoch from changed-received)*1000)
                filter(where status='accepted') p95 from stream_intent join stream_alert using(id)
                join stream_input using(seq)""")
            times = db.one(
                """select extract(epoch from clock_timestamp()-min(received) filter(where seq>:n)) oldest,
                        max(extract(epoch from written-received))*1000 skew from stream_input""",
                n=c["projected"],
            )
            return dict(
                mode=c["mode"],
                connected=c["connected"],
                clock=c["clock"],
                last_frame=c["last_frame"],
                retry=c["retry"],
                coverage=coverage(c),
                research="pending"
                if db.one(
                    """
                    select 1 from thesis where seq>:n and at<=(select simulated from workspace)
                    union all select 1 from stream_input where seq>:cursor and body->>'kind'='filing'
                    limit 1""",
                    n=c["thesis"],
                    cursor=c["projected"],
                )
                else c["state"].get("research", "Waiting"),
                lost=c["state"].get("lost", 0),
                queue=c["head"] - c["projected"],
                capacity=CAPACITY,
                retained=c["bytes"],
                limit=MAX_BYTES,
                receipts=c["head"],
                receipt_limit=MAX_RECEIPTS,
                quota=quota(db),
                **stats,
                **times,
            )

        return read(query)

    app.include_router(router)
