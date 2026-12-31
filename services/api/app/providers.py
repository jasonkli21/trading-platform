"""Fixed destinations and bounded normalized evidence. No raw responses or provider errors in logs."""

import json
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from time import monotonic, sleep
from typing import Protocol

import httpx

from .core import DB, Row, Settings, expected, iso, market
from .research import CONCEPT


class Fault(Exception):
    """Only static, redacted diagnostics may cross the adapter boundary."""


class Provider(Protocol):
    def fetch(self, kind: str, src: str, at: datetime, payload: Row) -> list[Row]: ...


def submissions(cik, data):
    if int(data["cik"]) != int(cik):
        raise Fault("Issuer mismatch")
    recent = data["filings"]["recent"]
    notices = []
    for i, form in enumerate(recent["form"]):
        if form not in ("10-Q", "10-Q/A"):
            continue
        accession = recent["accessionNumber"][i]
        doc = recent["primaryDocument"][i]
        if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession) or not re.fullmatch(
            r"[A-Za-z0-9_-][A-Za-z0-9_.-]*\.html?", doc
        ):
            raise Fault("Invalid SEC document locator")
        published = datetime.fromisoformat(recent["acceptanceDateTime"][i])
        if published.tzinfo is None:
            raise Fault("Missing acceptance timezone")
        notices.append(
            dict(
                kind="notice",
                source="sec:" + cik,
                accession=accession,
                form=form,
                url=f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{doc}",
                period=str(date.fromisoformat(recent["reportDate"][i])),
                published=iso(published),
            )
        )
    return sorted(notices, key=lambda n: n["published"], reverse=True)[:10]


def facts(cik, data, notices):
    if int(data["cik"]) != int(cik):
        raise Fault("Issuer mismatch")
    units = data["facts"].get("us-gaap", {}).get(CONCEPT, {}).get("units", {})
    result = []
    for n in notices:
        if n["source"] != "sec:" + cik:
            raise Fault("Mismatched notice")
        selected = set()
        comparative = set()
        matched = False
        for unit, rows in units.items():
            for row in rows:
                if row["accn"] != n["accession"] or row["form"] != n["form"]:
                    continue
                gap = (date.fromisoformat(n["period"]) - date.fromisoformat(row["end"])).days
                if gap != 0 and not 357 <= gap <= 373:
                    continue
                matched |= gap == 0
                length = (
                    date.fromisoformat(row["end"]) - date.fromisoformat(row["start"])
                ).days + 1
                if (
                    84 <= length <= 98
                    and unit == "USD"
                    and not row.get("segment")
                    and not row.get("dimensions")
                ):
                    amount = Decimal(str(row["val"]))
                    if not amount.is_finite():
                        raise Fault("Invalid revenue")
                    if gap:
                        # fp/fy describe the filing, not this comparative column.
                        comparative.add((row["start"], row["end"], amount))
                    else:
                        selected.add((row["start"], row["fp"], int(row["fy"]), amount))
        if not matched:
            continue  # Keep delayed facts pending independently of submissions.
        value = {
            **n,
            "kind": "fact",
            "concept": CONCEPT,
            "basis": "us-gaap",
            "scope": "consolidated",
            "unit": "USD",
            "currency": "USD",
        }
        if len(selected) != 1:
            value["error"] = "Conflicting candidates" if selected else "No consolidated USD quarter"
        else:
            start, quarter, year, amount = selected.pop()
            if not amount.is_finite() or quarter not in ("Q1", "Q2", "Q3"):
                value["error"] = "Unsupported fiscal data"
            else:
                value.update(start=start, quarter=quarter, year=year, value=str(amount))
                if len(comparative) > 1:
                    value["error"] = "Conflicting prior-year comparatives"
                elif comparative:
                    begin, end, prior = comparative.pop()
                    value.update(
                        comparative_start=begin, comparative_end=end, comparative_value=str(prior)
                    )
        result.append(value)
    return result


FIELDS = "open high low close volume adjOpen adjHigh adjLow adjClose adjVolume divCash splitFactor".split()


