# Why 20% becomes 28%

This is the fictional October Practice example only. The monthly rule uses CHIPS total-return levels. The new company, geography and duration assumptions are synthetic illustrations. No evidence of investment value or trading permission follows from these calculations.

## Walk through the decision

1. Follow the [README](../README.md#compare-a-fictional-portfolio-decision). In Decisions open the semiconductor amount. WORLD holds $40,000 × 10% and CHIPS holds $10,000 × 100%. Halving CHIPS leaves $4,000 + $5,000, or 18% before costs.
2. Open **Explore portfolio**. Change the direct target, sector shock or rate shift and choose **Update comparison**. Switch between ideal and funded figures. Expand a choice to check lots, fees and dollars versus unchanged. Unchanged retains actual positions. Even a target equal to a policy weight can require trades after drift.
3. Open the monthly levels. Eight 100s, 103 and 97 average 100. Only a level strictly above the mean selects 20%. Equality selects 10%. The other 80% stays in WORLD and unallocated target weight goes to CASHX. The October trial has only one eligible month against a 12-month requirement, with 208 returns against 252. The simulation must improve drawdown by 5 percentage points within 1 point of annual growth sacrifice against both controls. No other study qualifies it.
4. Open Meridian’s later context and the linked deterministic note. Inspect the original $90m versus $100m and amended $102m versus $100m. The company result went from −10% to +2%. Only two of three peers are comparable, one declining. The supplier and customer disagree. A corrected filing does not resolve shipments. The note was generated on a different clock and did not drive the rule. In Outcomes, the weekly check at August 8, 2026, 16:00 UTC scores the prediction that revenue would remain below last year after amendment. The amendment contradicts it. Zero of one resolved predictions were correct, with one further claim pending. This check says nothing about the monthly rule’s performance. Use `make analyst-serve SCENARIO=history` separately for four controls, a blocked decision, no search winner and the sealed 2025 test.
5. Return to Decisions. Select follow, resize, defer or skip and update the comparison. Review the exact choice before confirming. Defer keeps the deadline. Skip is explicit. An untouched expiry says nothing about whether a person saw the card. Reload to see the event and private reason. If the response is lost, reload before retrying. The journal is authoritative.
6. In a fresh open run, leave the comparison visible. Run the printed correction command in another shell before the simulated November 2 close. Reload Decisions. The 107 replacement lifts the mean to 101. The 20% target is already held. **Earlier explanation** retains the original arithmetic and journal. To see no response, use the separate expiry command on a fresh run.
7. In another fresh open run, confirm the 12% resize. Run the printed `advance match` command and reload Decisions. It uses your recorded choice to run the fictional catch-up and match the statement. `make recommendation-serve SCENARIO=outcomes` opens a separate, pre-recorded copy of the same example.

## What the numbers mean

| Choice | Semiconductor USD | −30% sector | +20% sector | −30% CHIPS alone |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 14,000 | −4,200 | +2,800 | −3,000 |
| Resize | 10,000 | −3,000 | +2,000 | −1,800 |
| Rule | 9,000 | −2,700 | +1,800 | −1,500 |

These are separate, ideal, one-time shocks on $50,000. At 5 bp per leg, selling 50 shares nets $4,997.50. Rounding toward zero at six decimals buys 49.950024 CASHX for $4,995.0024. Fees total $4.9975012. Cash is $0.0000988 and NAV $49,995.0024988. The rule’s net decline is $2,704.9975012 and rebound gain $1,795.0024988. The $1,500 ideal protection costs $1,000 of ideal upside. A sustained +200 bp move applies −0.25 × 0.02 to bills once. The ideal loss remains $25 at each of three monthly checkpoints. Carry, reinvestment, convexity and equity reactions are excluded.

Only underlying equities enter issuer concentration. Meridian contributes $3,200 + $4,000 and Atlas $800 + $2,000. Minimum shared weights sum to 8% + 2% while actual dollars in these names sum to $10,000. Overlap changes neither NAV nor estimated correlations. US issuer domicile covers 60% of WORLD and 75% of CHIPS, or $31,500. Rank and reciprocal squared-weight concentration exclude bills and cash. A partial file reports known dollars, suppresses ranking and withholds sector shocks. The two composition versions differ by a 5% CHIPS constituent.

The risk window takes the last 61 common XNYS sessions through October 30. CHIPS uses the supplied daily adjusted level. WORLD and CASHX use raw USD closes with no actions in this sample. Flat legs make correlation undefined. Missing levels invalidate the window. For simple returns, mix each day at constant funded weights with zero cash return. Report sample volatility × √252 and maximum loss from the running compounded peak including initial wealth. This cost-free daily rebalance is hypothetical. The execution simulator separately reprices each policy.

## Where did the difference go?

The independent outcomes run uses Phase 3 catch-up. The estimated sale is 40 shares. At the close the simulated 12% policy sells 39.020408 CHIPS and rebalances other legs. The matched statement contains just the 40-share sale at $98 with no fee. Its 400 WORLD × $100 + 60 CHIPS × $98 + $3,920 cash equals $49,800. There is no observed bill trade. Inspect **Reconciliation history** and the statement revisions. A $97 correction breaks the close control. Restoring $98 and rematching restores attribution.

The dollar bridge uses model minus reference, delayed minus model, selected minus delayed and observed minus selected. Separate references are fixed 20%, fixed 15% and frozen holdings. The frozen path carries opening units through the same closes, external flows and corporate actions without new trades. Delayed means a later fill clock. It does not establish a human deferral. The cohort covers published recommendation opportunities and retains later proposal revisions for each opportunity. A matched window needs a confirmed, reconciled book with the same start and end. The 21-session observation is censored. Research validity remains independent of these dollar differences.

## Local snapshot example

The optional `pi/1` Python reader accepts exactly `sample(1)` and `sample(2)` from `recommendations/inputs.py`. Portfolio shows the change without importing it. Reproduce it from `services/api` with the locked environment.

```sh
.venv/bin/python -c 'from app.recommendations.inputs import sample, adapter, NOW; print(adapter(sample(2), NOW, sample(1)))'
```

The envelope contains integer revision, UTC release, ordered opaque IDs p01/p02/p03 mapped to WORLD/CHIPS/CASHX and a typed USD snapshot. Values are decimal strings, quantities in shares, marks in dollars per share. The valuation and release are October 30 at 21:00 UTC. Version 2 moves one $100 CHIPS share to available cash. Both controls total $50,000 with complete positions, no pending or unsettled activity. Identical bytes after canonical serialization are a repeat. Older revisions, ambiguity and other payloads fail closed. Maximum 4 KiB. No provider connection, writeback, file upload or normal portfolio eligibility is implied.
