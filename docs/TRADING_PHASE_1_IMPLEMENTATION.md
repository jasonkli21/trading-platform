# Trading Research · Phase 1 implementation plan

**Milestone** M1 · Live research and scheduled reporting  
**Implementation** Astra High, followed by an independent Astra High review  
**Product baseline** [PRD](PRD.md) §§2–5, 7–8 · [Architecture](ARCHITECTURE.md) §§1–5, 9–10

## 1. What to ship

A single owner can ask whether demand is weakening among a group of suppliers, link the question to relevant funds, and leave the application running. When a company files, the system investigates, shows what changed before the daily cutoff, identifies contrary or missing peer evidence, and later delivers a private brief. The owner can follow a figure to both source filings and see how a later amendment changed the conclusion.

**The decisive test** is to stop the report scheduler, leave ingestion and research running, and observe an independently updated question. Then run the original cutoff after a correction and recover exactly the evidence available at that cutoff.

Ship the complete M1 experience across the worker, API, private web app and operating instructions. The four work packages below fit one implementation handoff. Finishing the first demo alone leaves M1 incomplete.

### Scope and judgment

- Implement **R01–R05 and N01–N03**, with gates **G1 and G2**. Resolve product behavior against the PRD and implementation constraints against the architecture. Examine current repository instructions and code before choosing a layout. Document meaningful deviations and their tests.
- Use one working research method, quarterly revenue comparison with bounded peer follow-up. A research question has a human-readable title and a supported method. Make the supported inputs explicit in the UI. There is no open-ended natural-language trading engine in M1.
- Include production-capable read-only SEC and daily ETF price adapters, optional owner-only email, scheduled operation, durable storage, replay and failure handling. The ordinary local path must work without cloud, data-provider, mail or model credentials.
- Defer portfolio imports, target weights, recommendations, order routes, simulations, model-led investigations, discovery scans, weekly reports and streaming to their designated milestones. Do not scaffold empty screens or a broker abstraction for them.
- The next session may choose better libraries, schemas, controls and interaction details. Preserve the observable guarantees below. Use measured needs to justify additional infrastructure.

## 2. A running example to build against

Use a synthetic issuer and two synthetic peers linked to a fictional ETF. Keep the demo visually distinct from connected research. Use one injected clock and a versioned exchange calendar. Symbols, amounts and filing identifiers in this scenario are invented.

| Time in UTC | Input or action | Observable result |
|---|---|---|
| Before Aug 4, 2026 | Register the question. Seed the prior-year comparable quarter at USD 100M. Peer A grew 4% and peer B has no comparable report. | Coverage and peer membership are visible. The ETF appears as a research link with no assumed position. |
| Aug 4, 20:03 | A filing for the current quarter is published with USD 90M revenue. | A read before receipt cannot expose the filing. |
| 20:05 | Poll captures the filing. Its facts are still pending. | A pending item and next check appear. At 20:07 no verified revenue change is available. |
| 20:08 | Comparable inputs are verified. | Show −10% year over year, both sources, one contrary peer, one missing peer and a follow-up. The research page is current even with reporting disabled. |
| 20:10 | Two workers encounter the same filing again. | No duplicate fact, conclusion, follow-up, inbox item or alert. The last successful check advances. |
| Aug 5, 01:15 | Daily cutoff for Aug 4, 6:15 p.m. Pacific. Trigger delivery twice. | One original brief records −10% and limited corroboration. At most one original notification intent per enabled channel. |
| Aug 5, 01:18 | In a separate retry variant, a new peer report arrives before a delayed 01:24 render. | The 01:15 snapshot still shows the peer as missing. A later update incorporates it. |
| Aug 5, 15:00 | An amendment replaces USD 90M with USD 102M. | The latest comparison is +2%, a 12-percentage-point revision. The original −10% brief remains readable with a linked correction. Recheck the earlier peer conclusion. |

