# Astra High · Independent Phase 3 review and hardening

Use a fresh session in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Independently evaluate the Phase 3 implementation, reproduce consequential problems, fix them in scope and verify the hardened result. You have discretion over the review method. Follow evidence beyond this prompt. An unexpected risk is more valuable than a completed checklist.

## Form your own view first

Read applicable instructions and inspect HEAD, history, staged, unstaged and relevant untracked files. Identify the real pre-implementation base. The reviewed M2 reference is 184487907f8934e45b4800dce34fc01cd65a4ee3. Include the whole Phase 3 change even if it spans commits or remains uncommitted. Preserve unrelated work.

Start from the [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [prior review](../docs/phase-2-review.md) and the running product. Write down your own invariants, highest-risk failure hypotheses and at least one original adversarial experiment before relying on the [plan](../docs/TRADING_PHASE_3_IMPLEMENTATION.md) or implementation handoff. Then reconcile those documents, `docs/phase-3-status.md`, actual code, tests and behavior. Challenge the plan itself where appropriate.

**Central question.** Could the owner walk away with a confident but false explanation of what was known, what happened, what it cost or how much money a choice made?

## Suggested probes, open to expansion

- Reconstruct an issue from raw synthetic evidence without using the production renderer as your oracle. Move a commit across the cutoff, introduce a later amendment, duplicate a source under another name or alter universe membership. Can an old view gain knowledge? Does an unresolved conflict survive a persuasive model answer?
- Test the product with no keys and outbound provider access denied. Inspect actual outbound payloads through fakes. Attack citation binding, units, injection, retention and model cache isolation. Race two workers for the last free slot, kill one after dispatch and retry across a reset. Could any path spend money, send private data or stall the brief?
- Derive balances independently from raw executions. Challenge matching with a reordered overlapping batch, stale confirmation, reversal, split, missing fee, unmatched transfer or partial cancellation. Look for misleading denominators, hidden cash differences, double-counted counterfactuals and selection bias. Invent a financial case outside the supplied examples.
- Simulate lost acknowledgment, duplicate execution, cancellation out of order and unknown sandbox identity. Can a retry create a second intent? Can a changed workspace, direct command or worker escape the hold? Confirm that no production order capability exists.
- Inspect a mobile weekly issue as a skeptical owner. Test late Saturday recovery, daylight saving changes, quiet versus incomplete information and correction links. Check the migration on populated 004 data, restore and replay, daily idempotency, old engine compatibility and M2 economic invariants. Investigate other code paths you judge more consequential.

## Fix, verify and report

Use disposable workspaces, synthetic imports, fake transports and local capture exclusively. Do not contact external providers, use owner data, submit external orders, send mail, purchase, deploy, push or commit unless separately instructed. Preserve the M2 hold. This review covers isolated engineering. Missing external proof remains unverified.

Prioritize impact and reproducibility. Add regression tests, make safe root-cause fixes and rerun focused and broad checks. Inspect the final diff. Avoid unrelated redesign. If a finding needs an irreversible choice, document the evidence and finish independent fixes. If no major issues surface, explain what you tried and what evidence would change your verdict.

Write `docs/phase-3-review.md` with exact scope, methods, original probes, severity-ranked findings, code locations, before/after evidence, fixes, commands, test results and unresolved risks. Correct misleading operational guidance. Give separate verdicts for G1–G4, G5 by R06/R07/N04/D06/E04, isolated use, connected research, cloud AI, real observations, external paper and M4 readiness. Distinguish local proof from provider verification. Finish with the single most important remaining risk and the evidence needed to resolve it.
