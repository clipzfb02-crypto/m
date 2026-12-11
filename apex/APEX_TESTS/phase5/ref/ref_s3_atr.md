# ref_s3_atr · usage card (BUILD_PLAN S3 parity reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s3_atr.py` (library + CLI), tests `tests/test_ref_s3_atr.py`, Pine twin `tests/fixtures/s3_probe.pine`.
- **For:** the S3 step writer (BUILD_PLAN S3 "Foundations"), and Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-04 by the S3 test-support agent (BUILD_PLAN process rule 6).
- **Independence:** written from ARCH §3.1 rows 01-02, §4.1, §4.2 E0, §6.3, RT_pine P-15/P-20, §20.2 R-25/R-53; MATH §0.1-§0.3, F-01…F-07; REG NRM-04, DQ-02; E5 R10.2; the docs mirror; `refcommon.py`. Never from `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rulings 2026-12-06** (ARCH §20.2 R-53, R-25; applied the same day, section 10): `atrE` = A while ATR200 is na (`atrE_rule` "fallback", the new default; the old na-until-bar-199 reading is kept as "strict"); the HOLE text now states R-25, and S3's flag is its no-template branch (documentation only); the shared `refcommon.git_info` no longer cuts the first character of the first `dirty_ref_paths` entry. Sections 2, 5, 6, 7 and 8 are updated and the runs re-run.

## 1. What the S3 card compares, and what this reference supplies

| S3 acceptance bullet | Reference output | Check |
|---|---|---|
| "`atr14`, `atr100` and `lvr` debug plots match a Python RMA reference built on `apexdata.py` (relative error ≤ 1e-9 after 100 bars)" | columns `atr14`, `atr100`, `lvr` | `compare_pinets.py`, tolerance `|x_P − x_R| ≤ 1e-9·max(1, |x_R|)`, bars 0-99 skipped (`--warmup 100`) |
| "GAP flags on the CME roll days listed by E5 R10.2 are reported" | column `gapBar`; roll rows in the sidecar | `ref_s3_atr.py rolls` (a table plus a verdict); `gapBar` also compared exactly on every bar |
| reload dependence (T6 prefix on "DOL Price"), PineTS ms/bar | — | harness runs, not references |

The data come from `refcommon.load`, which mirrors exactly what `run_pinets.mjs` feeds. Tests check that it agrees with `apexdata.load` on the data-lab files.

Informational columns are not gated by the S3 card; they are kept for SUT-R and for triage. They are: `tr`, `atr200`, `atrE`, `uBl`, `tau`, `warm`, `dataOK`, `dtMin`, and the two PineTS-emulation columns `lvr_p10` and `gapBar_p10`.

## 2. What S3 must add to the Pine (the formulas the reference implements)

The required lines are ARCH §4.1 / MATH F-01…F-06, all at global scope and unconditional:

```pine
float atr14  = ta.atr(14)                                        // A (F-02); fixed length, no input
float atr100 = ta.rma(ta.tr(true), 100)                          // Ā (F-02); ta.tr(TRUE), not the variable ta.tr
float lvr    = atr14 > 0 and atr100 > 0 ? math.log(atr14 / atr100) : na   // F-03 + MATH §0.3 guard
bool  gapBar = math.abs(open - close[1]) > 4 * atr14[1]          // F-06; strict >; false while atr14[1] is na
```

### Required transient parity plots

These are 4 plot counts. Use constant colours, list them in `STEP_LOG.md`, and S20 removes them (ARCH §16.2).

| Pine title (exact) | Column | Unit / type | na rule and warm-up (0-based `bar_index` of the run) | Compare |
|---|---|---|---|---|
| `ATR14 [L2]` | `atr14` | price · L2 | na on bars 0-12; first value on bar 13 = mean of TR[0..13] | tol, warm-up 100 |
| `ATR100 [L2]` | `atr100` | price · L2 | na on bars 0-98; first value on bar 99 | tol, warm-up 100 |
| `lvr [L2]` | `lvr` | dimensionless · L2 | na on bars 0-98, and wherever A ≤ 0 or Ā ≤ 0 | tol, warm-up 100 |
| `GAP flag [L3]` (plot `gapBar ? 1 : 0`) | `gapBar` | 0/1 · L3 | 0 on bar 0 and while `atr14[1]` is na (bars 0-13) | exact, every bar |

**As built (verification note, 2026-12-06).** The S3 step (`cad4db8`, `ae3649f`) followed the project's transient-plot convention from S2 and put the prefix `PARITY S3 ` in front of each title: `PARITY S3 ATR14 [L2]`, `PARITY S3 ATR100 [L2]`, `PARITY S3 lvr [L2]` and `PARITY S3 GAP flag [L3]`, plus `PARITY S3 dataOK [L2]`, `PARITY S3 tau [L2]`, `PARITY S3 HOLE flag [L3]` and `PARITY S3 integInH [L3]`. The formulas and columns are the ones in these tables. Only the titles differ, so the commands in section 3 take the prefix as a variable. `behavioural/S3.sh` uses the prefixed titles. The probe `tests/fixtures/s3_probe.pine` keeps the bare titles.

### Optional plots

These are the same formulas as `tests/fixtures/s3_probe.pine`. Add only the ones you want to check. Each costs one plot count.

| Title | Column | Rule |
|---|---|---|
| `TR [L2]` | `tr` | `ta.tr(true)`; bar 0 = high − low |
| `ATR200 [L2]` | `atr200` | `ta.atr(200)`, first value on bar 199 |
| `atrE [L2]` | `atrE` | `na(atr200) ? atr14 : math.max(atr14, atr200)` (ARCH §20.2 R-53, MATH F-02): A while ATR200 is na, so first valid on bar 13 with A; compared from bar 100 like A |
| `u [L2]` | `uBl` | `atr14 > 0 and atr100 > 0 ? math.sqrt(atr14 * atr100) : na` |
| `tau [L2]` | `tau` | `math.floor(time / (timeframe.in_seconds() * 1000.0))` (exact) |
| `warm [L2]` | `warm` | `bar_index >= 513` (exact) |
| `dataOK [L2]` | `dataOK` | OHLC and `time` not na, `not na(atr14) and atr14 > 0`; no warm-up inside (exact; first true bar 13) |
| `dtMin [L2]` | `dtMin` | `(time - time[1]) / 60000.0` |

### Static checks PineTS cannot make (do them by grep or desk check)

1. TR must be `ta.tr(true)`. On TradingView the variable `ta.tr` is `ta.tr(false)`: it is na on bar 0, so Ā would start on bar 100. PineTS 0.13.1 defaults that variable to `true`, so no offline run can see the difference (`README.md` divergence table).
2. `ta.atr(14)` must be a literal 14. The `atrLen` input is removed (S3 card; ARCH §17.5).
3. Every `ta.*` call must sit at global scope and run unconditionally (ARCH §4.1, CW10003).
4. `lvr` and `u` must be guarded with `> 0`. `math.log` is documented only for numbers > 0 (REF `math.log()`), and a float division by 0 gives na (METH line 466).

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data

# 1. references (about 1 s each; each writes out/<name>.csv.gz + .meta.json + .summary.json)
$PY $R/ref_s3_atr.py --data NQ_1h  --tf 60 --symbol NQ                  # -> ref_s3_atr_NQ_1h            (= G4 NQ run)
$PY $R/ref_s3_atr.py --data ES_5m  --tf 5  --symbol ES  --bars 8000     # -> ref_s3_atr_ES_5m_b8000      (= G4 ES run)
$PY $R/ref_s3_atr.py --data ES_5m  --tf 5  --symbol ES  --skip 8786     # -> ref_s3_atr_ES_5m_s8786      (last 8,000)
$PY $R/ref_s3_atr.py --data BTC_1h --tf 60 --symbol BTC --bars 8000     # -> ref_s3_atr_BTC_1h_b8000     (= G4 BTC run, 2012)
$PY $R/ref_s3_atr.py --data BTC_1h --tf 60 --symbol BTC --skip 122206   # -> ref_s3_atr_BTC_1h_s122206   (last 8,000)

# 2. PineTS runs. The G4 runs are reused: $P5/out/S3_NQ60.json, S3_ES5.json, S3_BTC60.json.
#    Two extra runs cover the last 8,000 bars (same flags as G4, plus --skip):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --skip 8786 --out $P5/out/S3_ES5_last8000.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/BTC_1h.csv.gz --tf 60 --symbol BTC \
     --skip 122206 --out $P5/out/S3_BTC60_last8000.json

# 3. parity (the card's rule). Without --warmup, compare_pinets reads the sidecar's per-column map:
#    100 for atr14/atr100/lvr and 0 for gapBar. Exit 0 = MATCH, 1 = mismatch, 2 = cannot compare.
#    T is the title prefix: "PARITY S3 " for apex/APEX_ULTIMATE.pine as built (section 2 note), "" for s3_probe.pine.
T="PARITY S3 "
MAP=(--map "${T}ATR14 [L2]=atr14" --map "${T}ATR100 [L2]=atr100" --map "${T}lvr [L2]=lvr" --map "${T}GAP flag [L3]=gapBar" --exact gapBar)
$PY $R/compare_pinets.py --pinets $P5/out/S3_NQ60.json          --ref $R/out/ref_s3_atr_NQ_1h.csv.gz          "${MAP[@]}" --report $P5/out/S3_parity_NQ60.md
$PY $R/compare_pinets.py --pinets $P5/out/S3_ES5.json           --ref $R/out/ref_s3_atr_ES_5m_b8000.csv.gz    "${MAP[@]}" --report $P5/out/S3_parity_ES5.md
$PY $R/compare_pinets.py --pinets $P5/out/S3_ES5_last8000.json  --ref $R/out/ref_s3_atr_ES_5m_s8786.csv.gz    "${MAP[@]}" --report $P5/out/S3_parity_ES5_last8000.md
$PY $R/compare_pinets.py --pinets $P5/out/S3_BTC60_last8000.json --ref $R/out/ref_s3_atr_BTC_1h_s122206.csv.gz "${MAP[@]}" --report $P5/out/S3_parity_BTC60_last8000.md
# BTC 2012 (the G4 run): atr14/atr100/gapBar as above; lvr against the PineTS-rounding emulation (section 5)
$PY $R/compare_pinets.py --pinets $P5/out/S3_BTC60.json --ref $R/out/ref_s3_atr_BTC_1h_b8000.csv.gz \
     --map "${T}ATR14 [L2]=atr14" --map "${T}ATR100 [L2]=atr100" --map "${T}lvr [L2]=lvr_p10" --map "${T}GAP flag [L3]=gapBar" --exact gapBar \
     --report $P5/out/S3_parity_BTC60.md

# 4. the GAP report on the E5 R10.2 roll bars (exit 0 = every listed bar agrees). The --gap-title/--atr-title defaults
#    are the bare titles, so pass the prefixed ones for the APEX file.
RT=(--gap-title "${T}GAP flag [L3]" --atr-title "${T}ATR14 [L2]")
$PY $R/ref_s3_atr.py rolls --pinets $P5/out/S3_NQ60.json         --ref $R/out/ref_s3_atr_NQ_1h.csv.gz       "${RT[@]}" --report $P5/out/S3_gap_rolls_NQ60.md
$PY $R/ref_s3_atr.py rolls --pinets $P5/out/S3_ES5_last8000.json --ref $R/out/ref_s3_atr_ES_5m_s8786.csv.gz "${RT[@]}" --report $P5/out/S3_gap_rolls_ES5.md

# 5. optional: the na pattern from bar 0 (atr14 na on 0-12, atr100/lvr on 0-98), expected MATCH
$PY $R/compare_pinets.py --pinets $P5/out/S3_NQ60.json --ref $R/out/ref_s3_atr_NQ_1h.csv.gz \
     --map "${T}ATR14 [L2]=atr14" --map "${T}ATR100 [L2]=atr100" --map "${T}lvr [L2]=lvr" --warmup 0
```

