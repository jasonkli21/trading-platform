"""Paired inference is conditional on a fixed rule. Never treat draws as decisions."""

from decimal import Decimal, localcontext
from math import ceil, prod, sqrt
from random import Random
from statistics import fmean, stdev


def holm(values):
    result: list[float | None] = [None] * len(values)
    bound = 0.0
    for i, (p, j) in enumerate(sorted((p, j) for j, p in enumerate(values) if p is not None)):
        bound = min(1.0, max(bound, p * (len(values) - i)))
        result[j] = bound
    return result


def paired(left, right, length, draws, seed):
    n = len(left)
    if n != len(right) or n < length:
        return None
    # Preserve equality in the centered null, including after regrouping blocks.
    with localcontext() as ctx:
        ctx.prec = 64
        return resample(left, right, length, draws, seed)


def resample(left, right, length, draws, seed):
    n = len(left)
    x, y = list(map(float, left)), list(map(float, right))
    spread = [Decimal(str(a)) - Decimal(str(b)) for a, b in zip(left, right, strict=True)]
    observed = sum(spread)

    x2, y2, spread2 = x + x, y + y, spread + spread

    def block(i, size):
        return (
            prod(1 + r for r in x2[i : i + size]),
            prod(1 + r for r in y2[i : i + size]),
            sum(spread2[i : i + size]),
        )

    whole, tail = divmod(n, length)
    blocks = {m: [block(i, m) for i in range(n)] for m in {length, tail} if m}
    rng = Random(seed)
    differences = []
    count = 0
    for _ in range(draws):
        a = b = 1.0
        total = Decimal(0)
        for size in [length] * whole + ([tail] if tail else []):
            u, v, w = blocks[size][rng.randrange(n)]
            a *= u
            b *= v
            total += w
        count += total - observed >= observed
        differences.append((a - b) * 100)
    differences.sort()
    return dict(
        low=differences[ceil(0.025 * draws) - 1],
        high=differences[ceil(0.975 * draws) - 1],
        p=(count + 1) / (draws + 1) if n >= 10 * length and stdev(spread) else None,
        blocks=whole,
        length=length,
    )


def measures(book, trace, turnover):
    returns = list(map(float, book.returns))
    avg = fmean(returns) if returns else 0
    sigma = stdev(returns) if len(returns) > 1 else 0
    downside = sqrt(fmean(min(x, 0) ** 2 for x in returns)) if returns else 0
    tail = ceil(0.05 * len(returns))
    bottom = sorted(returns)[:tail]
    values = book.values
    trough = max(range(len(values)), key=lambda i: values[i]["drawdown"])
    peak = max(range(trough + 1), key=lambda i: (values[i]["nav"], i))
    recovery = next(
        (v["day"] for v in values[trough + 1 :] if v["nav"] >= values[peak]["nav"]), None
    )
    periods: dict = {}
    for v, x in zip(values[1:], returns, strict=True):
        k = str(v["day"])[:7]
        periods[k] = periods.get(k, 1) * (1 + x)
    completed = [r for r in trace if r["status"] in ("filled", "hold")]
    fills = [r["due"] for r in completed if r["status"] == "filled"]
    targets = [r["weights"] for r in completed]
    changes = sum(
        current != prior for prior, current in zip([None, *targets], targets, strict=False)
    )
    warm = sum(
        r["day"].year == 2022
        and r["day"].month <= 9
        and r.get("reason") == "Need ten complete month ends"
        for r in trace
    )
    blocks = sum(r["status"] == "blocked" and r.get("in_window", True) for r in trace) - warm
    stats = book.metrics()
    stats["legacy_turnover"] = stats.pop("turnover")
    return dict(
        stats,
        start=values[0]["day"],
        end=values[-1]["day"],
        returns=len(returns),
        turnover=turnover,
        notional=book.volume,
        first_fill=min(fills, default=None),
        last_fill=max(fills, default=None),
        scheduled=len(trace),
        eligible=sum("weights" in r for r in trace),
        completed=len(completed),
        holds=len(completed) - len(fills),
        target_changes=changes,
        blocks=blocks,
        warmup=warm,
        expired=sum(not r.get("in_window", True) for r in trace),
        invested=sum(any(v["quantity"]) for v in values) / len(values),
        tail_count=tail,
        p05=bottom[-1] if bottom else None,
        tail_mean=fmean(bottom) if tail >= 5 else None,
        peak=values[peak]["day"],
        trough=values[trough]["day"],
        recovery=recovery,
        worst_day=min(returns, default=None),
        worst_month=min(periods.values()) - 1 if periods else None,
        best_month=max(periods.values()) - 1 if periods else None,
        months=periods,
        sharpe=avg * sqrt(252) / sigma if sigma else None,
        sortino=avg * sqrt(252) / downside if downside else None,
    )


def attribution(a, b, trace):
    months = {m: (x - b["months"][m]) * 100 for m, x in a["months"].items()}
    largest = max(months, key=lambda m: abs(months[m]))
    without = {
        m: 100
        * (
            prod(v for k, v in a["months"].items() if k != m)
            - prod(v for k, v in b["months"].items() if k != m)
        )
        for m in months
    }
    return dict(excess_pp=months, largest=largest, without_pp=without)


def regimes(trace, left, right):
    """Next-interval contributions, conditioned only on the originating close."""
    values = {v["day"]: (v["nav"], w["nav"]) for v, w in zip(left, right, strict=True)}
    groups: dict = {}
    for r, following in zip(trace, trace[1:], strict=False):
        if "regime" not in r:
            continue
        x, y = values[r["day"]]
        a, b = values[following["day"]]
        groups.setdefault(r["regime"], []).append((a / x - b / y) * 100)
    return {k: dict(count=len(v), mean_pp=fmean(v)) for k, v in groups.items()}
