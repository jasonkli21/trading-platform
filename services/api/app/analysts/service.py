"""Serialized owner commands, one-shot recordings and fenced publication."""

import os
from contextlib import contextmanager
from datetime import timedelta
from time import monotonic

from sqlalchemy import make_url

from ..config import latest
from ..core import DB, clean, digest, encode, utc
from ..history.intake import allowed
from ..integrations.policy import need
from ..review import extraction, history
from ..review.targeted import CLAIMS
from ..strategies.service import enabled
from . import recordings as rec
from .analysis import analyze, render
from .evidence import changes, follow_up, inventory, weekly


class AnalystDB(DB):
    """Bind the private object root to the same connection as the authorized snapshot."""

    def __init__(self, c, s):
        super().__init__(c)
        self.settings = s


def guard(db, s, write=False):
    db.check(s)
    url = make_url(s.url)
    name = db.one("select current_database() n")["n"]
    need(
        s.mode in ("demo", "test")
        and not s.hosted
        and s.role in ("api", "verify")
        and name == url.database
        and url.host in ("127.0.0.1", "localhost", "::1")
        and not url.query
        and (
            name
            in (
                "weekly_demo",
                "review_demo",
                "research_browser_demo",
                "history_demo",
                "analyst_demo",
            )
            or (s.mode == "test" and name.endswith("_test"))
            or (
                not write
                and s.role == "verify"
                and name.startswith("restore_")
                and name.endswith("_demo")
            )
        )
        and all(
            not e.get("K_SERVICE")
            and e.get("HOSTED") != "1"
            and not e.get("PGSERVICE")
            and e.get("PGHOSTADDR") in (None, "", "127.0.0.1", "::1")
            and e.get("MODE", s.mode) == s.mode
            and e.get("ROLE", "api") in ("api", s.role)
            for e in (s.env, os.environ)
        ),
        "Isolated analyst workspace required",
    )
    if write:
        need(s.role == "api", "Read-only role")
        enabled(s)


@contextmanager
def session(engine, s, write=False):
    with engine.begin() as c:
        db = AnalystDB(c, s)
        if write:
            db.lock()
        else:
            db.run("set transaction isolation level repeatable read,read only")
        guard(db, s, write)
        yield db
        guard(db, s, write)


def policy(db):
    row = db.one("select *, (select owner::text from strategy_scope) owner from analyst_policy")
    need(row and row["version"] == "fixture/1", "Policy incompatible")
    for k in ("store", "process", "display"):
        allowed(row, k)
    return row


def packet(db: AnalystDB, rev):
    p = policy(db)
    work = weekly(db, rev, p["rights"], db.settings)
    return work | dict(
        change=changes(db, work, db.settings),
        progress=follow_up(work),
        workspace=p["owner"],
        policy=p["version"],
    )


def check_active(db, p):
    for field in ("question", "watch"):
        row = latest(db, p["scope"][field], history.now(db))
        need(row and not row["spec"]["paused"], "Question or watch paused")


def stamp(db, p):
    last = history.head(db, "investigate", "suppliers")
    return digest(
        [p, last.get("digest"), db.all("select id,rev from version order by id,rev"), policy(db)]
    )


def preview(db, rev):
    p = packet(db, rev)
    last = db.one("select coalesce(max(id),0) id from analyst_job")["id"]
    return digest([stamp(db, p), last])


def job(db, ident):
    row = db.one("select *,lease<=clock_timestamp() expired from analyst_job where id=:i", i=ident)
    need(row, "Unknown analysis")
    return row


def command(engine, s, key, expected, rev, mode="off", cancel=None):
    request = digest([expected, rev, mode, cancel])
    with session(engine, s, True) as db:
        prior = db.one("select * from analyst_command where key=:k", k=key)
        if prior:
            need(prior["request"] == request, "Command key conflict")
            return prior["job"]
        if cancel:
            j = job(db, cancel)
            need(
                j["preview"] == expected and j["state"] in ("queued", "running"),
                "Stale cancellation",
            )
            db.run("update analyst_job set state='cancelled',lease=null where id=:i", i=cancel)
            ident = cancel
        else:
            check_active(db, packet(db, rev))
            need(
                mode in ("off", "recorded", "reject") and preview(db, rev) == expected,
                "Stale preview",
            )
            need(
                not db.one("select id from analyst_job where state in ('queued','running')"),
                "Finish the open run",
            )
            ident = db.one(
                """insert into analyst_job(revision,preview,mode,state,inputs)
                values(:r,:p,:m,'queued',:h) returning id""",
                r=rev,
                p=expected,
                m=mode,
                h=stamp(db, packet(db, rev)),
            )["id"]
        db.run("insert into analyst_command values(:k,:r,:i)", k=key, r=request, i=ident)
        return ident


