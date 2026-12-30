"""No HTTP client. The contract accepts only bounded fixture responses from a supplied transport."""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from ..core import digest, encode
from ..providers import Fault, facts, submissions
from ..research import CONCEPT


@dataclass(frozen=True)
class Response:
    status: int
    mime: str
    data: bytes


class Transport(Protocol):
    def __call__(self, url: str, *, timeout: float, limit: int, redirects: bool) -> Response: ...


def target(cik, kind, notice=None):
    if not re.fullmatch(r"[0-9]{10}", cik) or not int(cik):
        raise Fault("Invalid issuer")
    if kind == "submissions":
        return f"https://data.sec.gov/submissions/CIK{cik}.json"
    if kind == "facts":
        return f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    if kind == "document" and notice and notice["source"] == "sec:" + cik:
        acc = notice["accession"]
        prefix = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/"
        url = notice["url"]
        if (
            re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc, re.ASCII)
            and url.startswith(prefix)
            and re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.html?", url[len(prefix) :])
        ):
            return url
    raise Fault("Unapproved reference")


CLAIMS = ("A supply interruption delayed shipments.", "No supply interruption delayed shipments.")


def request(send: Transport, cik, kind, at, notices=()):
    url = target(cik, kind, notices[0] if notices else None)
    response = send(url, timeout=8, limit=2**20, redirects=False)
    if (
        response.status != 200
        or len(response.data) > 2**20
        or response.mime != ("text/html" if kind == "document" else "application/json")
    ):
        raise Fault("Unavailable or oversized source")
    text = response.data.decode("utf-8")
    if kind == "document":
        matches = [
            (text.find("<p>" + q + "</p>") + 3, q) for q in CLAIMS if "<p>" + q + "</p>" in text
        ]
        if len(matches) != 1 or text != "<p>" + matches[0][1] + "</p>":
            raise Fault("Ambiguous narrative")
        start, quote = matches[0]
        return [
            {
                **notices[0],
                "quote": quote,
                "span": [start, start + len(quote)],
                "hash": digest(text),
            }
        ]
    data = json.loads(text)
    if kind == "submissions":
        return [n for n in submissions(cik, data) if datetime.fromisoformat(n["published"]) <= at]
    # The approved contract retains normalized, standalone USD facts only.
    rows = facts(cik, data, notices)
    # Company facts can lag submissions. Never drop a pending revision.
    available = {(r["accession"], r["form"], r["period"]) for r in rows}
    rows.extend(n for n in notices if (n["accession"], n["form"], n["period"]) not in available)
    for row in rows:
        if "value" in row and not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,6})?", row["value"]):
            raise Fault("Invalid scale")
    return [dict(row, hash=digest(row)) for row in rows]


ATLAS = "9999999903"
MISSING = "9999999904"
CUSTOMER = "9999999905"
SUPPLIER = "9999999906"


def fixtures():
    """Distinct documents are only returned for their exact referenced URLs."""
    responses = {}
    for cik in (ATLAS, MISSING, CUSTOMER, SUPPLIER):
        recent: dict[str, list] = {}
        values = []
        for year in [2026, 2025] if cik == ATLAS else [] if cik == MISSING else [2026]:
            acc = f"{cik}-{year % 100}-000001"
            end = f"{year}-06-30"
            for k, v in dict(
                form="10-Q",
                accessionNumber=acc,
                primaryDocument="results.htm",
                reportDate=end,
                acceptanceDateTime=f"{year}-08-03T19:30:00Z",
            ).items():
                recent.setdefault(k, []).append(v)
            values.append(
                dict(
                    accn=acc,
                    form="10-Q",
                    start=f"{year}-04-01",
                    end=end,
                    fp="Q2",
                    fy=year,
                    val=95_000_000 if year == 2026 else 100_000_000,
                )
            )
        data = dict(cik=cik, filings=dict(recent=recent or {"form": []}))
        responses[target(cik, "submissions")] = Response(
            200, "application/json", encode(data).encode()
        )
        if cik == ATLAS:
            data = dict(cik=cik, facts={"us-gaap": {CONCEPT: {"units": {"USD": values}}}})
            responses[target(cik, "facts")] = Response(
                200, "application/json", encode(data).encode()
            )
        elif cik != MISSING:
            url = target(cik, "document", submissions(cik, data)[0])
            responses[url] = Response(
                200, "text/html", f"<p>{CLAIMS[int(cik == CUSTOMER)]}</p>".encode()
            )

    def send(url, **policy):
        return responses.get(url, Response(404, "text/plain", b""))

    return send
