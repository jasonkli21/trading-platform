# Trading Research operations

## Local boundary

Use one database per workspace. Each has a permanent mode marker checked by migrations and process startup. Local URLs use the SQLAlchemy `postgresql+psycopg` driver on loopback and end in `_demo`, `_test` or `_connected`. Web access requires a loopback peer and Host. The production server disables forwarded headers. Mutations require a custom header and reject foreign browser origins. There is no local user login. Use a private, trusted workstation without network forwarding. Replace the sample local Postgres password before storing private data, especially on multi-user hosts.

Use the checked-in Compose configuration or an equivalent PostgreSQL 16 cluster. The bootstrap SQL creates the other databases on first volume initialization. On an existing cluster create only missing databases. Test fixtures clear the test database. Browser automation clears a separate database named research_browser_demo. Keep `OBJECTS` absolute, private and unique per database. Its default is `.private/<mode>` outside the bundle.

### Upgrading an existing workspace

Stop the worker, API and watchdog, preserve a matching database and object backup, then run `make migrate` against each intended workspace with its own MODE and DATABASE_URL. Build the matching client with `make build`. Restart only compatible services. Migration 003 adds an availability table, indexes and insert triggers. Existing originals stay readable. The migration cannot infer historical commit times. Revisit any pre-upgrade live comparison before relying on it.

Connected writes to versions, polls, evidence, theses and reports get markers in the same transaction. A subsequent transaction confirms committed rows against the database clock. Worker and watchdog sweeps recover pending markers. Historical queries use the prefix confirmed at cutoff, while freshness and market-session expectations use the actual cutoff. A crash or delayed confirmation may postpone a finding to the next report. Keep worker and database clocks synchronized and use the serialized application writers. Investigate old markers with `select count(*), min(written) from availability where confirmed is null`. Never backdate confirmation. Demo and test fixtures use their explicit clocks.

## Local paper research

Revision 004 adds an independent paper clock, visibility records, immutable input and review histories, trial stages, runs and result references. Keep the matching code, lockfile, database and object directory together. Upgrade with writers stopped. The existing M1 clock, visibility markers, report inputs and renderers retain their original meaning. Do not use reset-demo for an upgrade.

M2 runs in local demo or automated test mode only. Real holdings are private context. A file cannot set the fictional flag. The server generates practice portfolios. The paper worker is a separate local process. It never calls the mail transport or a data provider. No live or hosted paper path is enabled, including after a successful smoke check.

### A new offline study

Use a fresh database ending in _demo. The examples below assume an already initialized local PostgreSQL instance. Set PGUSER, PGHOST, PGPORT and authentication for your instance. Use an unused database name and an empty private directory. Do not run the synthetic seed in this workspace.

```sh
export MODE=demo
createdb study_demo
export DATABASE_URL="postgresql+psycopg://$PGUSER@127.0.0.1:$PGPORT/study_demo"
export OBJECTS="$PWD/.private/study"
mkdir -m 700 "$OBJECTS"
make migrate build
make api
# In another shell with the same configuration
make paper-worker
```

Experiments → Daily datasets accepts a local JSON file. Load synthetic series uses the same intake. Review the coverage and ordered instruments. Portfolio offers an independent practice portfolio, a pending-sale case and a cash start per dataset. Use the same practice ID when refreshing a head. Importing a personal snapshot never makes it eligible for a card. Register the sample and tolerances before running the trial. Tolerances in the interface are percentage points. The API takes decimal fractions. New version links a child without changing the parent. Inspect the selected run and the exact inputs. Refresh after a worker pass. See the [independent review](phase-2-review.md) before interpreting results.

Held-out registration rejects date overlaps for the same stream or sector identifier across previous trial periods, eligible proposal dates and published forward periods. Changing a stream name cannot reset that evidence. These checks cannot detect an instrument alias or outside inspection. Keep a separate record of the actual universe, inception dates and all exclusions. A missed monthly evaluation after warm-up suppresses the threshold comparison. Promotion replays the supporting results. Shadow to paper also requires the latest current shadow run to have at least 20 daily returns, an eligible evaluation, unchanged history and no blocked evaluations or rebalances.

### JSON inputs

Download full examples from the interface or use authenticated local GET /v1/examples/snapshot and /v1/examples/history. POST JSON to /v1/portfolio-imports or /v1/datasets. The app sends X-Research, Idempotency-Key and, for conditional writes, If-Match. Reuse a key only for the identical resource, expected version and body. Requests need a Content-Length up to 4 MiB. Use decimal strings up to eight fractional digits and ISO dates or timestamps with a UTC offset. Keep identifiers opaque. Do not include account numbers or personal details.