def fenced(db, j):
    active = job(db, j["id"])
    need(
        active["state"] == "running" and not active["expired"] and active["fence"] == j["fence"],
        "Analysis lease lost",
    )
    p = packet(db, j["revision"])
    check_active(db, p)
    need(stamp(db, p) == j["inputs"], "Evidence changed. Cancel and preview again.")
    return p


def request(p, name):
    fields = []
    for x in p["items"]:
        if x["role"] in ("supplier", "customer") and x.get("quote") in CLAIMS:
            fields.append({k: x[k] for k in ("ref", "role", "quote", "period")})
    return rec.build(name, rec.Task.EVENT, fields)


def proposals(p):
    return [a["proposal"] for a in analyze(p) if a["analyst"] == "news" and a["proposal"]]


def audit(db, p, negative):
    content = rec.content(p, rec.Task.EVENT, negative)
    a = db.one(
        """select a.*,r.provider,r.model,r.account,r.investigation,r.maximum,r.status,r.consumed,r.at,r.retry_at
      from analyst_attempt a join extraction_reservation r using(key) where content=:c""",
        c=content,
    )
    if not a:
        for name in ("groq", "cloudflare"):
            key = digest([content, request(p, name).body.hex()])
            need(
                not db.one("select key from extraction_reservation where key=:k", k=key),
                "Attempt record missing",
            )
        return None
    d = a["decision"]
    need(
        a["provider"] in ("groq", "cloudflare")
        and a["model"] == rec.MODEL
        and a["account"] == "fixture-only"
        and a["investigation"] == p["investigation"]
        and a["key"] == digest([content, request(p, a["provider"]).body.hex()])
        and a["maximum"] == request(p, a["provider"]).maximum
        and a["checksum"] == digest([a["key"], a["job"], d, a["at"], a["consumed"], a["retry_at"]])
        and d["provider"] == a["provider"]
        and d["reason"] == a["status"]
        and (d["proposal"] in proposals(p) if d["reason"] == "accepted" else d["proposal"] is None),
        "Recording integrity failed",
    )
    receipts = db.all("select * from analyst_receipt where key=:k order by stage", k=a["key"])
    original = result("reserved", a["provider"], None, d["skipped"])
    need(
        len(receipts) == (1 if a["status"] == "reserved" else 2)
        and receipts[0]["stage"] == "reserved"
        and receipts[0]["decision"] == original
        and receipts[0]["checksum"] == digest([a["key"], a["job"], original, a["at"], None, None])
        and receipts[-1]["checksum"] == a["checksum"]
        and receipts[-1]["decision"] == d,
        "Attempt receipt changed",
    )
    return a


def result(reason, provider="", proposal=None, skipped=None):
    return dict(
        reason=reason, provider=provider, proposal=proposal, skipped=skipped or [], cached=False
    )


def reserve(db, j, p, negative):
    if (
        p["origin"] != "synthetic"
        or p["schema"] != "weekly/1"
        or p["rights"].get("model") is not True
        or not proposals(p)
    ):
        return result("ineligible")
    at = utc()
    proof = policy(db)["proof"]
    cached = audit(db, p, negative)
    if cached:
        d = cached["decision"]
        if d["reason"] == "reserved":
            return result("uncertain", cached["provider"])
        if not extraction.eligible(rec.profile(cached["provider"], proof), at):
            return result("unavailable", skipped=[cached["provider"] + " · proof unavailable"])
        return d | dict(cached=True)
    skipped = []
    for name in ("groq", "cloudflare"):
        req = request(p, name)
        profile = rec.profile(name, proof)
        if not extraction.eligible(profile, at):
            skipped.append(name + " · proof unavailable")
            continue
        windows = extraction.windows(db, profile, at, p["investigation"])
        reason = next(
            (k for k, v in windows["remaining"].items() if v < req.maximum.get(k, 1)), None
        )
        if windows["retry"] and windows["retry"] > at:
            reason = "cooldown until " + windows["retry"].isoformat()
        if reason:
            skipped.append(name + " · " + reason)
            continue
        content = rec.content(p, req.task, negative)
        key = digest([content, req.body.hex()])
        d = result("reserved", name, None, skipped)
        db.run(
            """insert into extraction_reservation(key,investigation,provider,account,model,at,maximum,status)
          values(:k,:i,:n,:a,:m,:t,cast(:b as jsonb),'reserved')""",
            k=key,
            i=p["investigation"],
            n=name,
            a=profile.account,
            m=profile.model,
            t=at,
            b=encode(req.maximum),
        )
        db.run(
            "insert into analyst_attempt values(:k,:j,:c,cast(:d as jsonb),:h)",
            k=key,
            j=j["id"],
            c=content,
            d=encode(d),
            h=digest([key, j["id"], d, at, None, None]),
        )
        return key, req, at, skipped
    return result("unavailable", skipped=skipped)


