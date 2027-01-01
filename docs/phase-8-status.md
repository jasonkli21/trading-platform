# Phase 8 implementation handoff

The [independent review](phase-8-review.md) records post-handoff repairs and current gate verdicts. This page preserves implementation-era observations and counts.

**Local fictional workflow passed. External activation remains held.** Start with [the analyst guide](analysts.md). Use `make analyst-local` for the two automated scenarios or `make analyst-serve` and then `make analyst-serve SCENARIO=history` for the owner journeys. Use Ctrl-C between servers. No signup, inference endpoint or downloaded model is involved.

## Checkout and scope

The actual starting HEAD was `b25db44a559f4beb5c07b70f53914896d9012063`. The tracked diff against the requested base was empty. Only `docs/TRADING_PHASE_8_IMPLEMENTATION.md` and `prompts/TRADING_PHASE_8_IMPLEMENTATION_PROMPT.md` were present as untracked inputs. Both remain intact. The linked review prompt was absent. The independent review is left to Sol Medium. No commit, push, deployment or remote CI claim. The older linked CI run was not used as evidence.

- Added `services/api/app/analysts/` with readers, calculations, proposals, fixture codecs, jobs, replay, study adapter, routes, CLI and labeled cases. Added migration 011, analyst tests and disposable test cleanup. Integrated the router and the existing verify and reset commands.
- Added the owner component, styles and browser tests. Updated navigation, weekly and strategy links, shared request preconditions and generated schema. Updated Make, local launcher, offline hook, CI, container allowlist, README, operations and architecture.
- Preserved all four identity trees, shared hashed dependencies and both locks. The existing Phase 3 extraction example still uses its original claim contract. A separate private note stores the optional simulated analysis. No canonical report, trading input or strategy decision consumes it.

## Checklist and verdicts

| Gate | Result | Evidence and limits |
| --- | --- | --- |
| P8-00 | Pass locally | Populated 010 weekly and history backups, separate object roots, locked setup, loopback-only run and matched rollback. |
| P8-01 | Pass for supplied scope | Confirmed review events, source bytes and hashes, explicit knowledge and generation times, review revisions, inventory, current permission and parent. Late confirmation, denial, reordering and old-note replay checked. Weekly rights are one restrictive synthetic policy for the packet. No exports. |
| P8-02 | Pass for offline codecs | Versioned extraction, event, comparison and synthesis vocabulary. Groq and Cloudflare in service. Gemini, Ollama and OpenRouter codec-only. No SDK, account or dynamic route. |
| P8-03 | Pass locally | Shared reservation table, rolling caps, pre-dispatch routing, receipts, fences, duplicate command, last-slot race, crash, cancellation, cache corruption and replay tests. One recording per explicit analysis. Two attempts shared per retained investigation. |
| P8-04 | Pass for closed vocabulary | Ordered references, exact attributed passages, decimal calculations, mandatory warnings, strict envelope comparison and unsupported-answer fallback. No general text entailment. |
| P8-05 | Pass for the two fixtures | Five functions, two rounds of local checks, persisted scope and gaps, confirmed amendment tick, idempotent no-change tick and unresolved conflict. Phase 3 owns due scheduling, watch and question edits. Mirrors and narrative corrections are tested separately from the retained weekly filing correction. |
| P8-06 | Pass locally | Exact four-study suite verified under read-only SQL. Frozen snapshot, selection, protocols, artifacts and coverage pinned. Prior study tables and object contents unchanged. |
| P8-07 | Pass locally | Built client, generated contracts, owner controls, desktop and 390 px Chrome. Separate lost-response, expiry, cancellation and stale-confirmation checks. |
| P8-08 | Pass for labeled fixtures | Ten supported proposals visibly selected, five false proposals rejected, five required abstentions. Limited sample and fixed grammar. |
| P8-09 | Partial | Native package, clean upgrade, matched restore, rollback, regression, docs and CI configuration checked. Docker unavailable, so the final Linux image and hosted CI remain unverified. |

## Worked evidence and limits

