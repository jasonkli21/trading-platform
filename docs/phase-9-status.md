# Phase 9 implementation handoff

The [independent Phase 9 review](phase-9-review.md) records the repaired working tree and current gate verdicts. This handoff records the implementation baseline.

**Scope** · Local, fictional October Practice only. Both portfolio analysis and paper review are implemented. The owner can compare a reduction, record one response, reopen it, or follow the independent correction and outcomes walkthroughs. See the [steps and formulas](recommendations.md), [API](ARCHITECTURE.md) and [recovery instructions](operations.md#local-recommendations).

**Base** · main at `8b40ec72bc79d1acd1b6a795988257695f4e96c6`, matching the handoff. No tracked edits at entry. The supplied plan and prompt were untracked and remain untouched. No other baseline failure identified. No commit, push, deployment or change to locks, hashed paper, review, history or strategy sources.

## Findings by gate

| Gate | Verdict | Evidence and boundary |
| --- | --- | --- |
| P9-00 | pass | Traced confirmed fictional draft → holding → proposal → journal → forward run → activity. Preserved three populated 011 baselines and verified rollback below. |
| P9-01 | pass | Re-read exact snapshot, trial, dataset object, metadata and card. Pin owner, versions, policy inputs, dated composition and referenced evidence. Only two local pi/1 examples pass the independent change preview. Invalid, stale, ambiguous and late inputs covered. Normal imports are ineligible. |
| P9-02 | pass | Decimal partitions, pending commitments, cash restrictions, issuer and domicile contributions, concentration and overlap. Explicit partial residual suppresses unsupported ranking and shock. The overlay cannot authorize a look-through policy. |
| P9-03 | pass | 61 aligned closes for 60 returns. Independent mixed-return, ±1 correlation, flat, 59-return, missing, split and ex/payment checks. The 100 → 120 → 90 → 108 path loses 25% from its peak. Statistical checks use decimal tolerances down to 1e-20. Flat WORLD and CASHX limit inference. |
| P9-04 | pass | Paper allocator and lot rounding, unchanged, edited, resized and recommended cases, funded and ideal shocks. +200 bp costs $25 once on ideal $5,000 bills across three checkpoints. No carry assumed. |
| P9-05 | pass | Reopen exact publications and predecessor. 97 against mean 100 selects 10%, 107 against 101 restores 20% and hold. The rule has one eligible month and 208 returns against 12 and 252 required. The retrospective weekly note cannot qualify it. The four-control historical study stays in a separate database. |
| P9-06 | pass | Journal validation, key reuse, duplicate requests, pause, suspension, changed versions, expiry and correction covered. Comparison reads only. Confirmation rechecks the selected options and dependencies under the existing lock. One command receipt and journal decision, no fill. |
| P9-07 | partial | Response totals distinguish follow, resize, skip, silence and defer-only expiry. Delays overlap terminal groups. Revision history and one- and 21-session denominators retained. Only the resize has matched statement evidence. Other groups lack matched performance. Frozen comparison is limited to two closes with no flows or actions. No separate selection and sizing estimate without paired alternatives. |
| P9-08 | partial | Production UI, typed routes and generated schema, desktop and 390 × 844 Chrome, keyboard confirmation, mobile overflow, correction, reopening and interrupted response. No screen-reader run or exhaustive denied-state browser matrix. |
| P9-09 | partial | Native package, empty and populated migration, local demos, replay, rollback and two restores exercised. Container build and remote workflow unverified. Browser details below. |

## Reconciliations

At $50,000 NAV, WORLD contributes $4,000 and CHIPS $10,000 to semiconductors. Meridian is $3,200 + $4,000, Atlas $800 + $2,000. Shared dollars total $10,000. Minimum fund weights add to 10%. US domicile is $31,500. Removing one 5% CHIPS name leaves $500 unknown. Restoring it completes coverage.

| Direct CHIPS | Ideal sector dollars | −30% sector | +20% sector |
| --- | ---: | ---: | ---: |
| 20% unchanged | 14,000 | −4,200 | 2,800 |
| 12% resize | 10,000 | −3,000 | 2,000 |
| 10% rule | 9,000 | −2,700 | 1,800 |

The 10% plan sells 50 shares and buys 49.950024 CASHX. Fees $4.9975012 leave cash $0.0000988 and NAV $49,995.0024988. Funded loss $2,704.9975012 and gain $1,795.0024988 include those fees. Unchanged incurs zero cost.

The amendment changes Meridian growth from −10% to +2%. One of two comparable peers declined among three eligible. The linked weekly issue scores zero correct of one resolved prediction. One remains pending. The shipment dispute survives. The later note was excluded from the original rationale.

The separate catch-up estimates 40 shares and re-sizes the simulated sale to 39.020408. Only a 40-share sale at $98 with no fee is observed. $40,000 WORLD + $5,880 CHIPS + $3,920 cash = $49,800. No observed bill purchase. Against frozen holdings, strategy +44.6084528295, timing −49.5859640065, discretion +0.995502235 and execution +3.982008942 sum to zero dollars despite different positions. Against fixed 20% and 15% the totals are +0.8872330135 and −21.9001859195. A $97 revision breaks controls and suppresses attribution. Rematching at $98 restores it. Seven book revisions remain inspectable. The longer window is censored. Versioned bridge checksums derive from the original books without a second ledger.

## Verification record

Python 3.12, standalone Node 24.24.0, pnpm 11.25.0 and PostgreSQL 16.15. Private loopback clusters with fresh authentication, separate objects and disposable research_test and research_browser_demo only. Set TEST_DATABASE_URL, BROWSER_DATABASE_URL and BROWSER_OBJECTS as described in operations before running reset targets. Used locked offline caches, the local network guard and a loopback-only OS sandbox for verification.

```sh
make setup
make recommendation-test
make schema
cp apps/web/src/schema.ts "$bundle/first.ts"
make schema
cmp "$bundle/first.ts" apps/web/src/schema.ts
make check
make test
CHROME=1 make e2e
make recommendation-local
make analyst-local
make strategy-local
make history-local
make provider-local
make recommendation-serve
# Stop with Ctrl-C before the independent run
make recommendation-serve SCENARIO=outcomes
```

- Focused 19 passed. Full backend 337 passed in 152.60 seconds with one inherited Starlette TestClient deprecation warning. Schema generation byte-identical. Ruff, mypy, ESLint, TypeScript and Vite passed.
- Final `CHROME=1 make e2e` passed all 40 tests in 6.5 minutes on a fresh cluster, 20 desktop and 20 mobile. An earlier Chrome run collected 38 tests before the last spec change. 37 passed in 9.2 minutes, including all 32 inherited cases. One desktop keyboard journey timed out waiting for the reason field. An isolated run reproduced this on mobile. After waiting for the unique Decisions control and asserting button focus, the final isolated suite passed 8/8 in 1.5 minutes including both lost-response cases. Ran `pnpm exec playwright test recommendations.spec.ts` from apps/web with a private clone of the Playwright config on port 8064, one worker and a fresh cluster.
- All five local targets passed. Interactive checks reached the open card, advanced the same workspace to hold and opened the separate matched ending. Ctrl-C stopped both services. Launchers retain private bundles, about 53–81 MiB per cluster here. Allow several minutes and 0.5 GB per set. Keep matching source, database and objects together.
- Sample proposal IDs from the isolated run were `9c4f8030-83ba-4e99-b7ef-fcaa2b7a8403` → `cefadf54-33a2-46e3-a20f-50759c14bbd5` for correction, `a0a4accc-b008-4deb-a45d-2d3cd8220200` for silence and `bd0cd0a8-4e6d-47ff-a4e8-971e1726807e` for outcomes. IDs change per run.
- Repeated the inherited staged upgrade with `alembic upgrade 003`, `python -m app.cli seed quiet`, `alembic upgrade 004`, `python -m app.cli paper-demo` and `python -m app.cli paper-verify` from the locked API environment. Also exercised these chains on disposable fixtures with the appropriate migration, local authentication and restore source.

```sh
make demo && make demo && make tick && make replay
make paper-demo && make paper-demo STEP=correct && make paper-demo STEP=close
make paper-verify && make restore
# Separate fresh weekly workspace
make investigation-demo analyst-demo && make investigation-demo STEP=catchup
make stream-demo STEP=capture && make stream-demo STEP=correction
make stream-verify investigation-verify verify restore
```

The latter replay covered five paper runs, 62 review streams and 11 stream receipts. Both analyst fixture modes and legacy extraction limits remain covered by inherited checks.

## Upgrade, replay and recovery

Used `git archive HEAD` for the matched old source, `pg_dump -Fc` and private object copies. Compared sorted data-only dumps excluding alembic_version, recommendation and dump control lines, plus object inventories. Restored untouched dumps with the old source, verified and repeated upgrade to sole head 012. Pre/post logical SHA-1 values agreed.

| Populated 011 source | Digest | Replayed controls |
| --- | --- | --- |
| weekly_demo | dd3fdb8f214a4e19701405500a4cb32440414246 | 11 objects, 3 paper runs, 32 streams, 2 notes |
| review_demo | 0cc7811821cbd02319f0f0256fe3e25a965870ef | 11 objects, 5 paper runs, 62 streams, 2 notes |
| history_demo | a0d3040079fb099898e8b6f197212d5a40f03146 | 1 paper run, 2 snapshots, 4 studies, 1 note |

Only schema metadata and the empty recommendation table and indexes change on upgrade. Generating adds immutable publications. Explicit responses use existing clock, command and decision records. The separate fixture advances paper and activity through the existing workflows. No old receipt is rewritten.

The launcher set RESTORE_SOURCE=weekly_demo, LOCAL_PORT, OBJECTS and temporary authentication. With objects read-only, `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make recommendation-verify verify` left sorted logical rows and object hashes unchanged for correction, expiry and outcomes. `PAPER=off make restore` reverified correction (two explanations, four runs) and outcomes (one explanation, five runs) on isolated copies. Retain damaged copies and stop writes on mismatch. Recover to a fresh database with matching objects and code. Never downgrade a populated owner database in place.

## Compatibility and limits

| Area | Verdict | Basis |
| --- | --- | --- |
| G1 evidence | partial | Synthetic amendment, recovery, disagreement and revoked access. Live provider check held. |
| G2 delivery | partial | Inherited brief replay and partial reports. No external delivery exercised. |
| G3 decision | pass | Local monthly action, resize, correction, stale rejection, pause and expiry. |
| G4 research validity | pass | Offline rule and control replay, action adjustments and separate sealed study. |
| G5 investigation and attribution | partial | Budgeted fixtures, delayed path, disagreement and matched correction. No observed skipped comparison. |
| G6 streaming | pass | Synthetic stream suite, correction, receipts and restored replay only. |
| Phase 5 | pass | Offline provider demo and existing protocol tests. |
| Phase 6 | pass | History snapshots and replay. |
| Phase 7 | pass | Separate studies, blocked decision, no selected winner and sealed test. |
| Phase 8 | pass | Local deterministic and recorded fixtures only. Existing review restrictions remain. |
| Local paper use | pass | Allowlisted October Practice, synthetic USD only. |
| Replay and restore | pass | Matched local sources and objects as above. |
| Packaging | partial | Docker unavailable. Native filtered copy checked API imports, built assets, old empty verification, migration, $14,000 calculation and read-only replay. Dockerfile and CI updated. Image and remote CI unverified. |
| Phase 10 offline readiness | partial | Suitable for independent offline review. Resolve remaining coverage and packaging checks before relying on broader cases. |

**Corrections during verification** · Fixed an absent trial result serialized as an empty object, preserved absence on replay, tightened unsettled cash handling for non-netted legs, and froze invalid previews. Corrected a test SQL parameter and synchronized keyboard input with Decisions after hash navigation. A disallowed demo database name was replaced with the existing allowed fixture name. Used standalone Node after a bundled runtime failed Rollup signature loading. The Python network hook conflicted with an inherited socket test, so the full suite ran under the OS network restriction without that hook. Chrome was available locally in place of the missing Playwright Chromium build.

**Isolation** · $0 incremental spend. Weekly provider, reservation, analyst attempt, external and charge counters were zero before and after Phase 9. The independent history setup had 12 simulated provider attempts and the provider fixture 19. These were inherited fixture activity. No incremental dispatch, reservation, mail, broker, model, credential or owner-data path was enabled. Real investment value and real model quality remain unmeasured. External activation, real holdings, brokerage, execution and strategy promotion stay held.