Use this scenario for API, worker and browser tests. Support independent clock advancement in tests without real sleeps. Keep the input fixtures independent of expected results. Do not precompute the conclusion in a fixture or give demo mode a separate business algorithm.

## 3. Work package A · Reproducible local foundation

**Outcome** — A new contributor can launch a private demo, migrate an empty database and inspect a question before configuring any remote service.

1. Inspect repository status, instructions, README, design documents and existing automation. Preserve local work. If the repository contains only documents, scaffold the minimum application directly in it. Use the current project's conventions where compatible.
2. Use Python 3.12, uv, FastAPI, Pydantic, SQLAlchemy, psycopg, Alembic and PostgreSQL 16. Build the web app with React, TypeScript, Vite and pnpm. Commit appropriate lockfiles. Keep API, worker and command-line entry points in one backend package with shared domain functions.
3. Provide a local Postgres service, explicit migrations, loopback-only demo access, a private object directory outside the web root and a capture-only mail sink. Isolate demo, test, replay and connected state. Make the active mode prominent. A missing secret must never silently switch a live workspace to fixtures.
4. Define ports for clock, session calendar, source clients, object storage and delivery. Validate settings at startup by role. Provide a safe example environment file with descriptions, no real identities or secrets.
5. Add documented commands for setup, migration, seeding, local API and worker, web app, tests, lint, type checks, build, replay, provider checks and restore rehearsal. Choose names consistent with the repository. Demo reset must refuse a connected database.
6. Add CI using a real disposable PostgreSQL instance for migrations and concurrency tests. Keep fixture tests independent of external services after dependencies are installed. Ensure test isolation allows the local database and browser while denying external side effects.

### Minimum durable model

Use the architecture's aggregate names as a guide. The following invariants matter more than table count.

| Data | Invariant to enforce |
|---|---|
| Watchlists, issuers, funds and questions | Stable internal IDs, separate CIK and symbol history, immutable membership and question versions, effective dates and knowledge times |
| Polls, cursors, source revisions and daily bars | Track successful retrieval separately from observation freshness. Uniqueness by provider, logical identity and revision. Store immutable permitted evidence and checksums. |
| Claims, dependencies and thesis revisions | A calculation resolves to exact input revisions and a method version. Corrections retain history. Reverse lookup identifies affected questions and reports. |
| Jobs, schedules and incidents | Unique logical work keys, bounded attempts, lease expiry and fencing. One open incident per affected source or scope with one recovery transition. |
| Manifests, reports, inbox and delivery | Unique original for owner, type and resolved cutoff. A correction references its predecessor. Channel attempts are distinct from the durable inbox record. |

**Exit check** — Start from a fresh database, seed twice, restart processes, and recover one consistent set of fixtures. Verify an incomplete connected configuration fails safely. Demonstrate the documented demo setup from a clean checkout.

## 4. Work package B · Prove the research loop offline

**Outcome** — The example runs through the actual ingestion, research and publication services before external integrations are added.

### B1. Capture and compare

- Record source publication, first receipt, durable revision, verification, economic period and source locator independently. Use UTC instants and decimal amounts. Store the evidence needed to explain each figure, including currency, period boundaries, scope, concept, units and filing accession.
- On the first eligible observation, schedule a comparison for each affected active question. A successful filing check with unavailable structured facts creates pending work. Retry it independently of the submission cursor.
- Compare the current quarter with the same fiscal quarter a year earlier. Require compatible consolidated scope, currency, basis and duration. Compute `100 × (current / prior − 1)` with decimals and round for display only. Do not substitute year-to-date, annual or segment totals. A nonpositive denominator, uncertain period or conflicting candidates produce an explicit reason and an unresolved item.
- Treat publication, receipt and verification as different states. A pending amendment must visibly qualify the previous conclusion. An amendment can revise an earlier fact under a different accession. Link it only after confirming the same economic context. Arrival order alone cannot decide which economic fact is current.
- A decline triggers one bounded lookup of eligible stored peers in the configured horizon. Distinguish corroboration, contradiction, neutral and missing evidence. Count each issuer once. Record the denominator and stale inputs. Revisit when a relevant peer supplies new evidence. Prevent self-triggering and repeated follow-up loops.
- Recompute dependents when a prior-year fact changes, a peer reports, a source is withdrawn or evidence expires. A paused question stops new scheduled investigations. Preserve previous research and flag invalidated evidence. On resumption perform bounded catch-up under the new version. Do not backdate membership or treat a new question as if it had always run.

