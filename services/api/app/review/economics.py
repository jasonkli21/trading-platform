"""Independent postings for observed activity. Shared paper action order and closing audit."""

from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from decimal import localcontext

from ..core import clean, market, next_session, session_open
from ..paper.inputs import Action, Bar, sessions
from ..paper.journal import require
from ..paper.ledger import Ledger
from .history import instant


def post(spec, rows):
    assets = spec["assets"]
    initial = spec["opening"]
    qty = [D(initial["positions"][a]) for a in assets]
    book = Ledger(assets, D(initial["cash"]), qty)
    bars = [Bar.model_validate(b) for b in spec["bars"]]
    require([b.day for b in bars] == sessions(bars[0].day, bars[-1].day), "Missing session", 422)
    actions: dict = defaultdict(list)
    for action in spec["actions"]:
        a = Action.model_validate(action)
        actions[a.day].append(a)
    by_day: dict = defaultdict(list)
    for r in rows:
        t = instant(r["executed"])
        day = t.date()
        require(
            bars[0].day < day <= bars[-1].day
            and market.is_session(day)
            and session_open(day) <= t <= market.close(day),
            "Execution outside covered sessions",
            422,
        )
        by_day[day].append(r)
    orders: dict = {}
    for index, b in enumerate(bars):
        if index:
            book.begin(b.day, actions[b.day])
            # The next partial must quote both quantity and order total in new shares.
            for action in actions[b.day]:
                if action.kind == "split":
                    for k, ((asset, side, total), remaining) in orders.items():
                        if asset == action.asset and remaining:
                            orders[k] = (
                                (asset, side, total * action.value),
                                remaining * action.value,
                            )
        # IDs cannot establish which side funded the other at the same instant.
        sides: dict = defaultdict(set)
        for fill in by_day[b.day]:
            if fill["kind"] != "cancel":
                sides[instant(fill["executed"])].add(fill["side"])
        require(
            all(len(group) == 1 for group in sides.values()),
            "Ambiguous simultaneous buy and sale",
            422,
        )
        for r in sorted(
            by_day[b.day], key=lambda v: (instant(v["executed"]), v["kind"] == "cancel", v["event"])
        ):
            key = (r["source"], r["order"])
            contract = (r["asset"], r["side"], D(r["total"]))
            old, remaining = orders.get(key, (contract, D(r["total"])))
            units = D(r["quantity"])
            require(old == contract and units <= remaining, "Order size or identity conflict", 422)
            orders[key] = (contract, remaining - units)
            if r["kind"] == "cancel":
                require(units == remaining, "Cancel exactly the unfilled remainder", 422)
                continue
            i = assets.index(r["asset"])
            signed = units if r["side"] == "buy" else -units
            fee, price = D(r["fee"]), D(r["price"])
            net = -signed * price - fee
            settlement = date.fromisoformat(r["settlement"])
            require(
                settlement in (b.day, next_session(b.day)), "Unsupported settlement session", 422
            )
            if net > 0 and settlement > b.day:
                book.due += net
            else:
                book.cash += net
            book.qty[i] += signed
            require(book.cash >= 0 and book.qty[i] >= 0, "Unfunded purchase or short sale", 422)
            book.events.append(
                dict(
                    kind="fill",
                    day=b.day,
                    asset=r["asset"],
                    units=signed,
                    price=price,
                    fee=fee,
                    amount=net,
                    event=r["event"],
                )
            )
        book.mark(b, opening=not index)
    return dict(
        values=book.values, events=book.events, remaining=sum((v for _, v in orders.values()), D(0))
    )


