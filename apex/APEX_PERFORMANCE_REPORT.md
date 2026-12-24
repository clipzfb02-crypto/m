# APEX ∞ · Performance report

Build `3d5718de…`, Phase 6, 2026-12-23. APEX gives targets, not trades. There is no backtest of trades here, because BUY/SELL was removed (R-106). Past data, also used for the design. **No promise about the future.**

## How often the shown target was reached

Default settings, 60 bars ahead, Python build (report RT-21; no pass rule).

- **Reached in 60 bars:** share of candles whose shown target was traded within the next 60 bars.
- **Ended reached:** share of shown targets that ended by being reached, and not by being replaced or dropped.
- **Without the hold rule:** the same engine showing its newest first choice on every candle.

| Chart | Reached in 60 bars | Ended reached | Changes per 100 bars | Without hold: reached | Without hold: changes |
|---|---|---|---|---|---|
| ES 1h | 82% | 63% | 18.2 | 84% | 31.8 |
| NQ 1h, 13 months | 82% | 61% | 18.7 | 85% | 32.1 |
| NQ 1h, 3 years | 79% | 62% | 18.4 | 82% | 31.7 |
| YM 1h | 82% | 65% | 19.9 | 83% | 31.4 |
| RTY 1h | 69% | 58% | 19.0 | 80% | 34.1 |
| CL 1h | 78% | 59% | 18.4 | 81% | 32.1 |
| GC 1h, short file | 65% | 57% | 17.0 | 71% | 34.5 |
| BTC 1h, 2012-2026 | 74% | 60% | 16.9 | 79% | 32.4 |
| ES 5m | 69% | 58% | 13.0 | 74% | 21.6 |
| NQ 5m, 3 months | 69% | 58% | 13.3 | 74% | 22.1 |
| NQ 5m, 3 years | 68% | 57% | 13.4 | 74% | 22.1 |
| YM 5m | 71% | 58% | 13.6 | 75% | 22.0 |
| RTY 5m | 69% | 57% | 13.4 | 74% | 22.1 |
| CL 5m | 67% | 56% | 13.3 | 73% | 22.1 |
| GC 5m | 70% | 56% | 14.1 | 73% | 22.6 |

**The trade-off.** The hold rule cuts changes by 37 to 51%. The price for that is 1.5 to 11 points less reach per candle. This is the "Balanced" option that the user chose.

**Why the shares are high.** The target is usually near. Random levels at the same distance are reached about as often (APEX_STATISTICAL_VALIDATION.md). These numbers describe how the target behaves. They are not an edge.

## Against simple baselines

| Baseline | Result |
|---|---|
| random level at the same distance | no difference: -0.2 points, 95% interval -0.6 to +0.1 |
| no hold rule | fewer changes, a little less reach (table) |
| trade baselines | out of scope (DEV-56) |

## Budgets

22 of 64 plot counts and 8 requests in use: PASS. Speed on TradingView or fbcharts was never measured. On a very long 1-minute chart, watch for a timeout message.
