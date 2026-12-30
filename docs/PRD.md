# Trading Research · Product requirements

**Design baseline 1.0 · December 29, 2026**  
**Audience** · Product owner, implementers and reviewers  
**Companion** · [System architecture](ARCHITECTURE.md)

## 1. Product decision

Build a private research analyst and decision journal for an individual investor. The application follows investment questions throughout the day, investigates new evidence, tests candidate rules and prepares time-limited recommendations for manual review. The user retains control of all real trading.

The most useful daily answer may be “the evidence changed, and the current portfolio still fits the plan.” The application must make that conclusion as easy to inspect as a proposed trade.

### The problem

An investor can read a dozen articles about the same earnings release, miss a correction, overlook indirect exposure through ETFs and remember the successful calls more clearly than the failed ones. A profitable trade alone does not establish whether the research added value. We need a record of the evidence, the choice, the realistic alternatives and the outcome.

### Who and what we support

- One owner, a private responsive web application, U.S.-listed equities and ETFs, USD, regular exchange sessions and an initial watchlist of 5–10 ETFs plus related issuers. Individual companies can supply evidence even when only ETFs are eligible for simulated purchases.
- Long-only, fully funded portfolios. Begin with one experimental allocation and a separate passive reference. No short selling, derivatives, leverage, pooled accounts, public recommendations or live order placement.
- The system works independently. An optional reviewed snapshot from Portfolio Intelligence can supply portfolio context. Brokerage reconciliation, tax-lot accounting for the real account and financial planning remain with the existing finance application.
- Initial research horizons run from days to months. Real-time delivery is useful for material developments even when a strategy changes exposure only once a month.

## 2. User outcomes and release scope

| Milestone | What the user gains | Completion evidence |
|---|---|---|
| M1 · Live research | Follow persistent questions, inspect evidence during the day, receive a daily brief and see coverage failures | A live source poll and a reproducible filing-to-correction scenario |
| M2 · Decision support | Compare one rule with passive alternatives, review proposals and simulate choices with fake money | Replayable net performance, a review history and reconciled local ledgers |
| M3 · Deeper research | Investigate contradictions and peer effects, review a weekly synthesis, measure discretion and exercise a paper broker | A bounded investigation with citations and a reconciled paper session |
| M4 · Real-time delivery | Receive selective alerts for material events or risk conditions | Measured latency, recovery from lost data and parity with replay |

**Release boundary.** M1 is a useful standalone research release. M2 is the first release with quantitative portfolio proposals. The complete manual workflow spans M1–M3. M4 changes responsiveness. Automated execution requires a separate product decision and design.

### Three independent schedules

| Activity | Initial default | User-visible consequence |
|---|---|---|
| Research | Check due filing sources every 5–15 minutes during coverage. Reconcile daily market data after close. | The research page can change hours before a digest. Delays and source cutoffs remain visible. |
| Decisions | Evaluate any affected research rules as facts become available. Run the first allocation rule on the final trading session of each month. | A new filing can update a thesis without changing a target. |
| Delivery | Daily brief at 6:15 p.m. Pacific on trading days, weekly review Saturday at 9:00 a.m. from M3. Operational failures are separate. | The owner controls interruption frequency. Important evidence is retained even when notifications are muted. |

Schedules are configurable. Respect holidays, early closes and daylight saving. Use the exchange calendar for market decisions and the owner's timezone for presentation and delivery. Weekend evidence remains available immediately and rolls into the next applicable report.

## 3. The first end-to-end user story

The owner follows the question **“Is demand weakening among the companies supplying my semiconductor allocation?”** They select a representative issuer, a related ETF and quarterly revenue as one indicator. This example uses fictional filings and dollars. One issuer cannot establish the condition of the entire sector.

