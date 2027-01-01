"""Read only confirmed Phase 3 findings. A review revision is a visibility boundary."""

from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256

from ..core import clean, digest, encode
from ..history.intake import filesafe
from ..integrations.policy import Denied, need
from ..review import history, investigation


def inventory(db, cutoff: datetime):
    need(cutoff.tzinfo and cutoff <= history.now(db), "Invalid review boundary")
    return sorted(
        (r for r in history.events(db, "investigate", cutoff) if r["name"] == "suppliers"),
        key=lambda r: r["rev"],
    )


def verify_finding_chain(db, row):
    """A retained finding depends on its own revision prefix."""
    previous = None
    chain = db.all(
        """select * from review_event where kind='investigate' and name=:n and rev<=:r
        order by rev""",
        n=row["name"],
        r=row["rev"],
    )
    for revision, event in enumerate(chain, 1):
        need(
            event["rev"] == revision
            and event["digest"]
            == digest(
                [event["kind"], event["name"], revision, event["at"], event["body"], previous]
            ),
            "Review history changed",
        )
        previous = event["digest"]
    need(previous == row["digest"], "Finding history missing")


def weekly(db, revision: int, rights: dict, settings):
    need(
        all(rights.get(k) is True for k in ("store", "process", "display")),
        "Private evidence unavailable",
    )
    rows = inventory(db, history.now(db))
    row = next((r for r in rows if r["rev"] == revision), None)
    if row is None:
        raise Denied("Finding unavailable")
    boundary = max(row["at"], row["confirmed"])
    need(any(r["digest"] == row["digest"] for r in inventory(db, boundary)), "Not confirmed")
    verify_finding_chain(db, row)
    body = row["body"]
    p = body["inputs"]
    spec = p["spec"]
    out = investigation.evaluate(p, body["raw"])
    need(
        p["engine"] == history.identity()
        and out == body["output"]
        and history.instant(out["known"]) <= boundary,
        "Finding incompatible",
    )
    cites: list[dict] = []
    for r in sorted(out["citations"], key=lambda x: (x["source"], x["period"], x["accession"])):
        if "id" in r:
            saved = db.one("select data,digest from evidence where id=:i", i=r["id"])
            need(
                saved and digest(saved["data"]) == saved["digest"] == r["hash"], "Citation changed"
            )
            need(
                sha256(filesafe(settings, r["hash"])).hexdigest() == r["hash"],
                "Private citation changed",
            )
        issuer = r["source"][4:]
        role = next(
            (k for k in ("supplier", "customer") if spec[k] == issuer),
            "company" if issuer == spec["focal"]["cik"] else "peer",
        )
        cites.append(
            dict(
                ref=f"e{len(cites) + 1}",
                role=role,
                visible=boundary,
                **{k: v for k, v in r.items() if k != "url"},
            )
        )
    # Retained citations include failed checks. Their presence does not make them
    # eligible for a comparison (for example when a filing has expired).
    comparisons = {spec["focal"]["cik"]: out["change"]}
    for peer in spec["peers"]:
        results = [entry["change"] for entry in out["peers"] if entry["name"] == peer["name"]]
        comparisons[peer["cik"]] = results[0] if len(results) == 1 else None
    for issuer, expected in comparisons.items():
        issuer_items = [x for x in cites if x["source"] == "sec:" + issuer]
        if expected is None:
            for item in issuer_items:
                item["comparison_unavailable"] = True
        else:
            need(
                sales(issuer_items, "company" if issuer == spec["focal"]["cik"] else "peer")
                == D(expected),
                "Retained comparison changed",
            )
    need(
        len({x["accession"] for x in cites}) <= 8
        and len(cites) <= 32
        and len(encode(cites).encode()) <= 32768,
        "Packet exceeds local limit",
    )
    return clean(
        dict(
            schema="weekly/1",
            origin="synthetic",
            mode="observed",
            revision=revision,
            cutoff=out["known"],
            confirmed=boundary,
            source=row["digest"],
            parent=p["previous"],
            rights=rights,
            scope={
                k: spec[k]
                for k in (
                    "question",
                    "revision",
                    "watch",
                    "watch_rev",
                    "expiry",
                    "hypotheses",
                    "peers",
                    "focal",
                    "basis",
                    "period",
                    "prior",
                )
            },
            items=cites,
            inventory=digest(cites),
            gaps=out["gaps"],
            due=out["next_check"],
            investigation=body["job"],
        )
    )


def sales(items: list[dict], role="company"):
    pair = sorted(
        [x for x in items if x["role"] == role and x["kind"] == "fact"], key=lambda x: x["period"]
    )
    if len(pair) != 2 or any(
        x.get("scale") != 1 or x.get("kind") != "fact" or x.get("comparison_unavailable")
        for x in items
        if x["role"] == role
    ):
        return None
    b, a = pair
    if (
        a["source"] != b["source"]
        or a["quarter"] != "Q2"
        or a["period"] != "2026-06-30"
        or b["period"] != "2025-06-30"
        or investigation.validate(a, b)
        or D(b["value"]) <= 0
    ):
        return None
    return investigation.pct(a["value"], b["value"])


def follow_up(p):
    """One bounded pass over coverage, then inspect the two independent accounts."""
    items = p["items"]
    visited = []

    def record(key, complete, round_number):
        visited.append(dict(check=key, complete=complete, round=round_number))

    record("Sales comparative", sales(items) is not None, 1)
    for peer in p["scope"]["peers"]:
        record(
            peer["name"],
            sales([x for x in items if x["source"] == "sec:" + peer["cik"]], "peer") is not None,
            1,
        )
    for role in ("supplier", "customer"):
        record(role, any(r["role"] == role and r.get("quote") for r in items), 2)
    return dict(
        checks=visited,
        completed=sum(x["complete"] for x in visited),
        required=len(visited),
        families=len({x["source"] for x in items}),
        stop="Conflict unresolved"
        if any("Conflicting" in g for g in p["gaps"])
        else "Coverage incomplete"
        if p["gaps"]
        else "Complete",
    )


def changes(db, p, settings):
    previous = p["parent"]
    if not previous:
        return "Original finding. Recheck sales when an amendment arrives."
    r = db.one(
        "select rev from review_event where kind='investigate' and name='suppliers' and digest=:p",
        p=previous,
    )
    need(r, "Prior finding missing")
    old = weekly(db, r["rev"], p["rights"], settings)
    if old["scope"] != p["scope"]:
        return "Scope revised. Recheck the comparison."

    def pair(packet):
        return sorted(
            (x for x in packet["items"] if x["role"] == "company"), key=lambda x: x["period"]
        )

    before, after = pair(old), pair(p)
    if sales(old["items"]) is None or sales(p["items"]) is None:
        return "Comparison blocked."
    return " ".join(
        f"{a['period']} · USD {b['value']} → {a['value']} ({b['accession']} → {a['accession']})."
        if a["hash"] != b["hash"]
        else f"{a['period']} unchanged at USD {a['value']}."
        for b, a in zip(before, after, strict=True)
    )
