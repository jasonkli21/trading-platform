from datetime import timedelta
from decimal import Decimal as D

from ..config import latest
from ..core import DB, clean, digest
from ..paper.jobs import wall
from ..paper.journal import require
from ..providers import Fault
from ..research import CONCEPT, compare, pct, validate
from ..worker import fence
from .history import append, instant
from .targeted import CLAIMS, CUSTOMER, MISSING, SUPPLIER, request, target


def specification(q, w):
    watch = w["spec"]
    return clean(
        dict(
            question=str(q["id"]),
            revision=q["rev"],
            watch=str(w["id"]),
            watch_rev=w["rev"],
            title=q["spec"]["title"],
            focal=watch["issuer"],
            funds=watch["funds"],
            peers=[
                *watch["peers"],
                *(
                    []
                    if any(r["cik"] == MISSING for r in watch["peers"])
                    else [dict(name="North Foundry", cik=MISSING)]
                ),
            ],
            customer=CUSTOMER,
            supplier=SUPPLIER,
            effective=w["at"],
            provenance="Owner · fictional coverage",
            metric=CONCEPT,
            quarter="Q2",
            period="2026-06-30",
            prior="2025-06-30",
            basis="consolidated USD · US GAAP · units",
            hypotheses=["Broad demand weakness", "Temporary supply disruption"],
            approved=["SEC submissions", "SEC company facts", "Referenced primary filing"],
            expiry=q["spec"]["expiry"],
            rounds=2,
            documents=8,
            attempts=12,
            seconds=300,
        )
    )


def cached(db, spec, cik, at):
    item = compare(db, "sec:" + cik, at, spec["expiry"])
    proofs = []
    for ident in item["ids"]:
        r = db.one("select * from evidence where id=:i", i=ident)
        require(digest(r["data"]) == r["digest"], "Changed source")
        proofs.append(
            clean(
                dict(
                    **r["data"], id=ident, hash=r["digest"], seen=r["seen"], verified=r["verified"]
                )
            )
        )
    return dict(state=item["state"], reason=item["reason"], proofs=proofs)


def basis(db, spec, at):
    q = latest(db, spec["question"], at)
    w = latest(db, spec["watch"], at)
    if (
        not q
        or not w
        or q["rev"] != spec["revision"]
        or w["rev"] != spec["watch_rev"]
        or q["spec"]["paused"]
        or w["spec"]["paused"]
    ):
        return None
    return {p["cik"]: cached(db, spec, p["cik"], at) for p in [spec["focal"], *spec["peers"]]}


def plan(spec, cache):
    targets = []
    for p in spec["peers"]:
        cik = p["cik"]
        if cache[cik]["state"] == "missing":
            targets.append((3, cik, "facts"))
    for key in ("customer", "supplier"):
        targets.append((2, spec[key], "document"))
    # Missing universe coverage before alternative accounts, ties by stable ID.
    return sorted(targets, key=lambda x: (-x[0], x[1]))


def reserve(engine, job, url):
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        t = wall(db)
        fence(db, job, t)
        spec = job["payload"]["spec"]
        prior = db.all(
            "select * from review_event where kind='attempt' and name=:n order by rev", n=job["key"]
        )
        if prior and (t - instant(prior[0]["body"]["started"])).total_seconds() >= min(
            300, spec["seconds"]
        ):
            return "Deadline reached"
        if len(prior) >= min(12, spec["attempts"]) or len(
            {r["body"]["url"] for r in prior} | {url}
        ) > min(8, spec["documents"]):
            return "Budget exhausted"
        if (
            db.one(
                """select count(*) n from review_event where kind='attempt'
                     and (body->>'started')::timestamptz>:t""",
                t=t - timedelta(days=1),
            )["n"]
            >= 96
        ):
            return "Daily fixture cap"
        append(db, "attempt", job["key"], dict(url=url, started=t))


def retrieve(engine, job, send):
    p = job["payload"]
    spec = p["spec"]
    at = instant(p["known"])
    found: dict = {}
    steps = []
    notices: dict = {}
    targets = plan(spec, p["cache"])
    stop = None
    for phase in range(min(2, spec["rounds"])):
        for priority, cik, goal in targets:
            kind = goal if phase else "submissions"
            ns = notices.get(cik, [])
            step = dict(round=phase + 1, cik=cik, kind=kind, priority=priority)
            steps.append(step)
            if stop or (phase and not ns):
                step.update(status=stop or "Skipped · no eligible accession")
                continue
            try:
                url = target(cik, kind, ns[0] if ns else None)
                stop = reserve(engine, job, url)
                if stop:
                    step.update(status=stop)
                    continue
                rows = request(send, cik, kind, at, ns)
                if not phase:
                    notices[cik] = [
                        r for r in rows if r["period"] in (spec["period"], spec["prior"])
                    ]
                else:
                    found[cik] = rows
                step.update(
                    status="Retrieved" if rows else "No eligible filing", url=url, count=len(rows)
                )
            except (
                Fault,
                ValueError,
                KeyError,
                TypeError,
                IndexError,
                ArithmeticError,
                OSError,
                RecursionError,
            ):
                step.update(status="Source check failed")
    return dict(found=found, steps=steps, halt=stop)


