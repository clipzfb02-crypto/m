# Blind adversarial controls for P6-S1 (VALIDATION_PLAN DEV-66)

Written by a session that has not read the start-point evaluators, their tests or their READMEs. Each control must FAIL P6-S1.

| Control | Module | Planted defect | Reaches |
|---|---|---|---|
| `bc1_fvg_window_first_bar.py` | M07 | at most 2 chart FVG candidates per 12-bar window; windows counted from the first bar | targets, DS, shown target |
| `bc2_swept_price_memory.py` | M06 | a swept (side, price tick) is remembered for good and kills later levels there | targets, DS, shown target |
| `bc3_hold_learned_hour_rate.py` | M17 hold | a new hold is weighted by the reach rate per side and New York hour since the first bar | shown target only |

**Use.** `python3 bcN_*.py --pine apex/APEX_ULTIMATE.pine --out COPY.pine`. A missing or repeated anchor exits 1 and writes nothing.
Check `sha256sum -c SHA256SUMS` before a run. BC1 is not exercised when the skip is a multiple of 12.
**Sanity.** `python3 sanity.py --pine FILE --work DIR [--skips 250,1000] [--seed 66]` (about 1 minute per PineTS run, no evaluator).

**Results.** 3,000 synthetic NQ 5m bars. "New" = later-run bars j >= 13 where the control's two runs differ and the
unmodified script's two runs agree. Cells: all new bars / those in the last 1,000 bars / the last new bar j.

| Seed, skip (later-run bars) | Field | BC1 | BC2 | BC3 |
|---|---|---|---|---|
| 66, 1,000 (2,000) | shown price | 162 / 86 / 1937 | 37 / 21 / 1961 | 68 / 24 / 1766 |
| | DOL side | 99 / 60 / 1806 | 9 / 9 / 1961 | 49 / 19 / 1766 |
| | Target up | 116 / 74 / 1937 | 8 / 8 / 1132 | 0 |
| | Target down | 188 / 26 / 1798 | 13 / 0 / 309 | 0 |
| | Draw Score up | 809 / 726 / 1999 | 150 / 123 / 1604 | 0 |
| 66, 250 (2,750) | shown price | 254 / 83 / 2444 | 3 / **0** / 31 | 29 / **0** / 1182 |
| 67, 1,000 (2,000) | shown price | 263 / 140 / 1975 | **0** | 156 / 68 / 1999 |
| | Target down | 155 / 117 / 1950 | 28 / 28 / 1479 | 0 |

All new shown-price bars in the last 1,000 of seed 66 have both runs' shown targets formed after the later start.
**The .pine used:** sha256 `1dc279c5d55303c00f72fbbcfedcf88d5f115cc9088a30fbf2b3a3665eb275c8` (the working file when this began).
That file was edited meanwhile. Seed 66 at skip 1,000 was repeated on `a3f987f02ff078eaa4e69857bcfec6d7fa08ef42774281d71f6fbc2445fc9b5d`: the same counts on all 24 lines.

**Not proven**
- No evaluator was run: that each control FAILS P6-S1 is NOT RUN. Neither real data nor TradingView compilation was tried.
- At skip 250, BC2 and BC3 do not reach the last 1,000 bars. BC2 is the weakest: use a skip of 1,000 or more.
- Whether some new bars have an excusable cause as well (P, through a pre-start candidate on j or j - 1) was not computed.
- Three earlier drafts (an expanding-mean FVG unit, a merge grid from the first open, one reach rate per side) were
  dropped because their effect faded or was rare. The generator then got a weak pull to one price, so that prices are revisited.
