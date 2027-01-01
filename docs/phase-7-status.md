# Phase 7 implementation handoff

This handoff records the implementation as submitted. The [independent review](phase-7-review.md) records subsequent fixes, current gate verdicts and fresh evidence. Keep earlier artifacts with their matching source and migration.

## Scope and decision

Started at `d2967f81a8f25a33f20526680d35e8b6a9841c48`, identical to the reviewed base. The only working tree changes were the supplied untracked Phase 7 plan and implementation prompt. Both remain intact. No commit, push, deployment or edit to prior reviews. The linked package job applies to the base only.

Local fictional implementation ready for independent review. The demonstration produces **insufficient evidence**. The fixed rotation study lagged both lower exposure and trend. The registered search selected no window. Distribution remains unverified. Real market evidence, activation, recommendations and operational use remain held. The [read-only consumer example](strategies.md#extending-and-reading) is available for Phase 8 offline work. No inference or external system is enabled.

New scope includes services/api/app/strategies (adapter, registry, engine, protocol, statistics, evaluation, service, routes and CLI), migration 010, strategy tests, the Experiments component, styles and Playwright journey. Integration changes cover app/http.py and app/cli.py, paper.tsx, generated schema.ts, Makefile, infra/history.sh, .dockerignore, quality.yml, README, architecture and operations. See [strategy conventions](strategies.md). Paper, history, core.py, integrations/files.py and both lockfiles remain unchanged. Migration 010 follows 009. No new dependencies. The existing Dockerfile copies app recursively, so only the allowlist needed extending. Restore already invokes general verification. Reset cascades from history_snapshot.

## Gate checklist

| Gate | Local verdict | Evidence |
| --- | --- | --- |
| P7-00 | Pass | Disposable 009 history baseline, 12,926 facts, two snapshots and one M2 run. Zero new reservations during the four studies. Loopback only, $0 incremental services. |
| P7-01 | Pass for the corpus | A 32-query page plus a 33rd across amendment publication. The old pin reproduced while a new query changed. Late NOVA repair, observed absence, future truncation, restricted scope and immutable inputs tested. Phase 6 tests cover BEAM, CELL and VOLT. Unsupported delisted equities cannot enter the registered library. |
| P7-02 | Pass for closed definitions | Strict frozen configurations, three or four instruments, weekly and monthly, issuer and fund controls, normalized two-sleeve overlap, group cap, invalid keys and bounds. Version activity separate from compute state. |
| P7-03 | Pass | M2 parity below, independent small book, gap, missing open, missing held mark and payment, expiry, delay and readiness equality. |
| P7-04 | Pass for local fault simulations | Duplicate confirmation, queue refusal, wrong workspace, abandoned claim with expired lease, disk error, retry, tamper, cancellation after staging, disabled writes and read-only replay. Failure injection used abandoned claims and exceptions, without a physical disk fill or OS kill. |
| P7-05 | Pass | Eligible historical decisions and controlled boundaries for every family. A separate full evaluation of each configuration on the unchanged corpus produced the counts below. |
| P7-06 | Pass for bounded procedure | Three registered windows, four independent folds, no 2025 scoring after failed selection. A separate constant-price vector opened the test after checkpoint. Controlled bootstrap, null, tail, ratio and Holm checks. Statistical sufficiency fails for the demonstration. |
| P7-07 | Pass | Real API desktop and 390 × 844. Stale preview, observed blocks, verify, fork, reload, paired explanation, mark table and rejection. Existing trials remain available. |
| P7-08 | Partial | Local demo, serve, schema, checks, 009 upgrade, rollback, restores, provider upgrade, browser regression and filtered offline imports passed. Docker unavailable. New CI has not run remotely. |

The two milestones share the same simulator. Parity was established first. Library and evaluation code was developed alongside persistence before the first durable replay checkpoint. All three initial example studies replayed read-only. The final demo includes a fourth independent fixed rotation study so the search can remain sealed without hiding diagnostic comparisons.

## Reproduction and regression evidence

The existing locked environments were installed. Used native PostgreSQL 16 on PATH, isolated loopback databases and private directories. Run `make setup` on a fresh checkout. For the disposable workflow use the following from the root.

```sh
make history-local
make provider-local
/usr/bin/time -l make strategy-local
make strategy-serve
```

The interactive runner built and reached Uvicorn on 127.0.0.1:8000. Ctrl-C shut down the API and cluster. The runner initially assumed a selected path existed in every search artifact. Fixed the CLI to handle fold-only evidence and reran successfully. Automated approval review hit a usage limit on an extra HTTP smoke request to the interactive server. That request did not execute. The real loopback API journeys ran independently under Playwright.

The regression cluster used port 56472 with PGHOST=127.0.0.1, PGUSER=postgres, a generated private PGPASSWORD and LOCAL_PORT matching PGPORT. TEST_DATABASE_URL and BROWSER_DATABASE_URL pointed at fresh research_test and research_browser_demo on that port. BROWSER_OBJECTS was a separate private directory. Use equivalent disposable settings only. The browser suite resets its database.

```sh
make strategy-test
make test
make schema
cp apps/web/src/schema.ts /private/tmp/p7schema.ts
make schema
cmp /private/tmp/p7schema.ts apps/web/src/schema.ts
make check
CHROME=1 make e2e
CHROME=1 pnpm --dir apps/web test strategies.spec.ts
git diff --check
```

- 19 focused tests passed in 33.32 s. Final full suite 284 passed in 129.16 s with one upstream Starlette TestClient deprecation warning. Ruff, format, mypy, ESLint, TypeScript and Vite passed. Two generations of the client matched byte for byte.
- Plain `make e2e` could not launch its missing Chromium 1260. Installed Chrome via the repository's CHROME switch passed all 28 journeys in 3.8 minutes. After the last controls and chart changes both expanded strategy journeys passed again in 55.8 s. Inspected the desktop capture and checked horizontal overflow on both viewports.
- Filtered fallback copied only .dockerignore inclusions plus built dist to a fresh private directory. In an empty environment using the installed interpreter, blocked socket connects, imported HTTP and strategy code, ran provider and history selfchecks, checked Holm, the built index and Alembic head 010. This does not prove Docker, Linux, image dependencies or non-root startup.

With MODE=demo, DATABASE_URL, OBJECTS and RESTORE_SOURCE set separately per database, the following drills passed.

```sh
# research_demo
make demo tick replay paper-demo
make paper-demo STEP=correct
make paper-demo STEP=close
make paper-verify restore
# review_demo
make investigation-demo
make investigation-demo STEP=catchup
make stream-demo STEP=capture
make stream-demo STEP=correction
make stream-verify investigation-verify verify restore
# provider_demo
(cd services/api && .venv/bin/alembic upgrade 008)
make provider-demo
PGOPTIONS="-c default_transaction_read_only=on" make -s provider-verify > "$bundle/008"
(cd services/api && .venv/bin/alembic upgrade 009)
PGOPTIONS="-c default_transaction_read_only=on" make -s provider-verify > "$bundle/009"
cmp "$bundle/008" "$bundle/009"
make migrate restore
# history_demo prepared with the 009 baseline
pg_dump -Fc history_demo -f "$bundle/009.dump"
PGOPTIONS="-c default_transaction_read_only=on" make -s history-verify > "$bundle/before"
make migrate
PGOPTIONS="-c default_transaction_read_only=on" make -s history-verify > "$bundle/after"
cmp "$bundle/before" "$bundle/after"
```

G1 evidence, G2 local delivery behavior, G3 decisions, G4 simulation, G5 investigation and attribution, G6 fixture streaming, Phase 5 offline protocols and Phase 6 history all passed local regression. Review restore verified 11 objects, five paper runs, 62 review streams and 11 receipts. Provider restore verified 19 attempts. No real delivery or live protocols tested. A separate rollback_demo restored the 009 dump using `pg_restore --exit-on-error -d rollback_demo "$bundle/009.dump"` and the matching private evidence. Ran `python -m app.cli verify` under read-only SQL with services/api archived from HEAD. It reproduced both snapshots and one paper run.

## Reference and strategy results

The test captures real M2 Ledger instances from simulation.run. Across higher, lower and model at 0/5/20 bp and 0/1 extra session, plus the 5 bp next-close proxy, all 19 × 1,003 daily rows, event sequences and book metrics matched. The comparison ignores the redundant M2-only sector field on fills and compares sector decisions separately. No numeric tolerance for parity. The first discrepancies were Decimal trailing zeros in a tied peak and a missing blocked posting on June 3. Preserving the original peak on equality and treating an unfundable nonzero request as blocked resolved both. The reference uses nine warm-up month ends, 37 executed monthly reviews, one blocked rebalance and a final expired target.

The additional all-family check called evaluation.evaluate over the same frozen test fixture, with the default protocol for every Family literal. Completed review counts were trend 37, rotation 35, absolute 36, relative 35, dual 36, crossover 36, reversion 157, volatility 35, fundamental 28, quality 34, value 34, macro 35, accumulation 36 and blend 35. All packed under 4 MiB. No fixture edits. The tests also exercise threshold equality, stable ties, unavailable dependencies and active limits.

The 20, 60 and 120-session windows averaged +0.203922, +0.191225 and +0.143103 percentage points of validation excess. Each failed 2024 H1 with 5/6 completed decisions, including the control. No selection and no test statistics. There is no fitted training objective to measure training decay. Fold dispersion, order changes and leave-one-fold-out means are retained. The success-path test uses a separate flat $100 tape and $50,025 to fund exactly $50,000 plus entry costs, exercising the tie-break without rounding dust. It never changes historical evidence.

| Independent exploratory path | Net | Maximum loss | Decisions completed | Fees |
| --- | ---: | ---: | ---: | ---: |
| Rotation 60 | 6.1603% | 10.2006% | 35 | $67.34 |
| Equal sectors | 5.1754% | 10.6622% | 35 | $25.82 |
| Fixed higher | 6.0437% | 10.0891% | 35 | $25.51 |
| Fixed lower | 6.4354% | 9.4890% | 36 | $26.27 |
| Trend on matched dates | 6.8408% | 9.5459% | 35 | $51.50 |

On December 30, 2022 CHIP's −3.497086% beat WORLD's −3.636364%. The 80/20 allocation at the January 3 open incurred $24.987506189720 of fees. Closing equity was $49,997.308727710280. See the [dated reconstruction](strategies.md#reproduce-one-decision).

The six equal-control excesses in registered order were +0.9849, +0.9679, +1.0703, +1.0533, +0.7303 and +0.7132 points. Uniform draws counted 312, 366, 311, 328, 359 and 324 respectively. The varying-delay rerun gave +0.9725 points. The base lagged lower by 0.2750 and trend by 0.6805 points. Incomplete coverage precludes a positive verdict. The observed case has no historical confirmations and no paired score.

Numerical checks include 100 → 80 → 100 giving 0% net and 20% maximum loss, downside RMS √(.04/2), 10 × $100 becoming 20 × $50, $20 paid after sale, $1 on two $1,000 legs at 5 bp, and Holm (.01,.04,.03) → (.03,.06,.06). Identical paired paths have zero interval endpoints and no p-value. A short block is unavailable. The independent 450-row positive vector gives 1/2001. No inference is reported from pooling reset folds. See [conventions](strategies.md#selection-and-measures).

## Final runner inventory

Private run history.uxS5pV8R, snapshot `82c427c0b98cf5fe4a370b1bae871450d5dc5736328ede332537d5fc97d2dbb1`. The study ID binds protocol, workspace, engine and inputs. Fresh scopes change provenance IDs. Economic hashes below cover canonical marked paths. All four economic hashes matched the separate serving run.

| Study | ID | Economic digest | Artifact | Path-days |
| --- | --- | --- | --- | ---: |
| Search | 35092657a75c7e6d316ddc91273c95b1589e14daf7e9e6dd17fe1cf59a60c474 | ca93930833038241e8bb7c5f710c6bd45bb3c0b36c8985ec1bc2b60cfb2a4c5b | 332ec118d26cc93e3033b9ff004e3551bfebf9615c1ae1149e55f09f375b4665 | 2024 |
| Reference | 7082bb15a025c438fc4cd92c29f8320906f6308c1c96048860bc4f1e1c45a454 | b7a3bdd0e1dee3c2d72ec612ba63b0abb83525d34eaf151853454eff3fbe4ea6 | e53ee92a965c22dfe99403c33703f475233ef08b5ac0c5626560a1b40b6b2d59 | 21063 |
| Observed | 8304ded90dafb327966e17c5768b5653890c14d951482dfd95b2627be2f913bf | 4790dfce336ad84377fbfb0da79901feae9d11943be3fd69c758e7e1234debd9 | 59a7c76abb745ef321da5cb7d3532fa37943c9367d738671113805a82a1bf6c8 | 24096 |
| Rotation 60 | 7badfd0052bcfbdbcb35b08c8dadb15cfb0de295855da7fdc87406ea69d9e24f | 475fe669d7cd8a6925c0794c1dbbadbf6a863e9a580678364b5d252144109abe | 144223b74add10e3cc9eeba761b6be4f0d1ae5bf98334e1be71c08c44d808825 | 24096 |

Elapsed 50.97 s including PostgreSQL startup, history preparation and verification. macOS time reported maximum RSS 276,414,464 bytes. Database 17,112,087 bytes and 23 private objects totaling 8,341,948 bytes. A timed pure rotation run computed 37 frames in 1.18 s and reused them across 32 ledger runs, avoiding 1,147 repeated feature calculations. One active lease, six pending or running, 40 registered studies per archive, three attempts, 180 seconds, 256 decisions, 2,000 draws and 4 MiB per staged object. The fixed registry stays below 12 assets, 24 combinations and six folds. The history setup used 12 synthetic reservations. Additional study reservations and external calls were zero.

Ran `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make strategy-verify` on a 0500 private copy with 0400 files. Raw dump byte hashes varied, so compared logical inventories instead. Every public table's count and sorted row digest and all object checksums matched before and after (78 entries). `LOCAL_PORT=56473 RESTORE_SOURCE=history_demo make restore` verified all four studies, both history snapshots and the M2 run in a separate database. All disposable servers stopped. The private bundles stay ignored.

For recovery use [operations](operations.md#strategy-research). Keep the exact source tree including new files, lockfiles, database and private objects together. The test lock is procedural. Full source auditing verifies the known corpus up front, and other exploratory studies can access the same 2025 fixture. The result has no real-world interpretation. Independent review and packaged image verification remain outstanding.