| Local time | Event | Expected experience |
|---|---|---|
| 1:03 p.m. | A filing states quarterly revenue of $90M. The comparable quarter a year earlier was $100M. | The application cannot yet assume it has received or verified the filing. |
| 1:05 | A poll detects the filing and starts a comparison. | A pending research item appears with source and first-seen time. |
| 1:08 | The comparison verifies issuer, period, units and accounting basis. | The question timeline shows −10% year over year, both supporting records and a link to the filing. A follow-up asks whether peers confirm the decline. |
| 1:10 | A second poll returns identical data. | No second conclusion or notification appears. |
| 6:15 | The daily cutoff occurs. | The brief records weaker evidence from one issuer, missing peer confirmation and no portfolio proposal. |
| Next morning | An amendment changes the reported value to $102M. | The latest view shows +2%, a 12-percentage-point revision, and a correction linked to the original item. The original brief still shows −10% as known then. |

**Acceptance rule.** The 1:08 update must be queryable before the 6:15 brief. A system that starts investigating only when the report runs fails M1. The same example must run locally without provider credentials.

## 4. Product requirements

Each identifier defines an acceptance obligation. The milestone identifies the first release in which it must work.

### Coverage and active research

| ID | Release | Required behavior |
|---|---|---|
| R01 | M1 | Create, edit, pause and resume a watchlist and research question. Select issuers, linked funds, supporting and contrary observations, cadence and evidence expiry. Keep earlier versions available. |
| R02 | M1 | Show source name, last successful check, newest observation, expected delay, coverage gaps and next retry. Distinguish “checked, unchanged” from “could not check.” |
| R03 | M1 | Monitor live SEC submissions and daily ETF prices. A new eligible filing triggers a bounded comparison against prior filings, even with language models disabled. Missing comparable data produces a specific open question. |
| R04 | M1 | Every financial assertion links to its source revision and supporting field or passage. Distinguish reported facts, calculations, interpretation and hypotheses. Display units, period, observation time and verification status. |
| R05 | M1 | Preserve dated evidence and thesis revisions. Deduplicate repeat observations. A correction revisits affected conclusions, marks dependent outputs stale and preserves prior reports. |
| R06 | M3 | Investigate relevant peers, suppliers, customers and contradictory reports using approved sources. Show which follow-ups ran, why the search stopped, unresolved questions and source independence. |
| R07 | M3 | Screen a bounded, predefined universe for unusual sector-relative moves or new material disclosures. New candidates enter a research queue. Watchlist changes take effect prospectively. |

### Reports and notifications

| ID | Release | Required behavior |
|---|---|---|
| N01 | M1 | Produce one dated daily brief in a private inbox. Include material changes, strongest contrary evidence, what remains unknown, affected holdings when available, next checks and coverage status. Group repeated coverage of one event. |
| N02 | M1 | Offer an optional email notification to the verified owner with a private link. Default to in-app delivery. Provide a delivery history and channel test. Avoid account balances, holdings and provider text in external previews. |
| N03 | M1 | Distinguish complete, partial, failed and corrected reports. A quiet day yields a short status. Missing data must never be summarized as “nothing changed.” Alert once when an essential source becomes unhealthy and once on recovery. |
| N04 | M3 | Weekly review summarizes changes since the prior cutoff, upcoming catalysts, evidence gaps, research accuracy, decision outcomes and strategies under review. It links to the underlying dated items. |
| N05 | M4 | Owner selects topics, urgency, quiet hours, cooldowns and an immediate delivery channel. Trigger once on a qualifying state change. Send a linked update when material evidence changes. Track delivery and expiry separately. |

### Recommendations and manual review

| ID | Release | Required behavior |
|---|---|---|
| D01 | M2 | Import a dated, reviewed holdings snapshot with quantities, available cash, pending activity and source. Preview and confirm changes. Reject inconsistent or ambiguous input. The owner can use an independent fictional portfolio instead. |
| D02 | M2 | Show increase, reduce, exit, hold, watch or blocked. Watch means evidence merits attention. Hold requires an eligible evaluation with valid inputs. Blocked names missing evidence or a violated constraint. |
| D03 | M2 | Each actionable card names the rule and version, current and target allocation, funding source, estimated trade size, costs, reason, contrary case, alternative, risk limits, validity window, evidence and next review. Distinguish experimental, paper and manual-review status. |
| D04 | M2 | Record follow, resize, defer or skip with a timestamp and optional reason. Validate the revised size. Keep expired and ignored proposals in performance evaluation. A review choice never records a real fill. |
| D05 | M2 | Revalidate portfolio version, required prices, evidence and limits before review. Invalidate an affected card on correction or expiry. A previous acceptance cannot carry into its replacement. |
| D06 | M3 | Import or enter actual manual fills, cancellations and partial fills. Match them to proposals or mark them unrelated. Show unmatched items and incomplete attribution. No broker trading permission is needed. |

