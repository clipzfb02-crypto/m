# Tidemark: state of work (paused 2027-01-01 by the user, usage limit)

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

## Checks so far (offline runner, not TradingView; not compiled there)
- Validator: 0 errors. Prefix repaint test: PASS (3 cuts). Live repaint test: started, result NOT recorded = not passed.
- Runs without the volatility index too. Runs on 1m, 5m, 4h NQ and 5m ES.
- Is the % honest? touched against shown: NQ 5m Oct-Dec 2026 77.2 / 79.0 (285 targets); NQ 5m mid 2025 76.0 / 78.5 (334);
  NQ 5m with 1m data, late 2025 77.3 / 78.7 (295); ES 5m 2026 77.5 / 78.1 (387). Touch rate, not a win rate.

## Next
1. Close differences 1 to 4 (style "like the reference" as default; keep own name and code). 2. Live repaint test, 1m and 15m, light and dark picture.
3. Independent review. 4. Send only the final file, notify the user. No backtest (user's order).

Tools here: `run.sh`, `eval.py` (touched against shown), `draw.py` (picture), `abs.py` (dots), `cal.py`, `touch.py`, `fit2.py` (movement forecast), `z.py` (zone match), `mk.py` (test data).
They read market data from the scratch folder, which is not in the repo (licence) and may be gone: fetch it again with the Yahoo chart endpoint.
