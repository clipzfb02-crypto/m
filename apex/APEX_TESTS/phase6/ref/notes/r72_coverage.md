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
