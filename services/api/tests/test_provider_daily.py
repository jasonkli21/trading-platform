from datetime import date

import pytest

from app.demo import MAIN, stamp
from app.integrations.disclosures import Disclosures, comparison
from app.integrations.peer import Peer
from app.integrations.policy import Denied
from app.integrations.story import Issuer, daily, prices
from app.providers import Fault, Live


def test_story(setup):
    assert daily(*setup)["etf"]["raw"] == ["100", "51"]


def test_range(setup):
    last = date(2026, 11, 27)
    body = prices()
    body[0]["date"] = "2026-11-25"
    body[1]["date"] = "2026-11-27"
    with Peer(lambda *_: (200, body, {})) as peer:
        d = Disclosures(*setup, peer)
        assert comparison(d.daily("ABC", date(2026, 11, 25), last), last)["percent"] == "2.00"
        body.pop()
        assert "gap" in comparison(d.daily("ABC", date(2026, 11, 24), last), last)
        body.extend(body)
        with pytest.raises(Denied):
            d.daily("ABC", date(2026, 11, 23), last)


def test_scoped(setup):
    issuer = Issuer()
    with Peer(lambda p, q, h: (403, {}, {}) if "prices" in p else issuer(p, q, h)) as peer:
        d = Disclosures(*setup, peer)
        with pytest.raises(Denied):
            d.daily("ABC", date(2026, 8, 3), date(2026, 8, 4))
        assert len(d.fetch("poll", MAIN, stamp("08-04T20:08"), {})) == 2
    with pytest.raises(Fault, match="held"):
        Live.get(None, "/anything")


def test_bad_locator_never_dispatched(setup):
    with Peer(Issuer()) as peer:
        d = Disclosures(*setup, peer)
        at = stamp("08-04T20:08")
        items = d.fetch("poll", MAIN, at, {})
        items[0]["url"] = "https://example.invalid/report.htm"
        with pytest.raises(Denied, match="reference"):
            d.fetch("facts", MAIN, at, dict(notices=items))
        assert len(peer.calls) == 2
