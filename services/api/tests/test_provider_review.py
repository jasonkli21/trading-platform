"""Independent black-box and failure-boundary probes."""

import json
from datetime import date, timedelta
from http.client import HTTPConnection

import pytest

from app.core import DB, encode
from app.demo import stamp
from app.integrations.alpaca import PATH, Bars, History
from app.integrations.disclosures import Disclosures
from app.integrations.files import examples, intake
from app.integrations.fred import inspect, sample, synthetic
from app.integrations.gateway import Gateway
from app.integrations.peer import Peer
from app.integrations.policy import Denied
from app.integrations.story import prices


def test_single_use_dispatch(setup):
    with Peer(lambda *_: (200, {}, {})) as peer:
        with Gateway(*setup, "bars", peer=peer).lease("probe", PATH) as read:
            ident = read.reserve(PATH, {})
            read._http(ident, PATH, {})
            with pytest.raises(Denied):
                read._http(ident, PATH, {})
        assert len(peer.calls) == 1


def test_fence_after_connect(setup, monkeypatch):
    original = HTTPConnection.connect

    def takeover(conn):
        original(conn)
        with setup[0].begin() as c:
            DB(c).run("update provider_lease set expires=now()")

    monkeypatch.setattr(HTTPConnection, "connect", takeover)
    with Peer(lambda *_: (200, {}, {})) as peer:
        with pytest.raises(Denied):
            Gateway(*setup, "bars", peer=peer).read(PATH, 1, lambda r: r.get(PATH, {}, dict))
        assert not peer.calls


def test_independent_pages_and_cache(setup, monkeypatch, caplog):
    secret = "review-private-8a170"
    monkeypatch.setitem(Peer.credentials, "APCA_API_SECRET_KEY", secret)
    start = stamp("08-04T13:30")
    req = Bars(("QXZ",), start, start + timedelta(minutes=1), date(2026, 8, 4))
    now = start + timedelta(minutes=2)
    calls = []

    def serve(path, q, h):
        calls.append((path, q, h["APCA-API-SECRET-KEY"] == secret))
        i = int("page_token" in q)
        row = dict(t=f"2026-08-04T13:3{i}:00Z", o=21, h=22, l=20, c=21 + i, v=12)
        return 200, dict(bars={"QXZ": [row]}, next_page_token=None if i else "a+&="), {}

    with Peer(serve) as peer:
        result = History(*setup, peer).fetch(req, now)
        assert [x["close"] for x in result["rows"]] == ["21", "22"]
        assert calls == [
            (
                PATH,
                dict(
                    symbols="QXZ",
                    feed="iex",
                    adjustment="raw",
                    timeframe="1Min",
                    start="2026-08-04T13:30:00+00:00",
                    end="2026-08-04T13:31:00+00:00",
                    asof="2026-08-04",
                    limit="1000",
                    sort="asc",
                    **cursor,
                ),
                True,
            )
            for cursor in ({}, {"page_token": "a+&="})
        ]
    with setup[0].connect() as c:
        db = DB(c)
        assert secret not in caplog.text + encode(
            db.all("select * from provider_attempt")
        ) + encode(db.all("select * from provider_result"))
    with Peer(lambda *_: (403, {}, {})) as other, pytest.raises(Denied):
        History(*setup, other).fetch(req, now)


def test_truncated_whole_session(setup):
    m, files = examples()
    with pytest.raises(Denied):
        intake(*setup, m, b"".join(files["csv"].splitlines(True)[:-3]), "csv")


def test_missing_payment(setup):
    m, files = examples()
    manifest = json.loads(m)
    manifest["actions"] = [dict(kind="dividend", day="2026-08-04", asset="FABX", value="1")]
    with pytest.raises(Denied):
        intake(*setup, encode(manifest).encode(), files["json"], "json")


def test_mixed_adjustment(setup):
    data = prices()
    data[0]["adjHigh"] = data[0]["adjClose"] = 100
    with Peer(lambda *_: (200, data, {})) as peer, pytest.raises(Denied):
        Disclosures(*setup, peer).daily("ABC", date(2026, 8, 3), date(2026, 8, 4))


