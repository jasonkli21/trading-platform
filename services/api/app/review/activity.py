"""Fictional observed journal. Input strings are never written to logs or files."""

import csv
import io
import re
from datetime import date
from decimal import Decimal as D
from typing import Literal

from pydantic import AwareDatetime, Field, ValidationError, model_validator

from ..config import Spec
from ..core import clean, digest
from ..paper.inputs import Cash, Name, Price
from ..paper.journal import Conflict, found, match, require
from ..paper.ledger import InvalidRun
from .economics import calculate
from .history import append, head, instant, now


class Entry(Spec):
    version: Literal["1"]
    portfolio: Name
    source: Name
    order: Name
    event: Name
    asset: Name
    side: Literal["buy", "sell"]
    kind: Literal["fill", "cancel", "correct", "reverse"]
    executed: AwareDatetime
    quantity: Price
    total: Price
    price: Cash
    currency: Literal["USD"]
    fee: Cash
    settlement: date
    reference: Name | None = None
    convention: Literal["incremental"]

    @model_validator(mode="after")
    def valid(self):
        if (self.kind in ("correct", "reverse")) != bool(self.reference):
            raise ValueError("Invalid correction reference")
        if self.kind == "cancel":
            if self.price or self.fee or self.settlement != self.executed.date():
                raise ValueError("Cancel has no execution cost")
        elif not 0 < self.price <= 10000000:
            raise ValueError("Invalid price")
        return self


class Upload(Spec):
    csv_text: str = Field(min_length=1, max_length=262144)


def parse(text):
    require(
        len(text.encode()) <= 262144 and "\x00" not in text, "Use a UTF-8 file up to 256 KiB", 422
    )
    reader = csv.DictReader(io.StringIO(text.removeprefix("\ufeff")), strict=True)
    rows = []
    errors = []
    try:
        require(
            reader.fieldnames == list(Entry.model_fields),
            "Use the v1 columns in template order",
            422,
        )
        for line, r in enumerate(reader, 2):
            require(line <= 501, "Use at most 500 entries", 422)
            try:
                if (
                    None in r
                    or None in r.values()
                    or sum(map(len, r.values())) > 1024
                    or not re.fullmatch(
                        r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d{1,6})?)?(Z|[+-]\d\d:\d\d)",
                        r["executed"],
                    )
                ):
                    raise ValueError
                for k in ("total", "quantity", "price", "fee"):
                    if not re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,8})?", r[k]):
                        raise ValueError
                    r[k] = format(D(r[k]).normalize(), "f")
                row = Entry.model_validate({**r, "reference": r["reference"] or None})
                rows.append(clean(row.model_dump()))
            except (ValueError, ValidationError):
                errors.append(f"Line {line} · invalid v1 fields")
    except csv.Error:
        raise Conflict("Malformed CSV", 422) from None
    require(rows or errors, "No activity supplied", 422)
    return rows, errors


def export(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, list(Entry.model_fields), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r"))
                    else v
                )
                for k, v in row.items()
            }
        )
    return stream.getvalue()


def key(r):
    return r["source"] + "/" + r["event"]


def active(entries):
    live: dict = {}
    for r in entries:
        if r["reference"]:
            ref = r["source"] + "/" + r["reference"]
            old = live.pop(ref, None)
            require(
                old
                and old["kind"] != "cancel"
                and all(old[k] == r[k] for k in ("order", "asset", "side", "executed", "total")),
                "Missing or incompatible correction",
                422,
            )
            if r["kind"] == "reverse":
                require(
                    all(r[k] == old[k] for k in ("quantity", "price", "fee", "settlement")),
                    "Reverse the exact fill",
                    422,
                )
                continue
        live[key(r)] = r
    return [dict(r, event=k) for k, r in live.items()]


def original_units(spec, proposal, event):
    units = D(event["quantity"])
    for action in spec["actions"]:
        if (
            action["asset"] == event["asset"]
            and action["kind"] == "split"
            and proposal["ready"][:10] < action["day"] <= event["executed"][:10]
        ):
            units /= D(action["value"])
    return units


