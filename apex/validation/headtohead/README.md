# Head-to-head test of the project's indicators (NQ 5m, Dec 2022 to Dec 2025)

Same bars, same 1.0-point round-trip cost, no parameter fitting. `slice.py run K` tests one slice, `slice.py report` adds the slices up,
`worker.sh K N` runs a share of the slices on one machine. `results/` holds sums and counts only; market data is never committed.

- `early` DOL Engine from the "liquidity" chat, `v2` older DOL of this project, `apex` current indicator (Python twin), `lfp` Liquidity Flow Pro, `xau` the gold script.
- Target indicators: every new target is traded from the close with the stop 1, 1/3 or 1/6 of the target distance away. A candle that touches both counts as a loss. Mirror = same distance on the other side.
- `xau`: PineTS has no broker, so a temporary copy switches off one broker-position check and the script's own trade tracking closes trades. Its own exits are counted as the script counts them, which can favour it inside one candle.
