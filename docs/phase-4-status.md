# Phase 4 implementation handoff · 31 December 2026 UTC

**Historical implementation measurements.** See the [independent review](phase-4-review.md) for the current fixes, migration 007, measurements and release holds. In the final ten-symbol burst run, all 200 expected local handoffs committed within five seconds. Nearest-rank p95 was **202.403 ms**. This measures ingestion through durable local capture. Vendor performance, device delivery and connected reliability remain unknown. The [walkthrough](../README.md#try-a-simulated-alert) and [runbook](operations.md#local-immediate-alerts) use only fictional sources and the existing stack. Incremental provider spend was $0.

## Checkpoint zero

Comparison base and HEAD are `81634e824a67e0d90fb8afcb709562a4df283b79` on main. No newer tracked changes or release decisions were present. The only initial untracked files were the supplied [plan](TRADING_PHASE_4_IMPLEMENTATION.md) and [prompt](../prompts/TRADING_PHASE_4_IMPLEMENTATION_PROMPT.md). No repository AGENTS.md applied. All implementation changes remain in the worktree. Use `git diff 81634e8` **and** `git ls-files --others --exclude-standard`. The second list includes the entire new package, migration, tests, browser files and this handoff. No commit, push, deployment, independent review report or prior review edit.

I read the release documents, CLI, Makefile, CI and engine dependencies. 005 was head. Paper hashes its Python package, core.py, calendar and uv.lock. Review also hashes its package, config, providers, research and worker. All those paths are unchanged. I retained an archive of HEAD with the lockfile, a populated PostgreSQL 16 dump and matching private objects before editing. The independent M3 verdict authorizes isolated fictional practice. This handoff grants only the offline M4 engineering exception.

The original checkout passed offline setup, check, **116 backend tests and ten Chrome journeys**. A clean schema plus catch-up reproduced three daily briefs, the August 8 weekly revision chain, the incomplete North comparison and the rejected Cycle trial. SQL showed −10%, +2%, delta 12, 16 weekly outputs over 14 Saturdays and five completed paper results. The watchdog exited successfully at 3/3 synthetic cutoffs, one correction, no missing, overdue or stuck work. A separate queue query showed one expected failed paper child, “Required fund overlap data unavailable”. The synthetic sandbox retained $600 cash, four shares and a deliberately unresolved −$1 difference.

## What changed

- [006](../services/api/migrations/versions/006_stream.py) adds isolated receipts, projection proofs, policy versions, alert revisions, intents, attempts, acknowledgment history and quota reservations. The CLI, general verifier, demo reset, CI and restore path recognize the new records. No shared engine or dependency changes.
- [Transport](../services/api/app/stream/wire.py), [journal](../services/api/app/stream/journal.py), [recovery](../services/api/app/stream/recovery.py) and [consumer](../services/api/app/stream/cli.py) use in-process protocol doubles and local Postgres. Batches share the same first reception instant. A short generation-fenced append and an optimistic cursor replace a general queue lease. The fast process polls every 100 ms. Reads to compute the projection precede a separate short compare-and-commit transaction. A generation change rejects the stale writer. A changed repair tail requires a new audit.
- [Projection](../services/api/app/stream/projection.py) computes the downside condition and episodes. [Reference](../services/api/app/stream/reference.py) independently enumerates minutes using exact fractions and checks the active crossing inventory from normalized input prices or a separate fixture tape. [Replay](../services/api/app/stream/verify.py) reproduces what was knowable after each committed receipt and verifies effects without sending. [Filings](../services/api/app/stream/filings.py) consumes committed M1 comparative evidence only.
- [Owner API](../services/api/app/stream/routes.py), [React](../apps/web/src/stream.tsx) and the generated client integrate Today, Research and Settings. Local foreground uses same-origin 400 ms polling, a resettable cursor and a server-serialized claim after fetching details. This keeps database transactions short. Existing loopback owner checks and write headers apply. It has no login or external endpoint. Use a trusted private machine only.
- [Policy](../services/api/app/stream/policy.py) and [delivery](../services/api/app/stream/delivery.py) keep brief opt-in, operational incidents and immediate delivery separate. The default is history only. A policy edit cancels queued interruptions, even when switching back immediately. Cooldown is per symbol starting at the qualifying economic crossing. No later flush. A material withdrawal can bypass routine cooldown once for a delivered original. Controls, quiet hours, coverage and expiry still apply. Recovery is deliberately conservative. All reconstructed effects remain silent, including a withdrawal discovered during the close audit.

## Verification environment and commands

Native macOS 27.0.1, Apple M3, PostgreSQL 16.15, Python 3.12.13, uv 0.11.13, Node 24.24.0, pnpm 11.25.0, installed Google Chrome. Only loopback services and disposable databases on port 56734. Chromium phone emulation used 390 × 844 and desktop 1360 × 960. No physical device, external API, credential, actual mail, push, broker, cloud model or hosted infrastructure. Docker was absent. I updated the CI checks for the packaged stream modules, migration, weekly integration and restore. Hosted CI and the image build were not run.

The commands below reproduce the checks. Use an unused port and separate private directories. The setup used installed dependencies and local caches. Test and browser databases are cleared by their fixtures. Never point the tests at owner data. Start with a fresh local PG16 cluster and the matching client tools on PATH. I used `initdb -D "$D/db" -U postgres -E UTF8 --locale=C -A trust` and `pg_ctl -D "$D/db" -l "$D/postgres.log" -o "-k $D -h 127.0.0.1 -p $PGPORT" start` on an isolated machine. Use password authentication on shared machines.

```sh
set -e
umask 077
unset HOSTED K_SERVICE ROLE MAIL_KEY EMAIL_ENABLED SEC_ID TIINGO_TOKEN REPORTS PAPER
unset GROQ_API_KEY CLOUDFLARE_API_TOKEN GEMINI_API_KEY
export MODE=demo PGHOST=127.0.0.1 PGUSER=postgres PGPORT=56734 LOCAL_PORT=56734 CHROME=1
export UV_OFFLINE=1 npm_config_offline=true
BASE="postgresql+psycopg://postgres@127.0.0.1:$PGPORT"
D=$(mktemp -d)
workspace_m4() {
  export DATABASE_URL="$BASE/$1" OBJECTS="$D/$1" RESTORE_SOURCE="$1" PGDATABASE="$1"
}
for name in research_test research_browser_demo daily_demo shadow_demo session_demo overflow_demo worker_demo burst_demo realclock_demo; do
  createdb "$name"
done
export TEST_DATABASE_URL="$BASE/research_test"
export BROWSER_DATABASE_URL="$BASE/research_browser_demo" BROWSER_OBJECTS="$D/browse-final"
workspace_m4 daily_demo
make setup
make schema
cp apps/web/src/schema.ts "$D/schema"
make schema
cmp "$D/schema" apps/web/src/schema.ts
make check
make test
(cd services/api && MODE=test DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest -q -s tests/test_stream.py)
make e2e
make migrate demo
make tick watchdog replay verify
make paper-demo
make paper-demo STEP=correct
make paper-demo STEP=close
make paper-verify
workspace_m4 shadow_demo
make stream-demo STEP=shadow
make stream-verify
workspace_m4 session_demo
make stream-demo STEP=capture
make stream-demo STEP=close
make stream-verify
workspace_m4 overflow_demo
make stream-demo STEP=overflow
make stream-demo STEP=recovered
make stream-verify
workspace_m4 worker_demo
make demo STAGE=brief
make stream-demo STEP=capture
make demo STAGE=corrected
make stream-worker  # stop after the amendment is accepted
make stream-verify
workspace_m4 burst_demo
make stream-benchmark
workspace_m4 realclock_demo
make stream-benchmark STEP=cadence
git diff --check
git status --short
```

On this Mac PATH included `$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin` and `/opt/homebrew/opt/postgresql@16/bin`. The local sandbox blocked PostgreSQL shared memory. The disposable server and loopback checks ran outside that restriction. No previously denied connected operation was retried.

### Upgrade and rollback evidence

In the archived checkout, on weekly_demo, I ran `make migrate`, `make investigation-demo STEP=catchup`, `make investigation-tick sandbox-demo investigation-verify tick watchdog verify`, `pg_dump -Fc -f "$D/005.dump"` and `cp -R "$OBJECTS" "$D/005"`. The following inventory was saved before migration and compared using `cmp`. The full tables include choices, balances, source verification, visibility and result references.

```sh
for table in report thesis evidence decision trial paper_run paper_result review_event review_visibility paper_visibility availability sandbox_event workspace work; do
  psql -XAt -c "select row_to_json(x) from $table x order by row_to_json(x)::text"
done
```

- Restored 005 with `pg_restore -d rollback_demo "$D/005.dump"` into a new database, copied objects separately, and used the archived checkout with its original locked dependencies and `PGOPTIONS="-c default_transaction_read_only=on" .venv/bin/python -m app.cli verify` from services/api. The inventory matched byte for byte. Replay verified 11 objects, five paper runs and 62 streams.
- Upgraded the populated source and fresh copies of the same 005 bundle with `make migrate`. Both the inventory and `diff -qr "$D/005" "$OBJECTS"` matched. On final_demo I repeated `make investigation-demo STEP=catchup` twice, then `make investigation-tick sandbox-demo investigation-verify` and `make tick watchdog replay verify`. Still 16 weekly issues over 14 Saturdays, one rejected and four insufficient results, one failed child. Five paper, 16 weekly, four screen, three investigation and three report jobs done.
- After hardening acknowledgment storage, I repeated the populated 005 upgrade on proof_demo. `make stream-demo STEP=capture`, `make stream-demo STEP=correction`, `make stream-verify verify restore` and the final read-only restore passed with the same 11 objects, five runs, 62 prior streams and **11 new receipts**. The rejected run was `514c660e-78a3-4423-808f-04cee78d0a95`. The three frozen daily SHA-256 digests began `cc8c0df14275`, `d5c8a73fe9d1` and `fde57d29742c`. These IDs identify this copy. Independent seeds use fresh UUIDs. Rollback restores the matched 005 pair. It never edits a stored hash or drops newer history in place.

## Correctness and failure evidence

[36 focused tests](../services/api/tests/test_stream.py) and the [browser suite](../apps/web/e2e/stream.spec.ts) exercise the two replay questions separately. The implementation deliberately recomputes a bounded regular session after a change instead of keeping an unbounded incremental cache. The independent calculator uses sorted economic instants and rational loss thresholds. The live calculation uses a rolling six-element deque and decimal cross multiplication. At verification the batch inventory is rebuilt from stored normalized values or the authoritative synthetic tape, independent of the projection's stored prices. Delivery replay also validates recorded policy, clock, coverage and attempt context. Both sides share fixture assumptions. A missing source version outside the supplied tape remains undetectable.

| Probe | Result |
|---|---|
| Original knowledge | At 09:36:02 ET the first six $100 closes were flat and armed. Receipt 9 at 09:37:02 created `FABX-1785850620/1`. Its first and last prices were $100 and $98, giving 100 × (98/100 − 1) = −2%. Original expiry 09:39. Receipt 10 was identical and silent. A 09:37:15 observer had just that version. |
| Correction | Receipt 11 at 09:37:30 changed the final close to $99.50, giving −0.50%. Version 2 withdrew version 1, retained both views and expired at 09:39:30. Capture accepted each once. An update replay was silent. A conflicting stale original required a snapshot. An authoritative return to $98 produced revision 3 with no history push. Changing just the earlier denominator from $100 to $99 withdrew the later unchanged $98 crossing. |
| Hysteresis | Separate branch with $97.80, $99, $98 and $97.90 stayed active, rearmed exactly at −1%, crossed again under cooldown and stayed active. Tests covered exact price and cooldown boundaries, Pacific overnight quiet hours, both New York fall folds, the spring skip, holiday rejection and session-close expiry on the short session. At 09:38:30 the two-bar revision inside quiet hours withdrew the original silently. |
| Repair | Disconnect after six bars fenced the previous collector. A denied page stayed blocked. Overlapping reversed pages reconstructed the 09:36 and 09:39 breaches. Both were recorded as historical and suppressed. A later fresh decline produced one acceptance. One local 13-minute repair including quota, page validation, projection and drain took 30.57 ms in the focused run. No upstream wait is simulated in this timing. |
| Lost coverage | Missing last page, wrong feed, quota exhaustion, a changed tail and a deliberately wrong reference prevented promotion. Confirmed no-bar broke the six-close requirement. A 34-minute tentative buffer was discarded at the 32-minute cap. Full overlap restored coverage and verified 27 receipt boundaries. The separate queue saturation test admitted 128 batches, dropped one subsequent bar with one explicit overflow incident and fenced the collector. Zero stale interruptions. |
| Scope and restart | An independent LAB0 crossing and a scheduled report worked while FABX was blocked. A pending amendment produced no reversal. Verified $90M/$100M and $102M/$100M reversed −10% to +2%, a 12-point delta. The CLI worker observed the staged change and was stopped with SIGTERM after capture. Read-only replay verified 12 receipts. Separate SystemExit and concurrent consumer probes retained the unadvanced input then published once. Unknown acceptance stayed uncertain, a proven refusal retried safely, and expiry blocked a delayed attempt. |
| Adversarial replay | Seed 4817 permuted triples, repeated frames and injected late updates, comparing intermediate boundaries before a final snapshot. The intentionally damaged ratio at FABX 13:36 UTC was quarantined at the first difference. Replaying with the correct calculator rejected the damaged result. A separate $97 reference against $98 history failed verification. Altering an intent or projection was detected. No unexplained divergence remained in the healthy runs. |
| Independent close audit | At 16:00:02 ET the five full 390-minute tapes found the missed $99.50 revision. A single original had been accepted. The linked withdrawal was marked reconstruction, with zero new handoffs. All 25 receipts replayed. |
| Isolation | No stream routes on connected servers. CLI mode and runtime role checks, isolated SQL triggers, generation and cursor fences, final transaction checks and a restricted receiver blocked stale work. Shadow recorded one suppressed crossing. Backend sockets were restricted by pytest-socket. The browser foreground journey rejected nonlocal requests and observed none. No credentials were required. |

An independent reviewer can check proof_demo without trusting the display. Inspect the source events and redivide the endpoints. Exclude receipts after 10 for the earlier view. The two receipts at 13:37:02 UTC are the same economic bar. Only the update at 13:37:30 changes the close.

```sql
select seq,body->>'at' as known,b->>'start' as minute_start,
       b->>'kind' as kind,b->'values'->>'c' as raw_close
from stream_input cross join lateral jsonb_array_elements(body->'rows') b
where b->>'symbol'='FABX' order by seq;
select seq,id,previous,body->>'expires',status,reason
from stream_alert join stream_intent using(id) order by position;
```

## G6 latency

[Benchmark](../services/api/app/stream/benchmark.py) on the same machine, PG16 with fsync and synchronous_commit on. One real producer and independent polling consumer in separate threads, short PostgreSQL transactions, concurrent weekly scenario with four screens, two investigations and one issue. No random seed is needed for the fixed benchmark. The six flat warm-up minutes are included in elapsed time. Ten symbols per frame, one original burst per simulated minute, one duplicated frame on each crossing, then wait for the consumer before the next simulated minute. The consumer scans at 100 ms intervals. Six flat closes followed by 20 repetitions of [98, 100, 100, 100, 100, 100] produce 20 independent episodes per symbol with the benchmark cooldown set to zero. Quiet hours off, capture on. The separate cadence run warmed six minutes quickly and spaced the decisive frame 60 real seconds after the sixth.

The independent calculator sets expected IDs before intake. Timing starts inside receive before decode and the first database wait. All batch entries inherit that monotonic instant. Decision is sampled immediately after the projection and outbox commit. Handoff ends after the positive local acceptance commit. Elapsed time and I/O run at actual speed. Nearest rank uses ceiling(q × N). Healthy burst duration **19.865 s** for 126 economic minutes and 146 frames, **7.35 frames/s**. SQL independently counted 1,460 arrivals, 200 duplicates, 148 journal boundaries including connection state, 200 attempts and 200 acceptances. Zero drops, restarts, stalled passes or missing receipts in that run. The indicative wall-clock peak from receipt to input write was 164.133 ms including initial calendar setup. It combines processing and possible host/database skew. All benchmark durations use the same monotonic clock. No independent clock calibration was performed.

| Burst measurement, ms | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|
| Source interval end to receipt, injected | 2,000 | 2,000 | 2,000 | 2,000 |
| Receipt to eligibility commit | 144.432 | 159.075 | 159.455 | 159.455 |
| Eligibility to handoff | 35.073 | 46.904 | 73.666 | 73.666 |
| Receipt to durable capture | 180.148 | **202.403** | 221.965 | 221.965 |

| Workload | Expected | Suppressed | Attempts | Accepted | Failed | Timed out | Missing | Extra effects | Under 5 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Burst | 200 | 0 | 200 | 200 | 0 | 0 | 0 | 0 | 200/200 |
| Cadence | 10 | 0 | 10 | 10 | 0 | 0 | 0 | 0 | 10/10 |

Cadence took 60.636 s for eight frames, including ten repeated entries. All ten samples shared one frame and batch commit. Receipt to decision 22.737 ms, decision to handoff 20.676 ms, total 43.413 ms at every percentile. The burst also shares timestamps within each ten-symbol batch. There are 20 independently timed crossing bursts. This is a short bounded load test with backpressure, no sustained throughput claim. Missing expected handoffs or unexpected effects fail the benchmark. Recovery overload is reported separately above. Real vendor latency, trade-to-alert latency and device observation are unknown.

### Regression and browser results

**152 backend tests and all 16 Chrome journeys passed** on the final rerun. Repeated schema generation matched byte for byte. Ruff checks and formatting, mypy on 56 modules, ESLint, TypeScript, Vite and Git whitespace checks passed. The existing Starlette TestClient deprecation warning and Playwright color warnings remain. I inspected screenshots including the narrow withdrawal, alert controls and recovered history. On the final run, one desktop and one emulated mobile crossing were each observed within **301 ms** of first receipt. These are wall-clock upper estimates sampled after Playwright saw the banner, including test overhead. A deliberately 5.4-second slow reader skipped the stale interruption and subsequently opened the filing and its source. Reload kept history silent. The application checks visibility and requires a successful foreground claim. OS push and background delivery have no implementation or measurement.

The first denial drill caught an invalid PostgreSQL quota alias. A mode-flip test initially left its disposable marker changed, so cleanup now restores it in a finally block. I corrected a stop-control selector and a browser race where Enter could target the shared list before Research navigation completed. The test now waits for the Research heading. An open record refreshes to expose new links. Read and dismissal are distinct immutable actions. A new test does both to the same alert. The final full runs followed these changes. Original paper, weekly and daily engine identities were preserved.

## Release decisions

| Capability | Implementation verdict | Outstanding proof |
|---|---|---|
| G1 · R01–R05 | Unverified | Local regressions only. Authorized SEC original and amendment tied to current and comparative facts, entitled consecutive ETF marks, historical membership, actions and independent receipt evidence still required. |
| G2 · N01–N03 | Local capture only | Connected outage, missed poll, restart, cutoff, independent watchdog, hosting, real delivery and sustained 99% reliability unverified. 0/0 live observations yield no rate. |
| G3 · D01–D05 | Passed local regression | Fictional choices and paper effects only. No activation. |
| G4 · E01–E03, E05 | Passed local regression | Five existing paths and rejected trial preserved. No strategy qualified. |
| G5 · R06, R07, N04, D06, E04 | Passed within supplied fiction | Prior coverage limits, disputed evidence and independent statement requirements remain. |
| N05 | Passed locally | History, policy, interruption, correction, expiry, acknowledgment and stop on trusted loopback. No third-party delivery. |
| G6 correctness | Passed supplied offline cases | No live parity claim. A matching fixture cannot establish whether an external revision was missing. |
| G6 performance | Passed local capture target | 200/200 within deadline, p95 202.403 ms. Unverified outside the declared workload. |
| Local practice | Engineering recommendation only | Use isolated synthetic workspaces. Independent review pending. No change to prior release decisions. |
| Connected shadow and connected research | Hold | No real subscription, entitlement or pilot authorization. |
| External notifications | Hold | No device, mail, background channel, private hosted identity or reliability proof. |
| AI, real observed activity, external broker paper, manual activation and trading | Hold | All prior constraints remain. No AI, order or trading path was added. |

**Material limits.** Only a bounded, dated synthetic exchange and history contract are implemented. The free-plan assumptions are planning inputs. The application cannot open a vendor connection. Operational time, simulated market time and the research clocks are separate. Heartbeats and recovery are driven by explicit scenario inputs. Retry is manual. A real feed needs independent liveness monitoring, active lease renewal and an archival capacity plan. The cap is on normalized inputs, with additional database and backup space required. Whole-session recomputation favors verifiability at this scale. Earlier historical versions require matched source. The local owner boundary relies on loopback and a trusted workstation. A browser claim can be lost before display. No physical-device or screen-reader certification.

**Future pilot, separately authorized only.** Resolve inherited G1 and operational gaps first. Verify current rights, venue, account-wide free-only limits, storage and permitted display independently of any credential. Obtain an approved read-only sample with independently recorded publication, receipt and durable visibility. Run shadow with all delivery disabled. Compare each source revision, both revenue periods, eligible minutes, no-trade intervals and daily cutoff against the independent archive. Force a disconnect, denied recent request, restart, late amendment and missed poll across a cutoff. Require complete reconciliation, measured latency, a false-alert review and separate channel, privacy and owner approvals before considering interruptions.

**Reviewer starting point.** Use the whole working tree against `81634e824a67e0d90fb8afcb709562a4df283b79`. Start with the [quick reproduction](../README.md#try-a-simulated-alert), then the denied-history branch and independent SQL above. Preserve both versions before altering evidence. The [independent review](phase-4-review.md) supersedes these starting instructions.
