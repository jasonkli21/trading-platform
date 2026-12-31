import time

from ..core import encode
from ..paper.journal import Conflict, require
from .delivery import drain
from .filings import poll
from .fixtures import demo
from .journal import control, coverage, isolated, transaction
from .verify import verify


def run(engine, s, arg):
    try:
        isolated(s)
        require(s.mode == "demo", "Isolated demo only")
        if s.role == "stream-benchmark":
            from .benchmark import benchmark

            print(encode(benchmark(engine, s, arg)))
            return
        if s.role == "stream-worker":
            while True:
                poll(engine, s)
                drain(engine, s)
                time.sleep(0.1)
        if s.role == "stream-demo":
            demo(engine, s, arg)
        with transaction(engine, s, False) as db:
            c = control(db)
            require(c, "Start stream-demo first")
            print("Verified receipts", verify(db))
            print(
                encode(
                    dict(
                        mode=c["mode"],
                        connected=c["connected"],
                        clock=c["clock"],
                        alerts=db.all("select id,status,reason from stream_intent order by id"),
                        coverage={k: v["reason"] or v["status"] for k, v in coverage(c).items()},
                    )
                )
            )
    except Conflict as exc:
        raise SystemExit(exc.message) from None
