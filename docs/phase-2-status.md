# Phase 2 handoff · Trading Research

> This is the original implementation record. The [independent review](phase-2-review.md) supersedes its gate assessment and documents corrections to eligibility, accounting, promotion and direct command isolation. See [operations](operations.md) for current replay and upgrade limits.

December 30, 2026 UTC · Starting branch main · HEAD `7a52755d2668bb0165f67a18b553de021ec48218` · Alembic 003 → 004

**G3 and G4 passed locally on controlled inputs. Keep connected M2, real-holdings proposals and strategy activation on hold.** No orders, broker sessions, provider downloads, real email, deployments, remote writes or pushes. The owner interface, CLI and test suite all use the same rule, sizing and ledger implementations.

## Decision record

| Gate | Verdict | Basis |
|---|---|---|
| G1 | Unverified | No newer live proof found. In an isolated connected database the SEC command stopped at missing SEC_ID. The ETF command stopped at missing TIINGO_TOKEN. Neither made a provider request. No filing tie, entitled pair, live poll, reconciliation or connected cutoff/restart was demonstrated. |
| G2 | Passed locally with capture | Existing tests and both M1 browser journeys passed. Synthetic watchdog sample 3/3 on time, one correction, no missed cutoffs or expired leases. Live denominator remains 0/0. |
| G3 | Passed locally | D01–D05 below. Only server-generated fictional portfolios can be attached to trials. Real snapshots are reviewable as context. |
| G4 | Passed locally | E01–E03 and E05 below. The evaluation software retained both a rejected strategy and a failed computation. |
| Live history and hosted operation | Unverified | No history entitlement, provider action reconciliation, production freshness, IAP, hosted storage, real delivery, external watchdog or reliability evidence. Docker was unavailable. |
| Strategy eligibility | Failed for the Cycle example | Both drawdown comparisons missed the frozen five-point threshold. No real strategy is eligible. |

I followed the new handoff's explicit exception to the [M1 implementation hold](phase-1-review.md) for isolated engineering only. The connected application omits the entire paper router and the CLI consumer refuses connected mode. A successful future source check alone cannot change that boundary. The three existing untracked handoff files were preserved. There was no AGENTS.md. No owner database or existing demo directory was reset.

