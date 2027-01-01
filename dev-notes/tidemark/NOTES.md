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
