"""One fenced logical read can make several individually charged physical attempts."""

import json
import time
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal
from email.utils import parsedate_to_datetime
from http.client import HTTPConnection, HTTPSConnection
from random import uniform
from socket import SHUT_RDWR
from threading import Timer
from urllib.parse import urlencode
from uuid import uuid4

from ..core import CALENDAR, DB, clean, digest, encode, utc
from ..stream.wire import unique
from .peer import Peer
from .policy import REGISTRY, Denied, admit, guard, local_proof, need

SCHEMA = 2
LIMIT = 4 * 1024 * 1024


def wait_seconds(value):
    try:
        if value.isdigit():
            return min(int(value), 315360000)
        return max(0, (parsedate_to_datetime(value) - utc()).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 60


class Temporary(Exception):
    def __init__(self, delay=0):
        self.delay = delay


def decode(raw):
    return json.loads(
        raw, parse_float=Decimal, object_pairs_hook=unique, parse_constant=lambda _: need(False)
    )


class Gateway:
    def __init__(self, engine, s, op, *, peer=None, proof=None):
        self.engine, self.s, self.op = engine, s, op
        self.p = proof if proof is not None else local_proof(op)
        need(self.p.operation == op and op in REGISTRY and op != "files", "Operation denied")
        self.cap = REGISTRY[op]
        self.account = "synthetic/" + self.cap.provider
        need(peer is None or isinstance(peer, Peer), "Invalid transport")
        self.peer = peer
        self.bound_peer = peer
        self.policy = digest(vars(self.p))

    def check(self, path):
        need(
            self.policy == digest(vars(self.p))
            and self.op == self.p.operation
            and self.cap == REGISTRY[self.op]
            and self.account == "synthetic/" + self.cap.provider
            and self.peer is self.bound_peer,
            "Policy changed",
        )
        guard(self.s, self.p, self.cap.origin, path, loopback=self.peer is not None)

    @contextmanager
    def transaction(self, path):
        self.check(path)
        with self.engine.begin() as c:
            db = DB(c)
            db.run("set local lock_timeout='2s'")
            db.run("select pg_advisory_xact_lock(826609)")
            db.check(self.s)
            if self.s.role == "history-demo":
                need(
                    not db.one("select proof from provider_demo")
                    and db.one("select current_database() name")["name"]
                    in ("history_demo", "research_browser_demo"),
                    "Dedicated history workspace required",
                )
            now = db.one("select clock_timestamp() t")["t"]
            admit(self.p, now.timestamp(), self.cap.origin, path)
            yield db, now
            self.check(path)

    @contextmanager
    def lease(self, key, path):
        token = str(uuid4())
        with self.transaction(path) as (db, now):
            need(
                db.one(
                    """insert into provider_lease values(:k,:t,:e)
                on conflict(key) do update set token=:t,expires=:e
                where provider_lease.expires<=:n returning key""",
                    k=key,
                    t=token,
                    e=now + timedelta(seconds=90),
                    n=now,
                ),
                "Read already active",
            )
        try:
            yield Read(self, key, token, path)
        finally:
            with self.engine.begin() as c:
                DB(c).run("delete from provider_lease where token=:t", t=token)

    def read(self, path, identity, load, ttl=60):
        key = digest(
            [
                SCHEMA,
                CALENDAR,
                self.account,
                self.peer.identity if self.peer else None,
                self.op,
                self.cap.scope,
                self.cap.interval,
                self.cap.basis,
                path,
                identity,
                self.policy,
            ]
        )
        with self.lease(key, path) as read:
            with read.fenced(path) as (db, now):
                old = db.one(
                    "select * from provider_result where key=:k order by id desc limit 1", k=key
                )
                if (
                    old
                    and old["visible"]
                    and old["received"]
                    <= old["visible"]
                    <= now
                    < min(old["expires"], old["received"] + timedelta(seconds=ttl))
                ):
                    need(digest(old["body"]) == old["digest"], "Cache corruption")
                    return old["body"]
            try:
                result = clean(load(read))
                need(read.received and len(encode(result).encode()) <= LIMIT, "Result limit")
            except Exception as exc:
                # A physical 200 does not make a malformed logical result healthy.
                with read.fenced(path) as (db, now):
                    db.run(
                        """update provider_attempt set outcome='invalid'
                      where id=(select max(id) from provider_attempt where logical=:t)
                      and outcome='success'""",
                        t=read.token,
                    )
                if isinstance(exc, Denied):
                    raise
                raise Denied("Malformed provider data") from None
            with read.fenced(path) as (db, now):
                need(
                    db.one("select count(*) n from provider_result")["n"] < 512, "Archive workspace"
                )
                db.run(
                    """insert into provider_result(key,logical,operation,origin,schema_version,policy,body,digest,previous,received,expires)
                  values(:k,:t,:o,'loopback',:v,:p,cast(:b as jsonb),:d,:prev,:r,:e)""",
                    k=key,
                    t=read.token,
                    o=self.op,
                    v=SCHEMA,
                    p=self.policy,
                    b=encode(result),
                    d=digest(result),
                    prev=old.get("id"),
                    r=read.received,
                    e=read.received + timedelta(seconds=min(self.p.retain, ttl)),
                )
            with read.fenced(path) as (db, now):
                db.run(
                    "update provider_result set visible=greatest(received,:n) where logical=:t",
                    n=now,
                    t=read.token,
                )
            return result


class Read:
    def __init__(self, g, key, token, path):
        self.g, self.key, self.token, self.path = g, key, token, path
        self.received = None
        self.total = 0

    @contextmanager
    def fenced(self, path):
        with self.g.transaction(path) as (db, now):
            need(
                db.one(
                    "select key from provider_lease where key=:k and token=:t and expires>:n for update",
                    k=self.key,
                    t=self.token,
                    n=now,
                ),
                "Lease lost",
            )
            yield db, now
            need(
                db.one(
                    "select 1 from provider_lease where key=:k and token=:t and expires>clock_timestamp()",
                    k=self.key,
                    t=self.token,
                ),
                "Lease lost",
            )

    def reserve(self, path, query):
        # Recheck under the same lock after waiting outside the transaction.
        for _ in range(12):
            try:
                return self._slot(path, query)
            except Temporary as exc:
                time.sleep(exc.delay)
        raise Denied("Throttle busy")

    def _slot(self, path, query):
        g = self.g
        p = g.p
        with self.fenced(path) as (db, now):
            counts = db.one(
                """select max(at) last_at,count(*) filter(where at>:minute) recent,
             count(*) filter(where at>:minute and operation=:op) endpoint,
             count(*) filter(where at>=date_trunc('day',:n,'UTC')) today,
             coalesce(sum(cost) filter(where at>=date_trunc('day',:n,'UTC')),0) spent
             from provider_attempt where account=:a""",
                minute=now - timedelta(minutes=1),
                op=g.op,
                n=now,
                a=g.account,
            )
            need(not counts["last_at"] or counts["last_at"] <= now, "Clock rollback")
            need(
                counts["recent"] < min(30, p.minute)
                and counts["endpoint"] < p.endpoint
                and counts["today"] < min(300, p.day, p.remaining)
                and counts["spent"] + p.unit_cost <= p.budget,
                "Quota exhausted",
            )
            if g.cap.provider == "SEC" and counts["last_at"]:
                spacing = 0.5 - (now - counts["last_at"]).total_seconds()
                if spacing > 0:
                    raise Temporary(spacing)
            prior = db.all(
                "select * from provider_attempt where operation=:o order by id desc limit 3", o=g.op
            )
            if prior:
                need(
                    not db.one(
                        "select 1 from provider_attempt where operation=:o and retry>:n limit 1",
                        o=g.op,
                        n=now,
                    ),
                    "Cooldown",
                )
                last = prior[0]
                if (
                    last["outcome"] in ("uncertain", "dispatching")
                    and len(prior) == 3
                    and all(
                        x["outcome"] in ("temporary", "uncertain", "dispatching") for x in prior
                    )
                ):
                    need(last["at"] + timedelta(seconds=60) <= now, "Probe active")
            return db.one(
                """insert into provider_attempt(account,operation,logical,request,policy,origin,cost,at)
              values(:a,:o,:t,:r,:p,'loopback',:c,:n) returning id""",
                a=g.account,
                o=g.op,
                t=self.token,
                r=digest([self.key, path, query]),
                p=g.policy,
                c=p.unit_cost,
                n=now,
            )["id"]

    def finish(self, ident, outcome, delay=0):
        with self.fenced(self.path) as (db, now):
            previous = db.all(
                "select outcome from provider_attempt where operation=:o and id<:i order by id desc limit 2",
                o=self.g.op,
                i=ident,
            )
            if (
                outcome == "temporary"
                and len(previous) == 2
                and all(r["outcome"] in ("temporary", "uncertain", "dispatching") for r in previous)
            ):
                delay = max(60, delay)
            db.run(
                "update provider_attempt set outcome=:s,retry=:r where id=:i and logical=:t",
                i=ident,
                t=self.token,
                s=outcome,
                r=now + timedelta(seconds=delay) if delay else None,
            )
            return delay

    def get(self, path, query, parse):
        need(
            not any(k.lower() in ("key", "api_key", "token", "authorization") for k in query),
            "Invalid filters",
        )
        for attempt in range(3):
            ident = self.reserve(path, query)
            try:
                raw = self._http(ident, path, query)
                self.received = self.received or utc()
                self.total += len(raw)
                need(self.total <= 32 * 1024 * 1024, "Response limit")
                result = parse(decode(raw))
            except (Temporary, OSError) as exc:
                delay = max(
                    exc.delay if isinstance(exc, Temporary) else 0, uniform(0.1, 0.2) * 2**attempt
                )
                delay = self.finish(ident, "temporary", delay)
                if delay > 2 or attempt == 2:
                    raise Denied("Provider unavailable") from None
                time.sleep(delay)
            except Denied as exc:
                auth = str(exc) == "Access denied"
                self.finish(ident, "authentication" if auth else "invalid", 60 if auth else 0)
                raise
            except Exception:
                self.finish(ident, "invalid")
                raise Denied("Malformed provider data") from None
            else:
                self.finish(ident, "success")
                return result
        raise Denied("Provider unavailable")

    def claim(self, ident, path, query):
        # Consume once, before any network I/O. A crash still costs a slot.
        with self.fenced(path) as (db, now):
            need(
                not db.one(
                    "select 1 from provider_attempt where operation=:o and retry>:n limit 1",
                    o=self.g.op,
                    n=now,
                ),
                "Cooldown",
            )
            need(
                db.one(
                    """update provider_attempt set outcome='dispatching' where id=:i and logical=:t and request=:r and outcome='uncertain' returning id""",
                    i=ident,
                    t=self.token,
                    r=digest([self.key, path, query]),
                ),
                "Unreserved request",
            )

    def _http(self, ident, path, query):
        g = self.g
        self.claim(ident, path, query)
        # No ambient proxies, redirects, automatic decompression, or HTTP request logs.
        if g.bound_peer is not None:
            port = g.bound_peer.http.server_port
            need(type(port) is int and 0 < port < 65536, "Invalid peer")
            conn: HTTPConnection = HTTPConnection("127.0.0.1", port, timeout=4)
            credentials = Peer.credentials
        else:
            conn = HTTPSConnection(g.cap.origin.removeprefix("https://"), timeout=4)
            credentials = g.s.env
        headers = {"Accept-Encoding": "identity"}
        match g.cap.provider:
            case "SEC":
                headers["User-Agent"] = credentials["SEC_ID"]
            case "Tiingo":
                headers["Authorization"] = "Token " + credentials["TIINGO_TOKEN"]
            case "Alpaca":
                headers.update({k.replace("_", "-"): credentials[k] for k in g.cap.auth})
            case "FRED":
                query = dict(query, api_key=credentials["FRED_API_KEY"])
        timer = None
        try:
            g.check(path)
            start = time.monotonic()
            conn.set_debuglevel(0)
            conn.connect()
            sock = conn.sock

            def expire():
                try:
                    if sock:
                        sock.shutdown(SHUT_RDWR)
                except OSError:
                    pass

            timer = Timer(max(0, 12 - (time.monotonic() - start)), expire)
            timer.start()
            target = path + ("?" + urlencode(query) if query else "")
            with self.fenced(path) as (db, now):
                need(
                    not db.one(
                        "select 1 from provider_attempt where operation=:o and retry>:n limit 1",
                        o=g.op,
                        n=now,
                    ),
                    "Cooldown",
                )
            conn.request("GET", target, headers=headers)
            response = conn.getresponse()
            if response.status in (401, 403):
                raise Denied("Access denied")
            if response.status == 404:
                raise Denied("Unsupported instrument")
            if response.status == 429 or 500 <= response.status < 600:
                raise Temporary(wait_seconds(response.getheader("Retry-After", "0")))
            need(
                response.status == 200
                and response.getheader("Content-Encoding", "identity") == "identity",
                "Response denied",
            )
            limit = 32 * 1024 * 1024 if g.cap.provider == "SEC" else LIMIT
            need(response.length is None or response.length <= limit, "Response limit")
            buf = bytearray()
            while block := response.read1(65536):
                buf.extend(block)
                need(len(buf) <= limit and time.monotonic() - start < 12, "Response limit")
            need(not response.length and time.monotonic() - start < 12, "Truncated response")
            return bytes(buf)
        finally:
            if timer:
                timer.cancel()
            conn.close()
