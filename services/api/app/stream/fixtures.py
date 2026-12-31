"""Dated synthetic tape and protocol doubles."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from ..core import encode, iso
from ..paper.journal import require
from .delivery import drain
from .filings import poll
from .journal import Collector, control, transaction
from .policy import SYMBOLS, Policy
from .recovery import recover
from .wire import MIN

OPEN = datetime(2026, 8, 4, 13, 30, tzinfo=UTC)
TAPE = [100] * 6 + [98, 97.8, 99, 98, 97.9]


def exchange(request):
    match request.get("action"):
        case "subscribe":
            response = dict(
                T="subscription", bars=request["bars"], updatedBars=request["updatedBars"]
            )
        case "auth":
            response = dict(T="success", msg="authenticated")
        case _:
            response = dict(T="success", msg="connected")
    return encode([response]).encode()


def wire(i, close=100, symbol="FABX", kind="b", start=OPEN):
    return dict(
        T=kind,
        S=symbol,
        t=iso(start + i * MIN),
        o=100,
        h=max(100, close),
        l=min(100, close),
        c=close,
        v=1000,
    )


def frame(*items):
    return encode(items).encode()


def clock(i):
    return OPEN + (i + 1) * MIN + timedelta(seconds=2)


def snapshot(prices, symbol="FABX", feed="iex"):
    truth = {
        iso(OPEN + i * MIN): None if x is None else str(Decimal(str(x)))
        for i, x in enumerate(prices)
    }

    def fetch(request):
        second = bool(request["page_token"])
        split = len(prices) // 2
        indices = range(split, len(prices)) if second else range(split + 1)
        bars = [
            {k: v for k, v in wire(i, prices[i], symbol).items() if k not in ("S", "T")}
            for i in reversed(indices)
            if prices[i] is not None
        ]
        return 200, encode(
            dict(
                feed=feed,
                adjustment="raw",
                timeframe="1Min",
                asof="2026-08-04",
                bars={symbol: bars},
                confirmed_empty=[] if second else [k for k, v in truth.items() if v is None],
                next_page_token=None if second else "second",
            )
        ).encode()

    return fetch, truth


def demo(engine, s, step):
    step = step or "crossing"
    require(
        step
        in (
            "opening",
            "crossing",
            "correction",
            "continued",
            "close",
            "disconnected",
            "denied",
            "overflow",
            "recovered",
            "fresh",
            "shadow",
            "capture",
            "filing",
        ),
        "Unknown tape step",
    )
    collector = Collector(engine, s)

    def read():
        with transaction(engine, s, False) as db:
            return control(db)

    c = read()
    if not c:
        collector.connect(
            SYMBOLS[:5],
            OPEN,
            exchange,
            shadow=step == "shadow",
            initial=Policy(quiet=False, channel="capture")
            if step in ("capture", "shadow")
            else None,
        )
    else:
        require(step != "shadow" or c["mode"] == "shadow", "Use a fresh shadow database")
        require(step != "capture" or c["mode"] == "interactive", "Use a fresh capture database")
        collector.token = (c["run"], c["generation"])
        collector.symbols = c["symbols"]
    drain(engine, s)
    if step == "filing":
        for _ in range(32):
            if not poll(engine, s):
                break
        drain(engine, s)
        return

    def send(i, price=100):
        if read()["clock"] < clock(i):
            collector.receive(
                frame(wire(i, price), *(wire(i, 100, x) for x in collector.symbols[1:])), clock(i)
            )
            drain(engine, s)

    for i in range(6):
        send(i)
    if step == "opening":
        return
    if step == "close":
        require(
            read()["clock"] >= clock(6) and read()["clock"] <= clock(389),
            "Run crossing before the session audit",
        )
        # A separate primary fixture for a full-day run, including a missed late trade.
        for symbol in collector.symbols:
            if read()["state"]["series"][symbol].get("audited") != iso(OPEN + 389 * MIN):
                tape: list[float] = [100] * 390
                if symbol == "FABX":
                    tape[6] = 99.5
                recover(collector, symbol, clock(389), *snapshot(tape, symbol))
                drain(engine, s)
        return
    if step in ("disconnected", "denied", "overflow", "recovered", "fresh"):
        if read()["clock"] <= clock(5):
            collector.drop(clock(5) + timedelta(seconds=1))
            drain(engine, s)
        if step == "disconnected":
            return
        if not read()["connected"]:
            collector.connect(
                collector.symbols, clock(11), exchange, shadow=read()["mode"] == "shadow"
            )
            drain(engine, s)
        if step == "overflow":
            if read()["clock"] < clock(45):
                collector.receive(frame(*(wire(i) for i in range(12, 46))), clock(45))
                drain(engine, s)
            return
        high = max(12, (read()["clock"] - OPEN) // MIN - 1)
        if step == "denied":
            if read()["state"]["series"]["FABX"]["reason"] != "recent history denied":
                recover(collector, "FABX", clock(high), lambda _: (403, b""), {})
                drain(engine, s)
            return
        if read()["state"]["series"]["FABX"].get("gap"):
            recover(
                collector, "FABX", clock(high), *snapshot(TAPE + [100] * (high + 1 - len(TAPE)))
            )
            drain(engine, s)
        for symbol in collector.symbols[1:]:
            if read()["state"]["series"][symbol].get("gap"):
                recover(collector, symbol, clock(high), *snapshot([100] * (high + 1), symbol))
                drain(engine, s)
        if step == "fresh":
            for i in range(13, 27):
                send(i)
            send(27, 98)
        return
    if read()["clock"] < clock(6):
        send(6, 98)
        collector.receive(frame(wire(6, 98)), clock(6))
        drain(engine, s)
    if step == "continued":
        for i in range(7, len(TAPE)):
            send(i, TAPE[i])
    elif step == "correction":
        at = clock(6) + timedelta(seconds=28)
        if read()["clock"] < at:
            collector.receive(frame(wire(6, 99.5, kind="u")), at)
            drain(engine, s)
