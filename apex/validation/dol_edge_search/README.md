# Search for a profitable way to trade the DOL on NQ 5m (2026-12-23)

**Result: none found.** 13 helpers scored about 1,125 variants on 2023-2024 data. Three rules passed the training gate and an audit. All three failed the locked 2025 test.

| Rule | Train trades | Train win | Train avg R [95%] | 2025 trades | 2025 win | 2025 avg R [95%] | 2025 points per trade | NQ early 2026 avg R (trades) |
|---|---|---|---|---|---|---|---|---|
| `htf_1` fresh DOL 40+ points away, with the 4h trend, on a pullback | 403 | 30.8% | +0.211 [0.025, 0.397] | 380 | 18.2% | -0.300 [-0.447, -0.122] | -8.67 | +0.042 (103) |
| `quality_1` long only, new liquidity high 30+ points away in an uptrend | 290 | 34.5% | +0.362 [0.151, 0.569] | 221 | 19.0% | -0.275 [-0.475, -0.078] | -6.25 | -0.496 (63) |
| `orb_1` opening-range breakout that agrees with the DOL, target 3R | 393 | 45.8% | +0.170 [0.045, 0.297] | 172 | 44.2% | -0.026 [-0.173, 0.120] | -5.65 | +0.133 (41) |
| Every new target, stop at a third of the distance (reference) | 5,928 | 23.2% | -0.158 | 3,424 | 22.4% | -0.167 | | |

R is the result divided by the risk, after a 1-point cost. At 3:1 a trade needs about 25% wins before costs.

## Method
- Data: the DOL of `apex/APEX_ULTIMATE.pine` from its Python twin, on every bar of NQ 5m (records built in 42 slices with 2,000 warm-up bars each).
- Split before anyone looked: train = Jan 2023 to Dec 2024; locked = 2025, plus NQ and ES from Jan to Apr 2026. The helpers were not told where the locked files were and were told not to look for them.
- `z.py` (scorer) and `final.py` (gate and verdict) were written before any helper result, and their hashes checked before use. Entry = next bar's open, one trade at a time, target and stop in one candle = loss, weekly bootstrap.
- Train gate: 150+ trades, 95% range above 0, all four half-years positive, better than the flipped trade, no look-ahead. Final: 2025 average above 0 with Holm correction. The locked data was opened once.
- Helper families: time, higher-timeframe trend, sweeps, pullbacks, momentum, target quality, volatility, opening range, location, gaps, fading, a small model, stops. All findings: `results/helper_findings.json`.

## Limits
- The locked data was new to these rules, but not to the project: earlier work had already looked at 2025 and 2026 totals for the plain DOL and for the opening-range breakout.
- "None found" covers these ideas, NQ 5m and these exits. It does not prove that no rule exists.
- The locked data has now been used. Any new idea needs new data (or live demo results) as its test.
- Leads seen on train only and not tested further are in the findings file; each was the best of dozens and should be read as likely luck.
- Market data is not included (licence), so the scripts need the local data and records to run again.
