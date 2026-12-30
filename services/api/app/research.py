"""Deterministic investigation. Only the selected economic periods drive a thesis."""

from datetime import date, datetime, timedelta
from decimal import Decimal

from .config import active, sources
from .core import DB, Row, encode, iso
from .delivery import notify

CONCEPT = "RevenueFromContractWithCustomerExcludingAssessedTax"
RULE = "consolidated-quarter-yoy/2"
CONTEXT = ("start", "period", "concept", "currency", "unit", "basis", "scope", "quarter", "year")


def pct(value, base):
    return (Decimal(value) / Decimal(base) - 1) * 100


def validate(a: Row, b: Row, *, legacy=False) -> str | None:
    for item in [a, b]:
        if item.get("error"):
            return item["error"]
        for field, expected in dict(
            concept=CONCEPT, currency="USD", unit="USD", scope="consolidated", basis="us-gaap"
        ).items():
            if item.get(field) != expected:
                return f"Unsupported {field}"
        duration = (date.fromisoformat(item["period"]) - date.fromisoformat(item["start"])).days + 1
        if not 84 <= duration <= 98:
            return "Not a standalone fiscal quarter"
        if item["quarter"] not in ("Q1", "Q2", "Q3"):
            return "Unknown fiscal quarter"
        if not Decimal(item["value"]).is_finite():
            return "Invalid revenue"
    if a["quarter"] != b["quarter"] or int(a["year"]) != int(b["year"]) + 1:
        return "Unmatched fiscal quarter"
    for edge in ("start", "period"):
        gap = (date.fromisoformat(a[edge]) - date.fromisoformat(b[edge])).days
        if not 357 <= gap <= 373:
            return "Incompatible quarter boundaries"
    if not legacy:
        if a["source"] != b["source"]:
            return "Issuer mismatch"
        lengths = [
            (date.fromisoformat(i["period"]) - date.fromisoformat(i["start"])).days for i in (a, b)
        ]
        if abs(lengths[0] - lengths[1]) > 3:
            return "Incompatible quarter lengths"
        if "comparative_value" in a and (
            a["comparative_start"] != b["start"]
            or a["comparative_end"] != b["period"]
            or Decimal(a["comparative_value"]) != Decimal(b["value"])
        ):
            return "Current filing comparative differs from prior filing. Review both records."
    if Decimal(b["value"]) <= 0:
        return "Nonpositive prior revenue"
    return None


def observations(db: DB, src, at):
    return db.all(
        """select * from evidence where source=:s and recorded<=:t and seen<=:t
      and (published is null or published<=:t) and (verified is null or verified<=:t)
      order by period desc,coalesce(published,seen) desc,seq desc""",
        s=src,
        t=at,
    )


def resolve(rows):
    if not rows:
        return None, "Missing comparable filing"
    head = rows[0]
    data = head["data"]
    tied = {
        r["data"].get("accession")
        for r in rows
        if r["published"] == head["published"] and r["kind"] != "withdrawal"
    }
    if len(tied) > 1:
        return head, "Conflicting publication order"
    if head["kind"] == "withdrawal":
        return head, "Evidence withdrawn"
    if head["kind"] == "notice":
        return head, "Pending structured facts"
    if head["kind"] != "fact" or (not head["verified"] and not data.get("error")):
        return head, "Unverified filing"
    if data.get("error"):
        return head, data["error"]
    originals = {r["data"]["accession"] for r in rows if r["data"].get("form") == "10-Q"}
    if len(originals) > 1:
        return head, "Conflicting original accessions"
    if data.get("form") == "10-Q" and any(r["data"].get("form") == "10-Q/A" for r in rows):
        return head, "Amendment predates original"
    if data.get("form") == "10-Q/A":
        original = next(
            (
                r
                for r in rows
                if r["kind"] == "fact" and r["data"]["form"] == "10-Q" and r["verified"]
            ),
            None,
        )
        if not original or any(original["data"].get(k) != data.get(k) for k in CONTEXT):
            return head, "Unmatched amendment context"
    return head, None


