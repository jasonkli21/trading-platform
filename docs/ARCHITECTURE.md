# Trading Research · System architecture

**Design baseline 1.0 · December 29, 2026**  
**Scope** · M1 implementation design and M2–M4 extension points  
**Companion** · [Product requirements and release gates](PRD.md)

## 1. Design decisions

The system maintains an evolving record of investment questions. Source updates trigger research, validated inputs trigger eligible rules, and a separate delivery policy decides when to notify the owner. A report reads a snapshot of that record with a fixed cutoff. Recreating a report must never require a new search or an inference call.

| Decision | Default | Why |
|---|---|---|
| Application boundary | One private, single-owner repository with a modular Python backend and a React web client | Shared domain logic across live monitoring, replay and simulation |
| Runtime | One backend package with API, worker, scheduler and CLI entry points | Separate permissions and resource budgets without separate services per domain |
| Source of truth | PostgreSQL stores revisions, manifests, workflow state and economic ledgers. Private objects hold permitted large payloads. | A dated decision can identify its exact inputs |
| M1 work scheduling | Durable Postgres work queue, leased jobs and a transactional outbox | Works locally and at watchlist scale. Delivery can be retried without repeating financial effects. |
| AI | Optional adapter for bounded retrieval, extraction and synthesis | A failed model cannot change canonical facts, sizing or execution |
| Trading boundary | Separate simulation and observed activity. No production broker-order adapter, real trading secrets or live order route. | Safe manual operation is a complete product mode |

A read-only portfolio import is the integration point with the separate Portfolio Intelligence application. Keep its accounts, tax lots, original transactions and real holdings authoritative there. Trading Research owns investigation histories, hypothetical portfolios, decisions and attribution. Neither application needs access to the other's database. A local reviewed file is sufficient.

### Data flow

```mermaid
flowchart TD
    A["Schedule or stream"] --> B["Source adapters"]
    B --> C["Versioned observations"]
    C --> D["Research jobs"]
    D --> E["Evidence and thesis revisions"]
    E -->|"Bounded follow-up"| D
    C --> F["Features and risk checks"]
    E --> G["Eligible strategy rules"]
    F --> G
    G --> H["Portfolio proposals"]
    H --> I["Decision journal"]
    H --> J["Paper ledgers"]
    E --> K["Report and alert policy"]
    H --> K
    K --> L["Inbox and notifications"]
    I --> M["Evaluation"]
    J --> M
```

Every strategy declares its dependencies. Price-only rules may run during an unrelated document backlog. A filing-dependent strategy waits for verification. Model-generated narratives never sit on the critical path for a time-sensitive price alert.

## 2. Repository and runtime

Use Python 3.12 with `uv`, FastAPI, Pydantic, SQLAlchemy, psycopg and Alembic. Use PostgreSQL 16 locally, React with TypeScript, Vite and pnpm for the web app. Pin compatible dependencies and commit lockfiles when scaffolding. Start with SQL for small datasets. Add Parquet and DuckDB when multi-year replay workloads justify separate analytical files.

| Proposed path | Responsibility | First needed |
|---|---|---|
| `apps/web/` | Private Today, Research and Settings pages, typed API client, later review and experiments | M1 |
| `services/api/app/http/` | Auth, input validation, command endpoints and queries | M1 |
| `services/api/app/core/` | IDs, clocks, calendar interfaces, money, units, shared error types | M1 |
| `services/api/app/ingestion/` | Source cursors, identifier mapping, canonical observations and revisions | M1 |
| `services/api/app/research/` | Question versions, triggers, comparison rules, evidence and follow-ups | M1 |
| `services/api/app/reporting/` | Cutoff manifests, rendering, inbox and delivery policy | M1 |
| `services/api/app/workers/` | Schedule dispatch, leasing, retries, recovery and outbox draining | M1 |
| `services/api/app/adapters/` | Provider clients, private storage, database repositories, mail and model adapters | M1 |
| `services/api/app/strategies/` | Pure feature and signal functions, versioned rules, experiment registry | M2 |
| `services/api/app/portfolio/` | Snapshot imports, constraints, proposals, decisions and observed fills | M2 |
| `services/api/app/simulation/` | Historical clock, fill models, ledgers, benchmarking and evaluation | M2 |
| `services/api/migrations/`, `services/api/tests/` | Schema migration history and domain, adapter, integration and API tests | M1 |
| `fixtures/`, `tests/e2e/` | Synthetic scenarios, expected business results and browser flows | M1 |
| `infra/`, `docs/adr/` | Hosted deployment definitions and durable design decisions | As needed |

**Dependency rule.** Domain functions accept immutable records and explicit clocks. HTTP and worker handlers call the same application commands. Provider clients implement narrow interfaces. A strategy cannot query the web, read a system clock, mutate positions or call a language model. Store the source revision or manifest ID instead of passing mutable provider objects between modules.

### Deployment shape

- **Local.** Compose runs Postgres. The API and worker share configuration and migrations. The worker can poll due schedules locally. Private objects use a directory outside the web root. A capture-only mail adapter and synthetic source fixtures make the demo repeatable with outbound access disabled.
- **Hosted pilot.** Run a private FastAPI service on Cloud Run, serve the built web app behind the same authenticated origin, use Neon Postgres, private Google Cloud Storage and Secret Manager. Cloud Scheduler calls an authenticated tick endpoint that records due work and starts a bounded drain. Finish a bounded drain inside the request lifetime or hand it to a durable worker before returning. A due-work sweep recovers interrupted dispatch. Use Cloud Run Jobs for long backfills and replay.
- **Scale by measured load.** Add Cloud Tasks to wake HTTP workers when queue latency or provider rate limits justify it. Keep the Postgres job identity and completion record authoritative. Add Pub/Sub for independent subscribers when required. Introduce persistent stream clients in M4. Defer a cluster, separate vector database and independent strategy services.
- **Connections.** Cap instances and pool sizes so total possible connections leave room for migrations and recovery. Keep transactions short. Never hold a database lock across market-data, mail, object-storage or model calls.

