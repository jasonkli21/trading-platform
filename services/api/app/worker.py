import random
from datetime import timedelta
from time import monotonic

from sqlalchemy import Engine
from sqlalchemy.exc import OperationalError

from .config import enqueue, prefs, scopes
from .core import DB, Clock, Row, digest, encode, expected, previous_session
from .delivery import Mail
from .health import checked, coverage, incidents
from .providers import Fault, Provider
from .reporting import publish, render, schedule, snapshot
from .research import capture, investigate
from .storage import Storage, prepare

LIMIT = 6


class Stale(Exception):
    pass


def dispatch(db: DB, at, reports=True, polling=True):
    db.lock()
    db.confirm()
    db.run("update workspace set heartbeat=:t", t=at)
    if reports:
        schedule(db, at)
    if polling:
        for h in coverage(db, at):
            src = h["source"]
            if h["due"] and h["due"] > at:
                continue
            if db.one(
                """select key from work where kind='poll' and payload->>'source'=:s
              and state in ('ready','leased')""",
                s=src,
            ):
                continue
            enqueue(db, "poll", f"poll:{src}:{int(at.timestamp())}", at, {"source": src})
        investigate(db, at)  # expiry and newly resumed watches
        incidents(db, at)


def recover_mail(db, at):
    db.run(
        """update attempt a set status='uncertain' from work w where w.kind='mail'
      and w.state='leased' and w.until_at<=:t and w.payload->>'key'=a.key and a.status='sending'""",
        t=at,
    )
    db.run("""update delivery set status='uncertain' where status='sending' and exists(
      select 1 from attempt a where a.key=delivery.key and a.status='uncertain')""")
    db.run(
        """update work set state='uncertain',reason='Acknowledgment unknown'
      where kind='mail' and state='leased' and until_at<=:t and exists(
      select 1 from delivery d where d.key=payload->>'key' and d.status='uncertain')""",
        t=at,
    )


def lease(db: DB, at, kinds):
    # A crashed sender may have transmitted. The right to retry ends before I/O.
    # Serialize expiry recovery with the transition to sending. Otherwise a
    # reclaimer can miss the uncommitted attempt, then lease the send again.
    db.lock()
    if {"paper", "investigate", "weekly", "screen"}.intersection(kinds):
        from .paper.journal import local_only

        local_only(db)
    if "mail" in kinds:
        recover_mail(db, at)
    db.run(
        """update work set state='failed',reason='Lease expired at attempt limit'
      where attempts>=:lim and state='leased' and until_at<=:t and kind=any(:kinds)""",
        lim=LIMIT,
        kinds=kinds,
        t=at,
    )
    return db.one(
        """with picked as (select key from work where kind=any(:kinds) and
        ((state='ready' and due<=:at) or (state='leased' and until_at<=:at))
        order by priority,due,key for update skip locked limit 1)
        update work set token=gen_random_uuid(),until_at=:at+interval '90 seconds',
        state='leased',attempts=attempts+1 where key in (select key from picked) returning *""",
        at=at,
        kinds=kinds,
    )


def fence(db: DB, job, at):
    db.lock()
    if job.get("kind") in ("paper", "investigate", "weekly", "screen") and not db.one(
        "select mode from workspace where mode in ('demo','test') for share"
    ):
        raise Stale()
    if not db.one(
        """select key from work where key=:k and state='leased' and token=:token
        and until_at>:at for update""",
        k=job["key"],
        token=job["token"],
        at=at,
    ):
        raise Stale()


def finish(db: DB, job, at, reason=None, state=None):
    if state is None:
        state = "done" if not reason else "failed" if job["attempts"] >= LIMIT else "ready"
    due = at + timedelta(seconds=min(3600, 30 * 2 ** job["attempts"]) + random.randint(0, 30))
    db.run(
        "update work set state=:state,due=:due,token=null,reason=:r where key=:k",
        state=state,
        due=due,
        r=reason,
        k=job["key"],
    )
    return state, due


