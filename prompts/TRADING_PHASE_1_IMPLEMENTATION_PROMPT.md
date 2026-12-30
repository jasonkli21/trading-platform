# Astra High · Phase 1 implementation

Work in the Trading Research repository. Own the complete implementation of Phase 1, including running it, inspecting it, fixing problems and documenting what you verified. Start by inspecting the checkout, applicable repository instructions, current changes and existing automation. Preserve unrelated work. If only the bootstrap documents exist, scaffold the application in this repository.

Read `README.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md` and `docs/TRADING_PHASE_1_IMPLEMENTATION.md`. Use the PRD for user-visible requirements, the architecture for durable boundaries and the implementation plan for sequencing and acceptance examples. Use independent judgment to improve weak assumptions, fill in missing product and technical decisions, and simplify unnecessary complexity. Document consequential departures and update affected tests and documentation.

**Ship M1 in this session.** The owner should be able to configure a question, leave the application running, see new evidence before a report is due, receive a private scheduled brief and trace a correction back to the original evidence. Cover R01–R05, N01–N03 and gates G1 and G2. Complete the implementation beyond the initial scaffold and demo.

1. Build the local application, real PostgreSQL migrations, worker, test setup and credential-free synthetic demo. Use the same domain code in demo and connected operation.
2. Prove the dated filing example end to end. A newly received fact is pending, verification produces −10%, a repeat creates no duplicate and an amendment changes the latest result to +2%. Replay the original report offline. Investigations must run while the report job is disabled.
3. Implement read-only SEC filing and daily ETF price ingestion, durable scheduling, source health, peer follow-up, as-of snapshots, a private inbox and optional verified-owner email with safe local capture. Handle delayed facts, stale data, retries, worker crashes and ambiguous delivery.
4. Build polished, responsive Today, Research and Settings pages. Use the running app as an owner would. Inspect desktop and mobile layouts, first-run setup, errors, source drill-down, corrections and keyboard navigation. Correct awkward workflows and misleading states.
5. Complete operational safeguards, deployment configuration, observability, backup and isolated recovery, CI and accurate operating instructions. Exercise concurrency and replay against real PostgreSQL. Run the relevant tests, type checks, lint and production builds. Revisit the implementation critically and fix issues before handing off.

Keep the design maintainable and proportionate. Use small domain boundaries, descriptive names and comments that explain tricky invariants. Prefer tests that can expose actual defects. Keep the supported research method deterministic. Leave later-phase portfolio, trading, AI investigation, weekly synthesis and streaming features out of scope.

Use authorized read-only provider checks when available. Keep real notifications disabled during development and testing. Do not deploy, provision paid resources, change external accounts, push changes or place orders as part of this task. If a credential or external capability is missing, complete all independent work, exercise the adapter locally and clearly identify the unverified live check.

Update the README and write `docs/phase-1-status.md` with exact commands, setup, walkthrough, evidence per requirement, gate status, decisions and remaining risks. Finish with a concise summary of what works, what you actually ran and what remains unverified. Leave a coherent checkout ready for independent review.
