# SUT-R R-72 coverage (ARCH §20.2 R-72, MATH §0.3, VALIDATION_PLAN DEV-51)

One section per converter group. Each lists the keys, the converted sites (file:function, count), the sites
deliberately left raw with the reason, change requests for files the group may not edit, and the proofs.

## Group A: M01, M02, M03, M08, M12, M14, M18 (sutr_foundation, sutr_structure, sutr_sessions)

The rule (ARCH §20.2 R-72, MATH §0.3): a float operator (`<`, `<=`, `>`, `>=`, `==`, `!=`) compares its operands
rounded to nine fractional digits (`tv9`, the default). A built-in compares raw doubles. `raw` is the PineTS
diagnostic used by the class (c) re-run (VALIDATION_PLAN DEV-51). Each module reads one key from the scenario, and the
key defaults to `tv9`.

The code came into the tree through the sync commit 2abc36a ("dev-notes: sync research and workflow state"), which
auto-committed the work in progress. This note and the proofs below are in the group A commit.

### Keys

| Key | Module | Status | Reader |
|---|---|---|---|
| `m02_compare` | M02 | **new** | `sutr_foundation.m02_compare(ctx)` |
| `m08_compare` | M08 | **new** | `sutr_structure.m08_compare(ctx)` |
| `m18_compare` | M18 | **new** | `sutr_structure.m18_compare(ctx)` |
| `m01_compare` | M01 | existing (F-4), **extended** to the cost-state and volume sites | `sutr_foundation.m01_compare(ctx)` |
| `m03_compare` | M03 | existing, already complete; nothing to convert | `sutr_structure.compare_mode(ctx)` |
| none | M12, M14 | no float operator site, so no key | — |

All keys accept `"tv9"` (default) or `"raw"`, and any other value raises `ValueError`. Both files compare through
the local helper `_cmp(a, op, b, mode)`, which follows the pattern of `sutr_ranking` and `sutr_risk`: an na operand
is false, and `tv9` rounds both operands with `sutr_types.round9`. The array site uses `refcommon.cmp9`.

### Sites converted

| Key | file:function | Sites | What is compared |
|---|---|---|---|
| `m02_compare` | `sutr_foundation.series_m02` → `ref_s3_atr.lvr_of` / `u_of` (through `gap_compare`) | 4 | `A > 0` and `Ā > 0` in lvr; `A > 0` and `Ā > 0` in uBl. Before this change both modes pinned these to tv9 (RF-16). |
| `m01_compare` | `sutr_foundation.cost_state` | 4 | `mintick > 0` (Manual), `tick value > 0` (Manual futures), `mintick > 0` and `tick value > 0` (Auto preset futures) |
| `m01_compare` | `sutr_foundation.manual_cost_zero` | 1 (applied to each of the 3 used Manual inputs) | `c == 0` (R-75) |
| `m01_compare` | `sutr_foundation.volume_dq` | 1 | `Σ50 nz(volume) == 0` (RF-8) |
| `m01_compare` | `sutr_foundation.init_m01` / `step_m01` | 0 new (wiring) | passes the key to `cost_state` and `volume_dq` (state field `M01StateX.cmp`) |
| `m08_compare` | `sutr_structure.er20_cmp` (used by `series_m08`) | 1 | ER20's guard `den > 0`. Under raw it returns `ref_s5.er20` unchanged. Under tv9 ER = 0 where `den > 0` holds raw but not after rounding. `den` is re-summed in ref_s5's order. |
| `m08_compare` | `sutr_structure.trend_next` (used by `step_m08`) | 8 | F-21 hysteresis: first valid `< 30` and `> 70`; TRANSITION `< 30` and `> 70`; RANGE `> 70` and `> 40`; TREND `< 30` and `< 60` |
| `m18_compare` | `sutr_structure.consensus` | 1 | `Σq > 0` |
| `m18_compare` | `sutr_structure.n_eff_rows` | 1 | `Σq > 0` |
| `m18_compare` | `sutr_structure.M18OutX.nEff` | 1 | `Σq > 0` |
| `m18_compare` | `sutr_structure.tilt_up` (used by `step_m18`) | 1 | `ftUp + ftDn > 0` |

