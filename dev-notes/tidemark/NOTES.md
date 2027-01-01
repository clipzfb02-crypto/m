# Tidemark: state of work (finished build 2027-01-01, sent to the user)

File: `indicators/tidemark.pine` (own code, own name). DOL / APEX untouched. Wait for the user's "continue".
User's last order: "make sure it's exactly like his, perfect 1-to-1", then pause and save all.

## What the public clips and pages of the reference tool show
- **Zones (derived, strong):** middle = previous daily close; top and bottom = close x (1 +/- VXN/100/sqrt(252)),
  VXN = `close[1]` on the daily series read at 18:00 New York, so two closes old. Miss against measured zone centres:
  11 Dec 2026 0.6 points, 16 Dec 0.9, 17 Dec 0.7 (spacing only), 25 Nov 8.9 (1.1 if the 17:00 last trade is the close).
  Which close is used (settlement or last trade) is not settled. Fixed all day. Half height 5 NQ points in the newest clips.
- **% (derived, strong):** 2*(1-Phi(distance/S)), rounded, live with each tick. S = expected move left, about 1.1% of price at night.
  Distance to the middle line fits best in most clips. How S falls with time is not settled: nearly flat at night.
- **Target drawing (seen):** band +/-2.5 points, inner +/-1.25, middle line, tag with price and %, dashed line to 24 candles ahead.
  After a hit only a thin line and a dot stay. A hit counts at the near edge. Deadline 16:00 New York.
- **New target timing (seen, 8 of 8):** on the next half hour mark after a hit (:00 or :30), none shown in between.
- **Dots (seen):** small grey dot on the wick of a candle that enters a zone and turns; old dots disappear later.
- **Small table (seen):** L1, L2, L3 each with Bullish / Bullish lean / Neutral / Bearish lean / Bearish. Rule unknown.
- **NOT knowable from public material:** how the target price and side are picked, the exact dot rule, the exact table rule.
  So a perfect copy cannot be claimed. Seller's own figures: 84.1% of targets touched in a backtest, which the seller says is not a win rate.

## Added 2027-01-01 (user screenshot and more clips; looked at still pictures, not every frame)
- **Target tool's table (user screenshot):** rows Today `100% (8/8)`, All hits `85%`, Missed `15%`, 4H / 1H / 15m each UP or DOWN
  (only DOWN seen). Dark cells, purple numbers, grey missed, light blue direction. These are targets touched, not trades won.
  How the three directions are worked out is not shown. That they help pick the target side is a guess.
- **Maths clip (one picture every 2.5 s, 75 s, no speech):** S_t = S_year*sqrt(t/252); levels at 1 and 2 standard moves; z = (P - Pref)/EM;
  touch chance 2*(1-Phi(k)) = 31.7% at +1 and 4.6% at +2, about 63% a day for either side at 1; zone taps are counted, then "reaction confirmed";
  a mean-reversion formula (Ornstein-Uhlenbeck) as the reason for turns. Its own small print: "reaching is not reacting", "Not every zone holds".
  This agrees with our zone and % formulas. New idea: optional outer zones at 2 standard moves, and a tap count per zone.
- **Five other clips (not the same seller):** (1) momentum system, position = average of 7 signals, results are the maker's own claim;
  (2) expected-range walls from volatility (same idea as our zones) plus option dealer exposure, which needs options data a chart script does not get;
  (3) option pricing and simulated paths with a 5 to 95% band (same family of maths as our %); (4) list of subjects to study; (5) visuals only.
  Usable idea: a vote of several trend signals for the direction rows. Untested.

## Differences still in Tidemark
0. Table must become: Today, All hits, Missed, 4H, 1H, 15m.
1. New target comes on the next candle after a hit, not on the next half hour mark.
2. % is measured to the near edge, with time of day weighting and a forecast of the day's movement.
3. Zone text says who may get absorbed; the panel has no Bullish/Bearish words.
4. Dots never disappear; big and small dot sizes.

## Final build 2027-01-01 (this replaces older numbers)
- Look follows the user's photo: grey zone to the axis, thicker lines, dashed path, two-line tag. Old targets, dots and zone text are off by default.
- User: "each setup has to be A+". New default setting `A+ only`: a target is only set when its start chance is 85% or more. Near, Balanced and Far stay as choices. Table row `Setup` shows the grade.
- A target is dropped under 5% (was 10%), which removes most of the gap between "shown" and "hit".
- Review findings fixed: 09:30 level freshness and timeframes, deadline on 4 hour charts, tap counting, only today's main zones steer the target, one volume formula everywhere (no lower timeframe request), swings of the same day only.

