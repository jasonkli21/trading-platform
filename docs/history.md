# Historical data and metric contract

The supported population is a fixed fictional US universe from January 3, 2022 to December 31, 2025. All output remains synthetic. One local file source provides the universe and metrics. Each revision has an economic key (security, series and date), an offset-aware release, typed JSON operands, a canonical row digest and a source chunk. Equal releases for one key conflict. Exact chunk retries skip publication. Separate releases can restore an earlier economic value.

## Phase 7 consumer

Run from services/api with the same environment and installed dependencies as the [history workspace](operations.md#historical-research).

```python
from app.core import Settings, database
from app.history.reader import Decision, panel

s = Settings.load()
engine = database(s)
try:
    requests = [
        Decision.model_validate(dict(
            day="2025-08-04", cutoff=t, mode="reconstructed",
            instrument="NOVA", windows=[20, 60],
            metrics=["yoy", "return_20", "operating_margin", "slope_bp"]
        ))
        for t in ["2025-08-04T23:00Z", "2025-08-05T14:57Z", "2025-08-05T15:00Z"]
    ]
    for view in panel(engine, s, requests):
        print(view["request"]["cutoff"], view["members"][0]["values"])
finally:
    engine.dispose()
```

Call `panel` with one to 32 decisions per page. It opens one repeatable-read, read-only transaction for evidence, then calculates in decision-date and cutoff order. It never dispatches a provider request. Omit instrument for dated membership across the fictional universe. An instrument request scopes membership counts and the selection ID to that security and its dependencies. Security IDs stay fixed across ticker changes. The effective date includes events on that date. Start is the first expected session for market windows. Earlier statement periods can supply comparatives. Defaults are XNYS, day, fictional files, raw-actions and block on missing data. Use minute for a single regular session. Unsupported combinations are rejected or return missing fields. Choose two increasing lookbacks from 2 through 252.

Each output includes members, counts, units, revision IDs, reasons, formula version and a deterministic selection ID in snapshot. This selection hash identifies a query and its eligible rows. Persist a dataset with `app.history.snapshots.freeze(engine, s, decision)` in an authorized history workspace. Its separate artifact ID includes engine identity, dependencies and source provenance. Research can reopen a frozen snapshot with its original request and dated evidence. Formula `history/2` requires the reviewed source for replay. Keep the returned ID with the trial. The economic digest excludes capture times and revision IDs. The complete pinned inventory can include releases outside the selection so that replay can repeat the cutoff filter. A frozen view with gaps is useful for inspection. Export checks the actual triple independently.

- Observed requires publication and subsequent durable local confirmation by the cutoff. A 2025 publication loaded in 2026 cannot answer an observed 2025 query. An unconfirmed source is unavailable in every mode.
- Reconstructed uses explicit fictional filing acceptance, regular close plus 90 minutes for daily files, interval end for minute bars, or a conservative next-midnight UTC macro boundary. A subsequently imported **older** publication can change an unfrozen reconstruction. A later publication cannot alter an earlier reader decision. For strategy work, record each resolved cutoff before its modeled execution. A later cutoff for an older effective date is useful to inspect a revision and can introduce look-ahead if used as a trading input. Keep the pinned manifest for exact replay.
- Latest ignores the knowledge cutoff and stays exploratory. No mode changes synthetic origin. Never promote a reconstructed or latest result as an observed decision.
- The effective listing applies until the next eligible event. XNYS symbol BEAM belongs first to LENS, then to FUSE after delayed news. Excluded names remain visible. VOLT has no delisting payoff and no complete return. CELL's suspension leaves an explicit hole. Membership before confirmation is unresolved in observed mode. Members include the latest eligible instant across their input set. Expected and valid count slots, coverage is their fraction, and gaps lists the first five misses. No threshold overrides required facts.

## Sources and calculations

| Source | Permitted interpretation |
| --- | --- |
| Local daily | Raw USD OHLCV and one explicit action slot per session. WORLD is the broad proxy, CHIP and GRID are sector proxies, BILL is the third paper asset. No adjusted price is added to a cash distribution. |
| Local minute | Synthetic IEX-style final closes for CHIP on November 28 and December 1, 2025. Expect 210 and 390 regular minutes. No cross-feed splice or unchanged-price fill. |
| Structured statements | Eight single-class issuers, consolidated USD, March fiscal year-end, standalone quarters, 10-Q, 10-K and amendments. Concept names are private aliases in a synthetic US-GAAP envelope. Accessions, scale and periods are retained. No arbitrary XBRL or segment inference. |
| Local macro | Unadjusted monthly policy rate, 2Y, 10Y, CPI, unemployment, money index and credit spread, plus quarterly real GDP. Levels are percent, index or real USD billions. The calendar is fictional. |
| Loopback captures | Phase 5 submissions and consolidated sales only, a Tiingo raw and adjusted pair, nine paginated Alpaca IEX bars and three complete FRED interval responses. These validate the adapter path independently. Their dates, feeds and permissions exclude them from the multi-year file calculations and export. |

**Market.** Signed daily total return is (split factor × close + dividend) / prior raw close − 1, with at most one action per day. Growth of one compounds those returns and assumes ex-date reinvestment. A later correction replaces the whole bar, including the action slot. M2 separately retains original share entitlement until payment. A split between ex-date and payment does not multiply the receivable. The bridge checks every sector month end against the independently compounded series to 1e−18 absolute tolerance. The first session establishes the base level.

Volume is a window mean. Annual volatility is sample standard deviation of returns times √252. Correlation is Pearson on aligned return windows with nonzero variance. Relative performance divides growth factors and subtracts one. Signed drawdown is level / running peak − 1. Worst is the minimum. Recovery is the first zero-based session index back to that peak, absent if unrecovered. Paper drawdown magnitude has the opposite sign. A missing session blocks affected windows and cumulative levels. A security cannot serve as its own independent comparison. Daily chunk validation checks the full dated security/session inventory before advancing the contiguous cursor. No forward fill occurs. A weekend effective date uses the last scheduled session in range.

**Statements.** Money and shares are in millions, EPS and price are per share. Ending common shares and weighted diluted shares are distinct. Reported gross, operating and common income divide by compatible sales for margins. YoY uses the current filing comparative. Sequential growth uses the preceding fiscal quarter. Acceleration is the difference between consecutive YoY growth rates times 100 in percentage points. A nonpositive denominator suppresses growth or valuation. No percentage is assigned to a loss-to-profit transition. The prior-year filing remains visible separately.

Operating cash less positive capital spending gives free cash flow. Short and long debt are disjoint. Net debt subtracts cash. Current assets and liabilities form the current ratio. Debt/equity uses total debt. Market cap uses eligible raw close times ending shares. Missing action evidence or an intervening split blocks valuation and dependent multiples. Unverified share-basis changes suppress sequential share-count growth. P/E, P/S and price/FCF divide by four consecutive trailing quarterly flows. Each trailing flow requires exact adjacency of reported duration periods. Estimated ROIC uses trailing operating income × 0.75 over average year-ago and current debt plus equity less cash. The assumed 25% tax ignores actual tax attributes and non-operating adjustments. A missing quarter, mixed scope, conflicting fact, unsupported unit or unusual duration blocks dependent calculations. The cumulative subtraction helper accepts only aligned additive flows. No issuer in this corpus splits. Cross-split share counts, multiple share classes and fund look-through fundamentals are unsupported.

**Macro.** Select the latest released period and its eligible vintage. Missing releases stay missing. Age in days runs from the economic date, with maximum ages of 80 days monthly and 225 days quarterly. Rates and slope use 100 basis points per percentage point. Changes require the matching prior calendar period and the slope requires a common observation period for both tenors. Each value must match the declared series unit. CPI growth uses the month exactly twelve months earlier. Other index and GDP changes are in original units. Independent FRED checks select a complete compatible observation and vintage window without combining pages from different requests.

Feature calculations use Decimal precision 44 with half-even output to eight decimal places. Ratios are fractions unless labeled bp, pp or %. Trailing and rolling fields are calculated on read, so unchanged inputs require no materialized range repair. The small local reader scans a bounded inventory, including full source verification. It is unsuitable for large interactive panels without profiling and batching.