- **`--bars` vs `--skip`.**
  - `run_pinets.mjs --bars N` is an END index, so the G4 runs with `--bars 8000` are the **first** 8,000 bars: ES 2026-01-20…03-02 and BTC 2012-01-01…11-29.
  - The last 8,000 bars need `--skip rows − 8000`: 8786 for ES 5m (16,786 rows) and 122206 for BTC 1h (130,206 rows), for the files with the SHA-256 below.
  - If a data file changes, `ref_s3_atr.py --last 8000` computes the skip and records it in the sidecar. Pass that same `--skip` to PineTS.
  - `compare_pinets.py` refuses (exit 2) a run whose data SHA-256 or `--skip` differs from the reference.
- **Other flags:** a different `--params` (for example `'{"gap_compare": "raw"}'`) is for triage only. The card fixes the defaults.

## 4. Tolerances (from the card) and expected results

- **Gate.** `atr14`, `atr100` and `lvr` must agree within 1e-9·max(1, |x_R|) from bar 100 on (`--warmup 100`; bars 0-99 are not compared). na must equal na. `GAP flag` must be exactly equal on every bar.
- **Evidence for the expected results.** These are the results of `tests/fixtures/s3_probe.pine` (an ARCH-written Pine twin, not the APEX file) under PineTS 0.13.1 against this reference, 2026-12-04:

