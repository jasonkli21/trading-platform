# Astra Medium · Phase 5 implementation

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Implement [Phase 5](../docs/TRADING_PHASE_5_IMPLEMENTATION.md) through P5-07. This is the coding session. A fresh Astra Medium session will independently review and harden the result.

**Goal.** Implement the actual provider clients and their application integrations now. The owner should be able to test the whole workflow without registering accounts, supplying secrets, paying for services or manually setting up external infrastructure. Leave all operational activation for a later authorized session.

## Begin with the repository

1. Inspect applicable instructions, git status, HEAD, staged and untracked work, README, Makefile, Dockerfile and CI. Reference baseline 3c8a73344cec1ed13b826858474bd3f6f13944c4. Account for newer fixes and preserve unrelated files.
2. Read the plan in full, [Phase 4 review](../docs/phase-4-review.md), [operations](../docs/operations.md) and relevant [architecture](../docs/ARCHITECTURE.md) and [PRD](../docs/PRD.md) sections. Inspect the code, especially existing M1 clients, M2 History and engine identity, M3 review identity and M4 wire and recovery contracts.
3. Start with the failed [packaged image check](https://github.com/jasonkli21/trading-platform/actions/runs/52908500652/job/163799996580). Check .dockerignore against the actual package layout. Fix the missing app.stream import and cover new runtime modules without broadening the build context to secrets or bypassing CI.
4. Use disposable databases and private object roots. Capture a populated 007 baseline and the matching checkout and lockfile before changing dependencies. Do not retag historical hashes or reset an existing workspace to make a migration pass.

## Work in small, verified slices

Treat the plan's P5 IDs as your checklist. Complete a slice, run focused checks, fix failures and update `docs/phase-5-status.md` before advancing. Maintain enough context there to resume after compaction. Continue through all independent work without waiting for intermediate approvals.

| ID | Deliverable |
| --- | --- |
| P5-00 | Inherited packaging regression and upgrade baseline |
| P5-01 | Typed capability registry, profiles, safe diagnostics and dispatch controls |
| P5-02 | Durable quotas, denial, retry, cache, provenance and health |
| P5-03 | Existing SEC and Tiingo integrations through local HTTP protocol tests and dated application results |
| P5-04 | Alpaca market-data REST and WebSocket clients, local socket exchanges, M4 crossing, revision and gap recovery |
| P5-05 | FRED observations, pagination, missing values, vintage-aware inspection and redaction |
| P5-06 | CSV, JSON and Parquet readers, canonical preview and idempotent confirmation through the paper dataset workflow |
| P5-07 | Settings, CLI, reproducible offline demo, broad regression, package verification and documentation |

Use one complete working path to establish shared abstractions. Test the same production request construction, transport and parser against controlled local peers. Demonstrate a real downstream consumer for each capability. Avoid production clients that return fixture results, silent stubs, duplicated accounting, assumed entitlements or fixture-only fields masquerading as external evidence.

## Boundaries

Preserve all existing release holds. External credentials are unnecessary. Use fake identities, synthetic data, loopback and local capture only for runtime checks. Keep network denial tests intact. No external provider calls, live smoke commands, trading endpoints, personal files, real mail or push, paid use, deployments, repository pushes or commits unless separately instructed. Do not bypass a denied action. An unavailable external service is an expected operating state.

The current default is offline. Strict-free and budgeted behavior must be testable against simulated policies while external dispatch stays held. Missing evidence, permissions, quota or budget must fail closed. Credentials alone must never activate a provider. Preserve the old M1 controls. Treat all other phases as out of scope except necessary compatibility work.

## Finish

Run focused and broad verification from the plan. Include generated schema stability, existing desktop and mobile journeys, clean install, upgrade, restore, offline replay, secret-leak checks and runtime image verification where available. Document unavailable checks accurately. Review the full diff and keep all new files visible to the independent reviewer.

Finish the status document with P5 verdicts, exact commands and counts, reproducible examples, package evidence, remaining limitations and separate engineering versus activation decisions. Update current README and operations. Leave `docs/phase-5-review.md` to the reviewer. End your response with the comparison base, how to try the local demo, what passed and the most important unresolved issue.
