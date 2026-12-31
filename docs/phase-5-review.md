# Independent Phase 5 review

## Initial observations before reading the plan and status

The PRD requires dated, replayable evidence and separate live proof. The architecture and Phase 4 review make coverage and final authorization central. On d802e43 the running no-key doctor returned seven offline operations and a live hold. I expected the highest risks at page boundaries, especially a first-page timestamp attached to a later revision, reuse of a synthetic cache across callers, and missing history appearing complete. My first experiment removed exactly the last three lines from the example CSV while keeping its manifest unchanged. Both passed normalization, changing the end from August 5 to August 4 and count from three to two. Row validation alone cannot detect whole-session loss.

## Decision and scope

**Approve isolated fictional practice on the reviewed working tree. Keep distribution and activation on hold.** Supplying credentials alone cannot enable a new provider. The clients exchange real HTTP and WebSocket messages locally, but external policy, storage rights, verification and routing still require work.

The clean starting checkout had one integration commit, `d802e4363f3da4661c8914e91d1a5469f02f8b52`, directly after `3c8a73344cec1ed13b826858474bd3f6f13944c4`. I checked history, staged and unstaged diffs, untracked inventory and instructions. No applicable AGENTS.md or unrelated changes. Scope was the full 44-file delta, including Docker context, workflow, Make and native runner, web UI and schema, Python dependencies and lock, migration 008, CLI, prior worker, M1 and M4 bridges, new clients, documentation and tests, plus these repairs. Include both this file and [the new regression tests](../services/api/tests/test_provider_review.py) when transferring the tree. No staging, commit, push, remote workflow or deployment.

I used disposable PostgreSQL 16 workspaces on loopback port 57281 and the native runner's separate ephemeral cluster, private object roots, fictional inputs, dummy identities and cached dependencies. Pytest restricted sockets to local hosts and Unix sockets. Provider browser checks aborted foreign requests. No live provider, third-party research, mail, push, broker or paid operation. These are application-level controls, without a machine-wide traffic audit.

## Findings and retests

The first seven independent regression cases yielded six failures and one correct refusal of a dividend without a payment session. Two later probes also failed before correction. All fourteen retained review cases now pass.

| Severity and owner impact | Reproduction and correction |
| --- | --- |
| High · extra requests and stale authority | In `integrations/gateway.py` the same uncertain reservation funded two HTTP requests. Expiring the lease inside TCP connect still allowed the GET. HTTP and WebSocket now consume the reservation atomically once. Interrupted dispatch stays charged. The gateway rechecks lease expiry on transaction exit and rechecks the fence and cooldown before sending HTTP. Replays fail and the takeover peer sees zero GETs. A policy expiring during retry stops after one call. |
| High · denial hidden by cached success | My two-page QXZ peer received the expected raw IEX query and auth header, with an opaque cursor containing plus, ampersand and equals. It returned only bars and a cursor. A new peer configured to deny that same read was never consulted. `peer.py` and `gateway.py` now bind schema 2 cache keys to one peer, while keeping account quotas shared. A new peer now returns denial. Reuse within one peer still works. |
| High · false stream coverage | Exiting `Subscription.open` early closed the socket but left M4 connected. `integrations/alpaca.py` now disconnects only the matching journal generation on exit. It snapshots symbols, checks the handshake response fence and samples the standalone clock after receipt. The early-exit test now sees disconnected. A separate disposable WebSocket server checked the actual path and auth JSON, echoed a distinctive fake secret in error 402 and produced only a redacted authentication denial in the exception, logs and ledger. |
| High · false economic comparison | `providers.py` accepted inconsistent adjusted OHLC and even an entire raw day mislabeled adjusted across a split. Both now fail. The prior raw 100 to 51 and adjusted 50 to 51 still give +2% adjusted. Checks include date, optional ticker, range, common price factor and consecutive split consistency without cash distributions. Rounding tolerance is documented in operations. This does not prove actual vendor adjustment conventions. |
| High · silently lost comparative | An off-period or wrong-accession SEC comparative could disappear during filtering and leave an apparently valid independent prior filing. `integrations/disclosures.py` requires the comparative for jointly requested annual counterparts. `story.py` supplies it explicitly. Changed amount, date and accession each block the claim. Shared submissions parsing checks parallel arrays and accession conflicts before final truncation. The dormant legacy path needs policy alignment before release. |
| High · partial history | `integrations/files.py` now requires independently declared inclusive start and end in the prerelease v1 manifest. Earlier examples need regeneration or verified dates and a fresh preview. This deliberately tightens the contract without changing M2 JSON or economic identity. Removing a complete session now fails. Independently serialized CSV, reordered JSON and multi-group Parquet with different decimal scales agree. Truncated Parquet and missing payments leave no dataset. Validation diagnostics no longer echo arbitrary extra manifest field names. |
| Medium · wrong macro series | Passing all three stored runs to `fred.inspect` silently selected the newest eligible series. It now requires one series and observation range, with additional response metadata checks. The first-page receipt is a first observation of the response. Selection also requires confirmed visibility after the entire read. February cannot see a March or April arrival. A later import reconstructs February without claiming earlier knowledge. |
| Medium · misleading diagnostics and packaging | `status.py` counts interrupted dispatches and respects the longest outstanding cooldown. Settings distinguishes prior handshakes from ongoing coverage and avoids a hard-coded spending meter. `.dockerignore` restricts web source to TS, TSX and CSS. The previous recursive exception could include a private file under src. |

