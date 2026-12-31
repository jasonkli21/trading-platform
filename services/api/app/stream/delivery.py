"""A transactional receiver on loopback. Acknowledgments are independent owner actions."""

from datetime import timedelta

from ..core import clean, digest, encode, iso
from ..paper.journal import require
from .journal import control, policy, transaction, writer
from .policy import blocked
from .wire import instant


def decide(a, ctx):
    if ctx["superseded"]:
        return "suppressed", "superseded"
    if a["policy"] != ctx["revision"]:
        return "suppressed", "policy changed"
    if ctx["expired"]:
        return "expired", "expired"
    if ctx.get("slow"):
        return "suppressed", "foreground unavailable"
    if ctx["gap"] and a["symbol"] != "SEC":
        return "suppressed", "coverage blocked"
    if ctx.get("cooldown"):
        return "suppressed", "cooldown"
    if a["previous"] and not ctx["delivered"] and not ctx.get("replacement"):
        return "suppressed", "hidden original"
    reason = blocked(ctx["spec"], instant(ctx["at"]), a["symbol"], a["critical"])
    if reason:
        return "suppressed", reason
    if ctx["outcome"] == "unknown":
        return "uncertain", "unknown"
    if ctx["outcome"] == "rejected":
        return "failed", "receiver refused"
    return "accepted", None


def dispatch(db, channel, ident=None, outcome="ok"):
    require(
        channel in ("foreground", "capture") and outcome in ("ok", "unknown", "rejected"),
        "Local receiver only",
    )
    writer(db)
    c = control(db)
    if not c or c["mode"] != "interactive" or c["projected"] != c["head"]:
        return []
    spec = policy(db, c["policy"])
    research_clock = db.check(db.settings)["simulated"]
    rows = db.all(
        """select a.*,i.generation,i.received,s.decided,clock_timestamp() wall,
        exists(select 1 from stream_input z where z.seq>a.seq and z.body->>'kind'='snapshot'
               and z.body->'scope' ? (a.body->>'symbol')) repaired,
        exists(select 1 from stream_alert x where x.previous=a.id) superseded,
        exists(select 1 from stream_alert x join stream_intent y using(id)
               where x.episode=a.episode and x.revision<a.revision and y.status='accepted') delivered
        from stream_alert a join stream_intent d using(id) join stream_input i using(seq) join stream_step s using(seq)
        where d.status in ('queued','failed') and d.channel=:ch and
        (a.id=:id or (cast(:id as text) is null and (:ch='capture' or a.deadline<=clock_timestamp() or s.decided<=clock_timestamp()-interval '5 seconds'
        or cast(a.body->>'expires' as timestamptz)<=:clock)))
        order by a.position limit 32""",
        ch=channel,
        id=ident,
        clock=c["clock"],
    )
    accepted = []
    for r in rows:
        a = r["body"]
        item = c["state"].get("series", {}).get(a["symbol"], {})
        at = max(c["clock"], instant(a["observed"]) + max(timedelta(), r["wall"] - r["received"]))
        if a["symbol"] == "SEC" and research_clock:
            at = max(at, research_clock)
        ctx = clean(
            dict(
                spec=spec,
                revision=c["policy"],
                at=iso(at),
                boundary=c["head"],
                slow=channel == "foreground" and r["wall"] - r["decided"] >= timedelta(seconds=5),
                expired=at >= instant(a["expires"]) or r["wall"] >= r["deadline"],
                gap=not c["connected"]
                or r["generation"] != c["generation"]
                or item.get("status") == "uncertain"
                or r["repaired"]
                or bool(item.get("gap")),
                delivered=r["delivered"],
                superseded=r["superseded"],
                outcome=outcome,
            )
        )
        if a["kind"] == "update":
            # If the original is still in flight, present only the corrected
            # crossing, within the original permission and both deadlines.
            origin = db.one(
                """
                select o.body, o.deadline, i.generation, s.decided, d.status, d.reason,
                    p.body->>'observed' prior,
                    exists(select 1 from stream_alert x join stream_intent y using(id)
                      where x.episode=o.episode and y.status='uncertain') uncertain
                from stream_alert o join stream_intent d using(id)
                join stream_input i using(seq) join stream_step s using(seq)
                join stream_alert p on p.id=:prev
                where o.episode=:episode and o.revision=1""",
                prev=a["previous"],
                episode=a["episode"],
            )
            if r["delivered"]:
                ctx["cooldown"] = instant(a["observed"]) - instant(origin["prior"]) < timedelta(
                    minutes=spec["cooldown"]
                )
            else:
                ctx["replacement"] = (
                    not origin["uncertain"]
                    and (
                        origin["status"] in ("queued", "failed") or origin["reason"] == "superseded"
                    )
                    and origin["generation"] == c["generation"]
                    and origin["body"]["policy"] == c["policy"]
                    and a["proof"]["action"] == "crossing"
                    and at < instant(origin["body"]["expires"])
                    and r["wall"] < origin["deadline"]
                    and (
                        channel != "foreground"
                        or r["wall"] - origin["decided"] < timedelta(seconds=5)
                    )
                )
        status, reason = decide(a, ctx)
        if status == "accepted":
            accepted.append(a["id"])
        for step in [status] if status in ("expired", "suppressed") else ["attempted", status]:
            db.run(
                """insert into stream_attempt(id,status,reason,context,digest)
                      values(:id,:s,:r,cast(:c as jsonb),:d)""",
                id=a["id"],
                s=step,
                r=reason,
                c=encode(ctx),
                d=digest([a["id"], step, reason, ctx]),
            )
        db.run(
            """update stream_intent set status=:s,reason=:r,changed=clock_timestamp() where id=:id""",
            s=status,
            r=reason,
            id=a["id"],
        )
    return accepted


def drain(engine, s, limit=32):
    from .journal import once

    for _ in range(limit):
        if not once(engine, s):
            break
    with transaction(engine, s) as db:
        dispatch(db, "foreground")
        return dispatch(db, "capture")
