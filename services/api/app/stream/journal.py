"""Short serialized receipt writes, optimistic projection, and durable cursor."""

import os
from contextlib import contextmanager
from datetime import timedelta
from random import uniform
from time import monotonic

from ..core import DB, Settings, clean, digest, encode, iso, utc
from ..paper.journal import require
from .policy import Policy
from .projection import project
from .wire import MIN, Fault, decode, handshake, instant, subscriptions

CAPACITY = 128
MAX_BYTES = 32 * 1024 * 1024
MAX_RECEIPTS = 4096


class LocalDB(DB):
    def __init__(self, connection, s, write):
        super().__init__(connection)
        self.settings = s
        self.writable = write


def writer(db):
    require(isinstance(db, LocalDB) and db.writable, "Use an isolated stream transaction")
    isolated(db.settings)
    db.check(db.settings)


def isolated(s: Settings):
    require(
        s.mode in ("demo", "test")
        and not s.hosted
        and s.role
        in (
            "stream-demo",
            "stream-worker",
            "stream-verify",
            "stream-benchmark",
            "api",
            "verify",
            "replay",
        ),
        "Offline stream only",
    )
    require(
        os.getenv("MODE", "demo") == s.mode
        and os.getenv("HOSTED") != "1"
        and not os.getenv("K_SERVICE")
        and os.getenv("ROLE", "api") in ("api", s.role)
        and not s.env.get("K_SERVICE"),
        "Runtime changed",
    )


@contextmanager
def transaction(engine, s, write=True):
    isolated(s)
    with engine.begin() as c:
        db = LocalDB(c, s, write)
        if not write:
            db.run("set transaction isolation level repeatable read,read only")
        else:
            require(s.role not in ("verify", "replay", "stream-verify"), "Read only")
            db.run("set local lock_timeout='2s'")
            db.run("select pg_advisory_xact_lock(826608)")
        isolated(s)
        db.check(s)
        yield db
        if write:
            require(
                db.one("select mode from workspace for share")["mode"] == s.mode,
                "Workspace changed",
            )
        isolated(s)


def control(db, token=None):
    row = db.one("select * from stream_control")
    if token is not None:
        require(row and token == (row["run"], row["generation"]), "Collector fenced")
    return row


def coverage(c):
    """Display the verified prefix as of the latest known scenario clock."""
    result = {}
    for name, item in c["state"].get("series", {}).items():
        reason = None
        if c["head"] != c["projected"]:
            reason = "pending receipts"
        elif not c["connected"]:
            reason = "disconnected"
        elif item.get("watermark") and c["clock"] - instant(item["watermark"]) >= 3 * MIN:
            reason = "last verified minute behind scenario clock"
        result[name] = (
            dict(item, status="uncertain", reason=reason)
            if reason and item["status"] == "healthy"
            else item
        )
    return result


def latest_thesis(db):
    return db.one("select coalesce(max(seq),0) n from thesis")["n"]


def policy(db, rev):
    return db.one("select spec from stream_policy where rev=:r", r=rev)["spec"]


def configure(db, c, p):
    writer(db)
    spec = p.model_dump()
    require(set(p.symbols) <= set(c["symbols"]), "Select a subscribed instrument", 422)
    rev = c["policy"] + 1
    boundary = latest_thesis(db) if c["policy"] else c["thesis"]
    db.run(
        """insert into stream_policy(rev,boundary,spec,digest,thesis_boundary)
             values(:r,:n,cast(:p as jsonb),:d,:t)""",
        r=rev,
        n=c["head"],
        p=encode(spec),
        d=digest([rev, c["head"], spec, boundary]),
        t=boundary,
    )
    db.run("update stream_control set policy=:r", r=rev)
    db.run("""update stream_intent set status='suppressed',reason='policy changed',changed=clock_timestamp()
               where status in ('queued','failed')""")
    return rev


