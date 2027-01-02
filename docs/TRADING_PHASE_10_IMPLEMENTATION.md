# Phase 10 · A daily research dashboard for one owner

[Trading Research at Phase 9 review](https://github.com/jasonkli21/trading-platform/commit/17f3dc7fcf0bb851cdc44c05ab55a1a931e8fdf9) · [UX design and journeys](TRADING_PHASE_10_UX_DESIGN.md) · [Astra High](../prompts/TRADING_PHASE_10_IMPLEMENTATION_PROMPT.md) · [Sol High](../prompts/TRADING_PHASE_10_REVIEW_PROMPT.md)

## Mission

Make the existing research, strategy and paper workflows feel like one product. Opening Today should answer **What changed? Can I trust it? Does anything need my attention?** The owner should be able to follow the answer into a source, challenge the conclusion, compare acting with leaving the portfolio alone, record a fictional response and understand what happened later. An accurate explanation of why nothing is due is a successful daily outcome.

Implement the entire phase in one Astra High session. Sol High then independently evaluates, repairs and retests it. Both sessions use the [UX design](TRADING_PHASE_10_UX_DESIGN.md) as the screen and interaction specification. This plan owns technical boundaries, sequencing, examples and release evidence. The repository’s current contracts control data meaning and safety. Report any material mismatch and solve it within scope.

### What ships

| Gate | Required product result | Proof |
|---|---|---|
| P10-00 | Current baseline, costs, clocks and replay protected | Route inventory, retained populated 012 workspaces and unchanged-input checks |
| P10-01 | One responsive shell, exact links, navigation and shared states | Desktop and phone round trips through all 13 areas, legacy links and mode restrictions |
| P10-02 | Daily triage, reports, alerts and health | Correct priority, honest quiet and degraded days, preserved report and alert lineage |
| P10-03 | Watchlist, Discover, Research and thesis history | Prospective addition, amendment, disagreement, prior evidence and working controls |
| P10-04 | Markets, charts and comparisons | Interactive, traceable plots with equivalent tables, coverage and invalid-state evidence |
| P10-05 | Portfolio, Decisions and paper trading | Edited comparison, explicit response, receipt, correction, expiry and matched outcome |
| P10-06 | Strategies and Experiments | Understand, fork, test, compare, reject and replay with controls and limitations |
| P10-07 | Conversational research using local evidence | Typed questions, scoped follow-ups, citations, ambiguity and abstention |
| P10-08 | Phone, Home Screen, accessibility, resilience and speed | Production-build inspection, interaction measurements, cache and network checks |
| P10-09 | Reproducible journeys, compatibility and operational handoff | Tests, visual evidence, restore, build packaging and per-gate verdicts |

All gates matter. Deliver a working primary journey early, refine it visually, then complete the other journeys with the same components. Do not stop after the shell. Keep the dashboard usable with inference off, no external account and no real portfolio. Avoid fake data in production components, disconnected prototypes, decorative charts, placeholder routes and duplicate journals.

## P10-00 · Protect the foundation

Read applicable instructions, inspect branch, head, staged, unstaged and untracked work and compare with `17f3dc7fcf0bb851cdc44c05ab55a1a931e8fdf9`. Preserve owner edits and supplied handoffs. Check [PRD](PRD.md) sections 1–5 and 7–8, [architecture](ARCHITECTURE.md) sections 3, 5 and 11–15, [operations](operations.md), [Phase 9 status](phase-9-status.md), [independent review](phase-9-review.md), [recommendations](recommendations.md), [analysts](analysts.md), [history](history.md), [strategies](strategies.md), relevant earlier reviews, README, Makefile, CI and packaging. Confirm paths at the working head.

**Starting evidence.** Phase 9 passed for restricted offline development. Its reviewer recorded 343 Python tests and 40 browser cases across 1360 × 960 and touch-emulated 390 × 844. Counts are historical context. Assistive technology, physical iPhone behavior, broad holdings and evidence mappings, multiple matched decisions, final Linux image and remote CI are not established by that report. The Phase 9 review supersedes earlier implementation notes where the repaired behavior differs. Verify against source.

### Operating boundary

- Use existing hardware, Python 3.12 with uv, Node 24, pnpm 11.25.0, Make, native PostgreSQL 16 and private local objects. After dependency and browser setup, exercise every required path on loopback with outbound traffic denied. No required credentials, signups, payment method, trials, cloud provisioning, downloaded models or owner setup decisions. **$0 incremental service spend.** Existing subscriptions and local resources are separate.
- Free-first also means no automatic paid fallback. Keep optional provider adapters, quota, entitlement and spend controls intact and off. Ask must work deterministically. No new model sends, reservations, provider calls, telemetry, hosted fonts, chart services, external notifications, brokerage traffic, push registration or cloud writes. Preserve explicit inherited synthetic commands. Count fixture setup separately from the new UI and from intentional local actions.
- Preserve the single-owner boundary, loopback host/client checks, role checks, mode isolation, authorized connected M1 behavior, local-only mounts, health and pause semantics. No remote access, connected dashboard expansion, real-data import for the new surfaces, broker action, order preparation/export, live recommendations or automated execution. A simulated paper response is the furthest decision action allowed.
- Phase 11 owns wider delivery, broker and deployment preparation. Phase 12 owns comprehensive hardening, activation setup and readiness diagnostics. Phase 13 requires explicit owner wiring and authorization. Phase 14 evaluates real-world results. Automated trading is a separate decision. Navigation and help must not imply those features are active.
- Keep existing commands and functionality usable. No commit, push, PR, deployment, external message or owner workspace reset. Preserve private material under excluded paths. Never include credentials, raw licensed data, private reasons, database archives, object stores, traces or unredacted screenshots in deliverable diffs.

### Baseline before changing behavior

1. Run the built app against fresh disposable fixtures. Save private before captures of Today, a source, Decisions and a study at both existing sizes. Record first visible content, click paths, scroll problems, current bundle sizes, requests, duplicate fetches and a slow/error case. Review visually. Make a short map of old control → new destination → retained test. Include links embedded in reports and command output.
2. Keep separate matched copies of a populated Phase 9 Practice workspace with an explanation and note, an outcomes or correction history, frozen historical studies, and a brief with scripted alert history. Record source and lock identities, head, relevant row/object inventories and read-only verifier outcomes. Keep fixture writers stopped for comparisons. Never mix these databases to populate a screenshot.
3. Inspect signatures before editing. Paper, review, history, strategy and analyst artifacts bind source and dependencies. Even adding a file to a hashed package may invalidate older work. Phase 9 hashes `recommendations/{inputs,analytics,service,outcomes}.py` and has an original 012 compatibility reader. Prefer unchanged engines, both lockfiles and sole migration head 012. Do not re-sign or bypass previous records. New views should need no migration. If a change proves essential, document necessity, compatibility and tested matched rollback before claiming success.

### Repository map and seams

| Inspect | Current behavior to account for | Implementation direction |
|---|---|---|
| `apps/web/src/main.tsx`, `shared.tsx`, `style.css` | Six hashes, 30-second Today refresh, shared context, stacked dialogs, generic error and date helpers | Split route resolution, shell, page composition, typed resource state and accessible primitives. Keep a single root. |
| `manage.tsx`, `review.tsx`, `analysts.tsx` | List then question writes, weekly issue, screen choices, notes and study citations | Compose by task and exact ID. Retain command bindings, revisions, cancellations and verified source access. |
| `stream.tsx` | Foreground polling, cursor and run, receive claim, visibility resets, acknowledge, pagination and preferences | Keep one alert lifecycle owner across routes. Separate foreground receipt from page rendering. |
| `paper.tsx`, `recommendations.tsx`, `trials.tsx` | Paper desk, legacy cards, explanation ID list, local form state, preview token, receipt reload | Separate selected record from current opportunity. Centralize safe drafts. Keep a single confirmation path for each surfaced recommendation. |
| `history.tsx`, `strategies.tsx` | Dated query, evidence pages, frozen records, study and ledger plots | Extract shared inspection controls and align selection with accessible data. Keep independent workspaces. |
| `apps/web/src/schema.ts`, `services/api/app/http.py`, `auth.py` and feature routes | Generated wire types, owner and workspace guard, same-origin commands, no-store, static build | Extend existing contracts additively only when needed. Rebuild generated types. Preserve response filtering and current rights checks. |
| `apps/web/playwright.config.ts`, `apps/web/e2e/`, `infra/history.sh`, `infra/recommendations.sh` | Browser suite resets a disposable workspace. Launchers use separate private clusters and scenarios. | Preserve existing journeys while changing presentation. Reuse fixtures for repeatable owner walkthroughs. |

## P10-01 · The shell and data model

### Navigation and state

- Implement the UX route table with one typed route registry for labels, groups, capability checks, link builders and parsers. Keep `/#today`, `/#research`, `/#decisions`, `/#portfolio`, `/#experiments`, `/#settings`, `/?explanation=<id>#decisions`, the Portfolio variant, and `/?note=<id>#research` or `#experiments` working. Keep hash navigation compatible with the static mount. Integrate Back, Forward, reload, same-hash record changes, cold entry and in-page focus. Listen for the actual history events your router uses. Changing search parameters alone need not trigger a hash change.
- Validate identifier shapes, bounds, mutually exclusive parameters, route compatibility, scope and revision on the server as appropriate. Do not coerce an invalid, missing, foreign or inaccessible ID to the first result. A bare collection can select a sensible current record. An explicit ID always resolves exactly or gets a safe unavailable state. Guard against integer precision loss. Preserve the existing numeric link contract for supported IDs.
- Legacy bare links are relative to the active local database. Numeric IDs can repeat across fresh launchers on the same origin. For newly generated detail links use an existing nonsecret workspace/record binding or a safe opaque identity check where ambiguity exists. Retain legacy URLs with clear workspace labeling and fresh reads. Never treat a link as authority. Reopening a changed workspace must invalidate client state even if IDs collide.
- URLs contain only approved route keys and opaque record locators. Keep private notes, prompt text, scenario values, tokens, holdings, raw identifiers for personal accounts and free-text search out of URLs, history state, logs and persistent storage. Keep sensitive drafts in memory scoped to the active record. Standard links must still support opening in a new tab.
- Split shared, route and transient state. Use one navigation landmark, skip link, one main heading, descriptive title, focus restoration, semantic tables, inline validation, status announcements and reusable source/coverage/empty/error components. Give each widget a loading, populated, stale, empty, partial, unavailable and retry treatment where meaningful. Avoid loading spinners for disabled modules.

### Read contracts and orchestration

Use React 19, Vite, TypeScript, the generated client types, local fonts and lucide-react. Prefer existing components and small typed modules by feature. Avoid adding a global framework, state store or charting package without a demonstrated need. Keep financial calculations and access checks in the existing domain owners. Use runtime validation where legacy payloads expose open dictionaries. Avoid unsafe casts, generic JSON rendering as the primary interface and a parallel API model.

| Concern | Implementation contract |
|---|---|
| Initial render | One shell bootstrap and bounded summary reads for enabled areas. Load selected details on demand. No eager per-ID replay, provider checks on every page, or loading whole ledgers to count items. |
| Identity | Key reads by active workspace/mode, subject, exact revision, effective date, knowledge boundary, view mode, range and relevant version. Label each source clock. Never join by ticker or nearest time alone. |
| Concurrency | Coalesce identical in-flight reads. Abort or ignore superseded work using a generation key. Protect against older success after newer failure and the reverse. Scope errors to the affected part. Avoid hidden polling and leftover listeners. |
| Refresh | Use existing Today, alert and decision freshness behavior as a minimum. Revalidate on foreground, focus, restored page and reconnect. Do not refresh a form out from under the owner. Revoke unsafe operations first. Surface ordinary updates without resetting focus or scroll. |
| Authorization | Clear protected data, drafts, charts and Ask history on lost access or changed identity. A network failure can leave still-permitted content visibly stale and read-only. A denied or withdrawn source must disappear, including its derivatives. |
| Writes | Reuse `X-Research`, `If-Match` and `Idempotency-Key` through existing commands. One semantic payload per key. Never replay writes automatically on mount, Back, revalidation or reconnect. Reconcile uncertain receipts. Keep explicit inherited foreground alert receipt behavior separate. |

**When existing reads are insufficient**, add narrow read-only projections in a sibling such as `services/api/app/dashboard/` mounted inside the existing local demo/test API guard. No new ledger, scheduler, cache of private content or copy of a trading engine. Use existing scoped readers, transaction and object checks. A capability response may distinguish unsupported, unavailable, empty and paused without exposing restricted records or relying on English exception text. Keep the connected path independent.

For example, a bounded summary can resolve the current explanation by opportunity and return permitted identity, timestamp, status, limitation and drill-through links. A chart read can return series identity, mode, unit, range, eligible/expected counts, points with exact decimal values or missing reasons, and authorized event references. Bind page cursors to the same selection and revision. Set explicit point and series limits, validate inputs and reject mixed versions. Recheck rights on detail access. Never expose raw provider bodies, SQL, filesystem paths, journal reasons or review tokens in summaries. Add generated schema, request and permission tests for each new contract.

## P10-02 · Today, Reports, Alerts and Settings

Use `/v1/today`, `coverage`, `reports` and exact issue reads, `review` and weekly records, `alerts`, `alerts/stream`, `stream/health`, preferences, incidents, delivery history and providers as authorized. The remaining paths in this plan are relative to `/v1/`.

- Build a tested selector for the UX triage rules. Key by underlying event or opportunity and exact revision. Distinguish coverage at publication from present health. An older edition stays unchanged. A correction links both ways. Never use the absence of monitored questions to hide a paper deadline, independent investigation or active incident.
- Keep decision readiness separate from analytics availability. A newest-ID list alone cannot establish currentness. Follow authoritative eligibility and published provenance. Paginate dated reports and alert histories without duplicate or skipped rows. Preserve weekly notes and the original inbox even when newer research exists.
- Retain one foreground alert coordinator with the original run, visibility, deduplication, freshness, retry, suppression and cursor behavior. Loading a chart or asking about an alert cannot itself claim receipt or acknowledge it. Test a hidden tab, second tab, route changes, a replacement, pause, recovery, expired item and older-page merge. No external channel.
- Make Settings a recovery destination. Link directly to affected source, last success, delay and next retry, or explain unknown. Separate offline quota examples from actual charges. Retain applicable privacy, delivery, preferences, stop and local simulation controls. Avoid dumping job IDs above the working page.

## P10-03 · Research and evidence

Use `watchlists`, `questions` and versioned timelines, `evidence/{id}`, `investigations`, `screens`, `review/records/{ref}` and the `analysts` routes. Reuse supported forms and editor validation. Protect the two-step list/question operation against partial success, changed payload retries and stale versions. In Discover preserve existing candidate decisions, reasons and deadline behavior. Confirm addition creates prospective coverage only.

Build a single question view that can render the dated claim history and distinct investigation evidence when supported. Bind companion notes by their actual references, never by similar subject names. Expose publication, confirmation, coverage, missing comparator and exact passage or field. Use existing investigation and analyst controls for deliberate local actions only. Preserve the five analyst tasks’ actual coverage, recorded simulation labeling, two attempts per investigation and shared limits. Do not imply that every task has a recorded interactive run. A revoked note must disappear from every derivative view. Keep attributable deterministic results when still authorized.

## P10-04 · Market data and chart implementation

Implement every chart family in the UX document using reusable primitives with a shared selection model for graphics, keyboard inspection and tables. Prefer responsive SVG with HTML controls, accessible text and local styles. Test the production Content Security Policy. Avoid a third-party chart iframe or an inaccessible canvas-only experience.

1. Trace `history`, `history/{ident}`, `HistoryView`, eligible revisions, snapshot readers, metrics and asset identity. The current view returns a selected decision with members and pages of evidence. An evidence page is not an ordered price series. Avoid one full request per point. If needed build a bounded series reader using the existing audited inventory and calculation logic once per coherent selection.
2. Define the chart’s information basis. A retrospective series using one selected cutoff must be labeled accordingly. A decision-time series requires eligibility at each represented decision. Keep observed, reconstructed, latest and frozen views distinct. Preserve effective listings, release and local confirmation, split and distribution handling, exchange calendar, early closes, expected gaps and coverage. Latest remains exploratory.
3. Source financial trends and valuation from eligible statements, compatible comparatives and existing metric formulas. Use distinct periods for a trend. A revision of the same period is an annotation or comparison. Never turn quarterly revisions into sequential growth. Validate selected points against exact retained sources. Do not convert an absent denominator to zero.
4. For heatmaps align one period, mode and denominator. Keep security identity through BEAM’s reuse by LENS and FUSE. Demonstrate CELL’s suspension and a missing return, plus a repaired history. Never splice minute and daily feeds. **CHIP** in historical studies is distinct from **CHIPS** in Practice.
5. Use `Analysis.window` and returned scenarios for risk and correlation. For studies and paper paths compare like-for-like marks and baselines using retained results and allowed dates. A chart’s hover text, accessible rows and citations must agree after range changes, resizing, revised data and failed reads. Never expose a sealed holdout in the client payload.

## P10-05 · Portfolio, Decisions and Paper trading

The most important interaction is a safe round trip from evidence to edited comparison to receipt. Implement this early. Use `paper`, `recommendations`, `recommendations/{ident}`, `compare`, `review`, `outcome` and `cohort` under the existing recommendation routes, plus the original proposal, run, portfolio, fills and reconciliation commands. Retain the legacy journal for independent cases without giving an obsolete explanation an alternate confirmation path.

### Draft and confirmation protocol

| State or event | Required behavior |
|---|---|
| Exact open | Verify active workspace, proposal, explanation, current status, eligible evidence and paper clock. Render the server result. A token in the initial GET does not authorize a one-tap response. |
| Edited | Store the exact draft in memory for this revision. Parse decimal input losslessly to integer basis points. Invalidate prior confirmation immediately even when edits look minor. Identify the previous displayed result. |
| Compare | Use the existing read-only POST with validated options. Only the latest matching request can apply. Explain rejected funding or constraints inline. No journal, clock or provider change. |
| Cross-screen | Portfolio and Decisions share safe scenario inputs for the same revision. Opening evidence and returning preserves context. On remount or changed authority revalidate, require a new preview as needed and never restore a reusable token from history. |
| Ready | In Decisions show exact applied choice and terms. Require fresh allowed, current, valid version, matching options, no error and valid token. Check the same authority fingerprint on refresh. A default GET token can differ from a legitimate custom preview token. |
| Confirming | Lock duplicate submissions synchronously. Send the applied options, optional private reason and preview token with the correct journal version and stable key. Keep server-side final revalidation decisive. Never optimistically append a receipt. |
| Unknown result | Check the authoritative journal first. A lost response or tab interruption must not lead to a second action. Reuse the identical retry key only for an exact payload when safe. A different payload requires a new valid preview and key. |
| Recorded | Show one authoritative receipt, response history and available outcome. Invalidate the queue and related summaries. Keep separate analysis and observation times. Confirmation creates no fill. |
| Stale, revoked or replaced | Immediately disable confirmation, discard authority and remove restricted material. Explain the reason and preserve permitted historical data. A replacement needs its own review. Check the exact deadline and final simulated tick independently of the displayed countdown. |

Preserve the current 10-second detail check and focus behavior or prove an equally protective alternative. Also handle visibility, browser page restoration, conflicting tabs, workspace replacement and out-of-order responses. A connectivity warning alone is insufficient if confirmation remains active. Do not issue automatic review commands to test freshness.

- Match `Options`. Direct resize accepts 0–2000 bp, sector shock −10000–10000 bp, rate shift −1000–1000 bp. A valid range does not guarantee an eligible plan. Keep policy, rule, deadline and journal statuses distinct. Do not turn hold or blocked into a generic actionable recommendation. Preserve the optional reason’s 500-character bound.
- Keep partial exposure labeled and withhold dependent values. If a missing constituent moves $500 to unknown, do not display an exact rank or missing sector baseline as zero. Where a scenario has a known loss but an unknown baseline, display its own value and withhold its difference. Never double-count overlap or fees. Use the worked cases in the design brief and the Phase 9 review.
- Use the existing publication scope for cohort denominators. Count opportunities separately from revisions. Deferrals may overlap terminal groups. Distinguish explicit skip from silent expiry, unobserved from censored and unmatched from matched. Preserve corrected statements and the exact reference window. Separate research accuracy, simulated paths and observed fictional activity. Preserve `pi/1` as the two-sample read-only illustration only.

## P10-06 · Strategy workbench

Use `strategies`, preview, attempts, evidence and verification, plus experiments, datasets, stages and run replay. Surface existing rule families, exact version, parent, activity, declared objective and rejection criteria, timing, fees, benchmark and evidence limits. Keep old monthly experiments reachable. Preserve the difference between forking a hypothesis, running it, rejecting it and changing its stage. A study result cannot enable a strategy or trigger a review.

- Show the whole comparison, counts, cost and delay paths, chronological selection rules and blocking conditions. Provide a linked decision inspector for the selected date, then evidence, lots, prices, fees, cash and mark. A failed run remains inspectable. Results may be absent in observed mode.
- Keep explicit local fork, change, preview, confirm, run, status, reject and verify workflows where supported. Refresh status without duplicate attempts. Retain all trials and never unseal the 2025 test in the search scenario. The fixed studies have their own allowed coverage. Scope the holdout prohibition to the protected study.
- Prove that changing only the reference changes the comparison explanation. Explain why the rotation study’s positive net return fails to establish an advantage. Preserve independent source and evidence links from the analyst companion.

## P10-07 · A useful local conversation

Implement **Ask** as a bounded natural-language interface to verified records. Accept free text and realistic paraphrases, follow-up context and numeric what-if inputs. Starter buttons alone do not meet the requirement. Keep default inference off. No new provider or agent runtime is necessary.

1. Define a small typed intent set covering changes, contrary evidence, exposure, alternative allocations, performance versus a benchmark, alert explanation and source inspection. Include a scope object for subject, compatible workspace, selected revision, dates, mode, basis and comparison. Resolve known local labels and aliases within permitted data. Ask a clarifying question when several records, periods or units fit.
2. Prefer local parsing and deterministic response templates. Keep a short bounded in-memory thread. Validate input length, numbers, units, ambiguity, multiple intents, unsupported requests and stale pronouns. Route only to allowlisted reads or the existing read-only comparison. Never execute text, follow arbitrary external URLs, generate queries from source passages or grant a model a write tool. If a server parser is necessary, use a bounded private body, no prompt logging and the same owner and origin controls.
3. Build typed answers from verified values and reference links. Each material number and assertion must open the exact supporting object or calculation. State the baseline and period. Challenge a false premise. Label uncertainty and name missing coverage. No invented causal story, unsupported forecast, trading instruction or exposure extrapolation. A follow-up can refine the comparison without overwriting the owner’s draft.
4. Bind answers to current display rights. Revalidate on return and scope change. Clear incompatible conversation and derived values on denial, replacement or reset. Do not put raw text or answers in URLs, storage, service workers, analytics or logs. Treat text in a filing, report or question as inert input. Keep analysis execution, note publication, journal writes, promotion and notification settings outside Ask.
5. Test the UX examples, unseen paraphrases, alternative orderings, typos or unsupported phrasing, missing QQQ, denied citations, wrong clock, hypothetical versus observed, injection-like source prose, oversized inputs, edits and follow-ups after navigation. Require a useful clarification or refusal when the answer is not supported. An offline grammar is not a claim of open-ended model quality.

## P10-08 · Phone, accessibility and responsiveness

- Deliver a local web app manifest, original same-origin icons including an Apple touch icon, appropriate theme and standalone metadata, a neutral start URL, predictable scope, viewport fit and safe-area handling. Verify actual production responses, content types and paths under the current static mount and CSP. Home Screen launch must always reauthorize and load current data. Include concise iPhone use and limitation notes.
- **Offline development** means the local service works without internet. Loss of the local service is a separate failure. Do not cache private API data, rendered pages, reports, questions or writes. Default to no service worker. If a real shell requirement justifies one, constrain it to versioned public static assets, test update/removal and prove no API, credential, navigation or authenticated content is cached. Never queue an offline action. No push permission request.
- The reviewed server authorizes loopback only for local use. A phone cannot reach the developer’s loopback server through its own localhost. Do not relax host checks, expose a port to the LAN, tunnel or deploy. Test responsive touch, standalone styles and WebKit where available. Report real iPhone installation, Safari, VoiceOver and installed launch separately as unverified unless actually exercised through an already authorized setup.
- Target WCAG 2.2 AA interaction and readability. Validate normal text contrast at least 4.5 to 1, large text and meaningful non-text cues at least 3 to 1. Check focus order, focus visibility, skip navigation, dialog escape and return, form error associations, concise status announcements, tables, reduced motion, keyboard charts, 200% text and reflow at 320 CSS px. No color-only, drag-only or hover-only operation. Do not claim conformance from a scanner.
- Inspect 1360 × 960 and 390 × 844 for every main flow, plus 320 px, tablet, short laptop and phone landscape stress cases. Open a long reason with the software keyboard approximated or present. Check sticky actions, bottom bar, safe areas, zoom, clipped labels, sideways scroll, overlays, awkward empty space and reading order. Treat keyboard emulation and physical testing as distinct.
- Measure production Today and the heaviest study using a documented fixture, machine and browser. Record cold and warm navigation, useful content, interaction feedback, transferred JS, request count and layout stability. Compare with baseline. Suggested local targets are visible feedback within 100 ms and useful Today content within two seconds on a warm local API. Report actual results over at least five like-for-like runs with median and worst. Investigate regressions, wasted renders, full replay on every hover, duplicate polling and unbounded lists. Never trade provenance checks for speed.

## P10-09 · Verification and handoff

### Build in vertical slices

| Order | Deliver through the real app | Exit before broadening |
|---|---|---|
| A | Baseline, shell, Today → exact decision → portfolio → preview → receipt | Inspect phone and desktop. Prove a 13% handoff, separate 12% receipt and stale rejection. |
| B | Change → dated evidence → contrary account → original report. Watchlist, Discover, Alerts and Settings | Confirm ownership, prior links, quiet/degraded variants and recovery. |
| C | Historical Markets, shared charts, strategy catalog, experiments and paper outcomes | Trace selected values through date, source, ledger, comparison and gaps. |
| D | Ask, Home Screen assets and cross-cutting behavior | Exercise scoped follow-ups, access changes, touch, keyboard and offline failure. |
| E | Independent negative controls, layout refinement, regression, restore and docs | Repeat the journeys on the final production build. Leave explicit evidence for Sol. |

Use focused tests throughout. Do a visual pass after A and after each substantial composition change. Resolve actual defects before collecting final captures. Keep old task coverage even when a selector or first destination changes. Update brittle tests to accessible roles and intent. Name every migrated journey. Do not weaken safety assertions to obtain green counts.

### Required acceptance journeys

These are independent proofs. Use separate fresh scenarios for mutually exclusive endings. A unit test can check arithmetic but cannot substitute for an owner-facing journey.

| ID | Setup and task | Observable result |
|---|---|---|
| J01 | Empty, paused, healthy quiet, overdue source, partial brief, failed refresh, then recovery | Correct first action and coverage language for each. No misleading quiet state or lost draft. |
| J02 | Brief → original evidence → pending amendment → corrected filing → old brief | −10%, pending, +2% and +12 percentage points with both source fields. The preserved edition still reads −10%. |
| J03 | Weekly Research → missing peer → two accounts → follow-up. Discover → preview, cancel, then add | Accurate coverage, unresolved contradiction and effective date. Earlier screen unchanged. Test partial watchlist save and conflict. |
| J04 | Simulated FABX crossing, duplicate, revised close, withdrawal, hidden tab and recovery | $100 → $98, corrected to $99.50. One permitted foreground interruption, linked history and no duplicate after navigation. |
| J05 | Practice Today → explanation → Portfolio → 13% → Decisions → evidence → Back | $14,000 including $4,000 through WORLD, then $10,500 ideal. Same draft and revision. No fill, new decision or stale preview. |
| J06 | Fresh Practice → preview 12% → private reason → confirm → reload → advance match | One receipt, then independently simulated and observed quantities, matched $49,800, broken $97 statement and restored $98 control. |
| J07 | Fresh open preview → correction before confirmation. Separate run for silent expiry | 97/100 becomes 107/101. Hold 20%. Earlier revision inspectable only. Expiry is neither skip nor proof of attention. |
| J08 | Conflicting tabs, double click, lost response, denied note, disabled paper, stale response and wrong ID | No duplicate, no stale confirmation or hidden information. A valid independent calculation stays readable where permitted. |
| J09 | Markets → NOVA revisions → missing/repaired → frozen replay. Compare heatmap and security table | −10%, pending, +2%, −15%. Valid valuation plus missing basis, gap, range reset, event drill-down and exact source parity. |
| J10 | Study → alternate control → blocked date → fork → run → reject and replay | 6.16% beats 5.18% but trails 6.44% and 6.84%. Show 35 paired decisions where applicable, insufficient evidence, no search winner and protected holdout. |
| J11 | Ask all design examples and follow-ups, change scope, revoke a citation and reopen | Exact supported values, honest missing benchmark, no leakage, mutation or inference. |
| J12 | Direct links, phone and keyboard, pending refresh, Back/Forward, service loss, resume and mode switch | Correct focus, layout, cache behavior, freshness and restrictions. No synthetic panel or request in connected mode. |

### Commands and evidence

Confirm exact local prerequisites in README and [operations](operations.md). Use a regular user, distinct disposable databases and private object roots. Start PostgreSQL and create the required test and browser databases before the suites. Set `TEST_DATABASE_URL`, `BROWSER_DATABASE_URL` and `BROWSER_OBJECTS` as required. Browser tests reset `research_browser_demo`. Never target a retained workspace. Never run destructive suites against each other’s fixtures.

```sh
make setup
pnpm --dir apps/web exec playwright install chromium
make schema
make check
make test
make e2e
make recommendation-local
make analyst-local
make strategy-local
make history-local
make provider-local
```

- Use existing local Chrome via `CHROME=1 make e2e` if appropriate. Install only missing test dependencies during setup. Repeat `make schema` and compare bytes. Inspect generated diffs. Run both new targeted cases and full regressions. Use the actual build for captures and performance. Confirm no unexpected console errors or blocked resources.
- **Interactive anchors** — `make recommendation-serve` opens the current Practice fixture. From Today choose the exact decision. In another terminal use its printed `advance` command with `correct` or `expire` before responding on fresh independent runs. Use `match` only after a confirmed 12% resize. `make recommendation-serve SCENARIO=outcomes` is a separate scripted ending. Stop each launcher before starting another.
- Use `make analyst-serve` for the weekly story and `make analyst-serve SCENARIO=history` for the separate historical studies. Verify `make history-serve` and `make strategy-serve` where relevant. Follow the existing isolated README brief and stream steps for J02/J04 and run `make stream-verify`. Keep `PAPER=off` for the appropriate read-only checks. Verify actual supported combinations before documenting them.
- Provide one short local entry in README for the daily experience using an existing launcher or a thin alias. Link the other scenarios from a concise owner guide. Reuse fixture preparation. Never seed production UI, add a public demo reset or merge histories. Keep troubleshooting, privacy, asset refresh, recovery and exact commands in `docs/operations.md`.
- Against matched populated baselines run applicable `make verify`, `paper-verify`, `investigation-verify`, `stream-verify`, `history-verify`, `strategy-verify`, `analyst-verify` and `recommendation-verify` as appropriate for each workspace. Check read-only logical rows and object hashes, permission denial, replay, isolated `make restore` and reopening pinned records. Confirm sole head and backup compatibility. Test packaging with the existing build allowlist, schema, new modules, icons, manifest and route entry points. Report native substitute, Linux image and remote CI separately.
- Record browser request origins, console, storage, service worker/cache state, URL/history behavior, failure paths and before/after counters. Distinguish inherited scripted peers, authorized local foreground receipts and deliberate paper actions from the zero external and zero incremental inference budget. Check a fresh profile as well as Back, reload, reconnection and a change of workspace at the same origin. Keep raw traces private.

### Definition of done

Update README, architecture, operating instructions and a short `docs/dashboard.md`. Retain prior review history. Astra writes `docs/phase-10-status.md`. Sol independently writes `docs/phase-10-review.md`. Each records actual base, scope, commands and counts, baseline drift, old-to-new control coverage, before/after UX observations, reproducible synthetic captures or private artifact locations, measured interactions, gates, fixes, residual limitations and exact walkthroughs. Avoid absolute machine-specific links in committed guides.

Give **pass, partial, fail or unverified** with evidence for P10-00 through P10-09, J01–J12, PRD G1–G6 and relevant R/N/D/E requirements, inherited Phase 5–9 compatibility, accessibility, iPhone/standalone testing, restricted local paper use, privacy and spend, replay/restore, packaging and Phase 11 offline readiness. Separate local results from external proof. A successful build alone cannot pass a visual gate. A material in-scope broken path must be repaired and retested when possible. No result changes the hold on external activation, real portfolio use, deployment, live model quality, investment value or trading.
