import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from app.core import DB, encode
from app.demo import stamp
from app.review import demo, jobs
from app.review import extraction as x
from app.review.history import events

AT = stamp("08-04T23:59")
POLICY = x.Profile(
    "groq", AT, policy="strict-free", dedicated=True, rights=True, no_overage=True, plan="free-only"
)
LINE = "SYN100 2026Q2 consolidated US GAAP revenue 94 vs 100 USD millions [R1]."


def recording(text=LINE, cloud=False):
    content = encode(x.proposal(text))
    if cloud:
        data = dict(success=True, result=dict(response=content))
    else:
        data = dict(
            model=POLICY.model,
            choices=[dict(message=dict(content=content))],
            usage=dict(total_tokens=90),
        )
    return x.Recording(encode(data).encode(), [])


@pytest.mark.parametrize("provider", ["groq", "cloudflare"])
def test_boundary(setup, provider, monkeypatch):
    e, s = setup
    monkeypatch.setenv("GROQ_API_KEY", "private-secret")
    p = replace(POLICY, provider=provider)
    transport = recording(cloud=provider == "cloudflare")
    for changes in (
        dict(policy="off"),
        dict(rights=False),
        dict(dedicated=False),
        dict(no_overage=False),
        dict(plan="paid"),
        dict(checked=AT - timedelta(days=1)),
        dict(provider="gemini"),
        dict(model="unknown"),
        dict(neuron_ceiling=0),
    ):
        assert (
            x.extract(
                e, replace(p, **changes), "private-context", LINE, transport, clock=lambda: AT
            )
            is None
        )
    assert x.extract(e, p, "private-context", LINE + " Log in", transport, clock=lambda: AT) is None
    assert not transport.requests
    for _ in range(2):
        assert x.extract(e, p, "private-context", LINE, transport, clock=lambda: AT) == x.proposal(
            LINE
        )
    assert len(transport.requests) == 1
    url, data = transport.requests[0]
    assert url.startswith(
        "https://api.groq.com/" if provider == "groq" else "https://api.cloudflare.com/"
    )
    assert "private" not in encode(data) and data["max_tokens"] == 256
    with e.connect() as c:
        db = DB(c)
        assert len(events(db, "extraction")) == 1
        assert bool(db.one("select consumed from extraction_reservation")["consumed"]) == (
            provider == "groq"
        )


def test_last_slot_and_crash(setup):
    e, s = setup

    def claim(key):
        return x.reserve(e, POLICY, key, "question", dict(tokens=1000, requests=1, neurons=0), AT)[
            0
        ]

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(claim, ["one", "two"])) == ["minute", "reserved"]
    with e.connect() as c:
        info = x.windows(DB(c), POLICY, AT + timedelta(minutes=1), "question")
        assert info["remaining"]["tokens"] == 7000
    timeout = recording()
    timeout.status = 0
    assert (
        x.extract(e, POLICY, "question", LINE, timeout, clock=lambda: AT + timedelta(minutes=2))
        is None
    )
    assert (
        x.extract(e, POLICY, "question", LINE, timeout, clock=lambda: AT + timedelta(minutes=3))
        is None
    )
    assert len(timeout.requests) == 1
    assert (
        x.reserve(e, POLICY, "three", "question", dict(requests=1), AT + timedelta(minutes=5))[0]
        == "investigation"
    )
    demo.demo(e, s)
    with e.connect() as c:
        assert events(DB(c), "weekly")[0]["body"]["output"]["runs"]
        jobs.verify(DB(c))


def test_retry_hint(setup):
    e, s = setup
    transport = x.Recording(b"", [], 429, 300)
    x.extract(e, POLICY, "q", LINE, transport, clock=lambda: AT)
    x.extract(
        e,
        POLICY,
        "other",
        LINE.replace("SYN100", "SYN101"),
        transport,
        clock=lambda: AT + timedelta(minutes=2),
    )
    assert len(transport.requests) == 1


def test_labelled():
    rows = json.loads((Path(__file__).parent / "fixtures/extraction.json").read_text())
    for i, (category, text, expected, changes) in enumerate(rows):
        # Hand-labelled proposals independent of the adapter's parser.
        issuer, period, value, prior, scale, rev, polarity = (
            ("SYN777", "2025Q2", 102, 100, 1000000, "R2", "weaken")
            if i < 2
            else ("SYN440", "2024Q1", 91, 100, 1, "R1", "support")
            if i == 2
            else ("SYN333", "2024Q2", 83, 92, 1000000, "R1", "support")
        )
        claim = dict(
            issuer=issuer,
            period=period,
            value=value,
            prior=prior,
            scale=scale,
            unit="USD",
            basis="US GAAP",
            revision=rev,
            quote=text,
            start=0,
            end=len(text),
            polarity=polarity,
            abstain=False,
        )
        assert bool(x.validate(text, claim | changes)) == expected, category


def test_budget_in_native_units_and_invalid_output(setup):
    e, s = setup
    for p in (replace(POLICY, daily_tokens=1), replace(POLICY, provider="cloudflare", neurons=99)):
        t = recording()
        assert x.extract(e, p, "run", LINE, t, clock=lambda: AT) is None and not t.requests
    t = recording()
    t.response = t.response.replace(b"support", b"weaken")
    assert x.extract(e, POLICY, "run", LINE, t, clock=lambda: AT) is None
    with e.connect() as c:
        assert events(DB(c), "extraction")[0]["body"]["output"] is None


def test_cache_rechecks_binding_and_retry_floor(setup):
    e, _ = setup
    t = recording()
    assert x.extract(e, POLICY, "q", LINE, t, clock=lambda: AT)
    with e.begin() as c:
        DB(c).run(
            """update review_event set body=jsonb_set(body,'{output,issuer}','"SYN101"') where kind='extraction'"""
        )
    assert x.extract(e, POLICY, "q", LINE, t, clock=lambda: AT) is None
    assert len(t.requests) == 1
    fail = x.Recording(b"", [], 429, "invalid")
    for i in (1, 2):
        x.extract(
            e,
            replace(POLICY, minute=5),
            "other",
            LINE.replace("SYN100", f"SYN10{i}"),
            fail,
            clock=lambda: AT + timedelta(minutes=2),
        )
    assert len(fail.requests) == 1


def test_interrupted_dispatch_across_midnight(setup, monkeypatch):
    e, _ = setup
    t = recording()

    def killed(self, url, body, **kwargs):
        self.requests.append((url, body))
        raise SystemExit

    monkeypatch.setattr(x.Recording, "post", killed)
    p = replace(POLICY, daily=1)
    with pytest.raises(SystemExit):
        x.extract(e, p, "q", LINE, t, clock=lambda: AT)
    for line in (LINE, LINE.replace("SYN100", "SYN101")):
        assert x.extract(e, p, "q", line, t, clock=lambda: AT + timedelta(minutes=2)) is None
    assert len(t.requests) == 1
    with e.connect() as c:
        assert DB(c).one("select status from extraction_reservation")["status"] == "reserved"
