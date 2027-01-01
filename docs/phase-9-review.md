# Phase 9 independent review

## Scope and release decision

Phase 9 is suitable for restricted offline development and local fictional paper review of October Practice. It answers the exposure question, records one authoritative response and shows the corrected and matched-sale endings. Broader holdings analysis, multi-opportunity attribution and deployment are outside the verified release. Investment value and real model quality remain unmeasured. External recommendations, real holdings, broker access, external delivery, deployment and trading remain held.

Reviewed `8b40ec72bc79d1acd1b6a795988257695f4e96c6..c7b997453a8faaaca9818432e0236be22929110b` on `main`, plus the repair working diff. The range contains one implementation commit and no intervening owner commit. The index and tracked working tree were clean at entry. The untracked review prompt was supplied by the owner and preserved. No repository instruction file applied. HEAD stayed at `c7b9974`. The repairs leave migration 012, both dependency locks and the signed Phase 2–8 engine sources intact.

Checked the [PRD](PRD.md), [architecture](ARCHITECTURE.md), [operations](operations.md), [implementation plan](TRADING_PHASE_9_IMPLEMENTATION.md), [implementation handoff](phase-9-status.md), and [paper](phase-2-review.md), [investigation](phase-3-review.md), [strategy](phase-7-review.md) and [analyst](phase-8-review.md) reviews. Traced the existing holdings, proposal, decision, forward run, activity book and evidence identities. Prior test reports were leads. All counts below describe this review unless noted.

## Expectations recorded before reading the implementation examples

- A CHIPS-only price decline affects the direct sleeve. A sector decline affects each sleeve in proportion to its underlying exposure. A persistent level shift is charged once.
- A correction opens a distinct revision. A correction known before the proposed simulated fill cancels stale work. A correction after a fill preserves the posted event and the decision that produced it.
- Equal terminal wealth can conceal offsetting cash and unit discrepancies. It can also conceal a missing fee offset by a pricing error or a wrongly timed flow that washes out at the final mark.

## Findings and repairs

| Impact | Finding and owner consequence | Repair and evidence |
| --- | --- | --- |
| High | A partial composition could withhold the unchanged sector shock while displaying a zero difference from unchanged for a scenario that removed the unknown sleeve. That could make a material reduction look irrelevant. | Comparisons now require an available unchanged baseline for the matching shock and basis. A complete exit still shows its own known sector loss of $1,200. The relative comparison says unavailable. The regression failed on the original code when it returned zero. Partial dollar totals and overlap are labeled in the UI. [Scenario arithmetic](../services/api/app/recommendations/analytics.py), [portfolio view](../apps/web/src/recommendations.tsx) |
| High | The cohort queried every trial named Practice, including opportunities that had never been published by Phase 9. The route exposed their identifiers and mixed their responses into the recommendation denominator. | Scope the cohort to published recommendation opportunities by trial and session, retain later proposal revisions within that scope and respect the paper cutoff. The original route returned the seeded paper card before publication. The repaired route returns an empty cohort, then exactly one opportunity after publication. [Cohort](../services/api/app/recommendations/outcomes.py) |
| High | When a retained analyst checksum was damaged, reopening the card failed before the owner could inspect the independent exposure and journal. The rule does not consume the analyst note. | Replay the quantitative pins against the published checksum and validate present-day evidence separately against its retained checksum. Hide damaged or restricted context and its score. Deny confirmation and fail explicit integrity verification while leaving intact arithmetic available. The original returned a conflict for the entire explanation. [Replay and bindings](../services/api/app/recommendations/service.py), [score endpoint](../services/api/app/recommendations/routes.py) |
| Medium | One simulated microsecond before expiry, comparison issued a review token even though confirmation advanced the clock to expiry and rejected it. | Preview checks whether the next command timestamp fits before the deadline. The final tick exposes no token, and the write rechecks under the same serialization boundary. The original issued a token at that tick. [Review command](../services/api/app/recommendations/service.py) |
| Medium | The outcome reader used the latest Practice book regardless of the paper cutoff and identified a matching horizon by end date alone. The frozen comparison was limited to two closes with no actions or flows. | Restrict books to confirmed review visibility and completed market closes. Use the current revision per statement interval and require the exact proposal, start and end. Reuse the verified ledger's no-trade posting path to carry opening units, actions and flows on the same bars. Historical unmatched and broken revisions remain visible. [Outcome valuation](../services/api/app/recommendations/outcomes.py) |
| Medium | A documented fresh owner could record a resize in the open workspace, but demonstrating the matched sale required the separate scripted workspace or manual command wiring. | The printed advance script now provides `match`. It verifies a recorded 12% choice before catch-up and uses the existing simulator and matching commands. The scripted outcomes preset remains available for an independent run. [Launcher](../infra/recommendations.sh), [owner walkthrough](recommendations.md) |
| Medium | Replay selected the latest trial result at the original cutoff again, so another same-cutoff result could destabilize the old explanation. Source hashing also needed to preserve existing 012 publications through these repairs. | Replay uses the exact retained trial result ID. The matching original 012 engine has a specific compatibility path and still verifies recomputed quantitative inputs and the original checksum. Generated incomplete and complete publications with archived `c7b9974`, replayed them with the repaired reader, appended a repaired publication, and verified a matched restore with all three checksums. [Publication and replay](../services/api/app/recommendations/service.py) |
| Medium | A superseded card still led with the same instruction as the open card. The holdings and estimated costs were historical while the prominent heading appeared current. | The heading identifies the original plan when review is unavailable. A comparison that has no valid analysis still shows its revision links and response history. Deep-link and reload tests cover the superseded view. [Decision page](../apps/web/src/recommendations.tsx), [browser journey](../apps/web/e2e/recommendations.spec.ts) |
| Low | CLI cost counters included assumed zeros and omitted delivery and paper sandbox activity. | Phase 9 CLI checks actual row counts for provider attempts, reservations, analyst attempts, delivery and sandbox events around each successful fixture command. Reports identify the retained fixture activity separately. [CLI counters](../services/api/app/recommendations/cli.py) |

