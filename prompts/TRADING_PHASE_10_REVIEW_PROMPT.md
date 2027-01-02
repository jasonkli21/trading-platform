# Sol High · Review, repair and harden Trading Research Phase 10

Run an independent product, design and engineering review in `jasonkli21/trading-platform`. Reproduce findings, fix material issues in the working tree, add proportionate regression coverage and rerun the affected journeys and full checks. A findings-only memo leaves the task incomplete.

Use the [implementation plan](../docs/TRADING_PHASE_10_IMPLEMENTATION.md) and [UX design brief](../docs/TRADING_PHASE_10_UX_DESIGN.md) as the acceptance contract. Resolve attachments by filename if necessary. The Phase 9 review baseline is `17f3dc7fcf0bb851cdc44c05ab55a1a931e8fdf9`. Identify the actual implementation range, including uncommitted and untracked changes. Preserve unrelated work and the owner’s handoffs.

## Pass 1 · Try to use it without coaching

Read applicable instructions and safe local setup requirements first. Start a fresh disposable launcher using the shortest README path. Before studying implementation details, expected numbers or Astra’s conclusions, open the production build at the root. Do not start from a deep link. Inspect the phone experience first and then desktop. Record what the first viewport communicates, where you hesitate and each interaction needed. Do not claim human testing if you performed the evaluation yourself.

- What changed? Is anything due? Is it safe to trust this view? Is this information historical, synthetic or live? Find the most consequential limitation.
- Challenge a claim. Find the original source, the contrary case and what is still unknown. Return without losing the selected item or reading position.
- Find recommendations. Explain the difference between owning a fund and owning the sector. Compare a different allocation. Check an opposing source. Return and verify that the draft still means what you intended.
- Record one fictional decision, find the receipt after refresh and explain whether anything was executed. Inspect a corrected ending in a separate run.
- Find a weak strategy result that looks good at first. Change the benchmark. Identify the blocked date, exclusions and what would justify another test.
- Ask a question in your own words, then a short follow-up. Try an unavailable benchmark. Find the precise source behind a number.
- Repeat with incomplete data, a quiet day and a temporarily unavailable service. Can the owner tell what still works and how to recover?

Capture private synthetic evidence of the biggest problems. If one launcher lacks a workflow, use the documented separate fixture. Never join unrelated clocks. Then read both Phase 10 documents, PRD G1–G6, the Phase 9 review, operating guides, Astra’s status and all changed code. Reconcile your independent observations with P10-00 through P10-09 and J01–J12. Audit old-to-new task coverage including operations previously hidden in secondary panels.

## Pass 2 · Inspect the rendered design

Inspect actual screenshots at 1360 × 960 and 390 × 844, plus 320 px, tablet, short desktop and landscape. Review the full page and first viewport separately. Check every destination and major empty, partial, long and failure state. Resize while a chart, alert, sheet or form is active. Test zoom, elevated text size, reduced motion, high contrast, touch, keyboard-only navigation and the mobile keyboard area. Try WebKit and assistive technology where available. Distinguish tested devices, emulation and unverified cases.

Check which action looks primary, whether labels predict the result, what is hidden under disclosure, whether stale status is prominent, and whether repeated notices or generic metrics crowd out the answer. Look for a phone review action below irrelevant detail, clipped deadlines, ambiguous units, charts without accessible exact values, lost focus, a bottom bar covering content and tiny or shifting targets. Follow Back, Forward, Escape, refresh and cold links. Compare actual activations with section 9 of the UX brief. Fix confusing navigation, hierarchy, copy and layout even if all tests pass. Favor the smallest coherent repair across related screens. Show before/after proof for important fixes.

## Pass 3 · Try to disprove the answers

Compute controls independently from raw permitted inputs, original fields or hand-built test cases. Do not use the implementation’s calculation helper as its own oracle. Trace the same value through Today, detail, chart, accessible table, Ask and original evidence. Include values outside the default fixture and vary input order, cutoffs and missing rows.

