"""Read-only IEX adapters. Keep request metadata separate from vendor evidence."""

import logging
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal

from websockets.sync.client import connect

from ..core import EAST, encode, iso, market, session_open, utc
from ..paper.inputs import sessions
from ..stream import wire
from ..stream.journal import control, disconnect, transaction
from .gateway import Gateway
from .peer import Peer
from .policy import Denied, need

PATH = "/v2/stocks/bars"
WS = "/v2/iex"


def symbols_ok(names):
    need(
        0 < len(names) <= 10
        and len(set(names)) == len(names)
        and all(re.fullmatch("[A-Z][A-Z0-9.-]{0,9}", x) for x in names),
        "Unsupported instrument",
    )


@dataclass(frozen=True)
class Bars:
    symbols: tuple[str, ...]
    start: datetime
    end: datetime
    asof: date
    timeframe: Literal["1Min", "1Day"] = "1Min"

    def query(self):
        symbols_ok(self.symbols)
        need(
            self.start.tzinfo
            and self.end.tzinfo
            and self.start <= self.end
            and self.timeframe in ("1Min", "1Day"),
            "Invalid range",
        )
        need(
            self.end - self.start <= timedelta(days=31 if self.timeframe == "1Day" else 1),
            "Range limit",
        )
        return dict(
            symbols=",".join(self.symbols),
            start=iso(self.start),
            end=iso(self.end),
            asof=str(self.asof),
            adjustment="raw",
            feed="iex",
            timeframe=self.timeframe,
            limit=1000,
            sort="asc",
        )

    def expected(self):
        for day in sessions(self.start.astimezone(EAST).date(), self.end.astimezone(EAST).date()):
            if self.timeframe == "1Day":
                t = datetime.combine(day, datetime.min.time(), EAST)
                if self.start <= t <= self.end:
                    yield iso(t)
            else:
                t = session_open(day)
                while t < market.close(day):
                    if self.start <= t <= self.end:
                        yield iso(t)
                    t += wire.MIN


def normalize(x, symbol, req, now):
    need(isinstance(x, dict) and not {"S", "T"} & x.keys())
    t = wire.instant(x["t"])
    day = t.astimezone(EAST).date()
    need(req.start <= t <= req.end, "Outside requested range")
    # Validate OHLCV with the same rules as M4 without borrowing its fixture labels.
    if req.timeframe == "1Day":
        need(
            t == datetime.combine(day, datetime.min.time(), EAST) and market.close(day) <= now,
            "Unclosed day",
        )
        test = dict(x, t=iso(session_open(day)))
    else:
        need(t + wire.MIN <= now, "Unclosed minute")
        test = x
    row = wire.bar(dict(test, T="history", S=symbol), req.symbols, market.close(day))
    return dict(
        symbol=symbol, start=iso(t), values=row["values"], close=row["close"], digest=row["digest"]
    )


class History:
    def __init__(self, engine, s, peer=None):
        self.g = Gateway(engine, s, "bars", peer=peer)

    def fetch(self, req: Bars, now, collector=None):
        query = req.query()

        def load(read):
            rows: dict = {}
            seen: set = set()
            cursor: dict = {}

            def parse(page):
                need(
                    isinstance(page, dict)
                    and "confirmed_empty" not in page
                    and all(page.get(k, v) == v for k, v in query.items()),
                    "Contradictory metadata",
                )
                need(isinstance(page["bars"], dict) and "next_page_token" in page)
                for name, items in page["bars"].items():
                    need(name in req.symbols and isinstance(items, list), "Unexpected symbol")
                    for item in items:
                        row = normalize(item, name, req, now)
                        key = (name, row["start"])
                        need(key not in rows or rows[key] == row, "Conflicting overlap")
                        rows[key] = row
                token = page["next_page_token"]
                need(
                    token is None
                    or isinstance(token, str)
                    and 0 < len(token) <= 256
                    and token not in seen,
                    "Pagination loop",
                )
                return token

            for _ in range(16):
                if collector:
                    with transaction(collector.engine, collector.s, False) as db:
                        collector.current(db)
                token = read.get(PATH, query | cursor, parse)
                if token is None:
                    expected = {(name, t) for name in req.symbols for t in req.expected()}
                    need(expected and rows.keys() == expected, "Incomplete coverage")
                    return dict(
                        request=query,
                        rows=[rows[k] for k in sorted(rows)],
                        coverage="complete regular bars",
                        revisions="unknown",
                    )
                seen.add(token)
                cursor = dict(page_token=token)
            raise Denied("Page limit")

        return self.g.read(PATH, [query, now], load, ttl=0 if collector else 60)

    def repair(self, collector, symbol, at):
        day = at.astimezone(EAST).date()
        end = min(at.replace(second=0, microsecond=0), market.close(day)) - wire.MIN
        try:
            result = self.fetch(Bars((symbol,), session_open(day), end, day), at, collector)
        except Denied as exc:
            raise wire.Fault(
                "recent history denied"
                if str(exc) in ("Access denied", "Cooldown")
                else "history unavailable"
            ) from None
        return [
            dict(row, kind="history", origin="loopback", request=result["request"])
            for row in result["rows"]
        ], iso(end)