def compare(db: DB, src, at, expiry):
    rows = observations(db, src, at)
    result: Row = {
        "source": src,
        "ids": [],
        "state": "missing",
        "reason": "Awaiting quarterly filing",
    }
    if not rows:
        return result
    end = rows[0]["period"]
    result["period"] = str(end)
    current, reason = resolve([r for r in rows if r["period"] == end])
    result["ids"].append(str(current["id"]))
    if reason:
        result.update(
            state="pending" if current["kind"] == "notice" else "unresolved", reason=reason
        )
        return result
    priors = [r for r in rows if 357 <= (end - r["period"]).days <= 373]
    if len({r["period"] for r in priors}) > 1:
        result.update(state="unresolved", reason="Conflicting comparable periods")
        return result
    prior, reason = resolve(priors)
    if prior:
        result["ids"].append(str(prior["id"]))
    if not reason:
        reason = validate(current["data"], prior["data"])
    if reason:
        result.update(
            state="pending" if reason.startswith("Pending") else "unresolved", reason=reason
        )
        return result
    expires = (current["published"] or current["seen"]) + timedelta(days=expiry)
    if at >= expires:
        result.update(state="stale", reason="Revenue evidence expired")
        return result
    value, base = current["data"]["value"], prior["data"]["value"]
    result.update(
        state="verified",
        value=value,
        base=base,
        change=str(pct(value, base)),
        expires=iso(expires),
        reason=None,
    )
    return result


def apply_expiry(body: Row, at: datetime):
    """Project freshness onto a private copy. Keep stored revisions intact."""
    main = body["main"]
    if main["state"] == "verified" and datetime.fromisoformat(main["expires"]) <= at:
        body.clear()
        body.update(
            main={
                "source": main["source"],
                "period": main["period"],
                "ids": main["ids"],
                "state": "stale",
                "reason": "Revenue evidence expired",
            },
            peers=[],
        )
        return True
    changed = False
    for peer in body.get("peers", []):
        if peer["state"] == "verified" and datetime.fromisoformat(peer["expires"]) <= at:
            peer.update(state="stale", signal="missing", reason="Peer evidence expired")
            body["observed"] -= 1
            changed = True
    return changed


def investigate(db: DB, at, changed=None):
    for q, w in active(db, at):
        spec, watch = q["spec"], w["spec"]
        if changed and changed not in sources(watch):
            continue
        main = compare(db, "sec:" + watch["issuer"]["cik"], at, spec["expiry"])
        body: Row = {"method": RULE, "list_rev": w["rev"], "main": main, "peers": []}
        ids = set(main["ids"])
        if main["state"] == "verified":
            direction = Decimal(main["change"])
            supports = spec["supports"] == "decline"
            body["interpretation"] = (
                "Neutral"
                if not direction
                else "Supports"
                if (direction < 0) == supports
                else "Contrary"
            )
            for issuer in watch["peers"]:
                peer = compare(db, "sec:" + issuer["cik"], at, spec["expiry"])
                ids.update(peer["ids"])
                peer["name"] = issuer["name"]
                peer["signal"] = "missing"
                if peer["state"] == "verified":
                    if (
                        abs(
                            (
                                date.fromisoformat(peer["period"])
                                - date.fromisoformat(main["period"])
                            ).days
                        )
                        > spec["horizon"]
                    ):
                        peer.update(state="stale", reason="Outside peer horizon")
                    else:
                        change = Decimal(peer["change"])
                        peer["signal"] = (
                            "neutral"
                            if not change or not direction
                            else "confirms"
                            if change * direction > 0
                            else "contradicts"
                        )
                body["peers"].append(peer)
            body["observed"] = sum(p["signal"] != "missing" for p in body["peers"])
            # Place the strongest disagreement first without implying independence.
            body["peers"].sort(
                key=lambda p: -abs(Decimal(p["change"])) if p["signal"] == "contradicts" else 0
            )
            body["followup"] = (
                "Stored peers checked once. Revisit as filings arrive."
                if watch["peers"]
                else "No peers selected."
            )
        last = db.one("select * from thesis where question=:q order by seq desc", q=q["id"])
        if (
            last
            and last["rev"] == q["rev"]
            and {
                k: v
                for k, v in last["body"].items()
                if k not in {"delta", "previous", "previous_result"}
            }
            == body
        ):
            continue
        if main["state"] == "verified":
            old = db.one(
                """select body->'main' as m,id from thesis where question=:q
                and body->'main'->>'period'=:period and body->'main'->>'source'=:source
                and body->'main'->>'state'='verified' order by seq desc""",
                q=q["id"],
                period=main["period"],
                source=main["source"],
            )
            if old and old["m"]["ids"] != main["ids"]:
                body.update(
                    delta=str(Decimal(main["change"]) - Decimal(old["m"]["change"])),
                    previous=str(old["id"]),
                    previous_result=old["m"],
                )
        claim = db.one(
            """insert into thesis(question,rev,at,body) values(:q,:v,:at,cast(:b as jsonb)) returning id""",
            q=q["id"],
            v=q["rev"],
            at=at,
            b=encode(body),
        )
        for i in ids:
            db.run("insert into dependency values(:c,:i)", c=claim["id"], i=i)


