import argparse
from uuid import uuid4

from ..core import Settings, database, digest, encode
from ..integrations.policy import Denied, need
from . import historical
from . import service as svc


def verify(db, s, studies_verified=False):
    db = svc.AnalystDB(db.c, s)
    svc.guard(db, s)
    need(
        db.one("show transaction_read_only")["transaction_read_only"] == "on", "Read-only required"
    )
    results = []
    for j in db.all("select id,revision,state from analyst_job order by id"):
        if j["state"] == "published":
            b = (
                svc.replay(db, j["id"])
                if j["revision"]
                else historical.read(db, s, j["id"], not studies_verified)
            )
            results.append(digest(b))
    for a in db.all("select key,job from analyst_attempt"):
        job = svc.job(db, a["job"])
        attempt = svc.audit(db, svc.packet(db, job["revision"]), job["mode"] == "reject")
        need(
            attempt and attempt["key"] == a["key"] and attempt["job"] == a["job"],
            "Attempt changed",
        )
    return results


def counters(engine, s):
    with svc.session(engine, s) as db:
        return db.one("""select (select count(*) from provider_attempt) providers,
          (select count(*) from extraction_reservation) reservations,
          (select count(*) from analyst_attempt) attempts,0 external,0 charges""")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["demo", "tick", "verify", "eval"])
    parser.add_argument("--recorded", action="store_true")
    args = parser.parse_args()
    s = Settings.load("verify" if args.action == "verify" else "api")
    if args.action == "eval":
        from .evaluation import evaluate

        need(s.mode in ("demo", "test") and not s.hosted, "Local only")
        print(encode(evaluate()))
        return
    e = database(s)
    before = counters(e, s)
    if args.action == "demo":
        with svc.session(e, s) as db:
            use_history = bool(db.one("select id from study"))
        if use_history:
            print("Published study companion", historical.publish(e, s))
        else:

            def publish(rev, mode):
                with svc.session(e, s) as db:
                    token = svc.preview(db, rev)
                i = svc.run(e, s, svc.command(e, s, uuid4().hex, token, rev, mode))
                with svc.session(e, s) as db:
                    b = svc.replay(db, i)
                    print(i, b["cards"][0]["text"], b["decision"])

            publish(1, "off")
            svc.tick(e, s)
            need(before == counters(e, s), "Unexpected deterministic usage")
            if args.recorded:
                for mode in ("recorded", "recorded", "reject"):
                    publish(2, mode)
    elif args.action == "tick":
        print("Published", svc.tick(e, s))
    else:
        with svc.session(e, s) as db:
            print("Verified", verify(db, s))
    after = counters(e, s)
    print(encode(dict(before=before, after=after)))
    need(
        before["providers"] == after["providers"]
        and (args.recorded or args.action == "tick" or before == after),
        "Unexpected usage",
    )


if __name__ == "__main__":
    try:
        main()
    except Denied as exc:
        raise SystemExit(str(exc)) from None