### B2. Pin history before rendering

Build a snapshot query shared by timelines and reports. At a cutoff, include only eligible recorded observations and claims verified by that instant. Apply only supersessions and withdrawals known then. Include pending items and dated health records as such. Reading a current “latest” row and filtering by economic date would allow future information into an older brief.

Freeze question versions, source and claim IDs, contrary or missing peer observations, relevant price revisions, health state, previous cutoff, rules, calendar and renderer version in a manifest. Render outside the snapshot transaction. Persist the original rendered artifact and its digest. Replay retrieves pinned inputs without network or delivery capabilities. If required evidence is unavailable, report what cannot be reproduced. Preserve the original history and identify any missing evidence.

**Exit check** — The original report, its replay after correction and the last pre-correction timeline agree on −10%. The current question shows +2%. A fresh question linked later cannot change the previous report. A malformed comparison leaves the rest of the brief usable.

## 5. Work package C · Live collection and the owner interface

**Outcome** — An owner sets up a small watchlist and monitors actual developments without a browser tab staying open.

### C1. Read-only adapters

| Adapter | Implementation | Proof |
|---|---|---|
| SEC EDGAR | Use submissions by CIK, accession-linked documents and eligible structured facts. Fetch a bounded prior history sufficient for a comparable quarter. Keep the document locator and original publication information where available. Support new quarterly filings and amendments. | Poll, parse, compare a supported observation and resolve its evidence. Show pending, unsupported and amended cases with fixtures. |
| Tiingo daily ETFs | Collect actual daily raw and adjusted bars, adjustment convention, action fields and expected trading session. Reconcile after the relevant close and before the brief. Recheck recent dates for corrections. | Compare two completed observations in the same series, identify stale or missing bars, and retain previous versions after a correction. |

Choose a supported issuer and concept after inspecting the actual disclosures. Document eligibility and unsupported cases. Do not presume that the latest company-facts response reproduces the filing as originally known. A point-in-time view must use captured versions. For ETF context show the dated close and a consistently defined change with both bars cited. If using adjusted changes, label the series. Do not imply the ETF moved because of the filing.

Use explicit timeouts, bounded response sizes, provider-appropriate identification, aggregate throttling, overlap windows, cursor checkpoints, jittered backoff and retry limits. Respect usage and retention terms. Validate source hosts and links and keep credentials out of URLs and logs. Missing keys, an entitlement failure, an empty valid response and an outage must remain distinguishable.

