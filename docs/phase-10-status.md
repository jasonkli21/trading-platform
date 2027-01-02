# Phase 10 implementation status

Base was local main at `17f3dc7fcf0bb851cdc44c05ab55a1a931e8fdf9`, equal to the reviewed Phase 9 tree and origin/main at inspection. The implementation brief, design and implementation prompt were supplied separately. The later independent review prompt and Sol's verdict are outside this change. The [owner walkthrough](dashboard.md) starts with `make recommendation-serve`. All results here concern fictional local workspaces. Live sources, model quality, actual delivery, deployment, real portfolios, investment value and trading remain on hold.

## What changed and how to find it

The six original hashes still work. New detail links carry a workspace binding. Old numeric links such as `/?explanation=1#decisions`, the Portfolio variant and `/?note=2#research` are relative to the database in use. A bound link fails closed after a reset. Direct entry requires the matching workspace, record type and permissions. The navigation rail and More use the same registry. Ask and Refresh live in the header.

| Destination | Retained task or new entry | Drill-through |
|---|---|---|
| Today | Triage coverage, deadline, changes, inbox and reading | Exact decision, independent proposal, issue, question or setup |
| Reports | Daily brief, original evidence, correction and weekly editions formerly in Today | Cutoff coverage, prior editions, private weekly note and manifest |
| Alerts | Simulated history, filters, acknowledgment and older pages | Selected event, six closes, revision, receipt and Settings |
| Markets | Data history formerly under Research | As-of selectors, ranked tiles, security, sources, pin, freeze and preview |
| Watchlist | Watchlist and issuer controls formerly under Research | Create, edit, pause, resume, versions and monitored questions |
| Research | Dated questions, timeline, follow-ups, analyst runs and investigation | As-known claims, filing fields, contrary passages and note revisions |
| Discover | Prospective screen formerly under Research | Candidate evidence, dismiss, preview, cancel, confirm and effective date |
| Decisions | Recommendations and independent journal | Exact explanation, earlier and replacement records, response and history |
| Portfolio | Exposure, comparison, snapshots, datasets and ledgers | Contributions, shock basis, commitments, trial paths and Decisions |
| Paper trading | Fictional activity and reconciliation previously in Portfolio | Statement revisions, matching, differences, unresolved amounts and sandbox |
| Strategies | Version catalog | Family, parent and frozen experiment |
| Experiments | Strategy and monthly trial workbenches | Preview, register, fork, run, verify, reject, stage, ledger and controlled evidence |
| Settings | Source, provider, spend, delivery, schedules, privacy and incident controls | Health, alert stop, quota examples, retry and local recovery |

Connected M1 keeps only Today, Reports, Watchlist, Research and Settings. In a new empty local connected database, attempts to open all eight restricted hashes returned Unavailable. The initial route and those hash changes made only one API call to Today. No worker ran there. No keys or external provider requests were used.

## Reproduction and evidence

Use a regular user, Python 3.12 via uv, Node 24, pnpm 11.25.0 and native PostgreSQL 16. Run setup with the required packages available. After setup deny outbound traffic except loopback and local sockets. This run used a macOS sandbox profile, offline package managers and the repository's offline hook where applicable. A non-loopback probe was denied. The backend test suite used its own socket guard under the OS fence. The separately requested Git publication is outside application testing.

```sh
make setup
pnpm --dir apps/web exec playwright install chromium
# Use an isolated local cluster and new disposable database names only.
export PGHOST=127.0.0.1 PGUSER=postgres PGPORT=56318
export LOCAL_PORT="$PGPORT" MODE=demo
export TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/research_test"
export BROWSER_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/research_browser_demo"
export BROWSER_OBJECTS="$PWD/.private/p10/browser"
umask 077
mkdir -p "$BROWSER_OBJECTS"
createdb research_test
createdb research_browser_demo
make schema
cp apps/web/openapi.json .private/p10/openapi.first
cp apps/web/src/schema.ts .private/p10/schema.first
make schema
cmp apps/web/openapi.json .private/p10/openapi.first
cmp apps/web/src/schema.ts .private/p10/schema.first
make check
(unset PYTHONPATH && make test)
make e2e
make recommendation-local
make analyst-local
make strategy-local
make history-local
make provider-local
```

