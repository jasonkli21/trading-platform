"""Offline subset of the stock bars protocol. No sockets or credential parameters."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation

from ..core import EAST, digest, iso, market, session_open
from .policy import SYMBOLS

MIN = timedelta(minutes=1)
SOURCE = dict(
    schema=1,
    provider="Alpaca fixture",
    feed="iex",
    venue="IEX",
    basis="raw",
    duration="1Min",
    profile="Basic fixture · external allowance 0",
    published=None,
    sequence=None,
)


class Fault(ValueError):
    pass


def check(ok, reason="invalid frame"):
    if not ok:
        raise Fault(reason)


def unique(items):
    result = dict(items)
    check(len(result) == len(items))
    return result


def load(raw: bytes):
    check(isinstance(raw, bytes) and 0 < len(raw) <= 65536, "frame size")
    try:
        return json.loads(
            raw,
            parse_float=Decimal,
            object_pairs_hook=unique,
            parse_constant=lambda _: check(False),
        )
    except (ValueError, RecursionError, InvalidOperation):
        raise Fault("invalid JSON") from None


def batch(raw):
    rows = load(raw)
    check(
        isinstance(rows, list) and 0 < len(rows) <= 100 and all(isinstance(x, dict) for x in rows)
    )
    for item in rows:
        if item.get("T") == "error":
            code = item.get("code")
            raise Fault(
                {
                    402: "authentication denied",
                    405: "symbol limit",
                    406: "connection limit",
                    407: "slow client",
                    409: "feed denied",
                }.get(code, "protocol error")
                if type(code) is int
                else "protocol error"
            )
    return rows


def subscriptions(symbols):
    check(
        0 < len(symbols) <= 10
        and all(isinstance(x, str) for x in symbols)
        and len(set(symbols)) == len(symbols)
        and set(symbols) <= set(SYMBOLS),
        "unknown subscription",
    )


def handshake(symbols, exchange):
    subscriptions(symbols)
    protocol(symbols, exchange)


def protocol(symbols, exchange):
    for request, answer in [
        ({"path": "/v2/iex"}, [dict(T="success", msg="connected")]),
        (
            {"action": "auth", "key": "fixture", "secret": "fixture"},
            [dict(T="success", msg="authenticated")],
        ),
    ]:
        check(batch(exchange(request)) == answer, "authentication or connection failed")
    sub = dict(bars=symbols, updatedBars=symbols)
    ack = batch(exchange(dict(action="subscribe", **sub)))
    check(
        len(ack) == 1
        and ack[0].get("T") == "subscription"
        and all(ack[0].get(k) == v for k, v in sub.items())
        and not any(v for k, v in ack[0].items() if k not in ("T", *sub)),
        "subscription unconfirmed",
    )


def instant(value):
    try:
        t = datetime.fromisoformat(value)
        check(t.tzinfo is not None)
        return t.astimezone(UTC)
    except (TypeError, ValueError, OverflowError):
        raise Fault("invalid timestamp") from None


def bar(x, symbols, now):
    check(isinstance(x, dict) and set(x) <= set("TStohlcvn") | {"vw"} and set("TStohlcv") <= set(x))
    check(x["T"] in ("b", "u", "history") and x["S"] in symbols, "unexpected channel or symbol")
    start = instant(x["t"])
    check(2020 <= start.year <= 2035, "outside calendar")
    end = start + MIN
    day = start.astimezone(EAST).date()
    check(
        2020 <= day.year <= 2035
        and not start.second
        and not start.microsecond
        and market.is_session(day)
        and session_open(day) <= start
        and end <= market.close(day),
        "outside regular session",
    )
    check(end <= now and now.astimezone(EAST).date() == day, "incomplete or wrong session")
    for k in ("o", "h", "l", "c", "vw"):
        if k in x:
            check(
                type(x[k]) in (int, Decimal)
                and Decimal(x[k]).is_finite()
                and 0 < x[k] <= 10**9
                and int(Decimal(x[k]).as_tuple().exponent) >= -8,
                "invalid price",
            )
    check(x["l"] <= min(x["o"], x["c"]) <= max(x["o"], x["c"]) <= x["h"], "OHLC order")
    check(
        all(type(x[k]) is int and 0 < x[k] <= 10**12 for k in ("v", "n") if k in x),
        "invalid volume",
    )
    values = {
        k: str(Decimal(x[k]).normalize()) for k in ("o", "h", "l", "c", "v", "n", "vw") if k in x
    }
    symbol = x["S"]
    return dict(
        **SOURCE,
        symbol=symbol,
        instrument="synthetic/" + symbol,
        session=str(day),
        start=iso(start),
        end=iso(end),
        kind=x["T"],
        values=values,
        close=format(Decimal(x["c"]), "f"),
        locator=f"fixture://iex/{symbol}/{iso(start)}",
        digest=digest(values),
    )


def decode(raw, symbols, now):
    rows = batch(raw)
    check(all(x.get("T") in ("b", "u") for x in rows), "unexpected channel")
    return [bar(x, symbols, now) for x in rows]
