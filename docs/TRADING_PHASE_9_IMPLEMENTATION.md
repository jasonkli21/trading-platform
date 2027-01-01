# Phase 9 · Recommendations and portfolio intelligence

[Trading Research](https://github.com/jasonkli21/trading-platform) · [Phase 8 review commit 8b40ec7](https://github.com/jasonkli21/trading-platform/commit/8b40ec72bc79d1acd1b6a795988257695f4e96c6)

[Astra Medium implementation](../prompts/TRADING_PHASE_9_IMPLEMENTATION_PROMPT.md) · [Sol Medium review and hardening](../prompts/TRADING_PHASE_9_REVIEW_PROMPT.md)

## The decision to make clear

**If I halve my semiconductor fund, how much semiconductor exposure do I still own through my other funds?** In the fictional $50,000 Practice portfolio, a 20% direct position contributes to 28% total semiconductor exposure once the broad fund is included. The monthly rule proposes 10% direct. That still leaves about 18% exposure. Compare staying put, choosing 12% and following the full reduction. Show where the money goes, what the change costs, which risks remain, and how a rebound could make doing nothing preferable.

Follow the decision through two independent endings. In one, a corrected monthly level eliminates the proposed change. In the other, the owner chooses 12%, a later price differs from the estimate and the journal explains the outcome. The owner can trace every number back to the version available at the time.

Deliver **9A** (portfolio, risk and scenarios) and **9B** (recommendation, review and outcome evaluation) in one implementation session. Use the existing Decisions and Portfolio screens. The complete demonstration runs with inference off and no credentials. The only reviewable actions are local fictional paper decisions.

| Gate | Evidence of completion |
| --- | --- |
| P9-00 | Populated 011 baselines, compatibility map and a demonstrated $0 operating boundary |
| P9-01 | Versioned portfolio and evidence inputs with an explicit read-only integration contract |
| P9-02 | Reconciled direct and underlying exposure, overlap, concentration, geography and cash |
| P9-03 | Comparable risk measures, coverage, invalid states and traceable inputs |
| P9-04 | Editable, funded comparisons with separate shock, rebound and sustained-rate cases |
| P9-05 | A reproducible recommendation with supporting and contrary evidence, alternatives, uncertainty and expiry |
| P9-06 | One paper decision history with stale-input protection, correction and recovery |
| P9-07 | Complete response denominators and distinct research, strategy, human and execution outcomes |
| P9-08 | Working API, generated client, desktop and mobile journeys, and two reproducible endings |
| P9-09 | Independent checks, replay, upgrade, rollback, restore, packaging and operating documentation |

## P9-00 · Establish the working boundary

Read [PRD](PRD.md) D01–D06, E01–E05 and G1–G6, [architecture](ARCHITECTURE.md) ``3, 5–7, 9 and 12–14, [operations](operations.md), the [paper](phase-2-review.md), [investigation](phase-3-review.md), [strategy](phase-7-review.md) and [analyst](phase-8-review.md) reviews, [strategy conventions](strategies.md) and [analyst guide](analysts.md). Check applicable instructions, actual branch and base, untracked inputs, migrations, README, build and CI. Preserve unrelated work. Document any drift from the linked base before relying on paths or fixture results.

**Phase 8 was partially verified.** Its two local fixtures support restricted development using verified read-only references, coverage and limitations. The durable recorded path covers the shipment conflict. General model quality, arbitrary entitlements, live data and external recommendation release remain unproven. A missing or ambiguous input must remain visible even when all technical checks pass.

### Keep the free path complete

- Use the existing machine, native PostgreSQL 16, private local files and locked Python/React stack. No required accounts, keys, signup, cards, trials, credits, downloaded models, external APIs, paid fallback, cloud resources, telemetry or owner setup beyond local prerequisites. Dependency downloads, electricity, storage and existing subscriptions are separate from **$0 incremental service spend**.
- After dependency and browser setup, deny external egress. Exercise the whole new workflow offline. Measure inherited scripted loopback fixture setup separately. Phase 9 adds zero provider calls, model sends, reservations, mail, broker requests or cloud writes. Assert unchanged counters before and after generation, comparison, review, refresh and replay. Dummy credentials cannot activate anything. Leave Phase 5–8 quotas, rights checks, cache policy and fail-closed behavior intact. Coding subscriptions are for development only.
- Local demo/test only, using existing owner, role, workspace, private storage and paper controls. Reject hosted and connected use. `PAPER=off` prevents new work and permits authorized read-only inspection and verification. No real portfolio processing in this feature, trading, broker-paper submission, manual activation, live alerts, automatic promotion, order export or deployment.
- Keep the larger dashboard for 10, broker/deployment preparation for 11, onboarding and broader hardening for 12, explicit owner wiring and activation for 13, live evaluation for 14. Automated execution is a separate decision.

### Protect existing replay

Prefer an additive sibling `services/api/app/recommendations/` package, a single additive migration after 011 (expected `012`), thin HTTP and CLI layers and pure calculations. Keep new fixture data explicit and versioned. Avoid a second ledger, scheduling system, strategy registry, research store or generic optimizer.

| Inspect under `services/api/app/` | Reuse or protect |
| --- | --- |
| `paper/inputs.py`, `examples.py`, `demo.py`, `rules.py` | Actual cutoff, signal, sandbox, lot, fee, cash and eligibility rules. Read `Trial` defaults before deriving expected figures. |
| `paper/journal.py`, `jobs.py`, `routes.py` | Confirmed versions, state, invalidation, scheduling, decisions, per-card and run verification, idempotency and locks. |
| `paper/simulation.py`, `ledger.py`, `review/demo.py`, `review/economics.py`, `review/routes.py` | Five comparable paths, different fill clocks, practice catch-up, observed activity matching, coverage and reconciliation. |
| `analysts/service.py`, `analysts/evidence.py`, `analysts/historical.py`, `strategies/service.py` | Verified weekly note replay, separate historical reader, evidence rights, exact studies, controls and limitations. |
| `http.py`, `cli.py`, `storage.py`, `apps/web/src/` at repo root | Owner authorization, command signatures, read-only verify and restore, quarantine, shared request handling, paper and analyst UI. |

Inspect identity functions before editing. Paper hashes every `paper/*.py` plus `core.py` and `uv.lock`. Review binds its own modules and shared dependencies. History and strategy identities transitively depend on earlier code. Even adding a Python file in a hashed directory can strand an existing run. Check analyst replay too. Prefer leaving those files and both lockfiles untouched. Never rewrite a historical signature or bypass mismatches. If a change is unavoidable, demonstrate compatibility or supply tested matched-source recovery and report its limits.

Before changes retain separate disposable 011 datasets for the open paper card, weekly investigation with analyst notes and activity, and history with frozen studies and analyst evidence. Save matched source, logical row comparisons, verifier results and object hashes. Do not reset an existing owner's workspace.

## 9A · Understand the portfolio before comparing actions

### P9-01 · Select and freeze the right inputs

1. Start with the existing server-generated `Practice` holding, confirmed draft, proposal, trial and October synthetic dataset. Resolve the exact portfolio, stage, universe, currency, calendar, raw marks, quantities, available and unsettled cash, reservations, signed pending activity, valuation time and prior revision. Check stored objects, not just summary JSON. Verify the relevant proposal using the existing verifier and reconcile the actual dataset with its retained metadata.
2. Define an optional **read-only Portfolio Intelligence snapshot adapter** over a bounded, versioned local example. Document the proposed interchange format, precise units, opaque IDs, source revision, valuation and availability times, mapping, controls and completeness. Exercise a valid fixture, repeat, update, stale revision, ambiguous identifier and unbalanced total through validation and a change preview. Use an allowlisted synthetic sample for the UI. Keep normal imports private and ineligible. Neither a file flag nor a portfolio name grants practice status. No connection, account lookup, shared DB, writeback, tax lots or assumed existing export. The standalone path must work without this adapter.
3. Add dated synthetic fund compositions and classifications with stable issuer IDs, fund IDs, asset class, sector, issuer country, weight, effective date, release, confirmation, revision, rights, source and supersession. Record the mapping between a fictional issuer and any referenced research explicitly. Reject duplicate rows, ambiguous mappings, unsupported nested funds, inconsistent totals, invalid weights, currencies or units. Distinguish a partial file with explicit unknown residual from a malformed file. Bound file size, rows, nesting, numeric scale and computational work.
4. Pin the **decision time** separately from **time of analysis**, **review time** and **outcome cutoff**. Select only information effective and available under the relevant clock. Never join workspaces or infer visibility from an earlier event date, matching ticker or wall-clock order. Record review, paper and study boundaries separately. If a note was produced later or a clock cannot be reconciled, label it later context and exclude it from the original rationale. No future fill, return or revised classification may enter a prior recommendation.
5. Retain immutable inputs or verified references plus canonical digests, settings, calendar, engine/reader versions, assumptions, omission codes and predecessor. Bind computations to the selected snapshot and proposal revision. Keep derived views disposable or reproducible. Recheck current rights on preview, publication, reopen, comparisons, cache hits and replay. Withhold restricted material and its derived claims. An old digest proves identity only.

Use UTC instants and the existing exchange calendar. Use decimal values for money, weights, units and fees. Reject nonfinite numbers, booleans masquerading as numbers and lossy coercion. Clearly separate fractions, percentages, percentage points and basis points. Round only for display except where the paper lot policy requires rounding.

### P9-02 · Explain what the owner owns

Show current, committed, proposed, feasible and resized positions. Present direct fund weights and disjoint underlying exposures in separate views. Include target drift, size, contribution by fund, cash, encumbrances, turnover, top issuers, sector and geography. For each total make its basis, as-of date, coverage and component amounts inspectable.

- Reconcile net asset value against the authoritative holdings and cash accounts. A pending trade is a commitment, never an additional holding. Reserve pending buys and fees. Do not spend pending sales, unsettled balances or unpaid distributions. Respect the existing rules for netting new simulated legs. Distinguish a bill fund from settled cash.
- Within each fund multiply its market value by each constituent weight. Sum across funds and direct holdings by stable economic issuer. Do not add the ETF wrapper again. Reconcile every partition to NAV with cash, bills, other assets and unknowns explicit. Define geography as issuer domicile for this fixture. Do not infer revenue geography from listing venue.
- For two funds compute weighted overlap as the sum of the smaller weight for each shared issuer. Display shared names and contributions. Separately show the dollars held in those names across the actual portfolio. Overlap is descriptive and is never deducted from portfolio value. Do not infer correlation from overlap.
- Show top-one and top-five concentration and a diversification measure, such as sum of squared issuer weights with effective count as its reciprocal. State the eligible equity denominator, exclusions and coverage. If unknown weights could change the result, label bounds or suppress the exact ranking and score. Never treat an aggregate “other” bucket as one issuer.
- Keep the original direct caps and the paper engine's limitations visible. A Phase 9 analytic overlay cannot satisfy a registered `lookthrough=True` requirement rejected by the paper engine. Show risk warnings and any separate scenario constraints with the policy version, threshold and actual value. Do not silently change or relax existing rules.

#### Synthetic acceptance fixture to add

Use the exact October paper prices and positions. For the new composition fixture use distinct underlying IDs and complete per-name data. The table specifies aggregates. Split the remainder across enough smaller issuers to make concentration meaningful. The two named issuers are the only shared names. These weights, geography, sensitivity and risk-window defaults are new test assumptions for Phase 9. Do not attribute them to the current repository or to real funds. Both are semiconductor companies.

| Fund | Meridian Silicon | Atlas | Other semiconductors | Non-semiconductor equities | Short bills |
| --- | ---: | ---: | ---: | ---: | ---: |
| WORLD | 8% | 2% | 0% | 90% | 0% |
| CHIPS | 40% | 20% | 40% | 0% | 0% |
| CASHX | 0% | 0% | 0% | 0% | 100% |

Use 60% US domicile for WORLD and 75% for CHIPS, with consistent domiciles for shared issuers. At $40,000 WORLD and $10,000 CHIPS, require $14,000 semiconductor exposure, $7,200 Meridian ($3,200 + $4,000), $2,800 Atlas, $10,000 held in the two shared issuers, 10% pair overlap and $31,500 US equity. Give each figure an auditable decomposition. Withhold one constituent, then restore it in a later revision. Earlier outputs stay reproducible, with coverage and limits visible at each revision.

### P9-03 · Compare risk on a common basis

Use existing audited return readers where suitable. Supply a transparent synthetic, point-in-time calibration history if the October fixture lacks a usable common window. Bind it to the same instruments, date and currency. Keep it separate from execution bars and identify the new assumptions. Do not turn reconstructed data into observed performance.

1. Define a versioned default of 60 consecutive common session returns ending no later than the cutoff, requiring 61 eligible levels. Show dates, eligible versus required count, gaps and basis. Compute aligned simple total returns once, accounting for splits and distributions exactly once. Never forward-fill missing data, pair unequal dates or use the next open to complete a window.
2. Show pairwise Pearson correlations, annualized sample volatility and maximum drawdown with peak and trough. Use sample standard deviation times √252 and compounded wealth relative to the running peak including initial wealth. A zero-variance leg has undefined correlation. Constant returns can still have well-defined volatility and drawdown. Report missing, insufficient or undefined with specific reasons.
3. For each mix compare on the same dates using the same explicit weighting convention, such as constant initial weights rebalanced daily without trading costs for this risk illustration. Include cash with its stated return assumption. Label this a hypothetical risk comparison. Keep actual path metrics, net costs and drift in the paper ledger separate. Do not cherry-pick dates by mix or present a confidence score as a calibrated probability.
4. Test known perfect and inverse relationships, a flat series, a missing middle session, 59 vs 60 returns, a pure split, ex/payment dates, a price revision confirmed late, and a path `100 → 120 → 90 → 108` with 25% peak-to-trough loss. Give independent expected results for a nontrivial mixed portfolio. Use documented numerical tolerances for statistics only.

### P9-04 · Compare doing nothing, reducing and resizing

Make the choices editable and reversible without recording a decision. Default to unchanged holdings, the paper recommendation and a 12% direct CHIPS alternative. Let the owner edit the alternative and shock within validated bounds. Recompute through the existing allocator or paper preview. Show both ideal target weights and feasible amounts including residual cash, constraints, fees, funding and post-cost weights. A no-trade path preserves actual positions and incurs no new trade cost. A hypothetical target equal to a desired policy is not necessarily no trade.

**Use these checks on the new synthetic compositions.** October starts with 400 WORLD and 100 CHIPS at $100. The table uses original $50,000 NAV, ideal targets and a single shock at unchanged marks before implementation costs. The UI must also provide the funded comparison.

| Choice | Direct CHIPS | Total semiconductor exposure | Semiconductor decline of 30% | Semiconductor rebound of 20% |
| --- | ---: | ---: | ---: | ---: |
| Leave holdings unchanged | 20% | $14,000 · 28% | −$4,200 | +$2,800 |
| Resize to 12% | 12% | $10,000 · 20% | −$3,000 | +$2,000 |
| Follow to 10% | 10% | $9,000 · 18% | −$2,700 | +$1,800 |

- The reduction avoids $1,500 in the decline and gives up $1,000 in the rebound before fees. A fund-only shock to CHIPS is a different case. At unchanged holdings a 30% fund-only decline costs $3,000. Apply each underlying shock once. Do not shock both an issuer and its ETF wrapper for the same event.
- Show the **funded** check using default netting, five basis points on each leg and 0.000001-share lots rounded toward zero. Selling 50 CHIPS yields $4,997.50 net. Buy 49.950024 CASHX for $4,995.0024. Actual estimated fees total $4.9975012, leaving $0.0000988 cash and $49,995.0024988 NAV. Semiconductor exposure remains $9,000, slightly above 18% of post-cost NAV. Relative to starting NAV the decline now costs $2,704.9975012 including fees. Do not subtract fees twice or book the estimate as a fill.
- Include a **sustained higher-rate scenario** with a labeled horizon and user-editable basis-point change. Use an explicit synthetic sensitivity, for example 0.25 years modified duration for CASHX, and a +200 bp shift held for three monthly checkpoints. Under a first-order price-only assumption, the $5,000 ideal bill position loses $25 once. Preserve the level shift at later checkpoints. Do not repeat the same shock each month. Show excluded carry, convexity, reinvestment and equity response. Unknown sensitivities limit the claim to covered legs. Expose the covered amount and do not imply an economy-wide forecast.
- Test zero shock, rebound, saturated loss, missing compositions, invalid resize, fees, below-lot residuals and non-netting. Reject unsupported compounding and ambiguous overlapping shocks. Report dollar and percentage impact, starting basis, resulting NAV and difference from unchanged. Keep deterministic scenarios separate from forecast probabilities, expected returns and realized outcomes.

## 9B · Make the recommendation reviewable and measurable

### P9-05 · Build one explainable recommendation per evaluated revision

Use the existing monthly proposal as the sole authority for direction, sizes, eligibility and review. Create a versioned explanation and comparison tied to that exact proposal. Cover more than the happy-path seed. A second valid portfolio or composition revision must produce different numbers from actual inputs. No hardcoded output, ticker heuristics, free-text inference, score averaging or favorable benchmark selection.

| Owner question | Required content |
| --- | --- |
| What changed? | Status, leg actions, trial/rule version, cutoff, market condition, dated signal, prior comparison and trigger. Distinguish a new finding from a rule change. |
| What would I own? | Current, committed, target and feasible weights, quantity, dollar changes, funding, turnover, fees, slack, remaining exposure and warnings. |
| Why consider it? | Reproducible calculations, supporting facts, dated source links, strategy evidence, limitations and missing data. Identify which inputs actually drive the rule. |
| What argues against it? | At least one concrete contrary case, the unchanged alternative and a funded resize. Quantify rebound cost and residual risk. Preserve disagreement and incomplete peer coverage. |
| How reliable is this? | Separate calculation validity, coverage, evidence age, strategy sample adequacy and unresolved thesis. Avoid an invented confidence percentage. A valid paper calculation may have insufficient investment evidence. |
| How long does it apply? | Horizon, first eligible model time, action deadline, next scheduled review, invalidators and what the owner can check next. Distinguish local estimates from future fills. |

**Use three evidence paths deliberately.**

1. **Rule and market condition.** For the original October 30, 2026 Practice example, the ten completed levels are eight 100s, 103 and 97. The mean is 100. Strictly above selects 20% sector, otherwise 10%. Keep 80% broad and the remainder in bills. Show the underlying dates, readiness and why equality selects 10%. The correction replaces 97 with 107, so the mean becomes 101 and the new target is 20%. With unchanged holdings that is a valid hold. A pending amendment, missing level or stale holding must never read as hold.
2. **Fundamental context.** Reuse a verified Phase 8 weekly note through the actual reader and explicit issuer crosswalk. The amended Meridian change moves from −10% to +2%. One of two comparable peers declined out of three eligible. Both shipment accounts remain visible. Show Meridian's dollars across both funds, why an issuer matters, and why the filing alone cannot establish a sector downturn. Show the dated boundary and any staleness. Link a permitted supporting field and the negated statement. Assemble the weekly fixture before the October decision where possible. Do not imply the note drove the signal or that a newly generated retrospective companion was known earlier.
3. **Strategy evidence.** Resolve the exact trial's available run, controls, comparison dates, costs, status and rejection criteria. If insufficient or unavailable, say so. In the separate history workspace, exercise the Phase 8 verified study reader in a read-only, research-only view. Show all four controls, observed gaps, blocked decision, no search winner and sealed 2025 test. A different strategy, universe or sample never qualifies the October trial. No cross-workspace joins, automatic promotion or study mutation.

A missing optional note or unavailable statistic removes that claim and adds a reason. A required input failure, broken binding or unverifiable mandatory policy blocks the affected decision surface. A Phase 9 outage cannot silently reclassify a recommendation as safe. Keep existing independent paper behavior intact. No research or scenario control issues a decision.

### P9-06 · Reuse the paper journal and protect the review

Build an integrated preview, explicit confirmation and durable receipt. Reuse `paper.journal.state`, `decide`, `invalidated`, confirmed visibility and existing transaction order. Do not fork the source of truth. The paper API already offers `POST /v1/proposals/{id}/preview` and `POST /v1/proposals/{id}/decisions`. Inspect their actual side effects. The existing preview enters a writer transaction and can advance the demo clock. Keep free-form what-if computations read-only. Do not issue a POST on page load.

- Preserve pending, watch, blocked, hold, action, expired, superseded and reviewed states. Show increase, reduce, exit and unchanged per leg where supported. A watch offers research follow-up only. A valid hold explains why no change is needed. A blocked row states what is missing. No action controls outside eligible open paper cards.
- Review offers follow, resize, defer and skip with optional private reason. Confirm the exact target, estimated legs, fees, exposure, version and deadline reviewed. Defer leaves the original expiry. Resize must pass existing validation even at the endpoints. A review never records a fill, changes real holdings or edits a study.
- Bind the Phase 9 preview to the owner/workspace, proposal ID/revision, decision sequence, snapshot, engine, dataset, stage, current exposure revision, relevant evidence permissions, settings and selected target. Recheck under the same serialization boundary as the journal append. A changed digest requires a fresh preview. A new optional note can supersede the explanation without fabricating a new paper proposal or erasing a decision. If the old API cannot enforce the extra binding, add a thin command around the existing journal function in the sibling package. One owner confirmation produces one authoritative decision.
- Use the inherited `X-Research`, `Idempotency-Key` and `If-Match` conventions. A lost response to an identical confirmed request returns the original receipt without appending again. Changed payload with reused key conflicts. Stale precondition fails. Recheck permissions before returning protected content. Race two clients, correction, pause, stage change and expiry. Check just before, exactly at and just after the deadline with the exchange calendar.
- Re-read state on reopen and before confirmation. A corrected card identifies its predecessor and changed inputs. It cannot inherit acceptance. Invalidation before a scheduled simulated fill cancels pending work according to existing rules. Never erase an already posted event. Support original, superseded and current views without exposing future evidence in a historical view.

### P9-07 · Explain outcomes without cherry-picking

Build a review history and cohort summary from the journal, verified forward runs and the Phase 3 activity book. Make the denominator and the observation window visible. Show each scheduled opportunity including holds, watches, blocks, open items and revisions. Group by trial, portfolio and session. Retain every revision but count a decision opportunity once, and show invalidated decisions separately. Reconcile all counts. Never regard silence as a rejection.

| Outcome | Interpretation |
| --- | --- |
| Followed | Confirmed follow. Track simulated fill eligibility and actual observed match separately. |
| Rejected | Explicit skip, including the original rationale and optional private reason when authorized. |
| Modified | Confirmed resize. Compare chosen and original target and funded legs. |
| Delayed | Record each defer and elapsed time to terminal action or expiration. A deferred follow counts once in terminal totals and once in the separately labeled delay breakdown. |
| Ignored | Eligible action expired with no confirmed response. Separate defer-only expiry, still open and invalidated items. Never infer that the owner saw a card. |

Use deterministic test cohorts that cover all five behaviors plus defer-to-expiry, supersession, no fill, missed evaluation and insufficient follow-up. Derive them through real commands or production journal readers over valid synthetic records. Keep mutually exclusive terminal totals separate from overlapping flags. Compare every eligible response group at common predeclared horizons, including one-session results and a longer horizon that can still be immature. Report eligible, matched, missing and censored counts. Don't extrapolate a one-day outcome.

**Separate four questions.**

- **Research quality.** Was the original factual claim supported at cutoff? What was corrected, contested or unresolved? Use independent later labels only where defined and timely. No P&L-based truth score. Report evidence and scoring denominators.
- **Strategy quality.** Compare the verified model path against both existing fixed higher and lower exposure controls and the unchanged starting portfolio where comparable. Fixed-weight rebalancing is not the same as a frozen no-trade path. Mark unchanged holdings through the same flows, actions and dates. Carry forward blocked observations and insufficient samples.
- **Timing and owner choice.** Compare delayed minus model under the same policy, then discretionary minus delayed. Use the actual simulator's later-open and close conventions. Separate selection from sizing only where matched alternatives exist. Do not call every delayed-path difference a human deferral. A recorded choice is not the executed price.
- **Execution and reconciliation.** Use verified Phase 3 matches for observed minus discretionary. Show quantity, timing, fees, cash, corporate actions and unexplained residual. Respect partial fills, reversals, missing controls and coverage. Suppress unsupported terms instead of forcing a zero residual. Preserve redaction and never use real statements.

For a common endpoint and equal flows reconcile the dollar bridge `observed − reference = (model − reference) + (delayed − model) + (discretionary − delayed) + (observed − discretionary)` for each supported reference. Show missing stages as unavailable. Do not sum overlapping return percentages. Test each term independently, since offsetting errors still telescope. Use matched path calculations for returns and retain the original versus corrected result at each outcome cutoff.

**Concrete reconciliation.** Reuse `review/demo.py` and the documented Practice catch-up in a separate run. The 12% choice is recorded before the November 2 close. Match the fictional 40-share CHIPS sale at $98 with no fee to the exact proposal. At close, 400 WORLD × $100 + 60 CHIPS × $98 + $3,920 cash = **$49,800**. The unchanged portfolio also marks to $49,800 at that instant. That coincidence does not establish matching holdings or execution. Do not invent the unobserved CASHX purchase. Show the distinction between the 40-share estimate, the policy sized again at the fill mark and the matched sale. Withhold attribution before reconciliation, then demonstrate correction and replay.

## P9-08 · Application and owner experience

Integrate into `apps/web/src/paper.tsx`, `main.tsx`, `review.tsx` and existing analyst/study links as appropriate. Keep the new calculations and substantial UI components in focused modules. The API owns all eligibility, calculations and permissions. Use typed responses, bounded inputs, stable error codes, generated `schema.ts` and the existing request helpers. No arbitrary resource URLs or client-supplied portfolio truth.

### Suggested interface

The names below describe new contracts. Adapt to the checkout and document the shipped routes. Prefer synchronous bounded calculations and atomic writes. If work must be queued, reuse existing lease, retry and fencing conventions.

| Operation under `/v1` | Contract |
| --- | --- |
| `GET /recommendations` and `GET /recommendations/{id}` | Stable pagination and exact revision lookup, current eligibility, previous/next, frozen evidence and explicit reasons. An unknown ID never opens another card. |
| `GET /recommendations/{id}/exposure` | Authorized decomposition, coverage, effective dates, risk inputs and methodology. |
| `POST /recommendations/{id}/compare` | Side-effect-free bounded scenario comparison and review preview. Return a digest tied to exact inputs and expiry. No clock advance or writes. |
| `POST /recommendations/{id}/review` if necessary | Atomic binding check and existing journal decision, with one key and expected version. Preserve original paper endpoints. |
| `GET /recommendations/{id}/outcome` and a cohort read | Dated response events, matched ledger links, coverage, attribution and reconciliation limits. |
| Local generation and verification | Explicit, rerunnable CLI or existing local tick after inputs become confirmed. No writes from a GET. Concurrent requests for the same inputs converge. |

Keep a minimal immutable recommendation record, versioned composition inputs, exact dependencies, prior revision, policy and result checksum. Derive counts from the journal. Pin separately versioned evaluations to outcome cutoffs. Uniqueness must prevent duplicate publication. Prepare expensive work outside locks, then recheck the complete dependency set under lock. Never publish stale results. Use server-scoped lookups and private cache controls. Prevent leakage through URLs, browser persistence, copied links, logs, exception text, retained command bodies and model payloads. No raw uploads or account identifiers in new records.

### What to show first

1. **Decisions.** Lead with “Reduce CHIPS from 20% to 10%” and the paper label. Place the remaining semiconductor exposure, estimated cost, main objection and expiry near it. Use plain language for hold, watch and blocked. Show “What would change this?” with dated triggers. Reveal units, rule math and evidence on request. Make the unchanged option equally easy to inspect.
2. **Portfolio.** Compare current, proposed and resized holdings on a common scale. Let the owner open the $14,000 total down to the two funds and inspect Meridian. Show missing coverage beside affected values. Connect the editable shocks to actual positions. Always show signs, units, baseline and assumptions. Supply a readable table for charts.
3. **Review and outcome.** Preview a resize, confirm once, reload the receipt, follow the card into its history, and inspect a simulated versus observed difference. Navigate back to the precise supporting note, statement or ledger row. Keep a visible history link on superseded cards. When an input changes during review, preserve the old preview for comparison while disabling submission until refreshed.
4. Use the existing restrained visual style, keyboard navigation, visible focus, labeled controls, focus return, non-color status cues and accessible dialogs. On a 390 × 844 viewport keep the action, evidence warning and expiry legible without horizontal page scrolling. Handle loading, missing, denied, empty, stale, expired, failed and interrupted states. Avoid a new dashboard or duplicate top-level navigation.

### Demonstrations to ship

Provide the following Make targets or document equally short equivalents. Reuse the isolated PostgreSQL pattern in `infra/history.sh` with private permissions, safe environment defaults, cleanup traps and fresh names. Leave running owner workspaces untouched. The interactive launcher must start with a reviewable decision and explain exactly how to advance the same retained workspace. Do not require DB editing, keys, manual imports or network services.

```sh
make setup
make recommendation-local
make recommendation-serve
# After stopping the first interactive run, use a new private workspace
make recommendation-serve SCENARIO=outcomes
```

- **Open and corrected.** Seed the weekly evidence and deterministic notes, then the paper example in a compatible fresh demo. The weekly setup expects a fresh workspace. Stop before the inherited catch-up step, which can preselect a 12% resize and close the card. Verify the open card, alternatives and citations. Supply a documented correction action for the same workspace before close. Verify the old review fails and the replacement is hold. Also exercise the no-response expiry in an independent run.
- **Outcomes.** Prepare the existing catch-up and Practice activity workflow on a new database. Establish the resize, compare unmatched and matched states, reconcile the $49,800 control, and trace the chosen path. No scripted resize on the interactive open-card branch. Keep the historical research walkthrough on its own database and demonstrate the research-only boundary there.
- Noninteractive verification must exercise both endings, the cohort cases and the separate historical control. Print the reviewed IDs, coverage, key numbers, pass/fail results and incremental dispatch counts without exposing secrets. Return nonzero for a failed invariant.

## P9-09 · Verification, recovery and handoff

### Tests that can disprove the result

Use hand-derived expectations independent of production serializers, generators and calculations. Favor a small set of strong invariants and end-to-end failures over snapshots of entire responses.

| Area | Required evidence |
| --- | --- |
| Money and exposure | Reconcile each partition, order-invariant constituents, repeated issuer across funds, partial residual, ambiguous alias, negative cash, identical and disjoint funds, declared total mismatch, pending sale, fee and fractional-lot edges. |
| Risk and scenarios | Independent nontrivial covariance/return check, shifted dates, flat series, missing level, point-in-time correction, split neutrality, case comparisons, zero shock, sustained shock counted once, unchanged path fees zero. |
| Evidence | Expired comparative, pending revision, conflicting speaker, missing peer, mismatched issuer, future-only edit, revoked permission, changed composition and foreign workspace. Reopening the old revision cannot select the new one. |
| Lifecycle | Concurrent generation, stale preview, duplicated confirmation, key reuse with altered target, defer then expire, stage suspension, stale engine, correction before and after simulated fill, lost response and restart. Check event counts directly. |
| Outcomes | Every response bucket, revision chain, immature window, matched and mismatched flows, missing statements, partial fill and reversal, equal terminal wealth with different positions, independent component reconciliation. |
| Owner journey | Real API and production UI on desktop and mobile, keyboard-only access, exact deep links after refresh, disabled stale controls, double click, canceled response, narrow tables and denied evidence. |
| Isolation | Settings, local/hosted mode, wrong role, paused writes, fake keys, denied network, outbound counters, private sentinel scan, unchanged studies and notes, no order or notification side effects. |

### Run and record

Use the current locked versions (baseline Python 3.12 via uv, Node 24, pnpm 11.25.0, Make, PostgreSQL 16 as a regular user). Run focused checks continuously. Set up disposable `research_test` and `research_browser_demo` databases before destructive test targets. Never aim test, reset or restore at owner data. Separate demo invocations that seed incompatible workspaces.

```sh
make recommendation-test
make schema
make check
make test
make e2e
make recommendation-local
make analyst-local
make strategy-local
make history-local
make provider-local
```

Regenerate the schema twice and compare bytes. Inspect any intended diff. Include the inherited paper/demo, investigation, attribution, synthetic stream, replay and recovery paths from `.github/workflows/quality.yml`. Confirm both analyst modes retain their prior behavior and the legacy extraction cap. Keep browser installation separate from offline execution. Do not count earlier CI as verification of this phase.

1. Exercise empty migration and upgrade of all populated 011 baselines. Confirm one migration head, unchanged historical records, source identities and objects. Compare pre/post logical contents, identifying exactly which new tables and deliberate paper/command events changed. Test rollback by restoring the untouched pre-upgrade dump and private bundle with the matched old source, never by deleting new owner data.
2. Add `make recommendation-verify` and include Phase 9 in `make verify` and the existing isolated restore path. Handle older schemas and empty workspaces. Run `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make recommendation-verify verify` on populated demos with read-only objects. Compare logical rows, object checksums and counters before/after. Test mismatch, damaged or missing input, wrong workspace and altered result. Verification detects damage without repairing it. Quarantine must retain every referenced object.
3. Configure `RESTORE_SOURCE`, `LOCAL_PORT`, `OBJECTS` and temporary local authentication for the actual demo as required by `infra/restore.sh`. Run `PAPER=off make restore` for both endings. Verify the restored output, not only the database import. Test interruption and a repeat launch. Document pause, recovery, rollback, disk use, runtime, supported sizes and retention.
4. Update `.dockerignore`, Docker inputs and the `011` assertion in `.github/workflows/quality.yml`. Preserve prior staged migration checks. Add offline packaged import, calculation, migration, built-web and verifier coverage. Use available local cached images or a filtered native package check if containers are unavailable. Report what remains unverified. Do not trigger paid CI or deployment.
5. Update README, `docs/ARCHITECTURE.md`, `docs/operations.md` and a concise `docs/recommendations.md` with the walkthrough, formulas, adapter example, permissions, limits and recovery. Distinguish implemented functionality from the roadmap. Retain prior reviews.

### Definition of done

A fresh user can run both local cases without credentials, prove why exposure falls from 28% to about 18%, inspect the rebound trade-off, see the corrected hold, trace a resize and reconcile its limits. A second operator can replay the result with writes disabled. No changed input, model message or external credential can silently authorize an action.

Astra writes `docs/phase-9-status.md` with actual base and scope, decisions and deviations, commands and counts, worked numbers, before/after evidence, failures, workarounds and remaining risks. Sol independently writes `docs/phase-9-review.md` after fixing and retesting findings. Use **pass, partial, fail or unverified** for P9-00 through P9-09, G1–G6, Phase 5–8 compatibility, local paper use, replay/restore, packaging and Phase 10 offline readiness. Identify actual coverage and blockers per verdict. Real investment value and real model quality remain unmeasured. External activation, recommendations on real holdings, brokerage and trading remain held. Neither session should commit, push or deploy.