## Verification record

- With separate test and browser databases, `make provider-test` passed **74**, `make test` passed **242** including the focused suite, with one existing Starlette TestClient deprecation warning. The independent disposable WebSocket refusal check passed separately. `make check` passed Ruff, formatting, mypy on 68 app files, ESLint, TypeScript and Vite. Repeated `make schema` left no tracked schema change.
- `CHROME=1 make e2e` passed **24** journeys, 12 each on desktop and 390×844 mobile emulation. Checked the no-key owner panel and injected prior success, expiry and outage states through a local browser response. Real workspace doctor output separately went from cached to expired. No physical phone or assistive technology check. The browser run covers the final UI. The last split and socket cleanup changes were retested in backend and native walkthrough checks.
- `make provider-local` succeeded from a fresh cluster. On a separate migrated provider_demo, `make provider-demo` and `PGOPTIONS="-c default_transaction_read_only=on" make provider-verify` produced byte-identical JSON. `make verify restore` verified nine objects, 19 stream receipts and 19 transport attempts including one retry. Repeated restore passed. A data-only dump contained none of the five peer credentials. The dump warned of circular references. Restore used the full custom backup. In a fresh import_demo the three CLI previews and confirmations produced three provenance rows and one dataset. Both legacy CLI smoke entry points with fake configuration stopped at release denial before reservation, with zero throttle rows.
- Archived the parent and used its own offline locked environment. Populated 007 with investigation catchup, stream capture and correction. Restored a custom dump into separate upgrade and rollback databases. After 008, sorted row JSON matched for report, evidence, version, thesis, trial, decision, paper_run, paper_result, review_event, stream_input, stream_alert and workspace. Private files matched recursively. Stream verification passed 11 receipts. New general verification stopped at the expected pinned-engine refusal after 11 objects. Read-only rollback on the original engine verified 11 objects, five paper runs, 62 review streams, 11 receipts and the same three daily hashes beginning 6d27b65d, 52dd2546 and bbf48259. Preserve old source, lock, objects and database together.
- The default Docker command was absent from PATH. OrbStack's bundled buildx and local socket worked. From a clean tracked plus nonignored untracked copy with dummy private files, an offline `FROM scratch` build using `COPY . /` exported exactly **99** expected paths, including both previously vulnerable packages and excluding the sentinels. Native `uv sync --offline --locked --no-dev` and `pnpm install --offline --frozen-lockfile` succeeded with cache access. The filtered build's web output matched byte for byte. The CI Python self-check passed with HOSTED=1, MODE=connected and connection and DNS audit denial, including head 008 and all three readers. Node 24 Bookworm slim, Python 3.12 slim Bookworm and uv 0.11.6 images were absent locally. No pulls were allowed. The final Linux build, wheels, non-root runtime and `docker run --network none` remain unverified.