Use the ephemeral cluster password privately. The port above is specific to this run. Browser tests reset research_browser_demo. Never target an existing owner database. For interactive checks use the [daily commands](dashboard.md) one at a time. This run reused the already built dist via `make -o build` with the serve targets. The open, corrected, expired and outcomes branches, weekly and historical analyst, market and strategy launchers all started locally and served the production entry. The printed advance script was exercised on separate fresh correct and expire runs. The matched path exercised the same CLI steps in the browser test and the outcomes fixture.

**Matched replay.** Before edits, prepare separate databases with `createdb` using the four names below. Set DATABASE_URL like TEST_DATABASE_URL with the corresponding name, RESTORE_SOURCE to that name and OBJECTS to a new private directory for each. Run each row's commands in order. Save a full custom-format dump and copy its object directory before changing code.

| Workspace | Preparation after creating database | Additional checks after make verify |
|---|---|---|
| weekly_demo | `make investigation-demo analyst-demo paper-demo` then `make recommendation STEP=open` | `make investigation-verify paper-verify analyst-verify recommendation-verify` |
| review_demo | Same preparation then `make investigation-demo STEP=catchup`, `make recommendation STEP=match`, `make recommendation STEP=outcomes` | Same checks |
| brief_demo | `make demo STAGE=brief` then `make stream-demo STEP=opening`, `STEP=crossing`, `STEP=correction` | `make stream-verify` |
| history_demo | `make migrate history-demo strategy-demo analyst-demo` | `make history-verify strategy-verify analyst-verify paper-verify` |

Repeat checks with `PGOPTIONS='-c default_transaction_read_only=on' PAPER=off`. Compare SHA-256 of sorted data-only dump lines excluding backslash directives, plus sorted relative file hashes. All four matched. Run `PAPER=off make restore` separately for each. All four isolated restores verified. Use full dumps for restoration because of circular references. No schema migration, sole head 012, unchanged lockfiles and unchanged Phase 9 inputs, analytics, service and outcomes hashes. Additional denial and conflicting-tab tests restored the open dump into a separate analyst_demo with its own objects. No retained owner data was altered.

Raw evidence is local only under ignored `.private/p10/`. See `plan.md`, `identity`, `prepare`, `check`, `check.log`, per-workspace dump, before and after inventories, original objects, `python2.log`, `e2e2.log`, `endpoints.log`, `market-final.log`, `forward.log`, `anchors.log`, `local.log`, `final-*-local.log`, `package.log`, `conflict.log`, `verify.log` and `markets.log`. Browser captures use before, first, after, final and release prefixes with viewport width and destination. Chart and zoom captures also include `studyPath.png`, `block.png`, `lower.png`, `contributions.png`, `matrix.png`, `enlarged.png`, `lens.png` and `cell.png`. Do not publish this directory. The scripts for local measurement and checks are retained there. Reproduction on another machine uses the commands and UI sequences here.

## Design iterations and measurements

Before the change the weekly story pushed the deadline below the first view. A 13% exploration reverted to 12% when crossing screens. Source navigation reloaded the document, the phone header occupied two tiers and historical numbers were hard to inspect by date. The first pass brought the due item above the fold, restored draft inputs on Back and made confirmation a separate action. Later passes split reports from triage, simplified the phone header, transposed scenario comparisons, added event selectors and deferred long exact tables until opened. A 320 px test at 200% text exposed overlapping navigation and broken amounts. The repeat showed Today and More with labeled stacked values. Reserving space while verifying the historical summary reduced the study shift. Identical checks no longer start an extra recommendation read on mount. Opening a citation deliberately rechecks rights.

