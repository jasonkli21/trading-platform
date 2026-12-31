"""Local-only commands. No probe flag or URL arguments."""

import argparse
from datetime import date
from pathlib import Path

from sqlalchemy import make_url

from ..core import DB, Settings, database, digest, encode
from ..paper.journal import Conflict
from ..reporting import replay
from ..storage import store, verify
from ..stream.verify import verify as stream_verify
from . import files, fred, story, tape
from .peer import Peer
from .policy import REGISTRY, Denied, Profile, need, profile
from .status import doctor


def selfcheck():
    from .alpaca import Bars, Subscription
    from .disclosures import Disclosures

    manifest, formats = files.examples()
    need(
        len(
            {digest(files.normalize(manifest, data, k).model_dump()) for k, data in formats.items()}
        )
        == 1
    )
    need(all((Bars, Subscription, Disclosures, fred.observations)) and len(REGISTRY) == 7)
    print("Offline readers and clients ready")


def audit(db, s):
    rows = db.all("select * from provider_result order by id")
    attempts = db.all("select * from provider_attempt order by id")
    inputs = db.all("select * from provider_file order by format")
    need(
        {a["operation"] for a in attempts} == set(REGISTRY) - {"files"}
        and all(
            a["origin"] == "loopback" and not a["cost"] and a["outcome"] in ("success", "temporary")
            for a in attempts
        ),
        "Unexpected attempts",
    )
    need(
        all(
            r["visible"]
            and r["received"] <= r["visible"]
            and r["digest"] == digest(r["body"])
            and r["origin"] == "loopback"
            for r in rows
        ),
        "Provenance mismatch",
    )
    need(
        [i["format"] for i in inputs] == ["csv", "json", "parquet"]
        and len({i["dataset"] for i in inputs}) == 1,
        "Import mismatch",
    )
    storage = store(s)
    for obj in db.all(
        "select digest,generation from evidence union select digest,generation from dataset"
    ):
        verify(storage, obj["digest"], obj["generation"])
    dataset = db.one("select * from dataset where id=:i", i=inputs[0]["dataset"])
    m, samples = files.examples()
    need(
        dataset["digest"] == digest(files.normalize(m, samples["csv"], "csv").model_dump()),
        "Dataset changed",
    )
    report = db.one("select * from report")
    replay(report, storage)
    receipts = stream_verify(db)
    alerts = db.all("""select id,status,body->>'kind' as kind,body->'proof'->>'percent' as percent
        from stream_intent join stream_alert using(id) order by id""")
    series = db.one("select state from stream_control")["state"]["series"]["FABX"]
    need(
        [x["status"] for x in alerts] == ["accepted", "accepted"]
        and series["duplicates"] >= 1
        and series["recoveries"] == 1
        and series.get("audited")
        and series["reason"] == "disconnected"
        and not db.one("select connected from stream_control")["connected"],
        "Stream mismatch",
    )
    macro = [
        dict(received=r["received"], visible=r["visible"], **r["body"])
        for r in rows
        if r["operation"] == "observations"
    ]
    need(
        [[x["value"] for x in r["observations"]] for r in macro]
        == [["3.1"], ["3.1", "2.9"], ["4.125", None]],
        "Vintage mismatch",
    )
    summary = dict(
        origin="loopback and synthetic files",
        external_calls=0,
        spend=0,
        live="held",
        attempts=len(attempts),
        retry=sum(a["outcome"] == "temporary" for a in attempts),
        macro=macro,
        january_february_vintage=fred.inspect(
            [
                r
                for r in rows
                if r["operation"] == "observations" and r["body"]["series"] == "LABGDP"
            ],
            macro[-1]["visible"],
            date(2026, 2, 28),
        ),
        stream=dict(
            receipts=receipts,
            through=series["audited"],
            connection="stopped",
            alerts=alerts,
            recoveries=series["recoveries"],
            duplicates=series["duplicates"],
        ),
        dataset=dataset["digest"],
        formats=3,
    )
    return digest([rows, attempts, inputs, report["digest"], summary]), summary


def walkthrough(engine, s, run):
    need(
        all(profile(s, k) == Profile.LOCAL for k in REGISTRY),
        "Use offline profiles for the complete demo",
    )
    with engine.connect() as c:
        db = DB(c)
        db.check(s)
        prior = db.one("select proof from provider_demo")
        if run and not prior:
            need(
                not db.one(
                    """select 1 where exists(select from version) or exists(select from evidence) or exists(select from stream_control) or exists(select from dataset) or exists(select from provider_attempt) or exists(select from review_event)"""
                ),
                "Use an empty dedicated provider database",
            )
    if run and not prior:
        files.allowed(s)
        story.daily(engine, s)
        tape.stream(engine, s)
        with Peer(fred.synthetic) as peer:
            fred.sample(engine, s, peer)
        m, formats = files.examples()
        for fmt, data in formats.items():
            args = engine, s, m, data, fmt
            files.intake(*args, files.intake(*args)["preview"])
    else:
        need(prior, "Run provider-demo first")
    with engine.connect() as c:
        db = DB(c)
        db.run("set transaction isolation level repeatable read,read only")
        proof, summary = audit(db, s)
    summary.update(story.timeline(engine))
    if prior:
        need(prior["proof"] == proof, "Evidence inventory changed")
    else:
        with engine.begin() as c:
            DB(c).run("insert into provider_demo values(1,:p)", p=proof)
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["doctor", "demo", "verify", "import", "examples"])
    parser.add_argument("--workspace", action="store_true")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--confirm")
    args = parser.parse_args()
    s = Settings.load("provider-" + args.action)
    need(s.mode == "demo" and not s.hosted, "Local demo only")
    engine = database(s)
    if args.action == "doctor":
        if args.workspace:
            with engine.connect() as c:
                rows = doctor(s, DB(c))
        else:
            rows = doctor(s)
        result = dict(
            external_calls=0, spend=0, live="held", operations=[r.model_dump() for r in rows]
        )
    elif args.action == "examples":
        need(profile(s, "files") == Profile.LOCAL, "Local files disabled")
        out = s.objects / "examples"
        out.mkdir(mode=0o700, parents=True, exist_ok=False)
        for bad in (False, True):
            manifest, formats = files.examples(bad)
            for fmt, data in formats.items():
                (out / (("invalid" if bad else "daily") + "." + fmt)).write_bytes(data)
        (out / "manifest.json").write_bytes(manifest)
        result = dict(directory="OBJECTS/examples")
    elif args.action == "import":
        files.allowed(s)
        need(args.file and args.manifest, "Specify --manifest and --file")
        result = files.intake(
            engine,
            s,
            files.private(args.manifest),
            files.private(args.file),
            args.file.suffix[1:],
            args.confirm,
        )
    else:
        need(
            (make_url(s.url).database or "").endswith("provider_demo"),
            "Dedicated provider_demo database required",
        )
        result = walkthrough(engine, s, args.action == "demo")
    print(encode(result))


if __name__ == "__main__":
    try:
        main()
    except Denied as exc:
        raise SystemExit(str(exc)) from None
    except Conflict as exc:
        raise SystemExit(exc.message) from None
    except Exception:
        raise SystemExit(
            "Local check failed. Check configuration, schema and private files."
        ) from None
