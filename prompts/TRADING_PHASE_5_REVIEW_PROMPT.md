# Astra Medium · Independent Phase 5 review and hardening

Use a fresh session in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Independently evaluate the Phase 5 implementation, reproduce significant defects, correct them in scope and verify the hardened result. Choose your methods. Follow unexpected evidence beyond the suggested probes and challenge the plan when warranted.

**Central question.** If the owner eventually supplied credentials, would these clients obtain and preserve the right evidence within the approved limits, or could reassuring local results conceal incomplete data, false provenance, a billing risk or an unusable integration?

## Form an independent view

Inspect instructions, history, status, staged, unstaged and relevant untracked work. Identify the actual pre-implementation base. The reviewed Phase 4 reference is 3c8a73344cec1ed13b826858474bd3f6f13944c4. Include all integration commits, dependency and packaging changes, UI, migrations, CI, tests and working-tree repairs. Preserve unrelated edits.

Start with the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [Phase 4 review](../docs/phase-4-review.md), current code and running application. Record your highest-risk hypotheses and at least one original experiment before relying on the [Phase 5 plan](../docs/TRADING_PHASE_5_IMPLEMENTATION.md) or `docs/phase-5-status.md`. Then compare those claims with your observations. Prioritize consequences over checklist completion.

## Suggested investigations

- **What ships?** The preceding [CI run](https://github.com/jasonkli21/trading-platform/actions/runs/52908500652/job/163799996580) passed application tests and failed to import app.stream from Docker. Check a clean source inventory, ignore patterns, final image, locked runtime dependencies and offline imports. Look for missing untracked code and accidental inclusion of local files.
- **Are the clients real?** Trace a request from application intent to a local HTTP or WebSocket peer and back into a dated result. Write an independent peer or fixture for the riskiest path. Inspect the actual requests. Can the test pass while the client is disconnected or skipping production serialization? Try a wire response without the synthetic feed metadata or confirmed-empty fields.
- **Can a disabled provider call out or spend?** Race two workers for the last quota slot, expire policy during a wait, restart after dispatch and try a stale lease. Inspect retry, reconnect, direct CLI, cache hits and older worker paths. Challenge paid-capable accounts, conflicting profiles and shared limits. Put unique dummy secrets into FRED queries, headers, WebSocket auth and failures. Look for leaks in logs, manifests, caches and UI.
- **Can missing data look complete?** Change a comparative SEC fact, delay an amendment, mix adjustment bases, deny a later page, repeat a cursor or supply a missing minute. Verify a healthy source continues. Challenge wrong-feed recovery and independence of the reference. Test whether a late macro revision can appear before it was observed.
- **Does offline input preserve meaning?** Compare independently written CSV, JSON and Parquet versions. Try a stale preview, scaled decimal, conflicting duplicate, invalid session, missing dividend payment or truncated batch. Can a failed import leave a tradable-looking dataset? Inspect old M2 and M3 outputs after the lockfile changes.
- **Would the owner know the limits?** Inspect Settings and CLI with no keys, stale cache, an outage and a simulated success. Check whether the distinction between local proof and external readiness is obvious. Test the narrow mobile view and a fresh user walkthrough.

These are starting points. Replace or expand them if you identify more consequential defects. Look for unnecessary complexity and practical obstacles to future wiring.

## Correct and verify

Use isolated disposable workspaces, local mock servers, fake credentials and fictional inputs. Keep outbound denial. No real provider smoke, third-party calls, customer data, paid services, broker action, mail, push, deployment, commit or push unless separately instructed. Missing external credentials are expected. Preserve earlier operational holds.

Capture a failure before changing it where feasible. Add regression coverage, fix the root cause, rerun affected checks and broad regressions, and inspect the final diff. Avoid unrelated rewrites. If an issue genuinely requires an irreversible decision or external access, explain it and complete the remaining local work.

Write `docs/phase-5-review.md` with scope and baseline, original probes, evidence, severity and owner impact, code locations, before/after outcomes, fixes, test counts, incomplete checks and residual risk. Correct misleading current guidance. Give separate verdicts for P5-00 through P5-07, G1–G6 regressions, packaged runtime, local use, each provider's external readiness and actual activation. If no significant defect remains, state what you tested and what the tests cannot establish. End with the most important remaining uncertainty and the evidence needed to resolve it.