## Independent control calculations

Used raw composition rows from the original publications and a standalone decimal calculation. Used hand-built returns and repriced lots from the raw opening and closing marks. No recommendation calculation, scoring, serialization or fixture-output helper served as the expected result.

- **Exposure.** WORLD's $40,000 multiplies into $3,200 Meridian, $800 Atlas and $36,000 other equity. CHIPS contributes $4,000 Meridian, $2,000 Atlas and $4,000 other semiconductor issuers. Full sector and domicile checks are $14,000 semiconductors, $36,000 other equities, $31,500 US and $18,500 Canadian. Equity and both partitions reconcile independently to $50,000. Identified shared issuer dollars are $10,000. Minimum fund weights give 8% + 2% = 10% overlap. The missing 5% CHIPS row shifts $500 into unknown and withholds exact rank and the unchanged sector shock. Renaming one of two equal underlying identities changes overlap from 1 to 0. A duplicate per-fund issuer row is rejected. Reversing row order preserves the outputs.
- **Risk.** For 58 zero returns and two pairs of WORLD/CHIPS returns (+10%, −5%) and (−10%, +20%), the 80/20 mix returns +7%, then −4%. The sample variance is `(0.0065 − 0.03² / 60) / 59`. Multiplying by 252 and taking the square root gives 16.6429096218% annualized volatility. Compounding gives +2.72% with 4% drawdown, and the stock legs have correlation −0.8613012032 using centered cross-products. A flat leg leaves correlation undefined. A missing middle close invalidates the common window. The independent 100 → 120 → 90 → 108 control has drawdown 25%. A 2:1 split on $100 → $50 has zero return. A $1 dividend on $50 → $49 contributes on the ex-date and adds no return on subsequent payment.
- **Scenarios.** The unchanged, 12% resize and 10% rule have ideal semiconductor dollars $14,000, $10,000 and $9,000. A broad −30% sector shift changes NAV by −$4,200, −$3,000 and −$2,700. A CHIPS-only −30% costs −$3,000, −$1,800 and −$1,500. A sector +20% adds $2,800, $2,000 and $1,800 before fees. An ideal $5,000 bill sleeve × −0.25 × 0.02 loses $25 once and remains $25 lower at all three checkpoints.

| Funded case | CHIPS shares sold | Sale fee | Net sale | CASHX shares | Buy fee | Dust | Ending NAV |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 0 | $0 | $0 | 0 | $0 | $0 | $50,000 |
| 12% | 40 | $2 | $3,998 | 39.960019 | $1.99800095 | $0.00009905 | $49,996.00199905 |
| 10% | 50 | $2.50 | $4,997.50 | 49.950024 | $2.4975012 | $0.0000988 | $49,995.0024988 |

