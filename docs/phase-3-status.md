# Phase 3 implementation handoff · 30 December 2026

**Ready for independent review in a disposable fictional workspace.** The [M2 release hold](phase-2-review.md) remains in force. The [plan](TRADING_PHASE_3_IMPLEMENTATION.md) permits isolated engineering. No new release decision was present. No external data, broker, mail, model or hosted service was used to exercise the application. Incremental provider spend was $0 with the local stack installed.

## Checkpoint zero

The comparison base is `184487907f8934e45b4800dce34fc01cd65a4ee3` on main, Alembic 004. The tracked checkout was clean. The supplied plan and implementation and review prompts accompany the changes. There was no applicable AGENTS.md. The PRD, architecture, prior reviews and M2 paper engine are unchanged.

I used PostgreSQL 16.15 on loopback port 56673, Python 3.12.13, uv 0.11.13, Node 24.24.0, pnpm 11.25.0 and installed Chrome on macOS. Separate databases and private object roots kept legacy, migration, staged review, browser and test data apart. All dates and amounts below concern fixtures. The server was a native disposable cluster. Container build and hosted infrastructure were outside this local run.

Before editing I ran `make setup migrate demo`, `make tick watchdog replay verify`, `make paper-demo`, `make paper-demo STEP=correct`, `make paper-demo STEP=close`, `make paper-verify`, `make demo STAGE=quiet`, `make replay`, `make check test` and `make e2e`. The original −10% became +2%, the incomplete daily retained its gap and the quiet brief replayed. Cycle remained rejected with five paths and 18 sensitivity cells. **79 backend and four browser tests passed**.

## What changed and what passed

[Migration 005](../services/api/migrations/versions/005_review.py) adds separate review history, visibility, reservation and exchange records. Normalized review bodies and revisions stay in PostgreSQL. The existing object store retains daily and paper inputs. [History](../services/api/app/review/history.py) chains hashes and confirms visibility in a later transaction. [Jobs](../services/api/app/review/jobs.py) share the leased queue, freeze inputs, recheck dependencies and replay retained outputs. The code identity includes the paper identity, rules and calendar. Use matching source and lockfile to verify older outputs. Never update a stored digest to fit a newer build.

The [CLI](../services/api/app/cli.py), [API](../services/api/app/http.py), [worker](../services/api/app/worker.py) and migration enforce local boundaries. Connected routes omit the new owner and M2 paper surfaces. Tests cover a resumed API after mode change, stale leases, an amendment during computation, duplicate attempts, concurrent confirmation, late availability and altered citations or history. See [route tests](../services/api/tests/test_review_routes.py) and the suites below. An application guard and a dedicated table within one local database are appropriate for this exercise. They do not establish production identity isolation.

| G5 requirement | Code and tests | Local verdict and observation |
| --- | --- | --- |
| R06 | [Investigation](../services/api/app/review/investigation.py), [targeted documents](../services/api/app/review/targeted.py), [tests](../services/api/tests/test_investigation.py) | Passed for the suppliers study. The original August 4 comparison was $90M against $100M. The August 5 amendment to $102M moved the result by 12 percentage points. Reopening retained the old result. Cobalt rose 4%, Atlas fell 5% and North Foundry was missing. One of two reporting peers declined, with two of three covered. Conflicting shipment accounts remained unresolved. |
| R07 | [Screen](../services/api/app/review/screen.py), [tests](../services/api/tests/test_investigation.py), [browser](../apps/web/e2e/review.spec.ts) | Passed on liquid v1, 12 names across two sectors, August 4–7. I00 / LAB0 qualified exactly at +5% less +2% and had a qualifying 8-K item 2.02. LAB10 qualified on filings alone. Missing, misaligned or incompatible returns stay unavailable. A confirmed addition creates a dated watchlist for subsequent use. Attach a question to monitor it. |
| N04 | [Weekly](../services/api/app/review/weekly.py), [tests](../services/api/tests/test_weekly.py), [Today and Research](../apps/web/src/review.tsx) | Passed in simulated time. August 8 at 16:00 UTC was partial. Two later revisions preserved the original. Catch-up produced 14 distinct Saturdays through November 7 at 17:00 UTC including quiet weeks. Spring and fall intervals tested at 167 and 169 hours. Concurrent ticks and capture retry produced one original intent when opted in. Reports-off suppressed publication. |
| D06 | [Activity](../services/api/app/review/activity.py), [routes](../services/api/app/review/routes.py), [Portfolio](../apps/web/src/activity.tsx), [tests](../services/api/tests/test_observed.py) | Passed for Lab and Practice. Manual entry and CSV v1 share the preview and confirmation path. Equal retries, conflicts, stale revisions, invalid input, unrelated activity, partial allocation, cancellation, reversal and fee amendments are covered. The API returned 409, 412 and 422 where expected. Only the scripted walkthrough supplies the example owner's choices automatically. |
| E04 | [Economics](../services/api/app/review/economics.py), [sandbox](../services/api/app/review/sandbox.py), [observed tests](../services/api/tests/test_observed.py), [exchange tests](../services/api/tests/test_sandbox.py), [forward comparison](../services/api/tests/test_weekly.py) | Passed for the local controls below. Unmatched events, unresolved quantities or statement differences suppress comparisons. Tests also cover a split between fills, entitlement and payment, unsettled sale proceeds and a flat-market deposit. The broker discrepancy stays separate from observed and simulated books. |