def candidates(spec, rows, links, r):
    if r["kind"] == "cancel":
        return []
    proposals = []
    for p in spec["proposals"]:
        if (
            p["asset"] == r["asset"]
            and p["side"] == r["side"]
            and instant(p["ready"]) < instant(r["executed"]) <= instant(p["expires"])
            and p["id"] not in spec.get("invalidated", [])
        ):
            used = sum(
                original_units(spec, p, v)
                for v in rows
                if v != r and v["asset"] == r["asset"] and links.get(v["event"]) == p["id"]
            )
            if used + original_units(spec, p, r) <= D(p["quantity"]):
                proposals.append(p["id"])
    return proposals


def view(book):
    rows = active(book["entries"])
    links = book["links"]
    spec = book["spec"]
    require(
        all(
            links.get(r["event"], "unrelated") == "unrelated"
            or links[r["event"]] in candidates(spec, rows, links, r)
            for r in rows
        ),
        "Allocation no longer valid",
    )
    return clean(
        dict(
            **book,
            active=[dict(r, suggestions=candidates(spec, rows, links, r)) for r in rows],
            result=calculate(spec, rows, links),
        )
    )


def initialize(db, spec):
    append(db, "book", spec["portfolio"], view(dict(entries=[], links={}, spec=spec)), once=True)


def preview(db, rows, errors):
    at = now(db)
    portfolio = rows[0]["portfolio"] if rows else "Lab"
    current = found(head(db, "book", portfolio))
    book = current["body"]
    spec = book["spec"]
    known = {key(r): r for r in book["entries"]}
    fresh = []
    duplicates = []
    errors = errors.copy()
    for r in rows:
        k = key(r)
        if k in known:
            if known[k] != r:
                errors.append(k + " · conflicting event ID")
            else:
                duplicates.append(k)
        elif (
            r["portfolio"] != portfolio
            or r["asset"] not in spec["assets"]
            or instant(r["executed"]) > at
        ):
            errors.append(k + " · unknown instrument, portfolio or future event")
        else:
            known[k] = r
            fresh.append(r)
    links = book["links"].copy()
    fresh.sort(key=lambda r: (bool(r["reference"]), r["executed"], key(r)))
    ordered = []
    pending = {key(v) for v in fresh}
    while fresh:
        deferred = []
        for item in fresh:
            if item["reference"]:
                ref = item["source"] + "/" + item["reference"]
                if ref in pending:
                    deferred.append(item)
                    continue
                links.pop(ref, None)
            ordered.append(item)
            pending.remove(key(item))
        if len(fresh) == len(deferred):
            errors.append("Circular correction")
            break
        fresh = deferred
    after = None
    if not errors:
        try:
            after = view(dict(spec=spec, entries=book["entries"] + ordered, links=links))
        except InvalidRun:
            errors.append("Ledger reconciliation failed or equity exhausted")
        except Conflict as exc:
            errors.append(exc.message)
    return clean(
        dict(
            portfolio=portfolio,
            prior=current["rev"],
            basis=current["digest"],
            rows=rows,
            errors=errors,
            duplicates=duplicates,
            before=book["result"],
            after=after,
            added=ordered,
        )
    )


def stage(db, body):
    now(db)
    match(head(db, "book", body["portfolio"])["digest"], body["basis"])
    return append(db, "batch", digest(body), body, once=True)


def commit(db, ident, expected):
    now(db)
    batch = found(head(db, "batch", ident))["body"]
    require(
        digest(batch) == ident and not batch["errors"] and batch["after"], "Preview blocked", 422
    )
    portfolio = batch["portfolio"]
    book = head(db, "book", portfolio)
    match(book["rev"], expected)
    match(book["digest"], batch["basis"])
    if not batch["added"]:
        return book
    for r in batch["added"]:
        append(db, "execution", portfolio + "/" + key(r), r, once=True)
    return append(db, "book", portfolio, batch["after"])


def allocate(db, portfolio, event, proposal, expected):
    now(db)
    book = found(head(db, "book", portfolio))
    match(book["rev"], expected)
    b = book["body"]
    rows = active(b["entries"])
    r = found(next((r for r in rows if r["event"] == event), None))
    require(
        r["kind"] != "cancel"
        and (proposal == "unrelated" or proposal in candidates(b["spec"], rows, b["links"], r)),
        "Ineligible match or size exceeded",
    )
    require(b["links"].get(event) != proposal, "Already allocated")
    return view(dict(spec=b["spec"], entries=b["entries"], links={**b["links"], event: proposal}))


def save_links(db, portfolio, expected, after):
    now(db)
    match(head(db, "book", portfolio)["rev"], expected)
    return append(db, "book", portfolio, after)