The 10% funded sector decline is −$2,704.9975012 and the rebound is +$1,795.0024988 from initial NAV. Strict settlement with no netting leaves $4,997.50 unsettled and buys no bills. The legacy snapshot validator accepts a one-cent difference and rejects a 1.1-cent difference. The Phase 9 sample adapter requires exact reconciliation and exact allowlisted content. The legacy reserved Practice prefix rejects normal imports even with identical holdings. An explicit fictional flag in an import, mixed currency, duplicate instruments and another HTTP Host were rejected.

In a separate perturbation, changing only future closes and total-return levels left every eligible October return unchanged. Removing one middle level removed two adjacent return pairs. Renaming only Meridian's CHIPS identity kept sector dollars at $14,000 and reduced overlap to 2% and shared holdings to $2,800. Splitting Meridian's WORLD allocation into two rows with the same total was rejected.

October's original ten levels sum to 1,000 and the 97 close selects 10%. Replacing 97 with 107 gives mean 101 and selects the already-held 20%. The trial has one eligible month and 208 returns against 12 and 252 required. The study companion stays separate with four controls and the 2025 test sealed. The weekly research history retains $90m and $102m versus $100m, or −10% and +2%, plus the pending-amendment state, an incomplete peer set and the supplier/customer conflict. The note is later context, and revoked display rights hide its score and display. The linked issue scored zero correct of one resolved claim, with a second unresolved. Those counts do not qualify the policy.

### Attribution control

Repriced the model and fixed allocations at the $99 next open, and the delayed and selected allocations at the $98 close. The 12% sizing estimate sells 40 shares at the original $100 mark. Repricing at the close sells 39.020408 CHIPS, sells 1.6 WORLD and buys 39.800179 CASHX in simulation. Those three fees total $3.982008942. The independently matched statement sells 40 CHIPS at $98 with zero fee and no bill purchase, leaving $3,920 cash and 400 WORLD plus 60 CHIPS. Both this and frozen holdings close at $49,800. Frozen holds 100 CHIPS and no cash. A $97 price revision removes $40 in cash and breaks the statement control until rematched at $98.

| Path | Closing USD |
| --- | ---: |
| Fixed 20% | 49,799.1127669865 |
| Fixed 15% | 49,821.9001859195 |
| Model | 49,844.6084528295 |
| Delayed | 49,795.0224888230 |
| Selected | 49,796.0179910580 |
| Observed and frozen, separately | 49,800 |

Versus frozen, the four components are +$44.6084528295 strategy, −$49.5859640065 timing, +$0.995502235 owner, and +$3.982008942 execution. They sum to zero. Versus fixed 20% or 15%, the strategy components are +$45.4956858430 and +$22.7082669100, with the other three components unchanged. The net differences are +$0.8872330135 and −$21.9001859195. One matched session, the unmatched price-correction revision and the censored 21-session horizon are distinct results.

## Verification record

Python 3.12, native PostgreSQL 16.15, Node 24.24.0, pnpm 11.25.0 and local Google Chrome. Used fresh SCRAM-authenticated loopback clusters, isolated object directories, synthetic fixtures and an OS network sandbox. A numeric external TCP probe failed with permission denied. Chrome additionally needed local Unix socket permissions for its temporary profile. No external IP egress was added. Used existing locked dependencies and browser. The initial browser invocation stopped 40 cases at profile launch. The subsequent run used the local socket exception.