def intake(db: DB, job, at, prepared, seen):
    p = job["payload"]
    src = p["source"]
    if src not in scopes(db, at):
        finish(db, job, at, state="cancelled")
        return
    changed = capture(db, prepared, at, seen)
    if job["kind"] == "facts":
        received = {r[0]["accession"] for r in prepared}
        missing = any(n["accession"] not in received for n in p["notices"])
        finish(db, job, at, "Waiting for accession facts" if missing else None)
        incidents(db, at)
        return
    items = [r[0] for r in prepared]
    status = "updated" if changed else "checked, unchanged" if items else "checked, empty"
    if src.startswith("sec:") and items:
        # The full capped overlap is cheap to re-read. A separate durable job owns facts lag.
        if changed or not db.one(
            """select key from work where kind='facts'
            and payload->>'source'=:s and created>:t""",
            s=src,
            t=at - timedelta(hours=6),
        ):
            enqueue(
                db,
                "facts",
                "facts:" + job["key"],
                at,
                {"source": src, "notices": items},
                priority=2,
            )
    if src.startswith("etf:"):
        session = expected(at)
        if not {str(session), str(previous_session(session))} <= {row["period"] for row in items}:
            status = "Missing expected bar in latest response" + (
                " · empty response" if not items else ""
            )
    checkpoint = max((i.get("published", i["period"]) for i in items), default=None)
    checked(db, src, at, status, checkpoint=checkpoint)
    finish(db, job, at)
    incidents(db, at)


class Worker:
    def __init__(
        self,
        engine: Engine,
        clock: Clock,
        storage: Storage,
        source: Provider | None,
        mail: Mail,
        reports=True,
    ):
        self.engine, self.now, self.storage, self.source, self.mail, self.reports = (
            engine,
            clock,
            storage,
            source,
            mail,
            reports,
        )

    def tick(self, budget=40):
        with self.engine.begin() as c:
            DB(c).lock()
            dispatch(DB(c), self.now(), self.reports, self.source is not None)
        with self.engine.begin() as c:
            DB(c).confirm()
        end = monotonic() + budget
        for _ in range(50):
            if monotonic() >= end or not self.once():
                break

    def once(self):
        kinds = (
            ["mail"]
            + (["report"] if self.reports else [])
            + (["poll", "facts"] if self.source else [])
        )
        with self.engine.begin() as c:
            DB(c).lock()
            job = lease(DB(c), self.now(), kinds)
        if not job:
            return False
        try:
            self.execute(job)
        except Stale:
            print(
                encode(
                    {"work": digest(job["key"])[:12], "kind": job["kind"], "result": "lease lost"}
                ),
                flush=True,
            )
        except Exception as e:
            reason = (
                str(e)
                if isinstance(e, Fault)
                else "Invalid response or input"
                if isinstance(e, (KeyError, IndexError, ValueError, TypeError))
                else "Unavailable · " + type(e).__name__
            )
            print(
                encode(
                    {
                        "work": digest(job["key"])[:12],
                        "kind": job["kind"],
                        "attempt": job["attempts"],
                        "reason": reason,
                    }
                ),
                flush=True,
            )
            try:
                with self.engine.begin() as c:
                    db = DB(c)
                    db.lock()
                    at = self.now()
                    fence(db, job, at)
                    if job["kind"] == "mail":
                        self.record_mail(db, job, at, "uncertain", None)
                    else:
                        state, due = finish(db, job, at, reason)
                        if job["kind"] == "poll":
                            checked(
                                db,
                                job["payload"]["source"],
                                at,
                                reason,
                                False,
                                due=due if state == "ready" else at + timedelta(hours=1),
                            )
                            incidents(db, at)
            except Stale:
                pass
        if job["kind"] != "mail":
            with self.engine.begin() as c:
                DB(c).confirm()
        return True

    def record_mail(self, db, job, at, status, capture_body):
        key = job["payload"]["key"]
        if status == "retry" and job["attempts"] >= LIMIT:
            status = "failed"
        db.run(
            """update attempt set status=:s,capture=cast(:capture as jsonb)
           where key=:k and num=:n""",
            s=status,
            k=key,
            n=job["attempts"],
            capture=encode(capture_body),
        )
        db.run("update delivery set status=:s where key=:k", s=status, k=key)
        finish(
            db,
            job,
            at,
            None,
            status
            if status in ("failed", "uncertain")
            else "ready"
            if status == "retry"
            else "done",
        )

    def execute(self, job: Row):
        p = job["payload"]
        kind = job["kind"]
        if kind == "mail":
            with self.engine.begin() as c:
                db = DB(c)
                db.lock()
                at = self.now()
                fence(db, job, at)
                key = p["key"]
                destination = db.one("select destination from delivery where key=:k", k=key)[
                    "destination"
                ]
                consent_at = at
                if key.startswith("weekly:"):
                    from .delivery import Capture
                    from .review.history import now as review_now

                    if not isinstance(self.mail, Capture):
                        raise Stale()
                    consent_at = review_now(db)
                if destination != getattr(self.mail, "destination", "capture") or (
                    not key.startswith("test:") and not prefs(db, consent_at)["spec"]["email"]
                ):
                    db.run("update delivery set status='cancelled' where key=:k", k=key)
                    finish(db, job, at, state="cancelled")
                    return
                db.run(
                    "insert into attempt values(:k,:n,:t,'sending',null)",
                    k=key,
                    n=job["attempts"],
                    t=at,
                )
                db.run("update delivery set status='sending' where key=:k", k=key)
            status, captured = self.mail.send(key)
        elif kind == "report":
            with self.engine.connect().execution_options(isolation_level="REPEATABLE READ") as c:
                m = snapshot(DB(c), p["session"])
            artifact = render(m)
        else:
            assert self.source
            with self.engine.begin() as c:
                db = DB(c)
                db.lock()
                at = self.now()
                fence(db, job, at)
                if p["source"] not in scopes(db, at):
                    finish(db, job, at, state="cancelled")
                    return
            items = self.source.fetch(kind, p["source"], self.now(), p)
            seen = self.now()
            prepared = prepare(self.storage, items)
        with self.engine.begin() as c:
            db = DB(c)
            db.lock()
            at = self.now()
            fence(db, job, at)
            if kind == "mail":
                self.record_mail(db, job, at, status, captured)
            elif kind == "report":
                publish(db, m, artifact, at)
                finish(db, job, at)
            else:
                intake(db, job, at, prepared, seen)