def evaluate(p, raw):
    spec = p["spec"]
    at = instant(p["known"])
    gaps = []
    peers = []
    cites = []
    main = None
    for entity in [spec["focal"], *spec["peers"]]:
        cik = entity["cik"]
        item = p["cache"][cik]
        rows = item["proofs"] or raw["found"].get(cik, [])
        by_period: dict = {}
        for r in rows:
            content = {k: v for k, v in r.items() if k not in ("hash", "seen", "verified", "id")}
            require(digest(content) == r["hash"], "Fact locator changed")
            if (
                r["source"] == "sec:" + cik
                and instant(r["published"]) <= at
                and r["period"] in (spec["period"], spec["prior"])
            ):
                family = by_period.setdefault(r["period"], {})
                if r["accession"] in family:
                    require(r == family[r["accession"]], "Conflicting copy")
                    continue
                family[r["accession"]] = r
                cites.append(
                    dict(
                        **r,
                        family=cik + "/" + r["period"],
                        locator=CONCEPT + "/USD/" + r["period"],
                        scale=1,
                    )
                )
        reason = item["reason"] if item["proofs"] else None
        if any(r.get("kind") == "notice" for family in by_period.values() for r in family.values()):
            reason = "Pending filing verification"
        if not reason and any(
            len(by_period.get(d, {})) != 1 for d in (spec["period"], spec["prior"])
        ):
            reason = "Missing or conflicting quarter"
        if not reason:
            a, b = [next(iter(by_period[spec[k]].values())) for k in ("period", "prior")]
            reason = validate(a, b)
            if a.get("quarter") != spec["quarter"] or at >= instant(a["published"]) + timedelta(
                days=spec["expiry"]
            ):
                reason = "Incomparable or expired quarter"
            if not item["proofs"] and any(x["form"] != "10-Q" for x in (a, b)):
                reason = "Unverified amendment lineage"
        if reason:
            gaps.append(entity["name"] + " · " + reason)
            continue
        change = pct(a["value"], b["value"])
        if cik == spec["focal"]["cik"]:
            main = change
        else:
            peers.append(dict(name=entity["name"], change=change))
    accounts: dict[str, set[str]] = {}
    for key in ("supplier", "customer"):
        cik = spec[key]
        for r in raw["found"].get(cik, []):
            if (
                r["source"] == "sec:" + cik
                and r["period"] == spec["period"]
                and r.get("quote") in CLAIMS
                and instant(r["published"]) <= at
            ):
                require(
                    r["span"] == [3, 3 + len(r["quote"])]
                    and r["hash"] == digest("<p>" + r["quote"] + "</p>"),
                    "Narrative locator changed",
                )
                accounts.setdefault(cik, set()).add(r["quote"])
                cites.append(
                    dict(
                        **r,
                        family=cik + "/" + r["period"],
                        locator=f"characters {r['span'][0]}–{r['span'][1]}",
                    )
                )
        if cik not in accounts:
            gaps.append("Missing " + key + " account")
    conflict = len(set().union(*accounts.values())) > 1
    if conflict:
        gaps.append("Conflicting accounts of a supply interruption. Cause unresolved.")
    stop = raw["halt"] or (
        "Conflicting accounts"
        if conflict
        else "Rounds exhausted"
        if gaps
        else "Sufficient evidence"
    )
    previous = p["previous"]
    return clean(
        dict(
            title=spec["title"],
            known=at,
            previous=previous,
            change=main,
            delta=main - D(p["prior"]) if main is not None and p["prior"] is not None else None,
            peers=peers,
            eligible=len(spec["peers"]),
            declining=sum(r["change"] < 0 for r in peers),
            citations=cites,
            families=len({r["family"] for r in cites}),
            steps=raw["steps"],
            gaps=gaps,
            stop=stop,
            next_check=at + timedelta(days=7),
            trigger=p["trigger"],
        )
    )