| Run (selection) | atr14 max abs / rel | atr100 max abs / rel | lvr max abs | GAP flag | Verdict |
|---|---|---|---|---|---|
| NQ 1h, all 6,271 bars | 5.01e-11 / 1.83e-12 | 5.0e-11 / 1.26e-12 | 2.81e-12 | 0 mismatches on 6,271 bars | MATCH |
| ES 5m, `--bars 8000` | 5.0e-11 / 4.26e-11 | 5.0e-11 / 2.34e-11 | 6.24e-11 | 0 / 8,000 | MATCH |
| ES 5m, `--skip 8786` (last 8,000) | 5.0e-11 / 4.11e-11 | 5.0e-11 / 1.95e-11 | 5.77e-11 | 0 / 8,000 | MATCH |
| BTC 1h, `--skip 122206` (last 8,000) | 5.02e-11 / 7.7e-13 | 5.06e-11 / 3.1e-13 | 8.7e-13 | 0 / 8,000 | MATCH |
| BTC 1h, `--bars 8000` (2012) | 5.0e-11 / 5.0e-11 | 5.0e-11 / 5.0e-11 | **2.79e-08 on 2,549 bars vs `lvr`**; 5.0e-11 vs `lvr_p10` | 0 / 8,000 | MATCH with `lvr_p10`; see section 5 |

- **All 12 columns.** With the optional plots too, every column matched on all five runs (warm-up from the sidecar map; flags exact). The only exception is `lvr` on BTC 2012.
- **What a mismatch means.** If the S3 file misses where the probe matched, the cause is in the S3 file or in a difference from ARCH. The usual causes:
  - a different TR (`ta.tr` variable, or a hand-written TR with `close[1]` na on bar 0);
  - an `atrLen` input left in;
  - an RMA seeded or updated differently;
  - an `lvr` guard that differs;
  - `>=` instead of `>` in GAP, or a GAP computed with `atr14` instead of `atr14[1]`.

## 5. Known differences (each one is named, so it can be triaged)