| Area | Probes |
|---|---|
| Triage | No questions but a valid paper deadline, no monitored sources, an unhealthy source, a later change to a prior report, repeated event and older pages. Confirm one task per opportunity, accurate counts and no quiet-day claim on failure. |
| Evidence | Compare $90M and $102M with $100M. Verify −10% → pending → +2%, +12 percentage points and both underlying fields. Keep the original issue intact. Check two of three comparable peers and disagreement. Independently test NOVA’s $120M comparative. |
| Markets | Test ticker reuse, suspension, a missing session and repair, early close, split, dividend, zero versus null, invalid trailing denominator, future revision and observed versus reconstructed time. Compare plotted points and event anchors with the exact authorized records. No look-ahead, double adjustment or invented returns. |
| Portfolio | Derive $4,000 through WORLD plus $10,000 direct. Check 13%, 12% and 10% scenarios, ideal versus funded, rounding, settlement, rebound and both shock scopes. For the ideal rule a sector decline of 30% costs $2,700 and a CHIPS-only decline costs $1,500. Check partial $500 unknown, missing baseline, flat leg and a defined correlation control. |
| Review | Test preview without confirmation, input changes mid-request, custom versus default token, focus, two tabs, exact expiry and final tick, replaced composition, revoked note, pause, correction, lost response and double tap. No stale approval, duplicate receipt or execution. Ensure a legacy shortcut cannot revive an invalid explanation. |
| Outcomes | Reprice the estimated 40-share sale against 39.020408 simulated and 40 observed at $98. Explain equal $49,800 totals with different holdings. Verify the $97 correction, rematch, reference switch, missing windows, overlapping deferrals and censored observations. |
| Strategies | Compare net performance against every eligible reference. Check cost and delay, May 31 block, rejected run, no winner and sealed test. Inspect response payloads, charts, accessible content and Ask for accidental holdout disclosure. |
| Ask | Test novel wording, ambiguous subjects, numeric alterations, unsupported dates, wrong premises, false certainty, QQQ absence, old revision, scope change, withdrawn citation, text that looks like a command and a request for a trade. Verify every citation and absence of writes, sends and private reasons. |

## Pass 4 · Reliability, privacy and regressions

- Exercise stale and reversed response order, timeouts, denied access and reconnects. Change the workspace behind the same loopback URL with overlapping IDs. Verify no old data, drafts or permissions survive. Try invalid, older, missing and cross-mode links. Connected M1 must neither show nor request local-only work.
- Inspect initial request volume, background refresh, repeated listeners, hidden tabs, alert cursor resets, foreground claims and suppression. Check that a chart or Ask does not dispatch a new command. Confirm explicit local mutations retain version checks, exact retry semantics and useful recovery. Simulate list saved but question failed.
- Inspect actual response headers, strict CSP compatibility, console, network, generated schema, URL, history, browser storage, caches, manifest, launch URL and asset packaging. Use fictional markers for a private reason and question. Verify neither appears in logs, persisted state or unrelated surfaces. Deny outbound traffic after setup. Measure zero incremental provider, inference, delivery and broker activity separately from inherited fixture setup and authorized local operations.
- Confirm no unnecessary migration, engine hash change, source pin bypass, unrelated rewrite, broad access change or duplicate financial logic. Run prior populated 012 verification, source and object checks, restore and the final production build. Verify meaningful inherited test coverage independently of changed selectors and counts.
- Repeat the P10-09 command suite and performance checks. Reproduce each important defect on the original implementation, repair it, add a focused test where useful and rerun. Reopen the final build and visually inspect fixes, including neighboring controls and mobile. Keep evidence private. Report a native packaging substitute separately from an actual image build.

## Judge the result

Treat exposed private content, incorrect decision authority, data from the wrong time or workspace, and materially misleading figures as release blockers. Also block a local UX pass if a core task is impossible on a phone or keyboard, an expired proposal looks current, or checking evidence silently changes an intended response. Prioritize a fix over documenting known friction. Keep cosmetic observations separate from problems that change the owner’s understanding or ability to complete a task.

For each core journey record the starting fixture, viewport, outcome, activations, unexpected backtracking, first point of confusion and final result after repairs. Report observed interaction counts as your own walkthrough. Keep accessibility and human usability claims limited to actual evidence.

## Deliver

Write `docs/phase-10-review.md`. Give reviewed range, findings in severity order with owner impact and file locations, independent calculations, repairs, before/after observations, exact commands and counts, remaining uncertainty and reproducible steps. Correct current owner documentation if needed. Preserve historical status records. Give independent **pass, partial, fail or unverified** verdicts for the complete P10-09 matrix, including each journey, UX, privacy, compatibility, remote and device gaps, and Phase 11 offline readiness. State whether a first-time owner can complete the core daily tasks and what still gets in the way.

Keep the $0, no-key, local synthetic boundary, owner controls and all external holds. Do not connect accounts, activate inference, weaken loopback, deploy, submit orders, reset owner data, commit, push or open a PR. End with the highest-impact changes, residual risks, verification results and the shortest owner walkthrough.
