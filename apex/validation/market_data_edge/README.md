# Does order flow, options or macro data give the DOL target an edge? (2026-12-23)

**Short answer: no proven edge.** The data is in the indicator as information only.

The user asked to put order flow, options and macro data into the indicator and to look for an edge on NQ and ES with a long history. No market data is stored here (licences forbid it); the code in `code/` shows how each result was made. Paths in it point to a working folder that is not kept.

## 1. Order flow, options and macro data as a filter or a trade rule
- Data: NQ 5m, January 2023 to 15 April 2026, 222,539 bars. Order flow estimated from 1-minute candles. Options, daily: VIX, VXN, VIX9D, VIX3M, VVIX, SKEW, an estimate of dealer gamma, and the dark-pool buying share. Macro, daily: 10-year yield, dollar, and the times of the jobs report, CPI and the Fed.
- About 726 variants by 9 helpers, checked by 2 more: flow with the move 75, flow against it 78, flow and VWAP 89, options 87, gamma and dark pools 75, macro 74, events 64, a model 59, target accuracy 109. The pass rules were fixed first (`code/TASK.md`).
- No trading rule passed. Two accuracy filters passed. Both were then run once on new data (June to December 2026), and both failed. "Edge" is target-first minus mirror-first, so 0 is a coin flip:

| Filter | Before: n, edge | New data, Jun-Oct: n, edge | New data, Oct-Dec: n, edge |
|---|---|---|---|
| accuracy | 2,162, +0.061 | 62, -0.065 | 309, -0.110 |
| flow and VWAP | 1,022, +0.075 | 167, -0.108 | 93, -0.247 |
| all targets | 26,879, -0.006 | 4,164, -0.005 | 1,505, -0.033 |

June to October 2026 comes from the QQQ perpetual, rescaled to NQ prices, because no NQ file covers those months. That test data is now used up.

## 2. Opening-range breakout, NQ and ES, November 2010 to 2022
Average result per trade in R after costs. None passed.

| Rule | NQ | ES |
|---|---|---|
| T1 | -0.092 (3,027 trades) | -0.105 (3,029 trades) |
| T3 | -0.023 (p 0.83) | -0.052 |

In 2026: June to October T1 -0.119, T3 -0.233 (105 trades); October to December T1 -0.172, T3 -0.183 (41 trades). The small plus seen in the head-to-head test of 2023-2025 did not hold.

## 3. The DOL target over 12 years, NQ and ES
@LONG@ (the run is not finished yet)

## 4. PoT (the chance of a touch)
@POTR@ (the check is not finished yet)

## Limits
- The long history (2010-2022) is the cash-index CFD of the Nasdaq 100 and the S&P 500 in the free 1-minute files of a public data site, not the futures themselves. It has no volume, so order flow could not be tested before 2023. Its clock is New York time until the end of 2018 and five hours behind London from 2019; this was found and corrected before any result was read.
- Order flow from 1-minute candles is an estimate. True order-book ("level 3") data is not available to a chart script and was not tested.
- Real fills, slippage beyond the flat cost, and live trading were not tested.