### Experiments and evaluation

| ID | Release | Required behavior |
|---|---|---|
| E01 | M2 | Register the question, rationale, alternative explanation, universe, data dates, parameters, objective, benchmark, costs, execution timing and rejection criteria before running an experiment. Retain every trial, including failures. |
| E02 | M2 | Backtest using only eligible observations. Compare identical initial capital and external flows. Simulate splits, distributions, settlement assumptions, fees, adverse price movement and delays. Disclose simplifications and data gaps. |
| E03 | M2 | Maintain comparable reference, model, delayed and discretionary fake-money portfolios. Show performance, worst drawdown, volatility, turnover, costs, time underwater and decision count. Separate exploratory, held-out and prospective results. |
| E04 | M3 | Add the observed manual portfolio when supplied and an isolated broker-paper reconciliation view. Explain differences in fill timing, fees, cash and corporate actions. Only compare periods with adequate coverage. |
| E05 | M2 | Create new strategy versions for changed rules. Require deliberate promotion with recorded evidence. Allow suspension and retirement. No performance statistic, model response or scheduled event can promote a strategy automatically. |

## 5. Interface and behavior

The home screen answers “What changed, what needs my attention, and how reliable is the information?” Default to a quiet, neutral layout. Give source age and status the same visual prominence as direction. Use labels and symbols alongside color. Offer keyboard navigation and usable mobile reading and review.

| Surface | Primary task | Details on demand |
|---|---|---|
| Today | Read the latest brief and distinguish issues from opportunities | Coverage, as-of time, changes since prior brief and original reports |
| Research | Follow an investment question through time | Dated claims, contrary evidence, comparison values, source passages and follow-up history |
| Decisions | Compare acting with doing nothing | Portfolio impact, funding, costs, expiration, rationale and review choices |
| Experiments | Inspect, compare or reject rules | Parameters, input versions, benchmarks, periods, trades, sensitivity and failures |
| Portfolio | Understand economic outcomes | Independent ledgers, attribution, changes in exposure, imported activity and reconciliation |
| Settings and health | Manage monitoring and privacy | Connections, entitlements, timezone, thresholds, spend limits, delivery failures and recovery |

During M1 expose Today, Research and Settings. Avoid empty navigation for future capabilities. Show a guided setup for the first question and a clearly labeled synthetic demo. Never mix synthetic data into a connected portfolio or live report.

### Example decision card

> **Paper only · Reduce sector exposure**  
> The completed monthly index level was 97 against a ten-month average of 100. The experimental sector target falls from 20% to 10%. In a $50,000 simulated portfolio, move $5,000 from the sector fund to the Treasury-bill fund. The broad equity target remains 80%.  
> **Estimated cost** · $5 across the two $5,000 trades at five basis points per side, before sizing adjustments.  
> **Alternative** · Retain the current mix. A sharp rebound could favor that choice.  
> **Validity** · Recheck prices and holdings before recording a decision. Expires at the next regular session close. Reassess at the next monthly close.

The card illustrates a rule under test. Show the rule version, data links, exact expiry and applicable limits in the real interface. Avoid an invented probability of success. If a forecast has no validated probability estimate, display the measured historical evidence and its limitations instead.

## 6. First research program

### A. Research changes throughout the day

Begin with a deterministic year-over-year revenue comparison for a small group of issuers. Follow up on a decline by checking the latest eligible peer observations. Show the observed fraction and universe size. In M1, searching the stored observations and flagging missing peer reports is sufficient. In M3, add targeted external retrieval and revisit unresolved questions when new evidence arrives. Keep this study descriptive until a separately tested strategy consumes it.

### B. Test a risk-management rule

