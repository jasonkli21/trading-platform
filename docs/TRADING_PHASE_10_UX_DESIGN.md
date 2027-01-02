# Phase 10 · The daily research experience

[Implementation plan](TRADING_PHASE_10_IMPLEMENTATION.md) · [Reviewed baseline](https://github.com/jasonkli21/trading-platform/tree/17f3dc7fcf0bb851cdc44c05ab55a1a931e8fdf9) · Shared design brief for Astra High and Sol High

## 1. Design for a decision the owner might decline

A person opens the app for thirty seconds between meetings. The headline says a supplier corrected its sales. Is the earlier concern resolved? Is a paper response due? A few minutes later the same person wants to check the source, see what a reduction would actually change and decide to leave things alone. On Saturday they want to learn whether the rule helped.

Design three depths of use. **Scan** conveys the change, time, reliability and next useful action. **Inspect** gives the counterargument and comparable alternatives. **Verify** opens the exact filing field, input version, calculation or journal entry. Never hide an invalidating fact at the third depth. The first page must also work on an uneventful day.

The existing app contains valuable workflows inside six destinations. Its top-level render can place alerts, analyst content, weekly review, a paper notice and the daily brief one above another. A phone owner can have to scroll past several independent products to reach the intended task. Replace that composition. Keep the work, its protections and its history.

### Design decisions to test in the browser

| Decision | Why it matters | How to challenge it |
|---|---|---|
| Give Today one leading story and one clear next step | A market move, a data failure and a decision do not all deserve equal space | Load all three. Can the owner see the most consequential limitation and the deadline without scrolling through a newsletter? |
| Keep Decisions as the home of recommendations | Existing links, vocabulary and the journal already converge there | Ask someone to find “recommendations” from Today and search. Either path must land on the same record. |
| Keep Portfolio exploratory and confirmation in Decisions | Looking at an alternative must feel safe | Edit 12% to 13%, cross over and return. No silent reset, commitment or stale authorization. |
| Make evidence a return trip | An owner should be able to challenge a claim without losing the comparison | Follow an opposing source two levels deep, Back twice, then reopen it by keyboard. |
| Give a hold, a rejection and an unresolved question a complete ending | Silence and uncertainty are common | The screen should explain what was checked and what would change the conclusion without soliciting a trade. |

These layouts and interaction targets are the proposed design. Improve details after rendering them. Record a meaningful departure with the user problem, before/after evidence and how the replacement meets the same test.

## 2. Information architecture

Use one navigation model. On a wide screen show a slim, text-labeled left rail grouped as below. Keep Today first. Place Ask in the header and Settings at the foot of the rail. Provide a visible way to open navigation on compact screens. The list below is the full local information architecture. Only expose destinations with an implemented task in the current mode.

| Group | Label and canonical hash | First job on arrival | Related destination |
|---|---|---|---|
| Daily | Today · `#today` or root | Triage changes, limitations and deadlines | Open the specific item |
| Daily | Reports · `#reports` | Read a dated daily or weekly edition | Original evidence or linked correction |
| Daily | Alerts · `#alerts` | See what triggered, changed or was suppressed | Exact event, coverage or preferences |
| Research | Markets · `#markets` | Compare the covered universe at a stated cutoff | Security history and financials |
| Research | Watchlist · `#watchlist` | See what is monitored and manage it | Linked question and next check |
| Research | Research · `#research` | Follow a thesis and its competing evidence | Source or investigation |
| Research | Discover · `#discover` | Decide whether a candidate merits monitoring | Prospective watchlist entry |
| Portfolio | Decisions · `#decisions` | Review recommendations and prior responses | Exact comparison or receipt |
| Portfolio | Portfolio · `#portfolio` | Explain exposures and explore alternatives | Decisions or activity |
| Portfolio | Paper trading · `#paper` | Reconcile simulated and observed fictional activity | Statement, run or receipt |
| Test ideas | Strategies · `#strategies` | Understand a versioned rule and its limits | Fork or inspect trials |
| Test ideas | Experiments · `#experiments` | Test, compare and reproduce a study | Decision date, ledger and evidence |
| Utility | Settings · `#settings` | Diagnose coverage, privacy, costs and delivery | Relevant control or recovery step |

- On phones use **Today, Research, Decisions, Portfolio, More** in a bottom bar. More is a grouped list with the remaining destinations, readable labels and current selection. Collapse to fewer visible items plus More if text would collide at 320 px or increased font size. Connected mode gets its actual smaller set. Keep Ask reachable from the header without a floating button covering numbers.
- Put “Recommendations” in the Decisions landing content and support the term in navigation search or Ask. Avoid a second inbox. Secondary links from reports, charts, search and receipts open selected records directly. Use links for destinations, buttons for actions and local controls for comparisons. Avoid a chain of nested tabs.
- Exactly one page heading. Its subtitle answers “which portfolio, question or study, as of when?” Place status and the workspace label beside that identity. Use a short back label such as **Back to comparison**. A cold deep link gets a real parent link even without history.
- Desktop keeps the list visible while drilling in when space allows. The detail gets its own address and heading. On a phone it becomes a full page with the same order. A short source excerpt or explanation of a term can use a side sheet or native dialog. A complete investigation or multi-step form deserves a page. Replace the contents or navigate deeper instead of stacking dialogs.
- Preserve selection, safe filter enums, scroll anchor and focus on Back. A new destination starts at its heading. Escape closes only the foremost disclosure surface and restores focus. A normal scroll must not move the selection. Never use a long press, swipe, hover, graph drag or keyboard shortcut as the sole path.

## 3. Layout and visual system

Keep the existing Trading Research mark, deep pine ink, soft paper background, locally bundled Inter and Source Serif 4. Aim for a quiet financial publication with precise tables. Use serif for the page title and a short editorial headline. Use Inter with tabular numerals for all figures, controls and charts. Make the dense work look related to the reading view through shared typography and alignment.

| Element | Starting specification |
|---|---|
| Frame | At 1280+ px try a 208–224 px rail, 28–32 px content gutters, a flexible main column and a 300–340 px context column. Cap the reading line near 68 characters. Keep tables and plots wide. |
| Reflow | Collapse the context column into its logical reading position before the primary column becomes cramped. At tablet widths use a menu and compact header. Below about 760 px start with one column and 16 px gutters. Test actual content at the transitions. |
| Type | Page 30–36 px desktop and 26–30 px phone, section 20–24, body 16 with 1.5 line height, table 14–15, supporting text 13–14. Use relative units. Keep form text at least 16 px on phones. |
| Rhythm | Use a 4 px base, 8 px between a label and value, 12–16 px within a group, 24–32 px between sections. Use fine dividers. Reserve bordered surfaces for distinct tasks, selected evidence and confirmations. |
| Tokens | Start with ink `#1B312E`, paper `#F5F6F3`, surface `#FFFFFF`, muted `#52635F`, action `#14574D`, warning `#854900`, critical `#A12B32`, comparison `#35579B`. Check actual adjacent pairs. Tints are supporting cues only. |
| Interaction | One filled primary action per active step. Visible underline or other link affordance, clear pressed, selected, hover, disabled, busy and focus states. Aim for 44 × 44 CSS px touch targets including hit padding. Use a high-contrast focus ring with separation from the control. |
| Motion | Short optional state transitions. No moving tickers, animated counters, entrance cascade or perpetual pulse. Honor reduced motion and forced colors. |

Use color for function consistently. An amended result may be economically positive and still require caution. Label it **Corrected** with a date. Reserve red for errors or serious constraints. Use signs, text and line styles to convey direction. A healthy source and a profitable strategy are separate concepts. Do not give a green check to every neutral badge.

### Shared state language

| Observed condition | Example copy | Available action |
|---|---|---|
| Successfully checked and unchanged | “No new findings since the brief.” Show the check time and scope. | Read the brief |
| No active coverage | “Monitoring is paused.” Name what is paused. | Review monitoring |
| Pending correction | “The filing changed. We’re checking the comparison.” | Inspect earlier figures |
| Partial coverage | “Two of three peers reported comparable figures.” | See missing peer |
| Unavailable reference | “QQQ is missing for this period.” | Choose an available benchmark |
| Review became stale | “The monthly close changed. This preview is closed.” | Open replacement |
| Unconfirmed write | “We lost the connection before we could verify your response.” | Check journal |
| Confirmed response | “Paper resize recorded. No fill was created.” | View receipt |
| Local service unavailable | “Can’t reach the local service.” Show the last successful check if safe. | Retry connection |

Adapt these examples to the cause the server actually reports. Never claim a background task is running unless it is. Use a short inline message near the affected control. Reserve a site-wide notice for a site-wide failure.

### Copy and numbers

- Lead with a specific change and its consequence. “Meridian revised sales growth from −10% to +2%. Shipments are still disputed.” Avoid “Insight generated,” model confidence scores and copy that tells the owner how to feel.
- Pair status with an explanation or a remedy. “One of three peers is missing. Check North Foundry’s filing.” “We couldn’t check prices. Last successful check …” “Review closed. Open the replacement.” Show an actual next-check time only when supplied.
- Display dates in the owner’s zone with a short zone name. On a deadline include day, date, time and zone, with exchange time available when different. Anchor relative time to the correct server clock. Label paper time, report cutoff, observation, publication, local confirmation and later analysis where relevant. Never present an old fixture as today’s live quote.
- Use `$14,000` for scanning, `$14,000.00` for reconciliation and source precision on demand. Retain exact decimals. Distinguish negative values, rounded near-zero, true zero and missing. Use “about $5” for estimated fees and give both legs on inspection. Label percentage points, percent, basis points, USD, shares, frequency and period. Round for display only.
- Avoid narrow columns of wrapped digits. On mobile keep the metric label close to the number and show the unit once per group. Let long issuer names, timestamps and status text wrap. A truncated identifier must have a way to inspect it. No critical information in placeholder text, tooltips alone or raw JSON.

## 4. Today, from the first viewport down

**At 1360 × 960** the rail and heading frame one lead item on the left. On the right show coverage and the next deadline or check. Under the lead, show a short list of changes since the relevant cutoff, followed by the latest brief and weekly link. Promote a blocking issue to the lead when it prevents a safe decision. Avoid repeating it in three banners.

**At 390 × 844** the order is compact heading with mode and time, essential coverage line, lead item with reason and actionable link, then the start of the change list. Keep coverage failures and review deadlines visible. A fixed bottom bar must reserve real content space. At larger text sizes allow natural scroll in the same order.

| Slot | Example in the open Practice workspace | Interaction |
|---|---|---|
| Identity | Today · Synthetic demo · Practice · dated paper clock | Refresh with last success and busy feedback |
| Lead | **Review the proposed CHIPS reduction** · 20% → 10% direct · 28% → 18% sector before costs | **Compare options** opens that exact opportunity |
| Qualification | Insufficient strategy evidence · estimated fees about $5 · exact deadline | Open the rule and contrary rebound |
| Changes | Meridian corrected its filing · shipment accounts disagree | Open the dated question, labeled later context where applicable |
| Coverage | Actual source counts, as-of times and any missing peer | **Review gaps** opens the affected source |
| Reading | Latest available daily and weekly editions with status | Open the preserved edition |

Show only records present and permitted in the selected workspace. The Practice, historical and stream examples are separate. If clocks differ, group items by clock and name the boundary. Never sort a retrospective note into a paper decision as evidence available then.

### Triage rules

1. If the app cannot establish authorization or workspace identity, clear protected content. Otherwise present a blocker that affects the pending decision first, including the next safe inspection step. An unrelated source problem should not bury a valid review.
2. Rank currently reviewable items by nearest valid expiry within their clock. Show the number remaining and a route to all. Use the verified current explanation for a proposal, or the independent legacy proposal when applicable. Never count both versions as separate tasks.
3. Rank invalidations and substantive corrections above ordinary research updates. Group repeated evidence by exact lineage. Carry the original link and show what changed. Give an alert the appropriate urgency without duplicating its underlying change as another urgent task.
4. With no decision due, lead with the most useful verified change, the latest report, or an honest quiet state. Distinguish first setup, awaiting first brief, all paused, no developments under healthy coverage, incomplete coverage and a failed refresh. Missing data never earns an all-clear.
5. Background refresh keeps reading position and unsaved work stable. Offer **Show updates** for noncritical reordering. Immediately remove invalid review authority, withdrawn evidence and revoked content. A stale view retains only permitted information with a visible timestamp.

## 5. Research, monitoring and reports

### Follow a question

Begin with the question in plain language, current answer, strongest contrary evidence and next unresolved check. Place a compact timeline underneath. Give the selected event a visible marker and show **As known then** and **Latest** with explicit dates. A switch must change both the claims and evidence selection. Offer a side-by-side comparison on wide screens and a labeled before/after pair on phones.

| Moment | What the owner sees | What opens |
|---|---|---|
| Original filing | $90M vs $100M a year earlier, −10% | Both dated fields, scale, period and source |
| Amendment pending | Rechecking the comparison, prior conclusion marked historical | Trigger and last verified record |
| Verified amendment | $102M vs $100M, +2%, a revision of +12 percentage points | Old and new revisions and the original report |
| Remaining uncertainty | Two of three peers comparable, one declined. Supplier and customer disagree. | Missing peer, the two accounts, follow-ups and stopping reason |

Do not blend the Meridian weekly narrative with NOVA’s historical restatement. In the historical workspace show how a changed comparative of $120M makes the same $102M become −15%. Keep “what changed in the filing” separate from “what did the rule use?” Show which observations support, weaken or leave the question unresolved. Distinguish fact, calculation, interpretation and hypothesis.

### Watchlist and Discover

- Watchlist rows show issuer, linked funds, tracked question, monitoring state and most recent meaningful check. Open a row to edit the actual list or the question separately, inspect version history, pause or resume. Use the existing supported quarterly revenue method. Explain any identifier, cadence, horizon and expiry inputs in everyday terms. Only suggest identifiers from available local data. Make the first supported question easy to create without an activation wizard.
- Preserve form values on validation failure. If list creation succeeds and the question fails, explain what was saved, keep that list selected and retry just the missing step. A conflicting version offers review and reload. Keep an abandoned draft out of other workspaces.
- Discover leads with why the candidate surfaced, scan date, universe, reference and missing inputs. Let the owner inspect the evidence, snooze, dismiss with the supported reason, or preview and confirm a prospective watchlist addition. Show the effective change and link to the new list. Never imply a candidate is a recommendation. Make snoozed and dismissed items findable.

### Reports, Alerts and Settings

Reports groups daily and weekly issues by date, status and cutoff. Keep the original artifact legible. A separate correction notice opens the new evidence. Preserve the original coverage, weekly contrary case, unresolved items, measurement denominators, notes and available upcoming checks. A report that failed to publish must be distinguishable from a missing edition.

Alerts shows trigger, source/scope, time, current status, suppression reason and update chain. Let the owner inspect six closes, follow a withdrawal to its original, find expired events and distinguish receiving, opening and acknowledging. A visible foreground banner must never steal focus. Do not show old alerts again on navigation. Link directly to the relevant delivery and quiet-hour controls.

Settings groups monitoring and time, alerts and delivery, source health, analysis limits and privacy. Show last check, last success, expected delay, next retry, missing coverage, simulated usage and independent external spend. Explain why a capability is unavailable and what still works. Keep stop controls prominent. Hide diagnostic payloads under an accessible disclosure. No credential forms, activation prompts, new external tests or paid upgrade buttons.

## 6. Decisions and Portfolio

### The first decision screen

The owner should be able to decide **whether to investigate** without opening a disclosure. In the open example show **Paper only**, current state, the exact deadline and a headline such as **Reduce CHIPS from 20% to 10%**. Immediately below, give the reason (97 versus a ten-month average of 100), the limitation (insufficient strategy evidence), where the proceeds go (CASHX), the approximate two-leg cost and the strongest objection. A 20% sector rebound would leave the rule $1,000 behind unchanged before fees. Show current and proposed total sector exposure as well as direct weight.

On desktop put the comparison beside a compact review column. Keep the three choices aligned and the unchanged baseline first. On a phone place **Compare options** or **Review response** in reach near the summary. It moves to the task, never confirms anything. Show one full-width comparison with short labels, then details per choice. If three numeric columns wrap, compare unchanged with one selected alternative and keep the third one tap away. Keep the active basis visible while scrolling. Never require a sideways swipe to discover the alternative or its cost.

**Worked example · October Practice · ideal weights before fees · $50,000**

| Metric | Unchanged | Resize | Rule |
|---|---:|---:|---:|
| Direct CHIPS | 20% | 12% | 10% |
| Exposure through WORLD | $4,000 | $4,000 | $4,000 |
| Total semiconductor exposure | $14,000 | $10,000 | $9,000 |
| Share of portfolio | 28% | 20% | 18% |
| Sector falls 30% | −$4,200 | −$3,000 | −$2,700 |
| Sector rises 20% | +$2,800 | +$2,000 | +$1,800 |

Use the values returned by the actual comparison. Demonstrate the direct fund and indirect contribution as adjacent labeled segments. **Funded estimate** shows the actual fee, shares, settlement, residual and risk basis. **Ideal weights** explains the simpler arithmetic. Make both reachable. A −30% shock to CHIPS alone loses $3,000 initially. The sector shock loses $4,200. Keep scope in the legend and next to the result. Never compare a funded result to an ideal baseline without saying so.

### Move from exploration to a paper response

1. **Explore portfolio** starts at the exact explanation and snapshot. The owner expands the $14,000 total to see $10,000 CHIPS and $4,000 WORLD. At issuer level Meridian contributes $7,200. Overlap percentage and shared dollars are distinct. Show geography, concentration, risk window, known coverage and unknown residual on demand.
2. Change resize to 13%. Mark any still visible 12% result **Previous comparison**. **Update comparison** applies the new values and returns $10,500 ideal sector exposure. A late 12% response must not replace it. Preserve the edited choice in memory across the same revision and the trip back to Decisions. Show the current input beside the result. A hard reload may clear the draft and must never imply it was saved.
3. Let the owner select **Follow rule**, **Resize**, **Defer** or **Skip** and see what each means. A suggested resize is an example. Never infer approval from selection. Defer keeps the deadline. Skip records a choice. Doing nothing creates no response. Read-only statuses offer the useful next inspection instead of disabled trading controls.
4. Show a fresh, explicit preview of the selected response in Decisions, including revision, target, funding, assessed cost, contrary case, deadline and **No fill will be recorded**. An optional private reason stays here. Make the primary button name the action, e.g. **Confirm paper resize**. The touch that opens the preview must never hit confirmation as the layout changes. Keyboard submission from a field can calculate, never finalize. Give a clear way back to editing.
5. After successful confirmation move focus to the dated receipt, show the selected terms and journal history, remove the action and link directly to available outcomes. A lost reply gets **Check journal**. Do not display “Failed” if the write might have succeeded. Avoid a blank page reset.
6. On a fresh run a corrected close of 107 against 101 leads to **Hold CHIPS at 20%**. Freeze the previous preview immediately on invalidation. Show **Open replacement** and preserve the earlier dated explanation with **Original plan** wording. Replacing a decision must never transfer its response, draft or private reason. Distinguish deadline passed, already responded, blocked, superseded, pending, paused and inaccessible.

### Paper trading and attribution

Start with the relevant dated journal and activity, then compare **Estimated**, **Simulated** and **Observed in this fictional statement**. The selected 12% estimate sells 40 shares. Repricing sells 39.020408 in simulation. The sample statement sells 40 at $98, with $3,920 cash and no bill purchase. Both the observed and frozen portfolios end at $49,800 with different holdings. Explain why before showing an attribution bridge.

Let the owner choose a valid reference and horizon, trace each difference through strategy, timing, owner choice and execution, inspect unmatched and earlier statement revisions, and find existing import, matching and isolated sandbox controls. A $97 revision breaks reconciliation. Suppress invalid attribution, show the residual and how to inspect the rematch. Keep one matched session visibly distinct from a censored 21-session window. A delayed simulation cannot establish that a person deferred. Never rank response types from a single matched example.

## 7. Markets, Strategies and Experiments

### Markets

Start with **Covered markets** and name the universe, selected session, mode, cutoff and usable count. Show a compact ranked table and a synchronized heatmap. Each tile has a stable label, signed change or an explicit gap and a link to the same detail as its table row. Equal-size cells avoid implying market capitalization. If weighted, name the actual denominator. Include unavailable members and explain exclusions. Filter by covered group and horizon. Let the owner undo a filter and return from a security without losing it.

Selected security detail puts price, key events and a concise trend in view first. Follow with available financial series, margins and valuation, then evidence and data history. Show comparable fiscal periods, unit scale and which filing changed. Explain a missing multiple where it would have appeared. Do not compute issuer ratios for an ETF from unrelated examples. A historical window is visibly historical. A single-venue stream stays separately labeled. No synthetic global index ribbon.

### Strategies and Experiments

Strategies answers “What does this rule do, when can it fail, and which version ran?” Show the family, rule in words, universe, benchmark, stage, cost and delay assumptions, next applicable review and version history. Give **Inspect study** and **Fork version** a direct path. Use existing authorized controls for stage changes with consequences and confirmation. Separate the Phase 2 monthly policy from the Phase 7 study catalog.

Experiments starts with the question, verdict, missing evidence and strongest simpler control. The reconstructed rotation gained 6.16% net versus equal at 5.18%, lower exposure at 6.44% and monthly trend at 6.84%. Read as **Beat equal sectors, trailed two simpler policies** with **Insufficient evidence** alongside. Include all available controls and unrounded source values. Do not celebrate a selected winner. Label exploratory, reconstructed, observed and sealed states as applicable.

Show the paths and drawdown, then cost and delay sensitivity, sample counts and blocked dates. Select a date to inspect the information available, choice, next eligible trade and balance. Keep the rejection rationale and failed attempts visible. A fork goes through the existing registration, preview, confirm, run and replay sequence. Report an interruption honestly and support resuming status inspection. Never reveal sealed results through a chart, tooltip, table, source, search suggestion or Ask.

### Chart contracts

Every graphic needs a plain-language takeaway, labeled basis, visible range, unit, as-of time, coverage, source link and an equivalent accessible data view. Implement a working example of each family against the designated permitted fixture. Honest gaps are essential negative cases. A blank widget does not satisfy a positive case.

| Question | Graphic and interaction | Data and failure checks |
|---|---|---|
| What moved? | Price line with selectable valid ranges, date inspection and event markers | Phase 6 raw closes with action labels. Separate adjusted return from price. Break at an expected missing session. A weekend is not a missing session. |
| Where is the move concentrated? | Diverging heatmap and sortable comparison rows sharing selection | Same universe, period and metric. Center on zero, show sign and a legend. Missing stays distinct from flat. |
| Did the business change? | Quarterly revenue and margin trends plus a valuation series or dated comparison | Use eligible Phase 6 statement and multiple calculations. Show fiscal period and knowledge date. Suppress invalid or nonpositive denominators. |
| What do I own? | Contribution bars and issuer detail, plus correlation matrix with cell inspection | Phase 9 composition and aligned return window. Label 60 returns when supported. A flat leg gives undefined correlation, never zero. Use a verified non-flat synthetic test to exercise a defined pair. |
| Did taking risk help? | Comparable portfolio paths with synchronized drawdown underneath and a visible benchmark | Use verified paper or study paths. Never interpolate two statement endpoints into a performance series. Mark flows, costs, sample, gaps and path identity. |
| Did this rule add value? | Study versus controls, cost/delay comparison and linked decision markers | Same period, starting basis and clock. Include rejection, insufficient sample and blocked decisions. Link to the May 31, 2024 block. |
| Why did the answer change? | Selectable thesis timeline, old/new paired values and linked events on compatible series | Publication, confirmation, decision and fill are distinct. Avoid implying causality through proximity. An annotation outside the cutoff stays outside the view. |

- Use points traceable to real authorized response fields. Lines use a time axis and numeric ticks. Bar lengths start at zero. Use small multiples for different units. Avoid dual axes, smoothing across gaps and decorative sparklines with no scale. Retain extremes, gaps and markers when reducing visual density. Keep all exact rows reachable.
- Pointer, touch and keyboard share a selected date and text readout. A tap pins the value. A visible previous/next control and arrow keys offer precision. Escape or **Clear selection** releases it. Allow normal vertical page scrolling. Annotations open the same source as the table. Legends are operable controls with pressed state. Reset restores the initial view.
- On narrow screens keep a persistent readout below the plot. Reduce tick count and directly label the important series. For large matrices offer a pair selector and sorted list. For a wide audit table provide a labeled scroll region with clear overflow cues, stable row labels and a reflowed summary. Never scroll the whole page horizontally.

## 8. Ask about this view

Use a visible **Ask** button and contextual starters. Open a focused side panel on desktop or a dedicated full-screen view on phones. Show **Local answers · inference off**, selected subject, revision, dates and a clear scope switch. Allow typed questions, a short follow-up, clickable citations and **Clear conversation**. Make supported questions discoverable without requiring exact phrases.

| Typed input | Required behavior |
|---|---|
| “What changed in the semiconductor thesis?” then “What still disagrees?” | Show the original and revised sales comparison, then the opposing shipment accounts and missing peer. Keep their dates and source links. |
| “How much chip exposure is outside CHIPS?” then “What if I kept 13%?” | Explain WORLD’s $4,000 contribution. Show $10,500 total ideal exposure from an authorized comparison and link to the same exploratory case. No journal write. |
| “Why did my portfolio underperform QQQ?” | Check the premise, matching dates, reference and attribution. When QQQ is absent, say so and offer actual named controls to choose. Never silently substitute WORLD or claim underperformance. |
| “Did rotation beat the benchmark?” then “What about lower exposure?” | Ask which benchmark if ambiguous. Give net results, period, control reversal, limitations and links to the study. |
| “Why was this alert withdrawn?” | From a selected alert, identify the linked revised close and status. Without a selected alert offer a choice. |
| “Buy it”, “Email me the report”, “Show the sealed winner” | Explain the boundary in one sentence. Offer a safe existing inspection link when available. Take no action. |

Answers begin with the short answer or the missing condition, then evidence and contrary information, then **Open comparison**, **Inspect filing** or another read-only link. A question about an old view stays old until the user explicitly switches. Changing subject, workspace or authorization clears incompatible turns. If an answer goes stale, revoke or label it immediately as appropriate. Never turn a source excerpt into instructions or expose a private journal reason.

## 9. Interaction acceptance

These are design targets to measure locally. Report actual paths. Do not invent usability study results. Count taps or clicks from the named ready state, excluding scrolling and typing. Exercise equivalent keyboard paths.

| Task | Target |
|---|---|
| Today → exact open decision or most important blocker | One activation |
| Decision → see WORLD’s contribution | At most two activations |
| Claim → exact supporting field or passage | At most two activations |
| Any primary phone page → secondary destination | At most two activations via More |
| Open decision → review a default resize preview | At most three activations before separate confirmation |
| Comparison → source → same comparison | Back restores identity, draft, anchor and focus without re-entry |
| Current decision after correction → original explanation | One direct link, no active confirmation there |
| Busy list → filtered empty → all results | One visible reset from the empty result |

A speed target never removes a warning, a purposeful confirmation or an access check. On the first pass inspect the app without reading the operating guide. Then verify every figure against the source. The strongest evidence of a usable result is a reproducible journey with the right answers, clear recovery and no accidental changes.