def alternatives(spec):
    if "paths" in spec:
        return spec["paths"]
    first, second = spec["bars"][1:3]
    results = {}
    for label, bar, maximum in (
        ("model", first, spec["target"]),
        ("delayed", second, spec["target"]),
        ("selected", first, spec["selected"]),
        ("hypothetical skip", first, 0),
    ):
        price = D(bar["open"][0])
        size = min(D(maximum), D(spec["opening"]["cash"]) // price)
        day = date.fromisoformat(bar["day"])
        rows = (
            [
                dict(
                    event=label,
                    kind="fill",
                    order=label,
                    source="model",
                    asset=spec["assets"][0],
                    side="buy",
                    total=size,
                    quantity=size,
                    price=price,
                    fee=0,
                    executed=session_open(day).isoformat(),
                    settlement=bar["day"],
                )
            ]
            if size
            else []
        )
        results[label] = post(spec, rows)
    return results


def bridge(spec, path, unrelated):
    # Revalue each signed fill to the terminal mark, including subsequent splits
    # and distribution entitlements. Timing uses that day's open, then execution.
    terms = dict(
        quantity=D(0), timing=D(0), execution=D(0), fees=D(0), actions=D(0), unrelated=D(0)
    )
    prices = {b["day"]: b["open"] for b in spec["bars"]}
    for f in path["events"]:
        if f["kind"] != "fill":
            continue
        asset = f["asset"]
        idx = spec["assets"].index(asset)
        qty = D(f["units"])
        terminal = D(spec["bars"][-1]["close"][idx])
        reference = D(spec["bars"][1]["open"][idx])
        opening = D(prices[str(f["day"])][idx])
        extra = D(0)
        adjusted = qty
        # Express the reference in the shares outstanding at execution.
        for a in spec["actions"]:
            if (
                a["asset"] == asset
                and a["kind"] == "split"
                and spec["bars"][1]["day"] < a["day"] <= str(f["day"])
            ):
                reference /= D(a["value"])
        for a in sorted(spec["actions"], key=lambda a: (a["day"], a["kind"] == "split")):
            if a["asset"] != asset or a["day"] <= str(f["day"]):
                continue
            if a["kind"] == "split":
                adjusted *= D(a["value"])
            elif a["kind"] == "dividend":
                extra += adjusted * D(a["value"])
        parts = dict(
            quantity=adjusted * terminal - qty * reference,
            timing=qty * (reference - opening),
            execution=qty * (opening - D(f["price"])),
            fees=-D(f["fee"]),
            actions=extra,
        )
        if f.get("event") in unrelated:
            terms["unrelated"] += sum(parts.values())
        else:
            for k, v in parts.items():
                terms[k] += v
    return terms


def calculate(spec, rows, links):
    with localcontext() as ctx:
        ctx.prec = 44
        observed = post(spec, rows)
        end = observed["values"][-1]
        gaps = []
        control = spec.get("control")
        opening = observed["values"][0]
        if not spec.get("complete") or not control:
            gaps.append("Statement, actions or membership incomplete")
        if D(spec["opening"]["total"]) != opening["nav"]:
            gaps.append("Opening balance differs")
        if control:
            for key in ("cash", "nav", "unsettled", "receivable", "flow"):
                actual = end[key] if key != "flow" else sum(v["flow"] for v in observed["values"])
                if D(control[key]) != actual:
                    gaps.append("Closing " + key + " differs")
            if list(map(D, control["quantity"])) != end["quantity"]:
                gaps.append("Closing positions differ")
        if observed["remaining"]:
            gaps.append("Order remainder unresolved")
        if any(r["kind"] != "cancel" and r["settlement"] > str(end["day"]) for r in rows):
            gaps.append("Pending settlement")
        if end["unsettled"]:
            gaps.append("Unsettled proceeds")
        fills = [r for r in rows if r["kind"] != "cancel"]
        if any(r["event"] not in links for r in fills):
            gaps.append("Unmatched execution")
        if any(links.get(r["event"]) in spec.get("invalidated", []) for r in fills):
            gaps.append("Proposal invalidated")
        if spec.get("silent"):
            gaps.append("No recorded selection")
        unrelated = {k for k, v in links.items() if v == "unrelated"}
        paths = {**alternatives(spec), "observed": observed}
        totals = {}
        components = {}
        for name, path in paths.items():
            values = path["values"]
            if (
                len(values) != len(observed["values"])
                or any(
                    str(a["day"]) != str(b["day"])
                    or D(a["flow"]) != b["flow"]
                    or list(map(D, a["marks"])) != list(b["marks"])
                    for a, b in zip(values, observed["values"], strict=False)
                )
                or D(values[0]["nav"]) != opening["nav"]
                or list(map(D, values[0]["quantity"])) != opening["quantity"]
            ):
                gaps.append(name + " has a different basis")
            v = values[-1]
            totals[name] = dict(
                cash=D(v["cash"]),
                equity=D(v["nav"]),
                positions=v["quantity"],
                net=D(v["wealth"]) - 1,
            )
            components[name] = bridge(spec, path, unrelated if name == "observed" else set())
        comparisons = []
        for name, base in [
            *((n, "model") for n in paths if n != "model"),
            ("observed", "selected"),
        ]:
            diff = totals[name]["equity"] - totals[base]["equity"]
            terms = {k: v - components[base][k] for k, v in components[name].items()}
            residual = diff - sum(terms.values())
            if residual:
                gaps.append("Unexplained residual " + str(residual))
            comparisons.append(dict(path=name, base=base, gap=diff, residual=residual, **terms))
        return clean(
            dict(
                start=opening["day"],
                end=end["day"],
                cash=end["cash"],
                equity=end["nav"],
                quantity=end["quantity"],
                unsettled=end["unsettled"],
                receivable=end["receivable"],
                gaps=gaps,
                paths={} if gaps else totals,
                comparisons=[] if gaps else comparisons,
                events=observed["events"],
            )
        )
