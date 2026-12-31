"""FRED observation windows and a separate, explicit app knowledge boundary."""

import re
from datetime import date, datetime
from decimal import Decimal

from .gateway import Gateway
from .policy import need

PATH = "/fred/series/observations"


def day(value):
    need(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
    return date.fromisoformat(value)


def observations(g: Gateway, series, start, end, first, last, limit=500):
    need(g.op == "observations" and re.fullmatch("[A-Z0-9_]{1,40}", series), "Unknown series")
    need(
        0 <= (end - start).days <= 3660 and 0 <= (last - first).days <= 3660 and 1 <= limit <= 1000,
        "Range denied",
    )
    q = dict(
        series_id=series,
        observation_start=str(start),
        observation_end=str(end),
        realtime_start=str(first),
        realtime_end=str(last),
        units="lin",
        file_type="json",
        output_type=1,
        limit=limit,
        sort_order="asc",
    )

    def load(read):
        rows: list[dict] = []
        total = None

        def parse(page):
            count = page["count"]
            need(type(count) is int and 0 <= count <= 10000 and total in (None, count))
            need(
                page.get("series_id", series) == series
                and page.get("sort_order", "asc") == "asc"
                and type(page["offset"]) is int
                and type(page["limit"]) is int
                and type(page["output_type"]) is int
                and page["offset"] == len(rows)
                and page["limit"] == limit
                and all(
                    page[k] == q[k]
                    for k in (
                        "units",
                        "realtime_start",
                        "realtime_end",
                        "observation_start",
                        "observation_end",
                        "output_type",
                    )
                )
            )
            items = page["observations"]
            need(isinstance(items, list) and len(items) == min(limit, count - len(rows)))
            for item in items:
                d, a, b = map(day, (item["date"], item["realtime_start"], item["realtime_end"]))
                need(start <= d <= end and first <= a <= b <= last)
                v = item["value"]
                need(
                    isinstance(v, str)
                    and (v == "." or re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,30})?", v)),
                    "Invalid observation",
                )
                rows.append(
                    dict(
                        date=str(d),
                        first=str(a),
                        last=str(b),
                        value=None if v == "." else str(Decimal(v)),
                        missing="not available" if v == "." else None,
                        release=None,
                    )
                )
            return count

        for _ in range(16):
            total = read.get(PATH, dict(q, offset=len(rows)), parse)
            if len(rows) == total:
                break
        need(len(rows) == total, "Incomplete observations")
        rows.sort(key=lambda x: (x["date"], x["first"]))
        for prev, row in zip(rows, rows[1:], strict=False):
            need(prev["date"] != row["date"] or prev["last"] < row["first"], "Conflicting windows")
        return dict(
            series=series,
            frequency=None,
            units=None,
            transformation="lin",
            request=q,
            observations=rows,
        )

    return g.read(PATH, q, load)


def inspect(runs, asof: datetime, vintage: date):
    """One complete response per run. Never union incompatible windows."""
    need(asof.tzinfo and runs, "Missing knowledge boundary")
    need(
        len(
            {
                (
                    r["body"]["series"],
                    r["body"]["request"]["observation_start"],
                    r["body"]["request"]["observation_end"],
                )
                for r in runs
            }
        )
        == 1,
        "Select one series and observation range",
    )
    eligible = [
        r
        for r in runs
        if r["visible"]
        and r["received"] <= r["visible"] <= asof
        and day(r["body"]["request"]["realtime_start"])
        <= vintage
        <= day(r["body"]["request"]["realtime_end"])
    ]
    if not eligible:
        return dict(status="unknown", rows=[])
    run = max(eligible, key=lambda r: r["visible"])
    body = run["body"]
    return dict(
        status="reconstructed" if run["visible"].date() > vintage else "retained",
        series=body["series"],
        received=run["received"],
        visible=run["visible"],
        rows=[x for x in body["observations"] if day(x["first"]) <= vintage <= day(x["last"])],
    )


def synthetic(path, q, h):
    from .peer import Peer

    need(
        path == PATH
        and q.pop("api_key") == Peer.credentials["FRED_API_KEY"]
        and q["file_type"] == "json"
    )
    revised = q["realtime_end"] == "2026-03-31"
    rows = [
        dict(date="2026-01-01", realtime_start="2026-02-01", realtime_end="2026-02-28", value="3.1")
    ]
    if revised:
        rows.append(
            dict(
                date="2026-01-01",
                realtime_start="2026-03-01",
                realtime_end="2026-03-31",
                value="2.9",
            )
        )
    if q["series_id"] == "LABRATE":
        rows[0]["value"] = "4.125"
        rows[1].update(date="2026-01-02", value=".")
    offset = int(q["offset"])
    limit = int(q["limit"])
    return (
        200,
        dict(
            q,
            count=len(rows),
            limit=limit,
            output_type=1,
            offset=offset,
            observations=rows[offset : offset + limit],
        ),
        {},
    )


def sample(engine, s, peer):
    g = Gateway(engine, s, "observations", peer=peer)
    return [
        observations(g, series, date(2026, 1, 1), date(2026, 1, 31), date(2026, 2, 1), end, 1)
        for series, end in [
            ("LABGDP", date(2026, 2, 28)),
            ("LABGDP", date(2026, 3, 31)),
            ("LABRATE", date(2026, 3, 31)),
        ]
    ]