| Command or drill | Evidence |
| --- | --- |
| `make recommendation-test` before changes | Original 19 passed. The targeted `pytest -q tests/test_recommendations.py -k "invent_unchanged or unpublished or last_clock or damaged_note"` reproduced four failures on original code. |
| `make recommendation-test` after repairs | 25 passed, with one inherited Starlette TestClient deprecation warning. Includes independent 12% and 13% competing keys after composition replacement, one decision and no execution, original same-key retry, changed-body conflict, pause, stale stage and exact expiry. |
| `make test` | 343 passed in 207.22 seconds with the same inherited warning. Includes inherited partial-fill reversal, split-neutral attribution, statement gaps, pending-sale funding and stale-holdings checks. |
| `make schema` twice and `cmp`; `make check` | Identical schema output. Ruff lint and format, mypy, ESLint, TypeScript and production Vite build passed. |
| `CHROME=1 make e2e` | 40 passed in 8.5 minutes, 20 desktop and 20 at 390 × 844. Includes 32 inherited journeys. |
| `CHROME=1 pnpm --dir apps/web exec playwright test recommendations.spec.ts` after the final UI changes | All eight Phase 9 journeys passed in 1.2 minutes. Reviewed both first-screen captures. Target, evidence warning, fee, deadline and contrary rebound were visible in both layouts. The response form is farther down the page. Keyboard focus, narrow page width, stale preview, exact older revision, unknown ID, lost response and absent persisted browser-storage marker were exercised. |
| `make recommendation-local` | Corrected, silent expiry and matched endings, then the separate history companion. Corrected and matched backups restored. Read-only inventories were identical on each ending. |
| `make recommendation-serve` on fresh runs and the printed `advance correct` and `advance match` | The first owner route rejected stale confirmation and retained the 97 revision. The second recorded an explicit 12% resize and matched seven book revisions in the same workspace. The private reason remained attached to its journal. |
| `make recommendation-serve SCENARIO=outcomes` | Opened the independent preset and returned the same matched $49,800 with seven statement revisions. All three served runs shut down on interrupt. |
| `make analyst-local`, `make strategy-local`, `make history-local`, `make provider-local` | Separate workspace runners for inherited local compatibility. The recorded analyst path uses simulated extraction receipts and shared limits. |
| `alembic upgrade 003`, `python -m app.cli seed quiet`, `alembic upgrade 004`, `python -m app.cli paper-demo`, `python -m app.cli paper-verify`; then `make demo` twice, `make tick replay`, open/correct/close paper demo, `make paper-verify verify restore` | Fresh inherited staged upgrade and replay passed. Corresponding separate weekly catch-up and stream capture/correction replayed under the 011/012 drill. |
| Native allowlist copy, `python -m app.cli verify`, `python -m app.cli quarantine offline`, damaged-object `python -m app.recommendations.cli verify` | Packaged imports, sole head 012, built assets, $14,000 control and replay passed. Quarantine moved one old orphan and retained the old referenced dataset. Verification refused a changed byte in that dataset. Docker, Podman and Colima were unavailable. |

Two fresh trial drills used real review, dataset and forward-run commands. An early correction retained exactly one decision and zero discretionary fills. A revision published after close retained the original decision and all three posted discretionary fills byte-for-byte. A hand-built mixed response cohort tested the production grouping and horizon reader independently of the fixture's one available observed window. Ten revision rows represented nine opportunities. The one-session view had seven eligible responses, one matching statement, five missing and one censored. The 21-session view censored all seven. Two deferrals overlapped terminal groups. The older superseded revision and its invalidation stayed visible. A book with the right end date and wrong start was excluded.

### Upgrade and restore

Created each populated 011 database under a matched `git archive 8b40ec7` checkout. Ran `pg_dump --no-owner --no-privileges -Fc`, applied `alembic upgrade 012`, and compared sorted data-only dumps with the migration stamp and Phase 9 table and sequence excluded. For each source, ran read-only verification with the repaired code, restored its untouched archive to an unused database using `pg_restore --exit-on-error --no-owner --no-privileges`, verified with the archived source and reapplied 012. Compared application rows and relative-path object hash inventories. All three reached sole head 012 with zero recommendation rows before explicit publication. Corresponding pre- and post-upgrade logical hashes matched.

| Source | Retained controls | SHA-256 of sorted prior rows |
| --- | --- | --- |
| Open weekly | 3 paper runs, 32 review streams, 2 analyst notes | `424689843627a92ef261a41797572e77f9aec5118e01385325b723fcc0b703e6` |
| Catch-up and streaming | 5 paper runs, 62 review streams, 11 stream receipts | `b0bf4db013c586aa99bd778e33be9067a474d4e1563e92025529f0357cf2d465` |
| Historical research | 1 paper run, 2 frozen snapshots, 4 studies, 1 analyst note | `0b78087b81617fc945d6050e888183e22aea504049226ce966c4e35685cc8f44` |

`PAPER=off PGOPTIONS='-c default_transaction_read_only=on' make recommendation-verify verify` and read-only objects left logical rows and objects unchanged for the launcher endings. Matched rollback means restoring the pre-upgrade archive with its matching source and files. Restore 012 with the recorded source or the verified compatible reader. An in-place downgrade is unsupported.

### Cost and privacy

$0 incremental service spend. The Phase 9 fixture commands saw zero provider attempts, reservations, analyst attempts or deliveries, with nine inherited sandbox records unchanged. Historical setup separately recorded 12 scripted loopback provider attempts and the provider runner recorded 19 scripted attempts. The recorded-analyst fixtures exercised simulated legacy behavior on a separate database. Verified same-origin headers and no-store responses, that a unique journal reason remained local to the authorized receipt, and that no command emitted a real execution. The final diff, untracked inventory, built assets and verification logs contained no private reason or dummy-credential sentinels. Keep credentials, raw objects, database dumps and browser traces in private fixture directories.

