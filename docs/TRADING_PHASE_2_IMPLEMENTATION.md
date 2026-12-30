# Trading Research · Phase 2 implementation plan

**M2 · Decision support, reproducible experiments and local paper portfolios**  
**Repository** [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform) · [Combined M1 baseline 7a52755](https://github.com/jasonkli21/trading-platform/commit/7a52755d2668bb0165f67a18b553de021ec48218)  
**Sessions** [Astra High implementation](../prompts/TRADING_PHASE_2_IMPLEMENTATION_PROMPT.md) followed by [independent Astra High review](../prompts/TRADING_PHASE_2_REVIEW_PROMPT.md)

Read the [PRD](PRD.md) §§4–8, [architecture](ARCHITECTURE.md) §§3, 5, 6, 9–10, [M1 status](phase-1-status.md), [review](phase-1-review.md) and [operations](operations.md). Reconcile these notes with the actual checkout before changing code. The PRD defines user outcomes. The examples here resolve implementation ambiguities and supply test cases. Document any stronger alternative that preserves those outcomes.

## 1. What completion looks like

An owner can run a frozen monthly allocation experiment, compare it with two fixed mixes, inspect the exact inputs behind a proposed reduction, change the size in a fictional portfolio, and see what happened relative to following the model or waiting. They can reopen the original result after a price correction and understand why today's conclusion differs.

**G3** covers reviewed snapshots, transparent proposals and manual decisions, D01–D05. **G4** covers registered trials, time-correct backtests, independent ledgers and controlled promotion, E01–E03 and E05. A strategy can fail its investment objective while the software passes G4.

Deliver one working strategy, a genuine local historical data path, a prospective monthly workflow, a deterministic fixture and the private owner interface. Preserve the running M1 research and daily briefs. No broker connection, actual fill import, real execution, new paid service, AI inference, streaming, weekly synthesis or M3 attribution. D06 and E04 belong to M3. No need to modify Portfolio Intelligence.

## 2. Resolve the inherited hold first

The M1 review explicitly recommends holding Phase 2 until G1 and connected cutoff/recovery are evidenced. The combined commit records 42 backend tests and two browser journeys passing locally. G1 remains unverified because both provider checks stopped before network access. G2 passed locally with capture. Hosted operation and live reliability remain unverified. Recheck newer evidence before assuming any of that has changed.

1. **Reproduce the existing baseline.** Record HEAD, working tree, migrations, environment and actual results. Start from an isolated database and object directory. Use the runbook and CI rather than hard-coded paths from the previous Mac. Exercise the amended filing, quiet/partial brief, duplicate schedule and offline replay. Preserve original report digests through migration.
2. **Check for authorization and configuration.** In an isolated, correctly configured connected workspace, use the documented read-only checks `MODE=connected make smoke SOURCE=sec` and `MODE=connected make smoke SOURCE=etf` when available. Never print secrets, invent a contact identity or reuse an owner's operational database. Record each result independently.
3. **Collect the missing evidence.** Tie a supported SEC current and comparative observation to their original filings, inspect a consecutive entitled ETF pair with one adjustment basis, and exercise a connected poll, reconciliation, cutoff and restart/recovery with delivery disabled. A valid HTTP response alone is insufficient. Record sanitized identifiers, session dates, evidence references, limitations and commands. Resolve actual defects and preserve the checks.
4. **Separate implementation from release.** If evidence is absent, retain the connected hold. Continue isolated M2 engineering with synthetic and owner-supplied offline datasets in demo/test. Keep connected M2 proposals, connected automated evaluation and real-holdings manual review disabled server-side. Do not present this work as clearing the earlier review. Never require credentials for local development. Document the variance from the M1 sequencing recommendation in the status report.
5. **Do not turn a smoke pass into permission to activate.** Connected readiness also requires proof of historical coverage, action handling, freshness, actual strategy validation and deliberate owner promotion. No automatic activation. Distinguish data-source readiness, software readiness and strategy eligibility in the UI and handoff.

## 3. Integration map

| Existing implementation | Phase 2 change |
|---|---|
| `services/api/app/core.py` | Reuse the injected clock, canonical serialization and XNYS calendar. Add explicit session open, next session and last trading session of month. The current calendar spans 2020–2035. Expand it deliberately for older datasets or reject unsupported input before running. Never silently truncate. |
| `core.DB.lock`, `confirm`, `visible_through` and migration `003_visibility.py` | Preserve the conservative post-commit boundary. Extend visibility tracking to new time-sensitive inputs including confirmed holdings, permitted strategy changes and operating data. Use actual write instants, independent of backdated economic dates. Test held transactions. Pre-003 history cannot acquire historical proof retroactively. |
| `providers.py`, `worker.py`, `health.py` | The daily adapter fetches 14 calendar days and intake checks the expected pair together. Preserve this M1 contract. Add explicit dataset acquisition/import, normalization and validation for longer series. Do not mark a source healthy because a historical import succeeded. |
| `storage.py`, `reporting.py`, `cli.py` | Reuse private object identity and checksums. Add versioned M2 manifests and offline verify/replay. Keep historical M1 renderer readers and original digests unchanged. |
| `http.py`, `auth.py`, `views.py`, `config.py` | Extend existing private routes and typed contracts. Preserve scope checks, no-store responses, conditional edits and idempotency. Extract cohesive modules as needed. |
| `worker.py`, `demo.py`, `services/api/tests/conftest.py` | Extend job dispatch, lease fencing, worker-kind selection and retry handling. Add a separate M2 scenario. Update reset and test cleanup for new roots and foreign keys. Keep M1 stage ordering, demo isolation and capture-only behavior. |
| `apps/web/src/`, `apps/web/e2e/owner.spec.ts` | Retain Today, Research and Settings. Add Decisions, Experiments and Portfolio using existing visual conventions. Generate `schema.ts` via `make schema`. |
| `Makefile`, `.github/workflows/quality.yml`, `infra/restore.sh` | Exercise M2 locally and in CI. Extend read-only verification and the isolated restore drill to cover pinned datasets, trials, decisions and ledgers. |

Use small modules beside the existing flat package, preferably `strategies/`, `portfolio/` and `simulation/` where boundaries justify them. Keep math and eligibility functions pure. Inject data, time and configuration. Retain Postgres as the authority. Avoid a second scheduling system, another database or a rewrite of M1.

## 4. Build the smallest complete decision first

Start with a deterministic integration scenario that touches the real commands, database, API and UI. The values below are test fixtures. Use a second, longer dataset for performance and robustness.

### G3 reference scenario

Use three fictional ETFs representing broad equity, a sector and Treasury bills. Portfolio NAV is $50,000. Broad equity is $40,000, sector is $10,000 and bills are zero. Available and unsettled cash are zero. There is no pending activity. The test policy explicitly allows fractional units and a simulated same-event rotation funded by net sale proceeds. Show that simplification.

| Step | Expected business result |
|---|---|
| January–October 2026 | The ten consecutive completed sector total-return levels are 100 eight times, then 103 and 97. Their mean is exactly 100. October 30 is the last October session. |
| After the validated October close | Latest 97 is below 100. Target weights are 80% broad, 10% sector and 10% bills. The indicative proposal reduces sector by $5,000 and increases bills by $5,000 before cost sizing. |
| Cost preview | At 5 bp on gross buys and sells, the two indicative legs cost $5 together. With no starting cash, buying a full $5,000 would overdraw. For a fixed $5,000 sale the fractional buy budget before lot rounding is $4,997.50 / 1.0005. Show executable amounts separately. |
| Resize branch | A 12% sector choice gives 80/12/8 and a $4,000 indicative shift. Retain the model's 80/10/10 proposal. Reject a negative, over-limit or unfunded resize without mutating either path. |
| Pending branch | A previously pending $1,000 sector sale changes the remaining indicative sector sale to $4,000. Reserve outstanding activity. Unavailable proceeds cannot fund a purchase. |
| Fill timing | For a signal ready Friday after close, the earliest model open is Monday Nov 2 at 14:30 UTC following the DST change. That session closes at 21:00 UTC. A late signal cannot fill retroactively. |
| Expiry branch | Card expires at the next regular session close. At or after expiry reject a new response. A deferral leaves the deadline unchanged. Keep a record for the unanswered proposal. |
| Correction branch | Revise the last level to 107 after the original cutoff. The revised mean is 101, so the latest target is 80/20/0. Preserve the old mean, card, decision and any already posted paper event. Invalidate outstanding affected work and require fresh review when applicable. |

Also test ten equal levels, which select the lower exposure, and a missing month, which blocks the rule. Use separate scenario branches for mutually exclusive decisions. Use the normalized levels for the signal and raw prices for fills.

## 5. Data and persistence

### 5.1 Additive schema

Create the next Alembic revision after the actual head, 003 at the inspected commit. Verify both an empty install and an upgrade from populated M1. Retain current workspace isolation, foreign keys, owner checks and immutable records. Suggested aggregates follow.

| Aggregate | Required identity and invariants |
|---|---|
| Dataset revision and inputs | Source, basis, currency, stable instrument, sessions, data class, action versions, available times and digest. Immutable normalized inputs with retrievable private objects. |
| Portfolio, import draft, snapshot, positions and pending activity | Distinguish fictional and reviewed contexts. Record source revision, input digest, as-of and confirmation times, predecessor and explicit cash components. One confirmed head per portfolio. |
| Strategy version and promotion history | Immutable validated spec and code identity. Separate append-only stage transitions with actor, time, evidence and reason. |
| Experiment, trial, run manifest and evaluation | Frozen spec, parent trial, sample boundaries and policy. Stable run identity across retries. Persist failures, blocks, rejected results and completed paths. |
| Signal, proposal revision and decision | Rule version, cutoff, eligible prices, holdings, target and constraint results. Preserve original and superseding cards. At most one terminal decision per revision. |
| Ledger, economic event, valuation and outcome | Separate identity per run, scenario and policy. Deduplicate each business event within its ledger. Corrections reference originals. Record decimal precision and rounding. |

Use indexed references from revised inputs to affected signals, cards and runs. Ensure visibility of a confirmed snapshot or stage is bounded by a durable post-commit observation. A simple “written before cutoff” test misses the held-write bug repaired in M1. Do not overload M1's single daily `scheduled.session` identity for multiple strategies or rewrite the original research manifest.

### 5.2 Historical and prospective data

Build a bounded private import of a documented daily dataset, including an example generated without secrets. Support realistic owner-supplied history and the same normalization path for any authorized backfill. Preserve raw open/close prices, the agreed total-return basis, instrument identity, action data and known or assumed availability. Validate non-finite values, duplicates, currency, session gaps, inception, out-of-range dates and conflicting revisions. Show coverage before running. No backfilling an unavailable month with an earlier bar.

- **Observed replay** must resolve exact as-known inputs, time cutoffs and rule versions. Do not use later-restated adjusted prices or an unconfirmed row. Reproduce the prior result or explain precisely which input is unavailable.
- **Reconstructed history** requires a declared publication/processing lag and a defensible data vintage or event-based reconstruction. Label assumptions, gaps and action timing. Today's download timestamp is not proof of historic availability.
- **Exploratory latest data** may use corrected history. Identify it in every result, keep it ineligible for prospective decisions and promotion evidence, and never relabel it as observed.
- For the signal, compute a coherent total-return series as of each cutoff using compatible vintages or raw prices and eligible action events. Avoid chaining independently adjusted bars across adjustment resets. For economic accounting, use raw fills and explicit actions. The daily price fields alone may lack dividend payment dates. Require explicit action timing for exact settlement or disclose a versioned exploratory proxy. Never fabricate a verified payment date.
- Make dataset collection and validation separate from simulation. A simulation runs against pinned inputs offline. Extend existing object verification and retention so cleanup cannot orphan an experiment silently.

### 5.3 Reviewed portfolios

Support a documented JSON snapshot first, plus a downloadable synthetic example. CSV is optional. Accept opaque portfolio ID, source revision, as-of instant, USD, available and unsettled cash, identifier and quantity per holding, optional dated marks and totals, and signed outstanding activity. Require an explicit empty activity list or equivalent confirmation. Reject ambiguous duplicate assets, future dates, incompatible currency, inconsistent totals, invalid quantities and missing required mappings. Preserve unsupported holdings as explicit blockers if their exclusion would change NAV.

Stage the import, normalize and hash, show the owner the differences, then conditionally confirm that exact draft against the expected prior head. A repeated confirmation returns its original result. An older snapshot cannot silently replace a newer one. Embed explicit price, snapshot and activity freshness rules in the policy. The synthetic portfolio must work without uploading private data. Keep private amounts, identifiers and request bodies out of logs, analytics and email.

## 6. Decision engine and review

### Frozen rule and experiment registry

Implement a closed registry of validated rule types. Parameters are data. No user-supplied executable code. Freeze the question, rationale, competing explanation, universe, time bounds, signal, funding and portfolio rules, caps, freshness, clock, entry and exit policy, costs, benchmarks, primary metric, rejection criteria and sample designation before execution. Version material changes and link child trials. Preserve failed trials. Retrying the same interrupted job is different from deliberately registering a new trial.

The primary question is whether monthly timing reduces downside within a predeclared growth sacrifice relative to standing exposures. Require explicit tolerances before results are inspected. Do not claim a winning strategy if tolerances were absent, changed after inspection or tested on too little history.

| Policy | Broad | Sector | Bills |
|---|---:|---:|---:|
| Fixed higher | 80% | 20% | 0% |
| Fixed lower | 80% | 15% | 5% |
| Trend above mean | 80% | 20% | 0% |
| Trend at or below mean | 80% | 10% | 10% |

The trend rows describe two states of one rule. Use the final eligible total-return level of each of ten consecutive completed months including the current month. Compare the latest strictly above the simple arithmetic mean using unrounded decimal inputs. All three policies rebalance monthly with identical execution assumptions. No default no-trade band in the reference experiment. Rebalance drift even when the target weights did not change. Do not inject M1 filing conclusions into the price rule.

Implement exploratory → shadow → paper → manual review as deliberate, evidence-backed owner transitions, with suspension, reviewed resumption and retirement. Exploratory output is research only. Shadow records forward evaluations without actionable notifications. Paper permits local simulation. Manual review requires validated connected operation and reviewed holdings. Reject stale stage changes, new work after suspension, automatic promotion by a performance metric and activation from a synthetic result. An isolated demo may initialize a fictional paper version, visibly marked as such.

### Prospective evaluations

Use a durable strategy schedule keyed by strategy version, portfolio and logical session. Run only when the final session is complete and required data meet the policy, independently of report delivery. Record pending, blocked, watch, hold and action outcomes. A missed run recovered after expiry may record history but cannot issue a fresh actionable card for a stale window. Maintain an independent evaluation and review clock. Feed the next valid valuation and fill events into local paper paths across worker restarts.

Freeze all relevant revisions and readiness at decision time. If the first eligible price is known only after a later daily response, book the simulation when evidence arrives, retaining both the modeled execution instant and observation instant. Never promise an opening fill to an owner who responded after the open. Use a declared later executable reference or mark the window missed.

### Sizing and review contract

1. Compute portfolio value from a consistent set of dated marks and cash components. Aggregate holdings and pending commitments. The signed indicative delta equals target weight × current NAV minus current marked position minus signed pending value. Positive pending activity represents purchases.
2. Combine all legs before constraints. Evaluate no borrowing or shorting, lot size, fees, available cash, settlement, position, sector, look-through and turnover limits. Identify unsupported look-through data. Block if required. Record every binding constraint, the funding source, residual cash and the difference between desired and feasible amounts. Recheck after rounding.
3. Distinguish **hold** after an eligible calculation, **watch** for research-only items and **blocked** with reasons. Derive increase, reduce or exit from the feasible position change. Preserve the valid alternative of doing nothing. Show rule stage, inputs, date, rationale, counterargument, costs, next review and exact expiration.
4. Follow, resize, defer and skip create dated events. A resize changes only the discretionary plan. Reprice and validate both legs. Skip or expiry preserves current holdings. Revalidate server-side on every write, including portfolio head, price revisions, stage, constraints, current time and correction status. Use conditional writes and unique terminal transitions. Never copy old acceptance onto a replacement. A recorded choice cannot create a real fill.
5. Handle duplicate retries before a stale-version rejection for the original successful idempotency key. Include resource identity and expected version in the request signature. A different request with that key must conflict. Two competing valid choices may yield only one winner.

## 7. Simulation and measurement

### Independent capital paths

Use **five independent ledger instances** per comparable scenario. The two fixed mixes are separate references. Add the model, delayed model and discretionary paper paths. All start with identical capital, session coverage, initial conditions and external flows. Never share mutable cash or holdings across paths. Show observed owner activity as future work only in documentation.

- Model and benchmarks execute at the first eligible regular open strictly after readiness. Charge costs on each traded leg, including initial entry under the registered policy. Never use a price from the bar that produced the signal as a same-close fill.
- The delayed model follows the same targets at a declared later opportunity, for example a precommitted next-session close proxy. Apply the same delay when isolating human choice. A late response cannot use an elapsed price. Record expiry, skipped decisions and missed opportunities.
- Discretionary paper follows accepted or resized choices after review under the registered execution policy. A historical run without actual decisions can use clearly labeled scripted choices. Never invent observed human behavior. Where no comparable choices exist, show insufficient evidence for selection attribution.
- Resolve same-instant events in a documented deterministic order. Capture action entitlements from eligible holdings, settle due amounts, apply effective splits, honor cash availability, process eligible fills and mark positions. Test actions around entry and exit. No silent assumption of intraday sequencing from daily bars.

### Economic invariants

Use decimal money and quantities with explicit precision and rounding. Separate free cash, reserved cash, unsettled amounts, receivables, payables and marked positions. Count each economic component once. A pending purchase reserves spendable cash without lowering total equity. An unsettled sale is not automatically free cash. For strict cash mode, defer or reject the unfunded leg under a documented policy. A same-event netting assumption belongs only in a clearly labeled model.

- Ten shares at $100 become twenty at $50 following a 2-for-1 split. Equity remains $1,000 in a frictionless test.
- A $1 distribution on ten eligible shares creates one $10 receivable. Payment replaces that receivable with cash. A purchase after entitlement earns nothing. A later sale does not erase an existing right. Do not count a dividend again in adjusted marks.
- A flat-price portfolio with no trades or costs has no investment gain when cash is added. Neutralize external flows when computing time-weighted return. A split alone cannot cause a drawdown.
- Append compensating entries for corrected economic events. Validate balanced postings, no duplicate effects and reconciliation to independently recomputed positions and cash at every valuation. Withhold trusted comparisons if reconciliation fails. Persist the cause.

### Workbench and reproducibility

Run a synthetic history long enough for warm-up, multiple reversals, drift, a drawdown, recovery, a split, a distribution, an external cash flow and at least one failure case. Include one deliberately rejected trial. Use a deterministic seed or fixed input generator. Compare all three policies under **0, 5 and 20 bp per side** and the same policies with one extra session of delay. This yields 18 policy/cost/timing combinations before discretionary variants. Reuse the matching base model and reference paths. Count each comparison cell only once. Keep the primary comparison separate from sensitivity analysis.

Show net time-weighted return, annualized growth when meaningful, daily return volatility, peak-to-trough drawdown, time underwater, turnover convention, costs and eligible, blocked, acted-on and expired decision counts. Calculate drawdown from the flow-adjusted wealth index. State valuation frequency, annualization, inception, warm-up, gaps and limitations. Do not report a favorable value for undefined metrics. Show whether the rule met its frozen downside and growth criteria against each alternative. Label exploratory, held-out and prospective periods independently of the data's vintage classification.

Pin dataset and action revisions, cutoffs, availability policy, portfolio start, external flows, decision history, strategy and cost versions, calendar, engine version, code and dependency identity and seed. A replay must recompute results from inputs, compare decision, ledger and metric digests, and explain divergence or missing inputs. Exclude incidental IDs and wall-clock timings from deterministic content hashes. Replaying cannot create operational decisions, alter owner state, ingest data or notify anyone.

## 8. API, worker and user experience

Implement the M2 contracts in architecture §5 under `/v1`. Preserve existing authorization and private responses. Use typed models, descriptive errors, asynchronous status and pagination where appropriate.

| Routes | Owner behavior |
|---|---|
| `POST /portfolio-imports`, `POST /portfolio-imports/{id}/confirm` | Preview normalized values and warnings. Confirm against the reviewed head. Show holdings, pending activity, freshness and history. |
| `POST /experiments`, `GET /experiments/{id}` | Register and enqueue immutable work. See queued, running, failed, rejected and completed states with assumptions, comparisons and drill-downs. |
| `GET /proposals`, `POST /proposals/{id}/decisions` | Review the exact proposal version. Follow, resize with preview, defer or skip. Show actionable errors and refresh on conflicts. |

Add only supporting routes needed for strategy stage history, datasets, lists, ledger events, outcomes and replay. Preserve `Idempotency-Key`, `If-Match`, owner scoping, 409/412 conflicts and typed 422 errors. Reuse the existing command helper where appropriate, without caching sensitive raw imports or returning a result for the wrong resource.

Compute trials outside HTTP transactions and the single-owner advisory lock. Use bounded leases, immutable run inputs, idempotent output keys and fenced publication. Isolate long calculations from report and polling deadlines. A restarted job may deterministically recompute, but partial runs cannot appear successful or issue duplicate cards. Preserve `REPORTS=off` semantics and do not route new job kinds through the provider-fetch fallback.

**Owner screens**

- **Today** keeps research and time-limited paper items visibly distinct. Show freshness, stage, urgent blockers and a link to the relevant card. Preserve original briefs. Avoid leaking private portfolio values into M1 email or notification previews.
- **Decisions** leads with the change, funding source, rationale, competing explanation and expiry. Show “before / proposed / after costs” clearly. Let the owner inspect every input and see a resize preview without committing.
- **Experiments** exposes registration, assumptions, comparisons, trade and decision detail, rejected trials and replay. Pair a readable performance/drawdown chart with equivalent accessible data. Compare matching periods and distinguish synthetic from observed results.
- **Portfolio** supports guided fictional setup or reviewed import, pending activity, current allocations, five paths and ledger drill-downs. Make mode and data quality visible without opening Settings.

Use the existing visual language. Test narrow and desktop layouts, keyboard navigation, focus after an invalid edit, long tickers, negative values, missing data, a stale tab and an empty workspace. Do not hide critical information below long research history or require a chart to understand a risk.

## 9. Implementation order and release evidence

Build in these increments within the implementation session. Verify each usable slice and continue until the entire local phase is complete.

1. **Baseline and provenance.** Record the M1 gate evidence. Add schema, historical dataset path, time and calendar primitives, fixture generator, import preview and confirmation. Test a 003 upgrade.
2. **One monthly decision.** Exercise the reference scenario through the application layer with versioned inputs, deterministic sizing, review and expiry. Test concurrent actions before building wider UI.
3. **Full simulation.** Run the reference policies and five paths, stress cases, ledger checks and independent replay. Persist failures. Wire scheduled forward evaluations and restart recovery.
4. **Owner experience and hardening.** Complete the generated contract, web screens, browser journeys, CI, operations, restore and regression checks. Leave no fixture-only shortcut for behavior intended to work with imported data.

### Acceptance matrix

| ID | Gate | Evidence required |
|---|---|---|
| D01 | G3 | Preview a valid and invalid import. Reject duplicate, stale and conflicting confirmations. Show independent fictional setup. |
| D02 | G3 | Exercise increase, reduce, exit, hold, watch and blocked. Missing inputs cannot produce hold. Test exit with the bill weight moving to zero. |
| D03 | G3 | Inspect the $50,000 card, funding source, indicative versus feasible sizing, costs, risk limits, input trace and expiry. |
| D04 | G3 | Follow, resize, defer, skip and ignore on separate branches. Preserve the original model path. Prove one terminal response under concurrency. |
| D05 | G3 | Challenge an open tab with new prices, expired time, changed holdings, a material correction and suspension. Refuse stale acceptance and prevent duplicate effects. |
| E01 | G4 | Register a trial before running it. Retain changed parameters as a new version, plus a failed run and a completed strategy rejection. |
| E02 | G4 | Verify strict timing, monthly equality and missing history, session delay, net costs, split, dividend, settlement, future-data perturbation and corrections. |
| E03 | G4 | Reconcile five paths to independent arithmetic. Check equal external flows, metric definitions, all sensitivity cells, replay and restart after interruption. |
| E05 | G4 | Require explicit evidence for promotion. Test suspension during a run, retirement and refusal to activate connected outputs with unmet prerequisites. |

### Delivery checklist

- Follow the current Makefile and CI. Use `make setup`, `make migrate`, `make schema`, `make check`, `make test`, `make e2e`, `make replay`, `make verify`, `make watchdog` and `make restore` with the appropriate isolated databases and seeded state. Review paths and environment first. The restore script currently targets the default demo database. Never reset an existing owner's workspace. Check schema regeneration against the new committed or intended generated contract.
- Add a repeatable M2 demo and verification command. Exercise API and browser flows and inspect rendered results. Re-run the original amended filing, degraded coverage, late cutoff, duplicate workers, uncertain send and read-only restore cases. Test both synthetic time and connected-style post-commit visibility with controlled local inputs. Keep external network disabled for replay.
- Update README, operations, CI and example configuration as needed. Create `docs/phase-2-status.md` with revision, setup, exact commands, sample walkthrough, execution assumptions, data lineage, gate-by-gate evidence, remaining limitations and rollback. Preserve M1 historical findings. Provide a way to disable new work without deleting completed runs.
- Report **passed**, **failed** or **unverified** per requirement. Separate G1, G2, G3, G4, live historical readiness, hosted deployment and strategy eligibility. Describe every unsupported path honestly. A local success does not certify profit, live readiness or the 99% operational target.