```json
{
  "portfolio": "Example",
  "source_revision": "v2",
  "as_of": "2026-10-30T20:00:00Z",
  "currency": "USD",
  "universe": ["WORLD", "CHIPS", "CASHX"],
  "available": "0",
  "unsettled": "0",
  "positions": [
    {"asset":"WORLD","quantity":"400","mark":"100","marked":"2026-10-30T20:00:00Z"},
    {"asset":"CHIPS","quantity":"100","mark":"100","marked":"2026-10-30T20:00:00Z"}
  ],
  "pending": [{"asset":"CHIPS","value":"-1000"}],
  "total": "50000"
}
```

Use three distinct stable identifiers (case variants count as duplicates) in broad, sector and bills order. Use each identifier at most once per list. Supply all holdings. A zero position can be omitted. Marks require dates. A declared total requires marks for every holding and must balance within one cent. Cash available is settled cash **before** reservations. Unsettled cash is separate. Pending values are signed USD, positive for purchases. Explicitly supply [] when empty. Practice-prefixed IDs are reserved. Pending sales never supply buying power. An outstanding or unsettled snapshot can show sizing but blocks paper review and cannot open a ledger. Review the draft and prior version. Confirm its returned id with the exact prior revision (0 initially). Older dates, duplicate source revisions and competing confirmations cannot replace the head.

A minimal reconstructed dataset looks like this. Extend bars to every session needed. A single row does not qualify for a signal.

```json
{
  "stream":"ExampleSeries","revision":1,"source":"Private export",
  "currency":"USD","universe":["WORLD","CHIPS","CASHX"],
  "vintage":"reconstructed","basis":"raw-actions","lag_minutes":90,
  "bars":[{"day":"2026-10-30","open":["99","101","100"],"close":["100","100","100"],"flow":"0"}],
  "actions":[]
}
```

- Supply 1–4,200 consecutive XNYS sessions from January 2, 2020 through October 31, 2035 within common instrument coverage. Every open and close is a positive unadjusted USD triple. Optional flow is a nonnegative external deposit after that close. Start dates represent opening balances as of close. Inception-day deposits and actions must already be reflected in those balances. Negative flows are unsupported.
- A full replacement uses the next integer revision of the same stream with unchanged identity, source, basis, lag, start and vintage. Do not shorten coverage. Fork a new stream for another universe. Retain all revisions. The original daily Tiingo window and source health are independent.
- Use reconstructed with raw-actions. The explicit 1–1,440 minute lag begins at the regular close. Optional bar known timestamps can only delay the feature. Declare the lag conservatively from documented publication practice. An upload cannot prove earlier receipt. Historical synthetic and latest series may instead use single-vintage-total-return with an explicit sector level on every row. Do not stitch rebased downloads. Latest is exploratory only. Observed imports can establish a one-session baseline only. Actual prospective evidence comes from persisted reception, confirmation and decision times, never an asserted past receipt.
- Actions use asset, day, kind and value. A split uses new shares per old share. A dividend uses cash per entitled share on the ex-session and requires payment as a dated session. For example, `{"asset":"CHIPS","day":"2026-10-30","kind":"dividend","value":"1","payment":"2026-11-02"}`. A later adjustment uses a signed per-share difference and original equal to the paid dividend's ex-date. Append that event on a new session. Reject duplicate actions per asset/session. Require exact timing from the source. Use a new study for corrected raw execution prices, splits or a changed historical action schedule.
- Verify instrument lifetimes, continuity, rights and accuracy independently. A successful import only validates the supplied structure and assumptions. Neither an owner's vintage label nor a passing run establishes provider entitlement or profitability.

### Scheduling, recovery and rollback

Run `make paper-worker` continuously or `make paper-tick` for one sweep and up to 20 jobs. The paper consumer uses wall-clock leases even with a stopped scenario clock. REPORTS=off only affects M1. It is safe to restart the consumer. Lost tokens cannot publish. A scheduled evaluation is identified by trial (including its portfolio), session and revision. The first review after close uses the inputs confirmed by that review. A missed window stays blocked. Reconfirm practice holdings within 24 hours of each signal close. The separate journal uses those reviewed snapshots. The paths start at the first eligible forward evaluation using its practice snapshot and subsequently rebalance their own capital. Earlier missed decisions stay in the journal. A restated raw price or deposit in the ledger period, or a changed prior action, stops the forward calculation. Fork a separate study. A later distribution adjustment must refer to original ex-date units even across a split. Changes to a snapshot do not rewrite the paths or imply executed activity.