def append(db, c, body, at, received, *, expected_head=None):
    writer(db)
    require(at >= c["clock"], "Out-of-order receipt clock")
    require(expected_head is None or c["head"] == expected_head, "Recovery tail changed")
    n = c["head"] + 1
    if n - c["projected"] > CAPACITY and body["kind"] != "disconnect":
        require(body["kind"] == "bars", "Drain backlog first")
        return disconnect(db, c, "queue overflow", at, received, lost=len(body["rows"]))
    require(n - c["projected"] <= CAPACITY + 1, "Drain backlog first")
    body = clean(dict(body, at=iso(at), policy=c["policy"], shadow=c["mode"] == "shadow"))
    raw = encode(body)
    size = len(raw.encode())
    require(
        n <= MAX_RECEIPTS and size + c["bytes"] <= MAX_BYTES, "Retention full · stop and archive"
    )
    h = digest([n, c["generation"], received, body])
    db.run(
        """insert into stream_input(seq,generation,policy,received,body,digest)
             values(:n,:g,:p,:t,cast(:b as jsonb),:d)""",
        n=n,
        g=c["generation"],
        p=c["policy"],
        t=received,
        b=raw,
        d=h,
    )
    db.run(
        """update stream_control set head=:n,clock=:at,bytes=bytes+:size,
            last_frame=case when :valid then clock_timestamp() else last_frame end""",
        n=n,
        at=at,
        size=size,
        valid=body["kind"] in ("bars", "connected", "heartbeat"),
    )
    return n


def disconnect(db, c, reason, at, received, lost=0):
    delay = min(60, 2 ** min(c["failures"], 6)) * uniform(0.8, 1.2)
    retry = at + timedelta(seconds=delay)
    n = append(
        db,
        c,
        dict(kind="disconnect", reason=reason, scope=c["symbols"], retry=iso(retry), lost=lost),
        at,
        received,
    )
    db.run(
        """update stream_control set connected=false,generation=generation+1,retry=:retry,failures=failures+1""",
        retry=retry,
    )
    return n


class Collector:
    def __init__(self, engine, s):
        self.engine, self.s = engine, s
        self.token = None
        self.symbols: list[str] = []

    def connect(self, symbols, at, exchange, *, shadow=False, initial=None, takeover=False):
        subscriptions(symbols)
        with transaction(self.engine, self.s) as db:
            c = control(db)
            require(not c or c["head"] - c["projected"] < CAPACITY - 1, "Drain backlog first")
            if not c:
                db.run(
                    """insert into stream_control(symbols,clock,mode,thesis) values(:s,:t,:m,:n)""",
                    s=symbols,
                    t=at,
                    m="shadow" if shadow else "interactive",
                    n=latest_thesis(db),
                )
                configure(db, control(db), initial or Policy(symbols=symbols[:1]))
                c = control(db)
            require(
                c["symbols"] == symbols and shadow == (c["mode"] == "shadow"), "Different stream"
            )
            if c["connected"]:
                require(takeover, "Collector already active")
                disconnect(db, c, "collector takeover", at, utc())
                c = control(db)
            else:
                require(not c["retry"] or at >= c["retry"], "Reconnect backoff")
            require(
                not db.one(
                    """select seq from stream_input where generation=:g
                        and body->>'kind'='connecting' and written>clock_timestamp()-interval '15 seconds'
                        and not exists(select 1 from stream_input where generation=:g and body->>'kind'='connected')""",
                    g=c["generation"],
                ),
                "Handshake already in progress",
            )
            db.run("update stream_control set generation=generation+1")
            token = (c["run"], c["generation"] + 1)
            started = append(
                db, control(db, token), dict(kind="connecting", scope=symbols), at, utc()
            )
        try:
            handshake(symbols, exchange)
        except (Fault, TimeoutError, ConnectionError) as exc:
            with transaction(self.engine, self.s) as db:
                disconnect(
                    db,
                    control(db, token),
                    str(exc) if isinstance(exc, Fault) else "connection failed",
                    at,
                    utc(),
                )
            raise
        with transaction(self.engine, self.s) as db:
            c = control(db, token)
            require(
                db.one(
                    "select seq from stream_input where seq=:n and written>clock_timestamp()-interval '15 seconds'",
                    n=started,
                ),
                "Handshake expired",
            )
            require(c["head"] - c["projected"] < CAPACITY, "Drain backlog first")
            append(db, c, dict(kind="connected", scope=symbols), at, utc())
            db.run("update stream_control set connected=true,retry=null")
        self.token = token
        self.symbols = list(symbols)

    def current(self, db):
        require(self.token, "Confirm subscription first")
        c = control(db, self.token)
        require(c["connected"], "Disconnected")
        return c

    def drop(self, at):
        with transaction(self.engine, self.s) as db:
            return disconnect(db, self.current(db), "disconnected", at, utc())

    def receive(self, raw, at):
        started = monotonic()
        received = utc()
        try:
            rows = decode(raw, self.symbols, at)
        except Fault as exc:
            with transaction(self.engine, self.s) as db:
                disconnect(db, self.current(db), str(exc), at, received)
            raise
        with transaction(self.engine, self.s) as db:
            c = self.current(db)
            n = append(
                db,
                c,
                dict(kind="bars", scope=sorted({r["symbol"] for r in rows}), rows=rows),
                at,
                received,
            )
        return n, started

    def suspend(self, symbol, at, reason):
        require(
            reason in ("halted", "pending mapping", "corporate action", "delayed", "untrusted")
            and symbol in self.symbols,
            "Unsupported coverage issue",
        )
        with transaction(self.engine, self.s) as db:
            return append(
                db, self.current(db), dict(kind="gap", scope=[symbol], reason=reason), at, utc()
            )

    def heartbeat(self, at, alive=True):
        with transaction(self.engine, self.s) as db:
            c = self.current(db)
            if not alive:
                last = db.one("""select body->>'kind' kind from stream_input where body->>'kind' in
                            ('connected','miss','bars','heartbeat') order by seq desc limit 1""")
                if last.get("kind") == "miss":
                    return disconnect(db, c, "two missed health checks", at, utc())
                return append(db, c, dict(kind="miss", scope=self.symbols), at, utc())
            return append(db, c, dict(kind="heartbeat", scope=self.symbols), at, utc())


