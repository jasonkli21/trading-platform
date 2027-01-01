# Reading a fictional strategy study

Use [Experiments](http://127.0.0.1:8000/#experiments) on the [private runner](operations.md#strategy-research). The question is whether timing a 20% sleeve improved the result relative to an equal split or simply taking less sector risk. All prices, publications and trades are fictional. A completed job can have insufficient evidence.

## Reproduce one decision

Open rotation · reconstructed. Select the rotation path, decisions and December 30, 2022. The first active decision uses the preceding 60 session returns. The frozen evidence link verifies the original snapshot, then reconstructs the date under its own cutoff. Inspect the member counts, endpoint prices, eligible releases and input references.

- XNYS closed at 21:00 UTC. The 22:30 UTC release qualified exactly. From October 5 to December 30 CHIP moved from 120.10 to 115.90 with no intervening action. Divide 115.90 by 120.10 and subtract one.
- CHIP returned −3.497086%, GRID −4.854369% and WORLD −3.636364%. CHIP ranked first and beat WORLD despite falling. The target was 80% WORLD and 20% CHIP. **Compare with equal** shows 10% each in CHIP and GRID.
- The first later open was January 3 at 14:30 UTC. In this idealized simulation, divide $50,000 by 1.0005, multiply by each weight and divide by the open. Round down to six decimals. WORLD filled 359.597139 units at $111.18 and CHIP filled 86.327539 at $115.78. Fees were $19.990004957010 and $4.997501232710. The raw close plus residual cash marked $49,997.308727710280. The day's file became observable at 22:30 UTC. This modeled fill was never a contemporaneous quote.
- Follow May 31, 2024 to June 3. Ex-date entitlement increased equity without increasing spendable cash. The residual could not buy a lot. The blocked order preserved the holdings. Inspect Postings for the June 5 split and June 10 payment. Both candidate and control missed a validation decision. The coverage requirement remains in force.

## Rules and evidence

The [registry](../services/api/app/strategies/registry.py) is closed. Rules use stable IDs, direct exposures and ascending ID for equal scores. One rebalance interval is the holding horizon. Daily total returns include supported dividends and splits. History/2 metrics use its eight-place display precision. Extended windows, rolling means and monthly levels are recomputed from eligible actions and raw closes in the calculation context. Every member of the declared comparison universe needs active membership and a current close. Missing features block their dependent rule. No shrinking the universe, substitutions or future gap repairs.

| Family | Sleeve rule | Default comparison |
| --- | --- | --- |
| trend | CHIP above its inclusive ten-month mean gets 20%, otherwise 10% | Fixed 15%, fixed 20% |
| absolute | Positive CHIP return | Fixed 20% |
| relative | Stronger of CHIP and WORLD | Equal CHIP and WORLD |
| dual | Relative winner only if above BILL | Relative |
| crossover | CHIP 20-level mean above 60-level mean | Fixed 20% |
| reversion | Weekly weaker five-session sector | Equal sectors, opposite rank |
| rotation | Best CHIP or GRID only if above WORLD | Equal sectors |
| volatility | CHIP scaled by min(1, 12% / positive 60-session annualized volatility) | Fixed 20% |
| fundamental | Highest adjacent sales growth acceleration in percentage points | 60-session price rank |
| quality | Highest four-quarter operating margin on positive sales | Price rank |
| value | Lowest positive trailing P/E with verified share basis | Price rank |
| macro | CHIP on positive same-period 10Y less 2Y slope in bp | Fixed 20% |
| accumulation | CHIP receives zero, half or all the sleeve at 0%, 5% and 10% loss from the high of 60 levels | Fixed 20% |
| blend | Rotation and volatility, default half each, common caps after combining | Equal sectors and each component |

Momentum uses 60 sessions unless a supported 20 or 120 is selected. The equity set is NOVA and ARCH. A filing period more than 150 days old blocks the factor. The history reader enforces macro units, period alignment and 80-day freshness. Observed signals require confirmation by cutoff. The demo imports arrived too late for these historical decisions. Latest mode, arbitrary expressions, recursive blends and fund look-through are unavailable.

## Ledger conventions

XNYS regular sessions only. Complete period ends use the next trading session to detect a new month or ISO week. Cutoff and review readiness are close plus 90 minutes, also on short days. At the prior baseline close all capital is cash. Each day credit ex-date rights on opening inventory, pay due cash, apply splits, fill and mark. Receivables contribute to NAV and become spendable on the payment date. The default permits same-event use of sale proceeds. Set `netting` to false to credit sales to unsettled proceeds until the next exchange session. A missing required open expires the rebalance. Missing held marks invalidate the path. A withdrawal removes its bar, and contradictory priced revisions invalidate the affected interval. Final decisions whose fills fall beyond the sample remain visible outside the execution denominator.

Targets hold an 80% WORLD core, with extra WORLD possible for the relative family. BILL funds the remainder. Cap tactical assets individually, then scale the group proportionally and assign residual to BILL. The group excludes WORLD and BILL. Turnover ceilings apply to absolute desired notional divided by pretrade NAV. Fees and cash scale buys. Truncate toward zero to 0.000001 units. A minimum USD leg or band in bp suppresses small trades. Check cash, positions, turnover and direct caps after rounding against pretrade NAV with a one-lot tolerance per asset. Passive drift can exceed a target between fills. Failed checks block the rebalance. The ledger independently reconstructs share quantities, settled cash, unsettled proceeds and dividend receivables from postings with a $0.00000001 monetary tolerance. Money uses 44 significant decimal digits, half even except lot truncation.

## Selection and measures

The flagship registers 20, 60 and 120 sessions. Use expanding historical context starting in 2022. Each half of 2023 and 2024 validates all three independently with a new cash account and charged entry. There is no fitted training model or training label. No trade crosses a fold boundary. The last close is eligible context for the next opening order. No extra embargo is needed for these nonoverlapping marks. The first and last dates in each fold distinguish the baseline close, first session and fills. Never chain reset portfolios.

Require six completed monthly decisions per half for both paths, zero in-window blocks and at most five percentage points of extra maximum drawdown in any half. Rank by the arithmetic mean of fold net excess, then lower summed one-way turnover and smaller numeric window. Every attempted validation path records its status. An invalid path makes the comparison unavailable for that fold and excludes that variant. The worker commits the selection before scoring 2025. The search leaves the test sealed when all variants fail. Separate exploratory studies can see the same known files. A prior exposure anywhere in this database makes subsequent tests exploratory.

- Chain daily close-to-close net returns. Net is cumulative growth minus one. Matched excess is the difference times 100 in percentage points. Gross uses a separate zero-cost run. Fees are USD. Annual growth uses 252 sessions per year with at least 252 daily returns. Monthly factors include only the evaluation days in that month.
- Drawdown is positive loss from running peak. History's negative drawdown uses the opposite sign. Duration counts consecutive underwater sessions. Null recovery means no subsequent recovery. Daily volatility is sample deviation times √252. Sharpe and Sortino use mean daily return times √252 over sample deviation or RMS negative parts across all days. The hurdle is zero. BILL is a modeled instrument. Undefined denominators produce null.
- One-way turnover sums half absolute notional over pretrade NAV per event, including entry. Legacy turnover is volume over mean NAV. Time invested counts marked rows with any position including BILL. Completed decisions include holds. A terminal order beyond the sample is expired. The first nine reference months are warm-up. Coverage warnings include failed fills.
- Sort daily returns ascending and take ceiling of 5% of the count. Report the last of these and their mean only with at least five observations for the mean. Review worst day, worst and best month, largest absolute monthly excess, month omissions and conditional next-interval excess grouped by WORLD 60-session return above zero and volatility at least 12%.
- Paired circular blocks share starts and wrap across the interval. Truncate the final block to the sample length. Compound each path in binary floating point and take nearest-rank 2.5% and 97.5% excess quantiles. Use 21 sessions and a 10-session sensitivity, Python MT19937 seed 7147 and 2,000 draws by default. These intervals condition on the rule and omit selection uncertainty.
- The primary one-sided null is nonpositive mean daily net excess. Subtract the observed mean from each resampled spread, count draws at least as high as observed and add one to numerator and denominator. The centered comparison uses 64-digit Decimal arithmetic to preserve ties. Holm uses the full family size, ordered raw p-values, decreasing multipliers, cumulative maxima and cap one. Missing values retain their slots. Half-year validation and selected-only test results have no winner p-value. A first fixed exploratory study has one primary hypothesis. It needs full paired coverage, at least 12 paired decisions, at least 12 candidate target changes including entry, 10 complete blocks, five tail observations, nonzero dispersion, adjusted p at most .05, positive excess and at most five points of additional loss. These are minimum display and verdict thresholds.
- Stress uses 0, 5 or 20 bp per side crossed with zero or one extra session. The report counts cells with excess at or below zero exactly and shows the corresponding sampled count. Seed 7149 samples one of those six cells uniformly per hypothetical path. Seed 7148 reruns both ledgers at 5 bp varying delay per scheduled decision. Frequencies describe assumptions only.

## Extending and reading

For a new reviewed constant control, add a literal to Family, set an explicit comparator in Rule.paths and add a branch inside decide's sleeve function. For example, `return {"CHIP": D(".25")}` allocates 5% of total NAV to CHIP. Test the 80/5/15 target, lower active caps, missing CHIP membership, parity under every cost cell and replay. Add the UI description, regenerate schema, and retain the entire old source for previous identities. Never load uploaded code.

A future read-only consumer can use the local authenticated API. Keep the study, snapshot, economic and artifact identities together. Reject failed verification or a changed origin. For example, in the same-origin client with the existing request helper and a completed ID:

```ts
const verified = await request<string[]>("strategies/" + id + "/verify")
if (!verified.includes(id)) throw Error("Unavailable study")
const report = await request<{origin:string, id:string, artifact:string}>("strategies/" + id)
if (report.id !== id || report.origin !== "synthetic") throw Error("Unexpected provenance")
```

Read trace, values or events with part, path and offset query parameters, 20 records per page. Keep these private. There is no inference or write-back integration.
