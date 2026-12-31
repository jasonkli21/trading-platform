"""Decimal research formulas. All returns and margins are fractions."""

from datetime import date, timedelta
from decimal import Decimal as D

from ..integrations.policy import need
from .corpus import FIELDS, FLOWS, STOCKS


def ratio(x, y):
    return x / y if x is not None and y is not None and y > 0 else None


def growth(x, y):
    z = ratio(x, y)
    return z - 1 if z is not None else None


def standalone(name, current, prior):
    need(
        name in FLOWS
        and all(
            current[k] == prior[k] for k in ("fy", "start", "unit", "scope", "basis", "revision")
        )
        and current["quarter"] == prior["quarter"] + 1
        and current["quarter"] in (2, 3, 4)
        and 84 <= (current["end"] - prior["end"]).days <= 98,
        "Incompatible cumulative inputs",
    )
    return current["value"] - prior["value"]


def parse(row):
    b = row["body"]
    if b.get("missing"):
        return {}
    end = date.fromisoformat(row["day"])
    need(
        b["context"] == "standalone quarter"
        and b["form"] in ("10-Q", "10-K", "10-Q/A", "10-K/A")
        and b["accession"].startswith(b["cik"] + "-"),
        "Unsupported filing",
    )
    out: dict = {}
    for k, f in b["facts"]["us-gaap"].items():
        if k not in FIELDS:
            continue
        unit = "shares" if k in ("shares", "diluted") else "USD/share" if k == "eps" else "USD"
        rows = f["units"].get(unit, [])
        if len(rows) != 1:
            continue
        x = rows[0]
        if (
            x["scope"] != "consolidated"
            or x["end"] != row["day"]
            or x["accn"] != b["accession"]
            or x["scale"] not in (0, 3, 6)
        ):
            continue
        if k in STOCKS:
            if x["start"] is not None:
                continue
        elif not x["start"] or not 84 <= (end - date.fromisoformat(x["start"])).days <= 97:
            continue
        v = D(str(x["val"])) * D(10) ** (x["scale"] - (0 if k == "eps" else 6))
        if v.is_finite():
            out[k] = v
    out["prior"] = D(str(b["comparative"])) if b["comparative"] is not None else None
    return out


def capital(x):
    return x["short"] + x["long"] + x["equity"] - x["cash"]


def financial(rows, price, tax=D(".25")):
    if not rows or rows[-1]["body"].get("missing"):
        return {}
    history = [parse(r) for r in rows[-5:]]
    x = history[-1]

    def consecutive(n):
        if len(history) < n or not all(history[-n:]):
            return False
        periods = [date.fromisoformat(r["day"]) for r in rows[-n:]]
        fiscal = [r["body"]["fy"] * 4 + r["body"]["quarter"] for r in rows[-n:]]
        return (
            all(85 <= (b - a).days <= 98 for a, b in zip(periods, periods[1:], strict=False))
            and fiscal == list(range(fiscal[0], fiscal[0] + n))
            and (n < 5 or (periods[-1] - periods[0]).days <= 367)
        )

    out = dict(x)

    def trailing(k):
        facts = history[-4:]
        if not consecutive(4) or not all(k in h for h in facts):
            return None
        for prior, current in zip(rows[-4:], rows[-3:], strict=False):
            start = current["body"]["facts"]["us-gaap"][k]["units"]["USD"][0]["start"]
            if date.fromisoformat(start) != date.fromisoformat(prior["day"]) + timedelta(days=1):
                return None
        return sum(h[k] for h in facts)

    def add(name, fn):
        try:
            out[name] = fn()
        except (KeyError, TypeError):
            out[name] = None

    add("yoy", lambda: growth(x["sales"], x["prior"]))
    if consecutive(2):
        p = history[-2]
        add("sequential", lambda: growth(x["sales"], p["sales"]))
        add("acceleration_pp", lambda: 100 * (out["yoy"] - growth(p["sales"], p["prior"])))
        add("share_change", lambda: growth(x["shares"], p["shares"]))
    if consecutive(5):
        out["original_prior"] = history[0].get("sales")
    add("debt", lambda: x["short"] + x["long"])
    add("net_debt", lambda: out["debt"] - x["cash"])
    add("current_ratio", lambda: ratio(x["assets"], x["liabilities"]))
    add("debt_equity", lambda: ratio(out["debt"], x["equity"]))
    add("market_cap", lambda: price * x["shares"] if x["shares"] > 0 else None)
    for prefix, values in [
        ("", x),
        (
            "ttm_",
            {k: value for k in FLOWS if (value := trailing(k)) is not None},
        ),
    ]:
        if prefix:
            out.update({"ttm_" + k: v for k, v in values.items()})
        add(prefix + "fcf", lambda v=values: v["ocf"] - v["capex"] if v["capex"] >= 0 else None)
        for k in ("gross", "operating", "income", "fcf"):
            add(
                prefix + k + "_margin",
                lambda key=prefix + k, den=prefix + "sales": ratio(out[key], out[den]),
            )
    for k, den in [("pe", "income"), ("ps", "sales"), ("pfcf", "fcf")]:
        add(k, lambda field=den: ratio(out["market_cap"], out["ttm_" + field]))
    if tax is not None and 0 <= tax <= 1 and consecutive(5):
        add(
            "roic",
            lambda: ratio(out["ttm_operating"] * (1 - tax), (capital(x) + capital(history[0])) / 2),
        )
    return out


