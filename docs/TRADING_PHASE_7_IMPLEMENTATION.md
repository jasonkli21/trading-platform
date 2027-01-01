# Phase 7 · Quantitative strategy research

[Trading Research](https://github.com/jasonkli21/trading-platform) · [Reviewed baseline d2967f8](https://github.com/jasonkli21/trading-platform/commit/d2967f81a8f25a33f20526680d35e8b6a9841c48) · [Phase 6 CI](https://github.com/jasonkli21/trading-platform/actions/runs/53040333771/job/164237957672)

[Astra Medium implementation](../prompts/TRADING_PHASE_7_IMPLEMENTATION_PROMPT.md) · [Sol High independent review and hardening](../prompts/TRADING_PHASE_7_REVIEW_PROMPT.md)

## The question the owner can answer

**Would rotating a small sector allocation have improved on simply holding less sector risk, after costs and a realistic delay?** Open Experiments, choose a frozen fictional history and compare the existing trend rule with a new rotation rule. Inspect a month when they disagree. Trace the decision back to the prices and publication times, follow the simulated fills and see whether the result survives different costs, a slower response and a reserved test interval. Change a parameter and keep the original study intact.

Ship two consecutive milestones in one implementation session. **7A** builds a reusable simulator and proves it against the current monthly rule. **7B** adds the strategy library, bounded optimization and statistical evaluation. Finish both before independent review. A correctly explained rejection or an insufficient sample is a successful software outcome. The four-year fictional corpus cannot establish real investment performance.

| Gate | Deliverable | Evidence needed to pass locally |
| --- | --- | --- |
| P7-00 | Baseline, isolation and cost | Older workflows replay on matching sources. New demo needs no account or paid service. |
| P7-01 | Frozen research inputs | Per-decision cutoffs, revision trace, complete input inventory and independently checked boundaries |
| P7-02 | Strategy framework | Immutable definitions, explicit parameter defaults, multi-asset composition, sizing and lifecycle |
| P7-03 | Simulation | Reconciled daily ledgers, reference parity, costs, delay and blocked decisions |
| P7-04 | Durable experiments | Registered study, fenced execution, safe retry, cancellation and read-only replay |
| P7-05 | Strategy library | Twelve executable templates, simple controls, one combination and tests of distinctive behavior |
| P7-06 | Selection and evaluation | Chronological folds, locked test, search history, uncertainty and sensitivity with explicit limits |
| P7-07 | Owner workflow | Create, inspect, compare, fork, reject and reproduce a study in Experiments |
| P7-08 | Delivery and recovery | Repeatable commands, upgrade, restore, CI, package, documentation and regression evidence |

## P7-00 · Starting point and cost ceiling

Read the current [PRD](PRD.md), especially E01–E05 and §6, [architecture](ARCHITECTURE.md) §6 and §12, [operations](operations.md), [history contract](history.md), [Phase 6 handoff](phase-6-status.md) and [independent review](phase-6-review.md). Inspect applicable repository instructions, HEAD, history, working tree, tests and runtime paths. Record the actual implementation base and pre-existing changes. Reconcile any newer commits. Preserve unrelated work.

The reviewed source has migration 009, formula `history/2`, an exact WORLD / CHIP / BILL bridge and a single M2 rule. The later CI job linked above passed the Docker build and offline package check for d2967f8. Retest the new revision. The earlier review holds on real data, operational use and deployment remain in force.

- **$0 incremental service spend.** Use the existing machine, PostgreSQL, private local files, Python and React. The full path works with an empty credential environment and external egress disabled after dependency installation. No new accounts, keys, card, paid trial, cloud database, external model, hosted optimizer, telemetry, broker or manual data preparation. Local compute, storage, electricity and dependency downloads are separate.
- No strategy, trial, comparison, replay or retry can fetch data. Initial fixture preparation may reuse the approved local history workflow with its fixed loopback peers. After preparation, provider calls and additional reservations must be zero. Demonstrate this with counters and a network-denial test. Keep existing rights, quotas and private storage checks. Exhaustion produces a useful stop with no alternate route.
- Groq and Cloudflare remain optional future integrations. Gemini remains pending eligibility. Keep inference off. No fallback that can spend money. Preserve the later sequence of AI interpretation in Phase 8, portfolio recommendations in 9, broader dashboard in 10, deployment and brokerage in 11, onboarding in 12 and explicit activation in 13.
- Support local fictional USD research, long-only unlevered instruments, XNYS regular daily bars and weekly or monthly signals. Exclude live account data, orders, alerts, promotion, shorting, leverage, derivatives, intraday fills, tax modeling and proprietary data. Retain existing isolated paper workflows without generating new operational decisions from this engine.

### Repository boundaries

| Inspect first | Implementation consequence |
| --- | --- |
| `services/api/app/history/{reader,intake,snapshots,metrics,corpus}.py` | Use the audited inventory and existing selection and calculation semantics. Keep data access behind one adapter. |
| `services/api/app/paper/{inputs,journal,rules,ledger,simulation,jobs}.py` | The trial literal, sizing and paths specialize in three assets. Keep that behavior as an executable reference. |
| `app/history/snapshots.py::identity` and `app/paper/journal.py::identity` under the API service | History hashes its package and integrations/files.py, plus paper identity. Paper hashes its package, core.py and uv.lock. Even a new module in those packages can invalidate replay. |
| `services/api/app/http.py`, existing routers, CLI, storage and job claims | Reuse owner checks, command idempotency, version checks and private objects. Keep calculations free of HTTP, SQL and process state. |
| `apps/web/src`, `apps/web/e2e`, `infra/history.sh`, `infra/restore.sh`, Makefile, CI and Docker context | Extend existing Experiments and generated client. Exercise actual local startup, private restore and filtered package. |

Prefer a sibling `services/api/app/strategies/` package. Keep contracts, history adapter, strategies, simulator, evaluation, persistence and delivery separable. Favor simple typed functions with narrow inputs. Use installed dependencies and the standard library where practical. Preserve pinned engines and lockfiles. If an identity must change, version it explicitly, keep matching-source recovery, test the incompatibility and disclose it. Never weaken identity checks or relabel existing artifacts to make replay pass.

## 7A · Framework and simulation

### P7-01 · Pin the data once and resolve every decision separately

1. From an allowed local history workspace, select an existing frozen inventory. Verify the source objects, hashes, identity, rights and requested scope through the Phase 6 replay path. Record explicit source IDs, permitted range and mode, the economic digest, evidence digest, calendar and formula versions. A selection hash alone cannot restore a dataset. Reject attempts to expand a single-security or otherwise restricted snapshot into a broader study.
2. Build one ordered schedule from XNYS sessions, including early closes and holiday-shortened weeks. Period ends must be complete. For each row persist economic day, decision cutoff, latest required input availability, signal-ready instant, earliest possible execution, actual execution or block reason. Use timezone-aware instants. Default to 90 minutes after the regular close, including early closes, with a fill strictly later than readiness. Do not slide a cutoff forward to rescue a late feature.
3. Use `Decision` and the reviewed calculation on the same pinned data for every date. The public `panel` allows 1–32 requests per page and reads a fresh transaction per call. For longer schedules, load the verified frozen inventory once, use the existing pure calculation over it and compare against page and single-query results on identical inputs. Never stitch different generations together. Avoid one stored history snapshot per row, given the 100-snapshot cap. Cache only against the full input identity, request, policy and formula version.
4. **Reconstructed** uses eligible fictional releases. **Observed** also requires durable local confirmation by that cutoff. Historical imports made today generally cannot supply observed historical decisions. Show the reason. **Latest** stays in exploratory history inspection and is inadmissible to scored studies. Preserve synthetic origin through all APIs, files and reports.
5. Give strategy functions only immutable eligible features and dated membership. Keep future valuation and fill observations behind a separate simulation interface. Daily open prices reported in an end-of-day file may be modeled as subsequent outcomes. They cannot influence the prior signal. Pin the outcome vintage and valid action basis, and distinguish an economic fill time from when that outcome became observable. Never claim a live executable quote. A conflicting price/action revision must trigger an explicit new study or an unresolved result.
6. Resolve stable IDs, eligibility, member counts, lookbacks, units, freshness, filing periods, macro vintages and quality per dependency. Preserve reasons for exclusions, pending amendments, insufficient history and missing values. A missing required input blocks the dependent decision. Missing unrelated metrics must leave a price-only rule usable. No implicit zero, imputation, look-ahead, survivor filtering or fallback to a smaller universe. Unknown terminal proceeds or missing marks on held assets invalidate affected performance. No fictitious liquidation.

**Proof.** Cross a page boundary during a backfill. Compare identical pinned runs before and after a late older publication. Show that a new reconstruction may change while prior frozen rows remain stable. Use NOVA's August amendment sequence, its December gap, BEAM symbol reuse, CELL's suspension and VOLT's missing payoff. In particular, the December repair released in January cannot retroactively inform a December trade. Perturb future observations and require unchanged earlier features, weights and fills up to the perturbation boundary.

### P7-02 · Define a strategy without executing user code

Create a closed, versioned registry of reviewed indicator, signal, ranking, weighting, constraint and rebalance functions. Accept strict typed configuration. Reject unknown keys, executable expressions, dynamic imports, invalid units, nonfinite numbers, cyclic combinations and unbounded grids. Validate in the service even when a client supplies its own request.

| Record | Minimum contents |
| --- | --- |
| Strategy version | Stable family and version, parent, hypothesis, control, universe, funding asset, schedule, feature and age requirements, lookbacks, holding horizon, parameters, sizing, constraints and missing-data policy |
| Study protocol | Question and alternative, frozen inputs, dates, warm-up, costs and delay, capital, benchmarks, search family, folds, objective, rejection thresholds, sample category, seed and resource budget |
| Decision trace | Every scheduled date, eligible members and missing reasons, operands and units, evidence refs, ranks, component signals, unconstrained and feasible weights, binding limits, execution outcome |
| Result | Versioned path and cost cells, trades, daily marks, diagnostics, sample counts, lineage, limitations, hashes and verdict |

- Expose both weekly and monthly schedules and multiple lookbacks. Separate rebalance frequency from a feature's horizon and a label's outcome horizon. Declare tie breaks by stable ID. Record no-change dates. A blocked rebalance preserves existing holdings where markable and carries a coverage warning. A deliberate defensive signal may target BILL. Keep these outcomes distinct.
- Supply fixed weights, equal-weight top-k, capped risk scaling and a weighted blend of two registered sleeves. Normalize explicit sleeve budgets, combine duplicate exposures and apply limits once at the portfolio level. Require common calendar, currency, mode and compatible funding rules. If a required sleeve is blocked, block the combination. No recursive blend in v1.
- Enforce nonnegative holdings, gross exposure at most one, spendable cash, explicit funding balance, per-asset and named group caps, turnover ceiling, optional minimum trade and no-change band. Define how a constrained target is reduced or rejected. Recheck after rounding and costs. Never silently relax limits. Identify unavailable fund look-through and reject any rule requiring it.
- Keep draft, registered, running, completed, failed and cancelled study states separate from version lifecycle. A registered definition is immutable. A material edit forks a linked version. Allow documented rejection, suspension and retirement, retaining replay. Reject new work on inactive versions and fence outstanding publication. Never transition to operational shadow, paper, manual or live from research.

### P7-03 · Prove the ledger before adding templates

**Reference run.** Use the existing bridge-compatible reconstructed triple, matching dates, opening state, precision and assumptions. Compare CHIP's last completed total-return level strictly above its ten-month arithmetic mean, including itself. Equality takes the lower branch. Missing any consecutive month blocks the rule. Match the legacy reference's treatment of the opening baseline, warm-up, whole or fractional units, readiness, netting and final unfilled order.

| Path | WORLD | CHIP | BILL |
| --- | ---: | ---: | ---: |
| Fixed higher | 80% | 20% | 0% |
| Fixed lower | 80% | 15% | 5% |
| Trend above | 80% | 20% | 0% |
| Trend at or below | 80% | 10% | 10% |

Compare the new engine with the real M2 calculation across all common dates for the higher, lower and model paths. Include 0, 5 and 20 bp per side with zero or one extra session of delay. Check the existing delayed close proxy separately from the extra-session stress. Reconcile decisions, executions, units, fees, cash, distributions, daily equity and summary values, identifying the first difference. Use exact canonical comparisons where possible and preregister tolerances for rounded outputs. Preserve the original discretionary and prospective paths in regression tests. Investigate any suspected legacy defect independently before encoding it.

**General path.** Start matched paths with identical USD capital, default $50,000, and no external flows in v1. Model orders at the first eligible open strictly after readiness. Apply delay to the eligible session, never to calendar days. Freeze target weights before seeing the opening price. Document any idealized at-open sizing. Use raw prices and one adverse per-side friction charge on each executed leg. Declare settlement, simultaneous netting, fractional precision, residual cash and collision/expiry rules. An unavailable fill must follow the registered skip or expiry policy. No use of the last close in place of a missing open.

Process due settlements, dividend rights, payments, splits, fills and marks in an explicit event order. Total-return levels serve indicators. Apply actions once to raw-price ledgers. Keep receivables and unsettled sales separate from spendable funds. Verify at every mark that settled cash plus unsettled amounts, receivables and marked holdings less liabilities equals equity. Independently reconcile position and cash changes from events. Suppress scoring on any unresolved difference.

**Small independent checks.** Ten shares at $100 become twenty at $50 in a 2-for-1 split with unchanged equity. Ten entitled shares earning $2 create a $20 receivable that moves to cash exactly once even if sold before payment. A $1,000 sale and $1,000 purchase cost $1 total at 5 bp per side. Test a gap at the next open, a close exactly equal to readiness, a missing distribution payment, a cap breached by combining sleeves and a delayed order beyond the data boundary.

### P7-04 · Register, run and replay

- Add a forward migration after the actual head, expected 010. Store definitions, study lineage, bounded work, attempts, selected variants, evidence and artifact references using repository conventions. Register the complete immutable protocol and all proposed variants before computing scores. Use separate comparison, economic and provenance identities. Include engine source, dependencies, settings, data, precision, seed and random algorithm. Keep timestamps and worker IDs out of economic hashes.
- Preview the effective protocol, eligibility issues, work estimate and remaining capacity. Confirm against a single-use or idempotently replayable preview bound to owner, workspace, version and content. Reject stale previews. Verify local mode, rights, workspace and current state at every write and worker entry. Restrict work to dedicated history scope and isolated tests. Respect `PAPER=off` for new simulations and writes. Keep authorized existing evidence available read-only.
- Use the existing PostgreSQL patterns for idempotency, leases, fencing and retries. Compute outside long transactions. Publish private checked objects and references atomically from the reader's perspective. Recheck lease, cancellation, version, rights and pinned evidence before publishing. Handle lost workers, duplicate confirmations, partial staging, late completion, disk exhaustion and retries. A cancelled job cannot later become successful. Retain failed, blocked and superseded variants.
- Bound expansion before allocation. Proposed local defaults are one running worker, up to 12 assets, 256 decision dates per study, 24 parameter combinations, 6 folds, 2,000 resamples per analysis and explicit aggregate path-day, byte, time and queue caps. Count benchmarks, stresses, blend components and folds in the estimate. Enforce limits during execution too. Use smaller fixtures in routine CI. Measure before adjusting defaults and document changes. No unattended unlimited sweep.
- Replay from pinned evidence on a read-only connection with private storage mounted read-only where available. Rebuild features, selections, paths and statistics. Verify artifact bytes and hashes. Compare database and object inventories before and after. Changed source, a missing chunk, an expired permission or a corrupt file must yield a specific unavailable result without repair or refetch.

**7A checkpoint.** Demonstrate reference parity, a different four-asset allocation, one blocked input, a crash/retry and deterministic read-only replay. Resolve defects before trusting 7B results. Keep going through 7B in this session.

## 7B · Strategy library and statistical evaluation

### P7-05 · Ship a small, executable library

Use these as proposed **fictional test defaults**. Expose parameters and validation through the registry. Use common primitives and a few composable functions. Every row needs a working configuration, an eligible example, an independently calculated boundary case, an unavailable-data example and a fair control. Avoid separate simulation implementations per row.

For the ETF examples, default to an 80% WORLD core and 20% tactical sleeve funded by BILL. Keep the same core and sleeve budget across comparisons. A sleeve may hold an additional share of WORLD only when declared and allowed by the combined limits. Use simple total returns over complete sessions. Equity examples use a small, predeclared eligible issuer set such as NOVA and ARCH with the same dated control universe. Check actual coverage before registration. All signals default to monthly unless specified.

| Template | Rule to implement | Primary control or diagnostic |
| --- | --- | --- |
| Absolute momentum | CHIP 60-session return above zero holds the sleeve, otherwise BILL | Fixed CHIP sleeve and fixed lower exposure |
| Relative momentum | Select the stronger of CHIP and WORLD over 60 sessions, even when both are negative | Equal mix of the same two assets |
| Dual momentum | Take the relative winner only if its return exceeds BILL over the same window | Relative rule without the defensive filter |
| Moving-average crossover | Compare arithmetic means of 20 and 60 completed daily total-return levels for CHIP. Above holds CHIP, otherwise BILL | Static sleeve and original monthly trend |
| Short-horizon mean reversion | Each week hold the weaker five-session performer of CHIP and GRID for one rebalance interval | Equal mix and opposite ranking |
| Sector rotation | Monthly rank CHIP and GRID by 60-session return relative to WORLD. Allocate to the top sector if it beats WORLD, otherwise BILL | Equal sector mix and fixed lower risk |
| Volatility targeting | Scale the CHIP sleeve by min(1, 0.12 / 60-session annualized volatility). Fund the residual with BILL. Block zero or unavailable volatility | Unscaled allocation and predeclared lower allocation |
| Fundamental momentum | Rank dated issuers by eligible sales growth acceleration in percentage points. Use latest comparable completed periods | Same issuers ranked by price momentum |
| Quality | Rank by trailing operating margin with four aligned quarters and positive sales | Equal weight and price-only rank |
| Value | Rank by lowest positive trailing price-to-earnings multiple. Record ineligible denominators explicitly | Same dated eligible set and price-only rank |
| Macro regime | Hold CHIP when the eligible, same-period 10Y minus 2Y slope is positive in bp, else BILL | Unfiltered fixed sleeve and price-only rule |
| Drawdown accumulation | Target 0%, 50% or 100% of the sleeve in CHIP for declines from a trailing 60-level high of less than 5%, 5% to under 10%, or at least 10%. Rebalance back on recovery | Fixed allocation with identical starting funding |

The absolute, relative and dual momentum modes may share a single implementation. Keep the original ten-month trend as a separate reference. Also run a 50/50 blend of rotation and volatility targeting, showing each component, combined target, overlap and final feasible allocation. A strategy whose fixture never changes state still needs controlled tests of both branches. Use small deterministic test inputs for those branches and identify them separately from end-to-end historical studies. Do not edit the reviewed corpus to make a strategy look good.

### P7-06 · Define the experiment before seeing the answer

**Flagship protocol.** Evaluate the rotation rule against an equal CHIP / GRID sleeve and show the fixed higher, fixed lower and monthly trend paths beside it. Hold the WORLD core constant. Search only lookbacks of 20, 60 and 120 sessions for this example. Pick by highest validation net excess return subject to a preregistered maximum drawdown deterioration and minimum coverage. Tie break by lower turnover, then stable version ID. Lock the control, objective, constraints, cost assumptions and fallback for no eligible variant. Do not infer thresholds from test results.

1. **Separate roles in time.** Use 2022 as initial history and warm-up. Demonstrate expanding walk-forward development with 2023 H1, 2023 H2, 2024 H1 and 2024 H2 as successive validation intervals. Each fold trains or initializes using only prior evidence. If selecting a variant to deploy in a fold, use only earlier completed data, including any inner validation. Otherwise report that fold as validation of all variants. Choose the final variant using a predeclared aggregation over development results. Freeze the choice before computing or exposing the 2025 test. Show actual session boundaries, first and last fills and coverage. For the demonstration, rank by the arithmetic mean of the four validation excess returns with complete required coverage and at most five percentage points of additional drawdown against the control in any fold. Treat these as explicit fictional design choices. Half-year folds provide descriptive selection scores only. Apply inference and verdict floors separately. If all candidates fail, record no selection and leave the test sealed. Exercise the success path separately on a controlled test vector.
2. **Respect overlap.** Purge any training label or trade outcome that crosses the next evaluation boundary. Enforce a registered embargo for delayed or overlapping horizons. Use only historical feature context for warm-up. Record boundary holdings, costs and pending trades. Default to independently funded folds with matched starts and an explicit opening trade. Do not concatenate reset portfolios into an investable path. A continuous walk-forward curve requires carried state and charged transition costs. Score only complete outcomes within the stated interval. Keep one final day without a future fill visible.
3. **Protect the test.** Persist the protocol, full family, selection and checkpoint before test access. Enforce chronological access in service and worker code, including resumed jobs. Track prior test exposure across equivalent forks, aliases and retries within this workspace. A second analysis informed by that result is exploratory. A known fictional fixture can demonstrate the procedure only. Never describe it as genuinely unseen market evidence. No claims of secrecy across copies or independent workspaces.
4. **Bound optimization.** Use an explicit finite grid with typed values and deterministic iteration. Show every tested setting, exclusion, failure, attempted family size and winning rationale. Compare each neighbor, validation dispersion, best versus median, rank reversals, train-to-validation decay and dependence on a single interval. No automatic expansion, hidden tuning, cherry-picked range or holdout reranking. Include negative controls such as a constant rule identical to its benchmark.
5. **Separate the questions.** Compare timing with fixed lower risk, feature additions with price-only counterparts, and each selection with a simple passive allocation. Use identical starting capital, valuation dates, eligible execution opportunities, currency, cost convention and settlement assumptions. Publish coverage differences. Keep incompatible comparisons unavailable. Do not silently drop difficult dates or shrink the primary sample to an attractive intersection.

#### Measurements and independent checks

Keep a convention sheet beside the results. Show units, denominator, sign, time base, sample size and missing reasons. Use deterministic Decimal for money, a documented precision and rounding policy and finite, reproducible statistical outputs.

| Measure | Required convention |
| --- | --- |
| Net wealth and relative performance | Chain daily net returns. Report cumulative return and matched excess in percentage points. Separate gross, friction and net. Annualize only for adequate spans with positive wealth using a stated elapsed-year basis. |
| Risk | Sample standard deviation of daily returns times √252. Report maximum peak-to-trough decline as a positive loss, drawdown series, dates, recovery or still underwater, longest duration and worst day/month. Translate sign conventions explicitly when comparing engines. |
| Sharpe and Sortino | Declare the daily hurdle, default zero. Use mean daily excess times √252 divided by sample excess deviation or by the root mean square of negative excess parts over all days. Suppress undefined ratios, including zero denominators. BILL is a modeled asset. |
| Trading and exposure | Report absolute traded notional, one-way turnover defined as half absolute traded notional divided by pretrade equity per event, total fees, allocation, time invested, eligible and independent decisions, warm-up, holds, blocks and fills. State treatment of initial purchases. |
| Tail and regime | Report the empirical 5th percentile return and average of the bottom 5% using a fixed rounding rule. Show actual tail count. Compare predeclared positive/negative trailing WORLD trend and high/low volatility buckets determined at decision time. Identify largest period contribution, sharp rebounds and leave-one-period-out sensitivity. |

- **Paired block bootstrap.** For aligned strategy and control returns, resample the same contiguous blocks for both, compound each path and recompute the difference. Use a declared horizon, block unit, length, wrap rule, seed, quantile convention and draw count. Example for multi-year diagnostics uses 2,000 circular moving-block draws with 21-session blocks and a 95% percentile interval. Test another block length. State that intervals conditional on a selected rule omit search uncertainty. Never present daily rows or resamples as independent trading decisions.
- **Monte Carlo stress.** Separately simulate a bounded set of friction and execution-delay scenarios using a versioned seeded distribution, for example a single cost and delay pair per path drawn from the registered six cells with explicit equal weights. Enumerate the exact distribution as an oracle and show sampled frequencies and downside outcomes. Add a path-varying monthly delay or cost scenario with rerun ledgers and deterministic sub-seeds. Label assumptions, number of distinct scenarios and path dependence. These are hypothetical stresses, with no empirical probability claim.
- **Multiplicity.** Predeclare one primary family and null. For each eligible comparison, compute a one-sided centered paired block test on mean net daily excess with a finite-draw correction. Resample centered excess under the null, count statistics at least as large as observed and use (count + 1) / (draws + 1). Apply Holm step-down adjustment to the registered family, preserving original indices, cumulative maxima and a cap of one. Retain failed and ineligible hypotheses in family accounting conservatively without displaying fabricated p-values. Do not report a post-selection p-value from an uncorrected winner. If a valid family or comparable sample is unavailable, suppress the inference.
- **Insufficient evidence.** Register minimum decision, coverage, block and tail counts before running. Suggested demonstration floors are 12 non-overlapping completed decisions, 10 complete blocks for inference and 5 tail observations for tail averages. These are display safeguards, no guarantee of power. Also gate on data quality, mismatch, zero dispersion, nonpositive wealth and unresolved selection bias. Show descriptive values where valid. A one-year monthly test can easily be insufficient. Prove calculation paths on longer, independent deterministic test vectors without manufacturing extra historical evidence.
- **Verdicts.** Keep computational completion separate from research conclusions. Report insufficient evidence, rejected or met fictional criteria with the precise tests and thresholds. Display exploratory, validation, test and any pre-existing prospective evidence separately. Synthetic results never qualify a strategy for activation.

**Numerical fixtures.** A path 100 → 80 → 100 returns 0% with 20% drawdown. Identical paired paths have zero excess in every resample and an undefined standardized ratio. For three raw p-values 0.01, 0.04 and 0.03 in that order, adjusted values are 0.03, 0.06 and 0.06. Verify these by hand alongside an asymmetric loss series, ties, a null with no dispersion and a sample too short for a block. Changing worker order must leave seeded results identical.

### P7-07 · Owner workflow

Extend Experiments with a compact **Strategy research** entry. Keep existing trials usable. Use the current design system, neutral colors, familiar terminology, keyboard navigation, readable dates and visible focus. Default to a short answer with progressive detail. Avoid a second dashboard.

1. **Create.** Pick a template, snapshot, comparison, horizon and budget. Explain the hypothesis in a sentence. Show required inputs and history, defaults, estimated work, origin, sample labels, limits, cost and reasons a run would be blocked. Confirm an immutable protocol. Make genuinely editable choices available to the owner.
2. **Run.** Show queued, working, failed, cancelled and completed states with bounded progress, recovery and refresh. Prevent duplicate submissions. Show if the preview is stale. Let the owner cancel or retry without losing the first attempt.
3. **Compare.** Lead with verdict, coverage, net difference, drawdown and sensitivity to costs and delay. Include labeled equity and drawdown views with accessible tables. Provide fold and variant results, failed cases, locked-test status, uncertainty and caveats. Clearly explain unavailable ratios. No buy/sell calls or promotion action.
4. **Explain one date.** Follow the comparison through a divergent decision, feature operands and release times, snapshot, raw and constrained weights, reason, simulated fills, fees and subsequent mark. Also show a blocked decision. Link back to the correct frozen evidence, never an unrelated current view.
5. **Revisit.** Fork a changed rule, compare versions, record rejection, suspend or retire, and verify a pinned study. Allow a bounded local machine-readable result with identities, decisions and statistics, subject to rights and export checks. Exclude private raw payloads, credentials and local paths. Treat any future Phase 8 reader as read-only and provenance preserving.

Use existing authenticated routes and generated schema conventions. Apply strict server-side validation, local mode checks and existing owner, origin, version and command protections. Paginate traces and cap payloads. Browser tests must cover the real API on desktop and a 390 × 844 viewport, including a stale confirmation, an unavailable result, a fork and reopening a study after reload.

### P7-08 · Verification, recovery and delivery

Add the following Make targets or equally simple documented equivalents. These are proposed Phase 7 commands. The owner should only need setup and one local command.

```sh
make setup
make strategy-local
# Run separately for the interactive walkthrough
make strategy-serve
```

`strategy-local` starts a fresh disposable PostgreSQL 16 cluster as a regular user, migrates, prepares the fictional history locally, registers and runs the reference, rotation study and one blocked case, verifies the outputs read-only, prints concise expected values and stops the cluster on exit. `strategy-serve` builds the web app and keeps an independent local instance available. Reuse the private history runner pattern. Never reset an existing workspace. Document the persistent workflow, preview, confirm, tick, cancel, retry, compare and read-only `strategy-verify`. Include a focused `strategy-test` target against an isolated test database.

| Check | Exercise and record |
| --- | --- |
| Focused calculations | Independent feature, ranking, ledger and statistical oracles, reference parity, every template, blend, active caps, no future input, invalid configurations and frozen replay |
| Failure and recovery | Worker killed before and after staging, duplicate command, lease expiry, cancellation, stale snapshot, tamper, storage limit, disabled writes, unauthorized workspace and restore with private objects |
| Compatibility | Fresh head plus populated 009 → head. Compare pre/post history and existing paper verification. Restore a matching backup to the prior build. Preserve the 008 → 009 proof. Include new state in safeguarded demo reset and restore verification. |
| Existing system | Run applicable `make history-local`, provider, paper, review and stream drills, `make test`, `make schema`, `make check`, `make e2e` and `make restore` with correct isolated environments. Confirm regenerated types are stable and test actual browser behavior. |
| Packaging and resources | Extend CI and migration-head checks, image self-checks, private-file exclusions and offline runtime. Verify a clean build when available. Record elapsed time, peak memory, database and object bytes, cache benefit, path-days, actual calls and cost. No hosted or paid work to clear a local blocker. |

Update README, operations, architecture, strategy and statistical conventions, and local walkthrough. Include a minimal example of adding a registered strategy with tests and a read-only consumer example for Phase 8. Keep historical reviews intact. Do not commit private artifacts, generated data, environment files or credentials.

Write `docs/phase-7-status.md` with base and diff scope, key decisions, exact commands and outcomes, reference comparison, study IDs and digests, a worked decision, test counts, resource measurements, upgrade/rollback and remaining limitations. Record P7-00 through P7-08 and inherited G1 evidence, G2 delivery, G3 decisions, G4 research validity, G5 investigation and attribution, G6 streaming, plus Phase 5 provider and Phase 6 history regressions. Use pass, partial, fail or unverified with evidence. Distinguish local software, statistical sufficiency, Phase 8 offline readiness, package verification, real data and activation. Leave `docs/phase-7-review.md` for Sol High.