def receipt(row, spec):
    require(
        row["policy"] == row["body"]["policy"]
        and row["digest"] == digest([row["seq"], row["generation"], row["received"], row["body"]]),
        "Receipt mismatch",
    )
    return dict(row["body"], spec=spec)


def deadline(a, received):
    return received + max(timedelta(), instant(a["expires"]) - instant(a["observed"]))


def once(engine, s, before_commit=None):
    with transaction(engine, s, False) as db:
        c = control(db)
        if not c or c["head"] == c["projected"]:
            return False
        n = c["projected"] + 1
        row = db.one("select *,clock_timestamp() visible from stream_input where seq=:n", n=n)
        event = receipt(row, policy(db, row["policy"]))
        if n > 1:
            previous = db.one("select result,digest from stream_step where seq=:n", n=n - 1)
            require(
                previous and previous["digest"] == digest([n - 1, previous["result"], c["state"]]),
                "Stream state mismatch",
            )
    state = c["state"]
    result = project(state, event, n)
    h = digest([n, result, state])
    if before_commit:
        before_commit()
    with transaction(engine, s) as db:
        current = control(db, (c["run"], c["generation"]))
        if current["projected"] != n - 1:
            return False
        # A queued tail always blocks dispatch. Freeze a conflicting promotion as
        # a reproducible failed repair instead of trusting the older high-water mark.
        if event["kind"] == "snapshot" and current["head"] != n:
            state = current["state"]
            result = project(
                state, dict(event, kind="quarantined", reason="tail changed · retry"), n
            )
            result["tail"] = current["head"]
            h = digest([n, result, state])
        db.run(
            """insert into stream_step(seq,visible,result,digest) values(:n,:v,cast(:r as jsonb),:h)""",
            n=n,
            v=row["visible"],
            r=encode(result),
            h=h,
        )
        for a in result["alerts"]:
            db.run(
                """insert into stream_alert(id,seq,episode,revision,previous,body,deadline)
                   values(:id,:n,:episode,:revision,:previous,cast(:body as jsonb),:expires)""",
                n=n,
                body=encode(a),
                expires=deadline(a, row["received"]),
                **{k: a[k] for k in ("id", "episode", "revision", "previous")},
            )
            reason = a["reason"] or (
                "policy changed" if row["policy"] != current["policy"] else None
            )
            db.run(
                """insert into stream_intent(id,channel,status,reason) values(:id,:channel,:status,:reason)""",
                id=a["id"],
                channel=a["channel"],
                status="suppressed" if reason else "queued",
                reason=reason,
            )
        db.run(
            "update stream_control set projected=:n,state=cast(:v as jsonb)", n=n, v=encode(state)
        )
    return True