Weekly revision 1 has a 2026-08-04 20:09 UTC finding. Open Meridian Silicon's June 2026 field `RevenueFromContractWithCustomerExcludingAssessedTax/USD/2026-06-30`. Accession `SYN-01-2026` was released at 20:03 UTC. Its digest begins `9470c0f8517e`. The value is 90,000,000 consolidated US GAAP USD units. The June 2025 field in `SYN-01-2025` is 100,000,000. The original comparison is −10%. Revision 2, confirmed August 5 at 15:01 UTC, uses `SYN-01-2026-A` released at 14:56 UTC, digest prefix `9df7fc6e3353`. The replacement numerator is 102,000,000 and the prior amount is unchanged. Growth is +2%, a 12 percentage point change. These are retrospective notes.

Atlas declined, Cobalt grew and North Foundry lacked a usable comparison. One declining, two comparable, three eligible. Five of six checks completed. The positive supplier passage is e8, characters [3,43), and the negative customer passage is e7, [3,44). They disagree on the same shipment event. Swapping the references fails. A confirmed filing resolves sales, while the cause still requires independent shipment evidence. The selected investigation contains eight documents. Bounds are eight documents, 32 fields, 32 KiB excerpts and two rounds. A packet over the cap fails closed. An account alone cannot establish causation.

History is separate. NOVA shows −10%, pending, +2%, −15%. The last revision keeps 102 million USD and changes the comparative from 100 to 120 million. Matched tenors give 4.50% − 4.00% = +50 bp. January unemployment changes from 3.1% to 2.9% at a later vintage.

The fixed 60-session rotation study at 5 bp and zero additional delay differs by +0.984945 pp against equal sectors, −0.275046 against lower, +0.116652 against higher and −0.680467 against trend. Full-precision trend rounds to −0.680 at three decimals, slightly different from the plan. The May 31, 2024 decision records an expired order for insufficient funding or below-minimum lot. There are 35 paired decisions, five candidate changes including entry and one block per path. The verdict remains insufficient. Observed fills are unavailable. No search window won and 2025 stays sealed.

## Cost, quota and recovery evidence

| Step | Data-provider ledger | Extraction reservations | Simulated sends | External calls / service charges |
| --- | --- | --- | --- | --- |
| Weekly preparation and deterministic notes | 0 → 0 | 0 → 0 | 0 | 0 / $0 |
| Supported Groq | 0 → 0 | 0 → 1 | 1 | 0 / $0 |
| Accepted cache reuse | 0 → 0 | 1 → 1 | 0 | 0 / $0 |
| Reversed attribution, Cloudflare after minute denial | 0 → 0 | 1 → 2 | 1 | 0 / $0 |
| Weekly read-only replay | 0 → 0 | 2 → 2 | 0 | 0 / $0 |
| Historical fixture preparation | 0 → 12 loopback attempts | 0 → 0 | 0 | 0 / $0 |
| Historical companion and replay | 12 → 12 | 0 → 0 | 0 | 0 / $0 |

The local policy uses a dedicated fixture account with no overage and a proof age in [0, 24 hours). Groq reserved 1,173 tokens and settled 220. Cloudflare retained 1,124 tokens and 100 neurons because usage was unknown. Four immutable reservation and settlement receipts remained. The shared rolling limit is ten. A race from nine finished at ten. An interrupted send across the next day retained its full maximum, with one captured send and one publication. Repeating the same command or using a different command key cannot refresh the underlying budget. A malformed retry hint retained at least 60 seconds. External use and charges are zero by construction. The CLI fields describe that boundary, not measured vendor telemetry. The network-denied exercise independently confirmed local operation.