def unhealthy(metrics):
    return any(metrics.get(key) for key in ("stalled", "missing", "stuck", "overdue"))


def watchdog(db: DB, at):
    # A stalled writer can own the advisory lock. Fail promptly and independently.
    db.run("set local lock_timeout = '2s'")
    try:
        with db.c.begin_nested():
            db.lock()
    except OperationalError as exc:
        if getattr(exc.orig, "sqlstate", None) != "55P03":
            raise
        return {"stalled": True, "missing": None, "reason": "Workspace writer timeout"}
    db.confirm()
    schedule(db, at)
    incidents(db, at)
    return db.one(
        """select (select heartbeat is null or heartbeat<:at-interval '5 minutes' from workspace) stalled,
       count(*) filter(where r.id is null and s.cutoff<=:at-interval '10 minutes') missing,
       count(*) filter(where r.created<=s.cutoff+interval '10 minutes') on_time,
       count(*) total, max(extract(epoch from r.created-s.cutoff)) delay_seconds,
       (select duplicates from workspace) duplicates,
       (select count(*) from correction) corrections,
       (select count(*) from work where state='failed') failed,
       (select count(*) from work where (state='ready' and due<=:at-interval '5 minutes')
          or (state='leased' and until_at<=:at-interval '5 minutes')) stuck,
       (select count(*) from work where state='leased' and until_at<=:at) expired,
       (select max(extract(epoch from :at-created)) from work where state in ('ready','leased')) queue_seconds,
       (select jsonb_object_agg(status,n) from (select status,count(*) n from delivery group by status) d) delivery
       from scheduled s left join report r using(cutoff)""",
        at=at,
    ) | {"overdue": sum(x["overdue"] for x in coverage(db, at))}