That makes **23 new code sites**: M02 4, M01 6, M08 9, M18 4. M01's earlier sites (`data_ok`, `gap_bar`: 2) and all
of M03's (`m03_compare`) were already switched.

### Sites deliberately left raw

- **Built-ins** compare raw doubles, as R-72 requires:
  - M02: `ta.tr`, the RMAs of ATR14, ATR100 and ATR200, and atrE's `math.max`;
  - M08: the comparison inside `ta.percentrank` (`refcommon.percentrank`), and the `math.abs` / `math.sum` of ER20's numerator and denominator;
  - M03: `math.max` / `math.min` of the running extremes and of the NR7 box, the `ta.lowest` / `ta.highest` windows, and the `nanmax` / `nanmin` of `_skip_window`;
  - M12: the session high and low (`math.max` / `math.min`).
- **Pine ints, bools, strings and na tests.** These are not float operators:
  - bar indices, dwell counters, pivot offsets;
  - M12/M14 time in ms, `k`, `H`, counts, sids and methods;
  - M18 sign tuples and rung numbers;
  - M03's I/S state codes;
  - `x != x` na tests and `na()`;
  - bool flags stored as 0/1.
- **Input `minval` validation** (`sutr_foundation` input checks) stays raw. Pine checks `minval` at input time, so it is not an operator in the script.
- **M12 and M14 have no float operator site at all.** The new "R-72" block in the `sutr_sessions.py` docstring gives the reading. No key was added because a key would switch nothing.

### Change requests (files group A may not edit)

1. **`sutr_engine.RAW_COMPARE`.** Add `"m02_compare": "raw"`, `"m08_compare": "raw"` and `"m18_compare": "raw"`. Without them the class (c) re-run leaves M02, M08 and M18 in tv9. The README scenario-key list (line 91) should name the three keys.
2. **`sutr_volatility.vol_dq` (M10).** It calls `sutr_foundation.volume_dq(volume, i, sym_type)` without a mode, so it now uses the default tv9 in both modes. It should pass its `m10_compare` mode (`st.tv9`). Today `volDq` / `availDq` do not reach the record (record `dqCode` comes from M01), so no digest moves. It still matters for the M10 readouts and for any later export.
3. **`sutr_risk.cost_params` (M22).** It calls `manual_cost_zero(ctx.sym.type, vals)` without a mode, so it uses tv9 in both modes. It should pass its `m22_compare` mode.
4. **README "Open" line and `notes/followups.md`.** §3 "R-72 scope" and §4 item 1 should say that M02, M08 and M18 are switched and that M12 and M14 have no float operator site. M04, M05, M07, M23, M24 and M25 belong to the other groups.

### Proofs

The working tree is shared with agents editing other SUT-R files at the same time, so each proof ran from a scratch
source snapshot:

- **before** = `git archive` of HEAD ecef1cd;
- **after** = before plus the three group A module files.

`tests/run_plain.py` `digest()` is a SHA-256 over records, plots, alerts and drawings. All runs are plain full runs from a single start, and every invariant counter is 0. Real data was used only for single-run digests. No start-point check and no pre-registered statistic was run.

**(1) With every key raw, the digests equal "before" bit for bit.** Runs compared:

- **before / raw**: the HEAD `RAW_COMPARE`.
- **after / raw**: the HEAD `RAW_COMPARE` plus `m02_compare`, `m08_compare` and `m18_compare` set to raw.

| Data | Bars | before / default | before / raw | after / raw | after / default | after / only m02, m08, m18 raw |
|---|---|---|---|---|---|---|
| NQ 1h full | 6,271 | `d9663eb0e5962db6…` | same | same | same | same |
| ES 5m full | 16,786 | `38d669b3b04a458d…` | same | same | same | same |
| BTC 1h last 10,000 | 10,000 | `d8a1386dfc5dff30…` | same | same | same | same |
| GC 1h full | 1,087 | `95bcf95fee9fbf19…` | same | same | same | same |

Full digests:

- NQ `d9663eb0e5962db63d243ed24576d987d0371f790d83d79628269b03b6da7559`
- ES `38d669b3b04a458d5b0473ab6a800f51dd8843a88e555b94e39a5056126c2bea`
- BTC `d8a1386dfc5dff30bf5f4ae3a7afa8fa07b7d9bfccb4c27ee84beff9f88048c7`
- GC `95bcf95fee9fbf19944a5d8df720af08d19ce906f05f520d8839739e334bde13`