| Kind | Difference | Where it shows | How to handle it |
|---|---|---|---|
| PineTS 0.13.1 (VALIDATION_PLAN §1.2 class (c)) | PineTS stores every float series value rounded to 10 decimals (`Context.precision`, applied by `set()` and by every `ta.*` return; read from the package source map). For atr14 and atr100 that is an absolute 5e-11, inside the rule. For lvr = ln(A/Ā) it is a **relative** error of about 5e-11/A + 5e-11/Ā. | BTC 1h 2012, where A falls to 0.0017: 2,549 of 7,900 bars exceed 1e-9, with a maximum of 2.79e-08. On NQ, ES and BTC 2025-26 the effect is ≤ 1e-10. | Compare `lvr` with `lvr_p10`, which reproduces PineTS's storage rounding of A, Ā and lvr (Math.round half-up at 1e-10). It matches within 5e-11. This holds when lvr is computed as `math.log(atr14 / atr100)` from the two stored series. Another algebraic form, such as `math.log(atr14) - math.log(atr100)`, changes the rounding; then the BTC-2012 lvr check is informational only. TradingView does not round like this, so the reference keeps the docs value in `lvr`. |
| Docs | Comparison operators round float operands to nine fractional digits (TYPE line 414). PineTS and the research code compare raw doubles. | `gapBar` when \|O − C[1]\| and 4·A[1] differ by less than 5e-10. | No such bar exists in the five runs (`tie_sensitive_bars_tv9_vs_raw` is empty in every summary). `gapBar_p10` (PineTS-rounded A[1], raw compare) equals `gapBar` on every bar of all five runs. |
| DOCS-SILENT | `math.log` for an argument ≤ 0. | — | The guard `atr14 > 0 and atr100 > 0` makes it irrelevant (MATH §0.3: A ≤ 0 is INVALID). |
| ARCH reading | `warm` = "bar count ≥ 513" is read as 0-based `bar_index >= 513`, the bar from which `ta.percentrank(atr14, 500)` exists (MATH F-07). | A 1-based count would set the flag on bar 512. | `--params '{"warm_bars": 512}'` reproduces that reading for triage. |
| ARCH reading | `dataOK` "A computable" is read as A not na **and** A > 0 (MATH §0.3 INVALID → ARCH §6.3 BLOCKED). | It differs from "A not na" only where A == 0: BTC 2012 bars 13-14 (`bars_where_alternative_reading_differs`). | `--params '{"dataok_require_positive": false}'`. |
| Ruled (ARCH §20.2 R-53, 2026-12-06) | `atrE` = A while ATR200 is na (bars < 199), then `math.max(atr14, atr200)` (MATH F-02). Before the ruling this reference used the strict `math.max`, na until bar 199. REG NRM-04 still prints v2's literal `math.max(nz(A), nz(ATR200, nz(A)))`, which gives 0 instead of na on bars 0-12 (A na; `dataOK` false, so no engine bar reads it). | A strict `math.max` in the Pine leaves na on bars 13-198; v2's literal `nz` form differs only on bars 0-12, which the sidecar warm-up (100) does not compare. | `--params '{"atrE_rule": "strict"}'` reproduces the pre-ruling reading (sidecar warm-up 200), `"v2_nz"` the REG literal form. `atrE` is not an S3 parity column. |
| Experiment code (ARCH wins) | E3 `e3lib.true_range` uses close[0] as bar 0's previous close (it equals high − low on every data-lab bar). `e3lib.rma` seeds with `nanmean` and updates s + (x − s)/n. E4 `e4lib.rma` holds the value on an na bar (chart TR has none). E14 `e14ref.atr` uses (prev·(n−1) + tr)/n, PineTS's form. E3 also cuts its windows at segments; Pine never resets. | None numerically: all three agree with this reference within 1e-12 relative from bar 100, with the same first-valid bars (`TestDataLab.test_research_code_agreement`). | — |
| Out of scope at S3 (ruled: ARCH §20.2 R-25) | HOLE_t iff the gap [`time_close`_{t−1}, `time`_t), minus its overlap with the template's scheduled breaks (F-24, S6), exceeds 4 h (strict). Holidays and early closes are not predicted; their gap is a HOLE only when its unscheduled part exceeds 4 h (ARCH §20.2 R-60, 2026-12-10: a full-day closure is a HOLE, the CME holiday halt at exactly 4.0 h net is not). With no template every > 4 h gap is a HOLE (REG DQ-02). The template branch needs the S6 calendar; `integInH` needs HOLE. | — | S3 built the **no-template branch**, and S6 narrows M01's flag (STEP_LOG FOLLOW-UP S3). On the data-lab bars `time_close`_{t−1} = `time`_{t−1} + tf, so the no-template gap is dtMin − tf and the branch is dtMin − tf > 240 min: exactly the bars counted in section 6 (`time_gaps.bars_missing_interval_over_240min`). After S6 the HOLE bars are a subset of them. `behavioural/S3.sh` B4 checks the S3 flag with this module's `dt_min` and `integ_in_h(GAP or HOLE, 30)`. This reference has no HOLE or `integInH` column; the template branch is `ref_s6_sessions.hole_flags` (rule "template"; rule "dt" is the no-template branch). |

## 6. Recorded runs (2026-12-04; re-run 2026-12-06 after the rulings R-53/R-25)

Commands as in section 3. **Re-run 2026-12-06** (final, 19:20 UTC) with `ref_s3_atr.py` SHA-256 `d1f9d49490599875…` and `refcommon.py` `ef1ff6be55efa623…`, at git HEAD `ad694d5`; only `ref_s3_atr.py` (a one-character docstring fix) was uncommitted, and the sidecars list it in full as `apex/APEX_TESTS/phase5/ref/ref_s3_atr.py` (section 10). The first re-run (16:48 UTC, `d5412d2b553300df…` at `7f20467`) gave the same five output hashes. The first runs (2026-12-04) used `e726e343cb6372b5…` and `6ffb6412b558337d…` at `ec37295`.