Measured in Chromium 161.0.8219.4 headless, macOS 27.0.1 arm64, native PostgreSQL 16.15 and local production assets. For each page use five new 1360 × 960 contexts, each followed by one reload. Wall clock from navigation to visible Practice paper lead or the historical sealed-search statement. At 500 ms later count the document plus resources, JS transfer including headers and layout shifts without recent input. Cold describes a fresh browser context, not a cold database. Values are median / worst. See `perf-before.log` and `perf-polished.log`. The last Markets-only filter patch followed this measurement.

| View | Before ms | After ms | Requests before → after | Layout shift before → after |
|---|---|---|---|---|
| Today cold | 247 / 277 | 141 / 142 | 12 → 8 | .5685 / .5690 → 0 / 0 |
| Today warm | 126 / 252 | 114 / 116 | 12 → 8 | .5054 / .5685 → 0 / 0 |
| Experiments cold | 1351 / 1353 | 1373 / 1412 | 12 → 12 | .2682 / .3309 → .1710 / .1710 |
| Experiments warm | 1334 / 1468 | 1355 / 1365 | 12 → 12 | .2642 / .2696 → .1639 / .1639 |

JS transfer was constant within each sample, 377,436 → 423,385 bytes. Final JS gzip 117.66 → 133.25 kB and CSS gzip 5.05 → 7.18 kB. The chart and dashboard code adds weight. Study verification remains on the read path and has a small median regression. The chart inspector uses local points without requesting replay on pointer movement. Five compact Today → Decisions activations took 6.3 / 11.2 ms to the first frame after the heading changed, excluding the subsequent detail fetch. Measured resource origins were local. Storage checks returned zero local/session entries, caches and service worker registrations. History state contained only an entry handle. No unexpected console errors on successful walks.

Task counts from ready states exclude scrolling and typing. Today to decision took one activation, WORLD detail one disclosure, a visible source amount one button, secondary phone navigation two taps, default preview one update or two including Review response, then a separate confirmation. The replacement has one link to the original. Back restored the open source section, focus and draft. Reset filters is a single action. These are scripted paths, not owner research.

## Verification and gate decisions

`make setup` used frozen dependencies. Installed Chromium during setup. Repeated schema outputs matched byte for byte. `make check` passed Ruff, formatting, mypy, ESLint, TypeScript and Vite. The generated change adds the dashboard, historical series and study mark schemas and paths. The full backend suite passed 345 tests with one Starlette deprecation warning. The full browser run passed 44 tests in 6.8 minutes, 22 per viewport. The subsequent targeted production rerun passed all 20 cases in `pnpm --dir apps/web exec playwright test e2e/analysts.spec.ts e2e/recommendations.spec.ts e2e/owner.spec.ts`. The additional Markets regression initially timed out on a label selector that included the option text. Both viewports passed after targeting the named combobox in `pnpm --dir apps/web exec playwright test e2e/history.spec.ts`.

The first browser run exposed an empty workspace incorrectly labeled historical. Capability now requires a confirmed inventory. The study inspector introduced an event label identical to a ledger disclosure. The replay test targets the disclosure and verifies its returned evidence. The owner suite now injects a failed question POST after list creation and checks one list write. The recommendation suite covers bound URLs, source focus, typed queries, offline recovery, reset and static headers. Historical tests use Markets and check the shared slider, selection, filters and frozen data. Weekly, activity and correction tests enter Reports, Discover or Paper trading. Stream tests follow Alerts while retaining the existing foreground assertions. Provider tests still start in Settings.

