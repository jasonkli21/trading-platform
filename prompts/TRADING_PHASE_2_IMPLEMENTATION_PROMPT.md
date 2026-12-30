# Astra High · Phase 2 implementation

Implement M2 of Trading Research in `jasonkli21/trading-platform`. Own the complete delivery, including code, migrations, web UX, tests, operational checks and documentation. Read the repository instructions and inspect HEAD, branch, current changes and CI. Preserve unrelated work. The plan was prepared against combined Phase 1 commit `7a52755`. Adapt to newer work without resetting the tree.

Read `README.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/phase-1-status.md`, `docs/phase-1-review.md`, `docs/operations.md` and `docs/TRADING_PHASE_2_IMPLEMENTATION.md`. Follow the PRD's D01–D05, E01–E03 and E05 and gates G3/G4. Use independent judgment to improve weak assumptions, resolve edge cases and simplify the implementation. Explain consequential choices and test them. Proceed through implementation and verification in this session.

**Handle the inherited hold explicitly.** The M1 reviewer held Phase 2 pending G1 and connected cutoff/recovery evidence. Check for newer evidence, reproduce the local baseline and perform authorized read-only SEC and Tiingo checks when available in an isolated environment. If those gates remain open, keep connected M2 operations and real-holdings proposals disabled. Complete the isolated local implementation, including the real import, simulation and review code paths using controlled inputs. Never substitute fixtures for live proof. Record the distinction in the handoff.

Build the following connected user journeys within the existing application.

1. Import and review a dated snapshot or create a fictional portfolio. Register an immutable monthly trend experiment with two fixed alternatives. Supply a usable long-history dataset import and deterministic demo. The M1 14-day window cannot supply ten month-ends.
2. Reproduce the plan's $50,000 example through the real domain, database, API and UI. Show the original target, feasible cost-aware amount and funding. Support all choices, expiration, correction, stale-input and concurrency behavior. No review action can record a real fill.
3. Run historical and forward paper evaluation with five independent ledger paths, comparable flows, declared timing, corporate actions, costs, sensitivity analysis and an offline replay that actually recomputes results. Verify eligibility at the original cutoff. Protect against later revisions and unconfirmed transactions.
4. Complete Decisions, Experiments and Portfolio, integrate Today, keep M1 usable, regenerate the typed client and inspect the running desktop and mobile experience. Improve any workflow that is confusing, overly dense or misleading.
5. Harden migrations from populated revision 003, worker recovery, authorization, idempotency, private storage, restore and regression protection. Keep the scheduler responsive. Use clear modules, comments for subtle invariants and focused tests with independently calculated expectations.

Exercise the actual PostgreSQL, browser, build, lint, type, schema, replay and restore paths. Fix defects and rerun affected suites. Use disposable workspaces. Avoid real mail, broker access, external changes, deployment, credential disclosure or pushes. Actual trade imports, broker simulation, AI research and streaming belong to later phases.

Update the README and operations guide. Write `docs/phase-2-status.md` with exact reproduction commands, design decisions, test evidence by requirement, gate verdicts and remaining risks. Distinguish completed work from unavailable checks. Summarize the owner walkthrough and what the fresh reviewer should independently verify.