### Inputs

| Data file | SHA-256 | Rows |
|---|---|---|
| `apex/validation/data/NQ_1h.csv.gz` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | 6,271 (2025-03-21 17:00 → 2026-04-15 22:00 UTC) |
| `apex/validation/data/ES_5m.csv.gz` | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` | 16,786 (2026-01-20 15:55 → 2026-04-15 23:25 UTC) |
| `apex/validation/data/BTC_1h.csv.gz` | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` | 130,206 (2012-01-01 00:00 → 2026-11-29 03:00 UTC) |

### Outputs

The outputs are deterministic: the same script, data and numpy/pandas give the same bytes.

| Output (`out/…csv.gz`) | Selection | Bars | Output SHA-256 |
|---|---|---|---|
| `ref_s3_atr_NQ_1h` | all | 6,271 | `1e4c745f178cdca1b7299f97f5298e7afa3708119e6ce2f6146b5a5be19ddbd8` |
| `ref_s3_atr_ES_5m_b8000` | `--bars 8000` (2026-01-20 15:55 → 03-02 19:30) | 8,000 | `f1cd3f10e6b776c85581b65a210eb25d6ba6cd8dabc4c2b288a7b0e7a18b9d26` |
| `ref_s3_atr_ES_5m_s8786` | `--skip 8786` (2026-03-05 16:05 → 04-15 23:25) | 8,000 | `2583cb4f8f10657cae8fc409cb967a262b482e0f62a6f75755f99c11cc0d0cb3` |
| `ref_s3_atr_BTC_1h_b8000` | `--bars 8000` (2012-01-01 00:00 → 11-29 07:00) | 8,000 | `2f69af3a99727f0951cf6cdf1d0ae1a9eb0734148b148dae5440c44cb633114f` |
| `ref_s3_atr_BTC_1h_s122206` | `--skip 122206` (2025-12-15 08:00 → 2026-11-29 03:00) | 8,000 | `6596df6c3cfb2e181fb952d58d4bd5bf256ae0284cf23b4bab6b70000669d926` |

**Rulings 2026-12-06 (R-53).** Every output hash changed, and only because of `atrE`: compared column by column with the 2026-12-04 outputs, `atrE` differs on bars 13-198 of every run (186 bars, now equal to `atr14`; na before) and nowhere else, and every other column is bit-identical. Previous hashes (2026-12-04): NQ 1h `ed4c4168…`, ES 5m b8000 `6879725d…`, ES 5m s8786 `50f79772…`, BTC 1h b8000 `c707ce6f…`, BTC 1h s122206 `6eb0b3c5…`. `--params '{"atrE_rule": "strict"}'` reproduces the previous values, and the previous five hashes byte for byte when written under the same file names (`--out <dir>/ref_s3_atr_<name>.csv.gz`; the gzip header carries the file name), checked 2026-12-06.

### Key statistics

All are from bar 100 on. A and Ā are in price units. In every run the first valid bar is 13 for A, 99 for Ā and lvr, 199 for ATR200, and 13 for atrE (R-53; it was 199 before the ruling). dataOK is first true on bar 13, except BTC 2012, where it is bar 15 because A == 0 on bars 13-14. These statistics, the GAP report and the HOLE input counts below are unchanged by the 2026-12-06 re-run.

| Run | A min / median / max | Ā min / median / max | lvr p05 / median / p95 (min, max) | GAP bars |
|---|---|---|---|---|
| NQ 1h | 25.10 / 69.73 / 386.82 | 36.73 / 71.37 / 217.20 | −0.414 / −0.036 / 0.354 (−0.998, 0.894) | 3 |
| ES 5m first 8,000 | 1.084 / 4.225 / 16.10 | 1.929 / 4.632 / 9.897 | −0.703 / −0.095 / 0.540 (−1.129, 0.932) | 2 |
| ES 5m last 8,000 | 1.020 / 5.598 / 31.80 | 2.472 / 6.123 / 13.64 | −0.673 / −0.049 / 0.441 (−1.002, 0.994) | 4 |
| BTC 1h 2012 | 0.00169 / 0.0480 / 0.838 | 0.00632 / 0.0560 / 0.372 | −0.922 / −0.077 / 0.570 (−2.094, 1.220) | 6 |
| BTC 1h last 8,000 | 55.05 / 424.15 / 1764.02 | 159.87 / 422.02 / 1063.78 | −0.594 / −0.005 / 0.341 (−1.075, 0.852) | 0 |

### GAP report on the E5 R10.2 roll bars

This is the card's "reported" item; `ref_s3_atr.py rolls` prints the same table for the S3 run. The ratio is |O − C[1]| / A[1].

