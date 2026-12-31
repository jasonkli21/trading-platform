"""Wire-level synthetic issuer and ETF. Only normalized observations enter M1."""

from datetime import date

from ..core import DB
from ..demo import ETF, MAIN, STAGES, seed, stamp
from ..providers import FIELDS
from ..research import CONCEPT, compare
from .disclosures import Disclosures, comparison
from .peer import Peer
from .policy import need

CIK = MAIN[4:]


def notice(year, amend=False):
    return dict(
        form=["10-Q/A" if amend else "10-Q"],
        primaryDocument=["report.htm"],
        reportDate=[f"{year}-06-30"],
        accessionNumber=[f"{CIK}-{year % 100}-00000{2 if amend else 1}"],
        acceptanceDateTime=["2026-08-05T14:56:00Z" if amend else f"{year}-08-04T20:03:00Z"],
    )


def quarter(year, value, amend=False):
    n = notice(year, amend)
    return dict(
        start=f"{year}-04-01",
        end=f"{year}-06-30",
        form=n["form"][0],
        accn=n["accessionNumber"][0],
        val=value * 1000000,
        fp="Q2",
        fy=year,
    )


def prices():
    return [
        {
            **dict.fromkeys(FIELDS, raw),
            **dict.fromkeys(FIELDS[5:10], adj),
            "date": f"2026-08-0{i}T00:00:00Z",
            "divCash": 0,
            "splitFactor": i - 2,
        }
        for i, raw, adj in [(3, 100, 50), (4, 51, 51)]
    ]


class Issuer:
    amended = False
    ready = False
    outage = True

    def __call__(self, path, q, h):
        if path == "/tiingo/daily/FABX/prices":
            need(
                h["Authorization"] == "Token " + Peer.credentials["TIINGO_TOKEN"]
                and q["endDate"] == "2026-08-04"
                and q["startDate"] in ("2026-07-21", "2026-08-03")
            )
            if self.outage:
                self.outage = False
                return 503, {}, {"Retry-After": "0"}
            return 200, prices(), {}
        need(h["User-Agent"] == Peer.credentials["SEC_ID"] and not q)
        older = f"CIK{CIK}-submissions-001.json"
        if path.endswith(older):
            return 200, notice(2025), {}
        if path.startswith("/submissions"):
            recent = notice(2026)
            if self.amended:
                recent = {k: notice(2026, True)[k] + v for k, v in recent.items()}
            return 200, dict(cik=CIK, filings=dict(recent=recent, files=[dict(name=older)])), {}
        rows = [quarter(2025, 100), quarter(2026, 90)]
        if self.ready:
            rows.append(quarter(2026, 102, True))
        rows.extend(
            dict(quarter(2025, 100), accn=r["accn"], form=r["form"], fy=2026)
            for r in list(rows)
            if r["fy"] == 2026
        )
        return 200, dict(cik=CIK, facts={"us-gaap": {CONCEPT: {"units": {"USD": rows}}}}), {}


def daily(engine, s):
    issuer = Issuer()
    with Peer(issuer) as peer:
        client = Disclosures(engine, s, peer)
        at = stamp("08-04T20:08")
        notices = client.fetch("poll", MAIN, at, {})
        current, prior = client.fetch("facts", MAIN, at, dict(notices=notices))
        brief = stamp("08-05T01:15")
        pair = client.fetch("poll", ETF, brief, {})
        need(client.daily("FABX", date(2026, 8, 3), date(2026, 8, 4)) == pair)
        issuer.amended = True
        new = client.fetch("poll", MAIN, stamp("08-05T14:57"), {})
        need(len(client.fetch("facts", MAIN, stamp("08-05T14:58"), dict(notices=new))) == 2)
        issuer.ready = True
        updated = client.fetch("facts", MAIN, stamp("08-05T15:00"), dict(notices=new))[0]
        events = dict(
            setup=[prior, *STAGES["setup"][1][1:3]],
            pending=notices[:1],
            verified=[current],
            repeat=[notices[0], current],
            brief=pair,
            amending=new[:1],
            corrected=[updated],
        )
        seed(engine, s, events=events)
    return timeline(engine)


def timeline(engine):
    with engine.connect() as c:
        db = DB(c)
        result = [
            compare(db, MAIN, stamp(t), 120) for t in ("08-05T01:15", "08-05T14:57", "08-05T15:00")
        ]
        need(
            [x.get("change") for x in result] == ["-10.0", None, "2.00"]
            and result[1]["state"] == "pending",
            "Comparison mismatch",
        )
        pair = comparison(
            [x["data"] for x in db.all("select data from evidence where source=:src", src=ETF)],
            date(2026, 8, 4),
        )
        need(
            pair["percent"] == "2.00"
            and db.one("select id from report")
            and db.one("select input from correction"),
            "Daily issue missing",
        )
        return dict(revenue=[x.get("change", x["state"]) for x in result], etf=pair)