| Gate | Local verdict | Basis |
|---|---|---|
| P10-00 | Pass | Matched populated head, locks, signed source and logical contents checked before restore |
| P10-01 | Pass | 13 destinations, scoped links, keyboard return, cold entry, legacy links and connected exclusion |
| P10-02 | Pass | Journal-aware triage, quiet and gap states, corrections, earlier issues, one coordinator, health and controls |
| P10-03 | Pass | Two-step retries, dated revisions, analyst controls, disclosure links, prospective screen |
| P10-04 | Pass for fixtures | Audited series, retained marks, equivalent rows, shared selection and gaps. Defined correlations covered numerically, flat case inspected in UI |
| P10-05 | Pass | Matched and independent journals, edited and default comparisons, final-tick guard, opposing actions and lost replies |
| P10-06 | Pass | Fork and replay, alternate benchmark, blocked date, rejection, cost/delay and sealed search |
| P10-07 | Pass for bounded intents | Local comparisons and typed paraphrases, named controls, unknown benchmark, scope and denial. No general text model |
| P10-08 | Partial | Production Chromium touch, keyboard, zoom and metadata verified. Physical and assistive technology coverage remains open |
| P10-09 | Partial | Local checks, replay, restore and filtered native packaging passed. Linux container and remote CI unverified |

### Independent journeys for Sol

Start a fresh launcher for mutually exclusive endings. Follow the [README](../README.md) exports and explicit stages for the daily and stream examples. Use the same database and private object directory in both terminals for a running branch.

| Journey | Local verdict | Setup, action and observable check |
|---|---|---|
| J01 | Pass | Empty disposable demo, set up monitoring, pause and resume. Use the brief sequence through partial, recovered and quiet. Look for interrupted coverage, 4/4 restored, then no material changes. Disconnect during a draft and reconnect. No stale confirmation |
| J02 | Pass | Run verified, repeat, brief, amending and corrected in order. Open the original in Reports and both dollar fields. $90M / $100M gives −10%, pending blocks replacement, $102M gives +2%, a 12 point change. Earlier brief stays −10% |
| J03 | Pass | Weekly analyst workspace. Compare the local revisions, North Foundry gap and both accounts. Discover → LAB0 → preview, cancel, reopen and confirm. Check effective date and unchanged earlier screen. Owner test covers the partial save, analyst suite a stale boundary |
| J04 | Pass | Fresh brief plus opening. In Settings enable foreground and disable quiet hours, then crossing, duplicate and correction per stream guide. Inspect $100 → $98 and $99.50 withdrawal, hidden tab, suppressed history, stalled reader and recovery. Full suite saw banners at 317 and 354 ms in this run |
| J05 | Pass | Open Practice → Compare options → Explore portfolio → 13 → Update comparison → Review decision → Meridian sources → Back. 28% or $14,000, $4,000 via WORLD, ideal $10,500 on return. No confirmation on remount |
| J06 | Pass | Fresh 12% preview, reason, confirm, reload, match. One receipt and no immediate fill. Simulated change −39.020408 shares, observed sale 40 at $98, no bill purchase. 400 WORLD, 60 CHIPS and $3,920 cash total $49,800. $97 revision yields $49,760 and withholds attribution. Restored $98 matches again. Unchanged total difference zero |
| J07 | Pass | Separate printed correct and expire branches. 97/100 becomes 107/101, hold 20%. Open earlier explanation read-only. The close also creates a pending record. Check the published explanation's expired status independently, without inferring attention or skip |
| J08 | Pass | Two previews of one version sent 12% and 13% from different tabs. One HTTP 200 and one 412, one journal entry. Lost reply plus double click also produced one. On the private clone deny analyst display as in test_verified_context_and_observed and refocus. Note and Ask answer disappear, independent $14,000 remains. PAPER=off allowed a 13% comparison without confirmation. Invalid IDs and workspace reuse rejected |
| J09 | Pass | Markets → NOVA original, pending, amended, restated, missing and repaired. Check −10%, pending, +2%, −15%, gap on 2025-12-30 and repaired quarterly P/E 69.9× for 2025-09-30. Freeze, reopen and inspect a source. Reconstructed 23:00 UTC cutoffs on 2023-02-27 and 2024-05-02 show BEAM as LENS then FUSE. CELL shows suspended May 1 and 2. Check a 60-session selection across FUSE and NOVA |
| J10 | Pass | Historical analyst → Experiments → fixed study. Rotation 6.16% beats equal 5.18% and trails lower 6.44% and trend 6.84%. 35 paired decisions, insufficient evidence. Switch reference to lower. Select May 31, 2024 blocked and open frozen evidence (HTTP 200). Separate observed registration, fork, run, reject and verify via strategy test. No search winner, 2025 protected test sealed |
| J11 | Pass within grammar | Ask about supplier sales and what still disagrees, indirect exposure and keeping 13%, QQQ, an ambiguous rotation benchmark then lower exposure, and the selected withdrawal. Check both note links and old and new alerts. Ask to buy, send or reveal a sealed result. Malformed sizes abstain. Revocation, reset and a single authorized comparison POST verified |
| J12 | Partial | Reopen explicit links, use More, Tab, Escape, Back, reload and focus. Lose local connectivity with an open preview. Verify retry and an empty connected workspace. Browser and storage checks passed. Exhaustive forward navigation, screen reader and physical installed behavior remain unverified |

