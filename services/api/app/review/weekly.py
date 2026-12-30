"""The original cutoff is fixed. A correction adds a dated addendum, never replaces the snapshot."""

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from ..config import enqueue
from ..core import PACIFIC, clean, iso
from ..delivery import notify
from ..paper.jobs import wall
from .history import events, head, identity, instant, now


def saturday(day):
    return datetime.combine(day, time(9), PACIFIC).astimezone(UTC)


def slots(start, through):
    day = start.astimezone(PACIFIC).date()
    day += timedelta(days=(5 - day.weekday()) % 7)
    if saturday(day) < start:
        day += timedelta(days=7)
    while saturday(day) <= through:
        yield saturday(day - timedelta(days=7)), saturday(day)
        day += timedelta(days=7)


def score(claims, results, cut):
    counts = dict(correct=0, incorrect=0, unresolved=0, abstained=0, revised=0, unscorable=0)
    for claim in claims:
        c = claim["body"]
        labels = [
            r
            for r in results
            if r["name"] == claim["name"]
            and instant(claim["at"]) < instant(r["at"]) <= cut
            and instant(r["at"]) >= instant(c["due"])
            and r["body"]["source"] == c["resolver"]
        ]
        counts["revised"] += int(len(labels) > 1)
        if instant(claim["confirmed"]) >= instant(c["due"]) or claim.get("rev", 1) != 1:
            counts["unscorable"] += 1
        elif c["prediction"] is None:
            counts["abstained"] += 1
        elif instant(c["due"]) > cut:
            counts["unresolved"] += 1
        elif not labels or labels[-1]["body"]["value"] is None:
            counts["unscorable"] += 1
        else:
            counts[
                "correct" if c["prediction"] == labels[-1]["body"]["value"] else "incorrect"
            ] += 1
    resolved = counts["correct"] + counts["incorrect"]
    return dict(
        **counts,
        resolved=resolved,
        accuracy=str(Decimal(counts["correct"]) * 100 / resolved) if resolved else None,
    )


def snapshot(db, start, previous, cut):
    known = db.visible_through(cut)

    def window(kind):
        return [r for r in events(db, kind, known) if previous < r["confirmed"] <= cut]

    books = {r["name"]: r for r in window("book")}
    claims = events(db, "prediction", known)
    labels = events(db, "label", known)
    gaps = [r["body"]["reason"] for r in window("gap")]
    runs = events(db, "investigate", known)
    if not runs:
        gaps.append("No initial investigation available")
    else:
        due = runs[-1]["body"]["output"]["next_check"]
        if due and instant(due) <= cut:
            gaps.append("Investigation overdue since " + due)
    completed = {r["body"]["inputs"]["source"] for r in events(db, "screen", known)}
    for tape in window("tape"):
        if tape["digest"] not in completed:
            gaps.append("Screen unavailable · " + tape["name"])
    for claim in claims:
        if (
            previous < instant(claim["body"]["due"]) <= cut
            and score([clean(claim)], clean(labels), cut)["unscorable"]
        ):
            gaps.append("No scorable independent label · " + claim["body"]["claim"])
    return clean(
        dict(
            name=iso(cut),
            engine=identity(),
            start=max(start, previous),
            known=known,
            runs=[dict(ref=r["digest"], **r["body"]["output"]) for r in window("investigate")],
            screens=[dict(ref=r["digest"], **r["body"]["output"]) for r in window("screen")],
            books=[
                dict(portfolio=k, rev=r["rev"], ref=r["digest"], **r["body"]["result"])
                for k, r in books.items()
            ],
            claims=claims,
            labels=labels,
            changes=bool(window("prediction") or window("label")),
            gaps=gaps,
            decisions=db.all(
                """select p.id,p.at,p.expires,p.session,p.rev,p.digest,
                 coalesce(d.choice,case when p.expires<=:cut then 'silence' else 'pending' end) choice,
                 d.confirmed,d.body from proposal p
                 join review_event seen on seen.kind='seen' and seen.name='proposal/' || p.id::text
                 left join lateral (
                  select d.*,greatest(v.confirmed,s.at) confirmed from decision d join paper_visibility v using(stamp)
                  join review_event s on s.kind='seen' and s.name='decision/' || d.proposal::text || '/' || d.seq::text
                  where d.proposal=p.id and v.confirmed<=:cut and s.at<=:cut order by d.seq desc limit 1
                 ) d on true where greatest(p.at,seen.at)<=:cut and (greatest(p.at,seen.at)>:prior or d.confirmed>:prior
                   or (p.expires>:prior and p.expires<=:cut)) order by p.at,p.id""",
                cut=known,
                prior=previous,
            ),
            trials=db.all(
                """select r.id,r.trial,p.at,p.summary->>'verdict' verdict,
            p.summary->'comparisons' comparisons,p.digest from paper_run r join paper_result p on p.run=r.id
            join review_event s on s.kind='seen' and s.name='result/' || r.id::text
            where greatest(p.at,s.at)>:prior and greatest(p.at,s.at)<=:cut order by p.at,r.id""",
                cut=known,
                prior=previous,
            ),
            reports=db.all(
                """select id,cutoff,r.digest,artifact->>'status' status from report r
                join review_event s on s.kind='seen' and s.name='report/' || r.id::text
                where greatest(created,s.at)>:p and greatest(created,s.at)<=:cut order by cutoff""",
                p=previous,
                cut=known,
            ),
            correction=None,
            previous=None,
        )
    )