Use a fictional portfolio denominated in USD. Choose broad equity, sector and Treasury-bill ETFs before running the experiment. All three policies rebalance on the same monthly schedule and use the same execution and cost model.

| Policy | Broad equities | Sector | Treasury bills |
|---|---:|---:|---:|
| Fixed higher exposure | 80% | 20% | 0% |
| Fixed lower exposure | 80% | 15% | 5% |
| Trend, above average | 80% | 20% | 0% |
| Trend, at or below average | 80% | 10% | 10% |

Compare the latest completed sector total-return index level with its simple average over ten consecutive completed month-ends, including the latest. A missing required level blocks evaluation. The earliest model execution is the next eligible regular open after the decision is ready. A separate delayed path represents the owner's review time.

Predeclare tolerances for drawdown reduction and growth sacrificed. Compare with fixed lower exposure to separate the value of timing from simply holding less sector risk. Stress trading costs at 0, 5 and 20 basis points per side, delay by another session and inspect sharp rebounds. A result driven by a single crisis remains weak evidence. Do not convert a descriptive sector thesis into an extra trading condition after seeing the returns.

### C. Reserve further ideas for explicit experiments

Next candidates include sector relative strength, volatility-based sizing, comparable earnings revisions and post-earnings drift. Test each against a simpler control. A new feature should improve on a price-only baseline out of sample. For overlapping forecast horizons, ensure no training label extends into the evaluation window. Prior exploratory work on monthly rotation between SOXX and QQQ has no approved trading status. Any reuse requires a new registered test with independently verified inputs.

## 7. Success criteria

Measure usefulness and reliability independently of investment performance. The numerical targets below are initial engineering goals to validate during the pilot.

| Measure | Pilot target or review method |
|---|---|
| Research freshness | Every monitored source shows age and status. Two missed expected checks during coverage trigger a visible incident. |
| Traceability | Every material numerical claim in a sampled brief resolves to exact evidence revisions and a calculation. Missing proof blocks publication of that claim. |
| Daily reliability | Complete or clearly degraded brief available within ten minutes of cutoff on at least 99% of scheduled trading days. Display numerator and denominator. |
| Replay | Identical pinned inputs reproduce business outputs. Duplicate processing produces no duplicate decisions, ledger effects or inbox entries. |
| Review quality | Track time to understand a change, corrections, dismissed alerts, unresolved questions and skipped ideas. Ask the owner weekly which item changed a decision. |
| Strategy quality | Assess net performance versus the stated alternative, downside, uncertainty, regime dependence and independent decisions. A well-supported rejection is a useful result. |
| Streaming | M4 targets p95 under five seconds from receipt of an eligible market event to alert handoff. Report vendor delay and device delivery separately. |

## 8. Release acceptance

| Gate | Demonstration required | Requirements |
|---|---|---|
| G1 · Evidence | Run the filing scenario before and after the amendment. Disconnect a source and demonstrate pending, stale and recovered states. Verify a real read-only provider check separately from fixture tests. | R01–R05 |
| G2 · Delivery | Trigger the same cutoff twice. Verify one brief, one optional notification and a clear partial report on missing data. Demonstrate timezone and early-close behavior. | N01–N03 |
| G3 · Decision | Run the monthly scenario, block stale holdings, record a resize, expire a proposal and reject a stale acceptance. Show that a review never creates a real fill. | D01–D05 |
| G4 · Research validity | Reproduce the policies, inspect a rejected run, reconcile a split and a dividend, and prove a future revision cannot change past decisions. | E01–E03, E05 |
| G5 · Investigation and attribution | Investigate conflicting reports within budget, show an unresolved result, compare outcomes from delayed and skipped trades and reconcile a paper partial fill. | R06–R07, N04, D06, E04 |
| G6 · Streaming | Replay duplicate, missing, corrected and out-of-order market events. Recover a disconnected feed and measure alerts against the batch reference. | N05 |

**Launch protection.** A failed connection or missing provider credential can leave the local demo usable. Label the corresponding live gate unverified until a real smoke test succeeds. A test environment cannot send genuine notifications or orders. No milestone introduces real-money execution or a hidden enablement switch.
