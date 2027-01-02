import argparse
import os
import time

from .core import DB, ROOT, Settings, clock, database, encode
from .delivery import mailer
from .demo import STAGES, seed
from .integrations.policy import Denied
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
            "stream-demo",
            "stream-worker",
            "stream-verify",
            "stream-benchmark",
            "paper-demo",
            "investigation-demo",
            "investigation-tick",
            "investigation-verify",
            "sandbox-demo",
            "paper-tick",
            "paper-worker",
            "paper-verify",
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
    if action.startswith("stream-"):
        from .stream.cli import run

        return run(engine, s, args.arg)
    now = clock(engine, s)
    storage = store(s)
    if action.startswith("investigation-") or action == "sandbox-demo":
        from .paper.journal import Conflict
        from .review import demo, sandbox
        from .review import jobs as review_jobs

        if s.mode != "demo" or s.hosted:
            raise SystemExit("Requires isolated demo mode")
        try:
            if action == "investigation-demo":
                demo.demo(engine, s, args.arg)
            elif action == "sandbox-demo":
                sandbox.run(engine, sandbox.RUNNER, args.arg == "confirm", sandbox.Exchange())
            elif action == "investigation-tick":
                review_jobs.tick(engine, s.env.get("REPORTS") != "off")
            if action == "investigation-verify":
                from .paper.jobs import verify_all

                print("Verified paper runs", verify_all(engine, storage))
            with engine.connect() as c:
                db = DB(c)
                db.run("set transaction isolation level repeatable read,read only")
                count = review_jobs.verify(db)
                if not count and action == "investigation-verify":
                    raise SystemExit("No review history")
                print("Verified review streams", count)
                print(encode(sandbox.reconcile(sandbox.history(db, sandbox.SESSION))))
        except Conflict as exc:
            raise SystemExit(exc.message) from None
    elif action.startswith("paper-"):
        from .paper import jobs, journal
        from .paper.demo import seed as seed_paper

        if s.mode != "demo" or s.hosted:
            raise SystemExit("Paper commands require isolated local demo mode")
        try:
            if action == "paper-verify":
                print("Verified paper runs", jobs.verify_all(engine, storage))
                return
            if s.env.get("PAPER") == "off":
                raise SystemExit("Paper work paused")
            if action == "paper-demo":
                seed_paper(engine, storage, args.arg)
            while True:
                jobs.sweep(engine)
                for _ in range(20):
                    if not jobs.once(engine, storage):
                        break
                if action != "paper-worker":
                    break
                time.sleep(5)
        except journal.Conflict as exc:
            raise SystemExit(exc.message) from None
    elif action == "reset-demo":
        if s.mode != "demo" or args.arg != "confirm":
            raise SystemExit("Requires demo mode and confirm")
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            db.check(s)
            db.run(
                "truncate analyst_job,history_bridge,history_snapshot,history_chunk,provider_demo,provider_result,provider_attempt,provider_lease,provider_file,stream_control,stream_policy,stream_quota,review_visibility,sandbox_event,extraction_reservation,paper_visibility,draft,availability,entity,version,command,poll,incident,work,scheduled,delivery,inbox,throttle cascade"
            )
            db.run(
                "update workspace set review_time=null,paper_time=null,simulated=null,heartbeat=null,duplicates=0"
            )
            if db.one("select to_regclass('strategy_scope') t")["t"]:
                db.run("update strategy_scope set owner=gen_random_uuid()")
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
        papers = streams = histories = 0
        if not args.arg and s.mode in {"demo", "test"}:
            from .paper import jobs, journal

            try:
                papers = jobs.verify_all(engine, storage)
            except journal.Conflict as exc:
                raise SystemExit(exc.message) from None
            print("Verified paper runs", papers)
            from .review import jobs as review_jobs

            with engine.connect() as c:
                db = DB(c)
                db.run("set transaction isolation level repeatable read,read only")
                if (
                    action == "verify"
                    and db.one("select to_regclass('history_chunk') present")["present"]
                    and (
                        db.one("select name from history_chunk")
                        or db.one("select id from history_snapshot")
                    )
                ):
                    from .history.snapshots import verify as verify_history

                    histories = verify_history(db, s)["snapshots"]
                    print("Verified history snapshots", histories)
                    if db.one("select to_regclass('study') present")["present"]:
                        from .strategies.service import verify as verify_studies

                        print("Verified studies", verify_studies(db, s))
                if (
                    action == "verify"
                    and db.one("select to_regclass('analyst_job') present")["present"]
                    and db.one("select id from analyst_job")
                ):
                    from .analysts.cli import verify as verify_analysts

                    print("Verified analyst notes", verify_analysts(db, s, True))
                print("Verified review streams", review_jobs.verify(db))
                if action == "verify":
                    from .recommendations.service import verify as verify_recommendations

                    print("Verified recommendations", verify_recommendations(db, s))
                from .stream.verify import verify as verify_stream

                if db.one("select to_regclass('stream_control') present")["present"]:
                    streams = verify_stream(db)
                    print("Verified stream receipts", streams)
                if (
                    action == "verify"
                    and db.one("select to_regclass('provider_demo') present")["present"]
                ):
                    retained = db.one("select proof from provider_demo")
                    if retained:
                        from .integrations.cli import audit
                        from .integrations.policy import Denied

                        try:
                            proof, summary = audit(db, s)
                        except Denied as exc:
                            raise SystemExit(str(exc)) from None
                        if proof != retained["proof"]:
                            raise SystemExit("Provider proof mismatch")
                        print("Verified provider attempts", summary["attempts"])
        if not reports and not papers and not streams and not histories:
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
            referenced = {
                r["digest"]
                for r in db.all(
                    "select digest from evidence union select digest from dataset union select digest from paper_result union select source from history_chunk union select id from history_snapshot union select result from study"
                )
            }
        print(
            "Quarantined objects",
            quarantine_orphans(s.objects, referenced, time.time() - 7 * 86400),
        )
    elif action == "retry":
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            if not db.run(
                """update work set state='ready',attempts=0,due=case when kind in ('paper','weekly','screen','investigate') then clock_timestamp() else :at end,reason=null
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
            if s.mode == "demo" and not s.hosted:
                from .review import jobs as review_jobs

                review_jobs.tick(engine, s.env.get("REPORTS") != "off")
            if action == "tick":
                break
            time.sleep(10)


if __name__ == "__main__":
    try:
        main()
    except Denied as exc:
        raise SystemExit(str(exc)) from None