[Cloud Scheduler](https://docs.cloud.google.com/scheduler/docs/overview) can retry deliveries. [Cloud Tasks and Pub/Sub](https://docs.cloud.google.com/tasks/docs/comp-pub-sub) differ in dispatch and rate control. [Cloud Run](https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run) offers separate execution models for request handling, jobs and persistent workers. The design assumes repeated delivery at every boundary.

## 3. Time, identity and data ownership

### Information cutoffs

Use UTC instants in storage. Use `America/New_York` for U.S. exchange sessions and `America/Los_Angeles` as the default owner timezone. Persist exchange session ID, calendar version and the resolved UTC cutoff for every scheduled decision. Obtain trading days and early closes from a tested exchange calendar. Never infer sessions from weekdays alone.

| Field | Meaning |
|---|---|
| `effective_period` | Period being described, such as a fiscal quarter or price interval |
| `published_at` | Earliest documented public availability of this source version, nullable if unknown |
| `first_seen_at` | First receipt of this version by the application |
| `verified_at` | When a validated claim became usable by a specific policy |
| `recorded_at` | When this immutable revision entered the durable record |
| `cutoff_at` | Information boundary for a report, experiment step or decision |

The read path selects only records durable by the cutoff. For verified signals require observation and verification by that time and exclude any known future publication. A missing publication time may support a prospective statement based on observed receipt if the source policy permits. It cannot be invented for a reconstructed historical test. Select the latest eligible revision per key, applying only supersessions and withdrawals themselves available then. A pending amendment can block an affected decision before the replacement value is verified.

Distinguish three run types.

1. **Observed replay** reads the original stored inputs, accepted model outputs, calendar and versions from an immutable manifest. Default for “what did we know?”
2. **Reconstructed history** uses documented publication data and an explicit conservative processing lag where original receipts do not exist. Exclude rows without a defensible availability rule. Label every result.
3. **Latest-data research** may use corrected or restated observations for exploration. It cannot claim point-in-time performance or satisfy promotion evidence by itself.

If a late retry generates the 6:15 report at 6:24, keep the original 6:15 cutoff. A source first observed at 6:18 belongs in a later update. Generate related sections inside one consistent database snapshot. Freeze exact input IDs before rendering outside the transaction.

### Core data model

Tables below describe ownership and constraints. Only migrate tables needed for the current milestone. Use immutable revision rows plus replaceable read projections. Store quantities, cash, prices and ratios as decimals with explicit units, currency and rounding rules. Use UUIDs internally and stable aliases in fixtures.

| Aggregate | Minimum durable records and invariants |
|---|---|
| Coverage | `issuer`, `instrument`, `symbol_interval`, `watchlist_version`, `question_version`, `coverage_edge`. Map CIKs separately from symbols. Membership has both effective dates and knowledge dates. |
| Acquisition | `source_cursor`, `poll_run`, `source_revision`, `bar_revision`, `corporate_action_revision`. Unique provider, natural key and revision identity. Preserve corrections and withdrawals. |
| Evidence | `claim_revision`, `claim_input`, `thesis_revision`, `research_task`. Claims refer to supporting revisions and precise evidence locations. Track contrary and missing observations. |
| Execution of work | `scheduled_run`, `work_item`, `processed_input`, `outbox`. Unique logical work key, lease token, available time, attempt count and terminal reason. |
| Publication | `manifest`, `manifest_input`, `report_revision`, `inbox_item`, `delivery_attempt`. One original report per owner, report type and logical cutoff. Corrections link to earlier reports. |
| Strategy research | `strategy_version`, `experiment`, `trial`, `feature_snapshot`, `signal_set`. Frozen inputs, code and configuration identity, parent trial, comparison policies and outcome. |
| Review | `portfolio_snapshot`, `position`, `pending_activity`, `proposal_revision`, `decision`. Identify portfolio, source version, rule, as-of time, expiry, reason codes and predecessor. |
| Economics | `ledger`, `ledger_event`, `fill`, `valuation`, `outcome`. Deduplicate source executions per ledger. Correct an economic error with linked compensating entries. |

Index source and evidence histories by entity, logical key and availability time. Index back-references from inputs to dependent claims, proposals and reports. Index pending work by priority and eligible time. Put uniqueness constraints on business keys in Postgres. Application checks alone cannot prevent concurrent duplicates.

### Ingestion contract

The same envelope represents a polling result, a streamed event or an offline fixture. The following example uses a fictional issuer. The represented observation is a quarterly flow in USD.

```json
{
  "schema_version": 1,
  "event_id": "fixture-revenue-2026q2-v1",
  "kind": "filing.observed",
  "source": "fixture",
  "source_key": "example-issuer/filing-1",
  "revision": "v1",
  "issuer_id": "example-issuer",
  "published_at": "2026-08-04T20:03:00Z",
  "first_seen_at": "2026-08-04T20:05:00Z",
  "payload_ref": "fixture://filing-1/v1",
  "supersedes_event_id": null
}
```

A repeated observation reuses the same identity. A provider amendment may receive a different accession or story identifier. Link the new observation to the economic fact it supersedes after checking the issuer, period and context. A retraction must be an explicit event. Absence from one poll is insufficient.

## 4. M1 processing design

### Source adapters

| Source | Trigger and normalization | Failure and recovery |
|---|---|---|
| [SEC submissions and XBRL](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Check registered CIKs every 5–15 minutes during coverage. Detect eligible filings and amendments by accession, then retrieve the relevant filing and facts. Preserve accession, form, period, concept, units, dimensions and source locator. | Use an identifying client, shared throttle below [SEC fair-access limits](https://www.sec.gov/about/developer-resources), jitter and backoff. If facts lag the filing, keep a pending task and retry. |
| [Tiingo daily data](https://www.tiingo.com/documentation/end-of-day) | Retrieve daily raw and adjusted bars plus action fields. Track split and dividend changes. Retain feed identity and exact adjustment convention. | Reconcile after close, check missing sessions and later corrections. Rebuild affected adjusted windows without replacing older manifests. Missing official data creates a partial brief. |
| Licensed news or issuer feeds, M3 | Track original publication, source family, story ID and revision. Deduplicate syndicated items. | Apply source-specific retention, display and model-processing rights. Store references only when full text retention is disallowed. |
| Streaming market data, M4 | Track provider, subscription, sequence if supplied, event timestamps and bar finality. | Detect feed gaps, recover with historical requests and compare against the same feed and adjustment basis. |

Start with one poll per due source and entity group. Fetch a small overlapping window, process all pages and advance the safe cursor only after durable capture. A receipt time is not an assertion of completeness. When backfilling historical submissions use their historical availability policy, never the current contents of a mutable “latest” endpoint as historical truth.

### First research rule

For the initial filing workflow, select a supported disclosed revenue concept for the issuer. Require matching consolidated scope, currency, accounting basis, fiscal quarter and comparable period length. Keep the accession-specific observation. Reject ambiguous duplicates, incompatible units, year-to-date figures offered as quarters and zero or nonpositive comparison denominators. A missing comparable observation creates an explicit pending or incomparable result.

Compute `100 × (current / prior_year_quarter − 1)` in decimal arithmetic. Preserve the two input IDs, calculation version and unrounded value. Display direction and magnitude with a link to both filings. On a decline, inspect the most recent comparable peer observations in the configured horizon. Store confirmed, contradictory and missing peer counts. Queue a revisit when relevant peers report. This can run entirely without AI.

For the [PRD example](PRD.md), seed a verified $100M prior-year observation. At 20:05 UTC on August 4 the $90M current observation is pending. At 20:08 UTC it becomes verified. A snapshot at 20:07 cannot use the current value. The 01:15 UTC August 5 cutoff corresponds to 6:15 p.m. Pacific August 4. A subsequent $102M amendment updates the latest view to +2% and preserves the original −10% report.

### Reliable work and delivery

1. An authenticated tick resolves due schedules. Insert one logical run per schedule, scope and scheduled UTC time. Repeated ticks recover outstanding work. Use separate priorities for time-sensitive conditions, source polling, investigation and bulk replay.
2. Workers lease ready jobs with a short transaction using `FOR UPDATE SKIP LOCKED`. Each lease has an expiry and fencing token. After a worker restart, another attempt can claim the job. An expired worker cannot commit results with its old token.
3. Fetch outside the transaction. For allowed raw payloads, write a private content-addressed object and record its checksum and object generation. Verify it before referencing it. Clean up unreferenced objects after a grace period.
4. In one transaction verify the lease, insert the input revision if novel, update the cursor where safe, enqueue dependent work and commit completion. Deduplicate each consumer by event, handler version and scope. Cap retries with backoff. Quarantine malformed inputs and expose an operator retry action.
5. Recompute affected claims and dependent views only. Publish by committing the reference to the frozen manifest, rendered revision, inbox item and notification intent together. An identical rerun cannot generate a second original report. If the paper or research state has changed after cutoff, use a new revision or later report.
6. A separate sender drains the outbox. Use recipient, channel, logical item and material revision as the idempotency key. On a timeout after a possible send, ask the provider for status when available. Otherwise record uncertain delivery and avoid a blind resend. A private inbox entry is the durable record.

Default coverage runs from 5:00 a.m. to 6:30 p.m. Pacific on market days, with a lower-frequency check outside that window. An overdue source has missed two checks expected under its own coverage policy. A successful, unchanged poll is healthy. For prices check both connectivity and expected session completeness. Run a separate watchdog for missed reports and stalled workers.

### Reporting rules

Freeze the eligible evidence, missing inputs, source health and prior cutoff. Group events by thesis and original source. Compute values deterministically. Render a short template before adding any optional synthesis. If a model fails validation, fall back to the template. Publishing a degraded report should suppress only decisions that require the missing inputs.

Keep the old report readable with a visible correction link. Show why a replacement was issued and the numerical change. A report correction cannot silently alter a reviewed proposal. If a material input changes, invalidate open proposals and require review of the replacement. Preserve previous decisions and actual fills.

## 5. Application contracts

The API owns authentication and validation. Background tasks receive internal IDs and fetch the corresponding scoped input. Serve browser operations over a versioned JSON API. Generate TypeScript types from OpenAPI. Use explicit status codes and stable machine-readable reasons alongside plain-language messages.

| Method and route under `/v1` | Release | Contract |
|---|---|---|
| `GET /today`, `GET /coverage` | M1 | Inbox summary, latest report, available evidence updates and health by source |
| `POST /watchlists`, `POST /questions` | M1 | Create coverage and a versioned research specification |
| `PATCH /watchlists/{id}`, `GET /watchlists/{id}` | M1 | Review membership or create a new version for an edit, pause or resumption |
| `PATCH /questions/{id}`, `GET /questions/{id}/timeline` | M1 | Conditional edit or pause. Page through revisions using optional `as_of` and a cursor. |
| `GET /evidence/{id}`, `GET /reports/{id}` | M1 | Return a specific authorized revision, permitted source details and supersession links |
| `PUT /preferences`, `POST /notifications/test` | M1 | Configure cadence and verified owner channel. Local sends go only to the capture adapter. |
| `POST /portfolio-imports`, `POST /portfolio-imports/{id}/confirm` | M2 | Stage changes, return validation findings and commit exactly the reviewed version |
| `POST /experiments`, `GET /experiments/{id}` | M2 | Validate a registered rule spec, enqueue a trial, expose manifest, status and comparisons |
| `GET /proposals`, `POST /proposals/{id}/decisions` | M2 | Return current cards. Record a choice conditional on version, expiry, snapshot and input freshness. |
| `POST /fills/imports`, `GET /portfolios/{id}/attribution` | M3 | Import observed manual activity for review and compare reconciled paths |

Use `Idempotency-Key` on effectful POSTs. Persist key, owner, route, body digest and result reference. Repeat with equal inputs returns the original result. Different inputs under the same key return 409. Require `If-Match` for version-sensitive updates. Return 412 on stale version, 409 on expired or conflicting state, 422 on invalid data and 202 with a work reference for asynchronous commands. Owner-facing endpoints cannot trigger arbitrary jobs, URLs, scripts or broker calls.

A review body may contain the following fields. The version and idempotency key travel in headers.

```json
{
  "choice": "resize",
  "target_weight": "0.120000",
  "reason": "Reduce exposure more gradually",
  "portfolio_snapshot_id": "fixture-portfolio-3"
}
```

For this example the proposal identifies the asset and funding instrument. Validate the requested change and both legs together. Persist the original proposal, revised choice and binding constraints. A review has no authority to create an observed fill.

## 6. M2 strategy and simulation design

### Portfolio import boundary

Stage a CSV or JSON snapshot into a private draft. Require an opaque portfolio identifier, source revision, as-of instant, currency, available and unsettled cash, instrument identifiers, quantities and pending quantities or values with direction. Require an explicit assertion when there is no pending activity. For any imported totals, compare the constituent sum with the declared total using the configured currency tolerance. Resolve symbols at the snapshot date. Unknown mappings, inconsistent totals or duplicate rows block confirmation. A prior confirmed version remains readable.

Show the owner the position and cash changes before confirmation. Compute a content digest after normalization, make repeated confirmations idempotent and reject replacement of a newer snapshot by an older one. An older import may be retained as historical context. Accept only fields needed for the chosen use. Avoid importing account numbers, transaction descriptions and unrelated holdings into investigation prompts. This is a proposed contract for an optional adapter. No existing export format or API is assumed.

### Approved code and data paths

Implement a registry of reviewed strategy functions. Configurations select registered types and validated parameters. No dynamic code execution. Version the universe, required features, maximum age per input, decision calendar, signal function, sizing policy, execution policy and benchmark. A material change creates a new version and a new evidence record.

| Stage | Permitted output | Promotion condition |
|---|---|---|
| Exploratory | Historical results and research notes | Reproducible study, explicit rejection criteria and recorded alternatives |
| Shadow | Prospective hypothetical targets, no actionable notifications | Owner accepts a frozen version for observation |
| Paper | Simulated review cards and local ledger, optional isolated paper adapter in M3 | Owner accepts the test policy, constraints and ledger checks |
| Manual review | Time-limited decisions tied to reviewed real holdings | Owner records independent validation, observed limitations, loss tolerance and operational readiness |
| Suspended or retired | Historical views and audit trail | Suspension blocks new proposals immediately. Resumption requires a recorded review. |

No stage enables a live order. A research worker cannot promote itself. A model that fails validation stays available for study without entering the operating rule set.

### Decision algorithm

1. Resolve the decision calendar and input manifest. Reject stale, incomparable or insufficient inputs with scoped reason codes. Include a funding instrument as a required position.
2. For the first rule, read exactly ten consecutive completed monthly total-return levels. Use strict greater-than against their arithmetic mean. Apply the weights specified in the PRD to the three policies. Evaluate and record all eligible dates including no-change decisions.
3. Combine targets before checking concentration. Compute signed trade value as `target weight × portfolio value − current position value − signed pending value`. Pending purchases are positive. Check cash, fees, pending sales, allowable lots, expected turnover, per-instrument and sector limits and overlapping funds. Missing holdings look-through data must be identified. A rule requiring it is blocked.
4. Apply configurable minimum trade size and no-change bands only if registered in that strategy version. The reference experiment uses no band. Round within available cash, rebalance the funding leg and recheck constraints. Persist the unconstrained target, feasible target and reasons for differences. Never silently change risk limits.
5. A proposal identifies its snapshot and expiry. Revalidate on every decision. An expired, superseded or previously resolved proposal cannot be newly accepted. Defer keeps a card open only until its original expiry. A resize must preserve feasibility. Store a separate action record for each response.
6. Save signals, blocked evaluations and outcomes for every scheduled decision. Record any actual execution through the observed activity path only.

### Simulation contract

Use the same feature, signal and constraint functions for forward evaluation and replay. Inject an event clock, as-of repository, initial state and fill policy. A backtest has no network, notification, private portfolio write or broker capability. Store the code revision, dependency lock hash, input identities, seed, calendar and configuration with each trial.

**First model.** Evaluate after the last session close of the month. Choose the first eligible opening price strictly after the signal is ready. If unavailable, follow the declared skip or delay policy and report it. A delayed comparison may use the subsequent regular session close as a proxy. Never infer a mid-session price from a daily bar. Apply adverse friction to both legs and keep gross trading, net returns and the comparison policies on the same basis. State assumptions for whole or fractional units, distributions and settlement.

| Ledger | Inputs | Main comparison |
|---|---|---|
| Reference | Fixed higher and lower exposure policies, one ledger each | Passive alternatives |
| Model | All eligible rule changes at a feasible execution time | Contribution of the rule |
| Delayed | Same changes with declared review delay and expiry | Effect of waiting |
| Discretionary paper | Accepted, resized and skipped decisions under the same fill model | Effect of human selection and sizing |
| Observed | Actual imported activity with coverage dates | Execution differences and unexplained residuals |

Start each comparable path with identical capital and external flows. Retain separate positions and cash. Compare simultaneous portfolio returns, avoiding additive sums of incompatible hypothetical trades. Mark unmatched flows and suppress attribution for periods with unresolved differences.

Use raw prices for fills and independent corporate-action events for the cash ledger. A split adjusts shares and price consistently. Record dividend entitlement once and convert the receivable to cash on payment. Do not accrue distributions again on a total-return price series. Track unsettled proceeds separately. Corrections append compensating entries. Check that cash plus marked holdings plus receivables minus liabilities equals reported equity on each valuation.

The experiment workbench reports time-weighted return with external flows neutralized, annualized growth where meaningful, daily drawdown, volatility, costs, turnover, decision count and time underwater. Distinguish training, validation, locked test and prospective observations. Keep trials and rejected variants discoverable. No trial with unresolved accounting differences may serve as promotion evidence.

## 7. M3 investigation and paper integration

A question version contains monitored entities, comparable metrics, opposing hypotheses, triggers, allowed source classes, expiry and a cost budget. Maintain evidence supporting and weakening each explanation. Store searches and stop reasons even when no reliable result is found.

- **Plan.** Rank open work by material exposure, novelty, missing evidence and time sensitivity. Begin with stored evidence. For a reported revenue decline, check prior comparable quarters and peers, then seek evidence of one-off supply constraints or accounting changes.
- **Retrieve.** Use allowlisted search and document adapters. Deduplicate underlying sources. Enforce source retention, external processing rights and document size limits before extraction. Keep untrusted content isolated from credentials and internal tools.
- **Extract and verify.** Prefer structured data. A model may propose a typed claim with issuer, period, value, unit, basis, source revision and supporting span. Verify arithmetic, references and comparability in code. Contradictions become visible review items. Generated text cannot mutate approved inputs directly.
- **Stop.** Default to two follow-up rounds and eight documents per investigation, with a configurable daily spend cap. Track attempts and reserve budget transactionally. Stop on sufficient evidence, budget exhaustion, conflicting source material or deadline. Cache by source hash, extraction schema and model version. A new extraction creates a new claim version.
- **Evaluate.** Use a separately labeled sample covering revisions, missing evidence, contradictory numbers and non-comparable periods. Measure citation support, value, direction, unit and abstention accuracy. Retain approved outputs for replay. Modern model responses to old documents belong to a new experiment.

The optional broker sandbox uses an isolated deployment identity, dedicated test credentials, an explicit paper-only host allowlist and a test account verified at startup. The local simulator still works without it. Reject an unknown account environment. Map deterministic client IDs to order intents. Reconcile uncertain responses by client ID before a retry. Track acknowledgments, cancellations, rejections, partial fills and changes in cash. [Alpaca's paper simulator](https://docs.alpaca.markets/us/docs/paper-trading) omits items such as dividends and latency slippage. Explain expected differences without silently modifying the economic ledger.

## 8. M4 streaming and recovery

Move only latency-sensitive sources to persistent connections. Retain polling for historical gap repair, slower disclosures and independent reconciliation. Preserve the same normalized schemas, eligibility rules and proposal contracts.

```mermaid
flowchart TD
    A["Subscription connected"] --> B["Check heartbeat and continuity"]
    B -->|"Healthy"| C["Update rolling features"]
    C --> D["Evaluate eligible conditions"]
    B -->|"Gap or stale input"| E["Block affected decisions"]
    E --> F["Reconnect and backfill"]
    F --> G["Replay and reconcile"]
    G -->|"Matched"| B
    G -->|"Mismatch"| H["Quarantine and alert"]
```

A stream collector tracks subscription state, last durable offset or timestamp, provider and feed identity, finality policy and clock skew. Reconnect with bounded exponential backoff and jitter. Buffer live arrivals during backfill within a memory limit. If the buffer overflows, discard the incomplete state and recover from an earlier durable checkpoint. Where sequence numbers are unavailable, use overlapping queries and reconcile complete intervals. A quiet instrument alone does not prove a feed outage.

Handle [late or corrected market bars](https://docs.alpaca.markets/us/docs/real-time-stock-pricing-data) as revisions. Recompute all dependent windows from the earliest affected input. Never treat an incomplete bar as final. Compare incremental results with a batch calculation using the same feed, calendar and corporate-action basis. A fallback to delayed data must visibly change freshness and block rules requiring live observations.

Run in shadow before enabling push. Track provider lag, receipt-to-decision latency, decision-to-handoff latency, end-user delivery status, false alerts, duplicates and dropped intervals. Enforce materiality and cooldown per condition. A new critical correction can bypass a routine cooldown with a link to the original alert. Avoid replaying expired notifications during catch-up.

## 9. Privacy, operations and delivery

- **Authentication.** Hosted access requires a verified identity restricted to the owner's configured subject. Validate sessions server-side, protect cookie-authenticated mutations against CSRF and authorize all object reads. Internal job and scheduler endpoints require separate service identities. Local demo access binds to loopback and uses synthetic records.
- **Isolation.** Keep demo, live research, replay and broker-paper environments distinct. Deny outbound delivery in tests and replay. Hosted workers have only the capabilities needed for their roles. Store secrets in a managed store. Exclude account identifiers, holdings, raw documents, prompts and tokens from logs.
- **Data policy.** Keep private storage outside the public origin. Validate uploads and restrict accepted types and sizes. Enforce source-specific retention and deletion. If evidence must be deleted, preserve permitted metadata and mark the affected replay unavailable. Do not claim reproducibility without the underlying material.
- **Observability.** Correlate run, input revision, question, claim, proposal and delivery IDs. Measure overdue checks, pending job age, expired leases, source corrections, blocked evaluations, provider spend, reconciliation differences and repeated delivery attempts. Monitor failures independently of the worker responsible for the report.
- **Recovery.** Back up Postgres and referenced private objects. Restore into an isolated environment with delivery disabled. Verify object hashes and replay a known manifest before reopening intake. On rollout failure, stop dispatch, roll back to compatible code, reconcile pending leases and outbox state, then resume with bounded catch-up.
- **Change control.** Use additive migrations before removing fields. Version event schemas and keep old readers for retained snapshots. Never mutate a completed run to reflect a new rule. Require a reviewed migration or explicit fork for incompatible changes.

## 10. Implementation order and verification

### First pull requests

1. **Scaffold.** Create the proposed web and backend packages, a local PostgreSQL service, migrations, a clock interface, private storage and synthetic fixtures. Document working setup, test and migration commands in the README as they become available.
2. **One complete investigation.** Implement source revision ingestion, comparison, peer lookup, evidence timeline, report manifest and correction handling. Before adding provider clients, prove the 20:07 and 20:08 UTC views differ and replay the original report offline.
3. **Live pilot.** Add EDGAR and daily price adapters, schedule dispatch, coverage checks and the owner-only Today, Research and Settings pages. Exercise the live path in a separate smoke test. Provide explicit setup diagnostics for missing or restricted sources.
4. **Delivery and failure handling.** Enable the optional owner notification, outbox recovery, degraded reports, independent watchdog and a restore drill. Publish G1 and G2 results with observed limitations. Defer later infrastructure until its milestone.

### Acceptance test inventory

| Gate | Required checks |
|---|---|
| G1 | Two workers ingest one source revision concurrently. Verify one fact, one follow-up and no cursor skip after a crash. Test stale and missing comparators, wrong units, amendments and prospective watchlist membership. |
| G2 | Replay a cutoff across daylight saving and an early close. Inject a late retry, model outage, lost email acknowledgment and a missing daily bar. Verify no duplicate inbox item, no future information and an explicit partial status. |
| G3 | Check equality to the moving average, missing month, stale snapshot, invalid resize, simultaneous decision attempts, pending orders, supersession and expiry. A $5,000 sale and $5,000 purchase at five basis points per leg cost $5 before resizing. |
| G4 | Verify no same-close fill, independent cash balances, holiday delays, identical external flows and a future-data perturbation test. Ten shares at $100 becoming twenty at $50 preserve $1,000. A $1 distribution on ten eligible shares produces one $10 receivable, then $10 in cash. |
| G5 | Inject unsupported model text, duplicate reporting, contradictory evidence, a spend cap, an unknown broker environment, timeout and partial fill. Inspect the reconciled ledger and incomplete manual attribution. |
| G6 | Inject out-of-order bars, a feed gap, buffer overflow, duplicate delivery and a restart. Match batch features and eligible actions before resuming. Measure latency and confirm no stale push during recovery. |

Run domain, database, migration, API and browser tests in CI against synthetic fixtures. Include an outbound network denial test for replay. Run provider smoke tests separately with read-only data credentials. Never attach real customer payloads to test failures. Record outstanding launch gates in the repository as implementation proceeds.

## 11. Implemented M4 boundary · migrations 006 and 007

[Stream modules](../services/api/app/stream/) implement section 8 locally. Production and connected servers omit these routes. There is no WebSocket client, HTTP provider client, key loader, mail adapter, broker or inference dependency in the stream transport. An injected exchange consumes the IEX-shaped subscription contract. Bytes, HTTP status and synthetic provenance come from in-process fixtures. The only service connection is the existing local PostgreSQL database. The single owner uses the existing trusted-loopback boundary. See [operations](operations.md#local-immediate-alerts).

| Boundary | Contract |
|---|---|
| Receipt | A single generation per simulation owns the confirmed feed. One normalized JSONB batch per frame in `stream_input` gets an ordered sequence under a dedicated advisory transaction lock. The input includes fixture time, scope and effective policy. Wall reception precedes decoding. The next transaction observes the committed prefix and records visibility. |
| Price | Keyed by stable fixture instrument, IEX, raw one-minute basis and XNYS minute start. Source sequence and publication are unknown. Equal content retains the receipt without adding a revision. A first updated bar supersedes an unaudited original. Conflicts through an audited minute require another snapshot. Further conflicting versions require a pinned same-feed overlap. The separate revision counter and previous receipt distinguish A→B→A. |
| Rule | Six consecutive regular-session closes. Compare exact decimals in basis points. First valid window establishes a baseline. A breach remains active to the rearm threshold. Cooldown starts at a qualifying economic crossing, including a missed one. Each minute keeps its effective parameters. Recompute the bounded session with a rolling deque and compare every boundary with independent sorted rational arithmetic. Settings are prospective. Changing levels starts a new baseline. |
| Publication | Optimistic computation outside the writer transaction. Generation, prior projection digest, cursor and recovery tail fence commits. `stream_step`, episode revisions, local inbox and channel intents commit with the cursor. Receipts survive crashes before publication. There is no general-queue job kind. A pending tail bars dispatch. A completed repair also cancels any unclaimed pre-repair interruptions for its symbol. |
| Recovery | Explicit simulated health checks, scope-specific gaps, bounded buffer, overlapping paged snapshots from the open, per-minute coverage proof and independent fixture comparison. A changed tail requires a fresh audit. No inferred zero-volume prices. Repaired crossings enter history silently. Original delivery, version links and expiry remain intact. |
| Research | Observe committed M1 theses after activation. Migration 007 separates the policy visibility boundary from the consumption cursor. Pre-edit observations still enter history silently. Verify the prior and amended comparisons against dated evidence, the same prior-year denominator and an amendment. Deduplicate by source evidence ID. No dependency on report generation. |
| Delivery | One stage per policy revision, one channel per alert revision. Dispatch checks current permission, simulated time and elapsed wall time, coverage, supersession and original acceptance. A local transaction commits receipt and acceptance. Browser acceptance denotes a foreground claim after fetching detail. Read and dismissal are separate dated records. A repeated claim key cannot grant a second display. A corrected crossing can replace a pending original within its original deadlines, generation and policy. |
| Replay | Verify the immutable inputs, policies, original receipt sequence, derived state digest, alert bodies, links, deadlines, attempts and final intents in a read-only snapshot. Repaired history uses the full fixture at a common watermark and never changes prior knowledge. Keep matching source and lockfile with all backups. |

### Owner API

All paths below use the existing `/v1` prefix. Commands require `X-Research` and `Idempotency-Key`. A conflicting key returns 409. A stale policy returns 412. Invalid bodies return 422. Reads are uncached. There is no web ingest route.

| Resource | Use |
|---|---|
| GET alerts/stream | Short same-origin polling returns only run, cursor, boundary, revision, reset and pending IDs. Missing or changed run, a future cursor or a lag exceeding 40 actual revisions resets to history silently. |
| GET alerts and alerts/{position} | Newest first, 40 per page, exclusive `before` cursor. Position identifies a single immutable revision. Includes earlier/later positions and separate acknowledgment and expiry. |
| POST alerts/{position}/receive | A visible client passes the current run. Only the first timely foreground claimant receives an affirmative result for a new command. |
| POST alerts/{position}/acknowledge | Explicit `action=read` or `action=dismissed`. |
| GET and PUT alert-preferences | Read the active revision, subscribed instruments and next quiet boundary. Write the complete policy using If-Match. |
| POST alert-preferences/stop and alert-preferences/test | Stop using the current policy even if the editor is stale. Test records a neutral local command result. |
| GET stream/health | Connection and symbol coverage, gaps, repairs, duplicates, storage, queue, quota and local acceptance timing. |

The shadow path retains predicted outcomes with no channel handoff. It cannot change to interactive in place. A simulation can never grant connected access. Reassessment of rights, feed completeness, costs, authentication, retention and physical delivery is separate from a local G6 result.

## 12. Historical research · migration 009

History uses the existing local workspace, owner middleware, PostgreSQL and private object store. The local history-demo role can use fixed offline peers through the Phase 5 gateway in designated databases. Its file bridge passes through the existing v1 normalizer and confirmed ingestion. The provider_demo proof remains isolated. M1 through M4 clocks, engine sources, strategy and lockfile are unchanged.

- history_chunk records independent file expectations, retries, lease and delivery timestamps. File generation and hashing precede serialized publication. A token and lease gate the atomic source reference and fact insert. A later transaction marks visibility. The daily cursor stops at the first hole.
- history_fact stores typed economic keys, release boundaries, digest and structured operands. Listings and memberships use the latest eligible effective event. Minute and daily feeds stay separate. Whole provider interval responses retain their own origin and visibility. The [reader](history.md) makes each decision independently on a consistent database read.
- history_snapshot pins source inventories, requests and economic hashes to private canonical artifacts. Reads recompute features on demand. No mutable cached window can survive a correction. history_bridge links confirmed synthetic datasets to the frozen request and exploratory trial.
- The API serves bounded pages of normalized local inputs, checks a source version on freeze and uses the existing command log. Paper confirmation is a private CLI operation. Verification checks source bytes, economic inventory and recalculated projections under read-only SQL. Cross-phase replay still requires matching source and dependencies.

## 13. Strategy research · migration 010

The local API mounts `strategies.routes` beside history. Its commands and the CLI use the same dedicated workspace check, offline file profile, PAPER pause, database lock and command journal. A database-local random identifier scopes the single-owner protocol. A draft is a strict frozen Rule in the client. Confirm checks the preview digest and catalog version and inserts the entire protocol in study. A new version points to its parent. Activity and study state are separate. No strategy path creates a proposal, provider reservation, delivery or operational job.

The [adapter](../services/api/app/strategies/adapter.py) replays one audited history inventory, restricts its scope and derives one immutable feature mapping per decision. A separate outcome interface supplies raw prices and actions. Registry functions never receive the outcome tape. Only the evaluator holds both, with a per-evaluation cache and no cross-study feature reuse. Development outputs pass through a committed selection checkpoint before any 2025 scoring. The known inventory itself is verified in full, including the frozen history view. This is procedural separation within a workspace.

A serialized claim increments the attempt and sets a database-clock lease. Computation releases the transaction. Short fenced writes retain validation-path status before and after each fold evaluation. An interrupted worker leaves an attempted path visible. After private staging the publisher audits the pinned evidence and checks current identity, activity, attempt, selection, lease and bytes before making the result visible. A failed publish can leave an unreferenced object. Offline quarantine retains referenced study objects. Reset cascades through the history snapshot foreign key. Restore verifies under read-only SQL. See [conventions](strategies.md) and [operations](operations.md#strategy-research).

## 14. Local analyst companions · migration 011

The sibling `analysts` package consumes confirmed review events and audited historical snapshots. It never writes source facts or study state. Weekly packets bind the Phase 3 job, question and watch revisions, finding digest, local visibility, prior finding, operation rights and ordered field inventory. The historical reader independently replays each exact Phase 7 study under read-only repeatable read, then checks the suite pin again before publication. A later display compares checked artifacts and the frozen historical view. Full verification also reruns study replay. Only bounded summaries, counts and field references enter notes.

Weekly display validates the selected supplier finding's revision chain through its own head. The full workspace verifier audits subsequent events separately. Retained citations can describe failed checks. An expired or otherwise unavailable Phase 3 comparison stays unavailable in the companion, even when both fields are present.

Owner commands and local worker claims use the workspace lock. A content key is separate from the command and logical job. The worker consults Phase 3 quota windows and writes the same extraction_reservation ledger under that lock. The new evidence and recording live in their own tables so the review identity still means extraction off. Claims have a fence and deadline. A reservation precedes the in-memory recording and survives interruption. Settlement is conditional on an outstanding reservation. A database trigger appends separate reservation and settlement receipts. Their unique keys block duplicate settlements. Checksums bind accepted output, request identity and usage. No transaction spans a send. Notes are inserted once and verified from the retained evidence before rendering.

The fixture interface uses synthetic-v1, zero temperature, a 2,048-byte request, 128 tokens of envelope allowance, 512 output tokens, a 4,096-byte response and a five-second deadline. A charged Cloudflare fixture reserves 100 neurons. Only a supported observation can move to the lead. The template cannot suppress a contrary item. Model input has no free-text question or endpoint. Gemini, OpenRouter and Ollama are isolated codec exercises. Recheck official contracts, pinned upstream routing, actual free-only billing, terms, quotas, rights, privacy, retention and evaluation independently before any external proposal. There is no network inference transport or credential control here.

## 15. Local explanations and portfolio analysis · migration 012

The sibling `app/recommendations` package reads the fictional October Practice trial. Migration 012 adds only `recommendation`, linked to `proposal` and a predecessor. Publication uniqueness covers proposal, composition revision, engine, deterministic note and trial result. Rebuilding a card validates its confirmed snapshot, full dataset bytes and projection, proposal and decision digests, calendar and paper engine, workspace scope, local composition and optional result. Source identity covers the calculation, input, explanation and outcome modules. The checksum also binds the analysis timestamp and default comparison. A different calculation build needs matched recovery. The older engines and their lock inputs are unchanged.

Decision time selects the synthetic paper facts. Wall time records analysis. A journal event uses the paper clock. A statement has an independent review timestamp, sequence and close. The separate weekly note is linked by frozen job, checksum and the explicit Meridian CIK 9999999901. Reopen calls the Phase 8 replay reader under current permissions. This context never selects a target. A missing optional note at publication is explicit. Revoking a linked note suppresses it and disables confirmation. Historical studies are available only in their separate workspace.

The API uses the existing owner middleware and local analyst workspace guard. The following suffixes are under `/v1/recommendations`.

| Request | Meaning |
| --- | --- |
| GET collection | Up to 32 newest IDs. Use the last ID as exclusive `before`. |
| GET /{id} | Exact explanation including exposure, cases, note, trial result, current state and adjacent versions. |
| POST /{id}/compare | Read-only transaction. Integer `chips_bp` 0–2000, `shock_bp` −10000–10000, `rate_bp` −1000–1000 and `choice`. The allocator can reject an otherwise bounded resize. |
| POST /{id}/review | Resubmit options, preview token and optional private reason with X-Research 1, If-Match journal version and Idempotency-Key. Returns the proposal reference. |
| GET /{id}/outcome and GET /cohort | Dated Practice book revisions and response counts respectively. One and 21 XNYS sessions are measured from the signal. Deferred is an overlapping flag. |

Review re-reads the dependencies and re-evaluates under the workspace advisory lock before calling the original journal append. The command table holds a signature and receipt. Only the private journal holds the reason. Comparison cannot advance time. A successful write advances the simulated clock before appending and confirms visibility in a subsequent transaction. The existing paper endpoint remains independent.

The independent research check requires a verified note and a replayed weekly issue citing the same investigation. It uses that issue’s labels and cutoff. Outcome views replay the original forward run and compare its five paths to the Practice book. Phase 3 verifies matches, controls, postings, equal flows and residuals. The no-trade comparison is defined only for the supplied two closes without flows or corporate actions. Each derived bridge checksum binds the book digest, formula version, frozen wealth and terms. These are disposable views over immutable book revisions. No copied ledger or new worker exists. See [worked examples](recommendations.md).

## Phase 10 · Daily dashboard

The static entry serves one React shell. The route registry in `apps/web/src/routes.ts` validates the hash, one compatible record key and an optional workspace binding. New detail links include a digest derived from the existing local strategy scope. The demo reset rotates that identity. The API compares X-Workspace on bound requests after normal authorization. This detects an old tab at a reused origin. It conveys no permission. Legacy links resolve against the current workspace. History state holds a random entry handle. Return points, expanded controls and comparison inputs live in tab memory.

Today establishes mode before any local projections. Connected mode retains the research, reports, watchlist and preference surfaces and skips the local desk, simulated feed, analysis, paper and study requests. The local-only `dashboard.py` reader groups opportunities by trial and session, resolves journal state and checks published explanations with the existing replay and deadline checks. The summary excludes review tokens and private reasons. One foreground stream coordinator handles the inherited receipt protocol. Read requests share in-flight promises. Request generations and unmount guards discard superseded responses.

The dashboard keeps the research, publication, paper, alert, observation and historical knowledge clocks separate. `charts.py` checks inventory generation or replays the selected snapshot. One cutoff governs the retrospective daily series and distinct fiscal periods. Each point carries retained references. Eligibility, share compatibility and financial formulas come from the history package. Study marks come from verified artifacts after access checks. Sealed searches have no chart payload. The shared inspector changes the selected session locally. Independent statements remain reconciliations, never interpolated return curves.

Portfolio and Decisions share form inputs and applied options by workspace, explanation time and journal version. A mounted view obtains its own default authority. Custom comparisons use the existing read-only endpoint. Explicit preview and confirmation are separate. Focus, visibility, page restoration, periodic checks and loss of access can invalidate a preview. The journal owns version checks, the final simulated tick and idempotency. A failed reply calls for reconciliation. No service worker, persistent conversation, write queue, inference provider, database migration or second ledger was introduced. Ask dispatches a bounded set of local reads and a numeric comparison. Source text is data only.
