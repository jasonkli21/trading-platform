"""Handwritten calibration examples. No database or walkthrough IDs."""

from datetime import date

from ..research import CONCEPT


def pair(role, sales):
    return [
        dict(
            role=role,
            ref=ref,
            source="sec:42",
            kind="fact",
            quarter="Q2",
            scope="consolidated",
            scale=1,
            concept=CONCEPT,
            currency="USD",
            basis="us-gaap",
            unit="USD",
            year=y,
            period=f"{y}-06-30",
            start=f"{y}-04-01",
            value=v,
        )
        for y, ref, v in [(2025, "a", 200), (2026, "b", sales)]
    ]


def accounts():
    return [
        dict(
            role="supplier",
            source="s",
            family="s",
            period="2026-06-30",
            ref="s",
            quote="A supply interruption delayed shipments.",
            span=[3, 43],
        ),
        dict(
            role="customer",
            source="c",
            family="c",
            period="2026-06-30",
            ref="c",
            quote="No supply interruption delayed shipments.",
            span=[3, 44],
        ),
    ]


def rates(long):
    return [
        dict(entity=k, ref=ref, day=date(2024, 1, 1), body=dict(value=v, unit="%"))
        for k, ref, v in [("10Y", "l", long), ("2Y", "s", "3.0")]
    ]


# Source inputs, proposed relationship, references and proposed follow-up.
CASES = {
    "company": [
        (pair("company", 160), "decline", "ab", "comparative"),
        (pair("company", 230), "growth", "ab", "comparative"),
        (pair("company", 190), "growth", "ab", "comparative"),
    ],
    "industry": [
        (pair("peer", 175), "partial", "ab", "peer_filing"),
        (pair("peer", 245), "partial", "ab", "peer_filing"),
        (pair("peer", 170), "partial", "ac", "peer_filing"),
    ],
    "news": [
        (accounts(), "conflict", "sc", "shipment_disclosure"),
        (accounts()[::-1], "conflict", "sc", "shipment_disclosure"),
        (accounts(), "conflict", "cs", "shipment_disclosure"),
    ],
    "thesis": [
        (pair("company", 140), "supported", "ab", "shipment_disclosure"),
        (pair("company", 210), "weakened", "ab", "shipment_disclosure"),
        (pair("company", 220), "supported", "ab", "shipment_disclosure"),
    ],
    "macro": [
        (rates("3.75"), "spread", "ls", "vintage"),
        (rates("2.75"), "spread", "ls", "vintage"),
        (rates("2.5"), "spread", "sl", "vintage"),
    ],
}

# Each fourth recording declines to infer beyond the retained material.
for analyst, incomplete in {
    "company": pair("company", 150)[:1],
    "industry": pair("peer", 120)[:1],
    "macro": rates("4.0")[:1],
    "news": accounts()[:1],
    "thesis": pair("company", 100)[:1],
}.items():
    CASES[analyst].append((incomplete, "abstain", "", ""))