Consult the current [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [fair-access guidance](https://www.sec.gov/about/developer-resources) and [Tiingo EOD documentation](https://www.tiingo.com/documentation/end-of-day) when wiring providers.

### C2. API and owner workflows

Implement the M1 routes from architecture §5. Add the minimal reads needed to list, reopen and inspect owner resources, report history, delivery attempts and incidents. Generate client types from OpenAPI. Authorize nested resources, evidence and links at the server. Use idempotency keys for effectful POSTs and conditional writes for edits. Test duplicate requests, conflicting inputs, stale versions and validation errors.

| Page | Primary job | Required details |
|---|---|---|
| Today | Read the original brief or see what has changed since | Explicit cutoff and timezone, verified versus pending changes, coverage banner, corrections and prior briefs. Never blend post-cutoff updates into a frozen report. |
| Research | Follow a question to its evidence | Create, edit, pause and resume coverage. Pick issuers, linked funds, comparison method, supporting and contrary conditions, cadence, peer horizon and expiry. Show the timeline, before/after values, source drill-down, pending work and next checks. |
| Settings | Understand and control operation | Local or connected mode, provider setup and health, last attempt and last success, expected delay, gaps and retries, timezone, delivery options, channel test and history. |

Use a quiet, neutral, responsive interface. Start with the owner’s questions and material changes. Distinguish evidence, calculation and interpretation without relying on color. Support first-run setup, empty, loading, no-change, late, failed and corrected states. Verify keyboard use, visible focus, mobile reading, long issuer names and navigation back from evidence. No empty future tabs, fabricated prices, aggressive trading colors or stock dashboard filler.

**Exit check** — Use the web app to create a question, inspect the synthetic event before the report, drill down to both inputs, pause and resume, then open a corrected brief. Exercise connected adapters separately when authorized access is available. Record which live paths succeeded and which remain unverified.

## 6. Work package D · Scheduled operation, delivery and recovery

**Outcome** — Polls, investigations and briefs keep running independently, tolerate interrupted work and expose failures to the owner.

### D1. Schedules and worker correctness

- Schedule research checks every 5–15 minutes during configured coverage. Start with 5:00 a.m.–6:30 p.m. Pacific on market days and a documented, lower-frequency policy outside those hours. Track the expected price session separately. Use the expected session close and vendor availability window to assess daily price freshness.
- Use an exchange calendar for sessions and early closes. Resolve the daily 6:15 p.m. Pacific delivery against the owner timezone. Persist schedule version, session and original resolved UTC cutoff. A retry after midnight still belongs to its original run. Capture weekend evidence for the next eligible report.
- Ensure repeated ticks converge on the same logical run. Lease ready work in short database transactions. Use expiry and a fencing token to reject stale completions. Never hold locks over external calls. Persist the input, safe cursor, downstream work and completion coherently. A crash mid-page must not skip subsequent data.
- Bound retries and catch-up, quarantine invalid records with actionable reasons, and provide a safe operator retry. Keep ingestion and publication independently runnable. Test two workers, a lease expiring during fetch, a restart after partial intake and a failure between storing a private object and committing its database reference.
- Track successful checks separately from actual changes. After two missed expected essential checks open one incident. Avoid repeated notifications while it is open. On recovery, close the incident and send one recovery notice. Separately track missing expected session data even when the endpoint responds.

### D2. Briefs and delivery

Group related changes by question and underlying evidence. Show what changed since the last comparable cutoff, the best contrary observation, open questions, related funds, next checks, source freshness and original links. Omit account-specific claims when holdings are unavailable. Produce a meaningful deterministic brief with all language-model services disabled.

| Situation | Expected behavior |
|---|---|
| All checks healthy, no material change | Short, dated no-change status with coverage |
| A required feed is missing or late | Partial brief with the affected scope and last reliable observation |
| A report cannot be safely built | Visible failed run and retry state. An independent watchdog detects a missing or stalled report. |
| A new amendment invalidates a material finding | Linked correction, revised current assessment and an intact original |
| Delivery fails after publication | Preserve the inbox item and report. Retry delivery only where safe. |
| An email acknowledgment is lost | Query delivery status if possible. Otherwise mark uncertain and suppress blind resend. |

Commit the report reference, inbox entry and outbox intent atomically. Default to in-app only. Implement a real optional email adapter plus a capture adapter. Only the verified owner can enable a channel. The test action must use the configured owner destination. Use a generic subject and a private link requiring authentication. Local, replay and CI paths must have no ability to send actual mail. Keep delivery status separate from research correctness.

### D3. Operating readiness

Provide runnable local services and a concrete hosted path for the architecture's Cloud Run, Neon, private GCS, Secret Manager and Scheduler design. Supply build and configuration artifacts, migration procedure, authenticated tick handling and bounded worker execution. A hosted tick must complete work within its lifecycle or hand it off durably. Separate owner sessions from service identity. Fail closed on absent authentication and unsafe mode combinations. Keep the public web bundle free of secrets.

Document provider setup, least-privilege identities, redaction, retention, failure diagnosis, safe reprocessing and rollback. Instrument queue age, overdue sources, correction counts, deduplication, report delay and delivery outcomes. Establish an independent check for missed runs. Restore a disposable local backup with private evidence into an isolated environment and verify a pinned report with outbound delivery disabled. Hosted rollout and actual mail delivery are separate operational actions.

**Exit check** — Restart during collection, repeat a cutoff and interrupt delivery. Recover without a missing event, duplicated economic observation or second original brief. Demonstrate partial and recovered states in the web app. Verify the restore with recorded evidence.

## 7. Acceptance and evidence

Use this matrix as a minimum. Tests should exercise public behavior, persisted outcomes and realistic failure boundaries. Avoid large suites that merely reproduce implementation details.

| Requirement | Gate | Demonstrate |
|---|---|---|
| R01 | G1 | Owner can manage watchlists and questions. Edits, pauses and resumptions preserve prior versions and respect effective times. |
| R02 | G1 | Healthy unchanged, pending, overdue, failed and recovered coverage remain distinguishable. Daily price expectations respect the calendar. |
| R03 | G1 | Both connectors are implemented. A filing triggers an independent investigation. Live read-only checks are reported per provider. |
| R04 | G1 | Every material figure resolves to exact evidence and formula. A bad unit, period, scope or denominator cannot produce a confident comparison. |
| R05 | G1 | Duplicate workers, late facts, amendments, withdrawals and changed comparators preserve correct current and historical views. |
| N01 | G2 | A scheduled run creates one useful, dated brief. Duplicate and late triggers preserve the cutoff. Check normal, early-close, holiday and daylight-saving cases. |
| N02 | G2 | Verified-owner settings, channel testing, outbox retries, uncertain send and attempt history work. External notifications expose no sensitive detail. |
| N03 | G2 | Quiet, partial, failed and corrected reports remain distinct. Simulated outage produces one incident and one recovery. A stopped worker is detectable. |

### Verification layers

1. **Domain and adapters.** Table-driven fiscal periods, evidence revisions, peer counts, source response variations and price corrections. Include failure and recovery examples.
2. **Postgres and API.** Fresh migrations, independent connections, simultaneous workers, transactions, restart recovery, idempotency, stale edits and unauthorized read/write attempts. Use real database semantics.
3. **Browser.** Run a complete owner flow at desktop and mobile widths. Inspect rendered evidence and report navigation, forms, errors, focus and responsive layout. Capture synthetic-only screenshots when useful.
4. **Operational.** Run a deterministic offline replay with external network blocked, a restore rehearsal and separate opt-in read-only smoke checks for the SEC and price provider. Keep payloads, credentials and private data out of logs and test artifacts.
5. **Regression.** Run the actual formatting, lint, typing, unit, integration, browser and production-build commands from the clean setup path. Re-run affected suites after fixes. Record any concrete blockers.

### Implementation handoff

Update the root README and create `docs/phase-1-status.md`. Include the actual setup and test commands, demo walkthrough, operational runbook links, implemented behavior, design changes, and a requirement-by-requirement evidence table. Record G1 and G2 separately. Distinguish local verification, provider checks, hosted readiness and deployment status.

Use **passed**, **failed** or **unverified** with evidence and the reason for any gap. A passing fixture cannot establish a successful provider connection. G1 stays unverified if a required live source check cannot run. The 99% delivery target is a pilot measurement requiring real scheduled runs. Report the observed denominator and avoid extrapolating from synthetic tests.

Finish all independent work when an external dependency is unavailable. Give the next reviewer reproducible steps to evaluate the result without relying on the implementer's interpretation.
