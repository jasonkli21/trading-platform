from pathlib import Path

from ..core import clean, digest
from ..history.reader import FORMULA
from ..history.snapshots import identity
from .registry import GRID

CELLS = [(bp, delay) for bp in (5, 0, 20) for delay in (0, 1)]
SEED = 7147
FOLDS = ["2023 H1", "2023 H2", "2024 H1", "2024 H2"]


def protocol(rule, row, owner):
    root = Path(__file__).parent
    scope = dict(
        history=identity(),
        formula=FORMULA,
        engine=digest({p.name: p.read_text() for p in root.glob("*.py")}),
        precision="decimal44 half even, lots 1e-6 toward zero",
        random="Python MT19937",
        seed=SEED,
    )
    folds = FOLDS if rule.search else []
    variants = GRID if rule.search else [rule.horizon]
    return clean(
        dict(
            version=1,
            owner=owner,
            origin="synthetic",
            identity=scope,
            rule=rule.model_dump(),
            economic=row["economic"],
            sources={k: v["source"] for k, v in row["sources"].items()},
            vintage=row["request"],
            assets=rule.assets(),
            paths=rule.paths(),
            variants=variants,
            folds=folds,
            sample="2025 procedure test after selection" if rule.search else "exploratory",
            range="2022–25 including nine warm-up months"
            if rule.family == "trend"
            else "2022 warm-up, 2023–25 evaluation",
            question=f"Does {rule.family} improve net return over {rule.paths()[1]}? Simpler exposure may suffice.",
            requirements=dict(
                returns="simple total return fractions, complete sessions",
                trend="10 consecutive monthly levels",
                filings="comparable periods, latest within 150 days, trailing four quarters for margin and P/E",
                macro="same period 10Y less 2Y in bp within 80 days",
                risk="60 daily returns, sample deviation annualized, 12% target",
                ties="ascending security ID",
                regime="WORLD 60-session return >0, annual volatility >=12%",
            ),
            cadence="weekly" if rule.family == "reversion" else "monthly",
            funding="80% WORLD + 20% sleeve, remainder BILL, USD, "
            + ("simultaneous netting" if rule.netting else "sale proceeds settle next session"),
            timing="XNYS close +90 minutes, first later open, expire on miss, one interval, independent resets, no crossing orders",
            missing="block and retain, unresolved held mark invalidates path",
            cells=CELLS,
            selection="Complete validation, at most 5 pp additional drawdown per fold, mean excess then lowest turnover then window ID. Otherwise sealed.",
            family_size=len(variants),
            benchmark=rule.paths()[1],
            null="Mean daily net excess <= zero",
            embargo="No forward labels. Cancel pending orders at every fold end and reset at the prior close.",
            friction="5 basis points per side including entry. Zero-cost paths are gross. One open per session.",
            allocation="Direct tactical risk group excludes WORLD and BILL. Caps on pretrade NAV plus one lot. No look-through.",
            inference="Null mean daily excess <= 0. Holm 5%, positive net excess and <=5 pp extra drawdown. Complete coverage, 12 decisions, 10 blocks, 5 tail rows.",
            bootstrap="paired circular 21 and 10 sessions, 95% nearest rank",
            stress="uniform six cells, monthly Bernoulli delay at 5 bp",
            budget=dict(
                path_days=1006 * len(rule.paths()) * 7
                + (4 * 130 * 4 if folds else 0)
                + (1006 if rule.family == "trend" else 0),
                bytes=4194304,
                seconds=180,
                decisions=256,
                draws=rule.draws,
            ),
        )
    )