### Backtest (user asked for it after first cancelling it)
NQ 5m, January 2023 to December 2025, the script itself in the offline runner (`long_runs.sh`, `bt.py`):

| Setting | Targets | Said | Touched | Avg distance |
|---|---|---|---|---|
| A+ only | 6,094 | 88% | 88% | 15 / 19 / 27 points (2023 / 24 / 25) |
| Balanced | 4,166 | 78% | 77% | 27 / 34 / 48 points |

Trading every target with a stop at 0.5, 1 or 2 times the distance, 1 point cost: loses in every case (A+ with an equal stop: 47.8% wins, -1.6 points a trade). Same candle touching both counts as a loss.
Other charts, A+ only: NQ 5m late 2026 87.7 touched / 88.2 said (390); ES 5m 88.5 / 88.4 (459); NQ 4H 86.0 / 88.2 (57); NQ 1m 85.2 / 89.0 (only 27).

### What was tried to make it better and did not help (so it is not in the script)
- 16 direction clues one by one, all together (logistic), and two machine learning models (boosting, trees): on unseen 2025 and 2026 prices 48% to 52% right. Trained 2023-24 only. (`feat.py`, `an.py`, `ad.py`)
- A self-correcting %: no clear gain in 2025, slightly worse in 2026.
- Real levels are not touched more often than any price at the same distance, and the zones do not hold more often than random prices. (`lev.py`)

### Checks on the final build
Validator pass, 0 runtime warnings, closed-candle repaint checks pass (prefix 2 cuts, live 6 bars). Offline approximations. NOT RUN: compile in TradingView or the user's chart app.

## Next
- The user pastes it in the chart app; fix any compile error they send.
- Forward demo only.

## Test: does it help when Tidemark and the DOL point the same way (plan written before any result)
- NQ 5m 2023 to 2025. Tidemark's own targets as already run (A+ only, and Balanced). DOL = `apex/APEX_ULTIMATE.pine`, default settings, run on pieces of 6,000 candles, the first 1,500 of each are warm-up and not used.
- At the candle where a Tidemark target is set: the DOL's shown target above price = up, below = down, none = no view. Groups: agree, disagree, no view.
- It is added to the script only if, for the same setting, "agree" beats "disagree" in both periods (2023-24 and 2025) on both measures: touched minus said, and the result of an equal stop after 1 point cost; and the equal-stop result of "agree" is above zero in both periods with a t of 2 or more over all days. One version, nothing tuned.

### Result of that test: FAIL, so it is not in the script
Equal stop, after 1 point cost, NQ 5m 2023 to 2025. Counted twice, independently, with the same numbers.

| Setting | Group | Targets | Said | Touched | Points a trade (t) |
|---|---|---|---|---|---|
| A+ only | agree | 2,507 | 88.4 | 87.5 | -1.42 (-3.2) |
| A+ only | disagree | 3,520 | 88.4 | 87.6 | -1.78 (-4.6) |
| Balanced | agree | 1,645 | 78.3 | 76.5 | -1.36 (-1.4) |
| Balanced | disagree | 2,459 | 78.5 | 77.6 | -1.59 (-1.7) |

- "No view" has only 67 and 62 targets: nothing can be concluded from it.
- A flaw found in `bt.py`: when only the near edge of the target is touched, it closes the trade one candle too early. The trade losses above and in the backtest section are therefore a bit too large (A+ all targets: -1.6 as published, between -1.1 and -1.3 when corrected). They stay losses; the verdict does not change.

## Every asset, every timeframe, and the photo look (2027-01-01, after the user could not see it on BTC 4h)
- User: "make it exactly like the video", "for every time frame and for every asset", then "why is there so many boxes? Isn't there supposed to be one box ... the last photo is the only good one".
- Now ONE box and ONE target by default, as in the photo (setting Boxes: All shows the three zones). The box is the zone behind the move, on the other side of the target, and on the screen if one is. It is picked when a period starts or a target is set, and changes earlier only when it has left the screen. Table off by default, because the photo has none.
- Box height is a share of the screen, so it looks the same everywhere. Two invisible lines make the auto scale include the box and the target.
- 12 check agents and one judge went through assets, timeframes, look, Pine rules and odd data. Fixed: last candle of a month, quarter or year was not counted; time left above 4h was miscounted; the last half hour of a stock's day was never learned; the opening of stocks was treated as calm; stocks with NQ or NAS in the name were treated as an index; foreign stocks used US hours; nothing was drawn with a short history; prices now read 28,133.25.
- Tried and not used: learning the size for crypto too (mixed: some coins better, some worse).
- Also tried and not used: averaging candle sizes instead of squares above 4 hours (8 charts: within 1 point either way).

