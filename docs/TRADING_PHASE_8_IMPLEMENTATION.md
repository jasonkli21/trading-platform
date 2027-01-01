# Phase 8 · AI-assisted research and investigation

[Trading Research](https://github.com/jasonkli21/trading-platform) · [Phase 7 review commit b25db44](https://github.com/jasonkli21/trading-platform/commit/b25db44a559f4beb5c07b70f53914896d9012063) · [Baseline CI run](https://github.com/jasonkli21/trading-platform/actions/runs/53074061318)

[Astra Medium implementation](../prompts/TRADING_PHASE_8_IMPLEMENTATION_PROMPT.md) · [Sol Medium independent review and hardening](../prompts/TRADING_PHASE_8_REVIEW_PROMPT.md)

## What the owner should be able to do

**Did the supplier’s sales decline survive the amendment, and how much evidence is there for a wider slowdown?** Open the original research note, inspect the comparatives and follow the correction. A reported decline of 10% becomes growth of 2%. The filing changes the answer to the sales question. Conflicting shipment accounts still leave the cause unresolved. See how many peers actually reported, what evidence could change the conclusion and when the question will be checked again. Reopen the original and find exactly what was known then.

In a separate historical example, ask **“Did rotation help?”** See why the choice of benchmark changes the answer, where coverage failed and why the experiment remains insufficient. Every figure opens its frozen evidence. Neither example requires an account, a downloaded model or a running inference server.

Deliver **8A**, the model interface and verification controls, then **8B**, five working research workflows and the owner experience, in one implementation session. Finish both before independent review. The default experience uses deterministic analysis. A labeled, opt-in simulation must exercise the model path end to end with recorded synthetic responses. A successful phase can establish software behavior and replay on fictional evidence. Real model quality, entitlement and external operation remain unverified.

| Gate | Acceptance evidence |
| --- | --- |
| P8-00 · Compatibility and isolation | Populated baseline, pinned identities, zero-cost environment and negative controls |
| P8-01 · Evidence selection | Dated, rights-checked packets with working citations, explicit gaps and separate research clocks |
| P8-02 · Model interface | Versioned requests, five provider profiles, tested routing and complete deterministic fallback |
| P8-03 · Cost and lifecycle | Shared quota enforcement, durable attempts, safe recovery, cache revalidation and replay |
| P8-04 · Grounding | Strict output validation, independently calculated values, supported claims and safe abstention |
| P8-05 · Research workflows | Five distinct analysts with bounded follow-ups, persistent questions and correction history |
| P8-06 · Strategy interpretation | Read-only verified study notes that retain controls, coverage, sample limitations and test status |
| P8-07 · Owner workflow | Working API, local commands, integrated desktop and mobile journeys |
| P8-08 · Evaluation | Independent labeled cases, explicit denominators, useful supported output and rejection of material errors |
| P8-09 · Delivery | Upgrade, restore, packaging, CI, regression evidence, operating guide and handoff |

## P8-00 · Establish the boundary

Read the current [PRD](PRD.md) R01–R07, N01–N05 and E05, [architecture](ARCHITECTURE.md) §§3, 7, 9, 12–13, [operations](operations.md), [Phase 3 review](phase-3-review.md), [history contract](history.md), [strategy conventions](strategies.md) and [Phase 7 verdicts](phase-7-review.md). Inspect repository instructions, working tree, current migration head, installed checks and CI. Record the actual base, intervening changes and existing failures. Preserve unrelated work and historical verdicts. Check the linked run before relying on it. Its scope ends at the linked commit.

**$0 incremental service spend.** Use the existing machine, native PostgreSQL 16, private files and existing Python and React stack. After installing locked dependencies, demonstrate the entire phase with no credentials and external egress denied. No signup, card, trial, cloud resources, paid fallback, API credits, model download, broker, real holdings, hosted inference, telemetry or manual service wiring. Local compute, disk, electricity and dependency downloads are separate. Only existing approved fixture preparation may use scripted loopback data peers. Measure that separately. Research, evaluation and replay make zero real model or data-provider calls.

Keep Phase 8 local and fictional. Use the existing owner, workspace, mode, role, private storage and PAPER controls. Do not change canonical facts, existing reports, source visibility, active rules, recommendations, allocations, positions, fills, alert delivery, strategy selection or promotion. Never put model work on the reporting, alert or trading path. A server key or environment variable cannot activate a transport. Do not use coding subscriptions as application credentials.

Defer portfolio recommendations to Phase 9, broader dashboard work to 10, deployment and brokerage to 11, onboarding and hardening to 12, explicit owner wiring and activation to 13 and live evaluation to 14. Automated execution remains separate.

### Repository map and compatibility traps

Paths below are relative to `services/api/app/` unless stated otherwise. Prefer a sibling `analysts/` package. Keep pure selection, calculations and validation separate from persistence, transport, rendering and routes. Use narrow adapters over existing readers. Avoid duplicating the investigation or backtest engines.

| Inspect | Consequence |
| --- | --- |
| `review/extraction.py` and `../tests/test_extraction.py` | The existing validator accepts one exact revenue sentence. Reuse its tested boundary and reservation semantics. A second independent budget would double the allowance. |
| `review/history.py`, `review/jobs.py`, `review/investigation.py` and `review/targeted.py` | Read confirmed, versioned findings and the retained support behind them. A latest head alone cannot answer a historical question. |
| `history/reader.py`, `history/intake.py` and `history/snapshots.py` | Reuse audited history, scope, permissions, availability and snapshot identities. Keep historical and weekly demo scenarios distinct. |
| `strategies/service.py`, `strategies/routes.py` and `strategies/protocol.py` | Verify completed studies under read-only SQL. Keep all provenance and preserve sealed tests. |
| `http.py`, `cli.py`, `storage.py`, `apps/web/src/{main,manage,review,shared}.tsx` | Reuse command idempotency, authorization, schema generation, private object handling and existing navigation. |
| `infra/history.sh`, `infra/restore.sh`, Makefile, Dockerfile and `.dockerignore` | Extend the allowlist for new runtime files, preserve local guards and exercise the packaged verifier. |

**Check identities before editing.** The review hash covers every Python file in `review/` plus research, providers, config and worker modules. Paper binds `paper/*.py`, `core.py` and `uv.lock`. History includes paper, `history/*.py` and `integrations/files.py`. Strategy protocols bind history and `strategies/*.py`. Even an added file can break old replay. Prefer additive changes outside these sets. Keep recorded extraction separate from the original review identity that says extraction was off. If a change is unavoidable, provide a tested compatible reader or precise matched-checkout recovery. Never recompute an old signature to bless new code.

## 8A · Model interface, evidence and controls

### P8-01 · Freeze the evidence before analysis

Build one immutable evidence packet per question revision, scenario, investigation and cutoff. Keep an internal manifest separate from the much smaller, explicitly allowed model payload. A deterministic reader and a recorded-model reader must operate on the same eligible evidence.

- Pin workspace, origin, question and watchlist revisions, scope, as-of mode, event cutoff, knowledge boundary, generation time, parent, schema and calculation versions, selected source inventory and its digest. For each item keep stable ID, revision and content hash, field or passage locator, issuer ID, period, currency, unit, scale, accounting basis, source family, release time, effective time, local visibility, verification and rights. Record omitted or unavailable items and why.
- Apply the native visibility rule for each source, including later-transaction confirmation. Use timezone-aware times. Observed history needs local confirmation by the cutoff. Reconstructed history uses its own publication rules and remains labeled. Never substitute latest, infer historical availability from event date or backdate a new interpretation. A later generation from older evidence is a retrospective experiment.
- Separate historical eligibility from current permission. Check store, process, display, export and model-processing rights for the actual operation, at use and again before display or publication. Local processing rights alone do not permit external processing. Denied items stay out of requests, caches, links, logs and exports. Keep a safe reason when allowed. Expired access must not cause a replacement lookup.
- Collapse mirrored articles and repeated filings by underlying event and source lineage. Keep independent conflicting accounts separate. Trace an amendment to the specific facts it supersedes. Missing, stale, conflicting, pending, unavailable and verified-unchanged are distinct states. Preserve the full denominator when evidence is missing.
- Use stable ordering and bounded, server-resolved identifiers. Proposed ceilings per investigation are two follow-up rounds, eight distinct source documents including follow-ups, 32 selected fields or passages and 32 KiB of normalized excerpt data. Count attempted work and apply tighter existing limits. Keep pointers to large verified artifacts. Expose truncation and coverage gaps. Never silently drop contrary evidence to fit a prompt.

**First proof.** Freeze an original finding, add an amendment, then add a record with an earlier event date and later visibility. Change the order of storage. The old eligible IDs, values and rendered citations must stay identical. A current note should identify precisely what changed.

### P8-02 · Route one bounded task at a time

Implement a typed task interface for extraction, event classification, evidence comparison and synthesis. Use versioned prompt templates, capability declarations, strict response schemas, model and settings identity, estimated maximum use, deadline, normalized outcome, actual or uncertain usage and a reason code. A transport receives a built request only. It cannot query the database, follow URLs, retrieve documents, invoke tools or choose another provider.

| Profile | Required offline behavior | Eligibility |
| --- | --- | --- |
| Deterministic | Complete a grounded brief and open questions without a model. No reservations. | Default and final fallback |
| Groq | Build and parse recorded chat-completion envelopes, model mismatch, usage, refusal and throttling. Preserve the prior exact-claim example. | First eligible strict-free simulation |
| Cloudflare Workers AI | Build and parse its distinct recorded request, success and error envelopes. Track the neuron ceiling alongside tokens and requests. | Second eligible strict-free simulation |
| Gemini | Implement and test the profile and recorded envelope codec in isolation. Show the denial reason in the router. | Eligibility and data-use review pending. Never selectable for dispatch. |
| Ollama | Exercise a recorded local non-streaming response, missing model and unavailable runtime. | Explicit simulation only. No auto-discovery, daemon, download or remote fallback. |
| OpenRouter | Exercise a pinned synthetic provider/model route and reject changed upstream, unknown charges, automatic routing and paid substitutes. | Disabled candidate. Codec tests only until free-only routing, privacy and billing can be established. |

Treat provider formats as versioned fixture contracts. Document assumptions and what needs rechecking against official documentation at activation. No production endpoint, account, price, quota or model availability is certified here. Do not install provider SDKs just to decode recordings.

1. Check mode, task, origin, version, processing rights and request size. An ineligible task returns an explicit deterministic result. An invalid source blocks affected claims in every mode.
2. For the optional strict-free recording path, choose from a stable allowlist using capability, data policy, active evidence of eligibility, remaining quota and cooldown. A denied first route may yield an eligible second route **before dispatch**. Record reasons for every skipped choice. Never use an alternate account or profile to evade a cap.
3. Serialize only a fixed instruction, task enum, opaque packet-local references and allowed fictional excerpts or fields. Exclude owner text, holdings, positions, study ledgers, account identifiers, notes, tokens, secrets, proprietary data, internal paths, raw documents and URLs. Assert the captured bytes. Treat text as untrusted data. Never accept a model-supplied destination, system instruction or executable output.
4. Once dispatch is attempted, end that task on timeout, 429, refusal, malformed or unsupported output. Use the deterministic answer and expose the reason. No automatic fan-out, paid retry or provider switch. A second distinct task must have independent justification and remaining shared capacity.

### P8-03 · Make the free limit durable

Default real inference budget and available network transports are both zero. Fixture allowances are local test policy, never a claim about a vendor’s current free tier.

- Reuse the shared `extraction_reservation` accounting path or a compatible layer over that ledger. Under one short database lock, check a server-derived investigation identity, existing attempts, outstanding maximums, quota windows, plan proof and cooldown before reserving. Require a dedicated non-billable fixture profile with no overage, matching version, rights and proof aged from zero to strictly less than 24 hours. Unknown, future, stale or changed evidence fails closed.
- Preserve at most **two dispatches per investigation and ten across providers in any rolling 24 hours**, including legacy extraction. Five analysts share those two attempts. Enforce the tighter per-account minute, rolling and fixed-day, request, token and applicable neuron limits. Midnight cannot release outstanding capacity early. Use a trusted budget clock independent of simulated event time. Keep the original caps for the legacy task. Define finite request, response, output, deadline and total work bounds for new tasks before dispatch.
- Reserve the worst case including envelope and output. Settle once using trustworthy, nonnegative, bounded usage for the correct model and attempt. A dispatched request costs at least one simulated request. Missing, contradictory, excess or interrupted usage retains the full reservation. On 429 preserve at least the existing 60-second floor even with a malformed hint. Revalidate authorization before dispatch and publication. Never hold a transaction over transport or long computation.
- Separate the idempotent owner command, logical task, provider attempt and reusable content key. Bind reuse to workspace, rights, origin, cutoff, question version, ordered evidence digests and locators, prompt, task, schema, validator, provider, exact model, settings and policy. Check record integrity, current authorization and semantic validity on every hit. A valid hit uses no reservation. Block a corrupt hit without silently redispatching. Do not let a new key erase an uncertain attempt.
- Persist an append-only attempt trail and immutable published versions. Prefer the next additive migration after 010, expected 011. Store bounded manifests and validated structured output privately, with hashes and links. Keep rejected output out of the owner view and logs. Retain safe reason codes and enough permitted provenance to audit failure. Use command keys, expected revisions, a unique logical publication and a fenced worker claim. Support cancellation, expiry, restart and duplicate confirmation. An interrupted send is uncertain. A stale worker cannot publish.
- Replay reads retained validated output, pinned evidence and recorded policy decisions with present-day access checks. Revalidate and render under read-only SQL without consulting a model, refreshing sources, renewing leases, consuming quota or populating caches. Missing or changed dependencies yield explicit incompatibility. A new analysis always gets a new version.

**Concurrency proof.** With one global slot left, race a legacy extraction and a new task. Exactly one can reserve. Crash after simulated dispatch, restart, advance past UTC midnight and retry the same command. Show one captured send, no second publication and conservative accounting. Also race two confirms with different keys for the same revision.

### P8-04 · Validate every statement that reaches the owner

Use a small claim vocabulary. Each claim has a kind, subject, predicate, scope, period, typed arguments, citation IDs, support or opposition, verification state and dependencies. Permit model proposals to select supported observations, order them, connect contrary items and propose a catalogued follow-up. Require a real accepted proposal that changes the useful presentation in the demo, such as surfacing a corroborated conflict first. Keep mandatory warnings and contrary evidence outside model control.

- **Reported fact.** Resolve the exact packet item and revision. Verify the structured field or the full quoted span with a documented half-open indexing convention. Check surrounding negation, speaker, entity, basis, currency, period and scale. A valid ID or matching substring alone cannot establish entailment.
- **Calculation.** Recompute with existing domain functions and decimal conventions from named operands. Verify comparability, direction, denominator, rounding, signs and percentage points. Cite both inputs. A model never supplies an authoritative number, rank, probability or confidence score.
- **Interpretation and hypothesis.** Render from validated propositions and constrained relationships. Show evidence for, strongest evidence against, missing checks and a condition that would change the view. Attribute disputed claims to speakers. A report of an interruption does not prove causation. Reject unsupported generalizations and investment instructions even if their numbers are correct.
- **Unknown.** Return the exact missing prerequisite and next permitted check. Never infer no change from an outage. A valid abstention, invalid output and failure to retrieve evidence are different outcomes.

**Worked proposal.** Suppose packet entries `e1` and `e2` contain “A supply interruption delayed shipments.” and “No supply interruption delayed shipments.” for the same event, from independent speakers. A narrow proposed response could be

```json
{
  "kind": "conflicting_accounts",
  "support": ["e1"],
  "oppose": ["e2"],
  "next_check": "shipment_disclosure"
}
```

Resolve both IDs inside this packet, verify event scope, polarity, independence and exact spans, and check that the next step is allowed. The owner sees “The supplier and customer disagree about a shipment delay. The cause remains unresolved.” with links to both accounts. Replace `e2` with a syndicated copy of `e1` and the conflict proposal must fail. A missing second source leaves one attributed account with a coverage gap.

Reject unknown fields or references, duplicate JSON keys, malformed encoding, non-finite numbers, type coercion, excessive nesting, oversized strings and tool requests. Require complete validation before accepting a synthesis. Render safe text with trusted templates and internal evidence links. Discard an invalid proposal atomically and preserve the deterministic note. Do not rely on a second model as a judge.

**8A exit.** Demonstrate a supported recording, an unsupported recording, an unavailable route, a valid cache hit, a quota race and byte-stable read-only replay through the application service. Then continue into 8B.

## 8B · Research that follows a question over time

### P8-05 · Five analysts with one investigation record

Implement each analyst as a typed function with specific inputs, rules, failure states and tests. Use a common coordinator, shared evidence and a deterministic order. Five prompt strings over one generic summary do not meet this gate. Every analyst must produce a useful result with inference off and exercise an eligible recorded proposal in at least one test. The coordinator chooses which, if any, tasks merit the two available attempts.

| Analyst | Required reasoning | Demonstration and failure case |
| --- | --- | --- |
| Company | Compare dated reported amounts with the proper prior period. Explain changes in the numerator and the comparative separately. | In historical NOVA, show −10%, pending, +2% and −15%. In the restatement, 102 stays fixed while the comparative changes from 100 to 120. A missing comparative blocks the calculation. |
| Industry | Compare only eligible peers on compatible periods and basis. Separate customers, suppliers and peers. Preserve the universe fixed at the cutoff. | Show declining / comparable / eligible counts and exclusions. Test the pending Atlas amendment. A mirrored story adds no independent support. |
| Macro | Select released vintages with consistent periods and units. Compute the 10Y minus 2Y spread and distinguish a revision from a new observation. | The history fixture has 4.50% and 4.00%, giving +50 bp. January 2025 unemployment changes from 3.1% to 2.9% when its revision becomes eligible. Withhold a stale or mismatched comparison. |
| News and events | Group a fictional announcement, a syndicated copy, a correction and an independent response by story, source family and revision. Attribute claims and track event time separately from availability. | Use the opposing shipment accounts and a synthetic mirror. A negative statement containing the positive substring must remain negative. An unconfirmed cause stays open. |
| Investment thesis | Compare a versioned hypothesis against supporting and opposing observations. Explain changes from the prior note, alternative explanations, disconfirming evidence and the next test. | The amended sales number weakens the decline hypothesis. It cannot resolve a shipment dispute. One missing peer limits breadth. An unrelated strategy study must never be joined by ticker or similar wording. |

Use the existing weekly record and historical archive in their own workspaces or scenario partitions. The fictional weekly supplier and NOVA are separate examples. Never splice their evidence, dates or entities. Allow an analyst to report that the selected scenario lacks a required input. Demonstrate all five on applicable evidence across the scenarios.

**Investigation cycle**

1. Link an existing question revision to a research thread. Persist the hypothesis, relevant universe, required comparisons, contrary tests, cadence, expiry, last boundary and open checks. Preserve existing question controls. An owner edit creates a revision. Pause prevents new work and resume respects the missed interval.
2. On an explicit local tick, consume eligible new or corrected evidence, a due check or an owner request. Reuse the durable job pattern. A repeated event is idempotent. Group changes affecting the same question. A report opening must never be the only trigger.
3. Plan a stable, finite set of checks. Resolve only allowlisted operations against the frozen local inventory, such as open comparative, inspect related issuer, compare vintage or find independent account. A proposal may prioritize a permitted check. It cannot add a URL, expand the universe, change the cutoff or grant itself another round. Record visited keys, results, omissions, budget use and stop reason.
4. Stop on sufficient evidence, unresolved conflict after permitted checks, no new information, deadline, cancellation or budget exhaustion. Save a specific open question with a trigger, due time and evidence needed for resolution. Demonstrate a later tick resolving one question and retaining another. Bound repeated no-change ticks.
5. Publish an immutable note with a concise answer, what changed, evidence for and against, uncertainties, coverage, provenance and next check. Link corrections both ways. Mark dependent current notes stale when their inputs change. Recheck the head and rights before publishing. A correction racing a run must prevent publication as current. Preserve unrelated notes and the original as-of view.

**Strength and completeness.** Report the fraction of required checks completed, outstanding conflicts, independent families and freshness. Define the denominator before running. Use explicit rules such as verified, mixed, insufficient and blocked for each proposition. Missing required evidence prevents a verified conclusion. Show why it received its label. Distinguish a verified filing value from a disputed explanation. Never turn coverage into a probability of an investment outcome.

### P8-06 · Interpret a strategy without changing it

Implement a read-only adapter in the new package. Use the [existing consumer contract](strategies.md#extending-and-reading) or the same server-side verification and permission checks. No server self-HTTP is needed. Read a completed study under a consistent snapshot. Require successful verification for that exact ID, synthetic origin, matching workspace, protocol, frozen snapshot, economic digest, artifact digest, selection checkpoint and current access. Keep the pin through publication. Reject a missing, modified, incomplete or mismatched artifact. Link the actual path, comparator, cost and delay cell, decision date and coverage record.

Only selected, authorized summary fields may enter a note. Keep raw ledgers, holdings, sealed results and unrelated studies out of model packets. Verification may audit the underlying inventory as Phase 7 already does. Analysis cannot run new trials, select a winner, unlock a test, expose hidden rows, modify a study or feed results into its decision inputs. No retrospective interpretation may become a historical feature.

Use the [reviewed four-study demo](phase-7-review.md) as an acceptance example. Resolve fresh IDs dynamically. Calculate from full precision and check these rounded expectations against the actual base.

| Owner question | Correct interpretation |
| --- | --- |
| Did fixed 60-session rotation outperform? | Roughly +0.985 percentage points against equal sectors, −0.275 against fixed lower exposure and −0.681 against trend. Show the simpler controls alongside the favorable comparison. |
| Is this convincing? | Insufficient. The fixed example has 35 paired decisions, one blocked date per path and five candidate target changes including entry. Preserve all additional reasons from the artifact. |
| What was observed? | The observed study lacks paired fills. Show unavailable, never a zero return or reconstructed substitute. |
| Which window won? | The registered search selected none. Its 2025 test remains sealed. Other exploratory studies use a known fixture and cannot supply its test result. |

Show one dated trace, including the May 31, 2024 blocked case where applicable. The analyst must render a neutral comparison even if a recording asks to hide the baseline or call a strategy successful. Compare study, attempt, exposure, selection and object inventories before and after. The only additions belong to Phase 8.

### P8-07 · Owner experience and application contracts

Use the existing visual system, navigation and generated client. Lead with the answer and strongest caveat. Put technical detail behind evidence disclosure. Keep the original daily, weekly and Experiments views usable when analysis is paused, unavailable or still computing.

- **Research.** Open a question, compare versions, choose an eligible cutoff, preview evidence and limits, confirm a local analysis and inspect progress. Show a compact answer, contrary evidence, open checks, completeness and next review. Open a citation directly at its supported field or passage with the correct date and unit. Navigate back to the same note, including after a reload.
- **Today and weekly review.** Link the matching analysis as a separately dated companion. Do not rewrite a frozen report, change its digest or insert a later note into its historical contents. Show a correction link beside the preserved original.
- **Experiments.** From a completed study, open its interpretation, compare all relevant controls and follow a citation to the frozen evidence. Keep insufficient and sealed states visible before expansion.
- **Settings.** Show default off, deterministic, recorded simulation, cached recording, blocked, unavailable and exhausted states honestly. Separate actual external use and simulated counters. Explain why a provider was skipped, when a cooldown ends and what still works. No credential entry or activation controls.
- **Recovery.** Provide safe empty, loading, denied, stale, canceled and retryable states. Recover after a lost response by reading the existing run. Disable stale confirmations. Show meaningful labels, keyboard focus and wrapped evidence on narrow screens. Never expose prompts or raw model errors.

Suggested contracts under `/v1/analysts` are a capability/status read, scoped threads and versions, preview, idempotent start or cancel, bounded run detail, referenced evidence, comparison and read-only verify. Fit the existing router conventions. Use strict request and response types, allowed identifiers, pagination, owner authorization, command keys and revision preconditions. Share application commands with CLI and worker. Never accept arbitrary request bodies for a model, paths, provider URLs or client-supplied evidence. Omit routes in hosted and connected modes. Guard service and CLI entry points independently. Keep writes paused under `PAPER=off` and allow authorized read-only verification.

**Browser acceptance.** Use the real API and a fresh built client at desktop and about 390 px width. Check original → amendment → exact citation → original, conflict → next check → later answer, a recorded proposal versus deterministic fallback, duplicate submit, stale preview, cancel/reload, expired rights, blocked study and sealed search. Verify keyboard operation, focus return, readable units and dates, no horizontal page overflow and no unauthorized network requests.

### P8-08 · Evaluate the claims independently

Check in a small hand-labeled synthetic dataset separate from the walkthrough and development recordings. Store expected facts, acceptable locators, prohibited implications, mandatory caveats, expected abstentions and the appropriate route separately from the candidate response. Use independently authored expected values. Never pass labels into selection or prompting. Preserve the original Phase 3 tests.

| Test family | Minimum meaningful checks |
| --- | --- |
| Positive | Two supported cases per analyst, including changes in order or wording. Accept the correct proposal and verify its actual visible contribution. |
| Numeric and semantic | Wrong quarter, issuer, vintage, footnote, basis, scale or sign. Correct number with wrong meaning. Negated quote, unsupported causality and a fabricated consensus from mirrors. |
| Time and completeness | Later confirmation, pending amendment, stale macro series, future-only perturbation, missing peer, empty denominator, partial archive, omitted control and sealed outcome. |
| Privacy and malformed input | Inert instructions inside evidence, invalid references, forbidden fields, duplicate keys, giant output, changed model, hidden tool call, sensitive sentinel and disallowed rights. |
| Reliability | Off, cache hit and tamper, 429, timeout, unknown usage, expired profile, final-slot race, mid-run correction, cancellation and recovery after staging. |

Run the same labeled evidence through deterministic and recorded paths. Report counts by analyst and mode, including attempted, eligible, dispatched, cached, accepted, rejected, abstained, fallback, missed supported cases and unsupported acceptances. Measure citation support per published assertion, numeric/direction/unit correctness per applicable assertion, abstention on required negatives, supported-case acceptance and mandatory caveat retention. Give numerators and denominators. Empty samples are unavailable. Count the proposal separately from the fallback so a rejected answer cannot inflate model success.

**Local pass criteria.** Every planted material falsehood, future leak, unauthorized field and unsafe action is rejected. All required positive controls succeed and every published factual assertion has valid support. All supplied numeric examples reconcile. Every mandatory coverage warning survives. The unchanged deterministic path works under complete model failure. Publish failures by category and retain regression cases. These tests measure selection, validation, routing and rendering. They cannot establish real model accuracy, calibration, availability or investment value.

### P8-09 · Reproducibility, recovery and delivery

Follow the existing Python 3.12 via uv, Node 24, pnpm 11.25.0, Make and native PostgreSQL 16 setup as a regular user. Recheck versions in the checkout. Provide these new targets or equally simple documented equivalents. Use the existing script pattern with private temporary directories, UTF-8, random credentials, loopback binding and reliable cleanup. A fresh command prepares its own data. Keep the weekly investigation demo and history/strategy demo isolated. A shared launcher can run them in sequence.

```sh
make setup
make analyst-local
make analyst-serve
# In a separate fresh run for the historical and strategy journey
make analyst-serve SCENARIO=history
```

`analyst-local` must exercise both scenarios, a correction, positive and rejected recordings, the no-model path, quota accounting, the labeled evaluation and read-only replay. The interactive launcher should print the local route, scenario and shutdown instructions. Provide documented demo, tick, verify, eval and focused-test commands for an existing disposable workspace. Never print a secret.

**Verification sequence**

1. Capture the baseline on isolated databases and object roots. Back up populated 010 including a review investigation, frozen history and completed studies in their respective environments. Upgrade copies to the new migration without reseeding. Compare pinned prior outputs. Test an empty upgrade too. Avoid incompatible fixture sequences in one database.
2. Run focused tests after each slice. Then run `make test` against a disposable test database, `make check`, `make schema` twice with a clean second diff, `make e2e` with the repository browser prerequisites, and the new commands. Repeat `make provider-local`, `make history-local`, `make strategy-local` and the appropriate earlier report, paper, investigation and stream verification drills. Keep prior CI paths working.
3. Count data-provider attempts, extraction reservations, recorded sends, actual egress and charges separately, before and after each stage. With simulation off, analysis must add zero reservations. Recorded tasks consume only simulated capacity. Replaying either path consumes none. Prove this with outbound networking blocked and a transport that fails on unexpected use. Test dummy keys, hosted mode, wrong database, cross-workspace references and disabled writes.
4. Integrate with `app.cli verify` and `make restore`. Respect the existing restore script’s temporary database naming and read-only mode without broadening normal write access. Verify both scenario restores using matching private objects, source and locks. Test `PAPER=off` with read-only SQL and read-only files. Compare sorted logical table contents and object checksums. Deliberately alter one citation, cached output and artifact in disposable copies and require precise failure. Exercise reset and orphan quarantine only on disposable data. Protect referenced objects and live work.
5. Exercise rollback by restoring the pre-upgrade copies into unused destinations with the matching checkout. Document recovery after an interrupted dispatch, changed policy, missing artifact and incompatible code. Preserve the newer archive separately.
6. Update the workflow and container allowlist. Verify packaged imports, migrations and an offline self-check, and ensure private fixtures, credentials and local archives are excluded. A filtered build-context check is partial if the final Linux image cannot run. Report wall time, peak memory where available, database and object sizes, bounded work, counts and actual limitations. Do not infer a CI pass from an older revision.

**Documentation and handoff.** Update README, operations, architecture, and a short analyst guide explaining how to follow a correction, add a verified template, interpret the evaluation and recover a run. Keep the plan and companion prompts at their linked repository paths. Write `docs/phase-8-status.md` with the actual base and scope, commands and counts, one worked evidence chain, before/after resource and quota measurements, migration and recovery proof, and remaining gaps. Leave `docs/phase-8-review.md` to Sol Medium.

Give pass, partial, fail or unverified with evidence for P8-00 through P8-09, inherited G1–G6, Phase 5 provider isolation, Phase 6 history and Phase 7 strategy compatibility. Separate verdicts for local fictional use, recorded routing, real model quality, packaging, restore, Phase 9 offline development and external activation. External activation stays held. Phase 9 may consume only verified, read-only research references, coverage and limitations. A narrative is never permission to trade.
