# Head-to-head test of the project's indicators (NQ 5m, Dec 2022 to Dec 2025)

Same bars, same 1.0-point round-trip cost, no parameter fitting. `slice.py run K` tests one slice, `slice.py report` adds the slices up,
`worker.sh K N` runs a share of the slices on one machine. `results/` holds sums and counts only; market data is never committed.

- `early` DOL Engine from the "liquidity" chat, `v2` older DOL of this project, `apex` current indicator (Python twin), `lfp` Liquidity Flow Pro, `xau` the gold script.
- Target indicators: every new target is traded from the close with the stop 1, 1/3 or 1/6 of the target distance away. A candle that touches both counts as a loss. Mirror = same distance on the other side.
- `xau`: PineTS has no broker, so a temporary copy switches off one broker-position check and the script's own trade tracking closes trades. Its own exits are counted as the script counts them, which can favour it inside one candle.

## Results (all 42 slices of all 5 scripts, 207,752 bars, 2026-12-23)

Average points per trade after the 1-point cost, with the weekly-bootstrap 95% range. Rows 1 and 5 come from separate Python tests on the same data file and cost.

| # | Indicator | Trades | Win % | Points per trade | 95% range |
|---|---|---|---|---|---|
| 1 | Opening-range breakout, target = stop | 732 | 55.9 | +10.18 | 3.97 to 16.86 |
| 2 | Gold script, own exits | 6,491 | 51.3 | +0.03 | -1.54 to 1.65 |
| 3 | Liquidity Flow Pro, 1:1 | 19,640 | 48.3 | -0.40 | -3.12 to 2.05 |
| 4 | APEX (current), 1:1 | 27,681 | 47.3 | -1.79 | -2.34 to -1.29 |
| 5 | Old Buy/Sell | 801 | 36 | -1.98 | -18 to 15.7 |
| 6 | DOL from the "liquidity" chat, 1:1 | 11,459 | 48.0 | -2.05 | -2.61 to -1.47 |
| 7 | Older DOL v2, 1:1 | 13,054 | 49.2 | -2.81 | -5.02 to -0.43 |

- Only the breakout is clearly above zero. Rows 2, 3 and 5 cannot be told apart from zero; rows 4, 6 and 7 clearly lose.
- Tighter stops (3:1, 6:1) do not make any target indicator profitable.
- Targets reached within 60 bars against the same distance on the other side: APEX 68.2% / 68.2%, liquidity-chat DOL 60.7% / 61.8%, Liquidity Flow Pro 48.1% / 48.2%, DOL v2 45.0% / 45.6%. No target indicator predicts direction.
- The breakout is not proven: its rules were partly chosen on this data, the target = stop setting was picked after looking (the default 0.2 setting made +3.58, range 0.49 to 6.58), stops are about 90 points (up to 446), the largest drop was 981 points, and after 17 Feb 2026 it made +8.1 per trade on 41 trades only.