### Interpretation limits

The example follows one owner-curated question and a dated synthetic universe. The targeted transport checks approved paths and fixture identities and retrieves previously unseen comparisons and document spans. The study uses stored evidence plus seven fixture requests, with two rounds, eight distinct documents, twelve attempts and 300 seconds as ceilings. Mirrors cannot add an independent vote. The document grammar, relationships, sector proxies, historical eligibility and revision coverage are fixture-specific. No general filing parser, historical market entitlement or causal inference is established.

Weekly windows use the previous scheduled cutoff exclusive through the current cutoff inclusive in America/Los_Angeles. The first issue had zero correct out of one resolved forecast and one pending. The missing filing later became unscorable. Revised flags can overlap. Empty resolved denominators are unavailable. The predictions and independent resolution rule are synthetic. A quiet interval describes the scenario journal only. The clock advances explicitly and a sleeping workstation can miss publication.

### Independent economic checks

Lab starts at $1,000 with a $110 final mark. These are simultaneous alternatives. The selected Lab path follows the model. The skip is hypothetical.

| Path | Cash calculation | Shares | Equity | Difference from model |
| --- | --- | ---: | ---: | ---: |
| Model | 1,000 − 10 × 100 = 0 | 10 | $1,100 | $0 |
| Delayed | 1,000 − 9 × 102 = 82 | 9 | $1,072 | −$28 |
| Skip | 1,000 | 0 | $1,000 | −$100 |
| Observed | 1,000 − 4 × 101 − 2 × 103 − 2 = 388 | 6 | $1,048 | −$52 |

