# Astra High · Phase 6 implementation

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Implement [Phase 6](../docs/TRADING_PHASE_6_IMPLEMENTATION.md) end to end. This is the coding session. Deliver usable software, migrations, local data, owner UI, tests, reproducible commands and documentation. A separate Astra High session will review and harden the result.

**Owner outcome.** I can choose a historical date, see who belonged to the universe then, inspect financial and market metrics using only eligible evidence, compare an amendment against the earlier view, freeze a dataset and replay the existing paper experiment. The entire demonstration must work at $0 incremental provider spend, with no external accounts or manual wiring.

## Establish the baseline

Read applicable repository instructions, git status, HEAD, recent history, README, Makefile, Dockerfile and CI. Inspect the actual source. Read the plan, [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [operations](../docs/operations.md), [Phase 5 handoff](../docs/phase-5-status.md) and [review](../docs/phase-5-review.md). Reconcile newer changes against reviewed baseline 9674e1d5d597ac0f820c617e6816b2a5cc50e73f. The [subsequent CI job](https://github.com/jasonkli21/trading-platform/actions/runs/53003602561/job/164115651623) passed the previously unverified image check. Preserve it. Keep unrelated work and prior reviews intact.

Capture a populated schema 008 baseline, matched source, uv.lock and private objects. Check the effect of dependency and shared-module edits on engine identity before coding. Preserve the sealed provider demo. Use a separate history workspace. Never weaken hashes, origin checks, confirmation, source permissions, coverage rules or release holds to make the demo pass.

## Build in verified slices

Use P6-00 through P6-08 in the plan as the acceptance map. Determine the smallest sound implementation, keep calculations independently testable and explain material departures. Work through all independent pieces without pausing for routine decisions.

1. Build the historical store and a single source-to-screen revision path. Prove distinct economic and knowledge time, durable cutoff selection, pending amendments, withdrawals and the separation of observed, reconstructed and latest modes.
2. Implement bounded range planning, incremental sync, recovery and historical instrument identity. Ingest through actual Phase 5 boundaries using fictional responses and local files. Preserve the provider ledger, caps and sealed proof. Exercise truncation, conflicting duplicates, stale leases, ticker reuse and delisting.
3. Implement the market, corporate action, financial statement and macro calculations. Verify the numerical examples independently. Validate non-calendar fiscal quarters, missing inputs, revised comparatives, units, payment dates, vintage windows and denominator coverage.
4. Build the Phase 7 reader with a cutoff per historical decision. Freeze immutable snapshots with evidence references. Prove replay on a read-only connection and compare repaired incremental results against an independent clean build. Show that changing later data leaves prior rows intact.
5. Deliver a real UI and CLI. Generate the bounded multi-year corpus. Preview and confirm a compatible fictional triple through the existing M2 path. Run and replay a trial without changing strategy rules or promoting it.
6. Update package allowlists, migration and image checks, schema, verification, backup/restore and operating guidance. Keep the prior demos running independently. Exercise desktop and phone journeys.

## Boundaries and handoff

Use disposable local databases, private object roots, fake identities and controlled loopback peers only. Keep external egress denial active during runtime verification. Do not contact live providers, request credentials, handle personal portfolios, call models, send notifications, trade, pay, provision, deploy, commit or push unless separately instructed. No missing key or external entitlement should block offline engineering. Leave live activation held.

Run focused and broad tests from the plan. Inspect the final diff including new files, generated contract changes and packaging. Record actual outcomes, failures and unavailable checks in `docs/phase-6-status.md`. Include exact replay steps, P6 and inherited G1–G6 verdicts, the Phase 7 reader contract, resource measurements and remaining risks. Update README and operations. Leave `docs/phase-6-review.md` to the independent reviewer.

Finish with the comparison base, a short offline walkthrough, what the tests established, what still needs verification and any issue the reviewer should reproduce independently.