class Subscription:
    def __init__(self, engine, s, peer=None):
        self.g = Gateway(engine, s, "stream", peer=peer)

    @contextmanager
    def open(self, symbols, collector=None, at=None, initial=None):
        symbols = list(symbols)
        symbols_ok(symbols)
        g = self.g
        with g.lease(g.account + "/iex", WS) as read:
            ident = read.reserve(WS, dict(symbols=sorted(symbols)))
            sock = None
            try:
                address = g.cap.origin + WS
                if g.bound_peer is not None:
                    port = g.bound_peer.port
                    need(type(port) is int and 0 < port < 65536, "Invalid peer")
                    address = f"ws://127.0.0.1:{port}" + WS
                started = time.monotonic()
                read.claim(ident, WS, dict(symbols=sorted(symbols)))
                sock = connect(
                    address,
                    proxy=None,
                    compression=None,
                    max_size=65536,
                    max_queue=16,
                    open_timeout=4,
                    close_timeout=1,
                    ping_interval=10,
                    ping_timeout=4,
                    logger=logging.Logger("private", logging.CRITICAL + 1),
                )

                def exchange(request):
                    with read.fenced(WS):
                        pass
                    if request.get("action") == "auth":
                        need(time.monotonic() - started < 8, "Authentication timeout")
                        keys = Peer.credentials if g.bound_peer is not None else g.s.env
                        request = dict(
                            action="auth",
                            key=keys["APCA_API_KEY_ID"],
                            secret=keys["APCA_API_SECRET_KEY"],
                        )
                    try:
                        if "action" in request:
                            sock.send(encode(request))
                        raw = sock.recv(timeout=3, decode=False)
                        with read.fenced(WS):
                            pass
                        return raw
                    except Exception:
                        raise ConnectionError("Handshake failed") from None

                if collector:
                    need(g.peer is not None, "Fixture only")
                    collector.connect(symbols, at, exchange, initial=initial)
                else:
                    wire.protocol(symbols, exchange)
            except Exception as exc:
                if sock:
                    sock.close()
                reason = str(exc) if isinstance(exc, wire.Fault) else "Connection failed"
                read.finish(
                    ident,
                    "authentication" if "auth" in reason else "temporary",
                    60 if "auth" in reason else 1,
                )
                raise Denied(reason) from None
            generation = collector.token if collector else None
            try:
                read.finish(ident, "success")

                def receive(now):
                    try:
                        raw = sock.recv(timeout=4, decode=False)
                        if callable(now):
                            now = now()
                        with read.fenced(WS):
                            pass
                        if collector:
                            return collector.receive(raw, now)
                        return [
                            dict(
                                symbol=r["symbol"],
                                start=r["start"],
                                kind=r["kind"],
                                values=r["values"],
                            )
                            for r in wire.decode(raw, symbols, now)
                        ]
                    except Exception as exc:
                        if collector and not isinstance(exc, wire.Fault):
                            collector.drop(now)
                        raise Denied(
                            str(exc) if isinstance(exc, wire.Fault) else "Disconnected"
                        ) from None

                yield receive
            finally:
                sock.close()
                if collector:
                    # An early exit must not leave the journal advertising a
                    # closed connection or disconnect a replacement generation.
                    with transaction(collector.engine, collector.s) as db:
                        state = control(db)
                        if (
                            state
                            and state["connected"]
                            and generation == (state["run"], state["generation"])
                        ):
                            disconnect(db, state, "disconnected", state["clock"], utc())

    def consume(self, symbols, now, accept, limit=128):
        """Bounded standalone subscription. A gap always requires a separate audit."""
        from random import uniform

        need(1 <= limit <= 128, "Message limit")
        for attempt in range(3):
            try:
                with self.open(symbols) as receive:
                    for _ in range(limit):
                        accept(receive(now), attempt)
                    return
            except Denied as exc:
                if str(exc) not in ("Disconnected", "Connection failed") or attempt == 2:
                    raise
                time.sleep(uniform(1, 1.2) * 2**attempt)