def capture(db: DB, prepared, at: datetime, seen: datetime | None = None):
    db.lock()
    changed = set()
    # Process originals before amended facts, even on a newest-first first poll.
    for item, key, generation in sorted(prepared, key=lambda r: r[0].get("form") == "10-Q/A"):
        src, kind = item["source"], item["kind"]
        period = date.fromisoformat(item["period"])
        published = datetime.fromisoformat(item["published"]) if item.get("published") else None
        if published and published > at:
            raise ValueError("Future publication")
        previous = db.one(
            """select * from evidence where source=:s and period=:p and kind=:k
          and (data->>'accession') is not distinct from :a order by seq desc""",
            s=src,
            p=period,
            k=kind,
            a=item.get("accession"),
        )
        if previous and seen and previous["seen"] > seen:
            # Another worker already committed a newer response for this accession.
            continue
        if previous.get("digest") == key:
            db.run("update workspace set duplicates=duplicates+1")
            continue
        # Supersede across accessions only for the same verified economic context.
        if kind in ("fact", "withdrawal") and not previous:
            rows = [
                r
                for r in observations(db, src, at)
                if r["period"] == period and r["kind"] == "fact"
            ]
            if rows and (
                kind == "withdrawal"
                or (
                    item.get("form") == "10-Q/A"
                    and published > rows[0]["published"]
                    and all(item.get(k) == rows[0]["data"].get(k) for k in CONTEXT)
                )
            ):
                previous = rows[0]
        db.run(
            """insert into evidence(source,kind,period,published,seen,recorded,verified,data,digest,generation,predecessor)
        values(:s,:k,:p,:pub,:seen,:t,:v,cast(:data as jsonb),:h,:g,:old)""",
            s=src,
            k=kind,
            p=period,
            pub=published,
            seen=seen or at,
            t=at,
            v=None if kind in ("notice", "withdrawal") or item.get("error") else at,
            data=encode(item),
            h=key,
            g=generation,
            old=previous.get("id"),
        )
        changed.add(src)
    for src in changed:
        if src.startswith("sec:"):
            investigate(db, at, src)
    if changed:
        link_corrections(db, at)
    return changed


def link_corrections(db: DB, at):
    # Also run at publication so an amendment during a delayed render is linked.
    for row in db.all("""with recursive chain(report_id,input) as (
           select report_id,input from report_input
           union select chain.report_id,e.id from chain join evidence e on e.predecessor=chain.input
        )
        select distinct p.report_id,e.id,e.source,e.period,e.recorded,r.cutoff from chain p
        join evidence e on e.predecessor=p.input
        join report r on r.id=p.report_id
          and e.recorded>coalesce((r.manifest->>'known')::timestamptz,r.cutoff)
        left join correction c on c.report_id=p.report_id and c.input=e.id
        where c.id is null order by r.cutoff desc,e.recorded,e.id"""):
        claim = db.one(
            """select t.id from dependency d join thesis t on d.claim=t.id
         where d.input=:i and exists(
           select 1 from report r,jsonb_array_elements(r.manifest->'items') item
           where r.id=:r and item->'question'->>'id'=cast(t.question as text)
             and item->'question'->>'rev'=cast(t.rev as text)
             and item->'list'->>'rev'=t.body->>'list_rev'
         ) order by seq asc""",
            i=row["id"],
            r=row["report_id"],
        )
        db.run(
            """insert into correction(report_id,at,input,claim) values(:r,:t,:i,:c)""",
            r=row["report_id"],
            t=at,
            i=row["id"],
            c=claim.get("id"),
        )
        # All dependent reports get links. A single revised input warrants
        # only one inbox item and one optional delivery, even after replay.
        notify(
            db,
            at,
            "correction:" + str(row["id"]),
            "Correction · " + row["source"] + " · " + str(row["period"]),
            row["report_id"],
            eligible_at=row["recorded"],
        )