The delayed gap is $10 in quantity and $18 in timing. The observed gap is $40 in quantity, $4 in timing at the respective opens, $6 in execution and $2 in fees. Cancelling four leaves the six filled shares intact. Lab revision 2 missed a fill, revision 3 tied balances but lacked matches, 5 reconciled, 7 showed $1,047 after the F3 fee change and 9 reconciled after F4. No attribution was available at 2, 3 or 7. The separate Practice statement intentionally starts incomplete. The test imports 40 CHIPS sold at $98, links the 12% resize and ties $49,800 against the five actual M2 paths. See the [example row and supported settlement conventions](operations.md#activity-contract-v1).

The explicit local runner records a ten-share intent before a simulated lost acknowledgment. Lookup by the same client ID recovered the order. Two copies of one four-share execution at $100 followed by cancellation of six left $600, four shares and zero open. A reconnect did not resend. The $4 omitted dividend is explained. A further −$1 cash discrepancy remains unresolved by design. Only an injected exchange exercises the paper endpoint contract. No web order endpoint, broker credentials or network transport is provided.

### Optional extraction

[Contracts](../services/api/app/review/extraction.py), [evaluation set](../services/api/tests/fixtures/extraction.json) and [tests](../services/api/tests/test_extraction.py) exercise Groq and Cloudflare Workers AI request formats against recordings. The permitted input is a narrow synthetic public revenue statement. Captured payloads exclude private context and credentials. Gemini stays disabled. No paid route exists. The test policy requires a dedicated free-only allocation, fresh evidence, rights and no overage. Transactional reservations cover simultaneous last-slot requests, timeouts, unknown usage, lower token or neuron budgets and retry hints. Quota refusal still allowed a deterministic weekly issue. A separate test denied live source construction, mail, extraction and fresh retrieval on replay. Provider settings were absent in the demo and no inference reservation was made.

| Hand-labelled fixture categories | Cases | Accepted | Rejected or abstained |
| --- | ---: | ---: | ---: |
| Amendment, mirror, decline | 3 | 3 | 0 |
| Scale, wrong period, wrong direction, wrong amount | 4 | 0 | 4 |
| Ambiguous period, contradiction, zero comparator | 3 | 0 | 3 |
| Injection, unsupported issuer, invented locator | 3 | 0 | 3 |

Coverage was 3/13. Support, numeric value, direction and units each matched 3/3 accepted rows, including a mirror. False acceptance was 0/10. Each category above has one case. This measures the verifier on labelled proposals. Real model accuracy, pricing, data controls, provider quotas and account eligibility are unmeasured.

## Reproduce the checks

Use a disposable PostgreSQL 16 cluster with matching client binaries, an authenticated local postgres role and the [README toolchain](../README.md). The commands assume an otherwise unused instance at the test port. Set PGPORT to your own disposable port if needed. Test and browser fixtures clear their respective databases. Use empty private directories and stop on any creation failure. The clean copy used locked cached dependencies with `UV_OFFLINE=1 npm_config_offline=true make setup`. Provision the dependencies first on a machine without a cache. Omit CHROME for Playwright's installed Chromium.

```sh
set -e
umask 077
unset HOSTED K_SERVICE ROLE MAIL_KEY EMAIL_ENABLED SEC_ID TIINGO_TOKEN REPORTS PAPER
unset GROQ_API_KEY CLOUDFLARE_API_TOKEN GEMINI_API_KEY
export MODE=demo PGHOST=127.0.0.1 PGPORT=56673 PGUSER=postgres CHROME=1
export LOCAL_PORT="$PGPORT"
BASE="postgresql+psycopg://postgres@127.0.0.1:$PGPORT"
D=$(mktemp -d)
createdb review_demo
createdb research_test
createdb research_browser_demo
export DATABASE_URL="$BASE/review_demo" OBJECTS="$D/review" RESTORE_SOURCE=review_demo
export TEST_DATABASE_URL="$BASE/research_test"
export BROWSER_DATABASE_URL="$BASE/research_browser_demo" BROWSER_OBJECTS="$D/browser"
make setup
make schema
cp apps/web/src/schema.ts "$D/schema"
make schema
cmp apps/web/src/schema.ts "$D/schema"
git diff --exit-code -- apps/web/src/schema.ts
make check test
make e2e
make migrate
make investigation-demo STEP=original
make investigation-demo STEP=amended
make investigation-demo STEP=missing
make investigation-demo STEP=unmatched
make investigation-demo STEP=reconciled
make investigation-demo
make investigation-demo
make sandbox-demo
make investigation-demo STEP=correction
make investigation-demo STEP=restored
make investigation-demo STEP=catchup
make investigation-demo STEP=catchup
make investigation-tick tick watchdog
PGOPTIONS="-c default_transaction_read_only=on" make investigation-verify verify replay paper-verify
make restore
```

Use `make api` to inspect [Today](http://127.0.0.1:8000) between stages. Stop writers before restore. The [walkthrough](operations.md#offline-walkthrough) covers a separate interactive import. Rerunning a stage cannot rewind a demo. The two default runs each verified 29 review streams. Both catch-ups verified 51. Read-only verification and a restored copy checked 11 evidence objects, three daily briefs, five paper runs and 51 review streams. The synthetic watchdog showed 3/3 on time, one correction, no missing, overdue or stuck work, and one deliberately blocked child with required fund overlap data unavailable. This is a fixture coverage gap.

The clean installation passed Ruff, formatting, mypy (42 source files), ESLint, TypeScript and Vite. The two schema generations matched. **105 backend tests and eight browser tests passed**. The existing Starlette TestClient deprecation warning remains. The browser suite exercised the daily, paper, weekly and activity journeys at 1360 × 960 and 390 × 844 with touch emulation. I inspected desktop and narrow screenshots. This was one browser engine and no physical phone. The backend suite restricts network access and the new browser journeys deny nonlocal requests.

### Populated upgrade and recovery

For the repeatable migration exercise use the same disposable cluster and shell variables above, with a separate workspace. This also exercises the older 003 visibility upgrade.

```sh
createdb cycle_demo
export DATABASE_URL="$BASE/cycle_demo" OBJECTS="$D/cycle" RESTORE_SOURCE=cycle_demo
(
  cd services/api
  .venv/bin/alembic upgrade 003
  .venv/bin/python -m app.cli seed quiet
  .venv/bin/alembic upgrade 004
  .venv/bin/python -m app.cli paper-demo
  .venv/bin/python -m app.cli paper-verify
)
pg_dump -Fc cycle_demo -f "$D/cycle-004.dump"
cp -R "$OBJECTS" "$D/cycle-004"
make migrate
diff -qr "$D/cycle-004" "$OBJECTS"
make demo
make tick watchdog replay verify
make paper-demo
make paper-demo STEP=correct
make paper-demo STEP=close
make paper-verify restore
```

A second drill used the actual base checkout with an August quiet seed, October Practice resize to 12% and close in upgrade_demo. I retained the 004 dump and object tree, upgraded without reseeding and compared ordered `psql -At` output before and after using `cmp`, plus `diff -qr` on the object directories. The comparison queries were

```sql
select id,cutoff,digest,artifact->>'status' from report order by cutoff;
select digest,choice from decision order by digest;
select id,digest from trial order by id;
select r.id,r.digest,p.digest,p.summary->>'verdict'
from paper_run r left join paper_result p on r.id=p.run order by r.id;
```

Both comparisons were byte-identical. The restored upgrade verified 11 objects, four completed runs and zero review streams. One additional paper run lacked a result in both snapshots. The rejected Cycle result retained five books and 18 distinct sensitivity cells. Sample digests below identify this database only. New UUIDs make independently seeded reports differ.

| Artifact | SHA-256 before and after |
| --- | --- |
| August 4 complete | `8eddfeabc3a6a91eda184ece4e38f4c4c0b3c05a84c16bed247b428cd1e4ab3b` |
| August 5 partial | `b73abac6d7b36b5470bb137fff1b85973d4c96a8c78c50be504a6718345074bf` |
| August 6 quiet | `4576cfc2ef467836325ab52ce18647a4624769326f9960d71b7a88d555ab9265` |
| Resize | `8a8a17b5d01a3990d76aebf1522b792fd44781b1db6f6cdb044b0a1257dba2dd` |
| Cycle paper result | `3ec6915a9e265899acb12dbaab004a9438964b6b7e6a75cdb0c76423dc36fbeb` |

For rollback stop writers and preserve the new state. Restore the pre-upgrade dump and matching object tree to a separate empty local workspace with the base checkout and its lockfile. Verify read-only before switching. See [operations](operations.md#isolated-weekly-review). I restored the pre-upgrade dump into rollback_demo with PostgreSQL 16 pg_restore and compared the same SQL output byte for byte. Using the 1844879 archive, its identical uv.lock and the pre-upgrade objects, read-only verification passed for 11 objects, three briefs and four paper runs. No hosted rollback was attempted.

### Failures found during implementation

- Full paper replay caught a scripted resize at the same instant as an already frozen run. I advanced the scenario clock by one microsecond before deciding, matching the HTTP policy. The catch-up regression now verifies all five runs. The final restore used a fresh seed.
- A record committed across a weekly cutoff could escape both intervals. Confirmation now determines its window. The late-source regression proves inclusion only in the following issue.
- Typed API checks exposed a missing targeted citation digest. Browser checks exposed a collapsed control and manual-to-CSV transition problem. Both journeys passed again after fixes.
- The first [push run](https://github.com/jasonkli21/trading-platform/actions/runs/52824463468) passed through browser and paper verification. The Ubuntu 26.04 runner could not install postgresql-client-16 for the restore drills. CI now pins Ubuntu 24.04 to keep the client major aligned with the database service.
- The [second run](https://github.com/jasonkli21/trading-platform/actions/runs/52824974281) passed both restore drills. Docker then copied host node_modules into the web build, causing pnpm to abort. The image now copies dependency manifests and sources separately, excludes host installation directories and has a network-disabled package check in CI.

## Gate and release decisions

| Gate | Decision | Evidence still needed |
| --- | --- | --- |
| G1 | Unverified, connected use blocked | Identified SEC request with current and comparative filing tie, consecutive entitled ETF sessions on one basis, action and historic membership completeness, connected polling, reconciliation, cutoff and recovery with delivery off. The previously denied smoke was never retried. Follow [operations](operations.md) only with separate authorization and credentials. |
| G2 | Passed locally with capture | Real delivery, hosted identity and storage, independent alarm, hosted restore and 99% reliability remain unverified. Live sample 0/0 gives no rate. |
| G3 | Passed locally | Existing journal and decision restrictions stand. No approval for real activation. |
| G4 | Passed locally | Preserved five paths, sensitivity grid, replay and rejected trial. No qualifying strategy. |
| G5 | R06, R07, N04, D06 and E04 passed within the fictional scope above | Independent review outstanding. No live validation follows from these fixtures. |

| Capability | Implementation recommendation |
| --- | --- |
| Isolated fictional use | Proceed locally with disposable data. |
| Connected research | Hold pending G1, operational evidence and explicit release. |
| Free cloud inference | Hold pending rights, account and model approval, enforceable free-only limits and independent evaluation. |
| Real observed activity | Hold pending real statement controls, privacy, settlement and independent reconciliation review. |
| External broker paper | Hold pending separately verified paper-only identity, infrastructure isolation and approved protocol testing. |
| M4 | Hold pending independent review and explicit gate decisions. No automatic promotion or trading. |

Use the [independent review prompt](../prompts/TRADING_PHASE_3_REVIEW_PROMPT.md) in a fresh session. Inspect `git diff 184487907f8934e45b4800dce34fc01cd65a4ee3..HEAD` at the implementation tip, including the migration, generated client and CI. The independent reviewer owns phase-3-review.md.