def bars(symbol, data, end):
    if not isinstance(data, list):
        raise Fault("Invalid daily response")
    result = []
    days = set()
    for row in data:
        d = date.fromisoformat(row["date"][:10])
        if d > end:
            continue
        if d in days or not market.is_session(d):
            raise Fault("Invalid or duplicate daily session")
        days.add(d)
        values = {k: Decimal(str(row[k])) for k in FIELDS}
        if any(
            not v.is_finite() or v < 0 or (v == 0 and k not in ("volume", "adjVolume", "divCash"))
            for k, v in values.items()
        ):
            raise Fault("Invalid daily value")
        for low, high, opening, close in (
            ("low", "high", "open", "close"),
            ("adjLow", "adjHigh", "adjOpen", "adjClose"),
        ):
            if not all(values[low] <= values[k] <= values[high] for k in (opening, close)):
                raise Fault("Inconsistent daily range")
        result.append(
            dict(
                kind="bar",
                source="etf:" + symbol,
                period=str(d),
                currency="USD",
                series="Tiingo split and dividend adjusted",
                **{k: str(v) for k, v in values.items()},
            )
        )
    return result


class Market:
    def get(self, path, sec=True):
        raise NotImplementedError

    def fetch(self, kind, src, at, payload):
        provider, key = src.split(":")
        if provider == "sec" and re.fullmatch("[0-9]{10}", key):
            if kind == "facts":
                data = self.get(f"/api/xbrl/companyfacts/CIK{key}.json")
                return facts(key, data, payload["notices"])
            data = self.get(f"/submissions/CIK{key}.json")
            result = submissions(key, data)
            # Very active filers may have less than two years in the recent index.
            # Consult at most two allowlisted EDGAR history pages, newest first.
            for page in data["filings"].get("files", [])[:2]:
                if len(result) >= 10 or (
                    result
                    and (
                        date.fromisoformat(result[0]["period"])
                        - date.fromisoformat(result[-1]["period"])
                    ).days
                    >= 400
                ):
                    break
                name = page["name"]
                if not re.fullmatch(rf"CIK{key}-submissions-[0-9]+\.json", name):
                    raise Fault("Invalid history locator")
                history = self.get("/submissions/" + name)
                result += submissions(key, {"cik": key, "filings": {"recent": history}})
            if any(a != b for a in result for b in result if a["accession"] == b["accession"]):
                raise Fault("Conflicting accession")
            unique = {n["accession"]: n for n in result}
            return sorted(unique.values(), key=lambda n: n["published"], reverse=True)[:10]
        if provider == "etf" and re.fullmatch("[A-Z][A-Z0-9.-]{0,9}", key):
            end = expected(at)
            start = end - timedelta(days=14)
            data = self.get(f"/tiingo/daily/{key}/prices?startDate={start}&endDate={end}", False)
            return bars(key, data, end)
        raise Fault("Unsupported source")


def release():
    # There is no approved connected allocation. This also fences smoke and queue retries.
    raise Fault("External provider release held")


class Live(Market):
    def __init__(self, engine, s: Settings):
        if s.mode != "connected" or s.role not in ("worker", "poll"):
            raise RuntimeError("Live access disabled")
        self.engine = engine
        self.env = s.env

    def reserve(self, provider):
        # Reserve aggregate slots across replicas. Never sleep inside a transaction.
        with self.engine.begin() as c:
            delay = DB(c).one(
                """insert into throttle values(:provider,clock_timestamp())
              on conflict(name) do update set slot=greatest(clock_timestamp(),throttle.slot+interval '500 milliseconds')
              returning extract(epoch from slot-clock_timestamp()) as seconds""",
                provider=provider,
            )["seconds"]
        if delay > 5:
            raise Fault("Throttle busy")
        sleep(max(float(delay), 0))

    def get(self, path, sec=True):
        release()
        self.reserve("SEC" if sec else "Tiingo")
        host = "https://data.sec.gov" if sec else "https://api.tiingo.com"
        headers = (
            {"User-Agent": self.env["SEC_ID"]}
            if sec
            else {"Authorization": "Token " + self.env["TIINGO_TOKEN"]}
        )
        start = monotonic()
        release()
        with httpx.stream(
            "GET", host + path, headers=headers, follow_redirects=False, timeout=8, trust_env=False
        ) as response:
            if response.status_code in (401, 403):
                raise Fault("Access denied · check identity or entitlement")
            if response.status_code == 429:
                raise Fault("Rate limited")
            if response.status_code == 404:
                raise Fault("Unknown issuer or symbol")
            if response.status_code != 200:
                raise Fault("Provider unavailable")
            buf = bytearray()
            for block in response.iter_bytes(65536):
                buf.extend(block)
                if len(buf) > 32 * 1024 * 1024 or monotonic() - start > 18:
                    raise Fault("Provider response exceeded limit")
            return json.loads(buf, parse_float=Decimal)
