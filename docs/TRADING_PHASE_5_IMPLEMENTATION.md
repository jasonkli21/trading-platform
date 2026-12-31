# Trading Research · Phase 5 implementation plan

**Provider integrations and offline verification**  
[Repository](https://github.com/jasonkli21/trading-platform) · [Phase 4 baseline 3c8a733](https://github.com/jasonkli21/trading-platform/commit/3c8a73344cec1ed13b826858474bd3f6f13944c4) · [Astra Medium implementation](../prompts/TRADING_PHASE_5_IMPLEMENTATION_PROMPT.md) · [Astra Medium independent review](../prompts/TRADING_PHASE_5_REVIEW_PROMPT.md)

## 1. What should work at the end

On an existing local machine, with all provider keys absent, I can inspect each provider's capabilities and blockers, run a synthetic SEC amendment and Tiingo price comparison, receive and repair a simulated IEX stream through real client code, inspect two vintages of a macroeconomic observation, import the same daily history in three formats and verify the results with external networking disabled. I can see which checks passed, what remains unknown and which permissions are still missing.

The user should need no account, card, subscription, secrets, broker login, external grant, server provisioning or manual intervention for this phase. Target **$0 incremental provider spend**. Existing hardware, power and dependency installation are outside that claim.

### Two completion decisions

| Decision | Required evidence | Expected Phase 5 result |
| --- | --- | --- |
| Engineering complete | Real request builders, parsers, transport implementations, policy enforcement, documented consumers, local protocol tests, regression suite and packaged runtime | Pass or identify specific failed or unverified checks |
| Operational activation | Owner approval, provider terms and rights, credentials, account-specific cost enforcement, real responses, clocks, completeness, recovery and reliability evidence | Held until a separate activation session |

Phase 5 extends the original four milestones under the new roadmap. The P5 identifiers below are acceptance criteria for this handoff. They do not replace the PRD's G1–G6 gates. Preserve earlier holds and their evidence. A missing key is an expected diagnostic result. It cannot prevent local development or justify a live pass.

**Deliver now** the provider framework, SEC and Tiingo integration, Alpaca market-data REST and WebSocket clients, FRED observations, local CSV/JSON/Parquet import, bounded caching, health and cost controls, diagnostics and verification. Implement the real parameter, serialization, connection, response and error paths with a transport boundary that accepts controlled local peers in tests.

**Defer** full historical warehouse and continuous backfills to Phase 6, strategy expansion to 7, AI research to 8, portfolio recommendations to 9, full dashboard design to 10, broker integration and deployment to 11, and onboarding to 12. Phase 13 is the planned owner activation. Do not add brokerage routes, external inference, trade logic, email or push delivery, billing or a hosted deployment.

## 2. Checkpoint zero · fix the inherited build failure first

Start with the actual checkout, instructions, status and commit history. Read the [PRD](PRD.md), [architecture](ARCHITECTURE.md), [operations](operations.md), [Phase 3 review](phase-3-review.md), [Phase 4 status](phase-4-status.md) and [Phase 4 review](phase-4-review.md). Preserve unrelated modifications and historical reviews.

**Known CI defect.** In [Actions run 52908500652](https://github.com/jasonkli21/trading-platform/actions/runs/52908500652/job/163799996580), 168 backend tests and 20 Playwright journeys passed. The final offline image check failed with `ModuleNotFoundError: No module named 'app.stream'`. The reviewed commit contains the stream package. At this baseline, [.dockerignore](../.dockerignore) excludes everything except explicit paths, including top-level app Python files, paper and review, with no exception for stream.

1. Verify the failure against the current tree. If still present, include the stream Python sources and the new provider runtime in the build context. Keep secrets, objects, fixtures, tests, caches and local databases out. A narrow recursive Python exception under the runtime package or explicit package entries are acceptable. Do not remove the allowlist or weaken CI.
2. Extend [.github/workflows/quality.yml](../.github/workflows/quality.yml) to import the real installed clients and their runtime dependencies, verify migrations through the new head and the web bundle, and run a safe offline self-check in the built image with networking disabled. A build-stage import is insufficient. Keep the existing packaged review and stream checks.
3. Build cleanly and reproduce the CI check when Docker is available. Otherwise add an executable source-context regression, inspect the declared image contents and record the image verdict as unverified. Do not push or trigger remote workflows. Continue the independent work.
4. Capture pre-change sample digests, migration head, engine identity, dependencies and test results. Stop writers before backup. Use only disposable workspaces and private object roots. Preserve a populated 007 copy with its entire matching checkout and lockfile for comparison and rollback.

### Repository details that constrain the design

| Current code | What to preserve or adapt |
| --- | --- |
| services/api/app/providers.py | Contains M1 Live, SEC submissions and facts, Tiingo daily parsing and throttling. Do not create a package also named providers. Prefer a sibling such as integrations |
| core.py, http.py, cli.py, worker.py | Preserve MODE, HOSTED, K_SERVICE, role and database checks, owner middleware, short writes, post-commit visibility and fenced work. Profiles are separate from workspace modes |
| paper/inputs.py and paper/journal.py | The existing History contract expects exactly three ordered instruments, bounded XNYS sessions, USD, explicit basis, vintage and revision. Reuse validators and dataset intake |
| review/history.py | Review identity covers providers.py, worker.py, config.py, research.py and the paper identity. Paper identity covers core.py, paper modules and the complete uv.lock. A new dependency can affect historical verification |
| stream/wire.py, journal.py and recovery.py | M4 has synthetic symbols, fixed fake authentication, fixture provenance, local role checks and a specific historical response wrapper. Preserve the fixture path and distinguish its labels from actual provider fields |
| services/api/pyproject.toml, Dockerfile and Makefile | Python 3.12, uv, HTTPX, PostgreSQL 16, FastAPI and pytest-socket already exist. The image installs without dev dependencies. Keep production clients importable and regeneration deterministic |

**Historical compatibility is part of the change.** Never disable a digest comparison, silently restamp an old manifest, rewrite historical evidence or seed over an existing database. Preserve old artifacts and the original engine for verification where required. Document which historical results can replay under the new binary and which require the pinned old one. Verify both a fresh install and a populated 007 upgrade. Use additive migrations starting at the actual next revision if persistence changes.

## 3. Implementation sequence for Astra Medium

Complete one slice at a time. After each, run its focused tests and record commands and results in a working checklist. If context becomes tight, preserve a short resume note in the status document with the current base, changes, open failures and next action. Replace it with the final evidence before handoff. No need for owner checkpoints between slices.

| Slice | Acceptance ID | Exit condition |
| --- | --- | --- |
| 0 | P5-00 | Packaging repair and migration baseline documented |
| 1 | P5-01 | Capability registry, profiles, diagnostics and final dispatch guard work with no keys |
| 2 | P5-02 | Durable limits, retry, cache, provenance and health pass failure tests |
| 3 | P5-03 | Existing SEC and Tiingo paths exercised through the shared boundary |
| 4 | P5-04 | Alpaca REST and WebSocket clients produce a verified local crossing, correction and gap repair |
| 5 | P5-05 | FRED observations retain revisions, missing values and true knowledge boundaries |
| 6 | P5-06 | Identical CSV, JSON and Parquet inputs converge on one validated dataset |
| 7 | P5-07 | Owner diagnostics, CLI, packaging, offline proof, restore and handoff complete |

### P5-01 · Registry and safe profiles

Keep one typed registry of provider capabilities. Each entry declares supported operation, fixed origin, authentication mechanism, entitlements, scope, time resolution, adjustment basis, vintage support, permitted storage/display/processing, safe retry behavior and quota dimensions. Capabilities vary by account and feed. Do not assume one successful endpoint proves the others.

Use small interfaces for disclosures, prices, subscriptions, macro observations and file import. Share policy and provenance. Preserve domain-specific responses. A provider name in configuration must resolve to an allowlisted registration, never an arbitrary class, shell command or user-controlled URL.

| Profile | Meaning | During Phase 5 |
| --- | --- | --- |
| Disabled | No processing for this provider | No request, retry or credential lookup beyond safe configuration status |
| Offline | Local files, sanitized fixtures and local protocol tests | Default for the new workflow. No external access |
| Strict free | Future approved, provider-enforced no-overage account within verified rights and quotas | Exercise policy with fake profiles and fake peers. Real dispatch held |
| Budgeted | Future explicitly authorized account with enforceable monetary limits | Validate configuration and simulate denials. No spend-capable dispatch |

Keep the legacy M1 connected operator path subject to existing restrictions. Do not make it reachable from the new demo, diagnostics or tests. Account for legacy worker, smoke, retry and direct-call entry points when introducing shared controls. Document any necessary migration of configuration rather than leaving two inconsistent policy paths.

A missing, unknown, conflicting or expired policy fails closed. Credible free-only proof, entitlements, territory, permitted purpose, retention, effective dates and headroom are separate from credentials. The stricter workspace, role, release or provider decision wins. Credential presence, an environment variable, an API preference or a CLI argument cannot clear a release hold. Leave cloud AI at its existing zero external allowance.

**Transport boundary.** The released application has no new live enablement switch. Build production-capable read-only HTTP and WebSocket transports and assemble them behind a guarded factory. Run their actual serialization and connection code using local mock servers with dummy identities. Keep loopback destination substitution test-only and inaccessible via normal environment, API or CLI configuration. Do not ship a caller-controlled proxy or disable production TLS verification. A later authorized operator should need to supply configuration and release evidence, not rewrite the clients.

### P5-02 · Requests, cost and evidence

Implement one auditable flow from validated request through admission, transport, normalization, durable storage and a consuming feature. Preserve an offline route that can produce exactly the same business result without contacting any service.

- **Request identity.** Canonicalize provider, capability, principal alias, feed, stable ID and dated ticker, interval, UTC range, adjustment basis, vintage, filters, cursor and schema version. Keep secrets out of identity keys. Separate logical reads from individual attempts. Snapshot policy and dependencies, then recheck effective permissions, lease and workspace at the last boundary before I/O and publication.
- **Admission.** Verify allowed operation, exact scheme, hostname, path shape, entitlement, bounded cost and rights before use. No ambient proxy credentials, arbitrary redirects, user-supplied hosts or direct browser-to-provider calls. Never log full URLs with secrets, auth frames, headers, raw responses, contact identities, private holdings or account IDs. Test logs, structured errors, traces, records and UI with distinctive fake secrets.
- **Rate and quota.** Reserve atomically in PostgreSQL before every dispatch, including pagination, retries and reconnects. Use account and endpoint windows, shared across concurrent workers, plus one active stream lease per account/feed. Respect lower provider limits. Preserve M1 throttles and M4 safety caps. Use separate synthetic reservations. Do not double-charge one physical attempt through two layers. Never sleep or perform I/O inside a database lock.
- **Exhaustion and uncertainty.** Conservatively charge a possibly transmitted request until reconciliation or reset. A local clock rollback cannot mint capacity. Unknown remaining account usage blocks strict-free if outside usage can cause charges. Across separate databases or applications, require an enforceable shared limit or a dedicated non-billable allocation before activation. Test with one slot and two workers. Exactly one may dispatch.
- **Failures.** Return actionable, redacted reasons for missing configuration, denied capability, stale data, quota, authentication, malformed payload, unsupported instrument and upstream outage. Use bounded exponential backoff with jitter for retryable reads. Honor Retry-After, including HTTP dates. Do not hammer a rejected credential. Open a per-capability circuit after repeated transient failures, permit one recovery probe after cooldown and recover without blocking healthy sources.
- **Caching.** Deduplicate concurrent identical reads and cache only where allowed. Separate feed, rights, as-of, ranges and adjustment basis. Preserve response and normalization versions and original availability. A stale or unauthorized cache entry cannot satisfy a fresh request. Revalidate permissions at read time. A failed second page never becomes a complete cache entry. Preserve a superseded version for replay within retention rules.
- **Provenance.** Distinguish event or observation time, publication where known, first receipt, durable visibility, source revision and supersession. Identify fixture, loopback, imported and future external origin independently of vendor name. Carry explicit coverage, missing intervals and correction links to consumers. Record a permitted content digest or reference. Do not infer actual publication time from a date or import time.

Prove bounded timeouts, response and decompression limits, immutable results after retries, crash recovery, takeover fencing and no writes on offline replay. Keep old report delivery independent of optional provider failures.

### P5-03 · SEC EDGAR and Tiingo

Reuse the M1 validators, provider interface, workflow and regression fixtures. Exercise the same request and parsing path the connected operator would use, through synthetic local HTTP peers. Avoid a parallel demo parser that returns precomputed results.

**SEC.** Use an identifying SEC_ID in the User-Agent for the approved operator. Use synthetic contact text under an invalid example domain in tests. Validate the ten-digit CIK, submissions, referenced older pages, company facts, accession, primary document and time zone. Constrain filing locators to the expected archive host and path. Preserve matching fiscal durations, units, context, publication and comparative evidence. A notice may precede its facts. Never infer a zero or carry forward a superseded comparison as current. Respect the aggregate fair-access policy and the existing conservative spacing.

**Tiingo.** Keep TIINGO_TOKEN in the authorization header. Support bounded daily date-range reads as well as M1's 14-calendar-day overlap. Validate session, raw and adjusted OHLCV, split and dividend fields and expected pair. Distinguish a raw price from an adjusted comparison. A missing action payment date cannot become a fabricated M2 cash posting. No new entitlement is assumed.

**Acceptance scenarios**

- An issuer reports $90M against $100M. A repeated notice is silent. A later 10-Q/A is pending until $102M becomes visible. The original daily issue remains at −10%, the corrected view is +2% and the change is 12 percentage points. Wrong accession, comparative period or issuer blocks the claim.
- An ETF has consecutive raw closes of $100 and $51 around a 2-for-1 split, with comparable adjusted closes of $50 and $51. The adjusted change is +2%. A response missing one required session must not show a return even if an older cache has the other price. Test an early close and duplicate session.
- A Tiingo access failure leaves the independently valid SEC timeline available with a scoped coverage warning. Show the successful check, failed check, next retry and bounded recovery.

### P5-04 · Alpaca market data only

Implement the actual read-only REST and WebSocket clients. No trading API, order endpoints, paper brokerage or account operations. Keep credentials in the authorized backend transport only. One subscription manager per account/feed serves multiple symbols. Browser tabs never connect to the vendor.

**Historical REST.** Target `https://data.alpaca.markets/v2/stocks/bars`. Bind feed=iex, adjustment=raw, timeframe=1Min for repair and 1Day for a bounded historical sample. Use explicit inclusive start/end and as-of symbol semantics. Validate request-scoped symbols and authorized headers. Consume every next_page_token, handling overlapping boundaries, symbol-sorted pages, repeated tokens, conflicting duplicates and a denied later page. Never substitute SIP, another venue or a different price basis. A delayed or inaccessible interval remains blocked.

**WebSocket.** Target `wss://stream.data.alpaca.markets/v2/iex`. Implement open, authenticate within the documented deadline, subscribe, check acknowledgment, process batched bars and updatedBars, detect disconnect or liveness failure, reconnect with bounded jitter and resubscribe after takeover. Reject unexpected subscriptions. Recognize denial, symbol limit, connection limit and slow-client errors. Cap messages, bytes, pending work and recovery. Honor regular sessions and the M4 closed-but-revisable semantics.

**Bridge carefully.** In the reviewed code, stream/wire.py uses fixture credentials, a synthetic symbol list and fixture provenance. stream/recovery.py expects feed, adjustment, timeframe, asof and optional confirmed_empty in its local wrapper. A vendor payload may only contain bars and a cursor. Keep normalized metadata from the *validated request* distinguishable from fields actually returned. Reject contradictory metadata. Never invent a no-trade minute, an independent truth tape or a receipt time. A final close cannot prove there were no intervening revisions.

Provide a typed adapter that supports ordinary valid provider identifiers outside the fictional list while retaining M4's isolated workspace and symbol restrictions. Route the simulated identifiers through the existing M4 consumer in loopback tests. Do not inject real symbols or real observations into the demo journal. Keep an independent test-side tape for parity. A future external activation lacking independent confirmation must remain uncertain where proof is required.

Retain M4's ten-symbol local cap, one account/feed connection, 16-page repair ceiling and conservative 30 requests per rolling minute and 300 per UTC day. Apply the lower verified limit. Do not increase working limits just because published plans may allow more.

**Acceptance scenarios**

1. Use an actual loopback WebSocket peer and matching HTTP server. Feed six completed XNYS minutes at $100, then a $98 close and its duplicate. The −2% crossing creates a single local effect. An updated close of $99.50 withdraws it exactly once. Preserve the earlier view.
2. Disconnect across the crossing. Repair with two pages, an overlapping boundary and a concurrent live tail. Confirm parity and zero stale interruptions. Repeat with page two denied and with a missing minute. Both remain incomplete even after HTTP 200 on page one. Replaying a fabricated confirmed-empty marker must fail.
3. Stop a consumer during recovery and start a new generation. A stale writer cannot commit or trigger an interruption. A second healthy symbol continues where its coverage is proven. Explicitly test the case where the client has to wait for access to recent history.

### P5-05 · FRED macroeconomic observations

Use the documented FRED v1 series observations endpoint on api.stlouisfed.org. Keep the API key isolated in the required query parameter at the final transport boundary. Redact the entire query from request logs, exception strings, telemetry and cache keys containing secrets. A fake credential must be absent from all persisted artifacts.

- Support bounded, explicit series IDs, observation dates, real-time vintage bounds, original units and paginated JSON. Make at least one synthetic interest-rate series and one revised macro series inspectable through the same interface. Keep frequency, units and transformation explicit or unknown.
- Parse decimal strings exactly. Treat the documented missing-value marker `.` as unavailable. Reject invalid values and conflicting windows. Distinguish observation date, vintage period, release when known, first retrieval and confirmed visibility. Calendar dates are insufficient proof of intraday availability.
- Demonstrate a January observation initially reported as 3.1 in February and revised to 2.9 in March. An as-of February query from the retained February run still returns 3.1. A March view shows both revisions. If both were first imported in April, a reconstructed February vintage must be labeled as reconstructed. Neither was actually known to the app in February.
- Show normalized results, provenance and missing reasons in a bounded CLI inspection or owner view. Do not feed macro data into trading decisions yet.

### P5-06 · Local historical file import

Deliver real readers for **CSV, JSON and Parquet**. Start with one versioned daily-bar contract covering all three formats and an explicit metadata manifest. Preserve the existing M2 JSON path. Include an example generator, schema, three equivalent small files or reproducible generated fixtures, and an invalid example for each format.

A practical first layout is one row per session and instrument with date, stable instrument ID, open, close and optional known-at. Keep the ordered broad/sector/bills triple, source revision, USD, adjustment basis, vintage, lag and any explicit actions in the manifest. Reuse History validation. Accept only observations that meet its action, session, decimal and knowledge constraints. Export unsupported combinations as a clear diagnostic without silently coercing them to the M2 universe.

- Read private local files through the existing bounded upload conventions or an explicit local CLI. Do not accept arbitrary server paths via HTTP, URLs or remote Parquet filesystems. Limit file bytes, rows, columns, nested types, decoded size, Parquet metadata and batches. Avoid executable serialization and unsafe extension types.
- Distinguish input-byte digest from canonical economic content. Show preview, rejected row and reason, covered sessions, instruments, gaps, vintage, conflicting revisions and derived dataset digest. Preserve private storage. Write no partial dataset on validation failure. Bind confirmation to the normalized preview, source version and current head. Retries must be idempotent.
- Test reordered rows, duplicate conflicts, invalid dates, non-finite or lossy values, unexpected columns, malformed input, stale preview and a second revision. Generate three XNYS sessions for three fictional instruments. Nine equivalent rows across all formats must produce one canonical dataset, with separate source provenance, and be readable through the existing paper dataset workflow. A price correction requires a new revision. No automatic trial or promotion.

### P5-07 · Diagnostics, demo and handoff

Expose one compact provider panel within the existing Settings experience and a non-interactive CLI using the same safe read model. Include configured profile, available operations, configuration presence, rights status, policy blockers, last attempt and success, freshness, cache age, quota used/reserved, circuit status, retry and last redacted reason. Separate local test results from live evidence. Make this readable on a narrow phone. No secrets editor, credentials in React or generic network test endpoint.

Add these proposed targets or clearly documented equivalents. None exist at the baseline. Describe exact environment, setup and expected output in README and operations.

| Proposed command | Contract |
| --- | --- |
| `make provider-doctor` | No network or writes. Show readiness and blockers without printing secrets. Missing keys in offline mode are expected. Offer machine-readable output |
| `make provider-demo` | Idempotent synthetic walkthrough in an isolated local workspace, no account required. Show cross-provider outcomes and failure recovery |
| `make provider-verify` | Read-only offline verification of retained provenance, canonical values, coverage, no duplicate effects and absence of external dispatch |
| `make provider-test` | Focused pytest cases, local HTTP and WebSocket protocol integration, file imports, contention and egress denial |

Keep real diagnostics dormant. Document only the prerequisites and behavior of later operator checks. Setting a secret cannot trigger an API probe. Separate test transport activity from actual outbound attempts. Health should report zero external calls, zero external spend and live verification unavailable.

## 4. Definition of done

### Required evidence

1. **No-credential run.** Fresh demo, no external keys, real application stack and local fake peers. Exercise each operation and inspect what the peers actually received. Deny external DNS/HTTP/WebSocket in tests and replay, retaining loopback allowances only. Show valid output when optional providers are off.
2. **Policy failures.** Inject unknown and paid-capable plans, expired proof, revoked rights, bad credentials, redirects, malformed data, exhausted budgets, cooldown, concurrent last-slot reservations, transient errors, crash and stale workers. No unintended call, charge, authorization leak or false healthy status. Verify cache separation and retention.
3. **History and packaging.** Test fresh install, populated 007 upgrade, restore and rollback against matching sources. Check package imports and runtime dependencies with the built image offline. Keep the existing CI validations and make the new provider suite part of CI. Never claim a hosted result from a local command.
4. **Regression suite.** Inspect targets first. Run applicable existing `make setup`, `make migrate`, `make schema` twice with no drift, `make check`, `make test` and `make e2e`. Reproduce the daily correction, paper decision and replay, weekly catch-up, stream crossing/withdrawal and recovery, and isolated restore using the documented separate workspaces. Recheck the M4 latency benchmark if its receipt or delivery path changed. Keep noisy wall-time numbers separate from deterministic test assertions.
5. **Owner documentation.** Document provider capabilities, redacted configuration examples, free-only restrictions, data limitations, installation, diagnostics, recovery, dependency changes and what Phase 6 can consume. Update stale distribution instructions only after evidence. Do not alter the historical Phase 4 review.
6. **Handoff.** Write `docs/phase-5-status.md` with exact base and working-tree state, P5-00 through P5-07 mapped to code, tests and outcomes, reproduction commands, upgrade evidence, known limitations and release decisions. List each provider's HTTP or socket tests, consumer proof, rights, cost policy, missing external checks and operational status. Record failed or skipped tests and reasons. Separate prior G1–G6 regression results from live claims.

Expected handoff values are **passed locally**, **failed**, **blocked** or **unverified**, with separate activation **held**. No provider, strategy, connected shadow, personal portfolio, cloud AI, external notification or brokerage release is authorized by this plan. The [review session](../prompts/TRADING_PHASE_5_REVIEW_PROMPT.md) independently evaluates the result.

## 5. Primary protocol references

Use these as contract references. Provider terms, quotas and eligible feeds must be reconfirmed against the actual account before any later activation. No published allowance constitutes permission to consume data.

- [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and [developer fair access](https://www.sec.gov/about/developer-resources)
- [Tiingo end-of-day data](https://www.tiingo.com/documentation/end-of-day)
- [Alpaca data plans](https://docs.alpaca.markets/us/docs/about-market-data-api), [market data FAQ](https://docs.alpaca.markets/us/docs/market-data-faq), [historical bars](https://docs.alpaca.markets/us/reference/stockbars), [stream authentication](https://docs.alpaca.markets/us/docs/streaming-market-data) and [real-time stocks](https://docs.alpaca.markets/us/docs/real-time-stock-pricing-data)
- [FRED v1 authentication](https://fred.stlouisfed.org/docs/api/api_key.html) and [series observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)
- [Arrow Parquet file reader](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetFile.html)
