# Trading Research · Phase 4 implementation plan

**M4 · Selective real-time alerts, recovery and replay parity**  
[Repository](https://github.com/jasonkli21/trading-platform) · [Reviewed Phase 3 baseline 81634e8](https://github.com/jasonkli21/trading-platform/commit/81634e824a67e0d90fb8afcb709562a4df283b79)  
[Astra High implementation](../prompts/TRADING_PHASE_4_IMPLEMENTATION_PROMPT.md) · [Independent Astra High review](../prompts/TRADING_PHASE_4_REVIEW_PROMPT.md)

Read the [PRD](PRD.md) §§4–8, [architecture](ARCHITECTURE.md) §§3–4 and 8–10, [operations](operations.md), [Phase 2 review](phase-2-review.md), [Phase 3 handoff](phase-3-status.md) and [Phase 3 review](phase-3-review.md). Check the actual checkout and any later decisions. N05, G6 and the PRD latency target define success. The limits, rule, endpoints and scenarios proposed here make that success testable. Document stronger alternatives and any scope changes.

## 1. What the owner should experience

I choose the topics that deserve an interruption. A watched ETF falls 2% in five minutes. While my private inbox is open, one alert appears with the exact interval, source, two prices, calculation, freshness and expiry. A duplicate is silent. A late trade changes the close and I see a correction linked to the original. If the feed loses coverage, I can see which conditions are blocked, what was recovered, and whether anyone would have received a stale alert. I can turn interruptions off without losing the record.

| Commitment | Acceptance evidence |
| --- | --- |
| N05 · Owner control | Edit topics, instruments, minimum urgency, quiet hours, cooldown and immediate channel. Inspect a suppressed event, linked correction, expiry and receipt history on mobile and desktop |
| G6 · Correctness | Inject duplicates, revisions, reordering, gaps, buffer overflow and process death. Compare per-boundary features, eligibility, state and alert effects against an independent reconstruction |
| G6 · Performance | Measure p95 strictly below 5 seconds from receipt of an eligible market event to alert handoff in a declared local workload. Show vendor, eligibility, device and failure measurements separately |
| Free operation | Run the entire demonstration, recovery, verification and benchmark on an existing machine without provider credentials, cloud compute, paid data, AI or external messages |
| Continuity | Keep daily and weekly cutoffs, historical corrections, paper books, review decisions, observed ledgers and replay intact. A streaming failure cannot stop unrelated work |

**The product stays manual.** The new rule describes a market event. It cannot authorize a trade, change recommendations, rewrite monthly inputs, promote Cycle, call a broker, alter a ledger or advance the portfolio clock. Retain the separation between immediate alerts, operational incidents, scheduled briefs and proposal review. Defer new trading strategies, automation, additional asset classes, a distributed event platform and a paid production deployment.

## 2. Checkpoint zero and operating boundaries

The December 30 review approves isolated fictional practice and explicitly holds M4 readiness. It reports 116 backend tests and 10 Chrome journeys passing, with G1 unverified, G2 local capture only, G3–G4 local, and G5 limited to supplied fictional coverage. It found that a missing revision can produce a plausible, reproducible but false explanation.

**Proposed engineering exception.** When the owner uses this handoff, build and review M4 in disposable demo/test environments with fictional data. Carry forward the release hold. This exception scopes the engineering work only. Check for newer instructions, fix local prerequisites first and document remaining blockers. Do not claim that the prior reviewer authorized connected work.

1. Record revision, local modifications, schema, CLI targets, CI, available toolchain and baseline results. Start from both an empty workspace and a populated 005 copy. Reproduce a weekly correction, incomplete comparison and rejected strategy before changing code. Verify existing work queues as well as watchdog exit codes.
2. Preserve each open gate. G1 still needs an authorized SEC notice and amendment tied to current and comparative figures, entitled consecutive ETF marks, corporate actions, membership history and independent receipt/availability evidence. G2 needs connected cutoff, missed-poll and restart recovery with delivery disabled, plus separate delivery, watchdog, hosting and reliability proof. Zero live observations yield no success rate.
3. Keep cloud AI, real observations, broker paper and connected research subject to their own prior holds. An Alpaca market-data contract provides no authorization for broker access. No provider smoke, external WebSocket, real delivery, paid operation, personal data, production credential, deployment or previously denied action belongs in these sessions.
4. Enforce isolation at API registration, direct commands, CLI startup, work claims, transaction commit and channel dispatch. Check the database workspace and runtime role again after any wait. A mode change, stale lease, environment variable, replay or test override cannot enable external traffic. Preserve existing M1 behavior without inadvertently enabling M4 in hosted or connected servers.

| Operating state | Allowed during this handoff | Evidence required to go further |
| --- | --- | --- |
| Disabled | Default. No collector or immediate delivery. Existing reports work | Owner deliberately starts a local scenario |
| Local shadow | Run the actual pipeline on synthetic wire messages. Compare predicted effects with the reference. No owner interruptions or external effects | Passing parity, isolation and recovery tests |
| Local interactive | Private demo inbox, foreground browser updates and optional local capture. Clear simulation badge | Local acceptance only |
| Connected shadow | Future, held. Authorized read-only collection, no owner alerts | Prior release gaps resolved, rights and limits verified, independent source sample and owner approval |
| Connected immediate delivery | Future, held. Only explicitly selected verified channels | Shadow evidence, latency, false-alert review, delivery and privacy checks, explicit release |

## 3. Free-first design and its limits

Use the existing FastAPI service, Postgres 16, private object storage, Python CLI and React client. Add one lightweight collector/consumer process on the existing machine. No requirement for a public endpoint, hosted database, Redis, Kafka, paid scheduler or hosted model. Electricity, hardware and internet are outside the $0 incremental service budget. The machine must be awake for continuous service. A sleeping laptop produces a gap to reconcile.

### Market data contract

Start with an **Alpaca Basic IEX-compatible** equities/ETF transport behind a narrow provider interface. Implement protocol handling, subscription state and reconstruction against synthetic WebSocket frames and HTTP responses, including failure responses. Use injected transports and a loopback-only test harness. Establish network denial in demo, test, replay and CI. Do not ship an unlock switch for a connected deployment.

| Resource | Published behavior and implementation consequence |
| --- | --- |
| [Alpaca Basic](https://docs.alpaca.markets/us/docs/about-market-data-api) | The free plan lists real-time IEX equities, 30 subscribed symbols and 200 historical requests per minute. IEX covers one venue. Label all views with feed and delay. Keep the initial universe to 5–10 symbols including any proxies |
| [Stream protocol](https://docs.alpaca.markets/us/docs/streaming-market-data) | Plan for one shared connection. Handle authentication, confirmed subscriptions, batched arrays, connection limits and slow-client errors. Browser tabs must never open provider connections |
| [Real-time stock bars](https://docs.alpaca.markets/us/docs/real-time-stock-pricing-data) | Use the IEX endpoint and subscribe to bars and updatedBars. Minute messages may include extended trading. Updates can change an earlier close. Filter by exchange calendar and interpret the minute timestamp as interval start |
| [Historical bars](https://docs.alpaca.markets/us/reference/stockbars) and [feed FAQ](https://docs.alpaca.markets/us/docs/market-data-faq) | Pin IEX, one-minute duration, raw basis, time bounds and dated symbol mapping. Exhaust pagination. Basic lists a recent-history limitation and actual access depends on feed. Prove the exact account can retrieve the affected minutes before relying on immediate repair |
| [Optional iPhone Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/) | Future option for a Home Screen web app over HTTPS with user permission. Separate reachable service, verified subscription and physical-device testing are required. Foreground browser delivery cannot prove background push |

Treat published limits as planning inputs. Recheck provider terms, model and data rights, region, retention, display, permitted use, shared account usage and current entitlements before any later pilot. Assert free-only eligibility independently of a key. No payment method, promotional credit or trial is necessary to pass G6 locally.

- Recommended application caps are one upstream connection, ten unique symbols and 30 historical requests per rolling minute, with a ceiling of 300 historical requests per UTC day and bounded retries. Track real reservations per shared account across reconnects and workers. Use the lower of configured and entitled limits. No external allowance exists in the coding sessions. Unknown plan, exhausted quota or unbounded cost means stop and explain.
- If the requested recent interval is unavailable, leave it incomplete, expose the next eligible retry and wait. Never substitute delayed SIP, consolidated quotes, another vendor or Tiingo daily bars to patch a live IEX series. Keep SEC polling, Tiingo daily data and M3 evidence independent. A free feed cannot establish a market-wide best price or complete execution history.
- Keep M3 Groq and Workers AI contracts in their existing fixture-only, zero-budget state. Gemini stays disabled. No model, summary request or document search belongs in the alert path. Any later summary must be optional, asynchronous and independently authorized.
- A future paid feed plugs into the same capabilities and event contract with its own feed identity, budget, rights, capture, benchmark and shadow qualification. Require explicit selection and hard financial limits. A pricing change or HTTP failure cannot activate a paid fallback or silently join two feeds.

## 4. Engineering plan

### A. Separate the fast path from scheduled work

The current services/api/app/cli.py worker sleeps ten seconds between passes. A time-sensitive notification routed solely through that loop cannot reliably satisfy the five-second target. Preserve existing ticks. Add an independently running, stoppable consumer using the same backend and database. Keep bounded work per pass and immediate wakeup, such as a Postgres notification backed by a durable cursor and short timeout scan. A missed wakeup must be harmless.

| Existing code | Integration decision |
| --- | --- |
| core.py, worker.py, review/jobs.py | Reuse exchange calendar, workspace and short transaction conventions. Fence a single collector per account/feed and give fast work a separate bounded drain. Never let a general worker consume an unknown job kind |
| review/history.py and paper/journal.py | Inspect transitive engine identity before editing shared modules. Preserve hash checks and original code for history. Keep market revisions in a separate namespace and clock |
| delivery.py and http.py | Current notify can enqueue mail from email preferences. Give urgent events a distinct inbox and delivery policy. An existing daily opt-in grants no N05 permission |
| apps/web/src/main.tsx and review.tsx | Integrate with Today, Research and Settings. Reuse the typed client and accessible owner navigation. Keep historical report links and corrections working |

Suggested new package under services/api/app/stream with small modules for transport, journal, projection, policy, delivery, recovery and verification. Keep the domain functions testable without network or HTTP. Use additive Alembic changes after the actual head (005 here). No new workspace mode is necessary.

### B. Store what arrived and what was knowable

1. Maintain immutable normalized events under the architecture's common envelope. Include provider, feed, instrument ID and as-of symbol, session, interval start/end, basis, event kind, provider revision/sequence when available, receive time, durable observation boundary, content digest, source locator, supersession and entitlement profile. Use UTC instants, exact decimals and XNYS regular sessions. Validate schema, finite OHLCV, ordering, size, channel, timestamp, subscription and expected interval.
2. Separate receipt identity, economic bar identity and revision identity. Preserve transport evidence of a duplicate without a second economic effect. Handle a legitimate A → B → A correction even when content repeats. Without an authoritative sequence, a conflicting stale replay cannot simply replace a later update by arrival order. Reconcile ambiguous versions against same-feed history or quarantine them. A backfill observed today cannot be claimed as knowledge yesterday.
3. Journal valid arrivals before advancing a checkpoint. Store projection cursor, rolling state, condition episode, alert revision, inbox item and eligible outbox intent transactionally or use an equivalent crash-safe staged protocol. Enforce unique logical identities in Postgres. Acknowledge work only after commit. Use fencing generations on takeover. Never hold a workspace lock across I/O or a long recomputation.
4. Keep event time, source publication if available, first byte or frame receipt, durable visibility, decision, handoff, acknowledgment and expiry distinct. Use a monotonic clock for measured durations within one process and reliable UTC across processes with documented skew. Do not advance M1, M2 or M3 clocks to simulate a stream. Honor their point-in-time boundaries when consuming committed research evidence.
5. Bound frame size, memory, queue depth, retained data and disk. Show capacity, oldest unprocessed receipt, last confirmed coverage and retention horizon. Prohibit unsafe deletion of inputs needed for active recovery. If permitted retention expires, show the remaining proof and label unavailable replay. No provider secrets, raw payloads, account identifiers or private alert contents in telemetry.

### C. Handle completeness, late data and recovery

Use an observable state machine. Distinguish disabled, connecting, warming, healthy, uncertain, repairing, reconciling and quarantined. Track dependencies per feed, session and instrument. Feed transport health and completeness of a particular price window are different facts.

- Confirm subscriptions before trusting data. Track heartbeat or transport liveness, last valid frame, clock skew, durable watermark and expected coverage. Two missed expected health checks during coverage open one incident. Recover once. A disconnect blocks affected rules immediately. Quiet instruments may have no qualifying trade and thus no bar. Never synthesize a close to fill that minute.
- Admit a first completed minute bar only after its interval ends. Label it closed and revisable. Never consume an in-progress value as final. A rule requiring settled history waits for its documented finality policy. Make stale, delayed, halted, untrusted, pending mapping and unresolved corporate-action inputs ineligible. Block only affected windows. Reset at session boundaries, including early closes.
- On a gap, stop immediate effects for that scope, persist the affected range, fence the old collector and reconnect with bounded exponential backoff and jitter. Resume from an overlapping durable boundary far enough back to rebuild all dependent features. Use a bounded live-arrival buffer and a recovery high-water mark. If it overflows, invalidate tentative state and restart from an earlier trusted point. Do not advance past lost data.
- For a feed without sequence numbers, audit overlapping intervals and perform independent end-of-session reconciliation. Retrieve every page including other symbols, normalize inclusive endpoints, check source and basis and join concurrent arrivals deterministically. A successful response alone does not prove complete coverage. Distinguish confirmed no bar, inaccessible history and an unresolved hole. A no-bar minute still breaks a rule requiring consecutive closes.
- Recompute from the earliest affected input through downstream state, including cooldown and subsequent crossings. Compare the independent batch reference at a common high-water mark before resuming. Failures stay visible and quarantined. Recheck the lease and any new tail before atomic promotion. Continue unrelated symbols and daily and weekly processing.
- Never dispatch historical crossings during replay or catch-up. Show missed events in history. Establish the current baseline quietly and permit only fresh subsequent transitions. Handle a correction to an already delivered alert separately under the correction policy. A restart, rate limit or delayed backfill must never refresh the original expiry.

## 5. N05 · A useful alert the owner can control

### Reference conditions

Implement at least one real rolling market condition and a second evidence-based topic using existing committed research. Keep rules versioned and deterministic. Show which versions, facts and preferences were applied.

**Five-minute downside move.** On a watched fictional ETF, require six consecutive eligible, closed one-minute raw bars in the same regular session. Compute `100 × (close[t] / close[t−5] − 1)`. Compare unrounded decimals by cross multiplication. Enter at or below −2.00%, stay active until at or above −1.00%, then rearm. These are demonstration thresholds, not investment recommendations. Six observations are needed for five elapsed minutes. A first valid window establishes a baseline. No retroactive alert when subscribing, changing a threshold, warming up or returning from a gap.

**Material filing revision.** Consume the established, verified revenue comparison when a newly visible amendment reverses its direction. Demonstrate the historical −10% to +2% example with a 12 percentage point change, linking each dated calculation. A pending amendment must flag uncertainty, never a verified reversal. Count a single source revision once across polls and reports. No new SEC calls and no inference. Use staged prospective visibility in the test, so enabling this topic does not broadcast old issues.

### Policy and data model

- Separate a rule evaluation, a condition episode, an owner-visible alert version, a channel attempt and an acknowledgment. A persistent breach is one episode. Identical ticks, reconnects, redelivery and concurrent workers cannot create new originals. Use stable IDs across revisions. Distinguish a genuine new post-rearm crossing from an update to an existing episode.
- Persist an effective-dated policy with enabled topics and instruments, minimum urgency, quiet interval and IANA timezone, cooldown by condition, immediate channel and expiry policy. Suggested local defaults are inbox history only, no foreground interruption until opt-in, 22:00–07:00 Pacific quiet hours, 15-minute cooldown and two-minute market freshness. Derive market expiry from the source interval end, capped at session close. Use a separate longer validity for research revisions.
- Define half-open quiet windows and exact boundary behavior. Convert the actual instant to owner local time, including repeated and skipped DST hours. Treat disabling quiet hours explicitly. Settings edits are prospective. Check permission both at eligibility and before handoff. Opting out cancels pending delivery. Opting in later cannot resurrect older alerts.
- Record mute, minimum urgency, cooldown, quiet hours, expired, stale, policy changed, unknown and coverage-blocked reasons distinctly. A suppressed episode stays visible without repeated interruptions. Never flush a backlog after quiet hours. Keep operational health and recovery visible independently of market mutes. REPORTS=off preserves its documented scope. Provide an explicit emergency stop for immediate alerts.
- If a new material revision changes the explanation, direction or eligibility, append a linked update or withdrawal, with before/after evidence and bidirectional links. Preserve the original as sent. A critical withdrawal of a delivered false alert may bypass routine cooldown once. Respect channel permission, quiet hours, privacy and the correction's own expiry. Never send a withdrawal for a hidden original as a new unsolicited interruption.
- Use one transactional intent per alert revision and channel. Track queued, suppressed, attempted, accepted, uncertain, failed and expired separately from read/dismissed and superseded. If dispatch may have succeeded, reconcile by stable ID or leave uncertain. Retry only a proven safe failure within validity. No claim of exactly-once external delivery. The local capture must be idempotent.

### Immediate channel and interface

Deliver a working foreground channel to the private web app. Use authenticated same-origin server-sent events or an equivalent low-latency mechanism plus cursor-based catch-up. The database is authoritative. Send minimal event IDs and fetch details through the protected API. Avoid keeping a database transaction open per browser. Reject stale or unauthorized sessions. Test disconnected tabs, duplicate cursors, slow readers and expired cursors. A reload populates history without replaying old banners.

| Surface | Owner tasks |
| --- | --- |
| Today | See a live-updating simulated alert, open the original and correction, dismiss or acknowledge, filter suppressed and expired items |
| Research | Inspect the six bars, timestamps, freshness, calculation, rule version and independent verification. See why a missing interval blocks an alert |
| Settings | Select topics, thresholds, urgency, quiet hours, channel and cooldown. Preview the next applicable window. Test local capture. Disable immediately |
| Health | Inspect feed, venue, simulated or delayed mode, last durable minute, skew, gaps, retry time, mismatches, queue age, quota and latency denominator |

Use existing owner checks, generated TypeScript client and versioned API conventions. Suggested routes are GET /v1/alerts with a stable cursor, GET /v1/alerts/{id}, GET /v1/alerts/stream, GET and PUT /v1/alert-preferences, POST /v1/alerts/{id}/acknowledge and GET /v1/stream/health. Keep static routes distinct from IDs. Reuse idempotency keys and stale-write checks. Cover validation, collisions and stale settings. Do not expose a public ingest endpoint.

Provide a clear simulated label, accessible status text and keyboard controls. Prevent notification storms across reconnects and tabs. Show closed-app limitations. A local capture simulates external handoff, never device delivery. Protected details stay behind the owner session. External preview fixtures contain only a neutral prompt to open the private inbox. A hidden tab, a successful enqueue and an acknowledged owner read are three different observations.

## 6. Worked acceptance tape

Use a synthetic symbol, XNYS Tuesday August 4, 2026 and New York interval start times. The feed clock delivers each closed bar two seconds after its interval ends. Begin with a confirmed foreground subscription, no quiet period, 15-minute cooldown, two-minute validity and a healthy collector. The following are separate branches off the same opening.

| Minute starts | Close | Expected owner effect |
| --- | ---: | --- |
| 09:30–09:35 inclusive | 100.00 each | First complete window at 09:36:02 is flat. Armed, zero alerts |
| 09:36 | 98.00 | At 09:37:02, 98 / 100 − 1 = −2%. One original A. Deliver only once even if repeated |
| 09:37 | 97.80 | −2.20%. A stays active, no second interruption |
| 09:38 | 99.00 | −1.00% exactly. Rearmed |
| 09:39 | 98.00 | −2.00%. New episode, recorded and suppressed by cooldown |
| 09:40 | 97.90 | Continued breach, no delayed repeat |

**Correction branch.** Fork immediately after A, before the 09:37 bar closes. At 09:37:30 receive a revision to the 09:36 close of 99.50. The move becomes −0.50%. Withdraw A, preserve the original view at 09:37:15 and issue exactly one eligible linked correction. Redeliver the update and the stale original. Neither may resurrect A. Settle ambiguity with an authoritative synthetic snapshot. For a separate quiet-hours test, keep the 09:37 close at 98.00, start quiet hours at 09:38 and revise both breached closes to 99.50 in one confirmed correction batch at 09:38:30. Verify the withdrawal remains visible without an interruption.

**Gap branch.** Drop the connection after 09:35, miss the 09:36 crossing and recover after 09:42. Supply overlapping pages with duplicated boundaries and out-of-order arrivals. The repaired history must match the uninterrupted source reconstruction. There are zero catch-up interruptions. Repeat with the recent page denied, an empty minute, a wrong feed, an overflow and an intentionally wrong reference. Show a reason for each blocked result. After successful recovery feed fresh flat bars through a rearm, then a new fall outside cooldown. Confirm exactly one fresh alert.

**Independent scope.** While that symbol is quarantined, a second healthy symbol must still work. Run a separately staged amendment and scheduled report. Changing an earlier close must recompute its later use as a denominator. Verify a correction that changes a later episode even though the most recent closing price is unchanged.

## 7. G6 · Proving parity and latency

### Two different replay questions

1. **What was knowable then?** Replay immutable receipt order with recorded commit boundaries, policy versions, clock, connections, outages and corrections. Reproduce the sequence of eligible, suppressed, withdrawn and expired effects, including reasons and identities. Replay produces no external effects or new live inbox rows.
2. **What should the repaired series show now?** Build a simple, independently implemented batch reference from the full authoritative fixture at each selected watermark. Sort by economic time, apply eligible revisions, recompute every window and compare values, coverage, active state, transitions and eligible actions. Do not call the streaming projector as the oracle. A repaired crossing absent during the outage is an explained historical difference, never a retroactive push.

Start with hand-computed examples. Add seeded randomized tests with arrival permutations, duplicates, late corrections, a missing page, failovers and restarts. Compare at intermediate boundaries and after repair. Fail closed on any unexplained difference. Include a deliberately corrupted feature that the verifier must catch. Retain a small diff of the first divergence with source, policy and clock context. Identical frozen inputs must reproduce business outputs across runs, excluding measured timing.

### Performance protocol

Measure rather than infer. Run a real local collector, PostgreSQL, projection, outbox and capture receiver with live wall time, plus a foreground browser smoke measurement. Inject synthetic provider frames through the real decoding boundary. A test that directly calls a pure function or advances a frozen clock cannot prove latency.

- Start at the first receipt of the decisive eligible frame, before decoding, queueing, validation and commit. All entries in a batch inherit that frame timestamp. End at positive handoff to the designated channel receiver. For capture, wait for durable acceptance. Record database enqueue and browser receipt separately. For a delayed decision, never restart the stopwatch after a queue wait. Report receipt-to-eligibility explicitly.
- Publish source interval end to receipt, receipt to decision, decision to handoff, total receipt to handoff and device or browser observation. A one-minute bar does not establish five-second trade-to-phone responsiveness. Unknown device latency stays unknown. Report skew, stalls and restarts. Use a common clock domain or valid cross-process measurements.
- Suggested workload is ten symbols with normal simultaneous minute bursts, duplicate frames and concurrent review jobs. Use a repeatable, accelerated fixture with at least 200 expected eligible handoffs across independent episodes, plus a separate real-cadence smoke. Disclose acceleration, CPU, OS, database, input rate, seed, warm-up, duration and sample counts. Keep actual I/O and elapsed measurements unaccelerated. Test overload separately.
- Set expected eligibility with the independent oracle before benchmarking. Record all expected, suppressed, attempted, accepted, failed, timed-out, lost and duplicate counts. Use nearest-rank p95 at ceiling of 0.95 × N and report p50, p99 and maximum. Count missing expected handoffs as failures, never fast samples. Show both successful timings and deadline success over all expected events. Insufficient evidence is unverified.
- Local target is **p95 < 5,000 ms**, zero unexplained parity mismatches, zero duplicate effects, zero missing expected handoffs in the healthy run and zero stale pushes during recovery. Report degradation, recovery duration and blocked intervals independently. Keep noisy wall-clock benchmarks separate from deterministic CI assertions. A local pass leaves connected performance unverified.

## 8. Implementation sequence, verification and handoff

1. **Baseline and safety.** Record prior results, prove isolation, add forward migration and an offline source harness. Test the supported upgrade, rollback and mode-flip paths.
2. **First vertical slice.** Feed six closed bars and a crossing through actual transport decoding, durable state, policy, local capture and a running browser. Confirm one visible alert and one handoff after a duplicate. Build the batch verifier alongside it.
3. **Reliability.** Add revisions, durable cursors, fencing, reconnect, gap repair, quarantine, overflow and forced crashes. Validate both replay questions. Establish shadow parity before activating local interruption tests.
4. **Owner controls.** Complete N05 preferences, expiry, corrections, amendment topic, operational health, foreground reconnect and mobile review. Test exact quiet and cooldown boundaries, DST, holiday and early close, settings races and uncertain dispatch.
5. **Measure and harden.** Run the benchmark and independent failure scenarios, fix regressions and document the exact environment. Check the final diff, schema, setup, CI packaging and restore path.

### Reproducible commands and regression suite

Use Python 3.12 via uv, Node and pnpm versions from the checkout, Postgres 16 and the documented local workspace restrictions. Inspect targets first and set dedicated DATABASE_URL, TEST_DATABASE_URL, BROWSER_DATABASE_URL, OBJECTS, BROWSER_OBJECTS and restore settings as applicable. Never aim a destructive test at an owner workspace. Keep conflicting demo timelines in separate databases.

- Exercise relevant existing targets including `make setup`, `make migrate`, `make demo`, `make tick watchdog replay verify`, `make paper-demo`, `make paper-verify`, `make investigation-demo STEP=catchup` twice, `make investigation-tick sandbox-demo investigation-verify` and isolated `make restore`. Run `make schema` twice and check for drift, `make check`, `make test` and `make e2e`. Report unavailable tools accurately.
- Preserve a matched 005 checkout, uv.lock, PostgreSQL dump and private objects. Compare original report digests, revisions, paper run IDs, reviewed choices, cash and known visibility before and after migration. The prior final catch-up recorded 11 objects, five paper runs, 62 review streams and 16 issue revisions across 14 Saturdays. Use the actual baseline for that workspace. Never change a checksum to make replay pass. Verify rollback by restoring a copy with original code. Verify new stream history after restoring the upgraded copy.
- Add documented equivalents of `make stream-demo`, `make stream-worker`, `make stream-verify` and `make stream-benchmark`. These commands are proposed, not present in 81634e8. Provide staged crossing, correction, disconnected, recovered and overflow scenarios, repeat-safe seeds and a clean offline walkthrough. Verification must detect corrupt history and fail visibly.
- Add browser journeys at desktop and phone widths. Verify updates without refreshing, navigation between revisions, focus, opt-out, offline recovery, stale preferences and a slow tab. Keep the original daily, paper and weekly journeys passing. Check for outbound attempts with every external credential absent.

### What to deliver

Update README, operations, schema/client, fixtures and any affected architecture notes. Include a runbook for pause, reconnect, rejected entitlement, stuck repair, mismatch quarantine, disk pressure, credential isolation, stale worker, capture uncertainty and rollback. Keep historical review reports intact.

Write `docs/phase-4-status.md` with revision range, working-tree scope, migrations, commands, actual test counts, fixture IDs, first divergence if any, latency and loss tables, known limitations and release decisions. Separate G1–G5 regression status, N05, G6 correctness, G6 latency, local use, connected shadow, external notifications and all prior holds. Include a short future pilot protocol with independent source comparison, no delivery, entitlement proof, disconnection and cutoff recovery. Never imply a live pass from fictional data.

The [independent reviewer](../prompts/TRADING_PHASE_4_REVIEW_PROMPT.md) should be able to reproduce the story from a clean checkout, identify an incorrect alert without trusting the application and explain precisely what still prevents connected use.
