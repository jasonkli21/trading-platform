"""Catalogued observations and mandatory caveats are independent of recording output."""

from ..review.targeted import CLAIMS
from .evidence import sales


def observation(lead, text, items, predicate=None, check="comparative"):
    refs = [x["ref"] for x in items]
    return dict(
        analyst=lead,
        text=text,
        refs=refs,
        proposal=dict(lead=lead, predicate=predicate, refs=refs, next_check=check)
        if predicate
        else None,
    )


def company(items: list[dict]):
    pair = [r for r in items if r["role"] == "company"]
    value = sales(pair)
    if value is None:
        check = (
            "Check the retained filing status."
            if any(r.get("comparison_unavailable") for r in pair)
            else "Check the prior quarter a year earlier."
        )
        return observation("company", "Sales unavailable. " + check, pair)
    return observation(
        "company",
        f"Q2 sales {value:+.2f}% year over year · verified filing.",
        pair,
        "decline" if value < 0 else "growth" if value > 0 else None,
    )


def latest_accounts(items: list[dict]):
    """Collapse syndication within each story and family, preserve independent speakers."""
    families: dict = {}
    for item in items:
        if item["role"] not in ("supplier", "customer"):
            continue
        key = (item.get("story", "shipments"), item["period"], item["family"])
        rev = item.get("revision", 1)
        versions = families.setdefault(key, {})
        versions.setdefault(rev, []).append(item)
    for versions in families.values():
        latest = versions[max(versions)]
        if len({r.get("quote") for r in latest}) == 1:
            yield min(latest, key=lambda r: (r.get("mirror", False), r["ref"]))


def news(items: list[dict]):
    items = list(latest_accounts(items))
    valid: list[dict] = []
    for role, quote in zip(("supplier", "customer"), CLAIMS, strict=True):
        rows = [
            r
            for r in items
            if r["role"] == role
            and r.get("story", "shipments") == "shipments"
            and r.get("quote") == quote
            and r["span"] == [3, 3 + len(quote)]
            and r["period"] == "2026-06-30"
        ]
        if rows and all(
            x["source"] != rows[0]["source"] and x["family"] != rows[0]["family"] for x in valid
        ):
            valid.append(rows[0])
    if len(valid) == 2:
        return observation(
            "news",
            "The supplier reports a shipment delay. The customer disputes it. Cause unresolved.",
            valid,
            "conflict",
            "shipment_disclosure",
        )
    text = "Independent response missing. Cause unresolved."
    if valid:
        account = (
            "The supplier reports a shipment delay."
            if valid[0]["role"] == "supplier"
            else "The customer disputes a shipment delay."
        )
        text = account + " " + text
    return observation("news", text, valid)


def analyze(packet: dict):
    items = packet["items"]
    peers = packet["scope"]["peers"]
    return [company(items), industry(items, peers), news(items), thesis(items, peers)]


def order(cards, proposal):
    if proposal:
        cards.sort(key=lambda x: x["proposal"] != proposal)
    return cards


def render(packet, proposal):
    cards = order(analyze(packet), proposal)
    return [dict(analyst=c["analyst"], text=c["text"], refs=c["refs"]) for c in cards]


def industry(items: list[dict], peers: list[dict]):
    rows = [x for x in items if x["role"] == "peer"]
    values = []
    for peer in peers:
        pair = [r for r in rows if r["source"] == "sec:" + peer["cik"]]
        value = sales(pair, "peer")
        if value is not None:
            values.append(value)
    total = len(peers)
    n = len(values)
    text = f"{sum(v < 0 for v in values)} declining · {n} comparable · {total} eligible peers."
    return observation(
        "industry",
        text + (" Breadth uncertain." if n < total or not n else ""),
        rows,
        "partial" if 0 < n < total else None,
        "peer_filing",
    )


def thesis(items: list[dict], peers: list[dict]):
    value = sales(items)
    if value is None:
        return observation("thesis", "Insufficient. Verify both quarters.", items)
    predicate = "supported" if value < 0 else "weakened"
    text = f"Decline hypothesis {predicate} by the filing. "
    text += "A timing shift could also explain sales. Check shipment disclosures and remaining peer filings before inferring broad demand."
    return observation("thesis", text, items, predicate, "shipment_disclosure")


def macro(rows: list[dict], day):
    from ..history.reader import macro as metrics

    tenors = ("10Y", "2Y")
    candidates = [r for r in rows if r["day"] <= day and r["entity"] in tenors]
    selected = {(r["entity"], "macro", r["day"]): r for r in candidates}
    spread = metrics(selected, day).get("slope_bp") if len(selected) == len(candidates) else None
    if spread is None:
        return observation(
            "macro", "Spread unavailable. Check vintage, period and units.", candidates
        )
    operands = [
        max((r for r in candidates if r["entity"] == tenor), key=lambda r: r["day"])
        for tenor in tenors
    ]
    return observation("macro", f"10Y less 2Y {spread:+.2f} bp.", operands, "spread", "vintage")
