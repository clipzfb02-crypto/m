# SUT-R integration rulings: code follow-ups and open items (2026-12-11)

Lead architect, ARCH §20.2 R-70…R-92; VALIDATION_PLAN DEV-51. The map from items to rulings is in `../README.md`, "Design rulings", under "Integration rulings (2026-12-11)".

No `sutr_*.py`, `.pine` or test file was changed with these rulings. Each line below names the file and function that must change, and the ruling it follows. "Check" means the built code may already comply.

## SUT-R (`apex/APEX_TESTS/phase6/ref/`)

| # | File:function | Change | Ruling |
|---|---|---|---|
| F-1 | `sutr_lifecycle._check_before`, `_moved`; `sutr_debug.step_m26` (`xMerge_creation`) | Check only. The integration's M06 fix already judges creation-bar pairs at insertion prices and reports outward-merge pairs under `mergePairsLater`. | R-70 |
| F-2 | `sutr_liquidity._incumbents` (budget trim, R-L13) | Check only. It reads `es.m17.bestUp/bestDn` as of t − 1, which ARCH now records as edge E-7. | R-71 |
| F-3 | `sutr_lifecycle.init_m06` (`m06_compare`), `sutr_volatility._compare_mode` (`m09_compare`, `m10_compare`), `sutr_forecast._compare_mode` (`m20_compare`), `sutr_calibration.OPTIONS` (`m21_compare`), `sutr_risk._compare_mode` (`m22_compare`), `sutr_ranking.OPTIONS` (`m17_compare` → `tv9`, `m17_ds_count` → `tv9_fix`) | Make the default `tv9` (first tuple entry or `.get` default); keep `raw` as an option. `sutr_structure` (`m03_compare`), `sutr_foundation` and `sutr_htf` already default to tv9. Rank sorts and other built-ins stay raw. | R-72 |
| F-4 | parity checker (Phase 6 compare layer, owner of `check_apex.py`) | For each SUT-R ↔ SUT-P residual, re-run SUT-R with every `*_compare` = `raw` (and `m17_ds_count` = `raw`) and label a bar "nine-digit comparison", class (c), when the raw value equals SUT-P's; count per module. | R-72, DEV-51 |
| F-5 | `sutr_engine.RECORD_FIELDS` (`vState`) | Export `vState` as −1 WARMUP, 0 COMPRESSED, 1 NORMAL, 2 EXPANDED (the `VState` code − 1); default −1. `sutr_types.VState` keeps its values. | R-73 |
| F-6 | `sutr_foundation.cost_state`, `_manual_costs`; `sutr_risk.cost_params` | The four Manual inputs default to 0. Manual c = (s_RT·m + 2ε·m)·mintick + 2F/TV·mintick on futures, or + 2·bp/10⁴·C on other types. INCOMPLETE ("n/a: enter costs", costs BLOCKED) iff c = 0. The percent-fee input is bp per side. | R-75 |
| F-7 | `sutr_sessions.step_m12`, `sutr_sessions.step_m14`, `sutr_risk.step_m22` | Read `bar.timeClose` (Pine's `time_close`, as M01 already does) instead of `time + tf`. Fix the docstring at `sutr_sessions` lines 49-50. | R-76 |
| F-8 | `sutr_foundation.series_m01` | Optional: `engineStart` gates Phase B only. Phase A seeds and warm-up counters run from bar 0. | R-78 |
| F-9 | `sutr_structure._swing` (FIX extremes, RS-2) | The running FIX min/max takes, on each engine bar, R-56's window (min low / max high since the last engine bar, na skipped), seeded with `ta.lowest/highest(6)`. | R-79 |
| F-10 | `sutr_liquidity.zone_arrival`, `arrival_ok` | Check only. An arrival on the first engine bar after skipped bars uses that bar's own high and low, with A′ = its ATR14[1], not R-56's window. | R-79 |
| F-11 | `sutr_htf.series_m13` (stale test, line ≈275) | age = (time − t1) − overlap with the template's scheduled breaks (R-25's arithmetic); calendar time without a template; stale iff age > 2.0·tf. Update the docstring at lines 46-50. | R-82 |
| F-12 | `sutr_sessions.ltf_minutes` | Use the R-29 grid: 15 while OR15 is on, 30 while a :30 boundary is in use, else 60, reduced by gcd with the chart TF. Record the first three breaks (`brkN` counts all). | R-83 |
| F-13 | `sutr_ranking.fresh`; the `sutr_sessions` AI-M5 docstring (lines 51-53); `tests` `TestTradingDay.test_instant_at_roll` | RC_FRESH iff tdIdx(confT − 1 ms) ≥ tdIdx − 1. | R-84 |
| F-14 | `sutr_sessions.M14OutX`, `step_m14`; `sutr_risk.step_m22` | Add `evTierB`, the N4 event's name, tier and signed minutes. The POOR part is half-open. Class 13: 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per event. M22's MARGINAL reason is the first rung-5 item that holds, reading `evTierB`. | R-85 |
| F-15 | `sutr_volatility.step_m09` (`shockValid`); `sutr_signal.step_m23` (N6) | Check only. N6 fails while `shockValid` is false and passes with no shock on record. | R-86 |
| F-16 | `sutr_risk.f_crrP` | Signature `f_crrP(ctx, es, bar, bo, side, S, D)`: the survival term uses D. `sutr_signal._placebo` passes S = b·A and D = a·A. Update the README's AI-S9 signature. | R-88 |
| F-17 | `sutr_risk.pick_stop` | Check only. Candidates in {4, 5, 6, 11}, point kinds only, b in [0.5, 8], ties by key. | R-88 |
| F-18 | `sutr_visual.reason_text` | Take the N4 name and minutes from M14's export (F-14), and N11's d and approach distance from M17's export. | R-90 |
| F-19 | `sutr_debug.step_m26` (`xEvt_aggFlags`) | Strict on code 13: every aggregate flag must be false. | R-91 |
| F-20 | `sutr_foundation.warm_text`; `sutr_signal.step_m23` (N0 text) | Use the bar counter while `bar_index` < 513, else M09's slot counter. | R-74 |
| F-21 | `sutr_foundation.series_m01` (dq) | Check the six subsystems in R-74's order and `dqCode` = Σ dq_j·4^j. Volume is WARMING before bar 99 and never BLOCKED. Class 14 is "BLOCKED now and not on the previous engine bar", with everything OK before the first engine bar. | R-73, R-74 |
| F-22 | `tests/run_plain.py` | Rename the op `m21DriftFired` to what it counts (latch-ON bars, not firings). | R-89 |
| F-23 | `sutr_sessions._tracker_mask`, `series_m12` | Session trackers take every confirmed bar with valid OHLC and time; a level that finalises on a bar that is not an engine bar is not delivered. | R-154 |
| F-24 | `sutr_liquidity._display_src`; `sutr_signal.level_name`, `base_name`, `key_name`; `sutr_types.KIND_NAMES` | A merged level shows the highest source; on a tie the first stays. One name table. | R-155 |
| F-25 | `sutr_signal.msg_reached`, `msg_provisional`, `ALERTCOND[9]`; `sutr_visual._outcome_text`, `_live_tag` | A zone (FVG, OB, breaker) is "entered", a point level "traded through"; both looks say "reached". | R-153 |
| F-26 | `sutr_signal.gather_m24` | Defect found by the parity run on S01: the watch list was read from M04 (it is M06's), so class 11 and 12 lines printed "n/a" for the price. | R-92 |
| F-27 | `sutr_visual` line 2 of the DOL label | Before the ring holds data: "DS — (rank warms up)", ARCH's words. | R-106 item 5, R-109 |
| F-28 | `sutr_liquidity.ZoneX.invTop` / `invBot`; `sutr_signal` class 15; `sutr_visual.LIVE_REACHED`, Classic line 2; `KIND_NAMES`, `_DISPLAY_RANK` | (a) Class 15 prints the inverted gap's own range. (b) "Traded through · live · provisional" for a point level. (c) An opening gap is "LEVEL"; imbalance and internal swings rank with the chart swing. (d) No change: a breaker is named by its kind, no breaker is built. (e) Classic: "Draw Score — (rank warms up)". | R-156 |
| F-29 | `sutr_engine.PARITY_FIELDS`; `sutr_htf.series_m13`, `unswept`; `sutr_ranking` `selX`, `dInc`; `sutr_sessions` `m12_last*`, `m12_r7*` | Parity export for VP-C3, X-PAR and VP-R7: 46 record-only fields and the R1-R6 values in held form; no earlier value changes (README "Parity export"). | R-157, R-158, R-159 |
| F-30 | `sutr_sessions._intrabars` (`R7_MAX_INTRABARS`) | The R7 cap reached only `r7From`; session H/L and the EXACT / APPROX marks read every shipped row. Now one cut serves all readers: the last 100,000 rows at ltfTf, up to the run's last chart bar. Runs with at most 100,000 intrabars are unchanged. | R-112 |
| F-31 | `sutr_liquidity._hole_in` and its callers (R-L12) | The hole test left out the first bar that exists in the window, so a level whose window starts inside a hole was inserted. It now compares the HOLE bar's open with T0, for every kind of level. | R-161 (a), R-3 |
| F-32 | `sutr_htf.series_m13` (AI-H3) | `s_k` kept its value while the row was warming or stale; now 0 whenever q_k = 0. The held request values do not change. | R-161 (b), R-157 |
| F-33 | `sutr_engine.RecField.off`, `_new_mask_a` | On a confirmed bar that is not an engine bar the export repeated the last engine bar's `terc`, `ringN`, `apprUp`, `apprDn` (the flags pack) and left `newMask` at 0. They now show the bar's own value: `terc` and `newMask` from Phase A, the others na. No engine value changes. | R-162 (b), R-79 |
| F-34 | `sutr_liquidity._touched`, `arrival_ok`, `zone_arrival` | An HTF FVG was inserted when its arrival bar touched the near edge. It now enters only while price is strictly outside the gap; a touch is rejected like a trade-through. Chart zones and point levels are unchanged. | R-163 (a) |
| F-35 | `sutr_htf._htf_tuple` `rfvT` | The time element starts at the second row bar (one predecessor), was the third. | R-163 (b) |
| F-36 | `tests/test_engine_plain.py` `TestRawComparePreRound2` | Retired: stored digests stale after R-161, R-162 and R-163; not re-based. | R-161, R-162, R-163 |

## Phase 5 (`apex/APEX_ULTIMATE.pine`)

- **Cards edited:** S10-S17, S19 and S20 carry the rulings that bind them (BUILD_PLAN). The Phase 5 ref cards `ref_s12_calib.md` and `ref_s13_risk.md` carry dated notes.
- **Built steps S3-S9:** the STEP_LOG "FOLLOW-UP for the built steps S3-S9 … · 2026-12-11" lists the checks. The step that consumes each one, or the S20 reviewer, makes the change. The S9 fixer is not addressed.

## Open items (not for SUT-R)

- **OT §5 register entry** "nine-digit comparison" (TradingView rounds operator operands, PineTS 0.13.1 does not): owner of `OFFLINE_TOOLCHAIN.md`. VALIDATION_PLAN DEV-51 already names the class.
- **TradingView behaviour of a TF the chart cannot aggregate** (R-81) is NOT RUN offline. The user compile checkpoints record it.
- **Holidays in the HTF age** (R-82) stay unpredicted (R-60). The day after a full-day closure can read stale.