### Results of the sent file (A+ only, said about 88 on every chart; offline runs, 0 runtime warnings in all)
- 5m: NQ 87.7, ES 87.5, YM 87.5, RTY 88.5, BTC 88.1, AAPL 86.1, NVDA 87.5, SPY 88.2, S&P index 88.7. EURUSD 83.4 (coarse Yahoo prices).
- 15m to 1h: NQ 15m 87.4, NQ 1h 87.6, gold 1h 86.8, EURUSD 1h 85.2, MSFT 1h 86.7, ETH 1h 86.9, SOL 1h 88.0 (Binance data; the Yahoo coin files gave 81 to 85).
- 4h and up: NQ 4h 89.6, BTC 4h 89.4, NQ 8h 88.4, NQ 12h 88.7, NQ weekly 87.9, BTC daily 87.2, BTC monthly 89.3 (75).
- Too high by 2 to 4 points on DAILY charts of stocks, indexes and gold: NQ 86.1, gold 85.5, MSFT 85.0, S&P 83.8, AAPL 83.6. Mostly levels below price: these markets drifted up. EURUSD and silver daily (80 and 79) are bad Yahoo files, do not judge on them.
- NQ 5m and ES 5m: Target, Targets and Reached are the same as in the earlier sent file on every candle (13,343 and 16,000).
- Repaint checks, closed candles and live candles, on NQ 5m, NVDA 5m, EURUSD 1h, BTC 4h, gold daily: 10 of 10 pass (offline approximation).
- All display settings switched on together: no errors (NQ 5m, BTC 4h). Odd data (30 candles, gaps, no volume, penny prices, negative prices): no errors.
- NOT RUN: compile of this version in the user's chart app, and the auto scale lines there.

## Target replaced under 20% (2027-01-01, user's choice)
- User saw 15% on the chart ("his was above 60% every time, mine 15%"). Explained: start chance is 85% or more, 15% was the live chance of a target that had gone wrong. Given the choice between 20% and "always above 60%", the user chose "replace under 20%".
- New setting `Replace the target under (%)`, default 20 (was fixed at 5). Checked on closed candles; inside a candle the live % can dip lower for a moment. Never above 70% of the start chance, so the Far setup does not drop a target at once.
- The price of it: more targets count as missed. Said is still about 88. Touched, old rule -> new: NQ 5m 87.7 -> 84.7, ES 5m 87.5 -> 85.9, BTC 4h 89.4 -> 87.1, NQ 4h 89.6 -> 88.1, NQ 1h 87.6 -> 87.2, BTC 5m 88.1 -> 85.6, gold 1h 86.8 -> 86.2, NQ daily 86.1 -> 84.9, gold daily 85.5 -> 84.0, S&P daily 83.8 -> 81.9. With 60: NQ 5m 72.5, BTC 4h 78.0 and about twice as many targets.
- Checks: 39 charts and odd-data files, 0 runtime warnings, no candle closed with a target under 20%. Repaint checks (closed and live candles, 5 charts): 10 of 10 pass, offline approximation. NOT RUN: compile in the user's chart app; trading result of the new rule.
- Video watched (touch and finish odds on ES, 112 s): same touch formula as ours; new to us only "next hour is wider after a wild hour" (ARCH). Offered as a test, not ordered yet.


## Test: last hour and real past moves instead of the bell curve (plan written before any result, 2027-01-01)
Ideas from the public video on touch odds. NQ 5m, every half hour of every day, distance 0.15 to 1.0%, up and down. Base = the script's own formula (day forecast, weight 0.5, trim 0.95).
- M1 last hour: remaining variance + g x (last hour against what was expected, minus 1) x the share of the coming half hours, fading by rho each half hour. g, rho and one scale fitted on 2023-24 only.
- M2 past moves: the touch curve read from the 2023-24 moves divided by their expected size, instead of the normal curve. M3 = both.
- Control: base with only the scale refitted, so a gain cannot come from the scale alone.
- Adopted only if Brier and log loss are both lower than base AND control in 2025, in NQ 2026 and in ES 2026 (no refit for ES), with a day-by-day t of 2 or more over all unseen days, the Brier gain is 1% or more, and said against touched is not worse. One version, nothing tuned afterwards.

