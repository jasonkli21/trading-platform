"""Read-only replay of original knowledge. Historical repair uses reference.py separately."""

from ..core import digest, iso
from ..paper.journal import require
from .delivery import decide
from .filings import observation
from .journal import control, deadline, receipt
from .projection import project
from .reference import check_effects


def verify(db):
    c = control(db)
    if not c:
        require(not db.one("select rev from stream_policy limit 1"), "Missing stream control")
        return 0
    require(c["projected"] == c["head"], "Incomplete stream queue")
    policies: dict = {}
    boundaries: dict = {}
    research: dict = {}
    for row in db.all("select * from stream_policy order by rev"):
        rev = row["rev"]
        boundaries[rev] = row["boundary"]
        research[rev] = row["thesis_boundary"]
        fields = [rev, row["boundary"], row["spec"]]
        if research[rev] is not None:
            fields.append(research[rev])
        require(
            rev == len(policies) + 1 and row["digest"] == digest(fields),
            "Policy mismatch",
        )
        policies[rev] = row["spec"]
    require(len(policies) == c["policy"], "Policy tail mismatch")
    state: dict = {}
    history: dict = {}
    generation = 1
    thesis = research.get(1)
    connected = False
    last_clock = None
    alerts: dict = {}
    superseded: dict = {}
    blocked_at: dict = {}
    last_audit: dict = {}
    generations: dict = {}
    n = 0
    for row in db.run("""select i.*,s.digest proof,s.result,s.visible,s.decided from stream_input i
                         left join stream_step s using(seq) order by seq""").mappings():
        n += 1
        event = receipt(row, policies[row["policy"]])
        error = f"IEX divergence at receipt {n} policy {row['policy']} clock {event['at']}"
        require(row["seq"] == n and row["visible"] and row["visible"] <= row["decided"], error)
        require(
            boundaries[row["policy"]] < n <= boundaries.get(row["policy"] + 1, c["head"])
            and row["generation"] == generation + int(event["kind"] == "connecting")
            and event["shadow"] == (c["mode"] == "shadow")
            and (not last_clock or event["at"] >= last_clock),
            error,
        )
        generation = row["generation"]
        last_clock = event["at"]
        if event["kind"] == "connected":
            require(event["scope"] == c["symbols"], error)
            connected = True
        if event["kind"] == "disconnect":
            connected = False
            generation += 1
        if event["kind"] in ("bars", "snapshot"):
            require(connected, error)
        if event["kind"] == "filing":
            facts = event["facts"]
            src = db.one("select * from thesis where id=:i", i=facts["claim"])
            require(src and facts == observation(db, src), error)
            if thesis is not None:
                require(
                    src["seq"] > thesis
                    and event["pre_edit"] == (src["seq"] <= research[row["policy"]]),
                    error,
                )
                thesis = src["seq"]
        tail = row["result"].get("tail")
        if tail:
            require(event["kind"] == "snapshot" and n < tail <= c["head"], error)
            event = dict(event, kind="quarantined", reason="tail changed · retry")
        result = project(state, event, n)
        if tail:
            result["tail"] = tail
        require(result == row["result"] and row["proof"] == digest([n, result, state]), error)
        check_effects(history, event, result, error)
        generations[n] = generation
        if event["kind"] == "snapshot":
            last_audit[event["scope"][0]] = n
        blocked_at[n] = {
            symbol: (
                not connected or bool(item.get("gap")) or item["status"] == "uncertain",
                last_audit.get(symbol, 0),
            )
            for symbol, item in state["series"].items()
        }
        for a in result["alerts"]:
            if a["previous"]:
                superseded[a["previous"]] = n
            alerts[a["id"]] = (n, a, deadline(a, row["received"]))

    require(
        generation == c["generation"]
        and (thesis is None or thesis == c["thesis"])
        and connected == c["connected"]
        and (not n or last_clock == iso(c["clock"])),
        "Connection or clock mismatch",
    )
    require(n == c["head"] and state == c["state"], "Stream cursor or state mismatch")
    for name, item in state.get("series", {}).items():
        require("mismatch" not in item, f"{name} reference mismatch {item.get('mismatch')}")
    last: dict = {}
    delivered: set = set()
    for attempt in db.all("select * from stream_attempt order by n"):
        ident = attempt["id"]
        step, reason, ctx = attempt["status"], attempt["reason"], attempt["context"]
        require(attempt["digest"] == digest([ident, step, reason, ctx]), "Attempt mismatch")
        require(
            ident in alerts
            and ctx["spec"] == policies[ctx["revision"]]
            and alerts[ident][0] <= ctx["boundary"] <= n,
            "Invalid attempt boundary",
        )
        if step == "accepted":
            seq, alert, _ = alerts[ident]
            boundary = ctx["boundary"]
            require(
                superseded.get(ident, n + 1) > boundary and alert["policy"] == ctx["revision"],
                "Superseded acceptance",
            )
            if alert["symbol"] != "SEC":
                blocked, audit = blocked_at[boundary][alert["symbol"]]
                require(
                    not blocked and audit <= seq and generations[seq] == generations[boundary],
                    "Stale acceptance",
                )
            if alert["previous"] and alert["episode"] not in delivered:
                origin = alerts[alert["episode"] + "/1"][1]
                require(
                    alert["kind"] == "update"
                    and ctx.get("replacement")
                    and not origin["reason"]
                    and origin["policy"] == alert["policy"]
                    and ctx["at"] < origin["expires"],
                    "Hidden original",
                )
            delivered.add(alert["episode"])
        previous = last.get(ident, ("queued", None))[0]
        require(
            previous in ("queued", "failed", "attempted") and not alerts[ident][1]["reason"],
            "Invalid retry",
        )
        if step != "attempted":
            require(
                (previous == "attempted") == (step in ("accepted", "failed", "uncertain")),
                "Missing attempt",
            )
            require((step, reason) == decide(alerts[ident][1], ctx), "Dispatch mismatch")
        last[ident] = (step, reason)
    for r in db.all("select * from stream_alert join stream_intent using(id) order by position"):
        seq, a, expiry = alerts.pop(r["id"])
        require(
            r["body"] == a
            and r["seq"] == seq
            and r["deadline"] == expiry
            and all(r[k] == a[k] for k in ("episode", "previous", "revision", "channel")),
            "Alert mismatch",
        )
        status, reason = last.get(a["id"], ("suppressed" if a["reason"] else "queued", a["reason"]))
        if status in ("queued", "failed") and a["policy"] != c["policy"]:
            status, reason = "suppressed", "policy changed"
        require((status, reason) == (r["status"], r["reason"]), "Intent mismatch")
    require(not alerts, "Missing alert")
    return n
