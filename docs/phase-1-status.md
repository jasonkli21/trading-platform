# Phase 1 status after independent review

**Local synthetic use passed. G1 unverified. G2 passed locally with capture. Connected pilot and Phase 2 on hold.** See the [independent review](phase-1-review.md) for reproduced defects, hardening, migration 003 and outstanding gates. No hosted rollout or real notification was attempted. The live pilot has **0/0** measured scheduled runs. The 99% objective is unverified. A synthetic exchange session is a test case and contributes nothing to that denominator.

The checkout started with README, three design documents and one implementation prompt. No Git metadata, AGENTS instructions, code, automation or independent review prompt was present. The new source, migrations, lockfiles, generated TypeScript contract, tests and operating artifacts are in this directory. No commit or push was made.

## Reproduce locally

The review environment used macOS arm64, PostgreSQL 16.15, Python 3.12.13, uv 0.11.13, Node 24 and pnpm 11.25.0. Docker was unavailable. On this Mac the application-bundled Node could not load Rollup's native module. The tests used the regular Node runtime on this path.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:/opt/homebrew/opt/postgresql@16/bin:$PATH"
```

A local review cluster was created at /private/tmp/trading-m1-55439 and bound to 127.0.0.1:55439. It now uses SCRAM and the demo-only password from .env.example. Use the existing cluster when running. If it was stopped, use the following command while the directory still exists.

```sh
pg_ctl -D /private/tmp/trading-m1-55439 -l /private/tmp/trading-m1-55439/log -o '-h 127.0.0.1 -k /private/tmp -p 55439' start
```

For a new environment use `docker compose up -d --wait db` or a clean native cluster. This equivalent native setup prompts for the local-only password `local`. Choose an unused data directory. Check for existing databases before bootstrapping. The independent review used a separate temporary cluster.

```sh
export PGHOST=127.0.0.1 PGPORT=55439 PGUSER=postgres
export DATA_DIR="$(mktemp -d)"
initdb -D "$DATA_DIR" -E UTF8 --locale=C -U postgres -A scram-sha-256 -W
pg_ctl -D "$DATA_DIR" -l "$DATA_DIR/log" -o "-h 127.0.0.1 -k $DATA_DIR -p 55439" start
export PGPASSWORD=local
createdb research_demo
psql -v ON_ERROR_STOP=1 -d postgres -f infra/local.sql
```

Run at the repository root, with no hosted settings. See [operations](operations.md) before using connected mode.

```sh
make setup
make schema
make check
make demo
make demo
make tick
make watchdog
make replay
make verify
make test
make e2e CHROME=1
make restore
make api
```

In another terminal use `make worker`. Open [Today](http://127.0.0.1:8000). The original handoff started both processes. Check before starting listeners. Stop old processes and follow the [upgrade procedure](operations.md#upgrading-an-existing-workspace) before using the updated application. Ctrl-C stops foreground processes. For the Playwright-provided browser instead of installed Chrome run `pnpm --dir apps/web exec playwright install chromium` then `make e2e`. To iterate with Vite use `make web` with the API running. The API serves the last production build at port 8000.

## Review walkthrough

Use the existing seeded state to inspect the intact August 4 brief and August 5 correction. For step-by-step review **only on disposable demo data**, stop the worker, run `make reset-demo`, then advance one row at a time and refresh. An earlier stage cannot rewind a later one. The sample has a fictional issuer, two peers and a linked fund. Connected workspaces never seed fixtures.

| Command | Observable result |
|---|---|
| `make demo STAGE=setup` | Meridian Silicon, Cobalt Logic, Atlas Microsystems and FABX. Prior USD 100M quarter captured. No current main filing. |
| `make demo STAGE=pending` | 20:05 UTC August 4. Filing visible. No verified change at 20:07. |
| `make demo STAGE=verified` | 20:08. Research shows −10% with both input links. Cobalt grew 4%, Atlas is missing. No report exists. |
| `make demo STAGE=repeat` | Successful unchanged check at 20:10. Same conclusion and follow-up. |
| `make demo STAGE=brief` | August 5 at 01:15 UTC, August 4 at 18:15 Pacific. One private brief. Inspect cutoff coverage and the two price records. |
| `make demo STAGE=amending` | Amendment pending, earlier assessment retained in history. |
| `make demo STAGE=corrected` | 15:00 UTC. The revised USD 102M quarter gives +2% and a +12 percentage point revision. Open the replacement record and follow Previous evidence. The original remains −10%. |
| `make demo STAGE=partial` | Two failed SEC checks and a missing daily bar produce degraded coverage and a partial brief. |
| `make demo STAGE=recovered` | Successful checks and a new price restore coverage. The historical partial brief retains its gaps. |
| `make demo STAGE=quiet` | A healthy August 6 brief reports no material research changes. Inspect the dated price pair in coverage. |
| `make replay` | Read-only rendering from pinned private inputs. No external calls or delivery. |

For the first-run wizard, use a separate empty demo database or run the browser suite. For a channel test use Settings, Test channel, `make tick`, then refresh. Inspect the capture body. The connected worker's research-only invocation is `REPORTS=off make worker` with authorized provider settings. The equivalent test uses an injected provider with publication disabled and restarts the worker during the pending comparison.

## Evidence by requirement

The independent review added [cutoff, concurrency, freshness, correction and proof tests](../services/api/tests/test_review.py). All test names refer to [backend tests](../services/api/tests) or the [owner journey](../apps/web/e2e/owner.spec.ts). Status applies to the stated evidence.

| ID | Status | Evidence |
|---|---|---|
| R01 | passed | API conditional writes, idempotency and version history in test_reads_and_version_checks. Browser creates, edits, pauses and resumes. test_unmatched_amendment_and_pause verifies prospective resumption. |
| R02 | passed locally | Coverage separates attempts, successful checks, observations, gaps, next checks and expected session. test_partial_quiet_and_incidents and browser outage/recovery. |
| R03 | passed locally, unverified live | test_sec_and_tiingo_http uses mocked HTTP with realistic EDGAR columns, accession-specific facts, daily fields and authorization headers. test_pending_lag_and_worker_restart runs without reports. No authorized live adapter poll. |
| R04 | passed locally | test_reject_incompatible, test_zero_base, test_cutoff_rebuilt_after_amendment and browser drill-down. The renderer rejects altered arithmetic. Peer disagreement, missing observations, method, dates and units are inspectable. |
| R05 | passed locally | test_two_workers_duplicate_and_stale_lease, test_crash_after_object, test_revision_withdrawal_and_restatement, test_dated_evidence. Amendment, revised comparator, corrected price, explicit withdrawal and unavailable object paths exercised. |
| N01 | passed | test_late_render_duplicate_cutoff_capture runs competing drains. A peer arriving at 01:18 remains absent from the 01:15 cutoff rendered at 01:24. test_exchange checks US DST, Thanksgiving, early close and zone choice. |
| N02 | passed locally, unverified live | Channel capture in both browser sizes. test_identity_boundaries mocks the identity verifier. test_ambiguous_send_and_crash exercises safe retry, timeout and restart. External sending remained disabled. |
| N03 | passed | Quiet, partial and recovered outcomes, failure after six attempts, missed-run detection, operator retry and corrected originals. test_report_failure_retries_same_cutoff_and_watchdog preserves the scheduled instant. |

## Independent review results

- **Passed** 42 backend tests and two Chrome journeys from a clean copy. Checks included real concurrent PostgreSQL connections, a stalled writer, a delayed commit, early-close recovery, post-cutoff preference changes, a changed prior-year column, one-sided price updates, a falsified peer count, silent-worker expiry, channel preferences and a quiet day.
- **Passed** fresh installation and upgrade to 003, schema comparison, type checks, lint, build, duplicate seeding, watchdog, replay and isolated restore. All 11 private objects and three report digests matched, including an original created before hardening. A deliberately held preference write was excluded at the earlier boundary.
- **Unverified** both live adapters. Smoke commands stopped before network access at missing credentials. Hosted infrastructure, external delivery, Docker and measured pilot reliability remain unverified.

## Original implementation record before hardening

The following numbers and identifiers describe the earlier run. The independent review above supersedes its release assessment.

- **Passed** fresh temporary source copy, frozen uv and pnpm installs, migration into an empty review database, seed twice, independent tick, replay, watchdog, checks and tests. Generated TypeScript was byte-identical to the repository copy. The sample watchdog had one on-time publication out of one, two deduplicated inputs, one correction, zero missing or failed runs and zero expired leases.
- **Passed** Ruff checks and formatting, mypy over 16 application modules, ESLint, TypeScript and Vite production build. **26 backend tests passed** on real Postgres. Pytest blocks external Python sockets and includes an explicit denial assertion. Starlette emitted a TestClient deprecation warning for httpx. Revisit the test transport on dependency upgrade.
- **Passed** two Chrome journeys via Playwright, 1360 × 960 and 390 × 844. Local-only routing, keyboard focus, invalid CIK, long issuer name, setup, pending and verified timelines, both records, correction navigation, local channel test, partial and recovered states. Synthetic screenshots are recreated under ignored apps/web/test-results. Inspection led to a focus restoration fix, a wider timezone field and a mobile correction summary.
- **Passed** dump and restore with all nine evidence hashes and read-only replay. The final review database's report ID was `0f471f3e-5e0c-4f11-a897-312e4518905f`. Its SHA-256 artifact digest matched before and after restore at `fd14210288487d7ea3e89a3699553166fc6444feb6af5af978ec7ce1f3d42bfb`. A new workspace generates new IDs and therefore a different digest. A missing object test blocked replay. The restore target was dropped and the private backup retained.
- **Unverified G1**. `MODE=connected make migrate` passed. `MODE=connected make smoke SOURCE=sec` stopped at missing SEC_ID. `MODE=connected make smoke SOURCE=etf` stopped at missing TIINGO_TOKEN. Reviewing a public disclosure and provider documentation does not verify the live clients. No provider responses were saved.
- **Passed G2 locally** with synthetic input, the real scheduler, private inbox and capture sink. Hosted IAP, Scheduler, Neon, Secret Manager, GCS, actual email acknowledgment and long-running reliability are **unverified**. The deployment scripts passed shell syntax checks. Docker, Compose and the GitHub Actions runner were unavailable locally. No infrastructure, external accounts or real notifications changed.

## Decisions and limits

- One database represents one owner. Single-owner advisory locking serializes brief write transactions. SKIP LOCKED leases and tokens protect fetch completion. There is no broker integration or AI path. Domain modules are flat within one backend package. Bounded recomputation runs transactionally at intake and on configuration changes. Separate durable fetch jobs handle delayed facts.
- Immutable JSONB specifications hold the watchlist's CIK, display-name and symbol membership history. The same entity UUID is reused for the same provider key. A new CIK or symbol is a distinct stream. There is no inference that two tickers belong to the same security. Knowledge and effective time coincide at save.
- Daily reports store structured rendered content and a digest. A correction is a separately dated linked assessment or replacement record. It does not issue a second original. Dated claims, reports and inputs remain available. Replay validates stored normalized records and recomputes cited comparisons, without reconstructing provider history. The browser does the final display formatting.
- The peer window is the permitted gap between period ends. Expiry is measured from publication or first receipt. A check looks at the latest report per issuer, including growth cases. An unavailable peer is explicitly missing. Source failure, expired primary evidence or a missing required price degrades delivery. A healthy source can have no eligible peer disclosure.
- Fixtures use an injected clock. Connected writes from revision 003 use conservative confirmation after commit. Earlier data has no such proof. Pilot scale is a small watchlist. Lookback limits, source terms, manual withdrawals, retention, bounded catch-up and incident procedures are detailed in [operations](operations.md). Rehearse a hosted recovery and inspect authorization, feed completeness and quotas before production use.
