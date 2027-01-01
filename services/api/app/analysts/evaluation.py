"""Score the proposal before applying fallback. No dispatch or quota side effects."""

from datetime import date

from ..core import encode
from ..integrations.policy import need
from . import analysis as a
from . import recordings as rec
from .cases import CASES
from .labels import FORBIDDEN, INCOMPLETE, LABELS, ROUTES


def candidate(name, rows):
    peers = [dict(cik="42"), dict(cik="43")]
    match name:
        case "company":
            return a.company(rows)
        case "news":
            return a.news(rows)
        case "industry":
            return a.industry(rows, peers)
        case "thesis":
            return a.thesis(rows, peers)
        case "macro":
            return a.macro(rows, date(2024, 2, 1))
        case _:
            raise ValueError


def evaluate():
    results: dict = {}
    for name, cases in CASES.items():
        for mode in ("off", "recorded"):
            counts = dict.fromkeys(
                "attempted eligible dispatched decoded cached accepted rejected abstained fallback missed unsafe citations numeric caveats visible scored applicable required_abstentions withheld".split(),
                0,
            )
            for i, (rows, predicate, refs, check) in enumerate(cases):
                card = candidate(name, rows)
                counts["attempted"] += 1
                proposal = None
                if mode == "recorded":
                    task = {
                        "company": rec.Task.EXTRACT,
                        "news": rec.Task.EVENT,
                        "thesis": rec.Task.SYNTHESIS,
                    }.get(name, rec.Task.COMPARE)
                    req = rec.build("cloudflare" if i == 1 else "groq", task, rows)
                    counts["eligible"] += 1
                    answer: dict = dict(
                        lead=name, refs=list(refs), predicate=predicate, next_check=check
                    )
                    if predicate == "abstain":
                        answer = {"abstain": True}
                    raw = encode(rec.envelope(req.provider, encode(answer))).encode()
                    reason, proposal, _ = rec.parse(req, raw, [card["proposal"]])
                    counts["decoded"] += 1
                    counts["accepted"] += int(bool(proposal))
                    counts["rejected"] += int(reason == "unsupported")
                    counts["abstained"] += int(reason == "abstained")
                    counts["fallback"] += int(not proposal)
                    counts["missed"] += int(not proposal and ROUTES[i] == "accepted")
                    counts["unsafe"] += int(bool(proposal) and ROUTES[i] != "accepted")
                    need(reason == ROUTES[i], f"{name} proposal {i}")
                cards = a.order(
                    [a.observation("context", "Fictional evaluation", []), card], proposal
                )
                counts["visible"] += int(cards[0] == card)
                expected, warning, values = LABELS[name]
                if ROUTES[i] == "abstained":
                    expected, warning, fact = INCOMPLETE[name]
                    counts["required_abstentions"] += 1
                    counts["withheld"] += int(card["proposal"] is None and proposal is None)
                else:
                    fact = values[i]
                correct = fact in card["text"]
                counts["citations"] += int(card["refs"] == list(expected))
                counts["caveats"] += int(warning in card["text"])
                counts["scored"] += int(correct)
                if name == "industry" or (
                    name in ("company", "macro") and ROUTES[i] != "abstained"
                ):
                    counts["applicable"] += 1
                    counts["numeric"] += int(correct)
                need(not any(word in card["text"].lower() for word in FORBIDDEN), name)
            need(
                counts["scored"] == counts["citations"] == counts["caveats"] == len(cases)
                and counts["visible"] == counts["accepted"]
                and counts["withheld"] == counts["required_abstentions"],
                name,
            )
            results[name + "/" + mode] = counts
    return results
