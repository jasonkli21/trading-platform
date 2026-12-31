from dataclasses import replace

import pytest

from app.core import Settings
from app.integrations.policy import REGISTRY, Denied, Profile, admit, guard, local_proof, readiness

p = local_proof("bars")
c = REGISTRY["bars"]


@pytest.mark.parametrize(
    "changes",
    [
        dict(profile=Profile.OFF),
        dict(profile="unknown"),
        dict(profile=Profile.FREE),
        dict(rights=()),
        dict(remaining=True),
        dict(expires=5),
        dict(territory=""),
        dict(entitlement="sip"),
        dict(purpose="advertising"),
        dict(profile=Profile.BUDGET, allocation="enforced cap", unit_cost=3, budget=2),
    ],
)
def test_closed(changes):
    with pytest.raises(Denied):
        admit(replace(p, **changes), 5, c.origin, c.path)


def test_profiles(monkeypatch):
    s = Settings.load("provider-demo")
    assert "NEVERLOG" not in str(readiness(replace(s, env={"SEC_ID": "NEVERLOG"})))
    for proof in (
        p,
        replace(p, profile=Profile.FREE, allocation="dedicated nonbillable"),
        replace(p, profile=Profile.BUDGET, allocation="enforced cap", unit_cost=2, budget=2),
    ):
        monkeypatch.setenv("PROVIDER_ALPACA", proof.profile.value)
        s = Settings.load("provider-demo")
        assert guard(s, proof, c.origin, c.path, loopback=True) == c
        for origin, path in [
            (c.origin, c.path),
            (c.origin + "/", c.path),
            (c.origin, "/v2/orders"),
        ]:
            with pytest.raises(Denied):
                guard(s, proof, origin, path)
