"""One producer, independently polling consumer, and concurrent weekly review."""

from concurrent.futures import ThreadPoolExecutor
from math import ceil
from threading import Event
from time import monotonic, sleep

from ..core import iso
from ..paper.journal import require
from ..review import demo
from .delivery import dispatch
from .fixtures import OPEN, clock, exchange, frame, wire
from .journal import Collector, control, once, transaction
from .policy import SYMBOLS, Policy
from .reference import reference
from .verify import verify
from .wire import MIN, instant


def distribution(samples):
    ordered = sorted(samples)
    return (
        {
            key: round(1000 * ordered[ceil(len(samples) * q) - 1], 3)
            for key, q in (("p50", 0.5), ("p95", 0.95), ("p99", 0.99), ("max", 1))
        }
        if samples
        else {}
    )


def benchmark(engine, s, arg):
    require(arg in (None, "cadence"), "Choose accelerated default or cadence")
    with transaction(engine, s, False) as db:
        require(
            not control(db) and not db.one("select id from version limit 1"),
            "Benchmark requires empty disposable demo",
        )
    prices = [100] * 6 + [98, 100, 100, 100, 100, 100] * (1 if arg else 20)
    if arg:
        prices = prices[:7]
    tape = {iso(OPEN + i * MIN): str(x) for i, x in enumerate(prices)}
    expected = {
        f"{symbol}-{int((instant(key) + MIN).timestamp())}/1"
        for key, entry in reference(tape, {k: [200, 100, 0] for k in tape}).items()
        if entry[3] == "crossing"
        for symbol in SYMBOLS
    }
    # Each seventh close and every sixth thereafter is a fresh fall from 100.
    scheduled = {
        f"{symbol}-{int((OPEN + (i + 1) * MIN).timestamp())}/1"
        for i in range(6, len(prices), 6)
        for symbol in SYMBOLS
    }
    require(
        expected == scheduled and len(expected) == (10 if arg else 200), "Unexpected oracle count"
    )
    collector = Collector(engine, s)
    collector.connect(
        SYMBOLS,
        OPEN,
        exchange,
        initial=Policy(symbols=SYMBOLS, channel="capture", quiet=False, cooldown=0),
    )
    while once(engine, s):
        pass
    with transaction(engine, s, False) as db:
        offset = control(db)["projected"]
    finish = Event()
    decided: dict = {}
    accepted: dict = {}
    starts: dict = {}

    done: list[int] = []

    def consume():
        cursor = offset
        while not finish.wait(0.1):
            for _ in range(32):
                if not once(engine, s):
                    break
                cursor += 1
                decided[cursor] = monotonic()
            with transaction(engine, s) as db:
                ids = dispatch(db, "capture")
                projected = control(db)["projected"]
            handed = monotonic()
            for ident in ids:
                accepted[ident] = handed
            done.append(projected)

    begin = monotonic()
    frames = 0

    started_review = Event()

    def weekly():
        started_review.set()
        demo.demo(engine, s, "weekly")
        return monotonic()

    with ThreadPoolExecutor(2) as pool:
        worker = pool.submit(consume)
        try:
            for i, price in enumerate(prices):
                if arg and i == 6:
                    sleep(max(0, starts[offset + 6] + 60 - monotonic()))
                if i == 6:
                    review = pool.submit(weekly)
                    require(started_review.wait(5), "Report workload stalled")
                raw = frame(*(wire(i, price, x) for x in SYMBOLS))
                n, start = collector.receive(raw, clock(i))
                starts[n] = start
                frames += 1
                if i % 6 == 0 and i > 0:
                    collector.receive(raw, clock(i))
                    frames += 1
                while max(done, default=0) < frames + offset:
                    if worker.done():
                        worker.result()
                    require(monotonic() - start < 30, "Benchmark stalled")
                    sleep(0.002)
            elapsed = monotonic() - begin
        finally:
            finish.set()
        worker.result()
        review_end = review.result()
    with transaction(engine, s, False) as db:
        verify(db)
        rows = db.all("select * from stream_alert join stream_intent using(id)")
        attempts = db.one("select count(*) n from stream_attempt where status='attempted'")["n"]
        skew = db.one("select max(abs(extract(epoch from written-received))) n from stream_input")[
            "n"
        ]
    good = [r for r in rows if r["id"] in expected & accepted.keys() and r["status"] == "accepted"]
    totals = [accepted[r["id"]] - starts[r["seq"]] for r in good]
    missing = len(expected) - len(good)
    extras = len(accepted.keys() - expected)
    results = dict(
        symbols=10,
        minutes=len(tape),
        frames=frames,
        duplicates=(frames - len(prices)) * 10,
        seconds=round(elapsed, 3),
        fps=round(frames / elapsed, 2),
        expected=len(expected),
        attempted=attempts,
        accepted=len(accepted),
        unexpected=extras,
        missing=missing,
        failed=sum(r["status"] == "failed" for r in rows),
        suppressed=sum(r["status"] == "suppressed" for r in rows),
        timed_out=sum(t >= 5 for t in totals),
        under_deadline=sum(t < 5 for t in totals),
        simulated_vendor_ms=2000,
        max_receipt_to_write_ms=float(skew) * 1000,
        decision=distribution([decided[r["seq"]] - starts[r["seq"]] for r in good]),
        handoff=distribution([accepted[r["id"]] - decided[r["seq"]] for r in good]),
        total=distribution(totals),
        during_review=sum(starts[r["seq"]] < review_end for r in good),
        # Retain every measured frame for an independent weighted rank check.
        batches=[
            dict(seq=n, count=sum(r["seq"] == n for r in good), ms=round(t * 1000, 6))
            for n, t in sorted({r["seq"]: dt for r, dt in zip(good, totals, strict=True)}.items())
        ],
    )
    require(
        not missing
        and results["during_review"] > 0
        and not extras
        and attempts == len(good) == len(rows)
        and results["total"]["p95"] < 5000,
        f"Benchmark failed {results}",
    )
    return results