def dispatch(engine, s, j):
    negative = j["mode"] == "reject"
    with session(engine, s, True) as db:
        p = fenced(db, j)
        action = reserve(db, j, p, negative)
    if isinstance(action, dict):
        return action
    key, req, at, skipped = action
    with session(engine, s) as db:
        fenced(db, j)
        need(
            extraction.eligible(rec.profile(req.provider, policy(db)["proof"]), utc()),
            "Profile expired",
        )
    usage = proposal = retry = None
    reason = "invalid"
    started = monotonic()
    try:
        code, raw, hint = rec.send(req, negative)
        if code == 429:
            reason = "throttled"
            retry = utc() + timedelta(seconds=max(60, min(86400, hint if type(hint) is int else 0)))
        elif monotonic() - started > req.deadline:
            reason = "timeout"
        elif code == 200:
            reason, proposal, usage = rec.parse(req, raw, proposals(p))
    except TimeoutError:
        reason = "timeout"
    except (ValueError, TypeError, IndexError, KeyError, AttributeError, RecursionError):
        pass
    d = result(reason, req.provider, proposal, skipped)
    with session(engine, s, True) as db:
        fenced(db, j)
        need(
            db.one(
                """update extraction_reservation set status=:s,consumed=cast(:u as jsonb),retry_at=:r
          where key=:k and status='reserved' returning key""",
                k=key,
                s=reason,
                u=encode(usage) if usage else None,
                r=retry,
            ),
            "Already settled",
        )
        db.run(
            "update analyst_attempt set decision=cast(:d as jsonb),checksum=:h where key=:k",
            k=key,
            d=encode(d),
            h=digest([key, j["id"], d, at, usage, retry]),
        )
    return d


def run(engine, s, ident):
    with session(engine, s, True) as db:
        j = job(db, ident)
        if j["state"] == "published":
            return ident
        need(j["state"] == "queued" or j["expired"], "Not claimable")
        j = db.one(
            """update analyst_job set state='running',lease=clock_timestamp()+interval '30 seconds',
          fence=fence+1 where id=:i returning *""",
            i=ident,
        )
        fenced(db, j)
    d = dispatch(engine, s, j) if j["mode"] != "off" else result("off")
    with session(engine, s, True) as db:
        p = fenced(db, j)
        if d["provider"]:
            check_decision(db, p, j, d)
        body = clean(dict(packet=p, generated=utc(), decision=d, cards=render(p, d["proposal"])))
        db.run(
            "insert into analyst_note values(:i,cast(:b as jsonb),:h)",
            i=ident,
            b=encode(body),
            h=digest([ident, body]),
        )
        db.run("update analyst_job set state='published',lease=null where id=:i", i=ident)
    return ident


def check_decision(db, p, j, d):
    a = audit(db, p, j["mode"] == "reject")
    need(
        a
        and (
            (
                d["reason"] == "uncertain"
                and a["status"] == "reserved"
                and d == result("uncertain", a["provider"])
            )
            or d == a["decision"] | dict(cached=d["cached"])
        ),
        "Recording changed",
    )


def replay(db, ident):
    j = job(db, ident)
    row = db.one("select * from analyst_note where job=:i", i=ident)
    need(
        row and j["state"] == "published" and digest([ident, row["body"]]) == row["checksum"],
        "Note integrity failed",
    )
    b = row["body"]
    p = packet(db, j["revision"])
    need(p == b["packet"], "Citations changed")
    d = b["decision"]
    if d["provider"]:
        check_decision(db, p, j, d)
    need(b["cards"] == render(p, d["proposal"]), "Rendering changed")
    return b


def tick(engine, s):
    with session(engine, s) as db:
        enabled(s)
        active = db.one(
            "select id,lease<=clock_timestamp() expired,state from analyst_job where state in ('running','queued')"
        )
        if active:
            if active["state"] == "running" and not active["expired"]:
                return None
            ident = active["id"]
        else:
            rows = inventory(db, history.now(db))
            if not rows:
                return None
            rev = rows[-1]["rev"]
            if db.one("select id from analyst_job where revision=:r and state='published'", r=rev):
                return None
            token = preview(db, rev)
            ident = None
    if not ident:
        ident = command(engine, s, "tick-" + token, token, rev)
    return run(engine, s, ident)


def availability(db):
    at = utc()
    current = policy(db)
    lines = []
    for name in ("groq", "cloudflare"):
        profile = rec.profile(name, current["proof"])
        info = extraction.windows(db, profile, at, "")
        remaining = info["remaining"]
        if current["rights"].get("model") is not True:
            reason = "model processing denied"
        elif not extraction.eligible(profile, at):
            reason = "fixture proof expired or unavailable"
        elif info["retry"] and info["retry"] > at:
            reason = f"cooldown until {info['retry'].isoformat()}"
        else:
            reason = next(
                (f"{k} exhausted" for k, v in remaining.items() if v <= 0), "recorded only"
            )
        lines.append(
            f"{name} · {reason} · {remaining['requests']} requests and {remaining['tokens']} tokens remaining"
            + (f" · {remaining['neurons']} neurons" if name == "cloudflare" else "")
        )
    return lines
