# Phase 5 engineering record

This is the implementation handoff before independent review. See the [independent review](phase-5-review.md) for current verdicts and the [file contract](operations.md#daily-file-contract-v1) for required coverage dates.

Base 3c8a73344cec1ed13b826858474bd3f6f13944c4. Only the handoff and plan were untracked at entry. No staged work, applicable AGENTS.md, commit or push. The handoff tree has 17 tracked modifications and 26 untracked files including the two original inputs. Activation held throughout.

## P5-00 · source passed locally, image unverified

Docker absent. The allowlist omitted app/stream. Added explicit stream and integrations Python exceptions. In services/api, .venv/bin/pytest -q tests/test_provider_context.py passed (1). Kept the offline final-image gate.

PostgreSQL 16.15 on loopback port 56985, private .private/phase5 directory with git archive HEAD, 007.dump and 007objects. Created old_demo, ran make investigation-demo STEP=catchup, make stream-demo STEP=capture then STEP=correction, make verify (11 objects, 5 paper, 62 review, 11 stream). No ongoing writers. pg_dump -Fc old_demo and cp -R of matching objects. Daily hashes 6247d02c, a22acb5e, ab77f4ac. Original lock SHA256 c1fcbd0a675d56982755d325f63477a35329e05085ea8c59cb4dfc0515f18408. Paper code 7f845c51, dependencies 81f16092, review 76e2e42e, XNYS 4.13.4.

Baseline make test passed 168 with one Starlette warning. uv add installed websockets 16.1.1 and pyarrow 25.0.1. Preserve original M2 and M3 engines.

## P5-01 · passed locally

app/integrations/policy.py, MODE=test DATABASE_URL=$TEST_DATABASE_URL .venv/bin/pytest -q tests/test_provider_policy.py (9). Typed operations with separate simulated grants. No environment supplies a live grant.

## P5-02 · passed locally

008, integrations/gateway.py and peer.py. With MODE=test and DATABASE_URL=$TEST_DATABASE_URL, .venv/bin/alembic upgrade head and .venv/bin/pytest -q tests/test_provider*.py passed 19. Last slot, cooldown, auth, stale lease, immutable cache and invalid/oversize/encoded responses exercised.

## P5-03 · passed locally

Same test command with tests/test_adapters.py added (34). Market.fetch now shared. Live retains the connected role and aggregate throttle but release() denies worker, smoke and direct reads. Its original HTTPX capture test replaces that hold only alongside its mocked stream. Synthetic SEC history, delayed amendment, split, scoped denial, retry and early close feed the daily service through integrations/disclosures.py and story.py.

## P5-04 · passed locally on scripted coverage

.venv/bin/pytest -q tests/test_provider_alpaca.py tests/test_stream.py passed 63. Fixed the daily test sample's accidental 00:30 timestamp after its first rejection. integrations/alpaca.py and tape.py, stream/wire.py and recovery.py. Loopback socket, duplicate, revision, resubscription, two-page overlapping repair, denied second page, missing bar, conflicting overlap and fabricated empty. Production metadata is request-scoped, independent truth required for promotion. M4 fixture recovery retains its own reservation path.

## P5-05 · passed locally

.venv/bin/pytest -q tests/test_provider_fred.py (4). integrations/fred.py retains exact decimals and missing values, separately tests synthetic February/March visibility and April reconstruction. No actual earlier retrieval is claimed.

## P5-06 · passed locally

.venv/bin/pytest -q tests/test_provider_files.py (10). integrations/files.py validates text columns, canonicalizes nine rows, binds a preview to input, manifest and head, and uses paper.routes.package and journal.collect. Three provenance rows point at one private dataset. Revision conflict, bad files, stale token and correction checked.

## P5-07 · local workflow passed, packaged image unverified

See the [walkthrough](../README.md#try-the-offline-provider-workflow), [operations and schema](operations.md#offline-provider-workflow), [gateway](../services/api/app/integrations/gateway.py), [CLI](../services/api/app/integrations/cli.py) and [migration](../services/api/migrations/versions/008_providers.py). The slice counts above are intermediate checkpoints. The final totals below include additional hardening.

```sh
# From the repository root with PostgreSQL 16 binaries, uv, Node 24 and pnpm 11.25.0 on PATH
make setup
make provider-doctor
make provider-local
```

The doctor is configuration-only. No keys are expected. The local runner uses a separate generated database password and a new private directory on every run. On this Mac it ran without Compose or any existing service. It compared the complete JSON with a second process under PostgreSQL read-only defaults before stopping the cluster. For repeated inspection, use the persistent setup in operations. A sealed demo is intentionally separate from ongoing imports.

| Source and checks | Local result and consuming path | Missing activation evidence |
|---|---|---|
| SEC · test_provider_daily.py and test_adapters.py | Local HTTP identification, older page, company facts, pending notice, matching Q2 and original plus amended accession. M1 capture, compare, report replay and correction link retained −10%, pending, +2% (12 points). | Real identification, rights, archive availability, taxonomy and aggregate fair access across applications. |
| Tiingo · test_provider_daily.py | Local HTTP token header, overlap and explicit range, 503 retry, scoped denial, early close and missing pair. Raw 100/51 and adjusted 50/51 give +2% adjusted. No payment inferred. | Account allocation, adjustment history, action timing, permitted private retention and display. |
| Alpaca · test_provider_alpaca.py and test_stream.py | Loopback WebSocket auth and resubscription, bars and updatedBars, real HTTP 1Day and 1Min pagination. M4 capture accepted the original −2% and linked −0.5% withdrawal exactly once each. One complete repair through 13:38 UTC. The simulation records its final disconnect. A separate missed crossing was reconstructed silently. A live tail changing during page one blocked FABX while LAB0 stayed healthy. The access test advanced the test ledger past cooldown and fetched both pages again. | IEX rights, recent access delays, cross-process limits, live liveness, confirmation of no-trade intervals and independent revision history. |
| FRED · test_provider_fred.py | Local HTTP key isolation, count/offset pagination, original decimal strings and missing marker. CLI shows two January windows and a rate sample. Synthetic as-of assertions distinguish retained and reconstructed history. | Release timestamps, source terms, units, actual freshness and vintage completeness. |
| Private files · test_provider_files.py | CLI examples, preview and confirmation repeated separately for CSV, JSON and Parquet. SQL returned three source rows and one dataset. Canonical digest `6b0f4a2308638ecbd37dc3caf038fd59e4256fa6253e3fdfe50dccc9975affd6`. Read through paper history with no trial. | Owner must establish rights, instrument continuity and action evidence before any non-fictional use. |
| Control plane · test_provider_{policy,gateway,demo,context}.py | Fake strict-free and budgeted peers, purpose and entitlement, contested slot, rollback, ambiguous reservation, timeout injection, transient circuit and probe, revocation, cache isolation, takeover and corruption. Provider readiness uses the owner API and the same status model as CLI. | No real grants or payment paths. Network release requires a separate code and evidence review. |

### Reproduction and regression record

The primary PostgreSQL cluster used this environment with empty disposable databases. The pre-existing service on 55439 was left alone. The first sandbox initdb could not allocate shared memory. The authorized local run used 56985. Each non-test branch used a separate OBJECTS path and DATABASE_URL. Test and browser databases are destructive fixtures.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:/opt/homebrew/opt/postgresql@16/bin:$PATH"
export PGHOST=127.0.0.1 PGPORT=56985 PGUSER=postgres LOCAL_PORT=56985 MODE=demo CHROME=1
export HOME5="$PWD/.private/phase5" BASE=postgresql+psycopg://postgres@127.0.0.1:56985
export TEST_DATABASE_URL=$BASE/research_test BROWSER_DATABASE_URL=$BASE/research_browser_demo BROWSER_OBJECTS=$HOME5/browser
unset SEC_ID TIINGO_TOKEN APCA_API_KEY_ID APCA_API_SECRET_KEY FRED_API_KEY HOSTED K_SERVICE MAIL_KEY
# For each fresh branch set d to the name in the table and run once
createdb "$d"
export DATABASE_URL=$BASE/$d OBJECTS=$HOME5/$d RESTORE_SOURCE=$d
mkdir -m 700 "$OBJECTS"
```

| Commands | Result |
|---|---|
| `make setup`, `make migrate`, `make schema`, copy schema.ts, `make schema`, `cmp`, `make check` | Locked Python and web setup passed. No regeneration drift. Ruff, formatting, mypy across 68 application files, ESLint, TypeScript and Vite passed. |
| `make provider-test`, `make test` | 60 focused and 228 total passed. One existing Starlette TestClient deprecation warning. pytest-socket remains active. The walkthrough also rejects foreign DNS resolution, checks logs, SQL and objects for dummy credentials and refuses peer creation on replay. |
| `CHROME=1 make e2e` | 22 passed, 11 each on desktop and 390×844 mobile emulation, including the two new provider panel journeys. The panel test rejected foreign requests and checked width. No physical device or screen reader test. |
| final_provider_demo · `make migrate`, `make provider-demo` twice, `PGOPTIONS="-c default_transaction_read_only=on" make provider-verify`, `cmp`, `make verify restore` | Equal JSON. 19 local transport attempts including one retry, nine evidence objects, 19 stream receipts, two accepted effects and one repaired overlap. General verification now checks the sealed provider inventory on restore. |
| daily_demo · `make demo` twice, `make tick replay paper-demo`, `make paper-demo STEP=correct`, `make paper-demo STEP=close`, `make paper-verify verify restore` | Daily replay and isolated restore passed, nine objects and five paper runs. |
| weekly_demo · `make investigation-demo`, `make investigation-demo STEP=catchup`, `make investigation-verify`, `make stream-demo STEP=capture`, `make stream-demo STEP=correction`, `make stream-verify verify restore` | 11 objects, five paper runs, 62 review streams and 11 stream receipts. The fictional dollar discrepancy remains visible. |
| gaps_demo · `make stream-demo STEP=opening`, then disconnected, denied, recovered and fresh separately, `make stream-verify` | 43 receipts, two historical suppressions, one quiet-hours suppression, five healthy fictional names at the last check. The M4 receipt, projection and delivery code did not change. No latency rerun or new latency claim. |
| import_demo · `make migrate provider-examples`, `.venv/bin/python -m app.integrations.cli import --manifest ... --file ...` then the same with `--confirm` and the returned token for each file, `PROVIDER_ALPACA=disabled .venv/bin/python -m app.integrations.cli doctor --workspace` | CLI confirmation returned the same UUID three times. Disabled profile was inspectable. See operations for literal paths. |

### Upgrade, rollback and packaging

- Reproduced the older CI seed on ci_demo. In services/api, ran `.venv/bin/alembic upgrade 003`, `.venv/bin/python -m app.cli seed quiet`, `.venv/bin/alembic upgrade 004`, `.venv/bin/python -m app.cli paper-demo` and `.venv/bin/python -m app.cli paper-verify`. Root `make migrate verify` then passed with 11 objects, three paper runs and complete, partial and complete daily issues.
- Searched the data-only `pg_dump -Fp -a final_provider_demo` output for all five distinctive peer identities. No matches. PostgreSQL warned about self-referencing foreign keys for data-only restoration. Restore drills used complete custom dumps. No constraints were disabled.

- Restored the same stopped 007 snapshot twice with `pg_restore -e -d "$d" "$HOME5/007.dump"` and separate copies of 007objects. Ran `uv sync --locked --directory "$HOME5/services/api"` on the archived checkout, then `PGOPTIONS="-c default_transaction_read_only=on" make verify` on rollback_demo there. All original counts and daily hashes matched.
- On upgrade_demo, `make migrate` applied 008. `make verify` **failed as expected** after verifying 11 objects with the pinned-engine warning. New paper dependency digest starts 967c77af and review code 47fc9316. No paper code change. `make stream-verify` passed 11 receipts. Compared sorted `select to_jsonb(t)::text from TABLE t order by 1` outputs with cmp for report, evidence, version, thesis, trial, decision, paper_run, paper_result, review_event, stream_input, stream_alert and workspace. All 12 matched. `diff -qr` found no object changes. Keep old M2 and M3 history with the original binary. General replay includes these checks, even when inspecting daily history in a mixed workspace.
- In an empty source copy with only the Docker Python allowlist, migrations, pyproject, uv.lock, alembic.ini and built dist, `uv sync --locked --no-dev` passed. Ran the [CI imports](../.github/workflows/quality.yml) under HOSTED=1 MODE=connected without starting an application. Alembic reported 008, bundle present, all three in-memory readers agreed. This is native macOS evidence. Docker was unavailable, so Linux wheel installation and the final `docker run --rm --network none` remain **unverified**. CI retains all prior checks and now runs provider replay, restore and the offline image self-check. No remote workflow triggered.
- Inspected `git status --short --untracked-files=all`, `git diff`, `git diff --cached --stat`, `git ls-files --others --exclude-standard` and `git diff --check`. Include the untracked integrations package, 008 migration, tests, browser journey, native script, status and original handoff inputs in any future distribution. No historical review edits. No independent Phase 5 review written.

### Decision and limits

**Engineering passed locally for the synthetic workflow. Distribution remains unverified pending the Docker gate. Operational activation held.** G1 synthetic evidence, G2 captured reports, G3 paper decisions, G4 replay, G5 fictional reconciliation and G6 scripted parity regressions passed within prior limits. No new authorization for connected shadow, live operation, personal portfolios, inference, notifications, strategy promotion, brokerage, deployment or trading. No provider spend or external provider traffic in the workflow. Local resources and installation are outside that statement.

The simulation has one principal per provider per database. Grants and cost units are synthetic. The existing connected M1 interface is dormant and must be reconciled with real account policy before any release. Do not simply remove the guard. Cache expiry ends reuse, while evidence remains private for replay. There is no vendor retention purge, fleet-wide quota service, uninterrupted socket daemon or proof against privileged database modification. Single-flight callers can receive a busy denial. A crashed incomplete demo needs a new isolated run. The private CLI supports trusted raw-action triples only. Phase 6 can use the typed clients, normalized observations, visibility boundaries, request digests, coverage decisions and immutable paper revisions after rights review. A final bar cannot establish unseen intervening corrections. Independent timestamped same-feed evidence remains the main live coverage gap.
