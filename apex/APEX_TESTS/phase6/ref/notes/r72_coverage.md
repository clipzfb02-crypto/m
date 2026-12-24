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
| `m25_compare` | `sutr_engine._reach` (plots 9-10 `reachUp` / `reachDn`) | 1 call (`bucket_of`) | added by the R-72 verification (below): the same K4 bucket rule as `_reach_tail`, which until then ran tv9 in both modes, so `RAW_COMPARE` left it unswitched. |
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

## Group C: M04, M05, M07 (sutr_liquidity), the RAW_COMPARE registry, digest-only runs

Same rule as groups A and B: a float operator compares nine-digit rounded operands (`tv9`, the default), a built-in
compares raw doubles, and `raw` is the PineTS diagnostic. The three modules live in one file, so they share one
helper, `sutr_liquidity._cmp(a, op, b, mode)`. An na or None operand makes the comparison false, `!=` included; `tv9`
rounds both operands with `sutr_types.round9`. The operands are the values the Pine expression compares: an arithmetic
operand such as `0.15·A`, `abs(P − C)/atrE` or `l_t − h_{t−2}` is computed first and then rounded. Stored values
(zone edges, prices, distances in the decision records) stay raw doubles; only the tests round.

The code (sutr_liquidity.py, sutr_engine.py) reached the tree through the sync commit 1f083f6 ("dev-notes: sync
research and workflow state"), which auto-committed the work in progress. The group C commit carries the rest:
- the tests and `run_plain.py`;
- the R-L25 docstring paragraph of `sutr_liquidity.py` (text only);
- this note and the README and followups changes.

### Keys

| Key | Module | Status | Reader |
|---|---|---|---|
| `m04_compare` | M04 | **new** | `sutr_liquidity.m04_compare(ctx)`: validated in `init_m04` and read into `_Bar04.cmp` at every step |
| `m05_compare` | M05 | **new** | `sutr_liquidity.m05_compare(ctx)`: validated in `init_m05`, read in `step_m05` |
| `m07_compare` | M07 | **new** | `sutr_liquidity.m07_compare(ctx)`: `init_m07` stores it in `M07StateX.cmp`; `step_m07` reads it again at every step |

A value other than `"tv9"` or `"raw"` raises `ValueError` naming the key (`compare_key`), at init and at the step.

### Sites converted

| Key | file:function | Sites | What is compared |
|---|---|---|---|
| `m07_compare` | `sutr_liquidity._bos_step` | 2 | MATH F-11b BOS tracker: `C > obSwingH`, `C < obSwingL` |
| `m07_compare` | `sutr_liquidity.fvg_quality` | 4 | `A'' <= 0`, `range > 0` (ρ), direction `C_{t−1} > O_{t−1}` / `<` |
| `m07_compare` | `sutr_liquidity._mitigate` | 8 | tracker ladder `low <= top / ce / bottom`, the crop test `low < top`; mirrored for bearish gaps (R-L16) |
| `m07_compare` | `sutr_liquidity._ifvg_drop` | 4 | iFVG upkeep `C > top`, `C < bottom`, inside `bottom < C` and `C < top` (R-L18) |
| `m07_compare` | `sutr_liquidity._invert` | 2 | the same-polarity iFVG overlap `y.bottom <= top`, `bot <= y.top` (ARCH §13.2) |
| `m07_compare` | `sutr_liquidity.step_m07` | 8 | invalidation `C < bottom` / `C > top` (2); `A_t > 0` (1); chart FVG `low_t > high_{t−2}`, `gap >= 0.15·A_t`, mirrored (4); the F-11b gate `q >= 0.45` (1) |
| `m04_compare` | `sutr_liquidity._traded` | 2 (helper, 4 call sites) | strict trade-through `high > P` / `low < P` (DOL §2): the arrival guard (`arrival_ok`), the anchor scan, the registry and park re-entry checks in `step_m04` |
| `m04_compare` | `sutr_liquidity.anchor_scan` | 2 | the display print `high == P` / `low == P` (the trade-through goes through `_traded`) |
| `m04_compare` | `sutr_liquidity._farthest` | 1 selection (4 call sites) | `d > dMax or (d == dMax and key > keyMax)`: budget trim, full-pool re-entry (`room_for`), registry cap 60, park cap 30 (R-L15, R-L24) |
| `m04_compare` | `sutr_liquidity._Bar04.merge_target` | 4 | `A_t > 0`; `g == 0`, `g <= 0.10·A_t` (DOL §3.3); the nearest `g < bg` (ties: the earliest member) |
| `m04_compare` | `sutr_liquidity._Bar04.merge_into` | 2 | same print `abs(P' − P) <= 0.5 tick`; outer print `(P' − P)·side > 0.5 tick` |
| `m04_compare` | `sutr_liquidity._Bar04.room_for` | 1 | full pool: strictly nearer `dist < abs(P_f − C)` (R-L13) |
| `m04_compare` | `sutr_liquidity._Bar04.insert_point` | 1 | `A_t > 0` for the zone depth |
| `m04_compare` | `sutr_liquidity.step_m04` | 13 | range-edge print `high == P` / `low == P` (2); HTF zone at arrival `A' > 0`, `atrE > 0`, `d_E <= 15` (3); registry re-entry `atrE > 0`, `d_E <= 10` (2); park re-entry `atrE > 0`, `d/atrE <= 10` (2); origin lockout `maxAway >= 1` (2); ejection `atrE > 0`, `d_E > 15` (2) |
| `m05_compare` | `sutr_liquidity.step_m05` | 2 | `A_t > 0` (one test, read by the span and by `dAtr`); the bounded-span join `abs(P − P_first) <= 0.75·A_t` (ARCH §6.4) |

That makes **56 operator expressions**: M07 28, M04 26 (plus the helper call sites: `_traded` × 4, `anchor_scan` × 1,
`_farthest` × 4), M05 2. `_valid_pos(x, mode)` (`x > 0`) is the shared helper of the `A_t > 0` / `atrE > 0` / `A' > 0`
tests. This matches change request 2 of group B (about 30 M07 sites at a6054ae) except that `m > mitig` and
`mitig == 0` compare ints and stay as they are.

### Readings

- **R-L24 (the operand of "farthest" and "strictly nearer").** DOL names the operand d (abs(P − C) / A_t for the trim,
  / atrE for the registry). SUT-R compares abs(P − C) in price in both modes (R-L15: A_t and atrE are positive common
  factors, so the order is the same), and under `tv9` rounds that price distance. A Pine form that divides first and
  compares d could resolve a near tie (within 5e-10 after rounding) the other way. That would be a class (d) residual
  to raise with the architect, not a SUT-R defect. The distances in the near-tie tests are 1e-11 and 3e-10 in price.
- **R-L25 (the ATR guards are operators).** The tests `A_t > 0`, `A' > 0`, `A'' > 0` (F-11b) and `atrE > 0` are MATH
  §0.3's "Zero and sign" rule (A_t <= 0 or na makes every ATR-unit quantity INVALID), a comparison the spec writes
  out, so they round under `tv9` like M02's dataOK (group A). A'' and atrE are read as ATR units under the same rule.
  The only operand that reaches one of them in the runs is S02's A'' = 6.757140517056461e-12, which rounds to 0
  (stress trace below). A Pine form with no explicit guard, relying on x/0 = na, would give q a value there; that
  would be a class (d) residual.
- **M05's per-side sort stays raw.** It is an array sort (a built-in), like M17's rank sort (AI-K23). Only the join
  test is an operator.
- **`merge_into`'s change test stays raw.** `(price, top, ...) != before` compares stored values with their own copy
  from before the assignment (an identity test, like M06 `_moved`).

### Sites deliberately left raw

- **Built-ins:**
  - `math.max` / `math.min`: the tracker crop, the void-merge and iFVG unions, the `maxAway` floor at 0, the region `lo` / `hi`, the `min(1, ·)` terms of F-11b;
  - `key_tk` (`math.round`);
  - M05's per-side sort (distance, then key).
- **Not floats:**
  - ints: `mitig` (`m > mitig`, `mitig == 0`), ages (`t − confBar > TRACK_AGE`, `t − bosBar <= 3`, `t − confBar >= LOCKOUT_BARS`), `lastBar == t − 1`, `nIn > IFVG_MAX_IN`, `n_indep >= 2`, family counts, the caps and `tau mod 5`;
  - times in ms (window tests, `we − ws > tfMs`);
  - keys, states, bools, the `isna` tests.
- **Identity tests:** `merge_into`'s change test (above).

### The RAW_COMPARE registry (sutr_engine)

`sutr_engine.R72_KEYS` maps every comparison key to the module that reads it, and `RAW_COMPARE` is built from it (all
values `"raw"`). It holds 21 keys:

- `m01_compare` … `m10_compare` (M01-M10);
- `m13_compare`;
- `m17_compare` and `m17_ds_count` (M17);
- `m18_compare`;
- `m20_compare` … `m26_compare` (M20-M26).

Group A's change request 1 (`m02`, `m08`, `m18`) and group B's change request 1 (`m23`-`m26`) are applied with it.
M12 and M14 have no float operator site (group A); M16 compares states and integer ages only (`step_m16`,
`regime_label`); M11, M15 and M19 are excluded (README "Scope"). The default scenario keeps
`tv9` in every module.

Tests in `tests/test_engine_plain.py`:

- `TestRawCompareRegistry.test_registry_lists_every_switched_module`: `R72_KEYS` and `RAW_COMPARE` equal a hand-written list of the 21 keys and 20 modules.
- `test_every_key_read_in_the_sources_is_registered`: scans the `sutr_*.py` sources other than `sutr_engine.py` for string tokens that are exactly a key, and requires the set found to equal `R72_KEYS`.
- `test_raw_compare_reaches_every_module`: each key set to `"bogus"` stops a plain 80-bar NQ 1h run with a `ValueError` naming that key, so every module reads its key on a plain run. With `RAW_COMPARE` the run completes, invariants 0.
- `TestRawComparePreRound2` (`SUTR_LONG=1`): RAW_COMPARE reproduces the pre-round-2 digests of the pre-existing record fields (proof below).

### Change requests (files group C may not edit)

Group A's change requests 2 and 3 are still open; group C's files do not include them:

1. **`sutr_volatility.vol_dq` (M10)** calls `sutr_foundation.volume_dq(volume, i, sym_type)` without a mode. It should pass `m10_compare`.
2. **`sutr_risk.cost_params` (M22)** calls `manual_cost_zero(ctx.sym.type, vals)` without a mode. It should pass `m22_compare`.

So under `RAW_COMPARE` these two tests still run tv9. Neither reaches a record field today (group A).

### Proofs

Scratch trees, as for groups A and B:

- **before** = `git archive` of HEAD 5e2fab8 (group B and the R-67 export included);
- **after** = before plus the new `sutr_liquidity.py` and `sutr_engine.py`.

The digest is `tests/run_plain.py` `digest()` (records, plots, alerts, drawings). All runs are plain full runs from a
single start, and every invariant counter is 0. Real data was used only for single-run digests. No start-point check
and no pre-registered statistic was run.

**(1) With every key raw, the digests equal "before" bit for bit.**

- **before / raw** = 5e2fab8's `RAW_COMPARE` plus the group A and B keys (`m02`, `m08`, `m18`, `m23`-`m26`) = raw.
- **after / raw** = the new `RAW_COMPARE` (all 21 keys).

| Data | Bars | before / default | before / raw | after / raw | after / default |
|---|---|---|---|---|---|
| NQ 1h full | 6,271 | `ff225fd9031a8382…` | same | same | same |
| ES 5m full | 16,786 | `40de270cea549d32…` | same | same | same |
| BTC 1h last 10,000 | 10,000 | `28b0bf75371e96f4…` | same | same | same |
| GC 1h full | 1,087 | `bef6d72ffa7b2be9…` | same | same | same |

The full digests are the four of group B: on real data nothing moved in group C either.

**RAW_COMPARE reproduces the pre-round-2 digests.** Pre-round-2 = commit ecef1cd, the SUT-R before the R-72 round-2
groups and the R-67 export. On it, both the default and its own `RAW_COMPARE` give:

- NQ 1h full: `d9663eb0e5962db63d243ed24576d987d0371f790d83d79628269b03b6da7559`
- ES 5m full: `38d669b3b04a458d5b0473ab6a800f51dd8843a88e555b94e39a5056126c2bea`

The live tree under the new `RAW_COMPARE`, with the record cut to the 114 pre-existing fields (rows 1-114; rows
115-133 are the record-only R-67 export, no plot), gives the same two digests bit for bit. This is
`TestRawComparePreRound2` (`SUTR_LONG=1`; 1 test, OK in 162 s). The 114 fields also equal ecef1cd's field by field (NaN = NaN) on NQ 1h.

**(2) With the default tv9, which record fields change.**

- **Real data (the 4 sets above): 0 fields on 0 bars.** Alerts and drawings are identical too.
- **Stress suite (56 scenarios from validation/stress/out, full runs, every bar confirmed; 136,888 bars): 1 scenario
  changes.** All 56 run without error, and the invariant counter `invHits` is 0 on every bar. 55 digests equal group
  B's after / default digests: group B's after tree (on 521307b) has the same SUT-R files as this round's before
  tree. The one that changes is **S02 flatline**. Its 400 flat bars (600-999) let ATR14 decay to 6.8e-12. S02 under:
  - before / default: `a99c01e6ed2cad23…`;
  - after / default: `49324831a3df1615…`;
  - after with `m04` / `m05` / `m07_compare` = raw: `a99c01e6ed2cad23…` (equal to before; proof (1) holds on S02 too).

  The fields that differ (before vs after default) number 25, on bars 1,001-1,049: `nFvg` 6 bars, `nIfvg` 5,
  `nPool` 5, `insertBar` 2, `nRegions` 2, `alertKey` 2, `alertMask` 3, `dsDn` 27, `dsUp` 26, `r67NearDn` /
  `r67NearNDn` 4, `r67TDn` 3, `tgtKey0Dn` / `tgtKindDn` / `tgtFormTDn` / `tgtBotDn` 3, `tgtChgWhyDn` 2, and on one bar
  each `dDn`, `pDispDn`, `pPriorDn`, `leadSide`, `lifeEvDn`, `r67CDn`, `tgtDn`, `tgtTopDn`. They all follow from one
  operator test.

  A tracer wraps `_cmp` and `_farthest` and logs every M04 / M05 / M07 test whose tv9 result differs from raw on
  the tv9 path. Over the whole S02 run it finds exactly one: bar 1,001, `fvg_quality`'s `A'' <= 0` (trace below).
- **Synthetic SYN-R72C.** The SYN-R72B generator (2,400 1h NQ-like bars, a seeded random walk on the 0.25 tick, seed 7202) is run through the after tree, and one near-tie operand is planted per run. The plants are computed from the base run's decision records and Phase A series (`plant_c.py`). Each run is cut 60 bars after its plant and run twice: default vs `m04` / `m05` / `m07_compare` = raw.

  | Plant | Edit | Fields that differ (bars) |
  |---|---|---|
  | E364 | bar 364 close → 19793.108297122613 | `nPool` 2 (364-365), `nRegions` 2 (364-365), `r67Dec` / `r67DecN` 2 (364, 366) |
  | E1004 | bar 1,004 close → 19910.756877623542 | `nPool` 1 (1,004), `nRegions` 1 (1,004), `r67Dec` / `r67DecN` 2 (1,004-1,005) |
  | R943 | bar 943 close → 19880.131516478654 | `insertBar` 1 (943), `nPool` 2 (943-944), `nRegions` 2 (943-944), `r67Dec` / `r67DecN` 2 (943, 945) |
  | G | bar 447 low 19695.75 → 19695.74611679555 | `nFvg` 24 (447-470), `nIfvg` 1 (471), `alertMask` 1 (471) |

  No other record field changed.

**Traces (operand pairs within 5e-10, equal after nine-digit rounding):**

| Bar | Field: tv9 vs raw | Site | Operands | round9 of both |
|---|---|---|---|---|
| E364 364 | `nPool` 18 vs 17; raw `r67Dec` holds the ejection `(BSL, keyTk 79881, DEC_EJECT, abs(P − C) = 177.1417028773867, atrE 11.809446858256198)` | `step_m04` ejection `d_E > 15` | d_E = 15.000000000300076 vs 15 | 15.0 = 15.0: not beyond under tv9. The level is ejected on bar 366 (d_E 15.91), where tv9 records the decision. |
| E1004 1,004 | `nPool` 30 vs 29; raw `r67Dec` adds the ejection of the chart FVG zone `(FVG_UP, keyTk 78882, abs(P − C) = 191.2568776235421, atrE 12.750458507981245)` | `step_m04` ejection | d_E = 15.000000000299865 vs 15 | 15.0 = 15.0; tv9 ejects on bar 1,005 |
| R943 943 | `insertBar` 1 vs 0, `nPool` 28 vs 27; tv9 `r67Dec` holds the re-entry `(BSL, keyTk 80017, DEC_REENTRY_REG, 124.1184835213462, atrE 12.411848351762094)` | `step_m04` registry re-entry `d_E <= 10` | d_E = 10.000000000300139 vs 10 | 10.0 = 10.0: re-enters under tv9. Raw re-enters on bar 945 (d_E 9.17). |
| G 447 | `nFvg` 11 vs 10 | `step_m07` chart FVG `gap >= 0.15·A_t` | gap `l_t − h_{t−2}` = 1.746116795551643 vs 0.15·A_t = 1.7461167955923615 (4.1e-11 apart; A_t = 11.640778637282411 after the edit) | 1.746116796 = 1.746116796: a bullish FVG under tv9. It inverts on bar 471 (`nIfvg` +1, `alertMask` bit 16384 under tv9 only). |
| S02 1,001 (stress) | `insertBar` 0 vs 1, `nPool` 2 vs 3, `nRegions` 1 vs 2 (tv9 vs raw) | `fvg_quality` guard `A'' <= 0` (F-11b; R-L25) | A'' = ATR14 of bar 999 = 6.757140517056461e-12 vs 0 | 0.0 = 0.0: under tv9 A'' is not positive, so q is na and the bullish FVG of bar 1,001 (low 17350.0 > high of bar 999 17308.5, gap 41.5 >= 0.15·6.23) is gated out. Under raw, min(1, Body/(1.2·A'')) = 1 and q >= 0.4 + 0.2·41.5/45.25 + 0.2 > 0.45, so it is a candidate. The next FVG (bar 1,002) then opens its own zone instead of extending it (R-L23): `insertBar` 1 vs 0 there and `nFvg` +1 from 1,002. |

**(3) Tests.** New near-tie tests in `tests/test_liquidity.py` (26 tests in 4 classes, all passing):

- `TestR72Keys` (4): the defaults, `raw`, invalid values at init and at the step, the registry entries, `_cmp` for every operator with na / None and the mode check, `_valid_pos` at 3e-10.
- `TestR72M07` (10):
  - the gap at `0.15·A − 3e-10`;
  - the strict `low > high_{t−2}` at +3e-10;
  - `A_t = 3e-10`;
  - the F-11b gate with the threshold 3e-10 above q;
  - the BOS tracker (3e-10 and 1e-10 margins);
  - the F-11b direction, range and `A'' <= 0` guards;
  - the mitigation ladder (every edge, both directions) and the crop;
  - the inversion through `step_m07` at bottom − 3e-10;
  - the iFVG upkeep (both polarities and the inside count);
  - the iFVG merge overlap.
- `TestR72M04` (10):
  - the merge tolerance at `0.10·A + 3e-10`;
  - the outer print at 0.5 tick + 3e-10;
  - the arrival trade-through at `P = high − 3e-10`;
  - the anchor scan (a scanned bar and the arrival bar);
  - the re-entry at `d_E = 10 + 3e-10` and the ejection at `15 + 3e-10`;
  - the zone lockout at `maxAway = 1 − 3e-10`;
  - `_farthest` with distances 1e-11 apart (the larger key under tv9, the farther under raw);
  - the budget trim with a BSL and an SSL 80 from C within 1e-11;
  - the full-pool re-entry at `80 − 3e-10`.
- `TestR72M05` (2): the span at `0.75·A + 3e-10`; `A_t = 3e-10`.

A mutation check removes the rounding (`L.round9 = identity`, so tv9 behaves as raw). 23 of the 26 tests then fail;
the 3 that still pass test the keys, not the rounding.

Registry and streaming tests: `tests/test_engine_plain.py` gains 8 tests: `TestRawCompareRegistry` 3,
`TestRawComparePreRound2` 1 (skipped unless `SUTR_LONG=1`), and `TestStreaming` 4.

Full unit loop after group C: **19 files, 815 tests, all pass**. The one skip is `TestRawComparePreRound2`, which
passes with `SUTR_LONG=1` in a separate run. Before this round the loop held 781 tests; group C added 26 in
`test_liquidity` and 8 in `test_engine_plain`.

### Streaming records and `--digest-only` (followups §4 item 5)

`tests/run_plain.py` (not an engine change: `sutr_engine` is untouched):

- **`StreamEngine(OpsEngine)`** replaces `self.rec` with one `StreamField` per record field. A `StreamField` buffers values and pickles each full chunk (4,096 values) to its own file `{k:03d}_{name}.pkl`. It supports `append`, `len`, `[i]` / `[-1]` / slices and iteration in order, so the engine's recording code and `run()`'s plots (which share the record's lists) work unchanged. `finish()` flushes the buffers and writes `manifest.json` (fields, files, counts, plots, chunk size, SUT-R version).
- **`digest_stream(out)`** builds the same byte stream as `digest()`: per value list, `[`, then each chunk's `json.dumps` with the brackets cut, joined by `, `, then `]`. So the two hashes are equal bit for bit, and only one chunk is in memory at a time.
- **CLI options:**
  - `--digest-only` streams into a temporary directory and deletes it after the summary;
  - `--stream-dir DIR` keeps the files (`read_stream(DIR)` reads them back; run 2 of `--twice` goes to `DIR_run2`);
  - `--since YYYY-MM-DD` cuts the file at a UTC date.

  The summary's `records` field says `memory`, `stream (deleted)` or `stream DIR`. Under `--twice` the first run's output and engine are released before the second run.

Proof (`TMPDIR` in the scratchpad, nice 10, one process each, other jobs running on the 4-CPU box):

| Run | Records | Digest | Wall s | ms per bar | Peak RSS (ru_maxrss) | Invariants |
|---|---|---|---|---|---|---|
| NQ 1h full | memory | `ff225fd9031a8382dddc9f62298867dea77a08fd47da02bd52a69634d0a268b4` | 77.2 | 12.3 | 155.7 MB | 0 |
| NQ 1h full | `--digest-only` | same | 80.9 | 12.9 | 145.6 MB | 0 |
| ES 5m full | memory | `40de270cea549d32dccb9e06051c4f44c44077bdb8a45efb778132ed443ed4dc` | 185.0 | 11.0 | 206.8 MB | 0 |
| ES 5m full | `--digest-only` | same | 181.1 | 10.8 | 167.9 MB | 0 |

`tests/test_engine_plain.py` `TestStreaming` (4 tests) checks the same on 300 NQ 1h bars with a 37-value chunk:

- the stream digest equals the memory digest;
- `digest()` over the `StreamField`s equals it too;
- `read_stream` returns the memory record;
- the `--digest-only` CLI prints the memory digest and removes its temporary directory.

**BTC 5m from 2017-01-01, `--digest-only`** (`--data BTC_5m --since 2017-01-01`, 1,037,604 bars; one run, nice 10, an
RSS watchdog set to stop it above 4,000,000 KiB). The first attempt, started with the group C commit, was stopped
at 884,736 streamed bars after 2.6 h, at about 10.5 ms per bar under load, by a restart of the machine, not by the
watchdog. The second run (2026-12-11, tree `eaa7013`, which has the same SUT-R files as the group C commit `d76cc84`)
completed:

| Bars (engine bars) | Engine time | ms per bar | Peak RSS (ru_maxrss) | RSS while streaming (10 s samples) | Invariants, audit | Digest |
|---|---|---|---|---|---|---|
| 1,037,604 (1,037,591) | 4,885 s (83 min wall time, load and digest included) | 4.71 | **2,954 MB** | 1.58 GB at the first bar, then a slow rise to 1.95 GB at the end | 0; clean | `42d11edad42a839cfa0fe011fb24856a3bcaa0a4a50b4ea88937bf1b2dae21e0` |

- **Where the peak comes from.** It is a transient while the CSV is loaded and the Phase A series are built, before
  the first bar. The 10 s samples missed it in this run; the first attempt caught it at 2.80 GB.
- **Why RSS rises while streaming** (about 0.36 KB per bar). This is state outside the record. The one list the
  engine grows per bar is `Engine.alerts`, one dict per fired alert; the rise was not broken down further.
- **Against the old estimate.** The in-memory estimate for this run was about 6 GB (`notes/followups.md` §3.6), so
  streaming saves about 3 GB, and the run stays under the 4 GB stop line.
- **Other jobs.** Phase 5's PineTS jobs (about 2-3 GB each) ran at the same time, in the same 14.3 GB memory cgroup,
  and the kernel OOM-killed one of them about 27 min into this run. From then on this run had `oom_score_adj` 1000,
  so that under memory pressure it would be killed first, not the other workflow's jobs.
- **Export well-formedness** (`r67`, not a start-point statistic): the near-set maxima were 21 / 16, with 0
  overflows (cap 40). The decision records had a maximum of 24 per bar and **7 overflow bars** (m > `R67_DEC_M` =
  16: fail-closed bars under R-93) on 59,706 bars with a decision.
- **Run time.** 4.7 ms per bar, against 3-11 ms per bar in the §3.6 estimate.

## Independent verification of groups A, B and C (2026-12-11)

The verifier wrote none of the round-2 code. It used its own tools, kept in the session scratchpad
`verify_r2/` and not committed: `run_one.py` (a runner with its own per-field hash, floats by `float.hex`),
`audit/scan.py` (an AST scan), `trace/syn_v.py` (synthetic series SYN-V72), and `trace/tracer.py`, `trace_key.py`,
`raw_leak.py` and `stream_syn.py`. Real data was used only for single-run digests, invariants, memory and run time.
No start-point check, no full-vs-later-start comparison and no pre-registered statistic was run.

### (1) RAW_COMPARE reproduces the pre-round-2 digests

The "before" tree is a git worktree of ecef1cd, the commit before round 2. Its phase6 ref files equal 3d19c71's;
the only phase5 ref change since then is title metadata. "HEAD" is 160933b. "fix" is HEAD plus the `_reach` fix
below. HEAD and fix digests use the 114 pre-existing fields, the 53 plots, the alerts and the drawings.

| Data | before / default | before / raw | HEAD / default | HEAD / `RAW_COMPARE` | fix / `RAW_COMPARE` |
|---|---|---|---|---|---|
| NQ 1h full | `d9663eb0e5962db6…` | same | same | same | same |
| ES 5m full | `38d669b3b04a458d…` | same | same | same | same |
| BTC 1h last 10,000 | `d8a1386dfc5dff30…` | same | same | same | same |
| GC 1h full | `95bcf95fee9fbf19…` | same | same | same | same |

- The full 64-hex digests equal the group A values above.
- The verifier's own per-field hashes agree as well: all 114 fields, all 53 plots, the alerts and the drawings, on all four sets, in both modes.
- Full 133-field digests are identical in both modes. HEAD and fix: NQ `ff225fd9031a8382…`, ES `40de270cea549d32…`, BTC `28b0bf75371e96f4…`, GC `bef6d72ffa7b2be9…`.
- Every invariant counter is 0.

### (2) Coverage audit

**Static scan.** `audit/scan.py` lists every `Compare` node and every call of a comparison helper in the 16 `sutr_*.py`
files: 1,175 rows, 957 operators and 218 helper calls. Each float operator was read in context.

- **Groups A, B and C** (foundation, structure, sessions, lifecycle, signal, visual, debug, liquidity, engine): every float operator goes through its module's key. The routes are:
  - `_cmp` / `pine_cmp` / `Cmp`;
  - M03's pre-rounded `hc` / `lc` / `cc` and `_r9`;
  - `er20_cmp` / `trend_next`;
  - `_valid_pos`;
  - `bucket_of(…, mode)`;
  - `_farthest`'s `round9` tuple.

  The operators left raw compare ints, times, keys, enum states, object identity (`merge_into`) or input validation (`manual_cost_zero`'s `< 0`). The M26 checks that are not Pine operators also stay raw (see "M26 readings"). Each of these has a stated reason in the section of its group.
- **No built-in was wrongly converted.** `math.max` / `min`, sorts, percentrank, RMAs and the `str.tostring` formatting stay raw.

**One defect, fixed.** `sutr_engine._reach` feeds plots 9-10 (`reachUp` / `reachDn`). It called `bucket_of(clamp(d,
0.25, 6))` with the default tv9 whatever the scenario was. So `RAW_COMPARE` did not switch it, while the same rule in
the K4 label (`sutr_visual._reach_tail`) reads `m25_compare`. Under `RAW_COMPARE`, with d within 5e-10 of a bucket
edge, plot and label could look up different buckets of `gBucket`.

- **Fix.** `_reach(c, …)` now uses `_reach_mode(c)`, which is scenario `m25_compare` validated as everywhere else. The default stays tv9.
- **Test.** `tests/test_engine_plain.py` `TestReachBucketCompare`: d = 1.75 − 3e-10 through the record getters. Under the default and under tv9 the plots show p (bucket 4 on); under raw and under `RAW_COMPARE` they are na (bucket 3 off); away from the edge the modes agree; a bogus key raises. The test fails on 160933b.
- **Effect on the data.** No digest moves: the fix row in the table above, and the 4 data sets.

**Dynamic check** (`raw_leak.py`, SYN-V72 below). Every per-scalar helper is wrapped, and the run counts each call
that still runs tv9 under `RAW_COMPARE`. It finds two sites, exactly the two open change requests:

- 1,987 calls of `volume_dq` from `sutr_volatility.vol_dq` (M10);
- 3 calls of `manual_cost_zero` from `sutr_risk.cost_params` (M22).

**Raw float operators outside the round-2 files.** These are not in the scope of this verification. They are change
requests for the owners of those files:

1. **`sutr_risk.pick_stop` (M22).** The stop-band tests on b = d/A (`d > 0`, `d < STOP_B_MIN`, `d >= STOP_B_MIN`, `d <= STOP_B_MAX`) are raw in both modes, while M23's N12 band `0.5 <= b <= 8` is converted. At a band edge within 5e-10, M22's pick and M23's N12 can disagree under tv9. A pool 1e-10 beyond C also counts as a skipped candidate (`stopSkip`). These tests should take `m22_compare`. The `A > 0` guards in `pick_stop` / `crr_prime` agree on engine bars: M01's `dataOK` already requires round9(A) > 0 under tv9.
2. **`sutr_forecast.step_m20` (M20).** `As > 0` tests ATR14 at the anchor bar s = t − k. That bar can be a non-engine bar, for example in a flat line where tv9 rounds A to 0, so it should take `m20_compare`. `at > 0` agrees on engine bars, for the same `dataOK` reason. `neff >= FQS_N0` is tie-safe, because n_eff = ncov·S/H is an integer over H. The module docstring AF-8 is stale: it says raw is the default, but the default is tv9 (`_compare_mode`).
3. **`sutr_volatility.vol_dq` (M10).** `not wv > 0.0` is raw. It belongs with the open `volume_dq` request.
4. **`sutr_types.Liq.distance`.** The `a <= 0` guard is used by `step_m17`'s distance cache. It is harmless on engine bars, for the same `dataOK` reason.
5. **`sutr_ranking` diagnostics.** The `rankViol` check and the N11 `approach_distance` (`p >= 0.5` on a grid) are diagnostics or display only.

### (3) Five-plus traces of tv9-vs-raw record differences (synthetic only)

**SYN-V72** (`trace/syn_v.py`, seed 7) is 2,000 1h BTC bars:

- bars 0-599: a random walk on a 0.01 grid;
- bars 600-999: flat;
- bars 1000-1199: a random walk;
- bars 1200-1999: a random walk where every 17th bar retests the prior 20-bar high or low at ±2e-10, and every 23rd bar closes 2e-10 above the prior 10-bar high;
- bars 1500-1559: volume 1e-12.

So near ties appear at price magnitude (2.9e4), not only near 0. The flags `flat`, `tiny` and `ties` switch the
segments on.

**Overall.** The default and `RAW_COMPARE` digests are `d8fd1d22bcd42ec9…` and `259651e58597b2b2…`: 100 of the 133
fields differ somewhere, and the invariants are 0 in both modes.

**Method.** Each trace below sets one key raw. The traced bar is the first bar where any record field differs, so the
state before it is identical in both runs. `tracer.py` wraps every per-scalar helper and logs each tv9 call whose
result differs from raw on the same operands. M02 / M01 Phase A and M03 work on arrays, so those three were read
directly from the series.

| # | Segments, key | Bar | Fields at the bar: tv9 vs raw | Site and operands | round9 |
|---|---|---|---|---|---|
| 1 | flat, `m02_compare` | 943 | `lvr` na vs −21.97894, `uBl` na vs 2.93e-05 (only these 2 fields over the run) | M02 `lvr_of` / `u_of` `A > 0`: A = atr14 = 4.953312e-10 | 0.0 (bar 942: 5.334e-10 → 1e-9, modes agree) |
| 2 | flat, `m01_compare` | 943 | `dataOK` 0 vs 1, `engine` 0 vs 1, and 6 fields that follow (27 over the run) | M01 `data_ok` `A > 0`, same A | 0.0 |
| 3 | tiny, `m01_compare` | 1,549 | `dqCode` 336 vs 80 (only field, bars 1,549-1,559) | `volume_dq` `Σ50 nz(volume) == 0`: Σ = 5e-11 | 0.0 == 0.0, DEGRADED |
| 4 | ties, `m06_compare` | 1,207 | `tgtDn` 28826.14 vs 28779.42, `lifeEvDn` 0 vs 8, `alertMask` 0 vs 896, `stop`, `crrP`, `pDispDn`, … (26 fields) | M06 `Cmp.traded` side −1 `low < P`: 28826.1399999998 < 28826.14 | both 28826.14: not swept under tv9 |
| 5 | ties, `m04_compare` | 1,224 | `insertBar` 1 vs 0, `nPool` 17 vs 16, `nReg`, `nRegions`, `r67Dec` / `r67DecN` 2 vs 1 | `_Bar04.arrival_ok` → `_traded` side +1 `high > P` (also `step_m04` line 1134): 28998.8100000002 > 28998.81 | both 28998.81: the level arrives under tv9, rejected under raw |
| 6 | ties, `m03_compare` | 1,259 | `insertBar` 1 vs 0, `nPool` 19 vs 18 | M03 swing (5) pivot high at bar 1,254 (28982.24), confirmed at 1,259. Bar 1,258's high is 28982.2400000002. | both 28982.24: under tv9 bar 1,254 is not beaten (the earliest wins), so the pivot and its M04 insert (key 2898224) exist; under raw they do not |

At bar 1,224 the tracer also logs the M26 oracle `_traded` mirror on the same operands. That run has M26 in tv9 and
M04 raw, and its invariants stay 0.

### (4) Digest-only mode

Each pair of runs below ran at the same time, nice 10, with other agents' PineTS jobs on the 4 CPUs. Peak RSS is
`ru_maxrss`.

| Run | Records | Digest | Engine s | Peak RSS | RSS sampled every 2 s, first → last |
|---|---|---|---|---|---|
| NQ 1h full | memory | `ff225fd9031a8382dddc9f62298867dea77a08fd47da02bd52a69634d0a268b4` | 43.3 | 153.8 MB | not sampled |
| NQ 1h full | `--digest-only` | same | 41.2 | 144.4 MB | not sampled |
| ES 5m full | memory | `40de270cea549d32dccb9e06051c4f44c44077bdb8a45efb778132ed443ed4dc` | 98.3 | 205.6 MB | 147 → 201 MB |
| ES 5m full | `--digest-only` | same | 100.4 | 166.2 MB | 147 → 162 MB |

- **Temporary directories.** `--digest-only` removed its temporary directory after each run.
- **Memory.** In memory, RSS grows about 3.2 KB per bar. Streaming, it grows about 0.9 KB per bar. That rest is state outside the record and is consistent with `Engine.alerts`, which held 9,908 alert dicts on ES.
- **Record values are immutable.** The value types in every field, nested tuple elements included, are int, float, None and tuple only (SYN-V72, both modes). So a chunk written early equals the final value.
- **Stream equals memory on SYN-V72.** The streamed digest equals the memory digest with chunk 37 and with chunk 4,096, in both modes, and `read_stream` returns the memory record field by field.

### (5) Unit tests

The full loop on the live tree with the fix passes: **19 files, 816 tests** (815 + `TestReachBucketCompare`). The one
skip is `TestRawComparePreRound2`. Run separately with `SUTR_LONG=1`, it passes after the fix.

## Critic round 2 (2026-12-11): the open change requests applied

The sites that still ran tv9 under `RAW_COMPARE`, and the raw float operators listed under (2) items 1-3, now take
their module's key:

| Site | Key | Change |
|---|---|---|
| `sutr_volatility.vol_dq` (M10) | `m10_compare` | passes the mode to `volume_dq`; `wv > 0` is `_gt(..., tv9)`; a bad mode raises |
| `sutr_risk.cost_params` (M22) | `m22_compare` | passes the mode to `manual_cost_zero` |
| `sutr_risk.pick_stop` (M22) | `m22_compare` | `A > 0`, `d > 0`, `d < 0.5`, `d >= 0.5`, `d <= 8` through `_cmp`; a bad mode raises |
| `sutr_forecast.step_m20` (M20) | `m20_compare` | `at > 0` and `As > 0` through `_pos` (na is False); the AF-8 docstring rewritten |

`crr_prime`'s `A > 0` stays raw (engine bars only, M01 `dataOK`; item 1 above). Items 4 and 5 of (2) are unchanged
(harmless on engine bars, diagnostics). Tests: `test_sutr_volatility.TestR72VolDq`, `test_sutr_risk.TestR72NearTies`,
`test_sutr_forecast.TestR72AtrGuards` (each a near tie at 1e-10 to 1e-12 where tv9 and raw split, and the caller
passing its key). Per-field digests on NQ 1h full, ES 5m full, BTC 1h last 10,000 and GC 1h vendor, default and
`RAW_COMPARE`, against the tree before the change: no existing field changed, the invariants are 0; the only new
fields are the R-94 export (`notes/followups.md` §4 item 8).
