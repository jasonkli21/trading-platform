# Astra High · Independent Phase 4 review and hardening

Use a fresh session in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Assess the Phase 4 change independently, reproduce important defects, fix them in scope and verify the hardened result. You own the review method. Follow surprising evidence beyond these suggestions, challenge the design and spend effort where failure would most mislead the owner.

## Start independently

Read applicable instructions. Inspect HEAD, recent history, staged, unstaged and relevant untracked changes. Identify the actual pre-implementation base. The reviewed M3 reference is 81634e824a67e0d90fb8afcb709562a4df283b79. Include all implementation and follow-up commits, migrations, packaging and working-tree changes. Preserve unrelated edits.

Begin with the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [Phase 3 review](../docs/phase-3-review.md) and running product. Write down the invariants you expect, your highest-risk hypotheses and at least one original experiment before relying on the [implementation plan](../docs/TRADING_PHASE_4_IMPLEMENTATION.md), `docs/phase-4-status.md` or the author's tests. Then reconcile the intended experience with actual behavior.

**Central question.** Could an owner be interrupted by a false or stale event, miss a real one, or believe a silent or delayed feed is healthy while every dashboard and test looks green?

## Possible lines of inquiry

- **Truth over time.** Hand-derive crossings from an independent synthetic tape. Change an earlier denominator, introduce a correction that restores the original value, then deliver an old duplicate. Compare what was knowable at each receipt with the repaired series. Can the same defect fool both incremental and batch code? Try to make the verifier fail on purpose.
- **Missing evidence.** Distinguish no qualifying trade, halt, heartbeat loss, unauthorized recent history and an incomplete second page. Interrupt a backfill with a new arrival, buffer overflow or collector takeover. Can a stale worker resume push? Can apparent agreement hide a missing source revision? Check unrelated symbols too.
- **Delivery.** Crash between commit and handoff, lose the acknowledgment, replay a browser cursor, reopen a hidden tab and revoke permission while delivery is queued. Explore early closes, DST, exact expiry, correction during cooldown, duplicate suppression and a permanently active condition. Try to turn an existing daily email preference into an unintended immediate send using fakes only.
- **Performance.** Build your own denominator. Trace from actual frame receipt to receiver acceptance. Look for omitted validation, queue time, hidden retries, accelerated clocks, dropped slow samples or a benchmark that bypasses persistence. Independently calculate p95. Test a burst during report work. Explain whether a five-second claim is warranted and which latency it describes.
- **Cost, isolation and regressions.** Run with no provider keys and external traffic denied. Inspect effective permissions, quotas, credentials, payloads, resource bounds and changes to shared workers. Challenge the $0 claim. Check populated 005 upgrade, rollback, engine compatibility, old corrections, weekly cutoffs, M2 accounting and M3 attribution. Evaluate mobile clarity, accessibility and whether the owner understands the limits of IEX and foreground delivery.

These are prompts for investigation. Add, replace or reprioritize them as the evidence warrants. Look for simplifications that improve correctness and maintainability.

## Correct and report

Use disposable workspaces, fictional inputs, loopback and local capture. No owner data, external market or model calls, real notifications, broker requests, spending, deployment, push or commit unless separately instructed. Respect the inherited release hold. Missing live evidence stays unverified.

Prioritize by impact and reproducibility. Capture failures before fixing them, add regression coverage, make durable in-scope corrections and rerun focused and broad checks. Re-measure performance after consequential fixes. Inspect the final diff. Avoid unrelated redesign. If a material decision remains blocked, complete independent repairs and identify the evidence needed. A clean finding is acceptable when supported by meaningful tests.

Write `docs/phase-4-review.md` covering exact revision range and working state, independent methods, severity-ranked findings with locations and before/after evidence, fixes, commands, performance counts, limitations and remaining risks. Correct misleading current operating guidance without rewriting prior reviews. Give separate verdicts for G1–G5 regressions, N05, G6 parity and recovery, G6 latency, local use, connected shadow, external delivery and inherited holds. End with the most consequential remaining uncertainty and how to resolve it.