def test_macro_series_must_be_scoped(setup):
    with Peer(synthetic) as peer:
        sample(*setup, peer)
    with setup[0].connect() as c:
        runs = DB(c).all("select * from provider_result")
    with pytest.raises(Denied):
        inspect(runs, max(r["visible"] for r in runs), date(2026, 2, 15))


@pytest.mark.parametrize("fault", ["value", "period", "accession"])
def test_comparative_cannot_fall_back(setup, fault):
    from app.demo import MAIN
    from app.integrations.story import Issuer
    from app.research import CONCEPT, validate

    issuer = Issuer()

    def serve(path, q, h):
        status, data, headers = issuer(path, q, h)
        if "companyfacts" in path:
            comparison = data["facts"]["us-gaap"][CONCEPT]["units"]["USD"][-1]
            comparison.update(
                {
                    "value": {"val": 123},
                    "period": {"end": "2025-05-30"},
                    "accession": {"accn": "0000000001-25-555555"},
                }[fault]
            )
        return status, data, headers

    with Peer(serve) as peer:
        client = Disclosures(*setup, peer)
        at = stamp("08-04T20:08")
        notices = client.fetch("poll", MAIN, at, {})
        current, prior = client.fetch("facts", MAIN, at, dict(notices=notices))
        assert validate(current, prior)


def test_independent_files(setup):
    import pyarrow as pa
    import pyarrow.parquet as pq

    m, _ = examples()
    rows = [
        dict(day=f"2026-08-0{d}", asset=a, open="10.00", close="10.25000000")
        for d in (5, 3, 4)
        for a in ("LAB1", "LAB0", "FABX")
    ]
    csv = "asset,day,open,close\n" + "".join("{asset},{day},10,10.25\n".format(**r) for r in rows)
    out = pa.BufferOutputStream()
    pq.write_table(pa.Table.from_pylist(rows[::-1]), out, row_group_size=2)
    raw = out.getvalue().to_pybytes()
    previews = [
        intake(*setup, m, data, fmt)
        for fmt, data in (
            ("csv", csv.encode()),
            ("json", json.dumps(rows).encode()),
            ("parquet", raw),
        )
    ]
    assert len({r["dataset_digest"] for r in previews}) == 1
    for invalid in (raw[:-7], raw[:30] + raw[-12:]):
        with pytest.raises(Denied):
            intake(*setup, m, invalid, "parquet")
    with setup[0].connect() as c:
        assert not DB(c).one("select 1 from dataset")


def test_expire_during_retry(setup, monkeypatch):
    from dataclasses import replace

    from app.core import utc
    from app.integrations.policy import local_proof

    now = utc()
    monkeypatch.setattr(
        "app.integrations.gateway.time.sleep",
        lambda _: monkeypatch.setattr(
            "app.integrations.policy.utc", lambda: now + timedelta(minutes=1)
        ),
    )
    with Peer(lambda *_: (503, {}, {})) as peer:
        g = Gateway(
            *setup,
            "bars",
            peer=peer,
            proof=replace(local_proof("bars"), expires=int(now.timestamp()) + 30),
        )
        with pytest.raises(Denied, match="Expired"):
            g.read(PATH, 1, lambda r: r.get(PATH, {}, dict))
        assert len(peer.calls) == 1


def test_closed_socket_releases_collector(setup):
    from app.integrations.alpaca import Subscription
    from app.integrations.tape import OPEN, Tape
    from app.stream.journal import Collector

    collector = Collector(*setup)
    with Tape([], []) as peer, Subscription(*setup, peer).open(["FABX"], collector, OPEN):
        pass
    with setup[0].connect() as c:
        assert not DB(c).one("select connected from stream_control")["connected"]


def test_split_factor_across_sessions(setup):
    data = prices()
    for key in ("adjOpen", "adjHigh", "adjLow", "adjClose"):
        data[0][key] = 100
    with Peer(lambda *_: (200, data, {})) as peer, pytest.raises(Denied):
        Disclosures(*setup, peer).daily("ABC", date(2026, 8, 3), date(2026, 8, 4))
