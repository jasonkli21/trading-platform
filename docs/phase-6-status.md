# Phase 6 engineering handoff

**Independent review.** This handoff records the pre-review implementation and its measurements. Use the [independent Phase 6 review](phase-6-review.md) for current gate verdicts and artifact compatibility. The hardened calculation uses `history/2`. Keep earlier artifacts with their matching source.

**Comparison base** `9674e1d5d597ac0f820c617e6816b2a5cc50e73f`. HEAD matched the reviewed revision. The supplied plan and prompt were the only untracked files at the start. The working tree adds migration 009, app/history, narrow local provider and CLI integration, React history controls and generated API types, browser and backend tests, native runner, CI, packaging and documentation. No commit, push, deployment, live probe or change to prior reviews. The supplied [successful Phase 5 job](https://github.com/jasonkli21/trading-platform/actions/runs/53003602561/job/164115651623) remains evidence for 9674e1d only.

**Decision.** Ready for independent review in an isolated fictional workspace. The reader is usable for bounded offline Phase 7 development with explicit cutoffs. Keep provider verification open, distribution unverified and operational activation held. No inference, notification transport, personal portfolio, real trading, broker paper, recommendation or promotion is authorized.

## Reproduce

Use PostgreSQL 16, Python 3.12, uv, Node 24 and pnpm 11.25.0. Run from the root as a regular user. The [operations guide](operations.md#historical-research) includes persistent database setup and exact preview, confirmation and restore commands.

```sh
make setup
make provider-doctor
make history-local
# For a fresh interactive copy
make history-serve
```

Open Research → Data history. Pin Original, select Pending, Amended and Restated. Expand NOVA's dated filing and compare its sales with the original and revised denominators. Select Missing and Repaired, then Freeze snapshot and Preview paper dataset. Look in Experiments for the existing exploratory trial. Close with Ctrl-C. Each native run retains a private bundle. Use a separate history_demo and private root for persistent work. With that environment active, repeat `make history-demo`, then `PGOPTIONS="-c default_transaction_read_only=on" make history-verify verify` and `RESTORE_SOURCE=history_demo LOCAL_PORT="$PGPORT" make restore`.

The [reader example](history.md#phase-7-consumer) returned the following for August 4, 2025. Each row uses its own cutoff. Ratios are fractions in the API.

| UTC cutoff | NOVA YoY | Operating margin | 20-session return | Slope |
| --- | --- | --- | --- | --- |
| Aug 4 23:00 | −10% | 22.222222% | 1.992599% | 50 bp |
| Aug 5 14:57 | Pending | Pending | 1.992599% | 50 bp |
| Aug 5 15:00 | +2% | 19.607843% | 1.992599% | 50 bp |
| Aug 6 15:00 | −15% against 120, original 100 retained | 19.607843% | 1.992599% | 50 bp |

## Baseline and recovery

A private, password-authenticated disposable PostgreSQL 16 cluster on loopback port 55769 held separate provider_demo, history_demo, review_demo, research_demo, research_test and research_browser_demo databases. Before any source edits I archived HEAD and uv.lock, migrated provider_demo through 008, ran the doctor and provider demo and compared its JSON with read-only provider verification. Saved a custom-format dump and matching private objects. The no-key doctor held live access.

| Artifact | Digest |
| --- | --- |
| Provider proof | `36f5186a30454d34a8c1c5d65d3d5b0aca448ee7c19c445a7bced5334aa4ea46` |
| Original report | `d5d29ad7a2323f4ebf404d9ff342a17c24451d04ffe33b7d87e303de58195de1` |
| Original provider dataset | `6b0f4a2308638ecbd37dc3caf038fd59e4256fa6253e3fdfe50dccc9975affd6` |
| uv.lock file SHA-256 | `af4cae888d6d1d00a6dd54d618dcc2ed400b60b50cca1ba81d74a2776807894b` |

Upgraded the populated database to 009 without reset. Read-only provider JSON remained byte-identical after history work. General restore verified nine evidence objects, 19 stream receipts and 19 provider attempts. Also restored the pre-upgrade dump to rollback_demo and verified its original report and provider proof using archived 008 source, unchanged dependencies and backup objects. Keep matching-source backups. The migration is forward only. No edits to core.py, paper, review, shared identity inputs or uv.lock. Paper code 7f845c51, dependency identity 967c77af, review e1c6dbf0 and XNYS 4.13.4.

## Acceptance map

| ID | Engineering verdict and evidence |
| --- | --- |
| P6-00 | Local source, isolation and populated upgrade pass. Linux image check outstanding. The history role is restricted to local offline operations in history_demo or the disposable browser DB. The provider seal and real database name are checked. |
| P6-01 | Pass on the fictional model. Unconfirmed facts excluded. Observed mode tested one microsecond before, at and after visibility. Publication cutoffs, pending claims, retractions, conflicting same-time revisions and an action returning to its initial state covered. |
| P6-02 | Pass for fixed files and scripted captures. Tested truncation in the middle, later staging, stalled watermark, resume, duplicate rerun, disk failure, stale claim, expiry, overlap and older corrections. Plans for non-file operations are estimates. Only the fixed peer harness dispatches. |
| P6-03 | Pass on dated event fixtures. Stable security and issuer, rename, delayed entry, ticker reuse, suspension, delisting and unresolved observed membership. No terminal payoff inference. |
| P6-04 | Pass for the supported basis. 210 and 390 minutes, split return 2%, dividend-neutral ex-date, $20 paid once through a split, signed drawdown −25% recovering at index 3, missing window and independent raw-price return. All M2 sector month ends checked. |
| P6-05 | Pass for the structured subset. March year-end, amendments, changed comparative, missing quarter, unit/scale and conflicting fact checks. OCF 45, FCF 30 without sales. Trailing sales 400, margins 40/20/10%, FCF 50, cap 500, P/E 12.5, P/S 1.25, P/FCF 10 and estimated ROIC 20%. |
| P6-06 | Pass on fictional releases and retained FRED windows. January 3.1 then 2.9, missing money value, 50 bp change and slope, 4% inflation. Latest and observed are distinct from reconstruction. |
| P6-07 | Pass for bounded offline consumers. Multi-cutoff panel matched independent reads. Later releases preserved earlier output. Clean and incremental NOVA rows matched. Corrupted artifact, missing listing and mixed basis rejected. Earlier frozen view verified after amendment. PAPER=off blocked preview and allowed replay. |
| P6-08 | Local CLI, generated client, browser and isolated recovery exercised. The packaged runtime remains pending. See the verification record below. |

## Measured run

Fixed scenario seed fixed-1, January 2022 through December 2025. 12 securities, 1,003 regular sessions, 11,826 daily revisions, 600 minute rows, 123 filing events, 353 macro revisions, 17 listing events and seven separate loopback captures. Total 12,926 facts. Source bytes 3,274,431. Private files including snapshots and M2 totaled 6,821,574 bytes. Database size 16,964,631 bytes. On this machine `/usr/bin/time -l make -s history-demo` after migration took 12.16 s elapsed with 255,836,160 bytes reported maximum RSS. These are single-run observations.

The provider ledger recorded 12 loopback attempts and zero cost. Repeating the demo added zero facts and no attempts. Exactly two snapshots, one dataset, one trial and one result remained. The only stage was exploratory with zero proposals. The trial verdict was **insufficient**. This is replay evidence only. December 30 was absent at the first cutoff. Repair restored the window without moving the final close.

| Measured history artifact | SHA-256 |
| --- | --- |
| Missing view economic hash | `f29f3699ca4b1fa93fe4d29853638308aac6b84e1fe4cbb0fb039054dcac5592` |
| Repaired economic hash | `e76b594dbd7acb74c4ffce9df576746a5f1079228e6608f2d315fd64c47039a5` |
| Missing artifact | `8ba145303af3cbd33f1e629f0c1d5051e6082f06e510dfb80541254595f50471` |
| Repaired artifact | `c15c45c917b47ed31f68868738e985001e887e3684dc1b15dfee4db09aa11aa6` |
| Confirmed synthetic triple | `a192f2e17bc8b7697116b1355efe3575d34b4111842e05c071ea4a9644eb9343` |

A second fresh native cluster reproduced both economic hashes and the triple. Artifact IDs changed with receipt and visibility. The general history restore replayed both snapshots and one paper run on a copied object tree.

## Verification record

- `UV_OFFLINE=1 npm_config_offline=true make setup`, `make migrate`, `make provider-doctor`, `make provider-local`, `make provider-test` (74 passed), `make history-local`, `make history-test` (13 passed), `make test` (255 passed in 84 s, existing Starlette TestClient deprecation warning). Test databases used separate URLs. Pytest socket restrictions remained enabled. The final native walkthrough also ran under a Python audit hook denying non-loopback socket connects, sends and DNS. No live provider, account, model, delivery or payment call was used.
- `make history-sync ARGS=--preview`, `--tick` and `--repair repair` exercised in the populated workspace. The short and full session minute plan returned 210 and 390 slots. Verified the example consumer, confirmed the bridge denial under PAPER=off and reran read-only history verification with paper paused.
- `make schema` twice produced identical schema.ts. Reviewed the generated additions and new files. `make check` passed Ruff, formatting, mypy, ESLint, TypeScript and Vite. `git diff --check` passed. `CHROME=1 make e2e` passed 26 journeys in 2.9 minutes, 13 each on desktop and 390×844 emulation. The history journey denied foreign browser requests, opened the view by keyboard, pinned the earlier revision, inspected the amended filing, checked width, froze and previewed. Inspected both screenshots. Physical phone, screen reader and long-running load remain unverified.
- Separate research_demo ran `make demo replay paper-demo`, `make paper-demo STEP=correct`, `make paper-demo STEP=close`, then `make paper-verify verify restore`. On review_demo used `make investigation-demo`, `make investigation-demo STEP=catchup`, `make stream-demo STEP=capture`, `make stream-demo STEP=correction` and `make stream-verify investigation-verify verify restore`. The latter restore reproduced 11 objects, five paper runs, 62 review streams and 11 stream receipts.
- Docker was absent from PATH. OrbStack's local buildx exported 110 allowlisted files from a clean source copy using a network-disabled scratch build. A dummy private file stayed out. The exported context installed with `uv sync --offline --locked --no-dev` and `pnpm install --offline --frozen-lockfile`. Its native web build matched dist byte for byte. With hosted/connected environment labels only for the CI import check, Python connection and DNS denial, both self-checks, imports, bundle and head 009 passed. The three required base images were absent locally. No registry pulls were attempted. Linux image build, non-root startup and final network-none container test remain for CI.

**Failures and fixes.** Initial setup needed local cache and PostgreSQL shared-memory access. The first DB calculation exposed a date/string mismatch. Later tests found sessions counted past delisting and an invalid test assumption that a backfilled 2024 publication was future information for an August 2025 reconstruction. Corrected the date conversion, ended expected coverage at delisting, separated older corrections from the later-publication test and retained a separate frozen-before-import check. A hand-built coverage test initially omitted its macro inputs. Playwright's pinned Chromium 1260 was absent. Installed Chrome was available. Two browser passes exposed an ambiguous locator matching both status and evidence. Scoped it to the visible status paragraph. Final results above include the fixes.

## Limits and independent review targets

1. Reproduce a late backfill of already-published evidence separately from a genuinely future release. Observed confirmation bounds, reconstructed publication and the frozen manifest answer different questions. The history store accepts predetermined file identities. Exact retries are idempotent. Arbitrary alternative byte encodings of a historical chunk are unsupported. The existing v1 provider file path retains separate representation receipts.
2. Reproduce a crash after provider capture and before chunk publication. Resuming local files is fenced. The small scripted peer sequence can consume additional reservations if interrupted before sealing the capture chunk. Gateway ceilings still apply. No new background scheduler runs. Use explicit ticks. The planner's provider estimates are illustrative and do not establish entitlement, pagination volume or remaining capacity. Use Settings for the Phase 5 ledger. Daily files are half-year batches. Recalculation on demand avoids stale cached windows but scans the bounded inventory.
3. Confirm a private preview, interrupt before trial registration, then retry the token. File confirmation and trial registration are separate transactions. General verification rejects a missing bridge for the history dataset. Use a dedicated workspace without other queued studies. No automatic strategy promotion or ledger decisions.
4. Local limits are 3,000 records and 4 MiB per source file, two simultaneous claims, 32 chunks, 100 snapshots, 32 decisions per reader page and 25 evidence entries per UI page. Synthetic permissions end January 1, 2100 UTC. These are fixture rights only. Expired permissions block processing. There is no vendor purge system, privileged-tamper guarantee, fleet-wide quota coordination or large-universe performance claim. An interrupted object write can require offline orphan inspection.
5. The local statement parser uses a private structured subset and lacks general SEC taxonomy resolution. Cumulative subtraction is tested independently. There is no production accession reconciliation, multi-class support, complete 53-week-year model, equity share-count adjustment across splits or terminal payoff model. Macro releases and minutes are deliberately bounded. Do not infer real feed completeness. Keep the [reader limits](history.md) with any Phase 7 work.

## Inherited gates

| Gate | Regression verdict |
| --- | --- |
| G1 | Local filing, pending, amendment and recovery pass. Live read-only evidence outstanding. |
| G2 | Local report, correction, capture and partial-state regressions pass. External delivery held. |
| G3 | Fictional decisions and expiry pass. No real activity. |
| G4 | Matching-engine paper replay, immutable snapshots and action arithmetic pass. No investment conclusion. |
| G5 | Bounded weekly investigation and fictional reconciliation pass. External models and accounts held. |
| G6 | Scripted parity, suppression and recovery pass. No renewed latency or live-stream certification. |

The independent reviewer owns phase-6-review.md. Review the entire working tree including new files against the base above.
