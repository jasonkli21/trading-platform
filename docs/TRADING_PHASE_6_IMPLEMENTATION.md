# Trading Research · Phase 6 implementation plan

**Historical data, financial metrics and reproducible research datasets**  
[Repository](https://github.com/jasonkli21/trading-platform) · [Phase 5 baseline 9674e1d](https://github.com/jasonkli21/trading-platform/commit/9674e1d5d597ac0f820c617e6816b2a5cc50e73f)  
[Astra High implementation](../prompts/TRADING_PHASE_6_IMPLEMENTATION_PROMPT.md) · [Independent Astra High review](../prompts/TRADING_PHASE_6_REVIEW_PROMPT.md)

## 1. The outcome

An owner opens Research, picks a date and asks **“Which companies were in this sector then, how were sales and margins changing, and what could I have known before the market closed?”** Every number opens to the dated source, revision, inputs, formula and limitations. Moving the cutoff across an amendment changes the current answer while the original snapshot stays reproducible. An incomplete price series visibly blocks the dependent calculation. The owner can freeze an eligible three-asset history and replay the existing paper experiment offline.

This phase turns the Phase 5 provider work into a reusable research dataset for Phase 7. Implement real ingestion, storage, calculation, query, export and replay paths. The demonstration must cost **$0 in incremental provider charges** on an existing machine with dependencies installed. No keys, signups, paid trials, cloud databases, AI calls or manual service setup. Local hardware, power, disk and package installation are separate costs.

**Scope.** Work with fictional US issuers, USD, XNYS regular sessions, a small equity and ETF universe, bounded one-minute data, structured financial statements and macroeconomic vintages. Retain the current M2 model unchanged. Defer generalized strategies and optimization to Phase 7, AI interpretation to 8, portfolio recommendations to 9, a full dashboard to 10, deployment and brokerage to 11, onboarding to 12 and owner activation to 13.

### Acceptance map

| ID | Deliverable | What demonstrates completion |
| --- | --- | --- |
| P6-00 | Baseline, packaging and isolation | Clean install, populated 008 upgrade and matching-source recovery evidence |
| P6-01 | Historical store and time-aware reads | One observation, two revisions and a pending interval reproduce at distinct cutoffs |
| P6-02 | Resumable backfill and incremental sync | Failed middle chunk, safe restart, overlap, correction and idempotent rerun |
| P6-03 | Instruments and historical universes | Rename, ticker reuse, entry and delisting resolved as of the evaluation date |
| P6-04 | Market series and actions | Daily and minute data, returns and risk measures, independent split and dividend arithmetic |
| P6-05 | Financial facts and metrics | Statement periods, restatements, ratios, valuation and blocked comparisons |
| P6-06 | Macroeconomic history | Two vintages, release lag, missing observation and a time-correct cross-source join |
| P6-07 | Quality, snapshots and consumers | Inspectable evidence, reproducible snapshot, usable M2 export and Phase 7 query contract |
| P6-08 | Owner workflow and verification | Browser, CLI, offline replay, CI, restore, resource measurements and status document |

The P6 IDs are engineering criteria for this assignment. Report G1–G6 regressions separately. No result here grants live access, proves investment performance or removes a release hold.

## 2. Establish the correct starting point · P6-00

Read the [PRD](PRD.md), [architecture](ARCHITECTURE.md), [operations](operations.md), [Phase 5 status](phase-5-status.md), [Phase 5 review](phase-5-review.md) and relevant [Phase 4 review](phase-4-review.md). Check HEAD and applicable instructions. Preserve unrelated changes and prior reports.

- The Phase 5 review approved isolated fictional practice on schema 008. It left the final image unverified locally. A later [GitHub Actions job](https://github.com/jasonkli21/trading-platform/actions/runs/53003602561/job/164115651623) for 9674e1d passed 242 backend tests, 24 Playwright journeys, provider replay/restore, Docker build and the offline packaged-image check. Preserve that evidence and repeat relevant checks against Phase 6. The successful job establishes packaging for that revision only.
- Run the no-key doctor and reproduce the provider example. Use matching source, uv.lock, database dump and private objects for a populated 008 baseline. Record actual report and dataset hashes and provider proof before migration. Inspect test targets before running them. Use disposable local databases and separate absolute private roots.
- Keep the local-only restrictions at router, CLI, command, worker claim, provider dispatch and publication. Recheck workspace and effective rights after waits. No external calls, live smoke, credentials, hosted flags, mail, push, broker calls, personal data, paid operations or deployment in either session. A missing provider account is expected.
- Build on Python 3.12, FastAPI, PostgreSQL 16, Alembic, private content-addressed storage, existing PyArrow and the generated web client. A single Postgres database with indexed records and bounded immutable objects is sufficient. Avoid a second database, event bus, new scheduler or paid infrastructure.

### Code map and compatibility traps

| Existing seam | Phase 6 decision |
| --- | --- |
| services/api/app/integrations/gateway.py and policy.py | Reuse the policy and reservation boundary for any synthetic request. Keep all seven Phase 5 operations and their isolation. A cached response is evidence only under its own scope, origin and rights |
| services/api/migrations/versions/008_providers.py | provider_result is a bounded cache of normalized responses. Consume verified visible results through adapters. Store historical records separately. Preserve loopback origin constraints |
| integrations/cli.py and infra/providers.sh | The provider walkthrough seals an evidence inventory in provider_demo. Do not mutate that inventory with new jobs. Use a separate history_demo workspace for new data and preserve provider-verify unchanged |
| integrations/files.py and paper/inputs.py | Preserve the v1 raw-actions manifest, independently declared start/end, ordered triple, common session knowledge, required actions and original preview/confirm checks. Keep the wider research universe upstream |
| core.py, worker.py, storage.py | Reuse XNYS, short serialized writes, later confirmation, content digests and fenced durable tasks where appropriate. No I/O or long calculation under the workspace lock |
| paper/journal.py and review/history.py | Paper identity includes core.py, paper modules and the entire uv.lock. Review identity includes paper and shared sources. Avoid needless hash changes. Preserve original binaries for old replay. Never restamp history |
| .dockerignore, .github/workflows/quality.yml, infra/restore.sh | The image uses explicit Python package allowlists. Add new runtime paths, verify imports and advance the current-head assertion from 008. Include history in general read-only verification and isolated restore |

Suggested package is services/api/app/history/. Pick concise modules for intake, time-aware queries, calculations, snapshots and delivery. Add forward migrations after the actual head, expected 009. Update the demo reset path to cover new state with the same existing safeguards. Do not use reset as an upgrade strategy. Do not change an M1, M2, M3 or M4 clock to simulate another phase.

## 3. Store observations with their history · P6-01

Start with one complete revision path before adding breadth. A single mutable latest-price or latest-fundamentals table cannot answer historical questions.

### Minimal storage contract

| Record | Required meaning |
| --- | --- |
| Instrument, listing, universe membership | Stable identity, issuer link, alias or membership interval, recorded revision and source |
| Intake run and chunk | Requested range and scope, source, policy, expected coverage, cursor, attempts, lease, outcome and committed bounds |
| Source revision | Origin, provider operation, feed, request scope, permitted evidence locator, content digest, schema, receipt, durable visibility, publication if known and supersession |
| Economic observation | Entity, metric or interval, effective date or period, units, currency, basis, exact value or missing reason, source revision, validation and availability |
| Action or withdrawal | Stable action identity, affected observation, economic dates, correction or retraction, source and knowledge boundary |
| Feature, quality finding and snapshot | Formula version, inputs, readiness, coverage, reasons, pinned manifest, content hash and membership/calculation policies |

Record the two independent dimensions of time. **Economic time** describes what period an observation concerns. **Knowledge time** describes when an eligible consumer could have used that revision. Keep source publication, vendor vintage, first receipt, durable confirmation and validation distinct. A backfilled 2022 statement imported today never becomes a 2022 app receipt. Fictional scenario timestamps must be labeled and isolated from wall-clock ingestion and lease times.

- Use UTC instants with offsets, exchange session dates and explicit fiscal periods. Use exact decimals for counts, money, ratios and price inputs with documented precision and rounding. Approximated statistics require fixed algorithms and tolerances. Preserve unit and scale.
- Index by stable identity, series or metric, period and visibility. Use database constraints for economic revision identity and ingestion idempotency. Preserve origin, normalized hash and links to source evidence, including multiple byte representations of one economic result. A → B → A is a valid revision sequence. A duplicated delivery of B is not a new revision.
- Stage immutable objects, verify hashes and publish references atomically with the applicable progress boundary. Make a later transaction establish commit visibility. Unconfirmed, subsequently verified and withdrawn facts require explicit tests around the cutoff. Read a consistent snapshot, freeze input IDs, then compute outside the lock. Recheck lease and versions before publishing.
- Detect ambiguous ties without depending on insertion order, generated UUIDs or ticker sorting. An official amendment pending its facts blocks affected claims. A retraction remains visible in history. Missing from a later request alone does not prove withdrawal.

### Three query modes

| Mode | Allowed inputs and behavior |
| --- | --- |
| Observed replay | Only evidence actually received, verified and durably visible by the selected cutoff, with any applicable publication restriction. Retain the original input manifest and visibility boundary |
| Reconstructed | Documented historical publication or vintage with an explicit conservative availability rule. Exclude facts with no defensible release timing. Keep reconstruction labeled even when identical to an observed result |
| Latest | Most recent accepted revisions within the selected data snapshot for exploration. Never mark results eligible for point-in-time claims or promotion merely because the values match |

Keep **synthetic** as an independent origin label. A synthetic replay remains fictional in every mode. Do not silently substitute a weaker mode, change a source, or treat lookback dates as knowledge dates. The selected cutoff must propagate through listings, memberships, actions, comparatives, features, joins and exports.

## 4. Backfill, synchronization and free operation · P6-02

Implement a usable local range planner and worker. Given instruments, operation, range, frequency, mode and update policy, preview chunks, expected sessions, estimated calls and bytes, gaps, entitlement blockers and next eligible retry. Support initial ingest, resume, scheduled incremental catch-up, targeted repair and a no-change run. Make the daily or explicit tick repeatable after the machine sleeps.

1. Use existing provider-normalized examples through the actual Phase 5 parsing and storage boundary. Also support a deterministic local file generator for longer synthetic history. Exercise SEC evidence, Tiingo daily, Alpaca IEX minute history, FRED and existing file data. A normalized response that lacks a field cannot be expanded into invented provider evidence.
2. Respect source-specific limits. The current Tiingo daily request permits a date difference up to 366 days. Alpaca bounds daily and minute requests to 31 days and one day respectively with 16 pages. FRED bounds observation and vintage ranges and checks pagination. Inspect current implementations. Split requests accordingly and avoid off-by-one at inclusive endpoints. Use expected XNYS sessions, holidays and early closes.
3. Preserve Phase 5's local provider ceilings, operation-specific limits and shared reservations. The existing gateway caps normalized results at 4 MiB each and 512 per workspace. Plan before dispatch. Generate long runs from bounded local files or reuse validated responses. Surface exhausted capacity without bypassing caps, deleting evidence or calling an alternate vendor.
4. Register expected coverage independently of returned rows. Validate page continuity, full windows and hashes. If the middle chunk fails, later chunks may be staged, but the trusted contiguous watermark must stop before the hole. Expose partial results only with scope and reason. Never treat an absent minute as an unchanged price.
5. Use bounded overlap plus a targeted older-revision repair request. A correction outside the normal overlap needs explicit coverage. Track attempted, successful, validated and visible through-points separately. The same input rerun creates zero extra economic facts. Resume after interruption without double-counting actions or advancing past an uncommitted page.
6. Invalidate only dependent derived ranges, including later rolling windows and cumulative indicators. Preserve prior manifests. Prove a repaired incremental build matches a clean rebuild from the same final inputs. A changed earlier bar can matter even if the latest close is unchanged.
7. Enforce private storage and bounded batches, CPU, concurrent jobs, row and byte caps. Show estimated versus consumed quota and storage. Check rights separately for retention, reprocessing, display and export. A provider cache expiry is distinct from a retention deadline. If permitted evidence expires, preserve allowed metadata and mark affected replay unavailable. Never leak identifiers, payloads or secrets in logs.

**Integration constraint.** Phase 5 guard logic allows specific roles and the provider demo seals a whole inventory. Prefer consuming verified captures or a narrowly scoped loopback harness inside the history workspace. Do not impersonate an approved role, relax global permissions, point a synthetic client at an arbitrary destination or let a history command change the sealed provider database. No external grants or paid routing are part of this phase.

## 5. Dated universe and market history · P6-03 and P6-04

### Identity before prices

Represent issuer, security and tradable listing separately. Map a ticker by venue and effective interval as well as information cutoff. Use half-open validity intervals and prevent conflicting mappings. Store the source and announcement time of each index or owner-universe change. Support entry, removal, suspension, delisting, ticker change and later ticker reuse. Historical queries must include former members.

Use a small synthetic universe with two sectors, sector proxies and a broad-market benchmark. Show eligible, observed, excluded and unresolved counts. A missing delisting payoff must block a complete return claim for that position. Never infer a zero loss, carry the final price forever or silently drop the name. Explicitly label historical membership unknown when only current membership is available.

### Market calculations

- Normalize raw daily open/high/low/close and volume when supplied. Preserve minute bars separately with feed, session, interval, revision and finality. A file with open and close alone has no high, low or volume. Preserve missingness. Do not merge an IEX-only minute series and another provider's daily close into one unqualified series.
- Support split factors, ex-date dividend entitlement, explicit payment, correction, cancellation and a split between entitlement and payment. Reconcile independently against adjusted prices when available on a matching basis. Use either raw prices plus actions or one documented adjusted series per calculation. Reject double counting. Signal reinvestment convention and available ledger cash have different dates.
- Implement daily and rolling simple returns, total-return levels, rolling volume averages, annualized realized volatility, pairwise return correlation, drawdown and recovery, and relative performance versus sector and broad benchmarks. Use at least two configurable lookbacks. Report window, observations, unit, source and formula version.
- Use aligned observations on the same calendar, explicit missing-session policies and sufficient warm-up. Suggested definitions are sample standard deviation of daily returns times the square root of 252, Pearson correlation of aligned returns, and drawdown as level divided by running peak minus one. Zero variance makes correlation undefined. Define recovery as the first return to the previous peak. Display an open drawdown as unrecovered.
- Keep the M2 paper engine's existing accounting and positive drawdown magnitude convention intact. If displaying the signed research series alongside it, label and test the conversion. No holding of missing marks, index backfill with future constituents or implicit forward fill of price gaps.

**Numerical oracles.** In an isolated split example ten shares at $100 become twenty at $51 after a 2-for-1 split. Wealth rises from $1,000 to $1,020, a 2% return. In a separate example ten shares at $100 go ex a $2 dividend and close at $98. Equity including the $20 receivable is unchanged. Sell after entitlement or split before payment and verify the original $20 is paid once. For levels 100, 120, 90, 120 the worst signed drawdown is −25% and recovery is the fourth observation.

## 6. Financial statements and valuation · P6-05

Build a small, versioned financial fact and formula library. It must calculate metrics from structured inputs rather than store precomputed fixture answers. Use the existing SEC revenue comparison as a regression and demonstrate additional facts through a bounded local parser of synthetic SEC-shaped submissions and company facts, plus explicit structured synthetic inputs where necessary. Phase 5's normalized revenue result cannot substitute for complete statement data. Keep support status visible by provider and field.

### Normalize before computing

- Record CIK, issuer and period mapping, form, accession, acceptance or publication evidence, document locator, taxonomy, concept, unit, scale, start/end or instant, fiscal year and quarter, duration, reporting context and consolidation scope. Retain the original value and normalized meaning. Exclude unsupported segments, opaque extensions and ambiguous alternatives with a reason.
- Start with a documented US-GAAP subset for 10-Q, 10-K and amendments. Keep M1's existing narrower comparison rules intact. Preserve current filing comparatives and distinguish them from previously reported prior-year values. Show both if restated. No silent fallback when a required comparative is missing.
- Treat income and cash flow as duration facts and balance sheet quantities as instants. Separate quarter-only, year-to-date and annual facts. Derive a standalone quarter from compatible cumulative values only when accession context, revisions, units and fiscal boundaries reconcile. Q4 may be annual less compatible nine-month totals. Never subtract per-share values, margins, weighted share averages or balance sheet stocks as if they were additive flows.
- Use four distinct, consecutive comparable quarters for trailing twelve months. Demonstrate a non-calendar fiscal year, a 53-week year or incomparable duration, a late amendment, a missing quarter, a conflicting duplicate and a change of scale. Store unsupported or unsafe derived results as unavailable with reasons.
- Bind all operands to the same economic definition. Reject missing or zero denominators and mark non-meaningful negative earnings multiples. Never use a future share count, closing price, amendment or tax rate. Emit operands, periods, source links and formula version for every derived result.

### Required calculations and conventions

| Family | First usable calculations |
| --- | --- |
| Sales and earnings | Revenue, net income, reported diluted EPS, comparable YoY and sequential growth, acceleration as the change in like-for-like growth rates in percentage points |
| Profitability | Gross profit and margin, operating income and margin, net margin. Prefer reported compatible values and reconcile any fallbacks |
| Cash generation | Operating cash flow, capital expenditure as a positive outlay, free cash flow equal to operating cash flow less capital expenditure, and FCF margin |
| Balance sheet | Cash, short- and long-term debt without overlap, total and net debt, current ratio and debt-to-equity. Require comparable instant facts |
| Capital and dilution | Ending common shares, weighted diluted shares as a separate series, split-consistent share-count change, and a documented ROIC estimate using operating profit after tax and average invested capital |
| Valuation | Eligible price times aligned actual shares for market capitalization. Compute trailing P/E, price/sales and price/FCF with explicitly defined earnings basis and aligned trailing flows |

Use an explicit documented tax assumption or eligible effective tax input for estimated ROIC. For this prototype define invested capital as interest-bearing debt plus equity less cash, average the comparable beginning and ending balances, and disclose approximation and exclusions. Suppress an estimate if required operands or the stated policy are missing. Define handling for loss-to-profit transitions, unusual reporting periods and share classes. Do not fabricate a valuation for a fund from a single constituent.

**Acceptance examples.** Use USD millions and millions of shares unless otherwise specified.

- Prior comparable sales 100, first report 90, amended 102. At the three cutoffs show −10%, pending, +2%, with only the final view using the amended amount. If the amendment also changes prior sales to 120, the restated comparison is −15%, with the originally reported 100 still traceable.
- Six-month operating cash flow 75 less compatible Q1 cash flow 30 gives Q2 cash flow 45. Q2 capital spending 15 gives FCF 30. If only Q2 revenue is missing, FCF still computes and the FCF margin is unavailable.
- Trailing sales 400, gross profit 160, operating profit 80, net income available to common 40, capex 20 and operating cash flow 70. Expected margins are 40%, 20% and 10%. FCF is 50. At $25 and 20 million single-class shares, market cap is $500M, P/E 12.5×, P/S 1.25× and price/FCF 10×. A defined 25% tax assumption and average invested capital of 300 give estimated ROIC of 20%.

## 7. Macro vintages and cross-source joins · P6-06

Reuse integrations/fred.py and its one-series, one-observation-range evidence checks. Version a small synthetic series catalog for policy rate, short and long Treasury yields, inflation index, unemployment, real GDP, monetary conditions and credit spread. Include labels, units, frequency, seasonal adjustment, release granularity and transformation. Real series coverage or usage rights remain unverified.

- Implement levels and changes in the correct units. A rise from 4.00% to 4.50% is 50 basis points. A 10-year yield of 4.50% less a two-year yield of 4.00% is a +50 bp slope. For CPI 250 to 260 exactly twelve months apart, YoY inflation is 4%. Retain missing observations. Distinguish percent, fraction, percentage points and basis points.
- Join by the latest **eligible released observation** at the cutoff, then select the proper vintage. Do not join solely by reporting period. Show source age and any carry-forward policy. A monthly macro value can remain in force between releases under a declared maximum age. Never fill a missing release silently or use a release-day value before it is knowable.
- Retain one complete interval response per compatible vintage request. Validate overlapping or conflicting windows. Store separate vendor validity and application visibility. Keep unknown time-of-day conservative in reconstructed mode and disallow a fabricated intraday release.
- Test a January value of 3.1 released in February and revised to 2.9 in March. With retained contemporary observations the February view stays 3.1. If both were first imported in April, observed February is unknown. A separately labeled reconstruction may show 3.1 only under its documented release policy.
- Demonstrate a single joined query for a historical universe, rolling market feature, latest eligible issuer margin and available macro value. Change one input just after the cutoff and prove the entire earlier query, including membership and quality reasons, stays byte-stable.

## 8. Quality, snapshots and consumer contracts · P6-07

**Quality is local to the question.** Track expected and valid observations, coverage fraction, stale age, gaps, conflicts, source rights, unverified actions, membership uncertainty, unresolved revisions and unsupported metrics. Use clear status and reason codes per field and dataset. Define a transparent completeness score such as 100 × valid expected slots / expected slots. Zero expected means unavailable. A high score cannot override a missing required operand. Test a 99-of-100 series with the last needed session missing. Block the affected window and leave unrelated metrics usable.

### Freeze, inspect and replay

1. Provide a stable internal reader for Phase 7. A request names instrument or dated universe, metrics, calendar and frequency, economic range, knowledge mode and cutoff, source/basis and missing-data policy. Return sorted rows, units, coverage, earliest eligible instant, revision references, quality flags and snapshot ID. Future strategy code must not issue provider requests or select latest rows directly.
2. For historical panels support a separate decision cutoff per evaluation row. Freezing the database today and applying today's eligible revision to every historical date creates look-ahead bias. Compare a multi-date panel against independent single-cutoff queries. Add future amendments and prove old rows unchanged.
3. Freeze a versioned manifest with selected record IDs and digests, cutoffs, policy and formula versions, universe versions, source and origin labels, event clock, calendar, code and dependency identities, precision and any seed. Separate canonical economic hash from file, creation-time and provenance hashes. Make identical requests idempotent and link revisions. Write bounded private artifacts with clear schema, deterministic ordering and no unstable floating-point serialization.
4. Verify through an independent read-only command using a read-only database session. Validate actual bytes, source links, time eligibility, coverage, formula inputs and output hashes. Recalculate representative results from raw inputs. A missing artifact, changed source, broken reference or incompatible engine must fail explicitly. Empty scope must not turn a damaged snapshot into a successful zero-row audit. No new writes, provider calls, delivery, feature refresh or sequence use during replay.
5. Expose a reviewed M2 bridge for eligible frozen datasets. Generate the existing v1 manifest and CSV, JSON or Parquet representation through Phase 5's validation and preview/confirmation flow. Respect the three-instrument order, bounded session range, common readiness, basis, vintage and explicit action/payment requirements. A synthetic dataset can never become observed by export. Reject unsupported histories with reasons. Preserve a link from the accepted dataset to its source snapshot.
6. In a disposable fictional workspace, use the bridge to register and replay one existing monthly-trend experiment on compatible synthetic data. Verify both independent market calculations and M2 month-end features against the planned treatment of actions. No automatic strategy promotion, orders or journal decisions. A rejected or insufficient trial can be a software success. Verify the bridge is denied with PAPER=off while independent history reads remain usable.

## 9. Owner workflow, testing and handoff · P6-08

### User interface and local commands

Extend existing Research or Experiments and Settings. Provide a focused **Data history** view with dataset inventory, effective date and knowledge cutoff, origin and mode, coverage and outstanding gaps, synchronization progress, dated members and a metric inspector. Make it possible to compare two revisions, follow an operand to its source, freeze a snapshot and preview an eligible paper dataset. Display unsupported data plainly. Keep configuration secrets and raw provider payloads out of the browser. Include keyboard navigation, narrow phone layout and stale-tab handling.

Use the current FastAPI owner and workspace guards, generated TypeScript client, conditional updates and idempotent commands. Paginate large reads. Keep Phase 6 unavailable to hosted and connected workspaces. Use stable references for local evidence. Deny path traversal, arbitrary external URLs and unsafe uploads.

Add the following Make targets or documented equivalents. They are proposed new commands. Avoid requiring environment editing for the first no-key demo.

| Command | Expected behavior |
| --- | --- |
| `make history-local` | Follow infra/providers.sh for an isolated PostgreSQL 16 walkthrough. Generate synthetic data, migrate, demonstrate staged changes, compare against read-only verification and stop the temporary service safely |
| `make history-demo` | Repeat-safe stages in a dedicated history_demo workspace for original, pending, amended, missing, repaired and frozen states. Print IDs and expected values |
| `make history-sync` | Preview or run a bounded request. Show coverage, cursor, attempts, failures, repair and no-op counts |
| `make history-verify` | Offline, read-only snapshot and evidence verification with meaningful failure status |
| `make history-test` | Focused unit, database, integration and adversarial regression cases |

### Verification matrix

- **Deterministic corpus.** Generate at least three years of daily history for a research universe with ten or more instruments, two sectors, three eligible M2 assets, eight or more quarters per example issuer, twelve-month macro comparisons and two intraday sessions including a short session. Include declining, rebound and rising periods, suspensions, a delisting, late filings, restatements and missing data. Keep small hand-calculated examples separate from the larger generator. Report seed, rows, private bytes, elapsed time and rerun behavior on the actual machine.
- **Clock and identity.** At the instant before, at and after a confirmed revision, compare expected selection. Include a transaction crossing a cutoff, a backdated economic event, rename followed by ticker reuse, delayed membership news, nontrading days and a daylight-saving transition. No accidental leakage through peer counts, filters, denominators or mappings.
- **Operational resilience.** Simulate duplicate delivery, an interrupted upload, denial on a later page, a token lost between compute and publish, concurrent last-slot reservations and disk or quota exhaustion. Confirm recovery without a false successful watermark, duplicate publishing or contamination of the existing provider proof. Verify zero external calls with secrets absent and with fake credentials unexpectedly present.
- **Independent proof.** Check arithmetic using hand-derived values or a separate reference calculation. Compare incremental with clean builds, and original with repaired snapshots. Seed a corrupted artifact, a missing membership revision and a mislabeled adjusted series. Each must be detected. Confirm incomplete inputs cannot satisfy eligibility or promotion.
- **Compatibility.** Use the documented separate workspaces for prior demos. Run applicable `make setup`, `make migrate`, `make provider-doctor`, `make provider-test`, `make provider-local`, daily correction, paper replay, weekly catch-up, stream correction, `make verify` and isolated `make restore`. Regenerate schema twice, inspect drift, run `make check`, `make test` and `make e2e`. Preserve the latest CI's Docker offline imports and add the history package, new migration head and a self-check. Run focused and full checks again after fixes. Record unavailable checks honestly.

### Deliverables and verdict

Update README, operations, current architecture notes and input/metric documentation. Describe formula choices, unavailable cases, retention and resource limits, backup and restore, future support gaps, and a small Phase 7 consumer example. Keep historical reviews intact. Never check in generated databases, private bundles, credentials or restricted payloads.

Write `docs/phase-6-status.md` with the comparison base and working-tree scope, P6-00 through P6-08 evidence, exact commands and results, before/after examples, resource measurements, migration and rollback findings, regression verdicts and remaining risks. Give separate decisions for isolated local use, Phase 7 offline development, provider verification, distribution and operational activation. A successful offline phase can support Phase 7 without clearing live readiness. Hand off the complete diff to the [independent reviewer](../prompts/TRADING_PHASE_6_REVIEW_PROMPT.md).

### Provider semantics to preserve

These references describe data shapes. Verify any actual account rights, retention, pricing and completeness during separately authorized activation.

- [SEC submissions and XBRL data](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- [Tiingo daily price and action fields](https://www.tiingo.com/documentation/end-of-day)
- [Alpaca bar intervals, feeds, basis and symbol mapping](https://docs.alpaca.markets/us/reference/stockbars)
- [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) and [observation windows](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)
