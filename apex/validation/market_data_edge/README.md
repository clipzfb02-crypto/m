# Does order flow, options or macro data give the DOL target an edge? (2026-12-23)

**Short answer: no proven edge.** The data is in the indicator as information only.

The user asked to put order flow, options and macro data into the indicator and to look for an edge on NQ and ES with a long history. No market data is stored here (licences forbid it); the code in `code/` shows how each result was made. Paths in it point to a working folder that is not kept.

## 1. Order flow, options and macro data as a filter or a trade rule
- Data: NQ 5m, January 2023 to 15 April 2026, 222,539 bars. Order flow estimated from 1-minute candles. Options, daily: VIX, VXN, VIX9D, VIX3M, VVIX, SKEW, an estimate of dealer gamma, and the dark-pool buying share. Macro, daily: 10-year yield, dollar, and the times of the jobs report, CPI and the Fed.
- More than 700 variants by 9 helpers, checked by 2 more: flow with the move 75, flow against it 78, flow and VWAP 89, options 87, gamma and dark pools 75, macro 74, events 64, a model 59, target accuracy 109. The pass rules were fixed first (`code/TASK.md`).
- No trading rule passed. Two accuracy filters passed. Both were then run once on new data (June to December 2026), and both failed. "Edge" is target-first minus mirror-first, so 0 is a coin flip:

| Filter | Before: n, edge | New data, Jun-Oct: n, edge | New data, Oct-Dec: n, edge |
|---|---|---|---|
| accuracy | 2,162, +0.061 | 62, -0.065 | 309, -0.110 |
| flow and VWAP | 1,022, +0.075 | 167, -0.108 | 93, -0.247 |
| all scored targets | 26,879, -0.006 | 4,164, -0.005 | 1,505, -0.033 |

June to October 2026 comes from the QQQ perpetual, rescaled to NQ prices, because no NQ file covers those months. That test data is now used up. Left out of "all scored targets": new targets less than 4 points away, targets with both sides touched in one candle, and incomplete windows (2,783 of 29,662 in the first column).

## 2. Opening-range breakout, NQ and ES, November 2010 to 2022
Average result per trade in R after costs. None passed.

| Rule | NQ | ES |
|---|---|---|
| T1 | -0.092 (3,027 trades) | -0.105 (3,029 trades) |
| T3 | -0.023 (p 0.83) | -0.052 |

In 2026: June to October T1 -0.119, T3 -0.233 (105 trades); October to December T1 -0.172, T3 -0.183 (41 trades). The small plus seen in the head-to-head test of 2023-2025 did not hold.

## 3. The DOL target in six years of 2012 to 2022, Nasdaq 100 and S&P 500
5m bars of 2012, 2014, 2016, 2018, 2020 and 2022, price-only twins of the engine. NQ and ES here mean the index CFD, see the limits below. The script was fixed before any result (`code/dol_long.py`).

| | Targets | Target first | Target-first minus mirror-first |
|---|---|---|---|
| NQ | 49,231 | 46.5 to 48.4 of 100 by year | -0.006 |
| ES | 45,986 | 47.0 to 49.3 of 100 by year | +0.003 |

So which side is touched first is a coin flip on both markets. Two trade rules made on 2023 to 2026 data, average R per trade:

| Rule | NQ | ES |
|---|---|---|
| A big-candle push toward the DOL | -0.30 (517 trades) | -0.08 (387 trades) |
| B big-bar reversal toward the DOL | -0.11 (274 trades) | +0.13 (192 trades, p 0.23) |

None passed (Holm over the 4 tests).

## 4. PoT (the chance of a touch)
The chance that price trades through the shown target within 60 bars is 2 x the normal tail beyond distance / usual move (ARCH section 20.2 R-168).

- **First version** (the usual move is the same at every hour): right on average (said 68, seen 69 of 100, 2023 to 2026), but up to 18 points wrong by time of day. A separate checker found this.
- **Second version** (hour table made on January 2023 to December 2024): better on 2025 to April 2026 and on ES, worse on June to December 2026. Rejected by the rule fixed before the fit.
- **Final version**: the average of the hour tables of five data sets of 2023 to 2026, fixed with its test rule before the 2012 to 2022 check. Better than the first version in 12 of 12 market-years. The first start of this check stopped on a file-loading error before any result; only the loading was changed.

| 2012 to 2022, 5m index CFD | Bars | Said | Seen | Mean error by hour, first version | Final version |
|---|---|---|---|---|---|
| NQ | 411,412 | 0.695 | 0.695 | 0.095 | 0.030 |
| ES | 400,569 | 0.697 | 0.694 | 0.080 | 0.033 |

By size, NQ and ES together: said 25, seen 28 to 30; said 45, seen 46 to 47; said 65, seen 65; said 85, seen 83 to 85; said 93 to 94, seen 92 to 93. Below 20 the real share is a little higher than PoT says. Single hours of single years were up to 20 points off.

**Other charts** (rule fixed first: within 3 points overall and within 8 in every tenth, for the group and each market): 1m NQ and ES, Bitcoin 5m and 15m, and YM and RTY 5m passed. The 1m and Bitcoin charts use the first version (the same usual move at every hour): mean error by hour 5 to 7 points, largest 13 to 17; the rule did not test hours. 1m YM and RTY were not tested. 15m index charts and gold did not, so PoT is not shown there.

**A touch is not a win.** With a stop as far away as the target, 44.9 of 100 won, 48.3 lost and 6.8 did neither (276,883 bars, 2023 to 2026, before costs). Every bar counts, so the windows overlap; these are not separate trades. The target must be passed, the stop only touched; both in one bar counts as lost.

## Limits
- The long history (2010-2022) is the cash-index CFD of the Nasdaq 100 and the S&P 500 in the free 1-minute files of a public data site, not the futures themselves. It has no volume, so order flow could not be tested before 2023. Its clock is New York time until the end of 2018 and five hours behind London from 2019; this was found and corrected before any result was read.
- Order flow from 1-minute candles is an estimate. True order-book ("level 3") data is not available to a chart script and was not tested.
- Real fills, slippage beyond the flat cost, and live trading were not tested.
