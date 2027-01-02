# Trading Research operations

## Local boundary

Use one database per workspace. Each has a permanent mode marker checked by migrations and process startup. Local URLs use the SQLAlchemy `postgresql+psycopg` driver on loopback and end in `_demo`, `_test` or `_connected`. Web access requires a loopback peer and Host. The production server disables forwarded headers. Mutations require a custom header and reject foreign browser origins. There is no local user login. Use a private, trusted workstation without network forwarding. Replace the sample local Postgres password before storing private data, especially on multi-user hosts.

Use the checked-in Compose configuration or an equivalent PostgreSQL 16 cluster. The bootstrap SQL creates the other databases on first volume initialization. On an existing cluster create only missing databases. Test fixtures clear the test database. Browser automation clears a separate database named research_browser_demo. Keep `OBJECTS` absolute, private and unique per database. Its default is `.private/<mode>` outside the bundle.

### Upgrading an existing workspace

Stop the worker, API and watchdog, preserve a matching database and object backup, then run `make migrate` against each intended workspace with its own MODE and DATABASE_URL. Build the matching client with `make build`. Restart only compatible services. Migration 003 adds an availability table, indexes and insert triggers. Existing originals stay readable. The migration cannot infer historical commit times. Revisit any pre-upgrade live comparison before relying on it.

Connected writes to versions, polls, evidence, theses and reports get markers in the same transaction. A subsequent transaction confirms committed rows against the database clock. Worker and watchdog sweeps recover pending markers. Historical queries use the prefix confirmed at cutoff, while freshness and market-session expectations use the actual cutoff. A crash or delayed confirmation may postpone a finding to the next report. Keep worker and database clocks synchronized and use the serialized application writers. Investigate old markers with `select count(*), min(written) from availability where confirmed is null`. Never backdate confirmation. Demo and test fixtures use their explicit clocks.

## Historical research

Use `make history-local` for an automated run or `make history-serve` to build and keep the UI open. Both use a new native PostgreSQL 16 cluster, random local password, private object directory and ephemeral loopback port. Each leaves a private bundle in .private. Keep the bundle private, including its password file. The local cluster stops on exit. Keep external egress blocked. The API listens on 127.0.0.1 port 8000. No other service needs to be running.

For a persistent workflow use a fresh local PostgreSQL 16 database with local authentication. This example assumes the existing development cluster on port 55439 with its sample password. Use the matching client settings for your own cluster. Avoid the sealed provider and prior demo databases.

```sh
umask 077
export MODE=demo PGUSER=postgres PGHOST=127.0.0.1 PGPORT=55439 PGPASSWORD=local
export DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/history_demo"
export OBJECTS="$PWD/.private/history-objects"
createdb history_demo
make migrate
make history-sync ARGS=--preview
make history-demo
PGOPTIONS="-c default_transaction_read_only=on" make history-verify verify
RESTORE_SOURCE=history_demo LOCAL_PORT="$PGPORT" make restore
make build api
```

`history-demo` runs the scripted protocol checks once, imports all local files, prints the amendment sequence, freezes two views, previews and confirms the generated synthetic triple, and registers an exploratory trial. A repeat rechecks the inventory and existing result. Use **Inspect frozen snapshot** or select an ID under **Recent frozen datasets** to reopen the pinned evidence at its original effective date and cutoff. For a files-only workspace start with `make history-sync` and freeze in Research. A fresh 2025 observed cutoff will have no evidence because real imports occurred later. Use reconstructed mode for the fictional timeline. Latest is exploratory.

| Operation | Command or response |
| --- | --- |
| Estimate requests | `make history-sync ARGS="--plan bars-minute --start 2025-11-28 --end 2025-12-01 --assets CHIP"`. Daily, bars-day, bars-minute, observations and file plans are estimates. No user-selected request goes to a provider. |
| Stage local files | `make history-sync ARGS="--through 2025-1"` imports reference and daily files, then repeat through pending, amended, restated, corrections and repair. Omit --through for all. --start and --end select intersecting whole half-year files, including all instruments. Reference data is one file. Add --preview for actual file expectations. |
| Resume or catch up | Repeat the same command. A failed chunk leaves a reason and can retry immediately. A crashed claim expires after two minutes. `make history-sync ARGS=--tick` rereads overlapping files from seven calendar days before the contiguous daily boundary. Use the full sync after an interrupted multi-file revision import. |
| Older repairs | `make history-sync ARGS="--repair corrections"` includes WATT action revisions and the ARCH retraction. `--repair repair` restores the December NOVA close. These are fixed private revision files. A complete file watermark does not imply a valid close for every name. |
| Additional paper preview | Copy the full frozen ID into SNAPSHOT. Run `make history-preview ARGS="--snapshot $SNAPSHOT"`. Check session count, assets, action count and dataset digest, then set TOKEN to the returned preview token. |
| Confirm and run | `make history-confirm ARGS="--snapshot $SNAPSHOT --token $TOKEN"` with the same workspace. A stale head requires fresh preview. Retry the original token after an interrupted confirmation. Use Experiments to inspect queued or failed work. `PAPER=off` blocks the bridge. |
| Verification | `make history-test` resets research_test only. `make history-verify` requires a frozen snapshot. Missing files, changed rights, mismatched engine or damaged evidence require investigation and matching-source restore. Never restamp. |

Stop all writers before backup. Archive the complete source including untracked runtime files, uv.lock, the private object tree and a custom-format pg_dump together. Migrate a **copy** from 008 to 009. This adds four tables and leaves existing engine identities intact. Run the original branch verification as well as general verification. The restore drill copies objects and uses a separate database under read-only verification. For rollback restore the 008 dump and objects under their matching archived code and lock. No in-place downgrade is supplied. Reset is destructive and only for disposable demo workspaces. The normal offline quarantine includes history references.

## Offline provider workflow

