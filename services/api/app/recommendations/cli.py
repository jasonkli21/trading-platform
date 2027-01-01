"""Local synthetic drills only."""

import argparse
from decimal import Decimal as D

from ..analysts import service as notes
from ..core import DB, Settings, database
from ..paper import journal as j
from ..review import activity, history
from .analytics import Options
from .outcomes import outcome
from .service import detail, generate, verify


def counters(engine, s):
    with notes.session(engine, s) as db:
        return db.one("""select (select count(*) from provider_attempt) providers,
          (select count(*) from extraction_reservation) reservations,
          (select count(*) from analyst_attempt) attempts,
          (select count(*) from delivery) deliveries,
          (select count(*) from sandbox_event) sandbox_events""")


def require_resize(card):
    j.require(
        card["status"] == "resize" and D(card["events"][-1]["body"]["target_weight"]) == D(".12"),
        "Confirm a 12% CHIPS resize first",
    )


def sale(e, s, ident):
    with notes.session(e, s, True) as db:
        card = detail(db, ident, Options())["card"]
        require_resize(card)
        row = history.head(db, "book", "Practice")
        if row["body"]["entries"]:
            j.require(not row["body"]["result"]["gaps"], "Check existing activity")
            return
        for event, kind, reference, price in [
            ("F1", "fill", "", "98"),
            ("F2", "correct", "F1", "97"),
            ("F3", "correct", "F2", "98"),
        ]:
            line = f"1,Practice,Tape,A,{event},CHIPS,sell,{kind},2026-11-02T10:00:00-05:00,40,40,{price},USD,0,2026-11-02,{reference},incremental"
            text = ",".join(activity.Entry.model_fields) + "\n" + line
            draft = activity.stage(db, activity.preview(db, *activity.parse(text)))
            after = activity.commit(db, draft["name"], row["rev"])
            j.require(
                "Unmatched execution" in after["body"]["result"]["gaps"], "Premature attribution"
            )
            linked = activity.allocate(db, "Practice", "Tape/" + event, card["id"], after["rev"])
            row = activity.save_links(db, "Practice", after["rev"], linked)
            result = row["body"]["result"]
            if price == "97":
                j.require(
                    result["gaps"] and not result["comparisons"],
                    "Mismatch must suppress attribution",
                )
            else:
                j.require(not result["gaps"], "Incomplete attribution")
    history.confirm(e)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "verify",
            "generate",
            "partial",
            "require-resize",
            "match",
            "open",
            "correct",
            "expired",
            "outcomes",
        ],
    )
    a = parser.parse_args().action
    s = Settings.load("verify" if a == "verify" else "api")
    j.require(s.mode in ("test", "demo") and not s.hosted, "Local only")
    e = database(s)
    if a == "verify":
        with e.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            db.check(s)
            print("Verified explanations", verify(db, s))
        return
    if a == "require-resize":
        with notes.session(e, s) as db:
            ident = j.found(db.one("select id from recommendation order by id desc limit 1"))["id"]
            require_resize(detail(db, ident, Options())["card"])
        return
    before = counters(e, s)
    ident = generate(e, s, 1 if a == "partial" else 2)
    if a == "match":
        sale(e, s, ident)
    with notes.session(e, s) as db:
        d = detail(db, ident, Options())
        cases = d["analysis"]["cases"]
        status = d["card"]["status"]
        print(
            "Explanation", ident, d["card"]["id"], status, "coverage", cases[0]["ideal"]["coverage"]
        )
        if a in ("open", "correct", "expired", "outcomes"):
            j.require(
                d["context"]
                and status
                == {
                    "open": "action",
                    "correct": "hold",
                    "expired": "expired",
                    "outcomes": "resize",
                }[a],
                "Unexpected ending",
            )
            if a == "open":
                j.require(d["token"], "Not reviewable")
            x = cases[0]["ideal"]
            j.require(
                D(x["sectors"]["chips"]) == 14000
                and D(x["totals"]["meridian"]) == 7200
                and D(x["countries"]["US"]) == 31500,
                "Exposure mismatch",
            )
            print("Semiconductors USD", *[item["funded"]["sectors"]["chips"] for item in cases])
            if a == "outcomes":
                result = outcome(e, db, ident)["books"][-1]
                j.require(
                    result["matched"]
                    and D(result["terms"]["unchanged"]["total"]) == 0
                    and D(result["result"]["equity"]) == 49800,
                    "Activity mismatch",
                )
                print("Observed $49,800", result["terms"])
    j.require(before == counters(e, s), "Unexpected usage")
    print("Retained fixture counters", before, "incremental records 0")


if __name__ == "__main__":
    main()
