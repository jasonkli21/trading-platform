# Astra Medium · Implement Trading Research Phase 8

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Implement the full [Phase 8 plan](../docs/TRADING_PHASE_8_IMPLEMENTATION.md), both 8A and 8B, in this session. Deliver the backend, persistence, owner interface, recorded model integration, evaluation, local runners, regression coverage and documentation. Sol Medium will independently review and harden the result.

The owner should be able to follow a sales decline through an amendment, inspect the peer denominator, understand why two accounts disagree, and revisit the open question when evidence arrives. A separate strategy note should explain how changing the benchmark changes the conclusion while preserving the insufficient verdict and sealed test.

## Start with the checkout

Read applicable instructions, status, history, README, Makefile, CI, packaging, [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [operations](../docs/operations.md), [Phase 3 review](../docs/phase-3-review.md), [history](../docs/history.md), [strategy conventions](../docs/strategies.md) and [Phase 7 review](../docs/phase-7-review.md). Compare the actual checkout with [b25db44](https://github.com/jasonkli21/trading-platform/commit/b25db44a559f4beb5c07b70f53914896d9012063). Record the real base and pre-existing work. Preserve unrelated changes. Reconcile differences against code and document decisions.

Inspect the identity functions in review, paper, history and strategies before editing any of those packages, their hashed dependencies or the lockfile. Prefer an additive sibling package. Read the original extraction contract, tests, shared ledger and visibility rules before designing the new service. Keep a short P8-00 through P8-09 checklist and update it as each slice works.

## Implement in this order

1. **P8-00 and P8-01.** Capture a populated 010 baseline. Build a dated evidence reader and a deterministic note from a real fictional investigation. Verify one amendment, one late confirmation, one denied item and one old citation before adding model output.
2. **P8-02 through P8-04.** Add the migration, versioned task and provider interfaces, strict validation, shared quota enforcement, durable job and replay. Route Groq and Cloudflare recordings. Keep Gemini and OpenRouter gated and Ollama recording-only. Show a useful accepted proposal, a materially wrong one, a verified cache hit and deterministic fallback. Race the last slot against legacy extraction. Demonstrate conservative recovery after an interrupted dispatch. Finish 8A and proceed directly to 8B.
3. **P8-05.** Implement company, industry, macro, news/event and thesis analysis with distinct calculations and failure cases. Link persistent questions, bounded follow-ups and correction history. Demonstrate one automatic local revisit on a tick, one resolved issue and one remaining conflict. Keep the weekly and historical scenarios separate.
4. **P8-06.** Consume verified Phase 7 studies read-only. Trace the fixed rotation comparison to all controls and a blocked decision. Distinguish observed gaps, exploratory evidence and the sealed search. Show that study state is unchanged.
5. **P8-07 and P8-08.** Complete the API, generated client, owner workflow, labeled evaluation and desktop and mobile journeys. Verify the same evidence with inference off and recorded responses enabled. Score the proposal before fallback. A system that rejects every supported answer fails.
6. **P8-09.** Finish both fresh local scenarios, verify populated upgrade and matched restore, run full checks, inspect the package, update docs and review the complete diff including new files. Fix issues discovered during self-review.

## Operating limits and completion

Keep **$0 incremental service spend**. Use no accounts, keys, paid fallback, downloaded models, running inference services, real provider calls or manual data wiring. After dependency setup, deny external egress. Default inference off. Five analysts share at most two simulated attempts per investigation and ten per rolling day across providers, including the legacy path. Preserve tighter restrictions. Only recorded synthetic traffic is eligible for the model interface. Keep real data, notifications, recommendations, strategy changes, brokers, activation and deployment out of scope. Do not commit, push or deploy.

Run focused tests continuously and the broad verification sequence in the plan. Use disposable databases and private object roots. Never weaken an assertion or alter a fixture to make an unsupported conclusion pass. When a check is blocked, try a safe local substitute and name what remains unverified.

Write `docs/phase-8-status.md` with the actual base, file scope, decisions, exact commands, outcomes, counts, gate verdicts, known gaps and recovery steps. Include a worked citation, before/after quota evidence and evaluation results by analyst. Leave the independent review to Sol Medium. End with the shortest runnable demo commands, what to inspect in both scenarios and any remaining risks. Distinguish a proven offline workflow from unmeasured model quality.
