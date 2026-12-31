"""Fold immutable receipt boundaries. No storage, system clock or delivery capabilities."""

from collections import deque
from datetime import timedelta
from decimal import Decimal
from fractions import Fraction

from ..core import EAST, digest, iso, market, session_open
from .policy import blocked
from .reference import reference
from .wire import MIN, instant

BUFFER = 32


def windows(tape, settings):
    prices: deque[Decimal] = deque(maxlen=6)
    active = False
    levels = None
    ready = False
    prior = None
    wait = 0
    out = {}
    for key in sorted(tape):
        entry, reset, cool = settings[key]
        price = tape[key]
        if price is None:
            prices.clear()
        else:
            prices.append(Decimal(price))
        if len(prices) < 6:
            out[key] = [False, None, False, "blocked"]
            ready = active = False
            continue
        base = prices[0]
        low = prices[-1] * 10000 <= base * (10000 - entry)
        effect = "steady"
        if not ready or levels != (entry, reset):
            active = low
            effect = "baseline"
        elif active and prices[-1] * 10000 >= base * (10000 - reset):
            effect = "rearm"
            active = False
        elif not active and low:
            active = True
            if prior and instant(key) - prior < wait * MIN:
                effect = "cooldown"
            else:
                effect = "crossing"
                prior = instant(key)
                wait = cool
        ready = True
        levels = (entry, reset)
        out[key] = [True, str(Fraction(prices[-1]) / Fraction(base)), active, effect]
    return out


def fresh():
    return dict(
        status="warming",
        reason=None,
        bars={},
        settings={},
        episodes={},
        buffer={},
        incidents=0,
        recoveries=0,
        duplicates=0,
        dropped=0,
    )


def block(series, reason, status="uncertain"):
    if not series.get("gap"):
        series["incidents"] += 1
        series["gap"] = dict(after=series.get("watermark"), reason=reason)
    series.update(status=status, reason=reason)


def alert(event, episode, kind, symbol, expires, proof, reason=None, old=None):
    p = event["spec"]
    at = instant(event["at"])
    rev = old["revision"] + 1 if old else 1
    critical = kind in ("withdrawal", "reversal")
    reason = reason or ("stale" if at >= expires else blocked(p, at, symbol, critical))
    return dict(
        id=f"{episode}/{rev}",
        episode=episode,
        revision=rev,
        previous=old["id"] if old else None,
        kind=kind,
        symbol=symbol,
        expires=iso(expires),
        observed=event["at"],
        policy=event["policy"],
        channel=p["channel"],
        critical=critical,
        reason=reason or ("shadow" if event["shadow"] else None),
        proof=proof,
    )


def compare(series, expected, actual, event):
    if expected == actual:
        return True
    key = next(
        k
        for k in sorted(set(expected) | set(actual))
        if k not in expected or k not in actual or expected[k] != actual[k]
    )
    series["mismatch"] = dict(
        start=key,
        actual=actual.get(key),
        expected=expected.get(key),
        policy=event["policy"],
        clock=event["at"],
        feed="iex",
    )
    block(series, "reference mismatch", "quarantined")
    return False