**(2) With the default tv9, which record fields change.**

- **Real data (the 4 sets above): 0 fields on 0 bars.** No converted site meets an operand pair that rounds equal but compares unequal raw there.
- **Stress suite (56 scenarios, `validation/stress/out`, full runs): 0 fields changed.** All 56 ran, and the before / default and after / default digests are identical on every scenario. The near-tie traced there (S02 under M02) was already tv9 in the before default (see below).
- **Synthetic SYN-R72** (1,300 1h BTC bars, 1,287 engine bars). It was built to hit the converted sites:
  - bars 600-1,299 are 50-bar blocks that alternate a 1e-11-per-bar close drift (ER20's den ≈ 2e-10) with a random walk;
  - volume is 1e-12 on bars 930-1,009.

  Digests:
  - before / default: `bfc54e88c99c770b…`
  - after / default: `f18fd062c78e1332…`
  - after with m01, m02, m08 and m18 raw: `bfc54e88c99c770b…`, which equals before.

  Fields changed by tv9:

  | Field | Bars | Site |
  |---|---|---|
  | `trState` | 460 | `er20_cmp` den guard, then `erPct`, then the hysteresis |
  | `dqCode` | 31 (bars 979-1,009) | `volume_dq` `Σ50 == 0` |

  No other field changed. Setting one key raw at a time attributes each change:

  | Key set raw | Result vs after / default |
  |---|---|
  | `m01_compare` | only `dqCode` reverts (31 bars) |
  | `m08_compare` | only `trState` reverts (460 bars) |
  | `m02_compare` | identical (SYN-R72 has no ATR near 0) |
  | `m18_compare` | identical (no Σq or tilt near-tie in this series; the unit tests cover M18) |
- **S02 flatline** (stress, synthetic): **after / default vs after with `m02_compare` raw.** S02 has zero range on bars 600-999, so ATR14 decays below 5e-10. Fields changed: `lvr` and `uBl`, each on 59 bars (941-999). The before default already applied tv9 to M02, so the before and after defaults are identical there (`a581ab833b83b655…`). The new key only adds the raw diagnostic.

**Traces (operand pairs within 5e-10, equal after nine-digit rounding):**

| Bar | Field: tv9 vs raw/before | Site | Operands | round9 of both |
|---|---|---|---|---|
| SYN-R72 669 | `trState` −1 vs 1 | `er20_cmp`: den > 0 | den = 2.000888e-10 vs 0 | 0 = 0, so tv9 gives ER = 0 (raw gives ER = 1). `erPct` and the hysteresis follow. |
| SYN-R72 979 | `dqCode` 336 vs 80 | `volume_dq`: Σ50 == 0 | Σ50 volume = 5.0e-11 vs 0 | 0 = 0, so DEGRADED (bit 256) |
| SYN-R72 994 | `dqCode` 336 vs 80 | same | 5.0e-11 vs 0 | 0 = 0 |
| SYN-R72 1,009 | `dqCode` 336 vs 80 | same | 5.0e-11 vs 0 | 0 = 0. On bar 1,010 the sum is 100 and dqCode is 80 in both modes. |
| S02 941 | `lvr` na vs −21.7875, `uBl` na vs 2.68e-05 | `lvr_of` / `u_of`: A > 0 | A = 4.971353e-10 vs 0 | 0 = 0, so na. On bar 940 A = 5.35e-10 rounds to 1e-9, and the modes agree. |
| S02 970 | `lvr`, `uBl` | same | A = 5.80e-11 vs 0 | 0 = 0 |
| S02 999 | `lvr`, `uBl` | same | A = 6.76e-12 vs 0 | 0 = 0 |

The later `trState` changes are hysteresis consequences of the bars where ER differs (217 bars: 669-699, 769-799, …). Each run of changed `trState` bars starts at or after an ER near-tie bar whose den ≈ 2.0e-10 rounds to 0.

**(3) Tests.** New near-tie tests, all passing:

- `tests/test_foundation.py` `TestR72Coverage`, 5 tests:
  - `m02_compare` lvr / uBl on a decaying flat line;
  - the mintick and tick-value near-ties of `cost_state`, with a 1e-9 control and the path through `init_m01`;
  - Manual c = 0 near-tie;
  - the Σ50 volume near-tie, unit and engine path;
  - `_cmp`.
- `tests/test_structure.py` `TestR72Coverage`, 7 tests:
  - keys and validation;
  - the ER20 den near-tie (raw equals `ref_s5.er20` bit for bit, plus a 1e-10 control and an na close);
  - the 8 hysteresis thresholds at 1e-12;
  - `step_m08` reading the key (erPct 70 + 1e-12 gives TRANSITION under tv9 and TREND under raw);
  - M18 Σq near-tie through `step_m18`;
  - tilt near-tie;
  - `_cmp`.

Full loop on the live tree: 18 test files, 720 tests, all OK.

Scratch tools (not committed) are in the session scratchpad `r72a/`: `proof_run.py`, `run_set.sh`, `stress_cfg.py`, `syn_r72.py`, `fielddiff.py`, `trace_syn.py`, `trace_s02.py`.

## Group B: M06, M23, M24, M25, M26 (sutr_lifecycle, sutr_signal, sutr_visual, sutr_debug)

Same rule as group A: a float operator compares nine-digit rounded operands (`tv9`, the default), a built-in
compares raw doubles, and `raw` is the PineTS diagnostic. Each module reads one key from the scenario; any value other
than `"tv9"` or `"raw"` raises `ValueError` at init. The shared helper is `sutr_signal.pine_cmp(a, op, b, mode)`
(an na or None operand is false, `!=` too; `tv9` rounds both operands with `sutr_types.round9`). Operands are the
values the Pine expression compares: an arithmetic operand such as `T + tick` or `0.10·A` is computed first, then
rounded. M06 keeps its own `Cmp` class (same rule).

M07 is not in this group's files: it lives in `sutr_liquidity.py` (see change request 2).

### Keys

| Key | Module | Status | Reader |
|---|---|---|---|
| `m23_compare` | M23 | **new** | `sutr_signal.m23_compare(ctx)`, stored in `SigCfg.cmp` |
| `m24_compare` | M24 | **new** | `sutr_signal.m24_compare(ctx)`, stored in `AlertIn.cmp` |
| `m25_compare` | M25 | **new** | `sutr_visual.m25_compare(ctx)` |
| `m26_compare` | M26 | **new** | `sutr_debug.m26_compare(ctx)` |
| `m06_compare` | M06 | existing (F-3), **extended** to the A' > 0 guard and the displacement range test | `sutr_lifecycle.init_m06` (`M06StateX.compare`) |

`M06StateX.compare` now defaults to `"tv9"` (it said `"raw"`; only the `_state(es)` upgrade path of a non-X state
used it), and `live_m06` falls back to the scenario key (default tv9) instead of raw when `es.m06` is not an
`M06StateX`.

### Sites converted

| Key | file:function | Sites | What is compared |
|---|---|---|---|
| `m06_compare` | `sutr_lifecycle._valid_a` | 1 expression, 5 decision points | A' > 0 (AI-L15) before pen (`_pen`: live 7a pen, pen0, the watch's pw), maxAway (`_away`), `a_ok` (shock, displacement), the watch's `A_w`, and the invariant-2 tolerance in `_check_before` |
| `m06_compare` | `sutr_lifecycle.step_m06` (displacement) | 1 | range > 0 (DOL §6.2), between the already switched body tests |
| `m23_compare` | `sutr_signal.horizon_fails` | 1 | N8 `CMR_H <= 0.10` |
| `m23_compare` | `sutr_signal.draw_fails` | 4 | N9 `0.25 <= a`, `a <= 6`; N12 `0.5 <= b`, `b <= 8` |
| `m23_compare` | `sutr_signal.stop_hit_open` / `target_hit_open` | 4 | O7 open at or beyond I / T, both sides (MATH F-63): used for the invalid fill (AI-S7) and the gap exits in `advance_trade` |
| `m23_compare` | `sutr_signal.bar_stop_target` | 4 | `low <= I`, `high >= T + tick` (BUY), `high >= I`, `low <= T − tick` (SELL): the O7 touch in `advance_trade` and the scenario end in `advance_scen` (ARCH §9.5, R-44) |
| `m23_compare` | `sutr_signal._close_trade` | 1 | `S > 0` before net R |
| `m23_compare` | `sutr_signal.confirm` | 6 | F-62 `s·(C_t+1 − C_t) > 0`; the untouched box (`high < T`, `low > I`, mirrored: 4); `s·A_c <= −1` at t + 1 |
| `m23_compare` | `sutr_signal.snapshot` | 1 | `A > 0` before `a = |T − C| / A` and `b = |C − I| / A` |
| `m23_compare` | `sutr_signal._placebo` | 2 (+ N8 through `horizon_fails`) | `A > 0`; `CRR′ < 0.05` |
| `m23_compare` | `sutr_signal.m23_core` | 1 | N17 `s·A_c <= −1` |
| `m24_compare` | `sutr_signal._dist` | 1 | `A <= 0` gives "(n/a ATR)" in the alert text |
| `m25_compare` | `sutr_visual.reason_text` | 1 | N14 line 2: `CRR′ >= 0.05` |
| `m25_compare` | `sutr_visual.build_display` | 2 | `A_t > 0` (label distances `|P − C| / A`, the invalidation label's b, and the collision guard); §13.3 collision `|y − y′| < 0.5·A_t` |
| `m25_compare` | `sutr_visual._reach_tail` | 1 call (the bucket edges inside `sutr_types.bucket_of`) | K4 label bucket of `clamp(d, 0.25, 6)`. Before this change `bucket_of` ran with its default tv9 in both modes; the key adds the raw diagnostic. |
| `m25_compare` | `sutr_visual.v1_m25` | 1 | the cone guard `A_t > 0`, applied before `ref_s11_cone.cone_at` (which repeats the test raw). `cone_state(es)` is still called first, so a missing M20 ring state raises as before. |
| `m26_compare` | `sutr_debug` oracles | 19 | see "M26 readings" below |

That makes **2 + 24 + 1 + 5 + 19 = 51 new operator expressions**: M06 2, M23 24 (8 of them in the three O7 /
scenario helpers, used at 5 call sites), M24 1, M25 5, M26 19.

### M26 readings (which oracle mirrors a Pine operator)

Reading (`sutr_debug` AI-D11): an oracle **mirrors** a Pine operator when it re-decides a decision that a module takes
with a float operator. It then compares under the same rule, because otherwise a near tie (within 5e-10 after
rounding) becomes a false hit. With one key per module, a raw diagnostic of one module should also set
`m26_compare = "raw"`. A mismatch shows as a counted hit, never silently.

| Oracle | Mirrors | Converted? | Sites |
|---|---|---|---|
| `xArrive` (`_traded`) | M04's arrival guard: high > P / low < P (DOL §2) | yes | 2 |
| `xMerge_creation`, `mergePairsLater`: tolerance | M04's merge guard `A_t > 0` and `|P − Q| <= 0.10·A_t` (R-8) | yes | 1 + 2 |
| `xScen_end` (`scen_resolution`) | M23's scenario end: `low <= I`, `high >= T + tick`, mirrored | yes | 4 |
| `xConf` (BALANCED) | M23 F-62: `s·(C_t+1 − C_t) > 0` and the untouched box | yes | 1 + 4 |
| `xBand`, `xBandRetained` | M17's band `0.25 <= d <= 6` and R-16's retention bound `0 <= d <= 6.6` | yes | 2 + 2 |
| `xGap` | M01's GAP `abs(O − C_{t−1}) > 4·A_{t−1}` (ref_s3 `gap_bar` operands). AI-D3 is updated: before R-72 it was the raw double on purpose. | yes | 1 |
| `moved()` (AI-D10) | none: a stored price against its own copy from the previous engine bar (an identity test) | no, raw | — |
| `xPath_order`, `audit_m26` cone upper >= lower, path end == C_t | none: properties of exported values that `check_apex.py` recomputes (R-91). `round9` is monotone, so raw is the stricter test and a correct engine passes both. | no, raw | — |
| caps, counters, cone-status ring sizes, cooldown and warm-up bars, `shockAge`, keys, strings | none: ints / keys / strings | no | — |

### Sites deliberately left raw

- **M06:**
  - the running maxima and minima (`_nmax`, `math.min` / `math.max` of the fill and the Z4 crop): built-ins;
  - the skipped-bar window (`nanmax` / `nanmin`): `ta.highest` / `ta.lowest`-like built-ins;
  - the change tests `_moved` (invariant 2 (b)) and `_same` (invariant 4): a stored price against its own earlier copy, so an assignment either changed the double or did not;
  - the analysis helpers `lifecycle_shares` and `compare_e6`, which the engine never calls;
  - ints, bools and keys.
- **M23 and M24:**
  - the `str.tostring` / `format.mintick` emulations (`fmt_px`, `fmt_num`, `fmt_signed`): built-ins. Their sign test `x < 0` could only differ for −5e-10 <= x < 0, where the rounded value is 0 and neither mode prints a minus;
  - the median of the placebo geometry (`array.median`, a built-in sort);
  - ints, bools and keys.
- **M25:**
  - `tostr0` and the `fmt_*` calls (formatting built-ins);
  - `math.min` / `math.max` (`f_x`, the 0.25-6 clamp);
  - the Hazen quantiles and sorts inside `cone_at`: built-ins;
  - the V1 signature: a change test of stored values whose prices are rounded to ticks;
  - ints, strings, keys.
- **M26:** the non-mirrors in the table above.

### Change requests (files group B may not edit)

1. **`sutr_engine.RAW_COMPARE` and the README scenario-key list.** Add `"m23_compare": "raw"`, `"m24_compare": "raw"`, `"m25_compare": "raw"` and `"m26_compare": "raw"`. Group A's `m02_compare`, `m08_compare` and `m18_compare` are not in it either. Without them the class (c) re-run leaves M23-M26 in tv9. The README list (lines 100-101) should name the keys.
2. **M07 (`sutr_liquidity.py`, key `m07_compare`).** M07 is not in `sutr_lifecycle.py` and has no switch. Its about 30 float operator sites at HEAD a6054ae, all raw today:
   - `_valid_pos`: `A_t > 0` (1);
   - `_bos_step`: `C > obSwingH`, `C < obSwingL` (2);
   - `fvg_quality`: `A'' <= 0`, `range > 0`, `C_{t−1} > O_{t−1}` / `<` (4);
   - `_mitigate`: `low <= top / ce / bottom`, `low < top`, `high >= bottom / ce / top`, `high > bottom`, and `m > mitig` (9);
   - `_ifvg_drop`: `C > top`, `C < bottom`, `bottom < C < top` (4);
   - `_invert`: the overlap `y.bottom <= top and bot <= y.top` (2);
   - `step_m07`:
     - the zone invalidation `C < bottom` / `C > top` (2);
     - the chart FVG detection `low > high_{t−2}`, `gap >= 0.15·A`, mirrored (4);
     - the quality gate `q >= 0.5` (1);
     - `mitig == 0` (1).

   The pattern is `sutr_lifecycle.Cmp` or `sutr_signal.pine_cmp` with a `M07StateX.cmp` read at `init_m07`.
3. **README "Open" line and `notes/followups.md` §4 item 1.** They should say that M23, M24, M25 and M26 are switched and that M06 is complete. The modules still without a key are M04, M05 and M07 (with M02, M08 and M18 done by group A).

### Proofs

As with group A, the proofs ran from scratch source snapshots:

- **before** = `git archive` of HEAD a6054ae (it includes the R-67 export of sync 4eff0ef, so the digests differ from group A's);
- **after** = before plus the four group B module files and their four test files.

The digest is `tests/run_plain.py` `digest()` (records, plots, alerts, drawings). All runs are plain full runs from a
single start, and every invariant counter is 0. Real data was used only for single-run digests. No start-point check
and no pre-registered statistic was run.

**(1) With every key raw, the digests equal "before" bit for bit.**

- **raw** = `sutr_engine.RAW_COMPARE` of the tree plus `m02`, `m08`, `m18`, `m23`, `m24`, `m25`, `m26_compare` = raw.

| Data | Bars | before / default | before / raw | after / raw | after / default |
|---|---|---|---|---|---|
| NQ 1h full | 6,271 | `ff225fd9031a8382…` | same | same | same |
| ES 5m full | 16,786 | `40de270cea549d32…` | same | same | same |
| BTC 1h last 10,000 | 10,000 | `28b0bf75371e96f4…` | same | same | same |
| GC 1h full | 1,087 | `bef6d72ffa7b2be9…` | same | same | same |

Full digests:

- NQ `ff225fd9031a8382dddc9f62298867dea77a08fd47da02bd52a69634d0a268b4`
- ES `40de270cea549d32dccb9e06051c4f44c44077bdb8a45efb778132ed443ed4dc`
- BTC `28b0bf75371e96f4dffa1ec235dadead3fe152dd66bc7a5e4adc98b6e7973872`
- GC `bef6d72ffa7b2be9bb234e7b14c6172e76e336ed1fef12a639f80b92a76d1fc7`

Re-check on the moved base: the R-67 export commit `521307b` landed while these runs went. On a `git archive` of
`521307b` and on that tree plus the 4 group B modules, NQ 1h and GC 1h give the same 4 digests above under
before / default, after / default and after / raw.

**(2) With the default tv9, which record fields change.**

- **Real data (the 4 sets above): 0 fields on 0 bars**, and alerts and drawings are identical too (the after / default digest equals before).
- **Stress suite (56 scenarios from validation/stress/out, full runs, every bar confirmed): 0 changes.** All 56
  scenarios run without error in both trees, and the before/default and after/default digests are identical on every
  scenario (S45 and S46 with 20,000 bars included). No stress file holds a near tie that reaches an export.
- **Synthetic SYN-R72B s3** (2,400 1h NQ-like bars, a seeded random walk on the 0.25 tick, 2,387 engine bars, 2 markers). Three operands are planted, each 3e-10 or 1e-10 from its boundary:
  - bar 2,378 `high = 20511.4999999997` (the live BUY scenario's T + tick = 20511.5);
  - bar 2,390 `low = 20471.7500000003` (the second BUY scenario's I = 20471.75; its high 20513.75 is also >= T + tick = 20510.25);
  - bar 2,396 `open = high = 20571.10595127537` (|O − C_{t−1}| = 4·A_{t−1} + 9.9e-11).

  Digests:
  - before / default: `0b017d4f578802ef…`
  - after / default: `64a879153ae9f452…`
  - after with `m06`, `m23`-`m26_compare` raw: `0b017d4f578802ef…`, which equals before.

  Fields changed by tv9:

  | Field | Bars |
  |---|---|
  | `sgState` | 2 (2,378-2,379) |
  | `nOpen` | 2 (2,378-2,379) |
  | `crrP` | 2 (2,378-2,379) |
  | `stop` | 1 (2,378) |
  | `reasonCode` | 1 (2,379) |
  | `alertMask` | 3 (2,378, 2,380, 2,390) |
  | `invHits` | 4 (2,396-2,399) |

  No other record field changed. Alerts: 5 differ each way, all scenario-end alerts on bars 2,378, 2,380 and 2,390. Drawings: the end-of-run labels (the outcome tag "✕" vs "✓" of the 2,389 scenario) and the path polyline style (grey dashed after an INVALIDATED end) follow from the 2,390 end.

  One key set raw at a time attributes each change and shows why M26 follows its module's rule (AI-D11):

  | Key set raw | Result vs after / default |
  |---|---|
  | `m06`, `m24`, `m25_compare` | identical (no near tie of theirs in s3; the unit tests and s2 cover them) |
  | `m23_compare` | the M23 fields revert to before (bars 2,378-2,380, 2,390). `invHits` becomes 2 from bar 2,390: the tv9 M26 oracle now disagrees with raw M23 at 2,380 and 2,390 (false `xScen_end` hits) |
  | `m26_compare` | only `invHits` changes: 1 at 2,378, 2 at 2,390, 3 at 2,396. These are false `xScen_end` hits against tv9 M23 at 2,378 and 2,390, plus the `xGap` hit against M01's tv9 flag |
  | all five group B keys | equals before (`0b017d4f578802ef…`) |
- **Synthetic SYN-R72B s2** (1,700 bars, flat o = h = l = c on bars 1,000-1,399, so ATR14 decays below 5e-10): before and after digests are identical (`80a9bf72882fcf04…`). The M06 A' near tie changes only internal state that no export carries (trace 4 below).

**Traces (operand pairs within 5e-10, equal after nine-digit rounding):**

| Bar | Field: tv9 (after) vs raw (before) | Site | Operands | round9 of both |
|---|---|---|---|---|
| s3 2,378 | `sgState` 0 vs 1, `nOpen` 0 vs 1, `alertMask` 968 vs 896 (classes 4 and 7: target reached, back to neutral) | `bar_stop_target` (O7 touch and `advance_scen`): `high >= T + tick` | high 20511.4999999997 vs T + tick 20511.5 (2.98e-10 apart) | 20511.5 = 20511.5: TARGET on the entry bar. Raw reaches the target on bar 2,380 (high 20513.0). Bar 2,379 `reasonCode` 16 (cooldown) vs 19 (scenario live) follows. |
| s3 2,390 | `alertMask` 452 vs 456 (class 3 invalidated vs class 4 target reached) | `bar_stop_target`: `low <= I` (stop first when both) | low 20471.7500000003 vs I 20471.75 (2.98e-10) | 20471.75 = 20471.75: INVALIDATED. Raw sees only the target (high 20513.75 >= 20510.25). |
| s3 2,396 | `invHits` 0 vs 1 (and on 2,397-2,399, cumulative) | M26 `xGap` oracle: `abs(O − C_{t−1}) > 4·A_{t−1}` | 51.8559512753709 vs 51.85595127527222 (9.9e-11) | 51.855951275 = 51.855951275: no gap, as M01's tv9 `gapBar` = 0 says. The raw oracle saw a gap and counted a false xGap hit. |
| s2 1,400 | internal only: L6 event label SR (2) vs NONE (0), pen 1.42e11 vs na; L7 pen0 and the new watch's `A_w` 1.76e-12 vs na | `_valid_a`: A' > 0 | A' = ATR14 of bar 1,399 = 1.7565953390232326e-12 vs 0 | 0 = 0: A' is invalid, so pen and A_w are na. On bar 1,401 A' = 0.214, and the modes agree. |

**(3) Tests.** New near-tie tests, all passing:

- `tests/test_lifecycle.py` `test_r72_a_prime_near_zero`:
  - A' = 3e-10 through an L6 event (label NONE and pen na under tv9; SR and 8 / 3e-10 under raw);
  - `_valid_a`, `_away` and the range > 0 test at the Cmp level;
  - the `M06StateX` default.
- `tests/test_signal.py` `TestR72`, 10 tests:
  - `pine_cmp` (na, None, `!=`, bad mode);
  - the keys and their validation;
  - N8 `CMR_H = 0.10 + 3e-10`;
  - the N9 and N12 band edges;
  - the O7 touch and open at I + 3e-10, the target at T + tick − 3e-10, and the open-gap helpers;
  - the scenario stop;
  - F-62 confirm with close = C + 3e-10;
  - snapshot `A = 3e-10`;
  - net R with `S = 3e-10`;
  - M24 `_dist` with `A = 3e-10`.
- `tests/test_sutr_visual.py` `TestR72`, 6 tests:
  - the key;
  - the collision at `0.5·A − 3e-10`;
  - N14 with CRR′ = 0.05 − 3e-10;
  - the K4 bucket at d = 1.75 − 3e-10 (bucket 4 under tv9, 3 under raw);
  - the cone guard at `A = 3e-10`;
  - the invalidation label distance at `A = 3e-10`.
- `tests/test_sutr_debug.py` `TestR72`, 8 tests:
  - the key and `_traded`;
  - X-ARRIVE at P = high − 3e-10;
  - the X-MERGE tolerance at 0.2 + 3e-10 and at `A = 3e-10`;
  - `scen_resolution` and `xScen_end` at T + tick − 3e-10;
  - BALANCED `xConf` at C + 3e-10;
  - the xBand edges (6 + 3e-10, 0.25 − 3e-10, the R-16 bound 6.6 + 3e-10);
  - `xGap` at 8 + 3e-10;
  - `xPath_order` staying raw.

Full loop on the live tree: 19 test files, 781 tests, all OK. The four changed test files and `test_engine_plain` also pass on the "after" snapshot.

Scratch tools (not committed) are in the session scratchpad `r72b/`: `proof_run.py`, `run_set2.sh`, `syn_b.py`, `trace_m06.py`. It reuses `r72a/` `fielddiff.py` and `stress_cfg.py`.