## Gate verdicts

| Gate | Verdict | Direct evidence and boundary |
| --- | --- | --- |
| P9-00 | Pass locally | Direct implementation base, unchanged prior engines and locks, three populated 011 comparisons, isolated execution and no incremental dispatch. |
| P9-01 | Partial | Exact synthetic October input, confirmed timestamps and import safeguards hold. The optional adapter is hard-allowlisted to two samples. Arbitrary issuer mapping, external snapshot sources and entitlement matrices are unverified. |
| P9-02 | Pass for the fixture | Separate NAV partitions, issuer contributions and overlap, pending-sale funding exclusion, and named uncertainty around the missing constituent. |
| P9-03 | Pass for the fixture | Shared 60-return XNYS basis, sample volatility, corrected series, missing session, flat/inverted tests and split/ex-date controls. October's broad and bill legs are flat. The dataset supports calibration arithmetic only. |
| P9-04 | Pass for the fixture | Independently funded edits, dust, two fee legs, distinct fund/sector shocks, unchanged references, one-time duration shift and read-only comparisons. |
| P9-05 | Partial | Paper rule remains sole authority. Both signal revisions and retrospective evidence stay inspectable, with revoked rights and checksum damage fenced. No arbitrary evidence-mapping workflow. |
| P9-06 | Pass locally | Separate-connection race, same-key receipt, changed body, lost response, composition/stage changes, exact cutoff, correction and pause through the existing journal. |
| P9-07 | Partial | Published opportunity counts and statement windows reconcile. Only a single observed resize session exists. No matched observational skip, follow or defer cohort can support comparative performance or estimate selection separately from sizing. |
| P9-08 | Pass for the fictional walkthroughs | Production build and generated schema, recorded resize, stale correction, exact links, receipt reopen and observation on desktop and narrow browser layouts. Assistive technology and broader workspace states are unverified. |
| P9-09 | Partial | Populated upgrade and rollback, restore, read-only replay, native packaging and integrity drills passed. Linux image and remote CI remain unverified. |
| G1 · Evidence | Partial | Original, amended, pending and conflicting synthetic evidence. Authorized real provider proof remains held. |
| G2 · Delivery | Pass locally | Inherited brief, partial report, deduplication and captured delivery on fixtures. External mail remains held. |
| G3 · Decision | Pass locally | Scoped fictional monthly action, eligible resize, expiry and stale rejection. A decision writes no live or observed fill. |
| G4 · Research validity | Pass locally | Replay, action-adjusted accounting and isolated sealed controls. Investment value is unmeasured. |
| G5 · Investigation and attribution | Partial | Conflict and budget checks, statement reconciliation and delayed-path comparison. Longitudinal and observed skipped outcomes remain unmeasured. |
| G6 · Streaming | Pass for scripted local feed | Capture, correction and restored replay of 11 retained receipts with inherited recovery and handling tests. |
| Phase 5 compatibility | Pass locally | Offline provider protocols, retained attempt accounting and existing boundary tests. |
| Phase 6 compatibility | Pass locally | Frozen history and object identity unchanged through populated upgrade and rollback. |
| Phase 7 compatibility | Pass locally | Four separate studies, blocked decision and sealed test remain replayable. |
| Phase 8 compatibility | Pass locally | Deterministic and recorded fixtures, shared cap and evidence rights. Real model quality remains unmeasured. |
| Local paper use | Pass for October Practice | Fictional synthetic holdings and statements only. Both endings use the original journal and activity book. |
| Replay and restore | Pass for the tested archives | Three matched 011 rollbacks and repeat upgrades, original 012 publications, new publications and separate restores. |
| Packaging | Partial | Filtered native substitute passed. Final Linux image and remote workflow remain unverified. |
| Phase 10 offline readiness | Pass for restricted development | Consume versioned offline outputs and existing coverage limits. Broader release still needs evidence for general eligibility, independently matched outcomes and the actual runtime image. |

The largest remaining uncertainty is whether a broader collection of eligible and contrary evidence and matched statements would support the same conclusions. Phase 9 can reproduce one narrow synthetic opportunity and reconcile one observed fixture window. That does not measure how often the policy helps an owner.