def apply_market(series, symbol, rows, event, seq, output):
    at = instant(event["at"])
    p = event["spec"]
    recovering = event["kind"] == "snapshot"
    day = at.astimezone(EAST).date()
    if series.get("session") and series["session"] != str(day):
        series.clear()
        series.update(fresh())
    series["session"] = str(day)
    bars = series["bars"]
    old_high = series.get("watermark", "")
    if recovering:
        if old_high and old_high > event["through"]:
            block(series, "incomplete overlap", "quarantined")
            return
        # Only a complete authoritative overlap can replace tentative live arrivals.
        for key in series["buffer"]:
            if key > event["through"]:
                block(series, "snapshot behind buffered tail", "quarantined")
                return
        series.update(buffer={})
    elif series.get("gap"):
        for item in rows:
            series["buffer"][item["start"]] = item["digest"]
        if len(series["buffer"]) > BUFFER:
            series["dropped"] += len(series["buffer"])
            series["buffer"].clear()
            block(series, "buffer overflow · rebuild from open", "quarantined")
        return
    changed = False
    for item in rows:
        key = item["start"]
        old = bars.get(key)
        if old and old["digest"] == item["digest"]:
            series["duplicates"] += 1
            continue
        if not recovering and (
            (
                old
                and (item["kind"] != "u" or old["kind"] != "b" or key <= series.get("audited", ""))
            )
            or (not old and item["kind"] == "u")
        ):
            block(series, "ambiguous revision · snapshot required", "quarantined")
            return
        changed = True
        bars[key] = dict(
            close=item["close"],
            digest=item["digest"],
            kind=item["kind"],
            seq=seq,
            revision=old["revision"] + 1 if old else 1,
            supersedes=old["seq"] if old else None,
        )
        series["settings"].setdefault(key, [p["drop_bp"], p["reset_bp"], p["cooldown"]])
    if not changed and not recovering:
        return
    if not bars:
        block(series, "missing history")
        return
    high = max(bars)
    start = session_open(day)
    if min(bars) != iso(start) or (instant(high) - start) // MIN + 1 != len(bars):
        block(series, "missing interval")
        return
    prices = {k: v["close"] for k, v in bars.items()}
    if recovering and (
        set(prices) != set(event["truth"])
        or any(
            v is not None
            and (not isinstance(v, str) or not v.replace(".", "", 1).isdigit() or Decimal(v) <= 0)
            for v in event["truth"].values()
        )
    ):
        block(series, "reference coverage mismatch", "quarantined")
        series["mismatch"] = dict(clock=event["at"], reason="reference coverage mismatch")
        return
    actual = windows(prices, series["settings"])
    expected = reference(event["truth"] if recovering else prices, series["settings"])
    if not compare(series, expected, actual, event):
        return
    if recovering and event["truth"] != prices:
        compare(series, event["truth"], prices, event)
        return
    if recovering:
        series["audited"] = event["through"]
    if series.pop("gap", None):
        series["recoveries"] += 1
    series.pop("mismatch", None)
    series.pop("retry", None)
    series.update(
        watermark=high,
        last=actual[high],
        status="healthy" if actual[high][0] else "warming",
        reason=None if actual[high][0] else "need six consecutive closes",
        verified=seq,
    )
    output["features"][symbol] = digest(actual)
    episodes = series["episodes"]
    for key, (valid, _, active, action) in actual.items():
        old = episodes.get(key)
        crossing = action in ("crossing", "cooldown")
        if not crossing and not old:
            continue
        end = instant(key) + MIN
        six = [iso(end - i * MIN) for i in range(6, 0, -1)]
        proof = dict(
            rule="downside/1",
            start=key,
            end=iso(end),
            bars=[dict(start=k, **bars[k]) for k in six],
            action=action,
            active=active,
            settings=series["settings"][key],
            verified=seq,
            source="Alpaca fixture · IEX · raw USD · closed, revisable",
            age_seconds=int((at - end).total_seconds()),
        )
        if valid:
            proof["percent"] = str((Decimal(prices[key]) / Decimal(prices[six[0]]) - 1) * 100)
        signature = digest([prices[six[0]], prices[key], action, valid])
        if old and (signature == old["signature"] or (not crossing and not old["crossing"])):
            continue
        kind = ("update" if crossing else "withdrawal") if old else "original"
        reason = None
        if not old:
            if recovering or key != high or key <= old_high:
                reason = "coverage blocked · historical"
            elif action == "cooldown":
                reason = "cooldown"
        elif recovering:
            reason = "reconstruction"
        elif old["withdrawn"]:
            reason = "cooldown"
        expires = min(market.close(day), (at if old else end) + timedelta(seconds=p["validity"]))
        a = alert(
            event,
            symbol + "-" + str(int(end.timestamp())),
            kind,
            symbol,
            expires,
            proof,
            reason,
            old,
        )
        output["alerts"].append(a)
        episodes[key] = dict(
            observed=a["observed"],
            id=a["id"],
            revision=a["revision"],
            signature=signature,
            crossing=crossing,
            withdrawn=kind == "withdrawal" or bool(old and old["withdrawn"]),
        )


def project(state, event, seq):
    output: dict = dict(alerts=[], features={})
    instruments = state.setdefault("series", {})
    kind = event["kind"]
    if kind == "filing":
        facts = event["facts"]
        state["research"] = facts["status"]
        if facts["status"] == "reversal" and facts["source_id"] not in state.setdefault(
            "filings", []
        ):
            state["filings"].append(facts["source_id"])
            expiry = instant(facts["at"]) + timedelta(hours=24)
            output["alerts"].append(
                alert(
                    event,
                    facts["source_id"],
                    "reversal",
                    "SEC",
                    expiry,
                    facts,
                    "policy changed" if event.get("pre_edit") else None,
                )
            )
        return output
    if kind == "disconnect":
        state["lost"] = state.get("lost", 0) + event.get("lost", 0)
    for symbol in event["scope"]:
        series = instruments.setdefault(symbol, fresh())
        if kind == "connecting":
            series["status"] = "connecting"
        elif kind == "connected":
            series["status"] = "uncertain" if series.get("gap") else "warming"
        elif kind in ("bars", "snapshot"):
            rows = [r for r in event["rows"] if r["symbol"] == symbol]
            if rows or kind == "snapshot":
                apply_market(series, symbol, rows, event, seq, output)
        elif kind in ("disconnect", "gap", "quarantined", "repairing", "reconciling"):
            block(series, event["reason"], "uncertain" if kind in ("disconnect", "gap") else kind)
            series["gap"]["through"] = event["at"]
            if event.get("retry"):
                series["retry"] = event["retry"]
    # A frame for another instrument also advances the simulated feed clock.
    # An unresolved interval is not evidence of a transport disconnect.
    if kind in ("bars", "heartbeat", "miss"):
        now = instant(event["at"])
        day = now.astimezone(EAST).date()
        if market.is_session(day) and session_open(day) <= now:
            end = min(now, market.close(day))
            for series in instruments.values():
                if series.get("gap"):
                    continue
                last = (
                    instant(series["watermark"]) + MIN
                    if series.get("watermark")
                    else session_open(day)
                )
                if end - last >= 2 * MIN:
                    if kind == "bars":
                        # Different symbols can arrive in separate frames at the
                        # same instant. Hold dispatch until caught up or checked.
                        series.update(status="uncertain", reason="two missed minutes")
                    else:
                        block(series, "two missed minutes")
    return output
