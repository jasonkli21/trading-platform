"""Run the M1 request builders and validators over a single logical read."""

import re
from datetime import date, datetime
from urllib.parse import parse_qsl

from ..core import previous_session
from ..providers import Market, bars, submissions
from ..research import pct
from .gateway import Gateway
from .policy import need


class Pages(Market):
    def __init__(self, read):
        self.read = read

    def get(self, path, sec=True):
        path, _, query = path.partition("?")
        return self.read.get(path, dict(parse_qsl(query)), lambda x: x)


class Disclosures:
    def __init__(self, engine, s, peer=None):
        self.args = engine, s
        self.peer = peer

    def fetch(self, kind, src, at, payload):
        need(kind in ("poll", "facts"), "Unknown operation")
        need(isinstance(src, str) and src.count(":") == 1 and at.tzinfo, "Invalid source or time")
        provider, key = src.split(":")
        if provider == "sec" and re.fullmatch("[0-9]{10}", key):
            need(int(key) > 0, "Invalid issuer")
            if kind == "facts":
                # Rebuild the complete locator from the allowlisted components.
                notices = payload.get("notices")
                need(isinstance(notices, list) and 0 < len(notices) <= 10, "Missing notices")
                for n in notices:
                    try:
                        recent = dict(
                            form=[n["form"]],
                            accessionNumber=[n["accession"]],
                            reportDate=[n["period"]],
                            primaryDocument=[n["url"].split("/")[-1]],
                            acceptanceDateTime=[n["published"]],
                        )
                        valid = (
                            submissions(key, {"cik": key, "filings": {"recent": recent}}) == [n]
                            and datetime.fromisoformat(n["published"]) <= at
                        )
                    except Exception:
                        valid = False
                    need(valid, "Invalid filing reference")
            op, path = (
                ("facts", f"/api/xbrl/companyfacts/CIK{key}.json")
                if kind == "facts"
                else ("submissions", f"/submissions/CIK{key}.json")
            )
        else:
            need(provider == "etf" and kind == "poll", "Unknown source")
            op, path = "daily", f"/tiingo/daily/{key}/prices"
        g = Gateway(*self.args, op, peer=self.peer)

        def load(read):
            rows = Pages(read).fetch(kind, src, at, payload)
            if op == "facts":
                for row in rows:
                    # A separate filing cannot tell us whether the issuer restated
                    # its comparative. Require it when assembling a YoY pair.
                    if any(
                        357
                        <= (
                            date.fromisoformat(row["period"]) - date.fromisoformat(other["period"])
                        ).days
                        <= 373
                        for other in payload["notices"]
                    ):
                        if "comparative_value" not in row:
                            row.setdefault("error", "Missing prior-year comparative")
            if op == "submissions":
                need(
                    all(datetime.fromisoformat(n["published"]) <= at for n in rows), "Future filing"
                )
            return rows

        return g.read(path, [src, at, payload], load)

    def daily(self, symbol, start: date, end: date):
        need(0 <= (end - start).days <= 366, "Date range denied")
        path = f"/tiingo/daily/{symbol}/prices"
        query = dict(startDate=str(start), endDate=str(end))

        def parse(data):
            values = bars(symbol, data, end)
            need(
                len(values) == len(data) and all(x["period"] >= str(start) for x in values),
                "Outside requested range",
            )
            return values

        return Gateway(*self.args, "daily", peer=self.peer).read(
            path, query, lambda r: r.get(path, query, parse)
        )


def comparison(rows, end):
    pair = {r["period"]: r for r in rows}
    if len(pair) != len(rows) or len({(r["source"], r["currency"], r["series"]) for r in rows}) > 1:
        return dict(gap="Conflicting daily evidence")
    a, b = pair.get(str(previous_session(end))), pair.get(str(end))
    if not a or not b:
        return dict(gap="Missing expected session")
    return dict(
        raw=[a["close"], b["close"]],
        adjusted=[a["adjClose"], b["adjClose"]],
        percent=str(pct(b["adjClose"], a["adjClose"])),
    )