For a scripted walkthrough, use only a disposable demo with no prior paper imports. Follow the README. The scenario sets the paper clock to October 30, independently of the M1 August clock. The correct and close commands advance it deliberately. Do not mix the scenario with personal files.

Check failed work in Experiments. Query work by kind='paper' and state locally. After restoring an unavailable input, use the existing CLI retry command with the exact paper job key. A deterministic rule failure requires a new trial. A published result and its five ledger streams live in a verified private object linked to its immutable PostgreSQL manifest and summary. The replay button recomputes without writing. `make paper-verify` checks the complete local paper inventory. `make verify` also checks M1. A code mismatch requires restoring the pinned source and uv.lock. Keep old working copies. The independent review changed the paper source digest. Preserve the pre-review workspace with its matching code for offline replay. Use a fresh workspace for the revised engine. A single verification process cannot replay a mix of engine versions. Never silently restamp a run. Quarantine retains both dataset and result hashes.

Stop the paper consumer and restart the API with PAPER=off to retain reading and replay while pausing new work. For rollback keep revision 004 and its backup. Use compatible code on the upgraded database or restore a matched pre-upgrade pair in isolation. Do not run an old reset or quarantine command against 004.

## Connected local operation

Use a terminal with the following settings for migration and the owner API. On the worker, additionally export the two provider settings from a secure source. Keep secrets out of shell history.

```sh
export MODE=connected
export DATABASE_URL=postgresql+psycopg://postgres:local@127.0.0.1:55439/research_connected
make migrate
make build
make api
```

In a second terminal with the same database variables and provider settings, check each adapter and run the worker.

```sh
make smoke SOURCE=sec
make smoke SOURCE=etf
make worker
```

The smoke commands are opt-in. They reserve throttle slots, make read-only requests and validate normalized results without persisting a watchlist, provider payload or report. The SEC check needs an identifying `SEC_ID` containing an organization and a real contact email separated by a space. The daily check needs an authorized `TIINGO_TOKEN`. The connected worker requires both. A local owner process can start without those secrets. Source diagnostics then depend on a running worker. Local notifications always use capture.

Start at Today and create a question. For the SEC pilot use Apple Inc., CIK 320193, and a fund such as SPY if entitled. The owner supplies the name and CIK mapping. Confirm the identifier in the source record. Add at most ten peers and ten fund symbols per list. Shared lists affect all attached questions. The fastest active cadence wins per source. A standalone list starts polling when attached to an active question.

### Supported evidence

