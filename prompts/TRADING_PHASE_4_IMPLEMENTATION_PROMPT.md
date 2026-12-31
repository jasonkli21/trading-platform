# Astra High · Phase 4 implementation

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Implement Phase 4 end to end using [the Phase 4 implementation plan](../docs/TRADING_PHASE_4_IMPLEMENTATION.md). Deliver working software, migration, owner interface, offline scenarios, performance evidence and operating instructions. A separate Astra High session will review and harden the result.

## Establish your baseline

Read applicable instructions, HEAD, status, recent history, README, Makefile and CI. Read the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [operations](../docs/operations.md), [Phase 2 review](../docs/phase-2-review.md), [Phase 3 handoff](../docs/phase-3-status.md) and [Phase 3 review](../docs/phase-3-review.md). Compare the actual checkout with reviewed baseline 81634e824a67e0d90fb8afcb709562a4df283b79. Preserve unrelated work and earlier reviews. Identify affected engine hashes and backup requirements before editing shared modules.

Start with checkpoint zero. The M3 review explicitly held M4 readiness and approved isolated fictional practice. This assignment permits the isolated engineering scope of the plan. Preserve all release holds. Document newer evidence and fix relevant local blockers first. Keep working through the offline scope if connected evidence is unavailable.

Use isolated demo/test databases, private object stores, synthetic data, injected transports, local capture and loopback only for the running system. No owner records, external provider calls, customer secrets, cloud AI, mail, device push, broker operations, billable services or attempts to bypass prior denials. Do not deploy, push or commit unless separately instructed.

## Implement the owner experience

1. Preserve daily and weekly reports, paper decisions, observed ledgers, engine checks and restoration. Add an upgrade from populated 005 and a reproducible fresh install. Test held paths through direct commands, stale workers and workspace changes.
2. Build a bounded IEX-compatible market-data transport, durable event history and fast consumer. The ordinary ten-second worker loop cannot carry the latency objective alone. Exercise actual decoding, database commits, projection and dispatch. Preserve source, venue, revisions, visibility, session and freshness.
3. Deliver the five-minute downside alert and verified filing-revision topic. Implement N05 preferences, quiet hours, cooldown, one interruption per episode, linked corrections, separate expiry and delivery status, a working foreground browser channel and local capture. Keep alerts descriptive and manual. No trading path.
4. Implement shadow evaluation, gap detection, fenced reconnect, same-feed backfill, overflow handling and quarantine. Fail closed if recent data is unavailable. Never blend delayed or daily data into live windows. Verify replay of original knowledge separately from reconstruction of corrected history. No stale catch-up interruptions.
5. Prove G6 with independently computed expectations, adversarial event sequences and the plan's numerical examples. Run the real pipeline under a declared workload. Measure receipt-to-handoff p95 against the strict five-second target, including queue delay. Publish all counts, dropped events and measurement limits. Keep vendor delay and device delivery separate.
6. Make all functionality above reproducible on an existing machine for $0 incremental provider spend. No API key, hosted component or inference should be necessary. Retain the existing optional AI restrictions. A provider key or configuration flag must never lift a release hold.

Choose maintainable implementation details based on evidence. Explain material deviations. Work through failures and finish all independent pieces. Avoid a new platform, strategy redesign or scope beyond M4.

## Verify and hand off

Run focused and broad checks from the plan, including migration and rollback, deterministic offline replay, recovery, schema drift, backend, web, desktop and mobile journeys, and the latency benchmark. Inspect the final diff for secrets, generated files and unrelated changes.

Update README, operations and relevant contracts. Write `docs/phase-4-status.md` with comparison base, worktree scope, exact commands, tests, results, latency distribution, lost or suppressed cases and gate decisions. Distinguish G1–G5, N05, G6 correctness, G6 performance, local practice, connected shadow and external delivery. Leave the independent review report to the next session. Finish with a short reproduction guide, open risks and the baseline the reviewer should use.