def schedule(db, at):
    roots = events(db, "coverage", at)
    if not roots:
        return
    start = roots[0]["confirmed"]
    budget = 32
    for prev, cut in slots(start, at):
        name = iso(cut)
        last = head(db, "weekly", name)
        if last:
            original = last["body"]["inputs"]
            for book in original["books"]:
                newer = [
                    r
                    for r in events(db, "book", at)
                    if r["name"] == book["portfolio"]
                    and r["confirmed"] > cut
                    and r["rev"] > book["rev"]
                    and any(v["reference"] for v in r["body"]["entries"])
                ]
                if newer:
                    row = newer[-1]
                    if (original["correction"] or {}).get("ref") == row["digest"]:
                        continue
                    key = "weekly:" + name + ":" + row["digest"]
                    p = dict(
                        original,
                        previous=last["digest"],
                        correction=dict(
                            at=row["confirmed"],
                            ref=row["digest"],
                            portfolio=row["name"],
                            rev=row["rev"],
                            result=row["body"]["result"],
                        ),
                    )
                    budget -= enqueue(db, "weekly", key, wall(db), p, priority=6)
            if budget <= 0:
                break
            continue
        key = "weekly:" + name
        if not db.one("select key from work where key=:k", k=key):
            budget -= enqueue(
                db, "weekly", key, wall(db), snapshot(db, start, prev, cut), priority=6
            )
        if budget <= 0:
            break


def valid(db, p):
    return head(db, "weekly", p["name"]).get("digest") == p["previous"]


def render(p):
    cut = instant(p["name"])
    gaps = p["gaps"].copy()
    for run in p["runs"]:
        gaps.extend(run["gaps"])
    for screen in p["screens"]:
        for k, v in screen["counts"].items():
            if v["missing"]:
                gaps.append(f"{screen['day']} · {v['missing']} missing {k}")
    for book in p["books"]:
        gaps.extend(book["gaps"])
    if any(r["status"] == "partial" for r in p["reports"]):
        gaps.append("Partial daily coverage")
    if p["correction"]:
        gaps.extend(p["correction"]["result"]["gaps"])
    active = p["changes"] or any(
        p[k] for k in ("runs", "books", "screens", "decisions", "trials", "reports")
    )
    catalysts = [
        dict(title=r["body"]["claim"], due=r["body"]["due"], ref=r["digest"])
        for r in p["claims"]
        if instant(r["body"]["due"]) > cut
    ]
    return clean(
        dict(
            cutoff=cut,
            start=p["start"],
            known=p["known"],
            status="partial" if gaps else "complete" if active else "quiet",
            runs=p["runs"],
            screens=p["screens"],
            books=p["books"],
            gaps=list(dict.fromkeys(gaps)),
            decisions=p["decisions"],
            trials=p["trials"],
            reports=p["reports"],
            catalysts=catalysts,
            claims=p["claims"],
            accuracy=score(p["claims"], p["labels"], cut),
            correction=p["correction"],
        )
    )


def publish(db, record):
    if record["rev"] == 1:
        notify(
            db,
            now(db),
            "weekly:" + record["name"],
            "Weekly review available",
            eligible_at=instant(record["name"]),
        )
        # A scripted Saturday can be ahead of the daily capture consumer.
        db.run(
            """update work set due=least(due,(select simulated from workspace))
            where key=:k""",
            k="mail:weekly:" + record["name"],
        )