### Result of that test: FAIL, so nothing was added (`arch.py`)
Fitted on 488 days of 2023-24: g 0.62, rho 0.39, scale 1.035 (control 1.034). Brier against base on unseen days, minus = better:

| | NQ 2025 (235 days) | NQ 2026 (86) | ES 2026 (49) | t, all unseen days |
|---|---|---|---|---|
| Control (scale only) | +0.70% | +1.46% | +0.82% | -5.5 |
| M1 last hour | +0.34% | +0.97% | +0.55% | -3.4 |
| M2 past moves | +0.35% | +0.70% | +0.35% | -4.1 |
| M3 both | +0.02% | +0.28% | +0.11% | -0.9 |

Both ideas beat the control by a little, but none beats the formula already in the script. Caveat: the script's trim of 0.95 was chosen earlier with 2026 prices in view, so the base has a small head start in 2026 (not fitted on 2025 scores). Not tuned further, as the plan said.

## Look again: long but not endless, and the % always readable (2027-01-01)
- User: the box and the target were "infinitely long" and the % could not be seen. Causes, found by running the script in the chart app itself (dmcharts.com opens without a login): the bars were extended for ever; the tag sat 24 candles ahead while the app keeps about 10 free candles on the right; on a dark chart the greys were nearly invisible.
- Now: both bars start 100 candles back and end 15 candles past the last one, and move with price (two length settings). Background setting `Auto` reads the chart colour. Box 5% of the chart height, as in the photo. The % is also in the status line next to `TIDE`.
- Between two targets the last one stays, marked REACHED, MISSED or REACHED LATE (late still counts as missed). Before, the chart showed no target at all after the last candle of a day.
- Fixed: with few loaded candles the box collapsed to a thin line.
- Targets, chance, hits and counts are the same as in the last sent file on every candle: NQ 5m (6,000), ES 5m (5,000), BTC 4h (3,000).
- Seen in the app: BTC 1m, 5m, 24m, 4h and NAS100 5m (Pepperstone), desktop and phone size, beige, white and dark. For the whole tag to stay in view: Chart settings, Canvas, Margins, Right = 35 (kept after a reload). On a phone-size screen the app shows fewer free candles, so the chart must be dragged left to see the tag.
- Not possible from a script in that app: the grey price tag on the right price scale.
- Checks of the final file: 33 charts and odd-data files and 2 runs with all display settings on, 0 runtime warnings. Repaint checks (closed and live candles, 5 charts) 10 of 10 pass, offline approximation; the EURUSD live one on the last 5,000 candles (it timed out on the full file).

### Would a taller box be better? (user question, 2027-01-01; nothing changed in the script)
Test `boxsize.py`: NQ 5m, 765 days 2022-12 to 2025-12 (and 50 days late 2026), box of 1x, 1.5x, 2x, 3x, 4x today's height, same target price for every size (0.15 or 0.30 of the expected daily move past the middle), same-candle doubt = loss, 1 point cost, 12 random prices a day as control.
- The user's picture is right: when price touched a box and later reached the near target, it first went through the far side of the box 67% of the time (1x). With 2x: 57%, 4x: 44%.
- Buying the touch with the stop past the box: 1x wins 26%, -0.18 R; 2x wins 44%, -0.13 R; 4x wins 61%, -0.09 R. More wins, but the stop grows as fast, so every size loses.
- Going through and then closing back out within 12 candles, stop behind the spike: 1x 48% wins, -0.02 R (t -0.5); 1.5x +0.03 R (t 0.6); 2x +0.04 R (t 0.9); 3x -0.04 R. About break-even, no proven edge. Much less bad than buying the touch.
- The zones do about the same as random prices in the long sample. Late 2026 is too small to read (30 to 75 trades).
- A taller box is already a setting: Size (1 to 4).

### Big search after that question (2027-01-01; nothing changed in the script)
`apex/validation/profit_hunt/README.md`. The bounce at the box has no edge. Going with the day beyond the outer box made money in 2011-2022 but failed the locked 2023-2026 exam (still slightly above zero, not separable from luck). So no alert or signal was added to Tidemark.
