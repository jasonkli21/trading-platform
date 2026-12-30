from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from .config import active, enqueue
from .core import CALENDAR, DB, Row, clean, cutoff, digest, encode, market
from .delivery import notify
from .health import coverage
from .research import apply_expiry, link_corrections, pct, validate
from .storage import Storage, verify


def schedule(db: DB, now):
    start = db.one("select min(at) at from version where kind='question'")["at"]
    if not start:
        return
    # Apply edits prospectively. Once either wall time has passed, an
    # edit cannot erase a due run or backdate one to before the edit.
    settings = db.all(
        """select coalesce(a.confirmed,v.at) as at,v.rev,v.spec from version v
           left join availability a on a.written=v.at
           where v.kind='preferences' and v.at<=:now and (a.written is null or a.confirmed<=:now)
           order by rev""",
        now=now,
    )
    registered = {r["session"] for r in db.all("select session from scheduled")}
    day = start.astimezone(UTC).date() - timedelta(days=1)
    last = now.astimezone(UTC).date() + timedelta(days=1)
    remaining = 32
    while day <= last and remaining:
        if day not in registered and market.is_session(day):
            zone, rev = "America/Los_Angeles", 0
            at = cutoff(day, zone, "18:15")
            for p in settings:
                if p["at"] > at:
                    break
                proposed = cutoff(day, p["spec"]["zone"], p["spec"]["hour"])
                if proposed >= p["at"]:
                    at, zone, rev = proposed, p["spec"]["zone"], p["rev"]
            if start <= at <= now and any(active(db, db.visible_through(at))):
                db.run(
                    """insert into scheduled values(:day,:t,:z,:cal,:v) on conflict(session) do nothing""",
                    day=day,
                    t=at,
                    z=zone,
                    cal=CALENDAR,
                    v=rev,
                )
                enqueue(db, "report", "daily:" + str(day), now, {"session": str(day)}, priority=1)
                remaining -= 1
        day += timedelta(days=1)


def snapshot(db: DB, session) -> Row:
    run = db.one("select * from scheduled where session=:d", d=session)
    t = run["cutoff"]
    known = db.visible_through(t)
    # An undelivered schedule cannot establish what the owner already saw.
    previous = db.one(
        "select max(cutoff) as t from report where cutoff<:t and created<=:t", t=known
    )["t"]
    previous_known = db.visible_through(previous) if previous else None
    health = list(coverage(db, t, known=known))
    ids = {i for h in health if h["price"] for i in h["price"]["ids"]}
    items = []
    for q, w in active(db, known):
        claim = db.one(
            """select * from thesis where question=:q and rev=:rev and at<=:t
         order by at desc,seq desc""",
            q=q["id"],
            rev=q["rev"],
            t=known,
        )
        if claim:
            ids.update(claim["body"].get("previous_result", {}).get("ids", []))
            ids.update(
                str(row["input"])
                for row in db.all("select input from dependency where claim=:c", c=claim["id"])
            )
        items.append(
            {
                "question": q,
                "list": w,
                "claim": claim,
                "changed": bool(claim and (not previous_known or claim["at"] > previous_known)),
            }
        )
    proofs = [
        db.one(
            "select id,digest,generation,data,verified,seen,recorded,published from evidence where id=:i",
            i=i,
        )
        for i in sorted(ids)
    ]
    return clean(
        dict(
            run=run,
            previous=previous,
            known=known,
            items=items,
            coverage=health,
            inputs=proofs,
            renderer=3,
        )
    )


def check_interpretation(item, body):
    watch = item["list"]["spec"]
    spec = item["question"]["spec"]
    main = body["main"]
    direction = Decimal(main["change"])
    expected = (
        "Neutral"
        if not direction
        else ("Supports" if (direction < 0) == (spec["supports"] == "decline") else "Contrary")
    )
    members = {"sec:" + i["cik"]: i["name"] for i in watch["peers"]}
    peers = body["peers"]
    if (
        body["list_rev"] != item["list"]["rev"]
        or main["source"] != "sec:" + watch["issuer"]["cik"]
        or body["interpretation"] != expected
        or len(members) != len(peers)
        or {p["source"]: p["name"] for p in peers} != members
        or body["observed"] != sum(p["state"] == "verified" for p in peers)
    ):
        raise ValueError("Unproven issuer or peer count")
    for peer in peers:
        signal = "missing"
        if peer["state"] == "verified":
            if (
                abs((date.fromisoformat(peer["period"]) - date.fromisoformat(main["period"])).days)
                > spec["horizon"]
            ):
                raise ValueError("Outside peer window")
            product = Decimal(peer["change"]) * direction
            signal = "confirms" if product > 0 else "contradicts" if product < 0 else "neutral"
        if peer["signal"] != signal:
            raise ValueError("Unproven peer signal")


