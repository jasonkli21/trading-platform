"""Batch oracle. Enumerate economic minutes independently, using exact fractions."""

from datetime import datetime, timedelta
from fractions import Fraction

from ..core import iso


def reference(tape: dict, settings: dict):
    if not tape:
        return {}
    minute = timedelta(seconds=60)
    start = datetime.fromisoformat(min(tape))
    last = datetime.fromisoformat(max(tape))
    active = False
    ready = False
    previous = None
    cooldown = None
    result = {}
    while start <= last:
        key = iso(start)
        entry, reset, delay = settings[key]
        six = [tape.get(iso(start - i * minute)) for i in reversed(range(6))]
        valid = all(six)
        transition = "blocked"
        ratio = None
        if valid:
            ratio = Fraction(str(six[-1])) / Fraction(str(six[0]))
            loss = (1 - ratio) * 10000
            if not ready or previous != [entry, reset]:
                active = loss >= entry
                transition = "baseline"
            elif active and loss <= reset:
                transition = "rearm"
                active = False
            elif not active and loss >= entry:
                active = True
                transition = "cooldown" if cooldown and start < cooldown else "crossing"
                if transition == "crossing":
                    cooldown = start + delay * minute
            else:
                transition = "steady"
        else:
            active = False
        ready = valid
        previous = [entry, reset]
        result[key] = [valid, str(ratio) if ratio else None, active, transition]
        start += minute
    return result


def check_effects(history, event, result, error):
    """Rebuild prices directly from wire receipts or the independent audit tape.

    A complete series has a bijection between reconstructed crossings and
    non-withdrawn original identities. Check that at every promoted boundary.
    """
    from ..core import digest
    from ..paper.journal import require

    for symbol, signature in result["features"].items():
        rows = [r for r in event["rows"] if r["symbol"] == symbol]
        session = rows[0]["start"][:10]
        book = history.setdefault((symbol, session), dict(prices={}, levels={}, live=set()))
        prices = book["prices"]
        levels = book["levels"]
        p = event["spec"]
        if event["kind"] == "snapshot":
            prices.clear()
            prices.update(event["truth"])
        else:
            for row in rows:
                prices[row["start"]] = row["values"]["c"]
        for key in prices:
            levels.setdefault(key, [p["drop_bp"], p["reset_bp"], p["cooldown"]])
        reference_rows = reference(prices, levels)
        require(digest(reference_rows) == signature, error)
        crossings = {k for k, v in reference_rows.items() if v[3] in ("crossing", "cooldown")}
        for a in result["alerts"]:
            if a["symbol"] != symbol:
                continue
            key = a["proof"]["start"]
            expected_end = datetime.fromisoformat(key) + timedelta(seconds=60)
            require(
                a["episode"] == f"{symbol}-{int(expected_end.timestamp())}"
                and a["proof"]["action"] == reference_rows[key][3],
                error,
            )
            if (
                event["kind"] == "snapshot"
                or reference_rows[key][3] == "cooldown"
                and a["kind"] == "original"
            ):
                require(a["reason"], error)
            if a["kind"] == "withdrawal":
                require(key in book["live"], error)
                book["live"].remove(key)
            else:
                book["live"].add(key)
        require(book["live"] == crossings, error + " · crossing inventory")
