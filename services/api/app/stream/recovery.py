"""Rebuild from the session open. An HTTP 200 alone proves no coverage."""

from datetime import timedelta

from ..core import EAST, iso, market, session_open, utc
from ..paper.journal import require
from .journal import append, transaction
from .wire import MIN, Fault, bar, check, instant, load


def quota(db):
    return db.one("""select count(*) filter(where at>clock_timestamp()-interval '1 minute' ) as minute,
            count(*) filter(where at>=date_trunc('day',clock_timestamp(),'UTC')) today from stream_quota""")


def history(collector, symbol, at, fetch):
    day = at.astimezone(EAST).date()
    check(market.is_session(day), "closed session")
    start = session_open(day)
    end = min(at.replace(second=0, microsecond=0), market.close(day)) - MIN
    check(start <= end, "no closed minutes")
    rows: dict = {}
    token = None
    seen: set = set()
    for _ in range(16):
        with transaction(collector.engine, collector.s) as db:
            c = collector.current(db)
            counts = quota(db)
            check(counts["minute"] < 30 and counts["today"] < 300, "quota exhausted")
            db.run("insert into stream_quota(generation) values(:g)", g=c["generation"])
        request = dict(
            path="/v2/stocks/bars",
            feed="iex",
            timeframe="1Min",
            adjustment="raw",
            symbols=[symbol],
            asof=str(day),
            start=iso(start),
            end=iso(end),
            page_token=token,
        )
        status, body = fetch(request)
        check(
            status == 200,
            "recent history denied" if status in (401, 403) else "history unavailable",
        )
        page = load(body)
        check(
            isinstance(page, dict)
            and page.get("feed") == "iex"
            and page.get("adjustment") == "raw"
            and page.get("timeframe") == "1Min"
            and page.get("asof") == str(day),
            "wrong feed, mapping or basis",
        )
        data = page.get("bars")
        check(
            isinstance(data, dict) and len(data) <= 10 and "next_page_token" in page,
            "incomplete page",
        )
        for name, values in data.items():
            check(name in collector.symbols and isinstance(values, list), "unexpected symbol")
            for x in values:
                check(isinstance(x, dict) and "S" not in x and "T" not in x)
                item = bar(dict(x, S=name, T="history"), collector.symbols, at)
                key = item["start"]
                check(start <= instant(key) <= end, "wrong range")
                if name == symbol:
                    check(
                        key not in rows or rows[key]["digest"] == item["digest"],
                        "conflicting overlap",
                    )
                    rows[key] = item
        empty = page.get("confirmed_empty", [])
        check(isinstance(empty, list))
        for key in empty:
            t = instant(key)
            check(start <= t <= end and not t.second and not t.microsecond and iso(t) not in rows)
            rows[iso(t)] = dict(
                symbol=symbol, start=iso(t), close=None, kind="no bar", digest="empty"
            )
        token = page["next_page_token"]
        if token is None:
            check(len(rows) == (end - start) // MIN + 1, "unresolved hole")
            return list(rows.values()), iso(end)
        check(
            isinstance(token, str) and 0 < len(token) <= 256 and token not in seen,
            "pagination loop",
        )
        seen.add(token)
    raise Fault("page limit")


def recover(collector, symbol, at, fetch, truth, *, adapter=None):
    """truth is the independently retained synthetic tape, never inferred from pages."""

    def mark(kind, reason, **extra):
        with transaction(collector.engine, collector.s) as db:
            c = collector.current(db)
            require(symbol in c["symbols"], "Not subscribed")
            return append(
                db,
                c,
                dict(kind=kind, scope=[symbol], reason=reason, **extra),
                max(at, c["clock"]),
                utc(),
            )

    boundary = mark("repairing", "checking IEX history")
    try:
        if adapter is None:
            rows, through = history(collector, symbol, at, fetch)
        else:
            # Vendor pages reserve in the shared gateway. Never charge a fixture slot too.
            check(bool(truth), "independent tape required")
            rows, through = adapter.repair(collector, symbol, at)
            check({r["start"]: r["close"] for r in rows} == truth, "reference mismatch")
    except (TimeoutError, ConnectionError, Fault) as exc:
        return mark(
            "quarantined",
            str(exc) if isinstance(exc, Fault) else "history unavailable",
            retry=iso(at + timedelta(minutes=1)),
        )
    with transaction(collector.engine, collector.s) as db:
        c = collector.current(db)
        if c["head"] != boundary:
            return append(
                db,
                c,
                dict(kind="quarantined", scope=[symbol], reason="tail changed · retry"),
                c["clock"],
                utc(),
            )
        n = append(
            db, c, dict(kind="reconciling", scope=[symbol], reason="checking reference"), at, utc()
        )
        return append(
            db,
            collector.current(db),
            dict(kind="snapshot", scope=[symbol], rows=rows, through=through, truth=truth),
            at,
            utc(),
            expected_head=n,
        )
