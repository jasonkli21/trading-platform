import pytest

from app.core import DB, encode
from app.demo import stamp
from app.integrations.fred import inspect, sample, synthetic
from app.integrations.peer import Peer
from app.integrations.policy import Denied


def test_windows(setup, caplog):
    e, s = setup
    with Peer(synthetic) as peer:
        feb, mar, rate = sample(e, s, peer)
        assert len(peer.calls) == 5
    assert rate["observations"][1]["missing"]

    def run(body, month):
        return dict(
            body=body, received=stamp(month + "-27T12:00"), visible=stamp(month + "-27T12:01")
        )

    runs = [run(feb, "02"), run(mar, "03")]
    at = stamp("02-27T12:02")
    assert inspect(runs, at, at.date())["rows"][0]["value"] == "3.1"
    march = stamp("03-27T12:02")
    assert inspect(runs, march, march.date())["rows"][0]["value"] == "2.9"
    late = [run(mar, "04")]
    assert inspect(late, at, at.date())["status"] == "unknown"
    assert inspect(late, stamp("04-27T12:02"), at.date())["status"] == "reconstructed"
    with e.connect() as c:
        for table in ("provider_attempt", "provider_result"):
            assert "FAKEfred" not in encode(DB(c).all("select * from " + table)) + caplog.text


@pytest.mark.parametrize("fault", ["bad", "overlap", "denied"])
def test_incomplete(setup, fault):
    def broken(p, q, h):
        status, page, headers = synthetic(p, q, h)
        if page["offset"]:
            if fault == "denied":
                return 403, {}, {}
            page["observations"][0].update(
                {"value": "NaN"} if fault == "bad" else {"realtime_start": "2026-02-01"}
            )
        return status, page, headers

    with Peer(broken) as peer, pytest.raises(Denied):
        sample(*setup, peer)
    with setup[0].connect() as c:
        assert len(DB(c).all("select * from provider_result")) == 1
