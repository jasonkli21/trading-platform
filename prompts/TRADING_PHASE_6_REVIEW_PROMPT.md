# Astra High · Independent Phase 6 review and hardening

Use a fresh session in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Independently assess the historical research implementation, reproduce important failures, fix them in scope and verify the hardened result. You own the review method. Challenge assumptions in the plan and pursue risks beyond the suggestions below.

**Central question.** Could a researcher get a plausible, perfectly reproducible backtest that depends on a company, price, corporate action, financial result or economic release they could not have known at the time?

## Form an independent view

Read applicable instructions and inspect HEAD, git history, staged and unstaged changes, migrations, relevant untracked files and CI. The Phase 5 reference is 9674e1d5d597ac0f820c617e6816b2a5cc50e73f. Identify the actual comparison base and include the entire implementation even if spread across commits or the working tree. Preserve unrelated changes.

Start with the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [Phase 5 review](../docs/phase-5-review.md), running product and actual data flow. Before reading the [plan](../docs/TRADING_PHASE_6_IMPLEMENTATION.md) or implementation status, record your highest-risk hypotheses and at least one independent experiment. Then compare the design and claimed results in `docs/phase-6-status.md` against what you observe.

## Suggested probes

- **Time travel.** Pick two cutoffs, insert an amendment, delay commit confirmation and change the prior comparative. Compare the panel with separate queries at each date. Try a late withdrawal, a correction restoring an earlier value and a macro series backfilled months later. Look for future knowledge in quality flags, membership, ratios, dataset labels and hidden joins.
- **Survivorship.** Remove a losing constituent, reuse its ticker and announce an index change before it takes effect. Rebuild the old sample. Can a missing terminal payout or a new symbol mapping quietly improve performance? Can two allegedly independent benchmarks share the same incomplete universe?
- **Financial truth.** Derive expected values without production helpers. Try a split between dividend entitlement and payment, an adjusted price plus an explicit action, a negative earnings denominator, incompatible year-to-date periods, a 53-week year and misplaced units. Look for double counts that cancel in the final result. Check the bridge to M2 and the meaning of its eligibility dates.
- **Incomplete data.** Remove a whole valid session, deny a later page, change an old price outside the overlap, race two workers or crash after writing an object. Inspect cursor advancement and every affected rolling window. Compare incremental repair with a clean rebuild. Can read-only verification succeed after an input disappears?
- **Independence and cost.** Compare retained evidence with the source fixture instead of trusting two calculators reading the same projection. Try an expired right, missing permission, full cache and unexpected fake credentials. Check outbound attempts and actual database writes during replay. Ensure that history work cannot invalidate Phase 5's sealed demo or activate a provider.
- **Usability and operations.** Try a cold start, a populated 008 upgrade, pinned historical replay, restore and the packaged runtime. Review mobile readability, time labels, source links, incomplete states, stale confirmations, memory, disk use and whether the Phase 7 reader is usable without private knowledge of the implementation.

These are starting points. Reprioritize them based on discoveries. Look for clearer designs and important missing capabilities as well as correctness defects.

## Correct, verify and report

Use synthetic data, isolated disposable databases and local peers only. Do not contact real services, use personal files or credentials, incur charges, send notifications, trade, deploy, commit or push unless separately instructed. Preserve all external holds. Record unavailable external evidence separately from engineering defects.

Capture before/after evidence for material findings. Add regression tests, correct underlying causes, rerun focused and broad checks and inspect the final diff. Finish independent fixes if something genuinely requires an irreversible decision. Avoid unrelated rewrites. A clean finding is acceptable if supported by meaningful independent checks.

Write `docs/phase-6-review.md` with reviewed scope, methods, original experiments, severity-ranked findings, locations, impact, fixes, before/after results, test counts, remaining limitations and evidence still needed. Correct misleading current documentation without rewriting previous reviews. Report P6-00 through P6-08, inherited G1–G6 regressions, historical validity by mode, package and restore, local use, Phase 7 readiness and external activation separately. End with the single greatest risk to trusting future research and the evidence that would resolve it.