The original [push workflow](https://github.com/jasonkli21/trading-platform/actions/runs/52683368822) failed at restore. A newer client emitted transaction_timeout against PostgreSQL 16. CI now installs and selects the version 16 client and seeds 003 before migration. The equivalent native paths passed. A hosted rerun and container build remain unverified.

## Reproduction

The review used macOS arm64, PostgreSQL 16.15, Python 3.12.13, uv 0.11.13, Node 24.24.0, pnpm 11.25.0 and installed Chrome. Run from the repository root. Use an unused port and a new cluster. These commands are for disposable synthetic work only. Local trust permits other users of the machine to connect. Use the authenticated setup in [operations](operations.md) on shared hosts or for private studies.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:/opt/homebrew/opt/postgresql@16/bin:$PATH"
export T="$(mktemp -d)" PGHOST=127.0.0.1 PGUSER=postgres PGPORT=56382 LOCAL_PORT=56382 CHROME=1
export MODE=demo BASE=postgresql+psycopg://postgres@127.0.0.1:56382/research
export DATABASE_URL=${BASE}_demo TEST_DATABASE_URL=${BASE}_test BROWSER_DATABASE_URL=${BASE}_browser_demo
export OBJECTS="$T/objects" BROWSER_OBJECTS="$T/browser-objects"
initdb -D "$T/db" -E UTF8 --locale=C -U postgres -A trust
pg_ctl -D "$T/db" -l "$T/log" -o "-h 127.0.0.1 -k $T -p $PGPORT" start
createdb research_demo
psql -v ON_ERROR_STOP=1 -d postgres -f infra/local.sql
make setup
(cd services/api && .venv/bin/alembic upgrade 003 && .venv/bin/python -m app.cli seed quiet)
psql research_demo -Atc 'select digest from report order by cutoff' > "$T/before"
make migrate
psql research_demo -Atc 'select digest from report order by cutoff' | cmp "$T/before" -
make demo
make tick watchdog replay verify
make schema
cp apps/web/src/schema.ts "$T/contract"
make schema
cmp "$T/contract" apps/web/src/schema.ts
make check
make test
make e2e
make paper-demo
make paper-demo
make api
```

For the original baseline I ran setup, migration, demo, tick, watchdog, replay, verify, tests and checks before adding 004. The original Chrome journeys used a git archive of HEAD with isolated object storage. I advanced through partial and quiet before the populated upgrade. **42 baseline backend tests and two browser journeys passed.** The same upgrade was also rehearsed in a separate CI-style workspace with just the corrected brief.

The independent connected preflight used the following commands in a subshell. Only run with authorization for the named providers. No identity or token is embedded here.

```sh
(
  export MODE=connected DATABASE_URL=${BASE}_connected OBJECTS="$T/connected"
  make migrate
  make smoke SOURCE=sec
  make smoke SOURCE=etf
)
```

### Owner walkthrough

1. Open [Today](http://127.0.0.1:8000). The paper clock is separate from the dated August research. Open Decisions. Inspect October 30, 2026, 97 vs 100, the 80/10/10 weights and the $5,000 indicated sale and purchase. The estimated $5 total cost reduces proceeds to $4,997.50 after the sale fee. Dividing by 1.0005 and rounding down to six fractional units funds $4,995.0024 of bills. The small positive cash remainder is intentional.
2. Preview 12%. Inspect the $4,000 shift and record the resize. The original stays at 10%. In another shell with the same variables run the following. The close step imports the Monday bar after the session. Inspect Portfolio → Paper portfolios → Discretionary and compare the open model, delayed model, and both fixed mixes. The actual paper amounts reflect repricing at execution.
3. In Experiments inspect Cycle, the fixed alternatives, the scripted historical decisions, the 18 sensitivity cells and the failed child. Replay offline. For the correction branch start a fresh disposable workspace and run `make paper-demo STEP=correct` before the close step. The corrected 107 vs 101 gives 80/20/0, a hold on unchanged starting holdings. Try a stale tab or leave the original unanswered through close.

```sh
REPORTS=off make paper-tick
make paper-demo STEP=close
make paper-verify
PGOPTIONS="-c default_transaction_read_only=on" make replay verify
# Stop the API and other writers before backup.
make restore
git diff --check
pg_ctl -D "$T/db" stop
```

The verification run recorded the resize via the authenticated loopback test client. Playwright separately performed it in the production build. The dump/restore verified **five completed paper runs, 11 M1 evidence objects and all three original artifacts** in a new read-only database. A separate quarantine drill aged every referenced paper object and one deliberate orphan. Only the orphan moved. Referenced files had no group or other permissions, and all five runs replayed read-only afterward. Original artifact digests were identical before migration, after migration and after restore. New workspaces have different M1 identifiers.

| Original | SHA-256 |
|---|---|
| August 4 complete | `35c59a2b075ff220db198261d91ad0815a7b2240d8d26bff43e8fbdff5669946` |
| August 5 partial | `57435c87e6bdc25c9f4f9730c3f31219a90b343486b3b882e7560e7885cc2f52` |
| August 6 quiet | `0e558baaca70ed6cb6799fefbe27fbcb30ebd6cfd326cdd1a4726321653506bb` |
| Cycle five-path ledger | `0460bef40ba462fa875ff85d51d493831f2ef9f73612767b53129b4d1fbcb06b` |

## Verification by requirement

**67 backend tests passed** against PostgreSQL with pytest-socket blocking external Python sockets. **Four Playwright journeys passed** with local routing at 1360 × 960 and 390 × 844. Ruff checks and formatting, mypy over 27 application modules, ESLint, TypeScript, Vite, repeated byte-identical schema generation, shell syntax and git whitespace checks passed. The existing Starlette TestClient deprecation warning remains. A rerun exposed intermittent validation focus before React committed the alert. The UI now moves focus after render. The [browser tests](../apps/web/e2e/owner.spec.ts) regenerate synthetic screenshots under ignored test-results. Inspection led to visible expiry on mobile, corrected dataset feedback and better table sizing and keyboard focus on the new snapshot preview. Mobile is Chrome emulation. No physical-device or screen-reader audit.

| ID | Verdict | Controlled checks |
|---|---|---|
| D01 | Passed | Invalid marks, totals, currency, duplicates, future dates, required activity, prior head conflicts and retry behavior. Browser file preview, long ticker, negative commitment, fictional setup and confirmation. |
| D02 | Passed | Increase, reduction, bills exit, equal levels, hold, research watch, pending, missing month, stale snapshot and required overlap block. |
| D03 | Passed | Exact funded reference calculation, constraints, pending sale, strict cash mode, both price bases, input dates, DST open at 14:30 UTC and deadline at 21:00 UTC. |
| D04 | Passed | Preview, resize, follow, skip, defer and ignore on independent paths. One winner in a concurrent race. A review writes a journal entry only. |
| D05 | Passed | Conflicting keys, version mismatch, correction and replacement, new confirmed head, expiry, suspension, stale browser and a correction during outage. |
| E01 | Passed | Immutable trial and parent, explicit thresholds, overlapping held-out refusal within a stream, retained failure and completed rejection. |
| E02 | Passed | Strictly later open, delayed close, extra session, future perturbation, action entitlement before trades, settlement, linked adjustment, late signals and flow neutrality. |
| E03 | Passed | Five separate books, unique cost and timing combinations, flat-price deposit, split, reconciliation failure, restart, stale token, missing or changed content and recomputation of decisions, postings and metrics. |
| E05 | Passed locally | Rejected promotion without evidence, controlled reconstructed qualifying study followed by shadow and paper, suspension during computation, reviewed resumption, retirement and manual-stage denial. The positive test is a generated stress input. |

See [journal and worker tests](../services/api/tests/test_paper.py), [arithmetic tests](../services/api/tests/test_simulation.py), [M1 worker regressions](../services/api/tests/test_worker.py) and [independent M1 probes](../services/api/tests/test_review.py). Existing late cutoff, duplicate worker, amended filing, partial, quiet, retry, uncertain send and authorization checks ran in the full suite.

## Assumptions and limits

- [Revision 004](../services/api/migrations/versions/004_paper.py) keeps one owner per database. M2 uses a marker per input instead of sharing M1's timestamp prefix. A separate committed read bounds availability using the database clock or explicit paper scenario time. Backdated holdings alone cannot qualify. The held-transaction test demonstrates this without live access.
- Private normalized objects are content-addressed. PostgreSQL owns revision ancestry, job keys, proposals, decisions, manifests, summaries and result pointers. The five event streams are immutable arrays in one atomic result object per run. A fenced publication can expose the entire run only once. A crash may leave an unreferenced object for offline quarantine. This trades row-level ledger queries for bounded whole-run reads and deterministic recomputation. It is intended for a small private workspace.
- Each forward revision freezes its cards and confirmed choices. A corrected input cancels unexecuted work before expiry even when the worker is offline. Economic history keeps the first recorded raw prices and events. Later paid distribution differences require explicit linked adjustments. A restated raw history needs a separate comparison. Read-only replay checks stored inputs, original eligibility, sizing, decisions, ledger and metric digests. The source and lockfile identities must match. Preserve the matching code version with backups.
- The [rule](../services/api/app/paper/rules.py) uses decimal levels, six-place units rounded toward zero, direct target caps and a 110% gross turnover cap. Same-event netting is a modeling choice. Strict sales settle next session and unmatched purchases wait for another rebalance. Pending values reserve capacity. The simulator refuses unresolved pending or unsettled opening activity. There is no inferred settlement, shorting, leverage or look-through model.
- [Simulation](../services/api/app/paper/simulation.py) applies entitlements, due amounts, splits, raw fills and close marks. End-of-session deposits enter the next return denominator. Withdrawals and intra-session paths are unsupported. Fees represent all modeled per-side friction. Actual market movement comes from the later raw price. No taxes, spread decomposition, volume constraints, or observed trading behavior. The discretionary historical script skips every third eligible opportunity. The forward close proxy requires an effective choice before that close.
- The long synthetic history spans 1,464 sessions from January 4, 2021 to October 30, 2026. It includes nine warm-up month-ends in cash, 61 eligible signals, 60 model rebalances, a split, a distribution and a $1,000 deposit. Daily chain-linked net return was 50.83%, annualized growth 7.34%, annualized volatility 1.52%, worst drawdown 9.24%, longest recovery interval underwater 112 sessions, cumulative gross turnover 367.36% of average equity and costs $114.28. Drawdown improvement was slightly negative against fixed 20% and about 1.04 points against fixed 15%. A five-point reduction with at most one point of annual growth loss was required against each. These are deterministic fixture diagnostics only.
- A year of daily returns and at least 12 eligible months are minimum software checks. No economic significance or independent out-of-sample validation follows. The system cannot detect a relabeled export or prior inspection elsewhere. Latest data remains exploratory. Calendar coverage and file limits are explicit in the [operations guide](operations.md#local-paper-research). Refresh practice snapshots for future month-ends. Only a live pilot can establish source coverage, corporate action quality and delivery reliability.

## Fresh review and rollback

Independently recompute the funded legs, compare all five books at an ex-date and a deposit, and challenge the proof with an uncommitted stage change. Interrupt a worker after writing an object and before publishing. Try replay after a later correction and with a missing private object. Check both browser sizes, keyboard use and a stale tab. Verify the hosted CI restore fix on the next authorized push. Before reconsidering connected use, obtain a real SEC filing and comparative tie, entitled consecutive ETF observations, live reconciliation and cutoff/recovery with delivery disabled, independent action and historical checks, and explicit owner approval.

Stop the paper worker, set PAPER=off and restart the API to pause new work. Keep the revision 004 database, objects and matching engine. Restore a paired pre-upgrade backup in a separate workspace if needed. Do not downgrade by dropping history.
