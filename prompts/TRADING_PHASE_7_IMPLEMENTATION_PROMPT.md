# Astra Medium · Implement Trading Research Phase 7

Work in [jasonkli21/trading-platform](https://github.com/jasonkli21/trading-platform). Implement the complete [Phase 7 plan](../docs/TRADING_PHASE_7_IMPLEMENTATION.md) in this session. Deliver working backend, migrations, owner UI, tests, local runner, safe replay, CI updates and documentation. Sol High will independently review and harden the complete change afterward.

The owner should be able to compare sector rotation with simpler alternatives, inspect the dated evidence and simulated transactions behind a difference, see whether results survive costs and delay, fork a version and reproduce the original study. All results are fictional. A defensible rejection or insufficient result is useful.

## Establish the baseline

Read applicable repository instructions, git status and history, README, Makefile, CI, Docker context, [PRD](../docs/PRD.md), [architecture](../docs/ARCHITECTURE.md), [operations](../docs/operations.md), [history contract](../docs/history.md) and [Phase 6 review](../docs/phase-6-review.md). Inspect the actual code. Compare with reviewed base `d2967f81a8f25a33f20526680d35e8b6a9841c48` and record the starting commit and any uncommitted work. The [successful package job](https://github.com/jasonkli21/trading-platform/actions/runs/53040333771/job/164237957672) covers that base only.

Check the plan against the current repository. Correct concrete mismatches, document why and proceed. Preserve existing work. Keep a short checklist of P7-00 through P7-08 and update it after each verified slice. Use the plan's proposed defaults unless the implementation reveals a better supported choice. Keep old artifacts reproducible. Inspect both history and paper identity functions before changing package contents, core.py or uv.lock.

## Build in order

1. **P7-00 and P7-01.** Reproduce a baseline on disposable local data. Create a sibling strategy package and a narrow pinned-history adapter. Exercise a 33-decision boundary, late amendment, unavailable observed input, future perturbation and replay. Keep strategy inputs separate from the outcome tape.
2. **P7-02 and P7-03.** Define immutable typed versions and pure signal, allocation, constraint and accounting functions. Implement the reference first. Compare actual M2 and new paths by date, order, cost, cash and equity over all six stress cells. Reconcile any difference. Prove the engine handles a fourth asset, combined exposures and a blocked input.
3. **P7-04.** Add the forward migration and durable study lifecycle. Register before computing. Prove duplicate confirmation, lost worker, cancellation, stale publication, budget enforcement, disabled writes and read-only replay. Complete the 7A checkpoint and continue directly into 7B.
4. **P7-05.** Implement all twelve templates in the plan and the two-sleeve blend using the same engine. Each needs a genuine eligible result and meaningful boundary and missing-data tests. Retain the original monthly model and prior workflows.
5. **P7-06.** Run the bounded rotation search through chronological development folds and the reserved 2025 test. Persist selection before test access. Prove no leakage, adequate controls, paired uncertainty, multiple-testing correction, seeded execution stresses, sample limits and sensitivity. Verify the small numerical examples independently.
6. **P7-07 and P7-08.** Complete the Experiments workflow, generated API client, desktop and mobile journeys, one-command local demo and interactive runner. Test a populated 009 upgrade, restore, existing workflow regressions and packaging. Update the operating guide and explain how to reproduce one decision from its evidence.

## Constraints and completion

Keep the full workflow at **$0 incremental service cost** on the existing machine. No accounts, keys, hosted infrastructure, inference, paid fallback, broker or external calls. After dependency setup, use offline local fixtures and approved loopback only. No provider activity during trials or replay. Enforce the existing owner, workspace, rights, quota, private storage and PAPER boundaries across HTTP, CLI and worker paths. No recommendations, external delivery, real holdings, activation or promotion. Do not commit, push, deploy or alter prior reviews.

Run focused tests as you go and the broad checks from the plan against isolated databases. Inspect the complete diff, including untracked files. Fix issues found in self-review. If a check cannot run, try a safe local alternative and name the remaining gap. Never weaken a gate, shorten history selectively or change the data to obtain a favorable result.

Write `docs/phase-7-status.md` with the actual base, file scope, gate-by-gate evidence, exact commands, results and limitations, parity and statistical checks, resource use and recovery instructions. Leave the independent review file to Sol High. End with the shortest working demo commands, what to inspect in Experiments, unresolved risks and any work still incomplete. A plan or a framework alone does not complete Phase 7.