def returns(bars):
    result: list[D | None] = []
    for prev, b in zip(bars, bars[1:], strict=False):
        if not b or not prev or "close" not in b or "close" not in prev:
            result.append(None)
            continue
        need(b["basis"] == prev["basis"] == "raw-actions", "Mixed price basis")
        action = b["action"]
        value = D(b["close"])
        if action:
            need(
                action["kind"] in ("split", "dividend") and D(action["value"]) > 0,
                "Unsupported action",
            )
            value = (
                value * D(action["value"])
                if action["kind"] == "split"
                else value + D(action["value"])
            )
        result.append(value / D(prev["close"]) - 1)
    return result


def levels(rs):
    out = [D(1)]
    for r in rs:
        out.append(out[-1] * (1 + r))
    return out


def drawdown(xs):
    peak = xs[0]
    worst = D(0)
    recovery = None
    target = None
    for i, x in enumerate(xs):
        peak = max(peak, x)
        if x / peak - 1 < worst:
            worst, target, recovery = x / peak - 1, peak, None
        if target and x >= target and recovery is None:
            recovery = i
    return worst, recovery, xs[-1] / peak - 1


def centered(xs):
    mean = sum(xs) / len(xs)
    return [x - mean for x in xs]


def correlation(xs, ys):
    a, b = centered(xs), centered(ys)
    return ratio(
        sum(x * y for x, y in zip(a, b, strict=True)),
        D(sum(x * x for x in a) * sum(y * y for y in b)).sqrt(),
    )


def market_metrics(bars, broad, sector, windows):
    out: dict = {}
    if not bars:
        return out
    rs = returns(bars)
    if bars[-1] and "close" in bars[-1]:
        out["close"] = D(bars[-1]["close"])
    if rs:
        out["daily_return"] = rs[-1]
    if out.get("close") is not None and None not in rs:
        xs = levels(rs)
        worst, recovered, current = drawdown(xs)
        out.update(level=xs[-1], worst=worst, drawdown=current, recovery_index=recovered)
    for w in windows:
        xs = rs[-w:]
        if len(xs) < w or None in xs:
            continue
        v = levels(xs)[-1]
        out[f"return_{w}"] = v - 1
        out[f"volatility_{w}"] = (sum(x * x for x in centered(xs)) * 252 / (w - 1)).sqrt()
        if all("volume" in b for b in bars[-w:]):
            out[f"volume_{w}"] = D(sum(b["volume"] for b in bars[-w:])) / w
        for name, ref in (("broad", broad), ("sector", sector)):
            ys = returns(ref[-w - 1 :])
            if len(ys) == w and None not in ys:
                out[f"corr_{name}_{w}"] = correlation(xs, ys)
                out[f"relative_{name}_{w}"] = v / levels(ys)[-1] - 1
    return out
