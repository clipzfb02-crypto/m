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

## 5. Should the shown target stay longer? (31 December 2026, DEV-107)
The rule was fixed before any result (`code/hold_len.py`). The real script ran in PineTS on the Nasdaq 100 and S&P 500 index CFD (2010 to 2022) and NQ futures (2022 to 2025). N = bars in a row a much nearer target must lead before it takes over. The 5m pieces are about three weeks of May each, 4,000 bars: Nasdaq 100 in 2013, 2017 and 2021, S&P 500 in 2012, 2015 and 2020, NQ futures in 2023 and 2025. The 4h pieces are 3,000 bars each, three per index, and all of NQ futures December 2022 to 2025.

| 5m, 8 pieces | Changes per 100 bars | Reached before dropped | Touched within 60 bars | Equal stop: target first |
|---|---|---|---|---|
| N 2 (BALANCED, now) | 13.6 | 56.1 | 69.8 | 47.0 (3,652 targets) |
| N 6 | 8.4 | 63.2 | 63.5 | 47.7 |
| N 12 | 6.6 | 66.0 | 60.5 | 48.1 |
| N 24 | 5.5 | 68.6 | 58.4 | 47.9 |
| never (LOCK) | 5.3 | 70.0 | 58.0 | 48.7 (1,424 targets) |

| 4h, 7 pieces | Changes per 100 bars | Reached before dropped | Touched within 60 bars | Equal stop: target first |
|---|---|---|---|---|
| N 2 (BALANCED, now) | 17.9 | 58.1 | 74.8 | 46.8 (3,281 targets) |
| N 6 | 11.0 | 64.4 | 68.9 | 46.5 |
| N 12 | 8.6 | 67.5 | 63.2 | 46.8 |
| N 24 | 7.0 | 68.8 | 60.4 | 48.3 |
| never (LOCK) | 6.6 | 69.4 | 58.3 | 47.5 (1,211 targets) |

**No variant passed**, so the default stays BALANCED. The rule allowed a loss of 5 points in "touched within 60 bars"; the smallest loss was 5.9 (N 6, 4h) and 6.3 (N 6, 5m). LOCK is in the script as an option, because fewer changes is what the user asked for. It does not win more: the differences in the last column are within chance.

## 6. PoT on 1h and 4h (DEV-107)
Rule fixed first (`code/pot_htf.py`): the form with the lower log loss on 2022 to 2026 futures, then within 3 points overall and 8 in every tenth on index prices (4h: 2010 to 2022; 1h: parts of 2011 to 2022), for each market and both.

| | Bars | Said | Seen | Worst tenth | Result |
|---|---|---|---|---|---|
| 1h Nasdaq 100 | 15,886 | 0.742 | 0.767 | 0.04 | pass |
| 1h S&P 500 | 15,895 | 0.747 | 0.774 | 0.05 | pass |
| 4h Nasdaq 100 | 17,666 | 0.715 | 0.748 | 0.12 | **fail** |
| 4h S&P 500 | 17,655 | 0.725 | 0.750 | 0.06 | pass |

So PoT is shown on 1h (Nasdaq 100 and S&P 500 only) and not on 4h. The 1h check used 8 evenly spread stretches of 2,000 bars per market, not every bar. On 1h PoT is about 2 to 3 points too low. On those 1h bars, with a stop as far away as the target, 46.5 of 100 won, 51.4 lost and 2.1 did neither.

**With LOCK on** the targets are farther away, so PoT was checked again on LOCK targets with the same limits (`code/pot_lock.py`):

| LOCK | Bars | Said | Seen | Worst tenth | Result |
|---|---|---|---|---|---|
| 5m Nasdaq 100 | 16,598 | 0.556 | 0.581 | 0.06 | pass |
| 5m S&P 500 | 9,929 | 0.566 | 0.579 | 0.06 | pass |
| 1h Nasdaq 100 | 15,417 | 0.571 | 0.600 | 0.07 | pass |
| 1h S&P 500 | 15,424 | 0.565 | 0.605 | 0.06 | **fail** |
| 5m YM | 7,853 | 0.544 | 0.485 | 0.12 | **fail** |
| 5m RTY | 7,848 | 0.561 | 0.577 | 0.08 | pass |
| 1m NQ | 11,783 | 0.534 | 0.501 | 0.06 | **fail** |
| 1m ES | 11,761 | 0.545 | 0.536 | 0.06 | pass |
| 5m Bitcoin | 11,792 | 0.527 | 0.474 | 0.09 | **fail** |
| 15m Bitcoin | 11,810 | 0.539 | 0.491 | 0.08 | **fail** |

