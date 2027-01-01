# Sol Medium · Independently review and harden Trading Research Phase 9

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform) after Astra Medium completes 9A and 9B. Review all changes, reproduce defects, make targeted repairs, add regression tests and verify the repaired system. Cover product completeness, numerical correctness, time and rights, cost, recovery, maintainability and the actual owner experience.

## Start independently

Inspect instructions, branch, HEAD, log, staged, unstaged, untracked and committed changes. Compare against [Phase 8 review commit 8b40ec7](https://github.com/jasonkli21/trading-platform/commit/8b40ec72bc79d1acd1b6a795988257695f4e96c6). Identify the true implementation base and any intervening owner work. Preserve unrelated changes and track HEAD throughout.

Read the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [operations](../docs/operations.md), the reviews for Phases 2, 3, 7 and [8](../docs/phase-8-review.md), identity functions and original paper and activity code. Before relying on the implementation's examples, write down the expected result of a fund-only decline versus an underlying sector decline, the expected effects of a corrected signal and two ways equal ending wealth could mask a broken ledger.

Read the [Phase 9 plan](../docs/TRADING_PHASE_9_IMPLEMENTATION.md). Derive controls from raw fixtures using independent decimal arithmetic and small hand-built data. Do not use the implementation's exposure, scoring, scenario, serializer or fixture-output helpers as the oracle. Then read `docs/phase-9-status.md` and map P9-00 through P9-09 to code and direct evidence. Treat prior test reports as leads.

## Try to disprove the owner-facing claims

| Area | Independent checks |
| --- | --- |
| Holdings and eligibility | Try a private import named like Practice, a forged fictional flag, mixed currency, duplicated ID, one-cent boundary, stale snapshot, unsettled proceeds and pending sale. Recheck owner, role, mode and paper pause through HTTP and CLI. No external account or writeback path. |
| Exposure | Rebuild the issuer-by-fund dollar matrix. Check each partition against NAV. Calculate weighted overlap separately from total shared dollars. Change one issuer's identity, split rows, reverse order, use identical funds and omit a constituent. Verify the owner can see every material gap. Do not accept two wrong terms that cancel. |
| Risk | Recalculate one nontrivial return series, volatility, correlation and drawdown. Use flat, inverted and shifted series, exactly one missing session, an ex-date and a split. Perturb future data only. Verify common dates, denominator, units and availability for every mix. |
| Scenarios | Independently calculate the 10% and 12% buys, sale proceeds, fee on each side, lot dust, post-cost NAV, unchanged and rebound cases. Try a new allocation and a new composition. Compare sector-wide and fund-only losses. A level shift held for three months must not be charged three times. Verify preview leaves the clock and records unchanged. |
| Evidence | Reopen original and amended cases, hold an issuer mapping pending, remove one peer, inspect the customer's negated span, revoke display rights after generation and corrupt only a later revision. Try a different study or universe. Require all controls, observed gaps and the sealed test to stay intact. A good-looking note cannot change a target. |
| Review | Use separate connections for competing resizes, same-key retry and changed-body key reuse. Drop the successful response and reload. Change holdings, composition, rule stage or data between preview and confirmation. Test a defer followed by expiry, the exact deadline, and a correction before and after simulated fill. Inspect actual decision and fill counts. |
| Outcomes | Build a fresh small cohort with follow, skip, resize, defer then follow, defer only, silence, supersession and insufficient future data. Reconcile distinct opportunity counts, overlapping delay flags, open items and eligible matched windows. Verify blocked and ignored items cannot disappear. |
| Attribution | Revalue the underlying bars, units, flows and charges for each path independently. Compare fixed controls with frozen holdings. Inspect open versus close repricing. Reconcile the 40-share sale with cash and remaining units before trusting the bridge. Remove a statement, reverse a partial fill and test split neutrality. Check every component even when the residual is zero. |
| Owner journey | Follow the documented steps on desktop and 390 × 844 mobile. Inspect the first screen, stale controls, keyboard focus, accessible labels, dollar/percent units, missing evidence, unknown IDs and a linked old revision after reload. Verify a user can reach both endings without SQL or manual service wiring. |
| Cost and privacy | Deny external egress after setup. Add dummy credentials and unique private sentinels. Compare model reservations, provider attempts, delivery and brokerage state before and after each command, retry and verification. Inspect logs, API, caches, browser state and artifacts. Distinguish inherited fixture setup from new dispatch. |

## Repair and verify

Prioritize false actionable conclusions, hidden exposure, funding errors, stale acceptance, future leakage, privacy or cost exposure, duplicate decisions, misleading attribution and replay failure. Reproduce material findings on the original implementation where feasible. Add a focused failing test and fix the cause. Correct incomplete workflows, misleading language and unnecessary complexity. Preserve historical signatures, actual limits and existing assertions. Avoid unrelated rewrites.

Use isolated PostgreSQL and private fixtures only. Keep **$0 incremental service spend**, no live data, inference, paid fallback, accounts, broker, mail, activation, deployment or real positions. Do not commit or push.

Rerun focused tests and broad checks, repeat schema generation, production build, desktop and mobile journeys, both fresh demos and applicable inherited cases. Compare pre- and post-upgrade populated 011 data, replay with writes disabled, test matched rollback and restore, and check logical tables and object hashes. Exercise tamper detection, quarantine and packaged imports. Distinguish a native packaging substitute from a tested image. Inspect the final diff and untracked files for private artifacts. Name any blocked checks, attempted substitutes and remaining limits.

Write `docs/phase-9-review.md` with the reviewed range, independent calculations, findings ordered by severity with file locations and owner impact, before/after evidence, repairs, exact commands and counts, residual risks and the largest remaining uncertainty. Correct current docs if needed. Give independent verdicts for P9-00 through P9-09, G1–G6, Phase 5–8 compatibility, local paper use, replay and restore, packaging and Phase 10 offline readiness. Keep investment value and model quality unmeasured. External recommendations, real holdings, broker access, deployment and trading remain held.
