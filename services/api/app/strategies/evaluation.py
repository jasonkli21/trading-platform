from collections import Counter
from decimal import Decimal as D
from decimal import localcontext
from random import Random
from statistics import median, pstdev

from ..core import digest
from ..history.corpus import days
from ..integrations.policy import need
from ..paper.ledger import InvalidRun
from .adapter import features, outcomes, schedule
from .engine import simulate
from .protocol import CELLS, FOLDS, SEED
from .registry import GRID, Rule
from .statistics import attribution, holm, measures, paired, regimes


def select(scores):
    eligible = [s for s in scores if s["eligible"]]
    if not eligible:
        return None
    return min(eligible, key=lambda s: (-s["mean_pp"], s["turnover"], s["window"]))["window"]


def evaluate(row, data, q, checkpoint, progress, record=None):
    with localcontext() as ctx:
        ctx.prec = 44
        return calculate(row, data, q, checkpoint, progress, record)


def calculate(row, data, q, checkpoint, progress, record):
    p = row["protocol"]
    rule = Rule.model_validate(p["rule"])
    calendar = schedule(rule.family == "reversion")
    frames: dict = {}
    path_days = 0

    def interval(ds):
        # The previous close is the cash baseline. Only dated features carry in.
        first = max(d for d in calendar if d < ds[0])
        dates = [d for d in calendar if first <= d <= ds[-1]]
        for d in dates:
            if d not in frames:
                progress()
                need(len(frames) < 256, "Too many decisions")
                frames[d] = features(data, d, rule.mode, rule.assets())
        tape = outcomes(data, q, rule.assets(), ds[-1])
        return ([frames[d] for d in dates], tape, [first, *ds])

    def run(inputs, name, n, bp=5, delay=0, close=False, seed=None):
        nonlocal path_days
        progress()
        need(len(inputs[0]) <= 256 and len(rule.assets()) <= 12, "Study capacity exceeded")
        path_days += len(inputs[2])
        need(path_days <= p["budget"]["path_days"], "Path budget exceeded")
        book, trace, t = simulate(
            rule, name, inputs[0], inputs[1], inputs[2], n, bp, delay, close, seed
        )
        return measures(book, trace, t), book, trace

    names = rule.paths()
    primary, control = names[:2]
    variants: list[dict] = []
    winner = rule.horizon
    development: dict = {}

    def validation(label, inputs, name, window):
        if record:
            record(label, "started")
        try:
            if isinstance(inputs, InvalidRun):
                raise inputs
            stats, book, trace = run(inputs, name, window)
        except InvalidRun as exc:
            if record:
                record(label, str(exc))
            return None, [str(exc)], None
        development[label] = dict(trace=trace, events=book.events, values=book.values)
        if record:
            record(label, "completed")
        return stats, [r["reason"] for r in trace if "reason" in r], trace[-1]["status"]

    if rule.search:
        folds = []
        for label in FOLDS:
            ds = [d for d in days() if f"{d.year} H{1 if d.month <= 6 else 2}" == label]
            try:
                inputs = interval(ds)
            except InvalidRun as exc:
                inputs = exc
            base, issues, _ = validation(label + " equal", inputs, control, 60)
            folds.append((label, base, issues, inputs, ds[0]))
        for n in GRID:
            results = []
            for label, base, base_issues, inputs, opening in folds:
                stats, issues, pending = validation(label + " " + str(n), inputs, primary, n)
                matched = stats is not None and base is not None
                delta = stats["drawdown"] - base["drawdown"] if matched else None
                ok = (
                    matched
                    and stats["completed"] == base["completed"] == 6
                    and stats["blocks"] == base["blocks"] == 0
                    and delta is not None
                    and delta <= D(".05")
                )
                results.append(
                    dict(
                        label=label,
                        stats=stats,
                        control=base,
                        excess_pp=(stats["net"] - base["net"]) * 100 if matched else None,
                        additional_loss=delta,
                        eligible=ok,
                        opening=opening,
                        pending=pending,
                        issues=issues + ["Control: " + message for message in base_issues],
                    )
                )
            excess = [f["excess_pp"] for f in results if f["excess_pp"] is not None]
            complete = len(excess) == len(FOLDS)
            variants.append(
                dict(
                    window=n,
                    folds=results,
                    eligible=all(f["eligible"] for f in results),
                    mean_pp=sum(excess) / len(excess) if complete else None,
                    dispersion=pstdev(excess) if complete else None,
                    turnover=sum(f["stats"]["turnover"] for f in results) if complete else None,
                    without=[(sum(excess) - x) / (len(excess) - 1) for x in excess]
                    if complete
                    else [],
                )
            )
        winner = select(variants)
        # Reset folds are descriptive only. They cannot be pooled for inference.
        for v in variants:
            v["adjusted"] = None
            v["inference"] = "Half-year folds below independent decision and block floors"
    choice: dict = dict(winner=winner, variants=variants)
    if variants:
        scores = [v["mean_pp"] for v in variants if v["mean_pp"] is not None]
        choice.update(
            best_minus_median=max(scores) - median(scores) if scores else None,
            rankings=[
                [
                    n
                    for _, n in sorted(
                        (-v["folds"][i]["excess_pp"], v["window"])
                        for v in variants
                        if v["folds"][i]["excess_pp"] is not None
                    )
                ]
                for i in range(len(FOLDS))
            ],
        )
    locked = checkpoint(choice)
    summary: dict = dict(
        verdict="insufficient evidence",
        reason="No eligible variant",
        winner=winner,
        sample="exploratory" if locked["prior"] else p["sample"],
        test="sealed" if winner is None else "opened" if rule.search else "exploratory",
        path_days=path_days,
    )
    result: dict = dict(
        id=row["id"], origin="synthetic", checkpoint=locked, summary=summary, paths=development
    )
    if winner is None:
        summary["reason"] = (
            "No eligible variant. Review fold coverage and the five-point drawdown limit."
        )
        summary["economic"] = digest({k: v["values"] for k, v in development.items()})
        return result
    cells = []
    base_paths = {}
    try:
        if rule.family == "trend":
            reference_frames = []
            for d in calendar:
                progress()
                reference_frames.append(features(data, d, rule.mode, rule.assets()))
            inputs = (reference_frames, outcomes(data, q, rule.assets(), q.day), days())
        else:
            inputs = interval([d for d in days() if d.year >= (2025 if rule.search else 2023)])
        for bp, delay in CELLS:
            cell: dict = dict(bp=bp, delay=delay, paths={})
            for name in names:
                stats, book, trace = run(inputs, name, winner, bp, delay)
                cell["paths"][name] = {
                    k: stats[k]
                    for k in ("net", "cost", "drawdown", "completed", "blocks", "turnover")
                }
                if (bp, delay) == (5, 0):
                    base_paths[name] = (stats, book, trace)
                    result["paths"][name] = dict(
                        trace=trace, events=book.events, values=book.values
                    )
            cell["excess_pp"] = 100 * (
                cell["paths"][primary]["net"] - cell["paths"][control]["net"]
            )
            cells.append(cell)
        if rule.family == "trend":
            summary["close_proxy"] = run(inputs, "trend", winner, close=True)[0]
        varying = [run(inputs, name, winner, seed=SEED + 1)[0] for name in (primary, control)]
    except InvalidRun as exc:
        summary.update(
            reason=str(exc),
            path_days=path_days,
            economic=digest({k: v["values"] for k, v in result["paths"].items()}),
        )
        return result
    a, left, trace = base_paths[primary]
    b, right, control_trace = base_paths[control]
    completed = [
        {r["day"] for r in rows if r["status"] in ("filled", "hold")}
        for rows in (trace, control_trace)
    ]
    rng = Random(SEED + 2)
    frequencies = Counter(rng.randrange(6) for _ in range(rule.draws))
    summary.update(
        metrics={k: v[0] for k, v in base_paths.items()},
        paired_decisions=len(completed[0] & completed[1]),
        unmatched_decisions=len(completed[0] ^ completed[1]),
        cells=cells,
        excess_pp=cells[0]["excess_pp"],
        path_days=path_days,
        varying_pp=100 * (varying[0]["net"] - varying[1]["net"]),
        varying=varying,
        distinct_cells=len(cells),
        gross={k: v["net"] for k, v in cells[2]["paths"].items()},
        against={k: 100 * (a["net"] - v[0]["net"]) for k, v in base_paths.items() if k != primary},
        sampled_downside=sum(frequencies[i] for i, c in enumerate(cells) if c["excess_pp"] <= 0),
        downside_cells=sum(c["excess_pp"] <= 0 for c in cells),
        frequencies=[frequencies[i] for i in range(6)],
        worst_pp=min(c["excess_pp"] for c in cells),
        attribution=attribution(a, b, trace),
    )
    summary["regimes"] = regimes(trace, left.values, right.values)
    summary["economic"] = digest({k: v["values"] for k, v in result["paths"].items()})
    summary["comparison"] = digest(
        [
            rule.snapshot,
            rule.mode,
            rule.capital,
            control,
            b["start"],
            b["end"],
            b["months"],
            rule.group,
            rule.cap,
            rule.minimum,
            rule.band,
            rule.turnover,
            rule.netting,
            digest(right.values),
            p["identity"],
        ]
    )
    if a["blocks"] or b["blocks"] or summary["unmatched_decisions"]:
        summary["coverage_warning"] = (
            f"Incomplete coverage. {a['blocks']} strategy and {b['blocks']} control blocks. Retained holdings remain marked."
        )
    if not a["completed"] or not b["completed"]:
        for field in (
            "excess_pp",
            "against",
            "varying_pp",
            "worst_pp",
            "sampled_downside",
            "downside_cells",
            "attribution",
            "regimes",
        ):
            summary.pop(field, None)
        for cell in cells:
            cell["excess_pp"] = None
        summary["reason"] = "No paired execution coverage. Inspect blocked decisions."
        return result
    summary["reason"] = (
        "Need full paired coverage, 12 paired decisions, 12 candidate target changes, "
        "10 complete blocks, five tail observations and nonzero paired dispersion."
    )
    if (
        summary["paired_decisions"] >= 12
        and a["target_changes"] >= 12
        and not (a["blocks"] or b["blocks"] or summary["unmatched_decisions"])
        and min(a["tail_count"], b["tail_count"]) >= 5
        and a["returns"] >= 210
    ):
        intervals = [
            paired(left.returns, right.returns, length, rule.draws, SEED) for length in (21, 10)
        ]
        if intervals[0] and intervals[0]["p"] is not None:
            intervals[1]["p"] = None
            summary["intervals"] = intervals
            if not rule.search and not locked["prior"]:
                adjusted = holm([intervals[0]["p"]])[0]
                met = (
                    adjusted is not None
                    and adjusted <= 0.05
                    and summary["excess_pp"] > 0
                    and a["drawdown"] - b["drawdown"] <= D(".05")
                )
                summary.update(
                    adjusted=adjusted,
                    verdict="met fictional criteria" if met else "rejected",
                    reason="Exploratory single fixed hypothesis. Holm ≤ 5%, positive excess, ≤ 5 pp additional drawdown.",
                )
            else:
                intervals[0]["p"] = None
                intervals[1]["p"] = None
                summary["reason"] = (
                    "Prior exposure or selected-only test. Family inference unavailable."
                )
    return result