## Gate decisions

| Gate | Verdict and boundary |
| --- | --- |
| P5-00 | Source context and 007 upgrade pass. Final image unverified. |
| P5-01 | Local pass. Unknown profiles, missing proof, disabled operations, paid-capable allocations without enforceable bounds and direct external requests fail closed. |
| P5-02 | Local pass after repair. One contested slot, restart with uncertain reservation, rollback, retries, cooldown, probe, cache isolation and lease loss covered. No account-wide guarantee outside this database. |
| P5-03 | Local pass for the supported pair. The daily issue stays at −10%, amendment pending, corrected +2%, a 12-point change. Independent SEC reads survive ETF denial. |
| P5-04 | Scripted pass. Duplicate −2% crossing and updated −0.5% withdrawal gave two accepted effects. Missed history recovered silently. Wrong feed, missing minute, fabricated empty, cursor loop, denial, conflicting overlap and changed tail blocked coverage. The separate expected close map proves scripted final values only. |
| P5-05 | Local pass. Exact 3.1 and 2.9 vintages, missing rate, delayed visibility and malformed or incomplete windows exercised. |
| P5-06 | Local pass with the tightened manifest. Stale confirmation, duplicate, decimal, session, payment and revision checks apply. Trusted private exports only. |
| P5-07 | Owner workflow and restore pass. Distribution check incomplete. |
| G1 evidence | Local pass for filing, amendment, outage and recovery. Live proof outstanding. |
| G2 delivery | Local pass for cutoff, partial reports, calendar and capture. External delivery held. |
| G3 decision | Local pass for stale inputs, resize and expiry in paper practice. |
| G4 research validity | Local pass on matching engine versions. Mixed-generation replay intentionally blocked. |
| G5 investigation and attribution | Local pass for weekly review, conflicts, corrections and fictional reconciliation. |
| G6 streaming | Local regression pass for scripted parity, fencing and suppression. No new latency certification or live shadow approval. |
| Packaged runtime | Native filtered source passes. Final image unverified, distribution held. |
| Local use | Approved for isolated synthetic practice with schema 008, private storage and trusted loopback. |
| Actual activation | Held for all providers. Earlier restrictions on connected use, personal portfolios, inference, delivery, promotion, brokerage, deployment and trading remain. |

## External readiness

| Provider | Verdict and required evidence |
| --- | --- |
| SEC EDGAR | Unverified, held. Confirm identification, aggregate fair access, real taxonomy and archive coverage, comparative policy and rights. |
| Tiingo | Unverified, held. Confirm account limits, private display and retention rights, action timing, rounding, adjustment revisions and payment evidence. |
| Alpaca market data | REST and WebSocket both unverified, held. Confirm IEX entitlement, recent-history delay, actual subscription and connection limits, recovery under load and independent revision coverage. |
| FRED | Unverified, held. Confirm series terms, actual response metadata, units, releases and vintage completeness. |
| Local files | No external activation. Fictional imports pass. Source rights, stable mappings and completeness of owner exports remain unverified. |

A real release needs a reviewed grant and transport factory, distinct external principal and origin storage, unified enforcement with older workers, retention controls and measured account-wide dispatch limits. Migration 008 permits loopback origin only. The ledger measures reservations, not exact packet times. A 90-second lease and a bounded socket demonstration do not establish unattended service. No enabled switch or credentials can resolve these gaps.

**Largest remaining uncertainty** is whether an interrupted feed missed a correction that changed an alert and then reversed before backfill. Resolve it with a separately authorized, timestamped independent IEX capture spanning disconnects, entitlement delays and corrections. Compare the complete revision sequence, confirmed gaps and resulting alert history against recovery before considering live coverage.