**Use schema 011 and a dedicated fictional workspace. All external dispatch remains held.** The [quick start](../README.md#try-the-offline-provider-workflow) uses the normal locked dependencies plus websockets and PyArrow. Use a private workstation with local PostgreSQL 16 and external networking disabled after installation. No provider credentials are read for requests. Local peers bind to 127.0.0.1 on ephemeral ports and use only fake credentials.

- `make provider-doctor` emits a configuration-only JSON report. No SQL, file changes or probes. Settings → Provider readiness and `(cd services/api && .venv/bin/python -m app.integrations.cli doctor --workspace)` add read-only local SQL health. Presence refers to that process. An unchecked operation has no live evidence. Local success describes a prior check. Cache age is measured from receipt. A stream handshake does not imply continuing coverage.
- `make provider-local` starts a fresh native cluster using a generated local password, creates provider_demo, migrates, compares the demo and verification JSON, then stops its server. Each private bundle contains the database, local password, objects, server log and both JSON files. Protect and archive the entire directory. A new run creates another bundle. For a persistent interactive session use the dedicated Compose commands in README.
- With your own running PostgreSQL 16, set PGHOST=127.0.0.1, PGPORT, PGUSER and local authentication. Use the following commands once with an unused database name ending in provider_demo. Use a different private root for every workspace.

```sh
umask 077
createdb lab_provider_demo
export MODE=demo DATABASE_URL="postgresql+psycopg://$PGUSER@127.0.0.1:$PGPORT/lab_provider_demo"
export OBJECTS="$PWD/.private/lab-provider" RESTORE_SOURCE=lab_provider_demo LOCAL_PORT="$PGPORT"
make migrate provider-demo
PGOPTIONS="-c default_transaction_read_only=on" make provider-verify
make verify restore
```

The script builds an actual M1 daily report, captures the stream alert and withdrawal locally, repairs a disconnect and stops. It stores three FRED responses and one paper dataset. The February query shows the January value from a historical window. The later March response contains both windows. The recorded retrieval and confirmation clocks control what the application could have known. The current import is reconstructed. No date implies an intraday release. Replay compares stored digests, normalized examples, metadata, report dependencies and M4 journal effects. A repeated completed demo uses replay. A partially written demonstration is deliberately refused. Preserve the failed workspace for diagnosis and run another in a new database. Avoid mixing demos, workers or new imports into this sealed example. Reset-demo includes the new tables and destroys the evidence.

### Policy and recovery

Available overrides are PROVIDER_SEC, PROVIDER_TIINGO, PROVIDER_ALPACA, PROVIDER_FRED and PROVIDER_LOCAL. Each defaults to offline. Try `PROVIDER_ALPACA=disabled make provider-doctor`. Disabled blocks processing. The full demonstration requires all five offline. Strict-free (`strict-free`) and budgeted (`budgeted`) require separate evidence that only tests supply. No environment variable, owner action or credential authorizes outbound access. Live, worker retries and smoke share the M1 release hold. Keep the M1 identity, role and throttle requirements for a future approval. No new account or paid service is required.

| Capability | Evidence and limits |
|---|---|
| SEC submissions and facts | Identification would use SEC_ID in User-Agent. Ten-digit CIK, fixed SEC archive links, up to two older pages and ten notices. A notice without matching facts leaves the comparison pending. |
| Tiingo daily | TIINGO_TOKEN would use Authorization. Up to 366 days between endpoints or M1's 14-day overlap. Both sessions must be present together. The local validator checks one adjustment factor across OHLC and the split ratio across consecutive sessions without cash distributions. Its tolerance is the larger of 0.0001 price units and 0.01% of the expected price. Confirm actual rounding and action conventions before activation. Action fields do not establish a payment date. |
| Alpaca stock bars and updated bars | APCA_API_KEY_ID and APCA_API_SECRET_KEY would use backend headers or the socket auth message. IEX raw only, ten symbols, 1Day sample or 1Min repair, 16 pages, no inferred empty minute. A changed tail, denial or missing minute blocks coverage. Wait for the retry and repeat the whole overlap. Final values cannot establish intervening revisions. |
| FRED v1 | FRED_API_KEY would enter the query only at serialization. Keep HTTP debug tracing disabled. Original units, explicit observation and real-time bounds, 16 pages and at most 10,000 observations. A dot is unavailable. Frequency, unit labels and publication remain unknown. |
| Files | Private owner CLI only. No keys, server-side path input, remote filesystem or automatic trial. |

The shared ledger charges each synthetic connection, page and retry once within this database. The local ceilings are 30 per rolling minute and 300 per UTC day per synthetic provider, with lower simulated operation limits. SEC reservations are spaced by at least 500 ms. This does not certify actual network timing under stalls. Both unclaimed and interrupted dispatches count toward usage. M4 fixture-only pages use their original separate account. An ambiguous attempt consumes capacity through reset. Never delete a reservation to retry. A read or stream lease lasts 90 seconds. A second identical read can retry after the active one finishes. A dead writer loses publication rights on expiry. The client bounds reads to three attempts with jitter. Long Retry-After values, including dates, defer subsequent work. Authentication failures pause for 60 seconds. Diagnose the identity and grants before another attempt. Three sequential transient failures block the operation for at least a minute, followed by a single probe.

HTTP uses a four-second socket timeout, a 12-second read deadline, identity encoding and a 4 MiB page limit (32 MiB for SEC). The logical transfer limit is 32 MiB. Completed normalized results are limited to 4 MiB each and 512 per workspace. Default reuse is 60 seconds within one loopback peer. Replacing the peer requires fresh evidence. Cache age in Settings describes the last stored result even after its peer stops. A repair always requires a new overlap. Expiry blocks reuse while preserving the private audit history. No automatic legal purge, shared cross-database accounting or continuous live collector is provided. Archive before capacity is exhausted. Rights, territory, purpose, retention, effective dates, entitlements, account headroom, dedicated non-billable allocation or enforceable monetary ceiling, clock integrity, independent same-feed coverage and explicit owner approval remain prerequisites. After future release review, verify each operation independently with delivery disabled. Do not infer approval from a successful local run.

### Daily file contract v1

Use an unseeded local demo database migrated to 011 with a separate absolute OBJECTS root. Keep PAPER enabled. Generate equivalent valid files, invalid examples and a manifest. This example uses CSV. Repeat with daily.json and daily.parquet, previewing each file separately.

```sh
make provider-examples
cd services/api
.venv/bin/python -m app.integrations.cli import --manifest "$OBJECTS/examples/manifest.json" --file "$OBJECTS/examples/daily.csv"
# Inspect coverage, revision, bytes_digest, dataset_digest and preview. Copy the returned preview into TOKEN.
.venv/bin/python -m app.integrations.cli import --manifest "$OBJECTS/examples/manifest.json" --file "$OBJECTS/examples/daily.csv" --confirm "$TOKEN"
```

The manifest is UTF-8 JSON, up to 128 KiB. Example schema by value follows.

```json
{"version":1,"start":"2026-08-03","end":"2026-08-05","stream":"LocalDaily","revision":1,"source":"Fictional tape","universe":["LAB0","FABX","LAB1"],"currency":"USD","vintage":"synthetic","basis":"raw-actions","lag_minutes":90,"actions":[]}
```

The reviewed v1 reader requires inclusive first and last XNYS sessions in `start` and `end`. Regenerate earlier examples in a new private directory or add independently verified boundaries and preview again. Deriving the dates from the received rows defeats truncation detection. The existing M2 JSON contract is unchanged.

Use the [paper history rules](#json-inputs) for instruments, lag and explicit actions. Action amounts are decimal strings. This reader supports raw-actions only. Supply exactly one row per instrument per XNYS session. Use UTF-8 CSV with header, JSON array of objects, or flat Parquet string columns. Fields are day (YYYY-MM-DD), asset (exact stable ID), open and close (positive plain decimal text, up to eight fractional digits), and optional known (blank or common offset timestamp at or after close). Example row is `2026-08-03,LAB0,100,103,`. Row order is immaterial. No level, flow, extra columns, missing sessions or duplicate instruments. At most 12,600 rows and 4 MiB per file. Parquet additionally limits footer to 128 KiB, 64 groups, batches of 16, 4 MiB declared uncompressed and 4 MiB decoded. Use trusted local exports. These checks do not sandbox native codecs.

Confirmation rereads both inputs and checks the preview digest against the current stream head. Repeat the exact confirmation safely. Correct prices using the next full revision. Preview again after a change. The three generated sources converge on one revision in Experiments. A failed concurrent confirmation can leave an unreferenced private object. Follow the existing offline quarantine procedure. Preserve the original source bytes separately for audit.

### 007 compatibility

Stop writers. Save the exact tree including untracked runtime files, uv.lock, a PostgreSQL custom dump and private objects together. Restore to a fresh local database and check it with the original engine under PGOPTIONS read-only before upgrading a second copy. Use `make migrate` on the second copy. Compare reports, trials, decisions, review histories, stream receipts and private bytes. Replay the stream with `make stream-verify`. Keep old paper and review runs on the matching engine. The new dependency and review hashes intentionally block replay. Do not combine engine generations, relabel inputs or downgrade in place. Restore the original bundle into another empty workspace for rollback. Preserve the new build separately.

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

Run `make paper-worker` continuously or `make paper-tick` for one sweep and up to 20 jobs. The paper consumer uses wall-clock leases even with a stopped scenario clock. REPORTS=off pauses daily and weekly publication while allowing paper work. It is safe to restart the consumer. Lost tokens cannot publish. A scheduled evaluation is identified by trial (including its portfolio), session and revision. The first review after close uses the inputs confirmed by that review. A missed window stays blocked. Reconfirm practice holdings within 24 hours of each signal close. The separate journal uses those reviewed snapshots. The paths start at the first eligible forward evaluation using its practice snapshot and subsequently rebalance their own capital. Earlier missed decisions stay in the journal. A restated raw price or deposit in the ledger period, or a changed prior action, stops the forward calculation. Fork a separate study. A later distribution adjustment must refer to original ex-date units even across a split. Changes to a snapshot do not rewrite the paths or imply executed activity.

For a scripted walkthrough, use only a disposable demo with no prior paper imports. Follow the README. The scenario sets the paper clock to October 30, independently of the M1 August clock. The correct and close commands advance it deliberately. Do not mix the scenario with personal files.

Check failed work in Experiments. Query work by kind='paper' and state locally. After restoring an unavailable input, use the existing CLI retry command with the exact paper job key. A deterministic rule failure requires a new trial. A published result and its five ledger streams live in a verified private object linked to its immutable PostgreSQL manifest and summary. The replay button recomputes without writing. `make paper-verify` checks the complete local paper inventory. `make verify` also checks M1. A code mismatch requires restoring the pinned source and uv.lock. Keep old working copies. The independent review changed the paper source digest. Preserve the pre-review workspace with its matching code for offline replay. Use a fresh workspace for the revised engine. A single verification process cannot replay a mix of engine versions. Never silently restamp a run. Quarantine retains both dataset and result hashes.

Stop the paper consumer and restart the API with PAPER=off to retain reading and replay while pausing new work. For rollback keep revision 004 and its backup. Use compatible code on the upgraded database or restore a matched pre-upgrade pair in isolation. Do not run an old reset or quarantine command against 004.

## Isolated weekly review

Revision 005 adds a review clock, append-only event streams with separate commit markers, an extraction reservation ledger and a dedicated paper exchange journal. Migration leaves daily objects and paper engine inputs untouched. Stop writers, dump 004 with PostgreSQL 16 and copy its exact private object directory and checkout before upgrading. Run `make migrate build verify` on populated demo data. On an empty database, seed a scenario before verification. Roll back by restoring both pre-upgrade copies into an unused database and directory with the old checkout and uv.lock. Keep the newer history separately. Never reseed to migrate.

### Offline walkthrough

Use an empty database ending in `_demo` with its own absolute OBJECTS location. The [README](../README.md) includes Compose setup. For native PostgreSQL, set PGHOST=127.0.0.1, PGPORT, PGUSER and local authentication first. These example names must be unused. Use a trusted local machine, leave provider variables unset and keep the API bound to loopback.

```sh
createdb weekly_demo
export MODE=demo LOCAL_PORT="$PGPORT" RESTORE_SOURCE=weekly_demo
export DATABASE_URL="postgresql+psycopg://$PGUSER@127.0.0.1:$PGPORT/weekly_demo"
export OBJECTS="$PWD/.private/weekly"
make setup build
make investigation-demo STEP=original
make api
```

Continue in another shell with the same exports. Refresh the browser between steps. The stages are cumulative, record milestones and never rewind. The populated 004 demo can migrate to 005. Preserve any existing 005 review history with the matching source and lockfile. Use a fresh database and object directory for this review build. Mixing engines can leave a workspace impossible to verify with a single build. The M3 seed deliberately refuses to mix its synthetic history into an existing study.

| Command | Expected result |
| --- | --- |
| `make investigation-demo STEP=amended` | Research retains −10% beside +2%. Inspect two conflicting shipment accounts and the missing peer. Review LAB0 and LAB10 without changing the portfolio. |
| `make investigation-demo STEP=missing` | Only four shares recorded. A statement mismatch blocks attribution. |
| `make investigation-demo STEP=unmatched` | Two fills and a cancellation. The balances tie but allocation is still unresolved. |
| `make investigation-demo STEP=reconciled` | Scripted confirmation of Lab-10 links. Review the four counterfactuals and observed close separately. |
| `make investigation-demo` | First Saturday issue, local timeout recovery and paper differences. Repeat safely. |
| `make investigation-demo STEP=correction` | F3 replaces F2 with a $2 fee. Closing equity falls to $1,047 and comparisons disappear. The first weekly issue survives. |
| `make investigation-demo STEP=restored` | F4 restores the $1 fee. Review corrected and original issues in Today. |
| `make investigation-demo STEP=catchup` | Recover through November 7 with separate Saturday cutoffs, a scripted M2 resize, a rejected trial and a second, incomplete Practice interval. |
| `make investigation-verify verify` | Recompute retained review outputs and check all daily objects and paper runs. Stop all writers before `make restore`. |

For hands-on review stop at missing. In Portfolio download complete.csv. Use Enter one event for F2 or select the full file, preview, confirm, then match Tape/F1 and Tape/F2 to Lab-10. Reimport the full file after manual entry to include cancellation C1. Import correction.csv and restore.csv in sequence and explicitly rematch each replacement. Open Earlier balances and matches. An unrelated execution remains in equity. A changed tab must refresh and preview again. Keep owner experiments and the scripted walkthrough in separate databases.

### Activity contract v1

Only synthetic intervals and approved instrument IDs are available. Do not upload real statements. The JSON body of `POST /v1/fills/imports` contains one field, `csv_text`. Both entry methods use the same UTF-8 parser. Maximum 256 KiB, 500 rows, 1,024 field characters per row, exact header order, explicit decimal strings up to eight fractional places and an ISO execution timestamp with offset. Use opaque aliases. The synthetic examples are available at `GET /v1/fills/examples/complete`, `missing`, `correction` and `restore`.

```csv
version,portfolio,source,order,event,asset,side,kind,executed,quantity,total,price,currency,fee,settlement,reference,convention
1,Lab,Tape,A,F1,FABX,buy,fill,2026-08-04T10:00:00-04:00,4,10,101,USD,1,2026-08-05,,incremental
1,Lab,Tape,A,F2,FABX,buy,fill,2026-08-05T11:00:00-04:00,2,10,103,USD,1,2026-08-06,,incremental
1,Lab,Tape,A,C1,FABX,buy,cancel,2026-08-05T12:00:00-04:00,4,10,0,USD,0,2026-08-05,,incremental
```

Use buy or sell. Quantities and total order size are positive and in shares on the execution date. Adjust the order total across splits. Cancellation covers the full open remainder only and carries zero price and fee. Use a new event ID and a same-source reference for correct or reverse. Correct replaces a live fill on its original order, instrument, side and time. Reverse mirrors the exact economic fields. The parser cannot detect cumulative numbers deliberately mislabeled incremental if all controls also agree. Only same-session or following-session settlement is supported. Buys consume funds immediately. Pending sales do not finance new buys. Opposite sides at an identical timestamp are rejected because event IDs do not establish funding order. Supply source timestamps with sufficient precision or leave the batch unconfirmed. Split-adjusted shares and reference prices keep a pure split out of timing gains.

Use the existing X-Research and Idempotency-Key headers. Confirm the returned digest at `POST /v1/fills/imports/{id}/confirm` with If-Match set to the preview's prior revision. Use `POST /v1/portfolios/{id}/matches` with event (source/event), proposal (ID or unrelated) and If-Match for the latest book. Inspect `GET /v1/portfolios/{id}/attribution?rev=2`. Commands return 409 for conflicting keys, 412 for stale versions and 422 for invalid confirmations. Row-level errors appear in preview and prevent confirmation. Raw uploads are never retained. Private normalized rows, previews, command responses, event revisions and statement controls live in the local database and backups.

After catchup, try the following row with the same header against Practice. Explicitly link the 40-share sale to the October card. The $49,800 statement then reconciles against the five verified paths. Use the November 2 raw mark and same-session settlement for this synthetic exercise.

```csv
1,Practice,Tape,A,F1,CHIPS,sell,fill,2026-11-02T10:00:00-05:00,40,40,98,USD,0,2026-11-02,,incremental
```

### Scheduling and cost controls

The weekly consumer shares the existing leased PostgreSQL queue. `make worker` and `make tick` drain daily work first. `make investigation-tick` processes just review work. Only the local demo and tests can enter this path. The demo's daily and paper clocks remain independent. The owner reads the later review boundary. Advance scenario time explicitly with the stages above. The Saturday schedule uses Pacific calendar time and a previous-exclusive, current-inclusive visibility window. Late corrections append a dated addendum. Missing weeks recover oldest first in bounded sweeps. Weekly inclusion of daily publications, cards, decisions and trial outputs waits for their first observation by the review process and their source time. An outage can defer them to the following issue. Quiet requires no journal changes or known gaps. Catch-up after the missed August 12 investigation produces partial issues even in otherwise empty weeks. A delayed tape uses the universe confirmed by session close and before that tape. No live polling is implied. A sleeping laptop cannot deliver on time.

Set `REPORTS=off` on the worker to hold publication while continuing due research and screens. This does not undo existing intents. The scripted seed itself includes the historical daily fixtures. Opt-in notifications use local capture only. Use `work` to inspect failed investigate, screen or weekly jobs. After fixing a transient problem, retry the exact key as described below. The same investigation retains its prior attempts. A changed basis requires fresh work. A changed code digest requires matching binaries and lockfile. Never edit a manifest to make replay pass.

The optional extraction contract accepts test recordings only. No secret activates it. The default budget is zero, and regular reporting never waits for inference. The strict-free fixture verifies one approved synthetic template, a dedicated non-billable profile and plan evidence younger than a day. It limits requests to two per investigation and ten per rolling day across providers. Lower per-account request, token and neuron windows also apply. Missing usage and interrupted dispatch keep the maximum reserved. No paid fallback exists. Gemini remains disabled. No pricing, account terms, real model quality or production consent has been verified.

`make sandbox-demo` explicitly runs the fictional paper session. The separate local journal and runner never process a recommendation or use credentials. No trading command is registered on the web server. Inspect `GET /v1/paper-differences` or Portfolio. A timeout requires lookup, never a second send. If lookup cannot prove identity, leave the session frozen. A missing dividend stays separate from unexplained residual cash. The simulator provides no evidence about a real broker.

## Connected local operation

**Hold.** The following runbook is for a separately authorized operator after evidence and release review. Do not run connected smoke checks during isolated development.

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

The Phase 5 binary blocks provider reads in both smoke and worker paths. Starting a worker can still process other jobs. The intended future smoke commands are opt-in. They reserve throttle slots, make read-only requests and validate normalized results without persisting a watchlist, provider payload or report. The SEC check needs an identifying `SEC_ID` containing an organization and a real contact email separated by a space. The daily check needs an authorized `TIINGO_TOKEN`. The connected worker requires both. A local owner process can start without those secrets. Source diagnostics then depend on a running worker. Local notifications always use capture.

Start at Today and create a question. For the SEC pilot use Apple Inc., CIK 320193, and a fund such as SPY if entitled. The owner supplies the name and CIK mapping. Confirm the identifier in the source record. Add at most ten peers and ten fund symbols per list. Shared lists affect all attached questions. The fastest active cadence wins per source. A standalone list starts polling when attached to an active question.

### Supported evidence

- The [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) supply submissions, acceptance times and company facts. Inspect [Apple's June 2025 filing](https://www.sec.gov/Archives/edgar/data/320193/000032019325000073/aapl-20250628.htm) for the consolidated net sales line and its three-month and nine-month columns. The implementation accepts 10-Q and 10-Q/A, US GAAP `RevenueFromContractWithCustomerExcludingAssessedTax`, consolidated USD, Q1–Q3, 84–98 inclusive days and matching fiscal quarters one fiscal year apart. Both boundaries must be 357–373 days apart and durations must differ by at most three days. If the current accession supplies a standalone USD comparative column for the prior year, its dates and value must match the earlier quarter. A disagreement blocks the calculation for manual review. The dormant legacy parser allows an absent comparative. The Phase 5 disclosures adapter requires the comparative when a pair of annual counterparts is requested together. Reconcile these policies before any connected release. Other concepts, derived Q4, segments and year-to-date substitutions are unsupported. This method can abstain on legitimate fiscal transitions.
- Submissions are reread with up to two supplemental pages and ten quarterly accessions. Each notice has its own accession-specific SEC document link. The adapter uses structured fields without downloading or executing HTML. A missing field stays pending through bounded retries, then appears as failed work. The next six-hour reconciliation can recover it. Recheck the selected concept and filing manually when a company changes taxonomy. A withdrawal requires affirmative evidence. Disappearance from a page never deletes a fact.
- [Tiingo daily data](https://www.tiingo.com/documentation/end-of-day) uses header authentication and a 14-calendar-day overlap. The expected session changes after both 90 minutes past close and 17:30 New York time. This conservative policy also applies to early closes. The owner sees raw USD close and the change between two consecutive split- and dividend-adjusted closes. The response must contain both expected sessions together. A missing session suppresses the change even when cached prices exist. The stored observations retain the action fields. No causal relationship with a filing is inferred. Adjustments outside the overlap require a separately reviewed backfill.
- Fixed HTTPS origins, strict identifiers, no redirects, 8-second request timeouts, a 32 MiB decoded response ceiling and database-reserved 500 ms slots per provider limit requests. Follow [SEC fair access](https://www.sec.gov/about/developer-resources), including any other processes sharing the same egress, and verify Tiingo entitlements, volume, display and retention rights before enabling the feed. The application stores normalized fields and locators, not full responses. Do not enable an account whose terms forbid this private retention.

## Scheduling and incident response

Run `make worker` continuously or invoke `make tick` every minute. A local worker waits ten seconds between bounded drains. Each drain starts at most 50 jobs within a 40-second start budget. A final operation may continue beyond that budget. The worker never holds a transaction across provider, object or email calls. Stop it with Ctrl-C. Restarting the same command recovers outstanding work.

- SEC runs every 5–15 minutes on exchange days from 05:00 through 18:30 Pacific. Prices reconcile every 30 minutes between close and 18:30 Pacific. Outside coverage each source is checked every two hours. Expected prices and connectivity are separate. Pending facts and skipped peer reports remain visible.
- XNYS sessions and early closes come from the locked calendar, currently configured for 2020–2035. Review calendar changes and extend the range before expiry. A brief uses the exchange session date at the owner's wall time, default 18:15 America/Los_Angeles. Use a timezone and time after the data window for complete same-session prices. Earlier cutoffs can show the prior eligible session. Cutoffs and schedule versions survive retries. The sweep scans from the first question and registers at most 32 missing active sessions each pass, oldest first. Wait for catch-up before reading the denominator. Time edits apply when neither the old nor proposed time has passed. A missed report cannot suppress subsequent changes. The comparison starts at the latest earlier brief published by cutoff. Only active research generates briefs.
- Set `REPORTS=off` on the worker to continue investigations without rendering briefs. The independent watchdog can still register due runs. Re-enable publication by restarting without that override.
- Run `make watchdog` independently each minute. It registers missed cutoffs, checks incidents and emits JSON. Inspect failed work separately. A nonzero failed count alone does not trip the watchdog, including the deliberately incomplete fund-overlap example. A heartbeat older than five minutes, a missing brief ten minutes after cutoff, an overdue source, or work still ready or expired five minutes past its deadline produces a nonzero exit or hosted 503. A writer blocking the monitor for two seconds also produces a stalled result. A timeout or missing measurement is not a healthy zero. Alert on that exit or a missing monitor heartbeat. Track on_time/total, maximum delay, failed work, corrections, expired leases, overdue sources, queue age and delivery counts. Two failed checks or two overdue intervals open one incident. A healthy check closes it. Price gaps remain visible even on successful HTTP responses.
- Inspect Settings for last attempts, successful checks, next checks, delivery attempts and incidents. Today shows outstanding or failed jobs. A redacted reason and hashed job key appear in worker logs. Query `work` by kind, state and due date privately. Avoid logging payloads, raw exception bodies, request URLs, mail destinations, authenticated headers or connection strings. Turn off SQL echo and public request logging.
- Leases expire after 90 seconds. A stale token cannot commit. After six attempts inspect the quarantined job and correct the underlying cause. Once resolved, use `(cd services/api && .venv/bin/python -m app.cli retry 'daily:2026-08-04')` with the actual failed key, MODE and DATABASE_URL exported. Only failed non-mail work can be reopened. Rerunning jobs keeps the same business keys. New recurring poll windows are independent.
- The private inbox is authoritative. Test channel takes no recipient. Capture records can be inspected under Delivery history. Hosted opt-in binds the verified owner's address digest to the preference version and intent. Daily email requires matching opt-in at cutoff and publication, with a final channel check at send. A single revised input produces one inbox notice across affected briefs. Check historical backlogs before restarting a sender. Destination mismatch cancels delivery. Connect failures and rate limits can retry. A timeout after a possible send or a crash in sending state becomes uncertain. Check provider activity privately before any manual follow-up. No automatic resend is allowed. Accepted means handoff, not device receipt.

## Backup, retention and recovery

Run `make restore` with PostgreSQL 16 client tools. It targets RESTORE_SOURCE (default research_demo, must end in _demo) on LOCAL_PORT (default 55439) and the matching absolute OBJECTS directory (default .private/demo). Use version 16 client binaries on PATH. A newer pg_dump can emit settings the version 16 server rejects. Stop writers first. The script creates a mode-0700 backup directory, dumps the database, copies objects, restores into a new disposable database, runs read-only verification and drops only that new database. The backup bundle remains private. Use `make replay` for all reports or `(cd services/api && .venv/bin/python -m app.cli replay REPORT_UUID)` for one. A missing or changed object blocks replay and identifies the unavailable revision. No source client or sender is constructed on the replay path.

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

## Local immediate alerts

**Engineering exception for fictional practice only.** Migration 006 adds an isolated stream journal. **Use 011 for the current build** for the policy visibility boundary and use the [reviewed working tree](phase-4-review.md). No collector starts at API startup. No provider secrets, hosted flags, internet, mail, push, broker, inference or extra service are needed. Use a private machine and loopback Postgres. Keep external egress disabled and leave `HOSTED`, `K_SERVICE`, `ROLE`, mail and provider settings unset. No flag or account entitlement enables a live stream. Use `MODE=demo` and a separate, empty database ending in `_demo` with an absolute private `OBJECTS` directory. The CLI refuses stream scenarios in test and connected mode. The backend tests alone create isolated test fixtures.

### Install or upgrade

Follow the [README](../README.md#try-a-simulated-alert) for the browser walkthrough. For an upgrade stop API, watchdog and all workers. Save the entire 005 checkout and uv.lock with a PostgreSQL 16 custom dump and the corresponding private objects. Keep the retained copy off the public origin. Verify the backup with the original code first. An example for an unused local target follows. Supply the correct PGHOST, PGPORT and PGUSER, and set RESTORE_SOURCE to the original demo database name. Leave DATABASE_URL on the original until after the comparison. Run these commands only on the disposable fictional source.

```sh
set -e
umask 077
bundle=$(mktemp -d)
pg_dump --no-owner --no-privileges -Fc "$RESTORE_SOURCE" -f "$bundle/005.dump"
cp -R "$OBJECTS" "$bundle/objects"
git archive 81634e824a67e0d90fb8afcb709562a4df283b79 > "$bundle/005.tar"
# This archive applies to the reviewed 005 build only. Preserve any other actual build separately.
make migrate build verify
diff -qr "$bundle/objects" "$OBJECTS"
```

Verify unchanged report digests, paper choices, results, cash, visibility and review revisions against the backup. Do not regenerate history, update hashes or use reset to migrate. Restart only matching services. Keep the full new worktree including untracked files with the 007 backup until it has a committed revision. New stream rows live in PostgreSQL. For a stream-only database create the empty private directory before `make restore`. The general verify and restore paths include stream verification for a local 007 workspace. For a pre-review 006 simulation, archive the original tree, database and objects together. Verify with that exact code before migrating a copy. The new evaluator can disagree with old results in repaired cases. Preserve such runs for inspection and start a new simulation. Never rewrite digests to force agreement.

### Choose a branch

Use one fresh database per row. In a native cluster create an unused name with `createdb alerts_demo` and set `DATABASE_URL="postgresql+psycopg://$PGUSER@127.0.0.1:$PGPORT/alerts_demo"`, `OBJECTS="$PWD/.private/alerts"`, `RESTORE_SOURCE=alerts_demo` and `LOCAL_PORT="$PGPORT"`. Change the name and paths together between branches. `make stream-demo STEP=opening` creates the first six closes and activates the local controls. The initial policy keeps history and enables no interruption. Use `make stream-demo STEP=<name>` for each stage below in order. The stages never roll time back.

| Stages | What to check |
|---|---|
| shadow | One predicted crossing in history, zero dispatches. Start a separate demo for interactive use. |
| capture → correction | Explicit capture scenario with quiet hours off. Original and linked withdrawal each accepted once locally. Repeating either step creates no new intent. |
| opening → crossing → continued | Before crossing, save foreground and disable quiet hours. The next breach after rearming is suppressed by the 15-minute cooldown. |
| opening → disconnected → denied → recovered → fresh | Opt in before disconnect. A recent-history denial leaves a gap. The next explicit repair supplies complete overlapping pages. Two missed episodes enter history quietly. At 09:58 ET the fresh fall may interrupt once. |
| overflow → recovered | The 34 tentative FABX minutes exceed the 32-minute buffer. A complete rebuild from 09:30 restores all five instruments. No historical interruption. |
| capture → close | Reconcile 390 regular minutes for each of five symbols against the independent price tape. The previously missed $99.50 update withdraws the original quietly after close. |
| opening → crossing → correction → filing | For the filing branch first use `make demo STAGE=brief` before opening. Run `make demo STAGE=amending` then the filing step. Repeat the filing step after `make demo STAGE=corrected`. Alternatively run the separate consumer throughout. |

Use `make stream-worker` to run the independent consumer until interrupted. It checks committed research, drains at most 32 batches per pass, handles local capture and scans again after 100 ms. Scenario commands also drain synchronously so a worker is optional. A crashed consumer can resume from the durable cursor. Stop with Ctrl-C. A frozen scenario advances only on injected events or committed filing observations. Keep the machine awake. The collector simulates health, minute, subscription and disconnect frames explicitly. Healthy describes the last simulated check. No wall-clock monitor advances the feed. Two missing minutes while other names trade mark coverage uncertain. A check confirms the gap if still missing. A pending queue also makes the displayed coverage provisional. A sleeping machine has no live coverage guarantee. The ordinary worker never consumes the stream cursor. REPORTS=off retains its research-worker scope.

`make stream-verify` uses a repeatable read-only snapshot. It fails on missing or altered history, a pending tail, an unresolved reference mismatch or an unexplained derived difference. A faithfully replayed denial or outage is still a coverage failure. Check the status in addition to the exit code. To inspect the explanation before an update, read the immutable version via Earlier version. The following private queries show the committed receipt order and corrected evidence. Input sequence is the visibility boundary. Wall times are recorded separately from the fixture clock.

```sql
select seq,body->>'kind',body->>'at',received,written,visible,decided
from stream_input join stream_step using(seq) order by seq;
select seq,episode,revision,previous,body->'proof'->>'percent' as move,
       status,reason,deadline from stream_alert join stream_intent using(id)
order by position;
```

Run `make stream-benchmark` and `make stream-benchmark STEP=cadence` in two further empty databases with independent private directories. Stop other consumers first. Both benchmarks start weekly work at the first crossing and report the number of eligible entries received during that work in `during_review`. Check `batches` for per-frame timings and weights. The accelerated run uses a fixed zero-cooldown policy, ten symbols and 200 precomputed expected acceptances. The cadence smoke sleeps for one real minute between the last baseline frame and the crossing. Review the reported counts as well as percentiles. The health panel uses database timestamps before commit and includes all accepted channels. The benchmark measures the durable capture commit with a monotonic stopwatch. Never infer device latency from either.

### Controls and recovery

- **Mute or stop.** Markets and amendments are independent topics. A basis point is 0.01 percentage point. The market defaults enter at a decline of 200 basis points and rearm at 100. Market validity is at most 120 seconds after interval end, capped at the regular close. Corrections get their own short deadline. Research reversals are valid for 24 hours from the dated comparison. Eligibility and handoff both check the half-open local quiet interval, including overnight and DST folds. Disable quiet hours explicitly. Stop immediately cancels queued or safely failed intents. To resume, reload the policy, clear the stop checkbox and save. Prior alerts stay in history. Saving any policy suppresses pending delivery, including unconsumed filing evidence already visible at the edit.
- **Channel.** Keep a visible tab for foreground. Reload, visibility changes and cursor reset silently load history. A slow reader loses its five-second banner opportunity. Acceptance, reading, dismissal, supersession and expiry are distinct. A read does not trigger a proposal. The local channel test retains a neutral preview in the command table. A single accepted claim can still be lost before display. Check the private history. No OS notification is issued.
- **Coverage.** Inspect Research or Settings for instrument, last durable minute, incidents, audit, retry and reference mismatches. Two missed simulated transport checks disconnect the feed. An explicit disconnect fences the old generation. Retry after the bounded exponential delay with jitter. The fictional reconnect step advances the scenario clock. A missed minute, unresolved action, halt or mapping doubt blocks the affected symbol. A confirmed empty minute breaks the six-close window. Never manufacture a price. No delayed, daily or alternate venue data can fill a gap.
- **Denied history or stuck repair.** Stay blocked on a quota, denied page, incomplete response or conflicting update. The scenario retry is manual. A successful repair leaves queued pre-repair alerts silent. A conflicting update through the audited minute requires another overlap. Wait for access or the quota window and obtain a complete fresh same-feed snapshot. Reservations use the database clock and are limited to 30 per rolling minute and 300 per UTC day across this one fixture account. Each repair permits at most 16 pages. Reconcile a changed tail again from the open. Do not edit the cursor, source, high-water mark or entitlement. Use `STEP=recovered` only on its matching fictional branch.
- **Mismatch or stale worker.** Stop dispatch and preserve the database, private objects and exact code. Run stream-verify and inspect the first divergence and affected scope. Stop old processes before restart. A stale generation cannot append or promote. A disconnected scenario can rejoin through its recovery stage. A failed handshake expires after 15 wall seconds. A correct new reference can clear a quarantine after a fresh comparison. Keep the failed receipt. Unexpected drift requires investigation with the matching build.
- **Capture uncertainty.** Inspect `stream_attempt` by stable alert ID. A proven refusal can retry within validity. Unknown acceptance remains uncertain. Never manually replay an ambiguous handoff. No local test establishes exactly-once external delivery.
- **Pressure.** The input limit is 64 KiB and 100 messages per live frame, 128 queued batches plus one overflow marker, 4,096 receipts and 32 MiB of normalized input per demo. Input limits exclude PostgreSQL overhead, derived history, policies, command logs, WAL and backups. Monitor physical capacity independently. Stop writers before exhaustion, archive a verified bundle and begin a new disposable run. No automatic retention purge. Never remove recovery inputs in place. Missing evidence makes replay unavailable.
- **Rollback.** Stop all writers. Retain the newer bundle separately. Restore the 005 dump to a new empty `_demo` database with `pg_restore --exit-on-error --no-owner --no-privileges -d rollback_demo "$bundle/005.dump"`. Copy the matched objects to another private directory. Use the archived 005 tree and lockfile, point DATABASE_URL and OBJECTS at those copies, and run `PGOPTIONS="-c default_transaction_read_only=on" make verify`. Compare the private inventory before switching. No destructive schema downgrade or connected rollout is supported.

## Strategy research

Run `make strategy-local` for disposable verification or `make strategy-serve` for the interactive [walkthrough](../README.md#compare-fictional-strategies-in-experiments). Both need PostgreSQL 16 on PATH. On Homebrew use `export PATH="$(brew --prefix postgresql@16)/bin:$PATH"`. Keep external networking disabled after setup. The fictional provider peers run only during history preparation.

For persistent use start with the [history workspace](#historical-research) through `make history-demo` in a fresh history_demo database at head. Preserve its DATABASE_URL, absolute OBJECTS and local authentication. Run `make strategy-demo` once to create all four examples or create your own. Run `make build api` for the interactive client. For a CLI example from the repository root use the installed interpreter. Replace SNAP with a full reconstructed daily universe ID from the list. Copy the preview's id and version to ID and VERSION before confirming. The study starts at revision 1. Use list again for each current rev.

```sh
make strategy ARGS=list
strategy_cli() { (cd services/api && .venv/bin/python -m app.strategies.cli "$@"); }
RULE=$(printf '{"snapshot":"%s","family":"rotation","search":true}' "$SNAP")
strategy_cli preview --rule "$RULE"
strategy_cli confirm --rule "$RULE" --id "$ID" --version "$VERSION" --key "register-$ID"
strategy_cli tick --id "$ID" --version 1 --key "first-$ID"
strategy_cli list
PGOPTIONS='-c default_transaction_read_only=on' make strategy-verify
```

- A tick runs one bounded job in the calling process. Experiments polls the validation progress while the study runs. Open run attempts to see prior failures and paths started before interruption. Repeat an ambiguous request with its original key and version. A new attempt requires a fresh key. After 180 seconds an expired claim can be taken by a new tick with the current revision. A failed job accepts `strategy_cli retry --id "$ID" --version "$REV"` before the next tick. Three attempts maximum. Check disk, rights, configuration and object checksums first.
- Use `strategy_cli cancel --id "$ID" --version "$REV"` on registered or running work. To record a conclusion substitute rejected, suspended or retired and add `--reason "Incomplete coverage"`. These actions end work on that version. Fork via a new preview with a changed rule and the original ID in parent. Replaying the parent remains available. A stale preview needs a fresh preview. A full queue requires completing or cancelling queued work. At the study limit preserve the workspace and start a separate archive generation.
- Set PAPER=off on all processes and restart to pause new commands. Read-only verification and inspection remain available. To verify one study use `strategy_cli verify --id "$ID"`. An unavailable object, changed engine or expired permission stops replay. Never repair from a provider. Restore matching evidence and source and recheck rights. Use the normal offline quarantine only with workers stopped.
- Before upgrading a populated 009 workspace, stop writers, save the database, private files, complete source and lockfiles together. On a copy compare `make history-verify` before and after `make migrate`. Version 010 adds scope, study and attempt tables. For the local restore drill run `LOCAL_PORT="$PGPORT" RESTORE_SOURCE=history_demo make restore` with the same PGUSER, PGPASSWORD and OBJECTS. Roll back by restoring the original 009 dump and files with the archived 009 source. Never downgrade in place. Demo reset also clears studies.

## Analyst companions

Migration 011 adds database-only records. Stop writers, archive the 010 database, private objects, exact source and both lockfiles, and migrate a copy. Run `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make verify` with matching objects before admitting a writer. Build the matching client. Use a separate private loopback database per scenario. Never expose the local API through a proxy.

For one-shot checks use `make analyst-local`. For interactive use see the [guide](analysts.md). Keep egress denied after setup. The launcher's Python audit hook limits socket connection and resolution to loopback. This is a process guard. Keep the machine firewall active. Only the existing history fixture preparation uses scripted loopback data peers.

For an existing disposable weekly workspace use the environment in [Isolated weekly review](#isolated-weekly-review), with weekly_demo or review_demo. Keep ROLE unset. From a fresh database run the following commands.

```sh
make investigation-demo STEP=original
make analyst-tick
make investigation-demo STEP=amended
make analyst-tick
make analyst-tick
make analyst-demo ARGS=--recorded
PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make analyst-verify
make restore
```

The first two ticks consume different confirmed findings. Repeating a tick without another revision adds no note. A due review uses the existing `make investigation-tick` before `make analyst-tick`. Edits, pause and resume stay in Research. A new explicit demo publishes a new version. Omit ARGS to stay deterministic. Never use this procedure to clear or change an active workspace.

In the separate history_demo environment run `make migrate history-demo strategy-demo` once on empty storage, then `make analyst-demo analyst-verify`. Preserve all four reviewed studies and their objects. Use `make analyst-eval` for standalone scoring and `TEST_DATABASE_URL=… make analyst-test` only on a disposable test database. Browser tests reset research_browser_demo.

Keep PAPER off during archive recovery. Recover a lost command response from the job list. A queued job is cancellable. After 30 seconds a stalled claim can be reclaimed by a tick with writes enabled. If the inputs changed, cancel and preview again. Preserve uncertain reservations. Missing, future or expired plan proof blocks a new simulation and reuse of a settled recording. An already published note can replay its historical routing decision while current source permissions allow it. Current display or processing denial blocks replay.

For damaged data stop writers, preserve the newer archive and restore the matched database and object tree into unused private destinations. Verify with the matching reader and lockfiles. Set RESTORE_SOURCE to the source database, LOCAL_PORT to the cluster port and OBJECTS to its private directory for `make restore`. Its temporary restore database is verify-only. For rollback use the pre-upgrade 010 dump, objects and matching b25db44 source. No downgrade or signature rewriting is supported.

## Local recommendations

Run the [two walkthroughs](../README.md#compare-a-fictional-portfolio-decision) as a regular user with PostgreSQL 16 on PATH. Use the locked tools. Install browsers separately before offline testing. The launchers create private data directories, random loopback ports, temporary SCRAM credentials and separate object roots. Port 8000 must be free for interactive use. Never supply owner data, provider keys, real statements or a hosted environment. The Python audit hook permits loopback only. For system-wide verification use an OS outbound deny rule with localhost exceptions as well. The history scenario uses its own database and simulated provider setup.

- `make recommendation-local` runs the corrected, silent and matched endings and the independent historical control. Its focused tests target a newly created research_test in the private cluster. Allow several minutes and about 0.5 GB of free space per set, including backups. Retained clusters on this machine used roughly 53–81 MiB apiece.
- `make recommendation-serve` starts an open review. Use the printed private advance script from another terminal while that launcher is running. Run `correct` or `expire` on a fresh unreviewed card. To exercise the activity ending with your own choice, confirm a 12% resize first, run `match` and reload Decisions. A script belongs only to its running database. Stop with Ctrl-C. A fresh invocation starts another private workspace. The independent `SCENARIO=outcomes` invocation opens the pre-recorded example.
- For a manually prepared, isolated weekly_demo, run `make migrate investigation-demo analyst-demo paper-demo` once. Run `make recommendation STEP=partial` for the incomplete composition, then `make recommendation` for the completed file. Repeating publication with the same inputs returns its original ID. After `make paper-demo STEP=correct`, publish again. For an unchanged trial use `make paper-demo STEP=close` to advance to the close. Do not run catch-up on a card you want to leave open.
- For a separate scripted outcomes run start the same sequence through the first complete explanation, then run `make investigation-demo STEP=catchup`, `make recommendation STEP=match` and `make recommendation STEP=outcomes`. The synthetic matching step is for this fixture only. It adds the original sale, a correction that fails controls, and a restored price with explicit rematches. Earlier statement revisions remain visible. The result is unavailable if matching or coverage fails.
- Run `make recommendation-test` and `CHROME=1 make e2e` only after setting TEST_DATABASE_URL, BROWSER_DATABASE_URL and BROWSER_OBJECTS to disposable research_test and research_browser_demo resources. These suites reset data. The default shell database is unsuitable unless separately verified disposable.

**Pause and backup.** Stop the API and writers. Preserve the exact source including new files, both lockfiles, built web app, a custom-format pg_dump, and the corresponding private object tree. Store them together with restrictive permissions. Use `PAPER=off` when restarting for inspection. Do not mix historical builds, reuse temporary passwords or publish these directories. Each launch retains its private bundle under .private. Review storage and dispose of expendable copies according to the owner's retention policy after all processes have stopped.

**Replay.** Supply the matching MODE, DATABASE_URL, OBJECTS and temporary PostgreSQL authentication. Run `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make recommendation-verify verify`. The focused command returns an empty list for pre-012 or empty workspaces. The general verifier retains its requirement for evidence to replay. Failure can indicate missing objects, a changed scope, policy, engine, note or result. A missing or damaged note withholds its context and disables confirmation on its card. An independently intact comparison remains inspectable. Preserve the failed copy for diagnosis. Never rewrite a retained digest to clear a failure. All referenced file objects are existing paper datasets, paper results or evidence, already protected by the original quarantine inventory.

**Restore and rollback.** With writers stopped, export RESTORE_SOURCE as the actual database name ending in _demo, LOCAL_PORT as the private cluster port, the matching OBJECTS and temporary PGPASSWORD. Run `PAPER=off make restore`. It verifies the copy in a new restore database and retains the dump and object bundle. For rollback, restore the untouched 011 dump into another isolated database with pg_restore, point OBJECTS at its corresponding backup and use the archived 011 source and lock for read-only verification. Preserve the 012 copy. There is no in-place downgrade. After an interruption check whether the journal receipt exists before retrying with the original key. If an isolated launcher was interrupted, use a fresh invocation for a new demo and retain any workspace requiring recovery.

## Daily dashboard operations

Use [the daily guide](dashboard.md) for the route map and endings. The local production entry is `make recommendation-serve` on PostgreSQL 16 after `make setup`. It builds the web client and starts a disposable private cluster and the API at `http://127.0.0.1:8000/`. A launcher's terminal owns its cluster. Keep its console, advance script, password, object root and database private. Do not run a second launcher on the same port. Stop with Ctrl-C. Restarting creates a separate workspace.

- If Today reports a gap, open Settings. Check the affected source, timing, disabled work and delivery history before interpreting an empty change list. The worker, paper and stream clocks can be different. Paused monitoring, a partial edition and a missing worker heartbeat require different recovery. Follow the relevant worker procedure above and refresh. The dashboard never starts those processes.
- If only the workspace summary fails, Reports and Research remain available. Use **Retry summary** before relying on Today’s deadline count. For a proposal with a published explanation, open the current explanation to review it. The legacy response endpoint returns a precondition error for that opportunity.
- A stale or foreign link can mean a fresh launcher reused the port. Return to the bare root, verify the local identity label and open the appropriate record again. If a source was withdrawn, confirm rights in the original workspace before retrying. A missing historical generation requires reselecting the dates or reopening the original snapshot. Do not republish to fix display rights.
- Stop the paper worker and restart the API against the same local demo database and private object root with `PAPER=off make api` for read-only paper inspection. Do this on a separately prepared disposable demo. The recommendation and analyst launchers need writes to prepare their fixtures. The flag does not disable unrelated monitoring. After a lost response use **Check journal** or reload the exact decision and inspect its receipt. Do not resubmit to probe connectivity.
- The browser uses same-origin assets. After a change run `make build`, restart the API from this checkout and reload. Verify the manifest, 192 and 512 PNGs, Apple touch icon and current hashed assets on the same origin. No service worker or persistent API cache is needed. If a stale icon persists, refresh the browser shortcut after checking the manifest. A standalone start must reauthorize at the neutral root. Never forward the port to a phone.
- Check the browser Network panel in a fresh profile. Expect Today, the local dashboard and a single alert stream coordinator when applicable. Research notes are checked again on citation access. Comparing and asking must never send a review command. Disable the network to exercise service loss, then reconnect and retry. Never attach traces containing queries, private reasons, bodies or authorization data to a report.
- No schema upgrade beyond head 012. Back up the database and matching object root together. Use the isolated restore procedure above and reopen pinned records before resuming. For a UI rollback restore matching API and static assets from the prior reviewed revision, preserving locks, private data and replay-bound modules. The previous client cannot interpret the new destinations. Use its bare legacy routes. Do not reset a retained workspace.