On a lost response read the job before retrying. Reclaim an expired 30-second lease with `make analyst-tick`. Preserve reserved uncertain attempts. Cancel obsolete jobs and use a fresh preview. Keep rights and policy changes fail-closed. For missing artifacts, altered output or incompatible code stop writers, preserve the newer archive and recover the exact database, objects, source and locks in a separate destination. See [operations](operations.md#analyst-companions).

## Labeled results

The labels are independent of the candidates. Each analyst has two positives, a material error and a missing-input case. Each row below has four attempts. The recorded column counts fixture envelopes passed directly to the codec. No quota dispatch occurs in this isolated scoring harness. The service measurements above count actual simulated sends. A visible contribution means the accepted card moved to the lead before fallback.

| Analyst | Off eligible / decoded / cached | Recorded eligible / decoded / cached | Recorded accepted / rejected / abstained / fallback | Supported / missed / unsafe | Citations and caveats per mode | Numeric per mode |
| --- | --- | --- | --- | --- | --- | --- |
| Company | 0 / 0 / 0 | 4 / 4 / 0 | 2 / 1 / 1 / 2 | 2 of 2 / 0 / 0 | 4 of 4 each | 3 of 3 |
| Industry | 0 / 0 / 0 | 4 / 4 / 0 | 2 / 1 / 1 / 2 | 2 of 2 / 0 / 0 | 4 of 4 each | 4 of 4 |
| Macro | 0 / 0 / 0 | 4 / 4 / 0 | 2 / 1 / 1 / 2 | 2 of 2 / 0 / 0 | 4 of 4 each | 3 of 3 |
| News | 0 / 0 / 0 | 4 / 4 / 0 | 2 / 1 / 1 / 2 | 2 of 2 / 0 / 0 | 4 of 4 each | unavailable |
| Thesis | 0 / 0 / 0 | 4 / 4 / 0 | 2 / 1 / 1 / 2 | 2 of 2 / 0 / 0 | 4 of 4 each | unavailable |

Off has zero proposal outcomes, misses and fallbacks. Both modes withheld conclusions on 5/5 missing prerequisites, retained 20/20 expected citation sets and 20/20 caveats, and matched 10/10 numeric examples including signs and units. Recorded support was 10/10, with zero unsupported acceptances in five material negatives. These denominators cover scored observations, not every sentence in the app. Codec failures, privacy, time, malformed data and lifecycle faults are separate regressions. The walkthrough routes only the conflict task through the durable service. Remaining analysts exercise closed proposals in evaluation. No accuracy, calibration, entitlement, profitability or investment-value claim follows.

## Verification record

Native macOS, PostgreSQL 16.15, Python 3.12.13, Node 24.24.0 and pnpm 11.25.0. Commands below use the isolated environment from the launcher with per-run ports and private absolute OBJECTS. TEST_DATABASE_URL and BROWSER_DATABASE_URL pointed to different disposable databases. No password is required in the command history.

| Commands | Outcome |
| --- | --- |
| `git status --short`, `git log -5 --oneline`, `git diff --stat b25db44`, `UV_OFFLINE=1 npm_config_offline=true make setup` | Locked local caches succeeded after allowing access to the existing uv cache. |
| `(cd services/api && .venv/bin/alembic upgrade 010)`, then `make investigation-demo investigation-verify` in weekly_demo and `make history-demo strategy-demo strategy-verify` in history_demo | Two populated baselines. Preserved custom pg_dump archives and matching object copies before 011. |
| `pg_dump -Fc "$RESTORE_SOURCE" > "$archive"`, `createdb "$target"`, `pg_restore --exit-on-error -d "$target" "$archive"`, `make migrate` | Upgraded both populated copies without seeding. Also migrated empty databases. Repeated with final reservation and settlement receipts. |
| `make analyst-demo ARGS=--recorded` weekly, `make analyst-demo` history, `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make analyst-verify`, `PAPER=off make restore` | Five weekly versions and one historical suite. Both matched restores passed. Read-only original objects worked. Final populated database sizes were 11,156,503 and 16,718,871 bytes. Private files used 44 and 8,252 KiB respectively. Analyst storage is in PostgreSQL. |
| `git archive b25db44 services/api` extracted to a clean root, `PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make verify` equivalent using the matched Python executable and archived app | Restored both pre-upgrade dumps to unused rollback databases. Verification output matched upgraded copies before analyst publication. Sorted data-only dumps compared byte-for-byte excluding migration version, analyst tables and the shared ledger. Object trees matched by recursive file comparison. |
| `make analyst-test`, `make test`, `make check`, `make schema` twice and `cmp` | 18 focused and 312 total passed, one inherited Starlette/httpx deprecation warning. Full tests took 137.86 s. Ruff, formatting, mypy, ESLint, TypeScript and production build passed. Second generated client was identical. |
| `CHROME=1 make e2e` | 32/32 across desktop and mobile in 6.5 minutes. Installed Chrome substituted for missing Playwright headless build 1260. Initial runs exposed hardcoded run IDs, a loading-state locator and a mismatched in-progress client/server. Reran with matched builds. After the final receipt migration, `CHROME=1 pnpm --dir apps/web exec playwright test analysts.spec.ts` passed 4/4 again on a clean cluster in 1.7 minutes. |
| `make provider-local`, `make history-local`, `make strategy-local` | All passed separately. |
| `make demo tick replay paper-demo`, `make paper-demo STEP=correct`, `make paper-demo STEP=close`, `make paper-verify verify restore` | Five paper runs verified, isolated restore passed. |
| `make investigation-demo STEP=catchup`, `make stream-demo STEP=capture`, `make stream-demo STEP=correction`, `make stream-verify investigation-verify analyst-demo verify restore` | Five paper runs, 62 review streams and 11 stream receipts. A scratch log initially occupied the object directory name. Reran with a separate private root. |
| `/usr/bin/time -l /usr/bin/sandbox-exec -f "$profile" make analyst-local` | Final 58.52 s wall, 277,282,816 bytes maximum resident set reported by time. Profile denied outbound network except localhost. Repeated under load with different timings. |
| `make build`, `bash infra/history.sh analyst weekly serve`, `bash infra/history.sh analyst history serve` | Both interactive branches answered local HTTP, verified two default weekly notes and one history note, then shut down on SIGINT. |
| `make analyst-eval`, `git diff --check`, filtered native context | Scoring passed. Inspected tracked and new files. Copied 137 allowlisted inputs, ran an empty migration and network-denied Python import, head, evaluation, history and provider self-checks. Docker CLI unavailable. |

An additional isolated 390 px Chrome probe confirmed duplicate requests returned the same job, stale preview failed, cancellation recovered and expired rights blocked an already visible citation on reopening and the note after reload. Zero foreign requests were captured. A damaged strategy copy failed with “Damaged study object”. Restored the matching bytes and exercised `python -m app.cli quarantine offline` on a disposable copy with one planted old orphan. Reset was exercised only against browser fixtures. Repeated focused tests exposed leakage of a deliberately expired test policy. Disposable setup now resets that policy. The shared ledger retained the original Phase 3 caps.

## Inherited gates and next use

| Area | Verdict |
| --- | --- |
| G1 evidence | Partial. Local filing and availability replay passed. Authorized external data remains unverified. |
| G2 delivery | Pass for local capture and synthetic replay. External delivery unverified. |
| G3 decision | Pass locally for fictional manual review and expiry. |
| G4 validity | Pass for simulation and replay. Prior verdicts stand. |
| G5 investigation | Pass for bounded weekly fixtures, comparison and paper attribution. |
| G6 streaming | Pass for the scripted local feed and recovery. |
| Phase 5 isolation | Pass locally. Separate provider runner and unchanged reservation counts during analysis. |
| Phase 6 history | Pass locally. Two frozen snapshots, one paper run and unchanged prior data. |
| Phase 7 strategies | Pass locally. Four verified studies, unchanged selection, exposure, attempts and artifacts. |
| Local fictional use and recorded routing | Pass within the documented allowlists. Genuine provider behavior and model quality unverified. |
| Restore and packaging | Matched native restores pass. Linux packaging partial. Remote CI unverified. |
| Phase 9 offline development | Limited to verified read-only references, coverage and limitations pending independent review. |
| External activation | Held. No real data, notifications, recommendations, brokerage, execution or deployment. |

Limitations include the fixed Q2 question, fixed four-study suite, one active local analysis, the most recent eight cutoffs in preview and 32 jobs per API page. The UI presents the first page. A larger population would need indexed selection and pagination controls. A stale existing job must be cancelled before another preview can run. Never infer a fresh data check from a local reread. The private launch bundles contain local PostgreSQL credentials and must remain outside source control.
