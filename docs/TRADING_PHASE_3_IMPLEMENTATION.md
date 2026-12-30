# Trading Research · Phase 3 implementation plan

**M3 · Deeper investigations, weekly review and measured discretion**

[Repository](https://github.com/jasonkli21/trading-platform) · [Reviewed M2 baseline 1844879](https://github.com/jasonkli21/trading-platform/commit/184487907f8934e45b4800dce34fc01cd65a4ee3) · [Astra High implementation](../prompts/TRADING_PHASE_3_IMPLEMENTATION_PROMPT.md) · [Independent Astra High review](../prompts/TRADING_PHASE_3_REVIEW_PROMPT.md)

Use the [PRD](PRD.md), [architecture](ARCHITECTURE.md), [M1 review](phase-1-review.md), [M2 handoff](phase-2-status.md), [M2 review](phase-2-review.md) and [operations](operations.md) from the actual checkout. The PRD owns outcomes. The numerical defaults and examples below are proposed engineering choices and test cases. Record any substantive deviation and its evidence.

## 1. The owner experience

On Saturday I open one private review. It tells me whether a semiconductor supplier's revenue decline survived an amendment, how many peers actually reported, which sources disagree, what remains unknown and when the system will look again. I can inspect a new candidate without adding it to my watchlist. I can see what waiting or skipping would have changed, then compare a confirmed manual fill with the simulation and explain every dollar of difference. The whole demonstration runs locally with no keys, no inference, no broker and no subscription.

| PRD requirement | Working product | Evidence to retain for G5 |
| --- | --- | --- |
| R06 | Follow a question through targeted retrieval and conflicting evidence | Two dated views, verified citations, independent source count, stop and reopen trail |
| R07 | Discover a candidate outside the watchlist | Frozen membership, screen inputs, missing coverage and prospective acceptance |
| N04 | Review the week every Saturday at 09:00 America/Los_Angeles | One private issue per cutoff, including quiet and partial weeks, replay and correction |
| D06 | Preview, confirm and match manual activity | Partial fill, cancellation, duplicate, correction, unrelated and unresolved cases |
| E04 | Compare model, delayed, skipped and observed outcomes and reconcile a paper session | Separate ledgers, cash bridge, incomplete interval and broker timeout recovery |

**Scope boundary.** Retain manual execution. Evidence and generated prose can never create a recommendation, revise a rule, promote a strategy, change exposure or authorize an order. Preserve the existing M2 decision policy. A rejected experiment remains rejected. Defer streaming, intraday alerts, paid feeds, automated execution, production broker credentials, tax accounting and new investment strategies. Do not change Portfolio Intelligence or Personal AI System.

## 2. Checkpoint zero · inherit the release decision

The [Phase 2 review](phase-2-review.md) explicitly recommends holding **both connected use and Phase 3**. It approves isolated fictional practice. G1 lacks live provider proof. G2 passed with local capture only. G3 and G4 passed locally. No strategy qualified for real use. A merged commit and a green test suite do not close these gaps.

1. Record HEAD, working tree, applicable instructions, actual gate evidence, schema head, toolchain and workspace isolation. Re-run baseline checks. Reproduce the −10% to +2% amendment, a late or partial daily, a rejected trial and the five paper paths before making changes. Preserve failing evidence and fix relevant inherited defects first.
2. Read any newer release decision. Track individually the identified SEC current/comparative filing tie, a consecutive entitled ETF pair on the same basis, action and historical universe completeness, connected polling, reconciliation, cutoff and recovery with delivery off. Separately track real delivery, hosted identity, independent watchdog and the reliability sample. Zero observations give no success rate.
3. The earlier review records automatic rejection of a connected smoke attempt. Neither this plan nor either prompt grants permission to access providers. Do not retry a denied action by another route. Document the exact missing prerequisites and reference the existing runbook for a separately authorized operator. No live smoke, real data, external inference, mail, deployment, payment or broker call is required for either coding session.
4. **Proposed scope for this handoff.** When the owner launches implementation with this plan, proceed with isolated, fictional M3 engineering while preserving the previous release hold. This is a narrower engineering exception, not evidence that the reviewer cleared M3. If checkout instructions explicitly prohibit even isolated development, resolve only those prerequisites and independent tests first and report the conflict. Record each outstanding release decision in the handoff.
5. Fail closed in code. Demo/test use fakes, private synthetic files and local capture. Connected and hosted runtimes retain their existing M1 behavior and expose no M3 owner activity, jobs, external AI, broker, or M2 manual activation while held. Enforce at route registration, command entry, worker claim and commit, including direct calls after a workspace change. Flags or a key in the environment cannot clear a hold. Require separate evidence review and an explicit owner release decision before enabling each external capability.

## 3. Build on the reviewed system

Keep the existing Python/FastAPI service, PostgreSQL 16, private object storage, durable worker queue, generated TypeScript client and React web application. No new always-on service is needed for local use. Follow actual code over aspirational package names.

| Existing seam in services/api/app | Extension |
| --- | --- |
| core.py, worker.py and paper/jobs.py | Add bounded work kinds, due keys, lease fencing and recovery without letting optional jobs starve daily work |
| research.py and existing source adapters | Add question investigations and screens around dated observations. Reuse the existing comparison and filing proof |
| reporting.py and delivery paths | Share rendering, content addressing and replay primitives. Add independent weekly identity and a private weekly read model |
| paper/journal.py and paper/jobs.py | Reference immutable proposals, decisions, runs and marks. Keep observations, matching and reconciliation in a separate domain |
| http.py, CLI and apps/web | Follow existing owner access checks, typed errors, preview/confirm flows, generated API and responsive navigation |

Use small modules with explicit inputs. Keep pure comparison, attribution, quota and state-transition functions independent of HTTP. Separate clocks, repositories, files and transports for deterministic tests. Do not introduce a second scheduler, message broker, vector database or general-purpose agent framework.

### Persistence and recovery

- Add forward Alembic migrations after the actual head (004 at baseline). Preserve prior schemas and historical bytes. A new weekly identity must coexist with daily uniqueness, including on holidays and backfills. Use additive records or a proven compatible migration. Never reseed a populated workspace to upgrade it.
- Persist immutable question and universe versions, runs, evidence links, attempts, stop reasons, screen candidates, quota reservations, issues, import batches, activity, match revisions, attribution manifests and sandbox events. Use unique constraints on logical identities. Keep mutable work status separate from economic history. Use private, hashed objects only where retention is permitted.
- Separate event time, publication, first seen, durable availability, effective date and decision time. Reuse DB.lock for short serialized writes, DB.confirm from a later transaction and DB.visible_through for point-in-time reads. Never hold locks over retrieval, parsing, model calls or simulations. Persist the actual knowledge boundary and references used. An earlier event discovered later cannot enter an old report.
- Freeze work against input versions. Claim and compute outside write locks. Revalidate mode, lease, basis, question version, lineage and dependencies before publishing. Stale workers cannot commit. Bound retries, add backoff and expose terminal failures. Recover an interrupted object write without double publication or duplicate economic effect.
- Replay from retained inputs and approved outputs with outbound traffic denied. Pin code, dependencies, calendar, rules, model configuration and schema versions. Preserve the M2 matching-engine restriction. For old results requiring an earlier source digest, use the matching checkout and lockfile or report the incompatibility. Never bless an old run by recomputing its digest with new code.

## 4. Vertical slice A · investigate an actual question (R06)

Start with the existing revenue-decline story. Deliver a complete deterministic path from a new eligible filing to a follow-up, evidence timeline and linked outcome before adding AI. A generic chat box or a static fixture summary cannot meet R06.

1. **Version the question.** Store focal issuer, linked fund, peer, customer and supplier relationships with provenance and effective dates. Specify comparable periods, metric, unit, accounting basis, competing explanations, missing facts, approved sources, expiry and limits. Owner-curated relationships are sufficient. A relationship alone says nothing about cause.
2. **Plan targeted work.** On new eligible evidence, material correction or a due revisit, deduplicate by question version and trigger revision. Rank relevant missing comparisons by time sensitivity, novelty and exposure locally. Start with stored evidence. Follow a decline by checking the prior comparable filing, recent eligible peers and one alternative explanation such as a supply interruption. Avoid recursive graph traversal.
3. **Retrieve beyond the cache.** Implement a real targeted source contract using approved SEC submissions, facts and referenced filings. In the demo exercise it against a fixture transport that requires a second request for previously unseen evidence. Keep connected dispatch gated. Constrain origins, accessions, paths, sizes, types, timeouts, redirects, retention, source throttles and total attempts. Never follow arbitrary document links. A failed check is a coverage gap.
4. **Evaluate competing explanations.** Cite accession, revision, original document family and precise span or structured fact locator. Validate issuer, fiscal period and duration, currency, scale, basis, arithmetic and source visibility. Collapse mirrors, restatements and syndicated copies into their underlying families while preserving distinct revisions. Distinguish a correction from two independent conflicting accounts. Preserve supporting, contrary, incomparable and missing observations. Show the eligible peer denominator, observed count and number declining.
5. **Bound and stop.** Default to two follow-up rounds, eight distinct retrieved documents, twelve total outbound attempts including retries and a five-minute elapsed deadline per investigation. Count and reserve across restarts and workers. Earlier source or daily caps win. Persist attempted and skipped steps, unresolved questions, reason for stopping and next check. Stop on sufficient evidence, unresolved conflict, exhaustion, expiry, cancellation or deadline. A materially new revision can reopen the question as a linked run. Repeated unchanged polls cannot reset its budget.
6. **Keep the finding descriptive.** Show the exact result the owner could know at the cutoff. Three eligible peers, two comparable reports and one decline means 1/2 reporting peers declined with coverage 2/3. A republished copy cannot change either fraction. An amendment from $90M to $102M against $100M produces +2% and a 12 percentage point correction. Keep the earlier −10% view. A disputed customer claim can remain unresolved even after the arithmetic is settled.

## 5. Vertical slice B · discovery without changing the portfolio (R07)

Use a small, owner-approved liquid universe with dated stable IDs, sector proxies and a documented inclusion basis. Start with a dozen synthetic names across two sectors, including at least one off-watchlist issuer. Record eligibility, removals, renames, delistings and effective sessions prospectively. Label incomplete historical membership. Never use today's constituents as a historical sample.

- Run once per completed eligible session and universe version. For a candidate and its sector proxy use consecutive aligned sessions and the same authorized adjustment basis. Proposed screen statistic is candidate close-to-close return minus proxy return. Flag an absolute spread of at least **3 percentage points**. A +5% move versus +2% qualifies exactly. Use decimal arithmetic. No forward fill or comparison across missing sessions, mixed bases or unresolved actions.
- Independently flag new qualifying filing revisions using a versioned allowlist of forms and material items. Show the actual rule hit. A missing price does not suppress the filing path. If current rights only cover ETF prices, leave unsupported equity screens incomplete. Do not expand Tiingo usage by assumption.
- Deduplicate repeated polls and merge reasons for the same candidate and session. Show searched, eligible, checked, missing and flagged counts by source, plus rank and why. Offer inspect, dismiss with reason, snooze or explicitly add to watchlist. A confirmed addition affects only subsequent eligible observations. Never mutate a trial universe, strategy, decision or prior report.

## 6. Optional AI and a strict $0 operating policy

**Acceptance baseline.** On an existing machine with the local stack installed, the full G5 demonstration requires $0 incremental provider spend. No card, free trial, subscription, paid credits, remote storage, remote scheduler, hosted email, LLM, cloud account or connected broker. Existing hardware, power and internet are outside that claim. Sleeping laptops miss scheduled times. Show late catch-up and coverage limitations. Do not promise hosted reliability or unlimited free market history.

Use the strict-free approach discussed for Personal AI System. Keep provider selection, capability checks and usage accounting local to this repository. Do not depend on another running app, its keys or a consumer chat subscription.

| Capability | First implementation | Future enablement |
| --- | --- | --- |
| Evidence and reports | Existing deterministic SEC comparison, local fixtures and templates | [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) with [fair access](https://www.sec.gov/about/developer-resources) and an identified client. Access alone grants no third-party processing rights |
| Prices and actions | Existing M2 offline import and synthetic tapes | Reuse [Tiingo daily](https://www.tiingo.com/documentation/end-of-day) only within verified account, security, volume, retention and adjustment rights. Never assume a free complete historical universe |
| First optional cloud model | Implement a Groq adapter and exercise the actual request/response boundary with recorded synthetic cases | [Groq limits](https://console.groq.com/docs/rate-limits) are organization and model dependent. Verify a free-only organization and [data controls](https://console.groq.com/docs/your-data) |
| Second optional cloud model | Implement a Cloudflare Workers AI adapter using the same contract and fake transport | [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) lists 10,000 neurons daily on Workers Free. Workers Paid can bill overages. Check [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/) and model terms |
| Additional candidate | Keep Gemini disabled. No dependency for G5 | [Gemini terms](https://ai.google.dev/gemini-api/terms) restrict professional/business versus consumer use and describe unpaid data handling. Establish eligibility for this personal tool before integration. Inspect [active project limits](https://ai.google.dev/gemini-api/docs/rate-limits) |
| Broker simulation | Local deterministic transport and separate ledger | Optional [Alpaca paper-only](https://docs.alpaca.markets/us/docs/paper-trading) contract subject to separate verification and approval |

These are documentation references, not account entitlements. Recheck pricing, model availability, plan, use rights, region and retention at activation and after changes. Do not hard-code a model catalog or assume free service from an API key.

### What AI is allowed to do

Implement one narrow use case. Given a permitted public excerpt, propose a structured statement supporting or weakening a hypothesis with evidence offsets. No tools, browsing, trade suggestions, autonomous follow-ups or free-form report writer. Use explicit schemas for issuer, period, value, scale, unit, basis, source revision, exact span, polarity and abstention. Verify the quote, binding to the right entity, period, sign and arithmetic independently. Reject invented locators, unsupported interpretations and ambiguous units. Label unverified narrative for owner review. Keep the deterministic result if verification fails.

- Treat every retrieved byte and model response as hostile data. Use a server-side field allowlist, fixed request destinations and bounded outputs. Never send holdings, orders, account IDs, portfolio context, owner questions, proprietary prices, licensed content without permission, private notes, logs or credentials in a prompt. Prove this by inspecting captured requests. Public availability alone is insufficient permission.
- Bind the cache to permitted content hash, locator, question template, schema, prompt version, provider, resolved model version and settings. Persist validated output, status, usage and provenance per retention policy. A changed extraction is a new version. Never call a current model during replay or use modern knowledge to improve a historical backtest.
- Check in a labeled synthetic evaluation set independent of development examples. Include amendments, mirrored stories, ambiguous periods, contradictory values, scale changes, injection and cases requiring abstention. Report denominators, coverage, support, numeric/direction/unit correctness, false acceptance and abstention by category. Reject all planted unsupported claims. Fixture tests establish contract behavior only. Report real model quality as unmeasured until a separately approved evaluation.

### Cost controls and failure modes

1. Default to **off** with zero external calls. Allow a future explicitly selected **strict-free** policy only after release, with an approved account, provider, model, rights, fresh plan evidence and provider-enforced no-overage protection. Unknown or paid-capable profiles are ineligible. Do not add a paid execution path now.
2. Suggested app limits after activation are two inference attempts per investigation and ten per day total, with a 2,048-token input ceiling and 256-token output ceiling per attempt. Count the full serialized prompt and bound generated reasoning where applicable. Lower provider limits always win. Decline unbounded requests. Reserve against every relevant rolling and reset window in native requests, tokens or neurons. Use a documented safe maximum when exact preflight usage is unavailable, otherwise abstain.
3. Serialize reservations by provider account, model where applicable and window. Include concurrent workers and retries. Account for shared usage with Personal AI System through an enforceable allocation, or require a dedicated free-only quota boundary. Track reserved, consumed, remaining, next reset and denied reasons. Never assume an independent key gives an independent quota.
4. Reconcile actual usage once. Retain worst-case consumption for uncertain calls until reconciliation or the applicable reset. Respect 429 and retry hints. A timeout, invalid model, exhausted quota, changed plan or stale pricing cannot trigger paid routing. A second explicitly approved free provider must pass every check independently. Default fallback is deterministic immediately. Never delay a scheduled brief waiting for AI.
5. Show effective mode, last eligibility check, source gaps and fallback in Settings. Test simultaneous final-slot requests, process death, duplicate dispatch, missing usage, timeout at reset, secret leakage and paid-account misconfiguration. Prove no accidental outward request in off mode. Future paid use requires separate configuration, owner approval, a monetary budget with hard enforcement, and new tests. A missing budget must continue to mean zero.

## 7. Vertical slice C · observed manual activity (D06)

A decision, including Follow, is never a fill. Keep read-only observed transactions separate from M2 hypothetical activity, the broker sandbox and the external portfolio system of record. Implement the genuine import and entry path with fictional examples. Real-account use remains held.

- Support manual entry and a documented versioned UTF-8 CSV through one normalization pipeline. Include owner-local portfolio alias, source, external order and event identities, stable instrument, side, event type, execution timestamp with offset, quantity, price, USD fees, settlement date and correction reference as applicable. Represent partial executions as incremental fills. A cancellation changes only the unfilled remainder. Store import time independently of economic time.
- Validate bounded file/row sizes, finite decimal amounts, timezone, signs, currencies, event dependencies and duplicates. Reject ambiguous symbol mappings, cumulative-as-incremental imports, impossible totals and malformed corrections. Do not infer omitted fees, opening balances or cash flows as zero. Keep sensitive source files out of logs, public paths, error traces and Git. Escape formula-like cells in exports.
- Preview normalized rows, rejected lines, collisions, proposed links and before/after cash and positions. Block confirmation of an invalid batch. Bind confirmation to the preview digest and current ledger version. Make retries idempotent across reordered files and overlapping imports using stable source event IDs. A conflicting reused ID must surface for review. Append linked corrections or reversals without rewriting originals.
- Suggest a match by portfolio, instrument, side, window and remaining quantity. Require explicit confirmation. Support several partial fills per proposal, ambiguous, unmatched and explicitly unrelated activity. Prevent duplicate allocation or matching beyond available size. An unrelated valid trade still affects equity. Cancellation never erases a fill. Keep the original proposal and any invalidation visible.
- Follow the architecture's `POST /v1/fills/imports` and `GET /v1/portfolios/{id}/attribution` contracts. Add explicit confirmation and matching commands, versioned read views for investigations, screen queue, weekly issues and paper differences. Reuse owner checks, Idempotency-Key and If-Match. Exercise equal retries, 409 collisions, 412 stale revisions and 422 validation. No public upload endpoint or generic order route.

## 8. Vertical slice D · explain outcomes (E04)

Preserve M2's two fixed mixes, model, delayed and discretionary paper books. Add an independently reconciled observed ledger and a separate broker-paper view. Reuse validated raw marks, action accounting and cash rules. Do not insert observations into a simulation or rerun a rejected trial as an approved policy.

**Comparability first.** Require a reconciled opening snapshot, aligned periods, capital and external flows, complete fills and costs, consistent marks, membership, corporate actions, settlement and a closing control total. Show coverage intervals and precise blocking reasons. Permit partial factual balances where justified. Suppress affected performance comparisons and decision attribution on missing or ambiguous inputs, unexplained residuals or an unmatched material event. An explicitly unrelated trade is a separate contributor. A flat market deposit creates no investment return.

**Build a reproducible bridge.** Calculate simultaneous portfolio outcomes. Separate model versus waiting, selection and sizing versus model, then observed versus the selected path. Isolate timing, execution price, quantities, fees, cash drag, external flows and actions with a documented fixed substitution order or an equivalent fully reconciled method. Show overlap or residual explicitly. Never add mutually exclusive counterfactuals. A skipped decision requires a recorded skip or an explicitly labeled hypothetical. Silence is distinct. Avoid causal claims.

### Numerical acceptance case

One synthetic instrument, $1,000 opening cash, ten-share target, no flows or actions, all trades settled, final mark $110. Model and delayed costs are zero in this isolated test. Compare full portfolio values at the same close.

| Path | Execution | Closing cash | Closing equity | Gap to model |
| --- | --- | ---: | ---: | ---: |
| Model | 10 at $100 | $0 | $1,100 | $0 |
| Delayed | 9 at $102, whole shares within cash | $82 | $1,072 | −$28 |
| Explicit skip | None | $1,000 | $1,000 | −$100 |
| Observed | 4 at $101 and 2 at $103, $1 fee each, cancel 4 | $388 | $1,048 | −$52 |

The observed gap is $40 of missed appreciation on four shares, $10 of higher execution prices on six shares and $2 of fees. The delayed gap is $10 from one fewer share and $18 from price. These are separate comparisons. Remove one observed event while retaining the closing statement and require incomplete attribution. Reimport, correct a fee, verify both as-of views and reconcile again. Also test a split across partial fills, entitlement before sale, later dividend payment, unsettled proceeds and a deposit.

## 9. Vertical slice E · broker-paper reconciliation (E04)

Build the sandbox state machine, isolated adapter contract and local fake exchange. Exercise the intended paper protocol through injected responses. The local test session must work completely offline. Leave any real sandbox session unverified until separately approved.

- Keep paper intents outside the normal owner web service. No bridge from recommendations, model text or imported observations to orders. Use a separate runner identity and store dedicated to paper, explicit manual intent, deterministic client ID and a durable write before dispatch. No embedded keys or live broker transport.
- For a future Alpaca adapter pin the exact HTTPS origin `https://paper-api.alpaca.markets`, allowed routes and methods. Reject overrides, redirects, unknown accounts, conflicting environment proof and live-capable credentials. Bind startup and subsequent operations to the expected verified paper-only identity. Fail closed if that cannot be proven. The two Astra sessions must never submit even an external paper order.
- Track intent, acknowledgment, uncertain timeout, rejection, partial fill, fill and cancellation. A timeout after acceptance triggers lookup by original client ID before any retry. Ambiguity freezes further sends. Deduplicate execution IDs, handle out-of-order status, reconcile snapshots, cash, open quantity and positions. Never book a cumulative fill count twice.
- Oracle with zero fees and $1,000 cash. Request 10 shares, lose the acknowledgment, recover the same order, receive 4 at $100 twice with the same execution ID, then cancel 6. Exactly one execution, 4 shares, $600 cash, zero open quantity. Reconnect and replay unchanged. A missing dividend in the simulator is an explained difference. A mystery $1 cash gap remains unresolved. Neither silently changes the local economic ledger.

## 10. Vertical slice F · weekly review (N04)

Make the weekly issue the end-to-end product demonstration. Reuse the existing private inbox, source links and delivery controls. Keep daily content, historical hashes and daily notification identity intact.

- Derive Saturday 09:00 in America/Los_Angeles using calendar time, including market holidays. Store UTC cutoffs. A spring transition can produce 167 hours between issues and autumn 169. Use the previous scheduled cutoff exclusive through this cutoff inclusive, with durable knowledge rules. Label the first issue's actual coverage. Recover missed slots in order, each with its own historical boundary. Never backdate new knowledge.
- Show material changes, strongest contrary evidence, open questions, upcoming dated catalysts with references, missing coverage and next checks. Include screened names, research accuracy, resolved and pending judgments, decision outcomes, comparisons that could not be made, and strategies under review or rejected with reasons. Link to the dated evidence and original decisions. Keep private amounts within the authenticated view.
- For accuracy freeze the claim, testable criterion, resolution date and independent labeling rule before observing the result. Show counts of resolved correct, resolved incorrect, unresolved, abstained, revised and unscorable. Explain denominator and overlapping flags. No resolved cases means unavailable. Distinguish extraction quality, hypothesis accuracy and financial outcomes. Permit an optional “Which finding changed a decision?” note.
- Prove a double tick, concurrent claim, crash after publication, delivery retry and late correction yield a single logical issue per cutoff, immutable revisions and at most one original notification intent. Respect reports-off, channel settings and local capture. No external mail. Daily and weekly schedules cannot suppress one another. An unavailable source yields partial coverage. A genuinely quiet week is brief.
- Use Today for issue selection, Research for investigation details and candidates, Portfolio for activity and reconciliation, Settings for health and cost. Reuse existing navigation where possible. Test keyboard-only flows, narrow phone widths, focus restoration, readable numeric tables, text labels for status, source age and clear empty/error states. A stale tab must surface a conflict, never silently reapply a choice.

## 11. Delivery sequence and evidence

Implement and test in thin, usable increments. First close local prerequisites and add the migration and capability boundaries. Then deliver A and B, C and D, E and F. Add the optional model adapters behind the tested deterministic path. Finish with a clean installation, upgrade, recovery and independent replay. Keep this order flexible if a smaller vertical slice exposes integration risk earlier.

### Required verification

| Area | Minimum proof |
| --- | --- |
| Upgrade and rollback | Fresh install and populated 004 upgrade. Preserve M1 issue hashes and private objects, M2 decisions, rejected trials, run identities, five books and 18 unique sensitivity cells. Restore a disposable backup with matching PostgreSQL tools and verify references. Document rollback using backup and matching binaries |
| Timing and safety | Concurrent last-slot and confirmation races, expired lease, cutoff just before commit, stale basis, future data perturbation, tampered object, workspace mode flip, hostile model input and blocked network in replay |
| Economics | Independent cash and holdings arithmetic from §8 and §9, split and ex/payment dates, incomplete coverage, unmatched events, retry and reversal, replay after correction. Preserve pending-sale funding constraints and strictly later fills |
| Browser | Fresh demo through investigation, queue and weekly issue. Separate manual import, match, correction and broker discrepancy flow. Include mobile and desktop. Keep M1/M2 journeys passing |
| Cost and operability | Run with all provider settings absent. Verify zero outbound provider calls, no credential requirement and no inference. Prove a quota refusal still publishes a useful deterministic issue. Disable reports and verify independent work behaves as specified |

Use the checkout's supported versions and CI. In disposable, correctly targeted workspaces run the applicable existing commands including `make setup`, `make migrate`, `make demo`, `make tick watchdog replay verify`, `make paper-demo`, `make paper-verify`, `make schema` twice with no drift, `make check`, `make test` and `make e2e`. Inspect targets before using them. Set separate database URLs and private object roots for demo, tests, migrations and restore. Never reset personal data. Add documented offline M3 demo and verify targets, for example `make investigation-demo` and `make investigation-verify`. These two are proposed new commands. A repeat run must be safe. Include staged steps to inspect the original, correction, unresolved case and reconciled results.

### Handoff and verdicts

- Update README, operations, schema/client, data examples, migration/backup instructions, feature boundaries and cost settings. Keep approved architecture and PRD accurate. Do not rewrite historical reviews. No secrets, proprietary payloads, personal imports or generated local stores in the diff.
- Write `docs/phase-3-status.md` with baseline and final working state, changed surfaces, exact reproduction commands, test counts, before/after observations, synthetic IDs and expected outputs. Map each requirement to code, tests and observed result. Explain failures, workarounds, skipped checks, data provenance and unresolved risks.
- Report G1–G4 independently and G5 by requirement. Distinguish passed locally, failed, blocked and unverified. Give separate decisions for isolated use, connected research, free cloud inference, real observed activity, external broker paper and M4 readiness. A fictional paper reconciliation can pass locally while provider behavior remains unverified. No automatic promotion or release.
- Hand off the actual diff to a separate Astra High session using the [review prompt](../prompts/TRADING_PHASE_3_REVIEW_PROMPT.md). Preserve a clear comparison base whether the implementation is committed or still in the working tree.