| Run | Listed bar (UTC open) | Bar | O − C[1] | A[1] | Ratio | GAP |
|---|---|---|---|---|---|---|
| NQ 1h | 2025-06-08 22:00 roll | 1242 | +236.00 | 72.819 | 3.241 | **0** |
| NQ 1h | 2025-09-01 00:00 roll | 2613 | +247.25 | 55.829 | 4.429 | **1** |
| NQ 1h | 2025-12-14 23:00 roll | 4309 | +260.75 | 96.193 | 2.711 | **0** |
| NQ 1h | 2026-03-15 22:00 roll | 5747 | +164.75 | 109.875 | 1.499 | **0** |
| ES 5m last 8,000 | 2026-03-15 22:00 roll | 1727 | +34.50 | 5.287 | 6.526 | **1** |

- **Which listed bars are in the runs.** ES 5m first 8,000 contains none of them. The ES 2025 rolls and the 2025-09-03 interleaved bar predate the ES 5m file. BTC is spot and has no rolls.
- **The gaps match E5.** They equal E5's quoted values: NQ +236.0, +247.25, +260.75, +164.75, and ES +34.5, which is the same value as on 1h.
- **Finding to report.** On NQ 1h the 4·A[1] rule flags only 1 of the 4 roll switches. A switch moves price by 0.7-1.1% (236.00/21,809.5 … 164.75/24,335.25), and NQ's 1h ATR is large enough to absorb it. So per MATH F-06 (a roll counts only as a GAP), `integInH` will miss 3 of the 4 NQ 1h rolls. On 5m the same switch is 6.5 ATR.
- **Other GAP bars.** These are weekend or holiday reopens:
  - NQ: 2025-11-30 23:00 (after the Thanksgiving hole) and 2026-04-12 22:00;
  - ES first 8,000: 2026-01-25 23:00 and 03-01 23:00;
  - ES last 8,000: 2026-03-08 22:00, 03-22 22:00 and 04-12 22:00 (plus the roll above);
  - BTC 2012: 6 bars;
  - BTC last 8,000: none.

### HOLE input counts (dtMin − tf > 240 min: the R-25 no-template HOLE as built in S3; the S6 HOLE is a subset)

| Run | Bars |
|---|---|
| NQ 1h | 64 |
| ES 5m first 8,000 | 7 |
| ES 5m last 8,000 | 6 |
| BTC 2012 | 0 |
| BTC last 8,000 | 4 |

The CME bars are weekends and holidays. The largest BTC 2026 gap is 18,780 min on 2026-10-13. The full lists are in the `.summary.json` files.

## 7. Self-tests

```bash
$SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s3_atr.py -v      # 23 tests, about 3 s
```

The suite covers:
- hand-computed seeds and updates in exact rationals;
- the default first-valid bars (atrE on bar 13, R-53), and the three `atrE_rule` values with their sidecar warm-up;
- the lvr and u guards;
- GAP strictness, its na rule and the nine-digit rule;
- `integInH` windows, tau and timeframe parsing, `warm`, `dataOK` and `dtMin`;
- the PineTS rounding emulation, against node `Math.round`;
- F-05 asset class and TF group;
- the symbol presets, against `run_pinets.mjs SYMBOL_PRESETS`;
- causality and `--skip` restart;
- agreement with the E3, E4 and E14 research code;
- the NQ and ES roll bars;
- the `rolls` report, the CLI and the sidecar;
- PineTS: `s3_probe.pine` equals the reference on every column (NQ 1h, `--bars 900 --skip 150`), and the BTC-2012 lvr divergence appears against `lvr` and vanishes against `lvr_p10`;
- the shared `refcommon.porcelain_paths` / `git_info` (an unstaged " M" line keeps its full path; every live `dirty_ref_paths` entry starts with `apex/APEX_TESTS/phase5/ref/`).

Data-lab and PineTS groups skip with a reason when a file, node or the harness is missing. Last run, 2026-12-06 after the rulings: **23/23 OK** (21/21 on 2026-12-04; the rulings added `test_atre_rules` and `test_refcommon_git_info_porcelain`). `tests/test_refcommon.py`: 32/32 OK after the shared fix.

## 8. Library API (for SUT-R)

All functions are pure, take numpy float64 arrays and use NaN for na. See the module docstring for the full list.

| Function | Returns |
|---|---|
| `m02_series(high, low, close, params=None)` | tr, atr14, atr100, atr200, atrE, lvr, uBl |
| `atr_e(a14, a200, rule="fallback")` | atrE (R-53: A while ATR200 is na; "strict", "v2_nz" for triage) |
| `lvr_of`, `u_of` | lvr and u from A and Ā, with the > 0 guard |
| `gap_bar(open, close, atr14, mult=4.0, compare="tv9")` | the GAP flag |
| `integ_in_h(flags, H)` | any flag in (t − H, t] |
| `tau(time_ms, tf_ms)` | the timestamp index |
| `tf_ms_of(tf)` | timeframe in ms |
| `warm_flag(n)` | the warm-up flag |
| `data_ok(...)` | the `dataOK` flag |
| `dt_min(time_ms)` | open-to-open minutes |
| `pinets_p10(x)` | PineTS 10-decimal storage emulation |
| `asset_class(root, type)` | F-05 asset class |
| `tf_group(tf_seconds)` | F-05 TF group |
| `tick_value(mintick, pointvalue)` | tick value TV |
| `symbol_constants(symbol, tf_ms)` | tickVal, assetClass and tfGroup per run: NQ 5.0 · EQIDX; ES 12.5 · EQIDX; BTC 0.01 · CRYPTO; 1h is ">15m" and 5m is "<=15m" |
| `compute(df, tf_ms, params)` | the per-bar table |
| `warmup_map(params=None)` | the sidecar's first compared bar per column (atrE 100; 200 under "strict") |
| `roll_report`, `roll_table` | the GAP report rows and table |
| `summarize(...)` | the run summary |