A group is shown only if every market in it passes. So with LOCK on, PoT shows only on 5m charts of the Nasdaq 100 and S&P 500.

## 7. The DOL on 4h, and tight stops
These replace numbers from before 31 December 2026, which read each side's best level instead of the shown target (`code/dol_4h_equal_stop.py`, `code/dol_4h_tight_stop.py`). Before costs, unless noted.

| 4h, stop as far away as the target | Targets decided | Target first (95% range) |
|---|---|---|
| NQ futures, December 2022 to April 2026 | 939 | 51.5 of 100 (48.4 to 54.5) |
| ES futures, March 2025 to April 2026 | 268 | 48.5 of 100 (42.6 to 54.3) |

Tight stops, NQ, December 2022 to December 2025, 857 targets, followed on 5m bars, with 1 point of cost. R = the amount risked.

| Stop | Won of 100 | Average per trade (95% range) | Longest losing run |
|---|---|---|---|
| 10 points | 10.4 | -0.06 R (-0.38 to +0.32) | 62 |
| 20 points | 17.7 | +0.01 R (-0.20 to +0.24) | 29 |
| 30 points | 24.5 | +0.06 R (-0.10 to +0.22) | 18 |
| 50 points | 33.4 | +0.03 R (-0.10 to +0.15) | 16 |

Every range includes zero, so none of this is proven to make or lose money. The rule S / (S + D) (stop S, target distance D) described how often the target came before the stop within 1 point of 100 on 2010 to 2022, 1h and 4h: a tighter stop wins less often by just as much as it pays more. The script shows no stop maths (R-106).

## 8. New outside data (DEV-107)
Three steps, fixed before the data was collected: find on 2011 to 2016 (Nasdaq 100 and S&P 500 4h targets), confirm on 2017 to 2022, last check on NQ futures from December 2022 to 2025. Only a signal that passes all three goes into the script. The people who collected the data never saw the outcomes; separate checkers looked for values that were not yet public at the time, corrected three series and rejected one.

| Data | Signals tried | Found | Confirmed |
|---|---|---|---|
| Real buy and sell volume and order book of the Nasdaq 100 and S&P 500 perpetuals (`flow_real.py`, own rule, 2026) | 18 | 0 | 0 |
| Futures positions (CFTC, weekly) and option put/call volumes (Cboe, to 2019) (`positions.py`) | 11 | 1 (put/call total) | 0 |
| 28 series: central-bank liquidity, Treasury cash, yields, funding stress, financial conditions, market breadth, chip stocks, copper/gold, junk bonds, fund flows, margin debt, short interest, option volume, momentum, volatility, calendar rules (`signals.py`) | 51 | 3 (about 3 expected by luck) | 0 |

**Nothing passed, so nothing was added.** This data and 2010 to 2022 are now used up as a test set for these ideas.

## 9. Sweep, strong candle, gap, return (DEV-107)
A common setup from trading notes, as one fixed rule (`code/sweep_setup.py`): price runs past the previous day's, Asia's or London's high or low and closes back inside, during 02:00 to 05:00 or 08:30 to 11:00 New York; a strong candle the other way leaves a gap; entry at the gap; stop beyond the sweep. Four filters (none, premium/discount, 1-hour bias, both) and two targets (1R, 2R) make 8 tests. Two people coded it without seeing each other's work.

**None passed.** After costs, all 8 lost in 2010 to 2016 (-0.03 to -0.36 R a trade, both markets together). The setup is rare: 222 trades in 12 years on both markets. Without filters and with a 1R target it did worse than random entries in 2010 to 2016 (-0.33 against -0.14 R). Nasdaq alone was positive in 2017 to 2022 (41 trades), but negative before, and the S&P 500 was negative in the same years, so that is no proof.

