"""Fixed historical curriculum. Only the four reviewed rule definitions qualify."""

from datetime import date, datetime
from decimal import Decimal as D
from decimal import localcontext

from ..core import clean, digest, encode, utc
from ..history import metrics, reader
from ..integrations.policy import need
from ..strategies import service as studies
from ..strategies.adapter import pin
from ..strategies.registry import Rule
from .analysis import macro
from .service import policy, session


def curriculum(data):
    chunks, rows = data
    subset = (
        chunks,
        [
            r
            for r in rows
            if r["entity"] in ("NOVA", "10Y", "2Y", "unemployment")
            and r["series"] in ("filing", "macro")
        ],
    )
    out = []
    for when in (
        "02-16T00:00",
        "03-03T00:00",
        "08-04T20:00",
        "08-05T14:57",
        "08-05T15:00",
        "08-06T15:00",
    ):
        at = datetime.fromisoformat("2025-" + when + "+00:00")
        selected = reader.select(subset, reader.Decision(day=at.date(), cutoff=at))
        if at.month == 8:
            filing = selected["NOVA", "filing", date(2025, 6, 30)]
            v = metrics.financial([clean(filing)], None)
            value = v.get("yoy")
            text = (
                "NOVA · amendment pending. Withhold the comparison."
                if value is None
                else f"NOVA · {v['sales']} vs {v['prior']} USD M · {100 * value:+.2f}%"
            )
            picked = [filing]
            field = "2025-06-30 · consolidated US GAAP · sales / comparative"
        else:
            picked = [selected[k, "macro", date(2025, 1, 1)] for k in ("10Y", "2Y", "unemployment")]
            a, b, u = [r["body"]["value"] for r in picked]
            text = (
                f"{a}% − {b}% · "
                + macro(picked[:2], at.date())["text"]
                + f" January unemployment {u}%"
                + (" · revised vintage" if at.month == 3 else "")
            )
            field = "2025-01-01 · monthly unadjusted · value"
        refs = [
            dict(
                source=r["entity"],
                revision=r["body"].get("accession", r["chunk"]),
                digest=r["ref"],
                published=r["published"],
                visible=chunks[r["chunk"]]["visible"],
            )
            for r in picked
        ]
        out.append(dict(cutoff=at, text=text, field=field, refs=refs))
    return clean(out)


def locate(db, ids=None):
    owner = policy(db)["owner"]
    found: dict = {}
    configs: dict[str, dict] = {
        "fixed": {},
        "observed": {"mode": "observed"},
        "search": {"search": True},
        "trend": {"family": "trend"},
    }
    for row in db.all("select * from study where state='completed' order by created"):
        if ids and row["id"] not in ids:
            continue
        for key, config in configs.items():
            if row["protocol"]["rule"] != Rule(snapshot=row["snapshot"], **config).model_dump():
                continue
            need(
                key not in found
                and row["protocol"]["origin"] == "synthetic"
                and row["protocol"]["owner"] == owner,
                "Ambiguous study",
            )
            studies.rights(db, row["snapshot"])
            studies.check(db, row)
            found[key] = row
    need(
        set(found) == set(configs) and len({r["snapshot"] for r in found.values()}) == 1,
        "Reviewed suite incomplete",
    )
    return found


def fingerprint(db, rows):
    return digest([policy(db), rows, studies.rights(db, rows["fixed"]["snapshot"])])


def interpret(db, s, rows, verify=True):
    fixed = rows["fixed"]
    proofs = []
    for name, r in rows.items():
        if verify:
            need(studies.verify(db, s, r["id"]) == [r["id"]], "Unverified study")
        evidence = studies.artifact(s, r)
        summary = evidence["summary"]
        need(summary["verdict"] == "insufficient evidence", "Unexpected study verdict")
        proofs.append(
            dict(
                name=name,
                id=r["id"],
                artifact=r["result"],
                economic=summary["economic"],
                selection=digest(r["selection"]),
                reason=summary["reason"],
                test=summary["test"],
            )
        )
        if name == "fixed":
            trace = next(
                t for t in evidence["paths"]["rotation"]["trace"] if t["day"] == "2024-05-31"
            )
    search = rows["search"]["summary"]
    observed = rows["observed"]["summary"]
    need(
        search["winner"] is None
        and search["test"] == "sealed"
        and observed["paired_decisions"] == 0
        and observed.get("excess_pp") is None,
        "Study outcome changed",
    )
    a = fixed["summary"]
    cell = a["cells"][0]
    need(
        trace["status"] == "blocked" and cell["bp"] == 5 and cell["delay"] == 0,
        "Decision cell changed",
    )
    controls = []
    with localcontext() as ctx:
        ctx.prec = 44
        paths = cell["paths"]
        for key in ("equal", "lower", "higher", "trend"):
            delta = (D(paths["rotation"]["net"]) - D(paths[key]["net"])) * 100
            need(delta == D(a["against"][key]), "Control changed")
            controls.append(
                dict(
                    path=key,
                    net=paths[key]["net"],
                    pp=str(delta),
                    blocks=a["metrics"][key]["blocks"],
                )
            )
    data, _ = pin(db, s, fixed["snapshot"])
    return clean(
        dict(
            schema="historical/1",
            workspace=policy(db)["owner"],
            snapshot=fixed["snapshot"],
            proofs=proofs,
            history=curriculum(data),
            controls=controls,
            net=paths["rotation"]["net"],
            bp=cell["bp"],
            delay=cell["delay"],
            paired=a["paired_decisions"],
            changes=a["metrics"]["rotation"]["target_changes"],
            coverage=a["coverage_warning"],
            blocked={k: trace[k] for k in ("day", "status", "reason", "view", "cutoff")},
        )
    )


def publish(engine, s):
    with session(engine, s) as db:
        studies.enabled(s)
        rows = locate(db)
        stamp = fingerprint(db, rows)
        body = interpret(db, s, rows) | dict(generated=utc())
    with session(engine, s, True) as db:
        need(stamp == fingerprint(db, locate(db)), "Study changed during verification")
        for r in rows.values():
            studies.artifact(s, r)
        ident = db.one(
            """insert into analyst_job(revision,preview,inputs,state,mode)
          values(0,:p,:h,'published','off') returning id""",
            p=digest(body),
            h=stamp,
        )["id"]
        db.run(
            "insert into analyst_note values(:i,cast(:b as jsonb),:h)",
            i=ident,
            b=encode(body),
            h=digest([ident, body]),
        )
        return ident


def read(db, s, ident, verify=False):
    r = db.one(
        "select * from analyst_job j join analyst_note on job=j.id where id=:i and revision=0 and state='published'",
        i=ident,
    )
    need(r and digest([ident, r["body"]]) == r["checksum"], "Study note damaged")
    b = r["body"]
    rows = locate(db, [a["id"] for a in b["proofs"]])
    need(fingerprint(db, rows) == r["inputs"], "Study pin changed")
    need(
        interpret(db, s, rows, verify) | dict(generated=b["generated"]) == b,
        "Historical citation changed",
    )
    return b
