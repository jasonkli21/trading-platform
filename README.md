# Trading Research

A private research inbox and paper decision journal for one owner. Follow a quarterly revenue question, compare an amendment with the original brief, or test a monthly allocation rule on fictional money. No broker connection, order route or actual fill import.

**Phase 2 is local only.** The [Phase 2 handoff](docs/phase-2-status.md) covers verification and limitations. The [M1 review](docs/phase-1-review.md) still holds connected use pending live provider and recovery evidence. Local demo and test workspaces can use private offline files. Imported holdings are context only. Connected and hosted servers do not mount the paper API. Upgrade through revision 004 and rebuild before restarting services. See [operations](docs/operations.md) for backups, imports, schedules and recovery.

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

- **Today** shows the original daily brief at the August 4 Pacific cutoff. Open the correction and compare −10% with +2%. Follow the linked dollar amounts to the two revisions.
- **Research** shows the issuer, peers, related ETF and evidence timeline. Change the question, pause it or inspect an earlier version.
- **Settings** shows last checks, gaps and delivery history. Test channel queues a private local capture. No mail credentials are needed.

The demo clock advances only through explicit stages. To step through from a **disposable** demo database, stop both workers and run the following commands individually. Refresh the page after each step. Reset clears every question, report, snapshot and paper trial in that demo database. It refuses test and connected workspaces.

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

The [Phase 2 plan](docs/TRADING_PHASE_2_IMPLEMENTATION.md) covers the paper workflow. Model-driven investigations, actual activity, broker simulation, weekly synthesis and streaming remain out of scope.
