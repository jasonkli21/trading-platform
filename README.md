# Trading Research

A private research inbox for one owner. Follow a quarterly revenue question, inspect the filings behind a change and compare today's evidence with the original daily brief. ETF prices are context only. There is no account connection, recommendation engine or order route.

**Phase 1** runs locally. The [independent review](docs/phase-1-review.md) recommends holding connected use and Phase 2 pending live evidence. Existing workspaces need `make migrate` through revision 003 and a rebuilt web app before restarting the API and worker. [Verification and gate status](docs/phase-1-status.md) separates tested behavior from live checks. [Operations](docs/operations.md) covers provider configuration, scheduling, recovery and the hosted pilot.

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

The demo clock advances only through explicit stages. To step through from a **disposable** demo database, stop its worker and run the following commands individually. Refresh the page after each step. Reset clears every question and report in that demo database. It refuses test and connected workspaces.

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

For first-run setup, stop after reset and open Today. A connected workspace starts empty. Use [the connected setup](docs/operations.md#connected-local-operation) for actual monitoring. Never put provider credentials into the frontend.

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

Portfolio imports, trading rules, portfolio simulation, model-driven investigations, weekly synthesis and streaming remain outside M1.