### Inherited scope and release holds

| Area | Verdict | Evidence and boundary |
|---|---|---|
| G1 · R01–R05 | Partial | R01, R02, R04 and R05 local pass. R03 fixture poll and correction pass, no live entitlement or real read |
| G2 · N01–N03 | Partial | N01 and N03 local issues, replay and recovery pass. N02 capture and preference controls pass. Actual mail delivery held |
| G3 · D01–D05 | Pass locally | Synthetic import, preview, review, expiry, stale holdings and journal concurrency. No real authorization |
| G4 · E01–E03, E05 | Pass locally | Frozen rules, costs, corporate actions, samples, forks, rejected trials and independent stage commands |
| G5 · R06–R07, N04, D06, E04 | Pass locally | Contradictions, prospective discovery, weekly integrity, activity and reconciliation. External broker and real fills unverified |
| G6 · N05 | Partial | Deterministic stream and recovery pass. No live feed, push or external latency claim |
| Phases 5, 6, 7, 8 and 9 | Pass locally | provider-local, history-local, strategy-local, analyst-local and recommendation-local all passed, plus matched replay where applicable |
| Accessibility | Partial | Keyboard, focus, tab order, reduced-motion rules, chart controls, labeled values, touch and text stress checks. No exhaustive contrast or assistive-technology audit and no conformance claim |
| Home Screen | Partial | Manifest and icon MIME responses, neutral URL, loopback, CSP, safe areas and mobile emulation passed. WebKit was unavailable locally. Installed launch, physical iPhone, Safari, VoiceOver and physical software keyboard unverified |
| Restricted paper use | Pass locally | Fictional decision only. Separate later simulation and manual attribution. No order, activation or real holdings |
| Privacy and spend | Pass locally | $0 incremental service spend, no inference or external application calls. Launcher counters unchanged for providers, attempts, delivery and reservations. Existing scripted peer events, recorded analyst examples, deliberate local response and authorized foreground receipts counted separately |
| Replay and restore | Pass | All four populated inventories matched and all four isolated restores passed |
| Packaging | Partial | Docker and Podman unavailable. Copied the .dockerignore allowlist to private roots, used existing locked binaries for tsc --noEmit and vite build, checked identical dist, imported the copied app, checked assets, local schema and Alembic head. Linux image and remote CI unverified |
| Phase 11 offline readiness | Partial | Suitable for further local work and independent review. No inference, delivery, broker, deployment or live investment gate opened |

The summary is a bounded window of 32 trial/session opportunities. Use the journals for detail. In-memory navigation recovery lasts only within the active tab. Local grammar cannot interpret arbitrary tickers, dates or general research prose. Screenshots cover 1360 × 960 and 390 × 844 for all primary destinations with additional 320 × 630, tablet 768 × 1024, short 1280 × 600 and landscape 844 × 390 samples. The long-reason and reduced-height tests approximate keyboard pressure. No physical testing is inferred. The independent review remains separate.