def render(m: Row) -> Row:
    if m["renderer"] not in (1, 2, 3):
        raise ValueError("Unknown renderer")
    proof = {str(p["id"]): p for p in m["inputs"]}
    if any(digest(p["data"]) != p["digest"] for p in proof.values()):
        raise ValueError("Evidence checksum mismatch")
    boundary = datetime.fromisoformat(m["run"]["cutoff"])
    strict = m["renderer"] >= 3
    if strict:
        known = datetime.fromisoformat(m.get("known", m["run"]["cutoff"]))
        if known > boundary:
            raise ValueError("Post-cutoff knowledge")
        for p in proof.values():
            if any(
                p[k] and datetime.fromisoformat(p[k]) > known
                for k in ("verified", "seen", "published", "recorded")
            ):
                raise ValueError("Post-cutoff input")
    partial = any(not x["healthy"] for x in m["coverage"])
    sections = []
    for item in m["items"]:
        body = deepcopy(item["claim"].get("body", {}))
        if not body:
            body = {"main": {"state": "pending", "reason": "Awaiting investigation", "ids": []}}
        main = body["main"]
        valid = (
            main.get("state") == "verified" and datetime.fromisoformat(main["expires"]) > boundary
        )
        comparisons = [main, *body.get("peers", [])]
        if strict and "delta" in body:
            old = body.get("previous_result")
            if not old:
                # Older claims did not pin the previous calculation.
                body.pop("delta")
            else:
                if (
                    old["state"] != "verified"
                    or old["source"] != main["source"]
                    or old["period"] != main["period"]
                    or Decimal(main["change"]) - Decimal(old["change"]) != Decimal(body["delta"])
                ):
                    raise ValueError("Unproven revision")
                comparisons.append(old)
        for result in comparisons:
            if result.get("state") == "verified" and (
                len(result["ids"]) != 2
                or any(not proof.get(i, {}).get("verified") for i in result["ids"])
            ):
                raise ValueError("Missing verified inputs")
            if result.get("state") == "verified":
                a, b = (proof[i]["data"] for i in result["ids"])
                if (
                    validate(a, b, legacy=not strict)
                    or (strict and result["period"] != a["period"])
                    or a["source"] != b["source"]
                    or a["source"] != result["source"]
                    or result["value"] != a["value"]
                    or result["base"] != b["value"]
                    or str(pct(a["value"], b["value"])) != result["change"]
                ):
                    raise ValueError("Unproven comparison")
        if strict and main["state"] == "verified":
            check_interpretation(item, body)
        peer_expired = apply_expiry(body, boundary) if strict or valid else False
        if not valid:
            partial = True
        if item["changed"] or not valid or peer_expired:
            sections.append(
                {
                    "title": item["question"]["spec"]["title"],
                    **(
                        {"issuer": item["list"]["spec"]["issuer"]["name"]}
                        if m["renderer"] >= 2
                        else {}
                    ),
                    "id": item["question"]["id"],
                    "funds": item["list"]["spec"]["funds"],
                    "body": body
                    if strict or valid or main.get("state") != "verified"
                    else {"main": {"state": "stale", "reason": "Evidence expired", "ids": []}},
                }
            )
    for h in m["coverage"]:
        if (
            h["price"]
            and h["price"].get("change")
            and not all(i in proof for i in h["price"]["ids"])
        ):
            raise ValueError("Missing bar")
        if h["price"] and h["price"].get("change"):
            a, b = (proof[i]["data"] for i in h["price"]["ids"])
            if strict and (
                a["period"] != h["price"]["session"]
                or b["period"] != h["price"]["previous_session"]
                or a["series"] != b["series"]
                or any(not proof[i]["verified"] for i in h["price"]["ids"])
            ):
                raise ValueError("Unproven price sessions")
            if (
                a["source"] != h["source"]
                or b["source"] != h["source"]
                or a["close"] != h["price"]["close"]
                or str(pct(a["adjClose"], b["adjClose"])) != h["price"]["change"]
            ):
                raise ValueError("Unproven price change")
    return dict(
        status="partial" if partial else "complete",
        sections=sections,
        summary="Coverage gaps need attention"
        if partial
        else "Research updated"
        if sections
        else "No material research changes",
        note="Descriptive research only. No portfolio proposal.",
        coverage=m["coverage"],
        run=m["run"],
        previous=m["previous"],
    )


def publish(db: DB, m, artifact, now):
    report = db.one(
        """insert into report(cutoff,created,manifest,artifact,digest)
        values(:t,:n,cast(:m as jsonb),cast(:a as jsonb),:h) on conflict do nothing returning id""",
        t=m["run"]["cutoff"],
        n=now,
        m=encode(m),
        a=encode(artifact),
        h=digest(artifact),
    )
    if not report:
        return
    for p in m["inputs"]:
        db.run("insert into report_input values(:r,:i)", r=report["id"], i=p["id"])
    notify(
        db,
        now,
        "daily:" + m["run"]["session"],
        "Daily brief · " + artifact["status"],
        report["id"],
        eligible_at=datetime.fromisoformat(m["run"]["cutoff"]),
    )
    link_corrections(db, now)


def replay(report: Row, storage: Storage):
    m = report["manifest"]
    for p in m["inputs"]:
        try:
            verify(storage, p["digest"], p["generation"])
        except Exception as e:
            raise ValueError("Unavailable evidence " + p["id"]) from e
        if digest(p["data"]) != p["digest"]:
            raise ValueError("Input changed " + p["id"])
    result = render(m)
    if result != report["artifact"] or digest(result) != report["digest"]:
        raise ValueError("Artifact mismatch")
    return result
