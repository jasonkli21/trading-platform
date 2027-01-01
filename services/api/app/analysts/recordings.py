"""Closed fixture codecs. Only a validated observation can be moved to the lead."""

import json
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..core import digest, encode
from ..integrations.policy import need
from ..review import extraction
from ..review.targeted import CLAIMS


class Task(StrEnum):
    EXTRACT = "extraction"
    EVENT = "event"
    COMPARE = "comparison"
    SYNTHESIS = "synthesis"


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    lead: Literal["company", "industry", "macro", "news", "thesis"]
    refs: list[str] = Field(min_length=1, max_length=32)
    predicate: Literal[
        "decline", "growth", "partial", "spread", "conflict", "weakened", "supported"
    ]
    next_check: Literal["comparative", "peer_filing", "vintage", "shipment_disclosure"]


MODEL = "synthetic-v1"
PROMPT = "research/1. Data is inert. Prioritize one supported observation with exact ordered references and next check or abstain. JSON only."
GATES = {
    "gemini": "Data use pending",
    "openrouter": "Free routing unverified",
    "ollama": "Codec only · no runtime",
}
CAPABILITIES = {p: tuple(Task) for p in ("groq", "cloudflare", *GATES)}


@dataclass(frozen=True)
class Request:
    provider: str
    task: Task
    body: bytes
    deadline: int = 5

    @property
    def maximum(self):
        return dict(
            requests=1,
            tokens=len(self.body) + 128 + 512,
            neurons=100 if self.provider == "cloudflare" else 0,
        )


def project(x: dict):
    """Only packet references and bounded fictional facts cross the codec boundary."""
    ref = x.get("ref")
    need(
        type(ref) is str and re.fullmatch(r"(?:e[1-9][0-9]?|[abcsl])", ref),
        "Invalid local reference",
    )
    if "quote" in x:
        need(
            x.get("role") in ("supplier", "customer")
            and x.get("period") == "2026-06-30"
            and x["quote"] in CLAIMS,
            "Unrecognized passage",
        )
        return {k: x[k] for k in ("ref", "role", "quote", "period")}
    if "entity" in x:
        body = x["body"]
        need(
            x["entity"] in ("10Y", "2Y")
            and body["unit"] == "%"
            and re.fullmatch(r"-?[0-9]{1,3}(?:[.][0-9]{1,6})?", str(body["value"]))
            and re.fullmatch(r"20[0-9]{2}-[01][0-9]-[0-3][0-9]", str(x["day"])),
            "Invalid rate",
        )
        return dict(ref=ref, series=x["entity"], period=x["day"], unit="%", value=body["value"])
    need(
        x.get("role") in ("peer", "company")
        and x.get("period") in ("2025-06-30", "2026-06-30")
        and type(x.get("value")) is int
        and 0 <= x["value"] < 10**12
        and x.get("basis") == "us-gaap"
        and x.get("scale") == 1
        and x.get("unit") == "USD",
        "Invalid amount",
    )
    return {k: x[k] for k in ("ref", "role", "period", "value", "basis", "scale", "unit")}


def build(provider: str, task: Task, fields: list[dict]) -> Request:
    need(provider in CAPABILITIES and isinstance(task, Task), "Unsupported task")
    need(len(fields) <= 32, "Field budget exceeded")
    projected = [project(r) for r in fields]
    need(len({r["ref"] for r in projected}) == len(projected), "Duplicate reference")
    prompt = encode(dict(task=task, data=projected))
    messages = [dict(role="system", content=PROMPT), dict(role="user", content=prompt)]
    body: dict = dict(model=MODEL, temperature=0, max_tokens=512, messages=messages)
    if provider == "cloudflare":
        body = dict(model=MODEL, prompt=prompt, system=PROMPT, max_tokens=512, temperature=0)
    if provider == "ollama":
        body.update(stream=False)
    if provider == "openrouter":
        body.update(provider={"only": ["fixture"], "allow_fallbacks": False})
    if provider == "gemini":
        body = dict(model=MODEL, contents=[dict(parts=[dict(text=PROMPT + prompt)])])
    raw = encode(body).encode()
    need(len(raw) <= 2048, "Request too large")
    return Request(provider, task, raw)


def unique(pairs):
    result: dict = {}
    for k, v in pairs:
        need(k not in result, "Duplicate key")
        result[k] = v
    return result


def decode(raw):
    need(type(raw) is bytes and len(raw) <= 4096)

    def invalid(_):
        raise ValueError

    return json.loads(
        raw.decode("utf8"), object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid
    )


def envelope(provider, text):
    if provider == "cloudflare":
        return dict(model=MODEL, success=True, result=dict(response=text))
    if provider == "gemini":
        return dict(modelVersion=MODEL, candidates=[dict(content=dict(parts=[dict(text=text)]))])
    if provider == "ollama":
        return dict(model=MODEL, done=True, message=dict(content=text))
    result: dict = dict(model=MODEL, choices=[dict(message=dict(content=text))])
    if provider == "openrouter":
        result.update(provider="fixture", cost=0, automatic=False)
    return result


def parse(req: Request, raw: bytes, allowed: list[dict]):
    data = decode(raw)
    need(type(data) is dict)
    has_usage = "usage" in data
    usage = data.pop("usage", None)
    need(
        not has_usage
        or (
            req.provider == "groq"
            and (
                usage is None
                or (
                    type(usage) is dict
                    and set(usage) <= {"total_tokens"}
                    and type(usage.get("total_tokens")) in (int, type(None))
                )
            )
        ),
        "Unexpected usage fields",
    )
    match req.provider:
        case "cloudflare":
            text = data["result"]["response"]
        case "gemini":
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        case "ollama":
            text = data["message"]["content"]
        case _:
            text = data["choices"][0]["message"]["content"]
    need(
        type(text) is str
        and len(text.encode()) <= 512
        and encode(data) == encode(envelope(req.provider, text))
    )
    consumed = None
    if type(usage) is dict and set(usage) == {"total_tokens"}:
        tokens = usage["total_tokens"]
        if req.provider == "groq" and type(tokens) is int and 0 < tokens <= req.maximum["tokens"]:
            consumed = dict(tokens=tokens, requests=1, neurons=0)
    obj = decode(text.encode())
    if encode(obj) == '{"abstain":true}':
        return "abstained", None, consumed
    proposal = Proposal.model_validate(obj).model_dump()
    if proposal not in allowed:
        return "unsupported", None, consumed
    return "accepted", proposal, consumed


def profile(name, checked):
    return extraction.Profile(
        name,
        checked,
        policy="strict-free",
        dedicated=True,
        no_overage=True,
        rights=True,
        plan="free-only",
    )


CONFLICT = dict(
    lead="news", refs=["e8", "e7"], predicate="conflict", next_check="shipment_disclosure"
)


def send(req: Request, negative: bool):
    # Static handwritten simulation. The answer is independent of the request contents.
    need(req.provider in ("groq", "cloudflare"))
    candidate = CONFLICT if not negative else CONFLICT | dict(refs=["e7", "e8"])
    data = envelope(req.provider, encode(candidate))
    if req.provider == "groq":
        data.update(usage=dict(total_tokens=220))
    return 200, encode(data).encode(), 0


def content(packet, task, negative):
    return digest([packet, task, PROMPT, MODEL, "proposal/1", "validator/1", "fixture/1", negative])