As a filter for the DOL target it did not help either: targets with the setup before them reached the target first no more often than the others (143 and 118 targets, slightly less often in both periods, within chance).

## Limits
- The long history (2010-2022) is the cash-index CFD of the Nasdaq 100 and the S&P 500 in the free 1-minute files of a public data site, not the futures themselves. It has no volume, so order flow could not be tested before 2023. Its clock is New York time until the end of 2018 and five hours behind London from 2019; this was found and corrected before any result was read.
- Order flow from 1-minute candles is an estimate. True order-book ("level 3") data is not available to a chart script and was not tested.
- Real fills, slippage beyond the flat cost, and live trading were not tested.

## 10. STEADY, the new default (31 December 2026, DEV-108)
The user wanted a target that changes only when that is reasonable, and that is not locked. STEADY is the N 12 row of section 5: a much nearer target takes over after 12 bars in a row. No new value was searched for. It did **not** meet section 5's rule for a new default ("touched within 60 bars" falls from 69.8 to 60.5 on 5m and from 74.8 to 63.2 on 4h; the limit was 5 points), so it is the user's choice. It does not win more (48.1 against 47.0 of 100 on 5m, 46.8 against 46.8 on 4h).

PoT on STEADY targets, same rule and pieces as for LOCK (`code/pot_lock.py WORK_FOLDER steady`):

| STEADY | Bars | Said | Seen | Worst tenth | Result |
|---|---|---|---|---|---|
| 5m Nasdaq 100 | 16,594 | 0.588 | 0.617 | 0.06 | pass |
| 5m S&P 500 | 9,923 | 0.585 | 0.585 | 0.06 | pass |
| 1h Nasdaq 100 | 15,416 | 0.618 | 0.640 | 0.05 | pass |
| 1h S&P 500 | 15,422 | 0.623 | 0.664 | 0.07 | **fail** (4.1 points) |

So in STEADY, PoT shows only on 5m charts of the Nasdaq 100 and S&P 500. 5m YM and RTY, 1m and Bitcoin: NOT RUN, so PoT is hidden there.

## 11. TP1, a nearer first target (1 January 2027, DEV-110)
Rule and limits were fixed first. TP1 is set once per target: the level nearest halfway, else the halfway price (97 to 99 of 100 times). Code: `code/tp1.py`. STEADY mode, real script in PineTS. "Won" and R are before costs; trades overlap, so the chance ranges are wider than simple ones.

| | 5m, 8 pieces | 5m, 6 new pieces | 4h, 7 pieces |
|---|---|---|---|
| Ended targets with a TP1 | 1,280 | 936 | 984 |
| TP1 reached before the target changed, of 100 | 71.6 | 71.5 | 68.7 |
| Target reached, same targets | 58.4 | 59.2 | 54.6 |
| Stop as far as the target: all out at the target | 48.9 won, -0.02 R | 45.0, -0.10 R | 48.7, -0.03 R |
| ... all out at TP1 | 65.6 won, -0.02 R | 60.6, -0.09 R | 64.3, -0.04 R |
| ... half and half | -0.02 R | -0.10 R | -0.03 R |
| Stop half as far: all out at the target | 31.0 won, -0.07 R | 29.4, -0.12 R | 34.5, +0.03 R |
| ... all out at TP1 | 47.6 won, -0.05 R | 45.5, -0.09 R | 48.1, -0.04 R |
| ... half and half | -0.06 R | -0.11 R | -0.00 R |

**TP1 is hit more often and makes no money by itself.** +0.03 R is within chance. PoT on TP1 failed on the Nasdaq 100 (said 68, seen 72 and 74), so it is not shown.

**Why targets miss.** On 5m, 66 of 100 ended targets were reached, 16 to 17 were left more than 6.6 ATR behind and 17 to 18 were replaced by a much nearer one. Distance decides most of it: of targets that started 1 ATR away or nearer, 80 to 95 of 100 were reached; at 3 to 4 ATR about 42; above 4 ATR 23 to 29 (4h: 86 to 94, 32 and 14).
