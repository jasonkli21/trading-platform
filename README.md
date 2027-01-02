# Trading Research

A private research inbox and paper decision journal for one owner. Follow an amended filing, challenge it against peers and contrary accounts, then reconcile fictional activity with the paper paths.

## Start the daily dashboard

After setup run `make recommendation-serve` and open [Today](http://127.0.0.1:8000/). Use **Compare options** to inspect the due decision, then **Explore portfolio**. See the [daily guide](docs/dashboard.md) for the phone layout, other workspaces and recovery, and the [Phase 10 independent review](docs/phase-10-review.md) for verification.

### Compare a fictional portfolio decision

Use Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and native PostgreSQL 16 tools on PATH as a regular user. Each launcher creates a private loopback database. No accounts, inference or external services are needed.

```sh
make setup
make recommendation-serve
# Stop with Ctrl-C before starting the independent ending
make recommendation-serve SCENARIO=outcomes
```

Open [Decisions](http://127.0.0.1:8000/#decisions). Expand the $14,000 semiconductor total. The $10,000 CHIPS holding explains only part of it. WORLD contributes another $4,000. Compare the 12% resize and 10% rule, then **Update comparison** and **Confirm paper resize** to keep a fictional receipt. This creates no fill.

For the corrected ending, start a fresh open run. Before confirming, run the printed `advance` command ending in `correct` in a second terminal and reload. Use `expire` instead to test silence. The outcomes launcher separately prepares the scripted 12% decision and matched $49,800 close. See the [walkthrough and calculations](docs/recommendations.md), [operations](docs/operations.md#local-recommendations) and [verification status](docs/phase-9-status.md). External activation stays held.

## Follow a research question

Phase 8 uses fictional evidence only. Use Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and PostgreSQL 16 tools on PATH as a regular user.

```sh
make setup
make analyst-local
make analyst-serve
# After Ctrl-C, use a separate workspace
make analyst-serve SCENARIO=history
```

The local check runs both cases, including synthetic recordings, with no accounts or inference service. The interactive app starts with inference off. In **Research**, compare Meridian Silicon’s original sales decline with the amendment, check the missing peer and open both shipment accounts. In the history scenario, open **Experiments** for the benchmark reversal, insufficient evidence and sealed search. Each launcher retains a private bundle under `.private`.

The two fixtures support local research and inspection. Recorded simulation exercises the shipment disagreement. The other analyst proposal types are exercised by the offline evaluation. External activation remains held. See the [owner guide](docs/analysts.md), [recovery instructions](docs/operations.md#analyst-companions) and [independent review](docs/phase-8-review.md).

## Compare fictional strategies in Experiments

Phase 7 adds local strategy research on the frozen Phase 6 history. Use Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and native PostgreSQL 16 tools on PATH as a regular user. Dependency installation can require network access. The walkthrough uses only loopback afterward, with no keys, accounts or incremental service charges.

```sh
make setup
make strategy-local
```

For the interactive walkthrough run `make strategy-serve` instead of `make strategy-local`. Each starts a fresh private cluster, prepares synthetic data, runs four studies and verifies replay. The interactive command also builds the app and serves [Experiments](http://127.0.0.1:8000/#experiments). Ctrl-C stops the services. Keep the retained `.private` bundle, including the local password, private.

1. Expand **Strategy research**. Select **rotation · reconstructed**. Over the fictional 2023–25 path, the 60-session rule gained 6.16% after costs. The equal CHIP / GRID sleeve gained 5.18%, fixed lower exposure gained 6.44% and the monthly trend gained 6.84%. Review **Cost and delay** and the coverage warning.
2. Open **2022-12-30** under **Follow the ledger**. Compare with equal, open the frozen evidence and inspect the January 3 fills and closing equity. May 31, 2024 shows an order blocked at the next open. The **observed** study lacks historical local confirmations.
3. Select **rotation · search**. Every window missed the complete-coverage threshold in 2024 H1. This search left 2025 sealed. The other studies use the known fixture for exploration. None establishes investment performance.
4. **Fork version**, change a setting, preview, confirm and run. Use **Verify replay** to reproduce a completed study, including after recording rejection. The original monthly trials remain below Strategy research.

Use migration 011 with the matching source and private objects. Local use is limited to fictional research. See the [strategy conventions and worked example](docs/strategies.md), [persistent workflow and recovery](docs/operations.md#strategy-research), [Phase 7 plan](docs/TRADING_PHASE_7_IMPLEMENTATION.md) and [independent review and gate verdicts](docs/phase-7-review.md).

## Explore a historical decision

Phase 6 runs locally on fictional US issuers and funds. It needs Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and native PostgreSQL 16 tools on PATH. Run as a regular user. There are no keys, accounts or incremental provider charges.

```sh
make setup
make history-local
```

For the interactive version run `make history-serve`. Open [Markets](http://127.0.0.1:8000/#markets) for **Data history**. Pin NOVA's original sales comparison, then choose **Pending**, **Amended** and **Restated**. Look for −10%, a blocked comparison, +2% and −15%. Open the dated filing to inspect its comparative. **Missing** blocks NOVA's rolling return. **Repaired** restores it. Freeze the view, select **Inspect frozen snapshot** to reopen its original cutoff and evidence, and preview the separate WORLD / CHIP / BILL paper dataset. The prepared exploratory trial appears in Experiments.

Each command creates a separate private cluster. The noninteractive command stops it after verification. Ctrl-C ends the interactive session. Use the [operating instructions](docs/operations.md#historical-research) for persistent workspaces, [metric and reader contract](docs/history.md) for calculations and [independent Phase 6 review](docs/phase-6-review.md) for gate verdicts and limits. External access, distribution and activation remain held.

## Try the offline provider workflow

**Phase 5 is for isolated local verification. External activation remains held.** No provider accounts, keys or broker login are needed. Use the complete working tree, Python 3.12 via uv, Node 24, pnpm 11.25.0 and Make. With native PostgreSQL 16 tools on PATH, run as a regular user from the repository root.

```sh
make setup
make provider-doctor
make provider-local
```

The doctor prints JSON without contacting a database or provider. Missing credentials are expected. The last command starts a new private PostgreSQL cluster on loopback, migrates to 011, runs the real clients against temporary local peers, compares the result with read-only replay and stops the cluster. Each run retains its own private bundle under `.private`. Dependency installation may require internet access. The walkthrough needs only loopback and incurs $0 in provider charges.

Look for −10% → pending → +2% revenue, raw $100 → $51 and adjusted $50 → $51, one −2% alert followed by its withdrawal, one repaired interval, January values 3.1 and 2.9, and three file formats sharing one dataset digest. The simulated feed stops after verification. Real publication times and intervening market revisions remain unknown.

For Settings and repeated inspections on the existing Compose stack, use a new database and private object root once. Leave keys, hosted flags and provider overrides unset.

```sh
docker compose up -d --wait db
docker compose exec db createdb -U postgres provider_demo
export MODE=demo DATABASE_URL=postgresql+psycopg://postgres:local@127.0.0.1:55439/provider_demo
export OBJECTS="$PWD/.private/provider" RESTORE_SOURCE=provider_demo
make migrate provider-demo
make provider-verify
make build api
```

Open [Settings](http://127.0.0.1:8000/#settings) and expand **Provider readiness**. Inspect the dated issue in Reports and the dataset in Experiments. Rerun `make provider-demo` against the same completed workspace to verify it without new requests. `make provider-test` uses the separate disposable research_test database. See [operations](docs/operations.md#offline-provider-workflow) for file import, rights, failures and upgrade instructions and the [independent Phase 5 review](docs/phase-5-review.md) for fixes, verification limits and release holds.

**Before upgrading** stop all writers and preserve a complete source, lockfile, database and private object backup. The new lockfile changes paper identity. Replay existing 007 paper and review histories with their matching build. Start new studies in separate workspaces.

**Phase 3 is isolated practice only.** See the [independent review](docs/phase-3-review.md), [implementation handoff](docs/phase-3-status.md) and [M2 release hold](docs/phase-2-review.md). Migrate a copy to 011 with a matched backup before restarting the API and workers. Preserve existing 005 review histories with their original code and lockfile. Start the hardened walkthrough in a fresh workspace. Connected and hosted servers omit the paper and review APIs. Real accounts, external inference, real broker sessions and strategy activation remain held.

## Try a simulated alert

**Phase 4 is approved for isolated fictional use only.** See the [independent review and holds](docs/phase-4-review.md). Use the complete source and the matching migrations. The final Docker runtime remains unverified locally. The collector accepts fictional protocol messages only. The feature starts disabled. It uses the existing local stack, with $0 incremental provider cost and no credentials.

After `make setup`, use an empty, disposable PostgreSQL 16 database. With the Compose database already running, use the following commands from the repository root.

```sh
docker compose exec db createdb -U postgres alerts_demo
export MODE=demo DATABASE_URL=postgresql+psycopg://postgres:local@127.0.0.1:55439/alerts_demo
export OBJECTS="$PWD/.private/alerts" RESTORE_SOURCE=alerts_demo
mkdir -p -m 700 "$OBJECTS"
make demo STAGE=brief
make stream-demo STEP=opening
make build api
```

Open [Settings](http://127.0.0.1:8000/#settings). Choose **Foreground browser**, uncheck **Quiet hours** and save alerts. The example starts during Pacific quiet hours. Keep [Today](http://127.0.0.1:8000/) visible. In a second terminal with the same exports run each step separately.

```sh
make stream-demo STEP=crossing
# Open the alert and inspect six closes. Close the record before continuing.
make stream-demo STEP=correction
# Follow Earlier version back to the original.
make demo STAGE=amending
make stream-demo STEP=filing
make demo STAGE=corrected
make stream-demo STEP=filing
make stream-verify
```

FABX falls from $100 to $98. A repeat is silent. The revised $99.50 close withdraws the original. The pending filing remains uncertain until the verified change from −10% to +2%. **Stop immediately** in Settings cancels pending interruptions. A closed or hidden browser receives no banner. The history remains available. No part of this demonstration gives trading authority.

The [operating guide](docs/operations.md#local-immediate-alerts) covers shadow, capture, independent consumer, disconnect, denied history, overflow, close audit, performance and rollback. Use a separate workspace for each branch. Resetting a demo also clears all stream history and policies.

## Open a Saturday review

Use the toolchain below and an **empty, disposable** PostgreSQL 16 database. This scenario includes the daily story. Run it separately from the older standalone demos. With the local stack installed it needs no provider keys, subscription, remote worker or paid inference.

```sh
# Local Compose example after starting db and running make setup
docker compose exec db createdb -U postgres weekly_demo
export MODE=demo DATABASE_URL=postgresql+psycopg://postgres:local@127.0.0.1:55439/weekly_demo
export OBJECTS="$PWD/.private/weekly" RESTORE_SOURCE=weekly_demo
make investigation-demo
make investigation-verify verify build
make api
```

Open [Reports](http://127.0.0.1:8000/#reports). The August 8 issue shows why a revenue decline became growth and why the supply question remains open. In **Research**, inspect the two dated results. Open **Discover** for the separate queue. In **Paper trading**, expand the $52 difference and inspect the unresolved $1 paper discrepancy. **Settings** shows the deterministic fallback.

Run `make investigation-demo STEP=correction`, then `STEP=restored` and `STEP=catchup` in a terminal with the same exports, refreshing between steps. Select earlier issues in Reports. For hands-on entry, start a separate fresh demo at `make investigation-demo STEP=missing`. Follow [the activity and restore guide](docs/operations.md#isolated-weekly-review). Never import real fills.

## Run the synthetic demo

Use Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and PostgreSQL 16. The Compose option provides Postgres. Run from this directory. All web dependencies, including fonts, are local after installation.

```sh
docker compose up -d --wait db
make setup
make demo
make build
make api
```

Open [Today](http://127.0.0.1:8000). Run `make worker` in a second terminal to process channel tests. For a single pass use `make tick`. On a machine already running the review cluster, skip Compose. The [status file](docs/phase-1-status.md) includes the native Postgres path and the Node path used on this Mac.

- **Today** links to the original daily brief at the August 4 Pacific cutoff. Open the correction and compare −10% with +2%. Follow the linked dollar amounts to the two revisions.
- **Watchlist** shows the issuer and peers. **Research** has the related ETF and evidence timeline. Change the question, pause it or inspect an earlier version.
- **Settings** shows last checks, gaps and delivery history. Test channel queues a private local capture. No mail credentials are needed.

The demo clock advances only through explicit stages. To step through from a **disposable** demo database, stop both workers and run the following commands individually. Refresh the page after each step. Reset clears every question, report, snapshot, review, activity record and paper trial in that demo database. It refuses test and connected workspaces.

```sh
make reset-demo
make demo STAGE=pending
make demo STAGE=verified
make demo STAGE=repeat
make demo STAGE=brief
make demo STAGE=amending
make demo STAGE=corrected
make demo STAGE=partial
make demo STAGE=recovered
make demo STAGE=quiet
make replay
```

For first-run setup, stop after reset and open Today. A connected workspace starts empty. The [connected setup](docs/operations.md#connected-local-operation) documents the separate M1 preflight. The connected pilot remains on hold. Never put provider credentials into the frontend.

## Review a fictional decision

Use a disposable local demo workspace with the built API running. The paper clock is separate from the August M1 brief. Run these commands individually from the repository root.

```sh
make paper-demo
# Review Decisions, preview a 12% sector target, then record the resize.
make paper-tick
make paper-demo STEP=close
make paper-verify
```

- **Today** links to the October 30 review. **Decisions** separates the $5,000 target shift from the funded purchase. Inspect the ten levels and the pending commitments before responding. A choice writes only to the journal.
- **Portfolio** shows the practice snapshot. After the close step, compare the five paths under Paper portfolios. The resized path trades at the simulated Monday close. The trend model trades at the open.
- **Experiments** opens the longer Cycle study. Compare both controls, check the rejection, inspect individual ledger events and replay offline. The failed child deliberately requires missing overlap data.
- To exercise a correction, use a fresh demo and run `make paper-demo STEP=correct` **before** the close step. Refresh Decisions. The new mean is 101 and the older card remains readable.

For personal offline research use a separate, unseeded demo database with a private object directory and the running clock. Use `make paper-worker` separately from the research worker. Download JSON examples in Portfolio and Experiments. See [the input contract](docs/operations.md#local-paper-research) before uploading. Stop the paper worker and restart the API with `PAPER=off` to pause writes. Resetting the demo also clears paper history.

## Development and verification

```sh
make migrate                 # Alembic upgrade head for current mode
make schema                  # regenerate apps/web/src/schema.ts
make check                   # Ruff, mypy, ESLint, TypeScript and production build
make strategy-test           # isolated strategy suite, clears research_test
make test                    # disposable research_test only
pnpm --dir apps/web exec playwright install chromium
make e2e                     # resets research_browser_demo, requires web build
make verify                  # all evidence hashes plus every observed replay
make restore                 # local demo dump, isolated restore and verification
make watchdog                # independent schedule and liveness check
```

Run `make web` alongside the API for Vite development. The built application uses one origin. The local database defaults, role settings and directories are described in [.env.example](.env.example). Export overrides in the shell. Make reads environment variables directly. Never check in private objects, database dumps, credentials or provider responses.

## Design and scope

Read the [PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [Phase 1 plan](docs/TRADING_PHASE_1_IMPLEMENTATION.md) and [implementation prompt](prompts/TRADING_PHASE_1_IMPLEMENTATION_PROMPT.md). The Python package in `services/api/app` supports HTTP, CLI, scheduler and worker entry points. One PostgreSQL database per workspace holds versions, claims, work, manifests and delivery state. Content-addressed private storage holds normalized evidence. The React application in `apps/web` consumes the generated API types.

The [Phase 2 plan](docs/TRADING_PHASE_2_IMPLEMENTATION.md) covers the paper workflow. The [Phase 3 plan](docs/TRADING_PHASE_3_IMPLEMENTATION.md) covers bounded research, discovery, the local weekly inbox, fictional fills and the paper exchange. The [Phase 4 plan](docs/TRADING_PHASE_4_IMPLEMENTATION.md) adds synthetic immediate alerts and replay. The [Phase 5 plan](docs/TRADING_PHASE_5_IMPLEMENTATION.md) covers offline provider protocols. The [Phase 6 plan](docs/TRADING_PHASE_6_IMPLEMENTATION.md) adds historical research and the [Phase 7 plan](docs/TRADING_PHASE_7_IMPLEMENTATION.md) extends Experiments with frozen strategy studies. Automatic trading remains out of scope.
