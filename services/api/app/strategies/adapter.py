"""Single audited inventory. Outcomes never enter a signal function."""

from datetime import timedelta
from decimal import Decimal as D
from types import MappingProxyType

from ..core import market, next_session, session_open
from ..history import reader, snapshots
from ..history.corpus import END, START, days
from ..history.intake import allowed
from ..history.metrics import levels, returns
from ..integrations.policy import need
from ..paper.ledger import InvalidRun


def supports(q):
    return (
        q.start == START
        and q.day == END
        and q.cutoff >= cutoff(END)
        and q.frequency == "day"
        and not q.metrics
        and not q.instrument
        and q.mode == "reconstructed"
    )


def pin(db, s, ident, action="display"):
    row = db.one("select * from history_snapshot where id=:i", i=ident)
    data, q = snapshots.replay(db, s, row)
    need(supports(q), "Select a full reconstructed daily universe through the final release")
    for name, m in data[0].items():
        if name != "capture":
            allowed(m["plan"], action)
    return data, q


def cutoff(day):
    return market.close(day) + timedelta(minutes=90)


def schedule(weekly=False):
    def period(d):
        return d.isocalendar()[:2] if weekly else (d.year, d.month)

    return [d for d in days() if period(next_session(d)) != period(d)]


def immutable(x):
    if isinstance(x, dict):
        return MappingProxyType({k: immutable(v) for k, v in x.items()})
    if isinstance(x, list):
        return tuple(map(immutable, x))
    return x


def features(data, day, mode, assets):
    need(mode in ("observed", "reconstructed"), "Latest is unavailable for scored studies")
    q = reader.Decision(day=day, cutoff=cutoff(day), mode=mode, windows=(20, 60))
    # Project only the registered population, keeping broad/sector and macro context.
    scope = set(assets) | {"CHIP", "GRID", "WORLD", "2Y", "10Y"}
    subset = (
        data[0],
        [
            r
            for r in data[1]
            if r["entity"] in scope and r["day"] <= day and not r["series"].startswith("minute")
        ],
    )
    view = reader.calculate(subset, q)
    selected = reader.select(subset, q)
    ds = [d for d in days() if d <= day]
    values = {}
    evidence = {}
    for m in view["members"]:
        a = m["security"]
        if a not in assets:
            continue
        rows = [selected.get((a, "daily", d), {}) for d in ds]
        bars = [r.get("body") for r in rows]
        v: dict = {k: D(x) for k, x in m["values"].items() if x is not None}
        if m["status"] != "active" or "close" not in v:
            v = {}
        else:
            rs = returns(bars)
            for n in (5, 120):
                if len(rs) >= n and None not in rs[-n:]:
                    v[f"return_{n}"] = levels(rs[-n:])[-1] - 1
            if len(bars) >= 60 and None not in rs[-59:]:
                xs = levels(rs[-59:])
                v.update(fast=sum(xs[-20:]) / 20, slow=sum(xs) / 60, decline=1 - xs[-1] / max(xs))
            if a == "CHIP":
                months = set(schedule())
                indices = [i for i, d in enumerate(ds) if d in months][-10:]
                if len(indices) == 10 and None not in rs[indices[0] : indices[-1]]:
                    start = indices[0]
                    monthly = levels(rs[start : indices[-1]])
                    v["months"] = [monthly[i - start] for i in indices]
        filings = [r for (e, k, d), r in selected.items() if e == a and k == "filing"]
        if filings and (day - max(r["day"] for r in filings)).days > 150:
            for key in ("ttm_operating_margin", "acceleration_pp", "pe"):
                v.pop(key, None)
            m["reasons"].append("filing older than 150 days")
        values[a] = v
        evidence[a] = {
            k: m[k]
            for k in (
                "symbol",
                "status",
                "expected",
                "valid",
                "listing",
                "filing",
                "eligible_at",
                "inputs",
                "reasons",
                "gaps",
            )
        }
        evidence[a]["last"] = rows[-1].get("ref")
        evidence[a]["prices"] = [
            dict(day=r["day"], published=r["published"], close=r["body"].get("close"), ref=r["ref"])
            for i in (121, 61, 21, 6, 1)
            if len(rows) >= i and (r := rows[-i])
        ]
    for a in assets:
        if a not in evidence:
            evidence[a] = dict(status="unresolved", reasons=["No eligible listing"], prices=[])
    releases = []
    for a, k in [*((a, "filing") for a in assets), ("10Y", "macro"), ("2Y", "macro")]:
        items = sorted((d, r) for (e, t, d), r in selected.items() if e == a and k == t)
        for d, r in items[-(5 if k == "filing" else 1) :]:
            releases.append(
                dict(
                    asset=a,
                    period=d,
                    age_days=(day - d).days,
                    published=r["published"],
                    ready=r["ready"],
                    ref=r["ref"],
                    missing=r["body"].get("missing"),
                )
            )
    return immutable(values), dict(
        day=day,
        cutoff=q.cutoff,
        ready=q.cutoff,
        earliest=session_open(next_session(day)),
        latest=max(
            (m["eligible_at"] for m in evidence.values() if "eligible_at" in m), default=None
        ),
        members=evidence,
        releases=releases,
        view=view["snapshot"],
        units=view["units"]
        | {
            "return_5": "fraction",
            "return_120": "fraction",
            "fast": "index",
            "slow": "index",
            "decline": "fraction",
            "months": "index",
        },
    )


def outcomes(data, q, assets, end):
    selected: dict = {}
    priced: dict = {}
    seen = set()
    # A development fold may not use an outcome repair published after its boundary.
    vintage = min(q.cutoff, cutoff(end)) if end < END else q.cutoff
    for r in reader.eligible_revisions(data, q.model_copy(update={"day": end, "cutoff": vintage})):
        if r["series"] != "daily" or r["entity"] not in assets:
            continue
        key = (r["day"], r["entity"])
        b = r["body"]
        revision = (*key, r["published"])
        if revision in seen:
            raise InvalidRun(f"Ambiguous outcome revision for {key[1]} on {key[0]}")
        seen.add(revision)
        if "close" in b:
            action = b.get("action")
            if (
                b.get("currency") != "USD"
                or b.get("basis") != "raw-actions"
                or "action" not in b
                or action
                and (action["asset"] != r["entity"] or action["day"] != str(r["day"]))
                or key in priced
                and b != priced[key]
            ):
                raise InvalidRun(f"Conflicting outcome basis for {key[1]} on {key[0]}")
            priced[key] = b
        prior = selected.get(key)
        if prior is None or r["published"] > prior["published"]:
            selected[key] = r
    return {key: row for key, row in selected.items() if "close" in row["body"]}