- The [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) supply submissions, acceptance times and company facts. Inspect [Apple's June 2025 filing](https://www.sec.gov/Archives/edgar/data/320193/000032019325000073/aapl-20250628.htm) for the consolidated net sales line and its three-month and nine-month columns. The implementation accepts 10-Q and 10-Q/A, US GAAP `RevenueFromContractWithCustomerExcludingAssessedTax`, consolidated USD, Q1–Q3, 84–98 inclusive days and matching fiscal quarters one fiscal year apart. Both boundaries must be 357–373 days apart and durations must differ by at most three days. If the current accession supplies a standalone USD comparative column for the prior year, its dates and value must match the earlier quarter. A disagreement blocks the calculation for manual review. An absent comparative column still permits two independently eligible quarters. Other concepts, derived Q4, segments and year-to-date substitutions are unsupported. This method can abstain on legitimate fiscal transitions.
- Submissions are reread with up to two supplemental pages and ten quarterly accessions. Each notice has its own accession-specific SEC document link. The adapter uses structured fields without downloading or executing HTML. A missing field stays pending through bounded retries, then appears as failed work. The next six-hour reconciliation can recover it. Recheck the selected concept and filing manually when a company changes taxonomy. A withdrawal requires affirmative evidence. Disappearance from a page never deletes a fact.
- [Tiingo daily data](https://www.tiingo.com/documentation/end-of-day) uses header authentication and a 14-calendar-day overlap. The expected session changes after both 90 minutes past close and 17:30 New York time. This conservative policy also applies to early closes. The owner sees raw USD close and the change between two consecutive split- and dividend-adjusted closes. The response must contain both expected sessions together. A missing session suppresses the change even when cached prices exist. The stored observations retain the action fields. No causal relationship with a filing is inferred. Adjustments outside the overlap require a separately reviewed backfill.
- Fixed HTTPS origins, strict identifiers, no redirects, 8-second request timeouts, a 32 MiB decoded response ceiling and database-reserved 500 ms slots per provider limit requests. Follow [SEC fair access](https://www.sec.gov/about/developer-resources), including any other processes sharing the same egress, and verify Tiingo entitlements, volume, display and retention rights before enabling the feed. The application stores normalized fields and locators, not full responses. Do not enable an account whose terms forbid this private retention.

## Scheduling and incident response

Run `make worker` continuously or invoke `make tick` every minute. A local worker waits ten seconds between bounded drains. Each drain starts at most 50 jobs within a 40-second start budget. A final operation may continue beyond that budget. The worker never holds a transaction across provider, object or email calls. Stop it with Ctrl-C. Restarting the same command recovers outstanding work.

- SEC runs every 5–15 minutes on exchange days from 05:00 through 18:30 Pacific. Prices reconcile every 30 minutes between close and 18:30 Pacific. Outside coverage each source is checked every two hours. Expected prices and connectivity are separate. Pending facts and skipped peer reports remain visible.
- XNYS sessions and early closes come from the locked calendar, currently configured for 2020–2035. Review calendar changes and extend the range before expiry. A brief uses the exchange session date at the owner's wall time, default 18:15 America/Los_Angeles. Use a timezone and time after the data window for complete same-session prices. Earlier cutoffs can show the prior eligible session. Cutoffs and schedule versions survive retries. The sweep scans from the first question and registers at most 32 missing active sessions each pass, oldest first. Wait for catch-up before reading the denominator. Time edits apply when neither the old nor proposed time has passed. A missed report cannot suppress subsequent changes. The comparison starts at the latest earlier brief published by cutoff. Only active research generates briefs.
- Set `REPORTS=off` on the worker to continue investigations without rendering briefs. The independent watchdog can still register due runs. Re-enable publication by restarting without that override.
- Run `make watchdog` independently each minute. It registers missed cutoffs, checks incidents and emits JSON. A heartbeat older than five minutes, a missing brief ten minutes after cutoff, an overdue source, or work still ready or expired five minutes past its deadline produces a nonzero exit or hosted 503. A writer blocking the monitor for two seconds also produces a stalled result. A timeout or missing measurement is not a healthy zero. Alert on that exit or a missing monitor heartbeat. Track on_time/total, maximum delay, failed work, corrections, expired leases, overdue sources, queue age and delivery counts. Two failed checks or two overdue intervals open one incident. A healthy check closes it. Price gaps remain visible even on successful HTTP responses.
- Inspect Settings for last attempts, successful checks, next checks, delivery attempts and incidents. Today shows outstanding or failed jobs. A redacted reason and hashed job key appear in worker logs. Query `work` by kind, state and due date privately. Avoid logging payloads, raw exception bodies, request URLs, mail destinations, authenticated headers or connection strings. Turn off SQL echo and public request logging.
- Leases expire after 90 seconds. A stale token cannot commit. After six attempts inspect the quarantined job and correct the underlying cause. Once resolved, use `(cd services/api && .venv/bin/python -m app.cli retry 'daily:2026-08-04')` with the actual failed key, MODE and DATABASE_URL exported. Only failed non-mail work can be reopened. Rerunning jobs keeps the same business keys. New recurring poll windows are independent.
- The private inbox is authoritative. Test channel takes no recipient. Capture records can be inspected under Delivery history. Hosted opt-in binds the verified owner's address digest to the preference version and intent. Daily email requires matching opt-in at cutoff and publication, with a final channel check at send. A single revised input produces one inbox notice across affected briefs. Check historical backlogs before restarting a sender. Destination mismatch cancels delivery. Connect failures and rate limits can retry. A timeout after a possible send or a crash in sending state becomes uncertain. Check provider activity privately before any manual follow-up. No automatic resend is allowed. Accepted means handoff, not device receipt.

## Backup, retention and recovery

Run `make restore` with PostgreSQL 16 client tools. It targets research_demo on LOCAL_PORT (default 55439) and the matching absolute OBJECTS directory (default .private/demo). Use version 16 client binaries on PATH. A newer pg_dump can emit settings the version 16 server rejects. Stop writers first. The script creates a mode-0700 backup directory, dumps the database, copies objects, restores into a new disposable database, runs read-only verification and drops only that new database. The backup bundle remains private. Use `make replay` for all reports or `(cd services/api && .venv/bin/python -m app.cli replay REPORT_UUID)` for one. A missing or changed object blocks replay and identifies the unavailable revision. No source client or sender is constructed on the replay path.

For hosted recovery, stop dispatch first. Take consistent PostgreSQL backups or a Neon recovery point and retain the corresponding private object generations. Copy the selected generations into files named by their SHA-256 keys. Restore the dump into a separate local database ending in _connected, using isolated credentials, no provider secrets, no hosted flags, no worker, and egress denied except local Postgres. Point OBJECTS at the copied directory. Set PGOPTIONS to `-c default_transaction_read_only=on` and run `make verify`. Compare known artifact digests before resuming ingestion. Reconcile expired leases and uncertain sends first. Never reinitialize a connected workspace as a demo.

Retain evidence for the permitted review period. No automatic expiry deletes cited records. Evidence expiry affects eligibility. If deletion is mandated, stop collection, identify dependent reports via report_input and dependency, apply the approved deletion to private objects, normalized database copies, report artifacts and backups, and mark impacted history unavailable. There is no automatic provider-specific legal purge. For local maintenance with workers stopped, `(cd services/api && .venv/bin/python -m app.cli quarantine offline)` moves unreferenced hashes older than seven days to .quarantine. Review before removal. For GCS compare generation inventories with database references before removing abandoned objects.

## Hosted pilot

The [container](../Dockerfile) serves the built client and API from one origin. [Hosted commands](../infra/hosted.sh) are operator tools for existing infrastructure. They were not deployed here. Build and scan a tagged image in the approved registry and pin its digest. Use an existing private Neon database with direct TLS URLs containing `sslmode=verify-full` and trusted CA roots. Avoid transaction-mode pooling for migrations.

1. Prepare a private GCS bucket with uniform access, public access prevention, version retention and appropriate regional residency. Give the worker object creator and viewer permissions. Deny public object URLs. The web API serves scoped normalized fields from Postgres. Give no object rights to the UI or monitor.
2. Use dedicated research-api, research-worker, research-watchdog and research-migrate service accounts plus research-tick and research-check scheduler identities. Only the migrator owns DDL. Give runtime database roles SELECT on the required schema and sequence use for inserts. For revision 003 grant API and worker INSERT on availability for the triggers. Grant API, worker and watchdog SELECT on availability and UPDATE on its confirmed column. Confirm the grants with the deployed runtime identities before enabling schedules. The API inserts versions, entities, commands, claims, dependencies, work and deliveries. The worker appends evidence, checks, investigations and publication records and updates workflow, incident, heartbeat and throttle state. The monitor inserts scheduled runs, work, incidents, inbox and delivery intents and can close incidents. Grant only the needed updates. No runtime role needs DELETE, TRUNCATE or schema ownership. Budget up to 30 runtime connections plus migration and recovery capacity.
3. Set up Secret Manager entries db-api, db-worker, db-watchdog, db-migrate, owner-sub, owner-email, sec-id and tiingo-token. Grant each service access only to its referenced versions. Configure an HTTPS load balancer with IAP, a serverless NEG, only the owner's IAP access and only the IAP service agent as web invoker. Use the exact [signed IAP audience](https://docs.cloud.google.com/iap/docs/signed-headers-howto), issuer, subject and matching verified email. No wildcard origins. The internal services accept distinct [Google service identities](https://docs.cloud.google.com/run/docs/authenticating/service-to-service) and audiences. Verify that the scheduler token is passed intact for application validation. Do not bypass validation to diagnose a denied request.
4. Set PROJECT, REGION, IMAGE (digest), BUCKET, ORIGIN (HTTPS with no trailing slash), IAP_AUDIENCE, TICK_SUB and CHECK_SUB (numeric service account IDs). After separate rollout approval, run `infra/hosted.sh migrate`, then `infra/hosted.sh services`. Verify owner access and denial of wrong subjects, forged headers, direct ingress and cross-origin writes. Check private storage and authorized read-only sources. Run `infra/hosted.sh schedules` last. Alert independently on Scheduler failures, monitor silence and watchdog 503 responses. Monitor the first full exchange session.
5. Email defaults off. To separately enable it, provision mail-from and mail-key for a verified [Resend sender](https://resend.com/docs/api-reference/emails/send-email), scope the send secret to the worker, set EMAIL_ENABLED=1 and roll both services together. Only the verified owner can opt in from Settings. Hosted channel tests then send actual mail. Never do this in development, CI or replay.
6. On failure pause both Scheduler jobs. Preserve evidence, inspect the last committed keys and return to a compatible image. Use forward additive migrations and preserve the prior manifest readers. Do not drop data to roll back. After verification restore scheduling, observe bounded catch-up and reconcile any longer gaps.