## 9. Independent verification (2026-12-06)

The verifier did not write this module. It did not open `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`. The script and `refcommon.py` were not changed (SHA-256 still `e726e343…` and `6ffb6412…`). Only this card was edited.

- **Second implementation.** A literal bar-by-bar transcription of the docs' `pine_atr` / `pine_rma` (REF `ta.atr()`, `ta.rma()`, `ta.tr()`), loaded through `apexdata.load` rather than `refcommon.load`. It was compared on every bar of three runs: NQ 1h (all), BTC 1h `--bars 8000` and ES 5m `--skip 8786`.
  - `tr`, `atr14`, `atr100`, `atr200` and `atrE` are bit-identical.
  - `lvr` agrees within 1.1e-16.
  - `gapBar`, `warm`, `dataOK` and `tau` have 0 mismatches.
  - The first valid bars are 13, 99, 199, 99 and 199. `dataOK` is first true on bar 13, or bar 15 on BTC 2012.
- **Exact rationals.** `atr14` was checked on bars 13, 14, 98, 99, 100, 512 and 513, and `atr100` on bars 99 and 100, on NQ, BTC 2012 and ES. The relative error is ≤ 5.4e-16. On BTC 2012 bars 13-14, A = 0 exactly.
- **Edge cases, hand-computed.**
  - GAP: a tie |O − C[1]| = 4·A[1] gives false. A gap 2e-9 above the threshold gives true. A gap 4e-10 above it gives false under `tv9` and true under `raw`. A[1] na gives false. A[1] = 0 gives true for a non-zero gap and false for a zero gap. A negative gap counts by its absolute value.
  - lvr: na for A = 0, for A = 3e-10 (it rounds to 0 in the operator), for Ā na and for Ā < 0. EX-05 gives lvr 0.1924 and u 24.221.
  - Window and flag edges: the RMA seed and the updates, `warm` on bars 512/513, `dataOK` for na/0/tiny A, `tau` across the 2026-03-08 DST weekend, the `integInH` window (t − H, t], and `atrE` na until bar 199.
- **Data checks.** The E5 R10.2 roll and control gaps match the ES and NQ 1h data exactly, all 11 listed bars. The GAP bar times equal section 6. The outputs reproduce the SHA-256 values in section 6 for NQ, BTC `--bars 8000` and ES `--skip 8786`.
- **Pine semantics, checked in the docs mirror.**
  - The RMA seed and alpha are from REF `ta.rma()`. TR's `handle_na` is from REF `ta.tr()`.
  - Comparisons round to nine digits (TYPE line 414).
  - A comparison with an na operand is false (TYPE line 907). A bool is never na (TYPE line 431).
  - `math.max` propagates na.
  - `ta.percentrank` gives na if its window holds an na (REF `ta.percentrank()`), so `warm` = `bar_index >= 513`.
- **PineTS.** `s3_probe.pine` on the full NQ 1h run gives MATCH. The S3 build outputs (`out/S3_*.json`, prefixed titles) give MATCH on all five runs for atr14, atr100, lvr (`lvr_p10` on BTC 2012), GAP, dataOK and tau. The `rolls` report agrees on every listed bar.
- **Self-tests:** 21/21 OK.
- **Defect found and fixed:** the card's commands used bare plot titles, so they returned "CANNOT COMPARE" against the S3 file as built. Section 3 now takes the title prefix `T`.

## 10. Rulings 2026-12-06 (ARCH §20.2 R-53, R-25; shared `refcommon.git_info` fix)

Applied by the S3 reference maintainer on 2026-12-06, from the governing text: ARCH §20.2 (R-53, R-25), MATH F-02 and F-06, REG NRM-04 and DQ-02, and the STEP_LOG FOLLOW-UP for step S3. `apex/APEX_ULTIMATE.pine` was not read.

