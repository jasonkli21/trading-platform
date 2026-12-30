import argparse
import os
import time

from .core import DB, ROOT, Settings, clock, database, encode
from .delivery import mailer
from .demo import STAGES, seed
from .providers import Fault, Live
from .reporting import replay
from .research import validate
from .storage import quarantine_orphans, store, verify
from .worker import Worker, unhealthy, watchdog


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "seed",
            "reset-demo",
            "replay",
            "worker",
            "tick",
            "watchdog",
            "smoke",
            "schema",
            "retry",
            "verify",
            "quarantine",
        ],
    )
    parser.add_argument("arg", nargs="?")
    args = parser.parse_args()
    action = args.action
    if action == "schema":
        from .http import create_app

        (ROOT / "apps/web/openapi.json").write_text(encode(create_app(Settings.load()).openapi()))
        return
    role = "worker" if action in {"worker", "tick"} else action
    s = Settings.load(role)
    engine = database(s)
    now = clock(engine, s)
    storage = store(s)
    if action == "reset-demo":
        if s.mode != "demo" or args.arg != "confirm":
            raise SystemExit("Requires demo mode and confirm")
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            db.check(s)
            db.run(
                "truncate availability,entity,version,command,poll,incident,work,scheduled,delivery,inbox,throttle cascade"
            )
            db.run("update workspace set simulated=null,heartbeat=null,duplicates=0")
    elif action == "seed":
        stage = args.arg or "corrected"
        if stage not in STAGES:
            raise SystemExit("Choose " + " ".join(STAGES))
        seed(engine, s, stage)
        print("Demo clock", now())
    elif action in ("replay", "verify"):
        if s.hosted:
            raise SystemExit("Restore locally for offline verification")
        with engine.begin() as c:
            db = DB(c)
            db.run("set transaction read only")
            reports = db.all("select * from report order by cutoff")
            objects = db.all("select id,digest,generation from evidence")
        if action == "verify":
            for o in objects:
                try:
                    verify(storage, o["digest"], o["generation"])
                except Exception as exc:
                    raise SystemExit(
                        f"Unavailable evidence {o['id']} ({type(exc).__name__})"
                    ) from None
            print("Verified objects", len(objects))
        if args.arg:
            reports = [r for r in reports if str(r["id"]) == args.arg]
        if not reports:
            raise SystemExit("No matching reports")
        for r in reports:
            try:
                result = replay(r, storage)
            except ValueError as exc:
                raise SystemExit(f"Replay blocked for {r['id']} · {exc}") from None
            print(r["id"], result["status"], r["digest"])
    elif action == "quarantine":
        if args.arg != "offline" or s.hosted:
            raise SystemExit("Stop workers and specify offline")
        with engine.connect() as c:
            db = DB(c)
            if db.one("select key from work where state='leased'"):
                raise SystemExit("Outstanding work leases")
            referenced = {r["digest"] for r in db.all("select digest from evidence")}
        print(
            "Quarantined objects",
            quarantine_orphans(s.objects, referenced, time.time() - 7 * 86400),
        )
    elif action == "retry":
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            if not db.run(
                """update work set state='ready',attempts=0,due=:at,reason=null
              where key=:k and state='failed' and kind<>'mail'""",
                k=args.arg,
                at=now(),
            ).rowcount:
                raise SystemExit("Only failed non-mail work can be retried")
    elif action == "watchdog":
        with engine.begin() as c:
            metrics = watchdog(DB(c), now())
        print(encode(metrics))
        if unhealthy(metrics):
            raise SystemExit(1)
    elif action == "smoke":
        src = {"sec": "sec:0000320193", "etf": "etf:SPY"}.get(args.arg)
        if not src:
            raise SystemExit("Specify sec or etf")
        if s.mode != "connected":
            raise SystemExit("Connected only")
        if args.arg == "sec":
            import re

            if not re.fullmatch(r"[ -~]+ [^\s@]+@[^\s@]+\.[a-zA-Z]+", s.env.get("SEC_ID", "")):
                raise SystemExit("Missing SEC_ID")
        elif not s.env.get("TIINGO_TOKEN"):
            raise SystemExit("Missing TIINGO_TOKEN")
        from dataclasses import replace

        client = Live(engine, replace(s, role="poll"))
        try:
            rows = client.fetch("poll", src, now(), {})
            if args.arg == "sec":
                items = client.fetch("facts", src, now(), {"notices": rows})
                if (
                    not rows
                    or not items
                    or items[0]["accession"] != rows[0]["accession"]
                    or not any(not validate(items[0], b) for b in items[1:])
                ):
                    raise Fault("No eligible comparison")
            else:
                from .core import expected, previous_session

                day = expected(now())
                if not {str(day), str(previous_session(day))} <= {i["period"] for i in rows}:
                    raise Fault("Missing expected daily pair")
        except Exception as e:
            raise SystemExit(str(e) if isinstance(e, Fault) else type(e).__name__) from None
        print("Read-only check passed", args.arg)
    else:
        worker = Worker(
            engine,
            now,
            storage,
            Live(engine, s) if s.mode == "connected" else None,
            mailer(s),
            os.getenv("REPORTS") != "off",
        )
        while True:
            worker.tick()
            if action == "tick":
                break
            time.sleep(10)


if __name__ == "__main__":
    main()
