import argparse
from datetime import date, datetime, timedelta

from ..core import DB, Settings, database, encode
from ..integrations.policy import Denied, history_scope, need
from ..paper import jobs, journal
from ..storage import store
from .corpus import END, START, TRIPLE, files, plan
from .intake import capture, describe, guard, load, progress, provider_checks, sync
from .reader import Decision, calculate
from .snapshots import bridge, freeze, verify


def selfcheck():
    from decimal import Decimal

    from .metrics import drawdown

    need(
        drawdown(list(map(Decimal, [100, 120, 90, 120])))[:2] == (Decimal("-.25"), 3),
        "Drawdown self-check",
    )


def demo(engine, s):
    capture(engine, s)
    print(encode(sync(engine, s)))
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        data = load(db, s, audit=True)
    print(encode(provider_checks([r for r in data[1] if r["chunk"] == "capture"])))
    for at in ["08-04T23:00", "08-05T14:57", "08-05T15:00", "08-06T15:00"]:
        q = Decision(
            day=date(2025, 8, 4),
            cutoff=datetime.fromisoformat("2025-" + at + "Z"),
            instrument="NOVA",
        )
        r = calculate(data, q)["members"][0]
        print(at, r["values"].get("yoy"), r["reasons"])
    for cutoff in ["2025-12-31T23:00Z", "2026-01-02T15:00Z"]:
        q = Decision(day=END, cutoff=datetime.fromisoformat(cutoff))
        result = freeze(engine, s, q)
        print(cutoff, calculate(data, q)["members"][4]["gaps"], encode(result))
    ident = result["id"]
    preview = bridge(engine, s, ident)
    print(encode(preview))
    print(encode(bridge(engine, s, ident, preview["preview"])))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["demo", "sync", "verify", "preview", "confirm"])
    p.add_argument("--snapshot")
    p.add_argument("--token")
    p.add_argument("--plan", choices=["daily", "bars-day", "bars-minute", "observations", "file"])
    p.add_argument("--start", type=date.fromisoformat, default=START)
    p.add_argument("--end", type=date.fromisoformat, default=END)
    p.add_argument("--assets", default=",".join(TRIPLE))
    p.add_argument("--through")
    p.add_argument("--tick", action="store_true")
    p.add_argument("--repair", choices=["corrections", "repair"])
    p.add_argument("--preview", action="store_true")
    a = p.parse_args()
    s = Settings.load("history-demo")
    need(history_scope(s) and not s.hosted, "Dedicated history_demo required")
    engine = database(s)
    with engine.connect() as c:
        guard(DB(c), s)
    if a.action == "demo":
        demo(engine, s)
    elif a.action == "verify":
        with engine.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            print(encode(verify(db, s)))
        print("Verified paper runs", jobs.verify_all(engine, store(s)))
    elif a.action == "sync":
        if a.plan:
            print(encode(list(plan(a.start, a.end, a.plan, a.assets.split(",")))))
        else:
            need(
                START <= a.start <= a.end <= END and a.assets == ",".join(TRIPLE),
                "Run consumes whole universe files",
            )
            with engine.connect() as conn:
                status = progress(DB(conn))
            start = a.start
            last = status["through"]["visible"]
            if a.tick and last:
                start = max(start, date.fromisoformat(last) - timedelta(days=7))
            inventory = dict(files())
            need(not a.through or a.through in inventory, "Unknown stage")
            batches = []
            for name, rows in inventory.items():
                if a.repair:
                    include = name == a.repair
                elif name == "reference":
                    include = True
                elif name[0].isdigit():
                    include = rows[0]["day"] <= str(a.end) and rows[-1]["day"] >= str(start)
                else:
                    include = any(str(start) <= r["day"] <= str(a.end) for r in rows)
                if include:
                    batches.append((name, rows))
                if name == a.through:
                    break
            if a.preview:
                print(
                    encode(
                        dict(
                            plan={name: describe(rows) for name, rows in batches},
                            calls=0,
                            progress=status,
                        )
                    )
                )
            else:
                print(encode(sync(engine, s, batches)))
    else:
        need(
            a.snapshot and (a.action == "preview" or a.token),
            "Specify snapshot and confirmation token",
        )
        print(encode(bridge(engine, s, a.snapshot, a.token if a.action == "confirm" else None)))


if __name__ == "__main__":
    try:
        main()
    except Denied as exc:
        raise SystemExit(str(exc)) from None
    except journal.Conflict as exc:
        raise SystemExit(exc.message) from None