| Ruling | Change here | Effect on the recorded runs |
|---|---|---|
| **R-53** `atrE` = max(A, ATR200), or A while ATR200 is na (MATH F-02: bar < 199, "as built in S3") | `atr_e()`; new param `atrE_rule` "fallback" (default) \| "strict" (the old default, kept) \| "v2_nz" (REG NRM-04's literal nz form, triage); sidecar warm-up for `atrE` 200 → 100 (`warmup_map`); sidecar formula text; probe `tests/fixtures/s3_probe.pine` now `na(atr200) ? atr14 : math.max(atr14, atr200)` | `atrE` = `atr14` on bars 13-198 (was na); every output hash changes (section 6); no gated column changes |
| **R-25** HOLE = the gap [`time_close`_{t−1}, `time`_t) net of the template's scheduled breaks > 4 h; no template → every > 4 h gap (REG DQ-02) | documentation only (module docstring, `dt_min`/`integ_in_h` docstrings, section 5): S3's flag is the no-template branch, dtMin − tf > 240 min on the data-lab bars; S6 narrows it (`ref_s6_sessions.hole_flags`) | none (no HOLE column; the section 6 counts are those bars) |
| Shared provenance defect (S4 verifier, `ref_s4_htf_levels.md` "Residual") | `refcommon.git_info` stripped the `git status --porcelain` output before slicing "XY PATH", so the first entry lost its first character ("pex/…"). The status output is no longer stripped; the parsing is `refcommon.porcelain_paths` (exported). **This is a change to a shared file** (`refcommon.py` `6ffb6412…` → `ef1ff6be…`); only the sidecars' `git.dirty_ref_paths` and `refcommon_sha256` change, no reference output does | sidecars now list `apex/APEX_TESTS/phase5/ref/…` in full |

**Re-checked on 2026-12-06.**
- Self-tests 23/23 OK; `tests/test_refcommon.py` 32/32 OK.
- The five section 3 reference runs re-run (section 6). Column by column against the 2026-12-04 outputs only `atrE` on bars 13-198 differs.
- Section 3 steps 3-5 against the S3 build outputs (`$P5/out/S3_*.json`, unchanged, prefixed titles): MATCH on all five runs (atr14, atr100, lvr or `lvr_p10` on BTC 2012, GAP exact), the `rolls` report agrees on every listed bar (NQ 1h, ES 5m last 8,000), and the na pattern from bar 0 is MATCH. The S3 build does not plot `atrE`, so R-53 is not checked against it here: the R-53 follow-up for the Pine is "as built, no change" (STEP_LOG FOLLOW-UP S3).
- The R-53 probe under PineTS 0.13.1 on the five selections of section 3: all 12 columns MATCH (sidecar warm-up; `lvr` → `lvr_p10` on BTC 2012), and `atrE` alone from bar 0 (`--warmup 0`) MATCH on every run (NQ 1h `atrE` max abs 5.01e-11 from bar 100).
- Section 9's "`atrE` na until bar 199" edge case is the pre-ruling reading, now `atrE_rule` "strict".

**Resumed and re-verified, 2026-12-06 19:20 UTC.** The first maintainer run ended (the workflow was interrupted) before it committed; its edits (`ref_s3_atr.py`, this card, `tests/test_ref_s3_atr.py`, `tests/fixtures/s3_probe.pine`, `refcommon.py`) were swept unreviewed into the sync commit `5642cc3` (STEP_LOG orchestrator NOTE 19:16 UTC). The resumed maintainer re-read the governing text (ARCH §20.2 R-53, R-25; MATH F-02, F-06; REG NRM-04, DQ-02; STEP_LOG FOLLOW-UP S3), reviewed those edits and re-ran every check above:
- one fix: the module docstring's source line `MATH =apex/…` lost a space (now `MATH = apex/…`; script SHA-256 `d5412d2b…` → `d1f9d494…`, no output change);
- self-tests 23/23 OK; `tests/test_refcommon.py` 32/32 OK;
- the five section 3 reference runs: the section 6 hashes reproduced exactly; `atrE_rule` "strict" reproduces the 2026-12-04 hashes; column by column only `atrE` differs, on bars 13-198 (186 bars, equal to `atr14`) of every run;
- the R-53 probe re-run under PineTS 0.13.1 on the five selections: all 12 columns MATCH (sidecar warm-up; `lvr_p10` on BTC 2012), and `atrE` from bar 0 MATCH on all five (NQ 1h max abs 5.01e-11);
- section 3 steps 3-5 against the S3 build outputs (`$P5/out/S3_*.json`, written 09:29-09:33 UTC, before the S6 work; the APEX file was not re-run or read): MATCH on all five runs, the `rolls` report agrees on every listed bar (NQ 1h, ES 5m last 8,000), and the na pattern from bar 0 is MATCH;
- the live provenance: every new sidecar's `git.dirty_ref_paths` is `["apex/APEX_TESTS/phase5/ref/ref_s3_atr.py"]`, the first-line case that the bug cut to "pex/…";
- no other reference's output depends on `atrE`: `ref_s5`, `ref_s10`, `ref_s11` and `ref_s12` import this module for A, Ā, lvr, `data_ok`, `gap_bar`, `tau` and the presets, never `atrE`, so no other card's hashes change.

**Rulings follow-ups verification, 2026-12-06 (independent verifier of every phase5 reference's rulings follow-ups).** R-53 and R-25 confirmed as ruled (above). One defect fixed, under ARCH §20.2 **R-22** ("asset class: §8.2 governs, root sets only when `syminfo.type == "futures"`"), which reaffirms MATH F-05: `asset_class(root, type_)` applied the EQIDX / ENERGY / METALS root sets to any type, so a stock with root CL was ENERGY and root ES with type "index" was EQIDX. It now applies them only to futures (`ref_s10_prior.prior_asset_class`, `ref_s11_cone.asset_class_of` and `ref_s13_risk.asset_class` already did; the S10 maintainer flagged the difference). The test `test_asset_class_tf_group_tick_value` adds the two non-futures cases. Effect: only the sidecar constant `assetClass` could change, and it does not on any of the ten presets (all futures, crypto or forex); no output column or hash changes. Script SHA-256 `d1f9d494…` → `b53a9a3f73a3e995…`, tests `a1c3a005…` → `d9497618df0c4f6b…`; self-tests 23/23 OK; NQ 1h and BTC 1h `--bars 8000` re-run: output SHA-256 `1e4c745f…` and `2f69af3a…` as in section 6, `assetClass` EQIDX and CRYPTO.
