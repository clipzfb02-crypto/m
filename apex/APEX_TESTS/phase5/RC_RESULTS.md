# APEX release candidate: offline harness results (S20b)

The pre-registered harness tests T1-T10 (`research/OFFLINE_TOOLCHAIN.md` §7.1) run on the release candidate
`apex/APEX_ULTIMATE.pine` (BUILD_PLAN S20, "Full harness dry run"). Every number below was read from a run on this
machine. PineTS is an offline engine. **None of this is a TradingView result.** TradingView behaviour is read only at
user compile checkpoint 3 (`COMPILE_FEEDBACK.md`) and in Phase 6.

**Written after the gate passed (VALIDATION_PLAN DEV-62).** `step_gate.sh 20` passed on this file at 2026-12-22T18:10:17Z
(STEP_LOG "S20 gate · 2026-12-22T18:10:17Z", the S20b review's entry). The independent S20b review changed the file and the probe,
so every run of the release candidate listed here was made again (only S20a's and S19's runs are reused); these results are committed with that build, in the commit
"APEX Phase 5 S20b review fixes" (the first S20b build, `6cf2af8f…`, is at `9174f6f`).

**PENDING (closeout, 2026-12-22): the script changed after these results.** The closeout build is `c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4`, 7,542 lines
(ARCH §20.2 R-152…R-155: unread request outputs and global names removed, class 9 says "zone entered" for a zone). Every
result below is for the previous build, `1dc279c5…`, and **none of them counts for the new build** until its own runs and
`step_gate.sh 20` finish and this file is updated from them. Until then the new build's status is NOT RUN.

## Header (VALIDATION_PLAN DEV-62)

| Item | SHA-256 |
|---|---|
| `apex/APEX_ULTIMATE.pine` (release candidate, 7,546 lines) | `1dc279c5d55303c00f72fbbcfedcf88d5f115cc9088a30fbf2b3a3665eb275c8` |
| Closeout build of `apex/APEX_ULTIMATE.pine` (7,542 lines), **gate pending** | `c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4` |
| Hooked scratch copy that T5 runs (`t5/t5_hooks.py`; ARCH §20.2 R-151) | `280a5e1b6116b6b8a7676d30f5ee36d9d57eef8b8ee6de6d8893dfceb2aad111` |
| T5 probe `probes/S20_t5_probe.pine` (986 plots, PineTS only) | `b8885f1c6729076e107d1e61f621f96e975591477394c17dcc14c647a04dc38c` |
| `apex/validation/pine/run_pinets.mjs` | `638eb010a060b23e8c1fb1c0735323aaaa390760f263968adb2b5a07e360bb6e` |
| `apex/validation/pine/repaint_test.mjs` | `829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676` |
| `apex/validation/pine/validate.cjs` | `edad34d4ad4c3820d64d1023237f893f73fcec0a93300944f7befa5498457287` |
| `t5/t5_eval.py` | `8a06e6e4446da66d6579138473ca028cac6630042fb80254cd2ebfceaf242238` |
| `t5/mk_controls.py` | `a1a8c39dfbe749a1ac5f1c53d29b2b28571d66b1003f84340aec560785e86f79` |
| `t5/t5_hooks.py` | `57e2f94ba32c68b876ee49923c92a87bab65ab4ad2c163249eb2c165c9b9f9fd` |
| `t5/r96_check.py` | `34549e10315391bdab580e01297f0a1a2b05f15025bcf578d08260ddac38bace` |
| `step_gate.sh` / `gate_steps.conf` / `behavioural/S20.sh` | `18e31f4ad9acadae2d6433bb5290ae5cc791b7d25d088300e031b7804c4a9059` / `d1d1172bf4170082e5f13e4115d93a1d079373e890653e77dde03d1f1e3bf3ea` / `51cfdaec8041e7c1ec49a345f439f9e752098af0772621b5fcbbb4aab9bfc8fc` |
| `rc/rc_tests.sh` / `rc/perturb.py` / `rc/rc_report.py` / `rc/size_report.py` / `rc/t10_pools.pine` | `7eefbc285f5511640e338960cf608465160d7ecf3d0c62b8f447475c07ae7434` / `973c7dd5136aa3c79b964557a4a79fdcc6da0e6c6109453d8b540220c6755466` / `f0f7dfdc8593ec6a6dd369fd357163a4bf33ce3a174ec9a27dc3487f63a86613` / `64686596296005b247150132647b7613966bbbdda3fcd68bc6cdcc750f1d7a8d` / `7439819e837010711c4214b17dad28bcf46cd37f47b06fd82053687e7ead4a14` |
| `apex/validation/stress/contracts/apex.json` | `19c789366275a7edd05f174c1346f12f1b1002ae44e83a4ec2a6eb919fa5e84f` |

Engine: **PineTS 0.13.1**, **node v22.23.5**. The Python tools run in the venv `apexvenv` (`python -I`).

| Data file (`apex/validation/data/`) | SHA-256 | Used by |
|---|---|---|
| `NQ_1h.csv.gz` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | G4, G5 (T3, T4, T6), T2, T5, T7, T9, B2-B10 |
| `NQ_5m.csv.gz` (NQ's `--lower`) | `7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5` | every NQ run except B6's planted run |
| `ES_5m.csv.gz` | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` | G4, T2, T3, T4/T6, T5, T7 ticks, T9, B2-B10 |
| `ES_1h.csv.gz` | `fd429eb86a1b5dac8ca2f81008aa9f4b93adf25345b05c9f5cc440fe52fbbc21` | T7 (real sub-bars), T9 DST autumn |
| `GC_1h.csv.gz` / `GC_5m.csv.gz` | `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce` / `cad66268742c24be606ed263970c60579f27a4992f48de36badb82b783217e1a` | G5 (T3, T4, T6), T2 |
| `BTC_1h.csv.gz` / `BTC_15m.csv.gz` | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` / `f2560b145909d201bff3f15fd6172fb1457c7df354412f621ef4e1e2babf9417` | G4, T2, T3, T4/T6 |
| `ES_1m.csv.gz` | `209a79b3cea38a26a1424b3d35e63ae1a136a9861446ca71707ba8e7c5d4aa1f` | T9 1m chart |
| `ES_1D.csv.gz` | `05cd2f2185ee8a4305412ef8eb4b4045355a98bef43a4f8c1e32201dfcfd2090` | T9 1D chart |

Derived files (written by `rc/perturb.py`, deterministic, gzip mtime 0): `NQ_1h_volnan` `95c09201…`, `NQ_1h_del`
`dc9e40f1…`, `NQ_1h_roll` `62a065c5…` (each from the first 3,000 rows of `NQ_1h.csv.gz`); `ES_5m_first8000`
`1be41cc1…` and `BTC_1h_first8000` `8927abc4…` (the first 8,000 rows, unchanged).

**`missing_timeframes` and `unknown_tickers`: empty in every run listed here** (each run's `meta`; `rc_report.py`
prints them per row). The one exception is planted: B6 runs NQ 1h without `--lower`, so its `meta` lists the missing
30m grid, and `t5_eval.py` must and does label that pair NOT RUN "missing timeframe" (DEV-62).

## Summary

| Test | Criterion (§7.1) | Result |
|---|---|---|
| T1 static gate | 0 validator errors; 0 blocking lint findings | **PASS** (G1-G3) |
| T2 smoke matrix | 0 runtime warnings; 0 unknown / missing; core plot non-na on ≥ 95% after warm-up; drawings within budget | **PASS**, 28 of 28 runs |
| T3 controls | 12 / 12 on each dataset | **PASS** on NQ 1h, GC 1h, ES 5m, BTC 1h |
| T4 no-repaint (prefix) | 0 mismatches on every plot at every cut; 0 differing alert keys and messages | **PASS** on NQ 1h, GC 1h, ES 5m, BTC 1h (6 cuts each) |
| T5 start-point parity | milestone gate (R-67, R-68, R-31, R-148; controls first) | **PASS**; 3 of 6 pairs with the M20 class NOT RUN (DEV-56) |
| T6 reload dependence | 0 mismatches on signal plots, default inputs | **PASS** (the T4 runs use default inputs; 0 mismatches) |
| T7 live approximation | 0 confirmed mismatches; alerts on unconfirmed ticks only if declared | **PASS** (approximated, offline) on NQ 1h synthetic ticks and ES 1h real 5m sub-bars |
| T8 reference parity per module | exact for int/bool, ≤ 1e-9 for floats, ≥ 2 datasets | **PASS as cited per step** (S3-S12); not re-run here. B9 proves the shipped plots unchanged since S20a |
| T9 data perturbation | 0 runtime errors; no NaN in signal plots; the volume notice; drawings within budget | **PASS**, 8 of 8 runs (core coverage NOT RUN on the two runs shorter than the warm-up) |
| T10 objects and cost proxy | objects within budget; ms/bar within 2× of the previous commit, back to back | **PASS** for objects (after every bar). ms/bar ratio against S20a 1.08 and 0.89, but the back-to-back condition is **NOT RUN** on this file (it held on the first S20b build: 1.03 and 1.07) |

## T1 · Static gate

`step_gate.sh 20` stages G1-G3 (gate log in STEP_LOG):
- **G1:** `pinescript-v6-validator` 0.4.3 reports 0 errors, 0 warnings, 0 info. The APX lints report 0 errors,
  0 warnings, 6 info.
- **G2:** pynescript parses all 122 changed chunks.
- **G3:** `lint_selftest.sh` PASS: every control is caught, including R-121's L-MED and R-112's L-LBI. Every lint is
  blocking and reports 0 findings.
- **`reality_apex.mjs --step 20`:**
  - 14 `plot()` and 8 `alertcondition()` calls, 0 transient parity plots (cap 0). RC-DRAW reports 0 findings.
  - RC-DRAW lists 31 review items. They were confirmed by review at S20b: every flagged x coordinate is `xEnd`, `xLbl`,
    `xo`, `xl` or `xR`, and each is at most `bar_index` + 130.
    - `xEnd` = (`x0Eng` or `bar_index`) + 20.
    - `xLbl` ≤ `x0Eng` + H, with H ≤ 120 (the Horizon input's largest option).
    - `xo` ≤ `xLbl` + 10.
    - `xl` ∈ {`xLbl`, `bar_index`}.
    - `xR` = `xEnd`.
    - `x0Eng` ≤ `bar_index`.
  - Every x is therefore inside TradingView's `bar_index` + 500, and the left edge goes through `f_x()`.

## T2 · Smoke matrix

Command: `RC_DIR=<scratch>/rc bash apex/APEX_TESTS/phase5/rc/rc_tests.sh T2`, then `rc_report.py --rc <scratch>/rc --pine apex/APEX_ULTIMATE.pine --b9 <scratch>/s20b` (a missing, failed or stale run is a FAIL; the whole report reads "RC REPORT: PASS"). Each run is
`run_pinets.mjs --bars 3000 --drawings` on the first 3,000 bars, with `--inputs` set per row. GC 1h has only 1,087
bars.

Datasets and flags:
- **NQ 1h:** `--agg session --lower NQ_5m@5`
- **ES 5m:** no extra flags
- **BTC 1h:** `--lower BTC_15m@15`
- **GC 1h:** `--lower GC_5m@5`

Rows: Operating Mode BALANCED / FAST × Display Clean / Detailed / Debug on each of the four datasets, then Trading
Style Scalping / Swing / Custom and the Look "Classic DOL look" on NQ 1h. The rows come from `rc/rc_report.py`.

Column notes:
- **Warm-up:** 513 bars, the gate's.
- **Core plot:** `DOL side −1/0/+1 [K2·L4]`.
- **Budget:** ARCH §16.3 / §13.4, which `gate_eval.mjs` applies: lines, boxes and labels 400 each, polylines 8,
  tables 4.

| run | bars | warnings | unknown / missing | titles | core non-na after warm-up | drawings at end | ms/bar | result |
|---|---|---|---|---|---|---|---|---|
| T2_BTC60_BALANCED_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 32.2 | PASS |
| T2_BTC60_BALANCED_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 16, tables 3 | 33.4 | PASS |
| T2_BTC60_BALANCED_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 5, tables 2 | 33.7 | PASS |
| T2_BTC60_FAST_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 32.3 | PASS |
| T2_BTC60_FAST_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 16, tables 3 | 29.9 | PASS |
| T2_BTC60_FAST_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 5, tables 2 | 33.5 | PASS |
| T2_ES5_BALANCED_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 29.4 | PASS |
| T2_ES5_BALANCED_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 3, lines 12, tables 3 | 26.0 | PASS |
| T2_ES5_BALANCED_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 3, lines 3, tables 2 | 26.8 | PASS |
| T2_ES5_FAST_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 26.9 | PASS |
| T2_ES5_FAST_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 3, lines 12, tables 3 | 26.5 | PASS |
| T2_ES5_FAST_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 3, lines 3, tables 2 | 26.0 | PASS |
| T2_GC60_BALANCED_Clean | 1087 | 0 | none | 14 ✓ | 574/574 | labels 1, lines 1 | 48.1 | PASS |
| T2_GC60_BALANCED_Debug | 1087 | 0 | none | 14 ✓ | 574/574 | labels 3, lines 22, tables 3 | 50.9 | PASS |
| T2_GC60_BALANCED_Detailed | 1087 | 0 | none | 14 ✓ | 574/574 | labels 3, lines 3, tables 2 | 49.7 | PASS |
| T2_GC60_FAST_Clean | 1087 | 0 | none | 14 ✓ | 574/574 | labels 1, lines 1 | 53.2 | PASS |
| T2_GC60_FAST_Debug | 1087 | 0 | none | 14 ✓ | 574/574 | labels 3, lines 22, tables 3 | 49.6 | PASS |
| T2_GC60_FAST_Detailed | 1087 | 0 | none | 14 ✓ | 574/574 | labels 3, lines 3, tables 2 | 50.3 | PASS |
| T2_NQ60_BALANCED_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 33.0 | PASS |
| T2_NQ60_BALANCED_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 19, tables 3 | 30.8 | PASS |
| T2_NQ60_BALANCED_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 5, tables 2 | 29.8 | PASS |
| T2_NQ60_FAST_Clean | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, boxes 1 | 32.9 | PASS |
| T2_NQ60_FAST_Debug | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 18, boxes 1, tables 3 | 39.8 | PASS |
| T2_NQ60_FAST_Detailed | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 5, lines 4, boxes 1, tables 2 | 39.0 | PASS |
| T2_NQ60_classic | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 6, boxes 4, tables 1 | 32.7 | PASS |
| T2_NQ60_style_Custom | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 33.9 | PASS |
| T2_NQ60_style_Scalping | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 36.0 | PASS |
| T2_NQ60_style_Swing | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 30.2 | PASS |

`rc_report.py`: "T2: PASS".

The G4 smoke runs (gate log) add three default-input runs, each with 0 runtime warnings and core non-na 100% after
warm-up:

| Run | Bars | ms/bar | Alert events | Core non-na |
|---|---|---|---|---|
| NQ 1h, whole file (2025-03-21 → 2026-04-15) | 6,271 | 27.19 | 4,635 | 5,758 / 5,758 |
| ES 5m | 8,000 | 22.24 | 3,829 | 7,487 / 7,487 |
| BTC 1h | 8,000 | 25.59 | 4,523 | 7,487 / 7,487 |

The ms/bar figures depend on the machine's load.

## T3 · Controls

Each run is `repaint_test.mjs --self-test --with-live`, and each must pass 12 / 12 controls. A failed control would void
T4-T7 on that dataset.

| Dataset | Run by | Result |
|---|---|---|
| NQ 1h | G5 | 12 / 12 OK |
| GC 1h | G5 | 12 / 12 OK |
| ES 5m | `rc_tests.sh T3` | 12 / 12 OK, RESULT PASS |
| BTC 1h | `rc_tests.sh T3` | 12 / 12 OK, RESULT PASS |

## T4 and T6 · No-repaint and reload dependence (prefix, default inputs)

Each run is `repaint_test.mjs --mode prefix --alerts` with the default inputs and the 6 default cuts over the last
500 bars. It compares all 14 plots at the display position (and at the computing bar for offset plots) and every
alert key and message.

| Dataset | Run by | Bars (full run) | Cuts | Result |
|---|---|---|---|---|
| NQ 1h | G5 | 6,271 | 5,771 / 5,861 / 5,938 / 6,028 / 6,104 / 6,195 | **IDENTICAL** at every cut (0 / n on all 14 plots); 0 differing alert keys, 0 differing messages |
| GC 1h | G5 | 1,087 | 587 / 677 / 754 / 844 / 920 / 1,011 | **IDENTICAL** at every cut; 0 / 0 alerts |
| ES 5m, first 8,000 bars | `rc_tests.sh T46` | 8,000 (ends 2026-03-02) | 7,500 / 7,590 / 7,667 / 7,757 / 7,833 / 7,924 | **IDENTICAL** at every cut; 0 / 0 alerts |
| BTC 1h, first 8,000 bars | `rc_tests.sh T46` | 8,000 (2012) | 7,500 / 7,590 / 7,667 / 7,757 / 7,833 / 7,924 | **IDENTICAL** at every cut; 0 / 0 alerts |

T6 reads the same runs, because they use the default inputs. There are 0 mismatches on every signal plot, against
DOL v2's 186-779 past bars of "DOL Price" (§4.4 b).

Caveats:
- A prefix test sees only dependencies that cross a cut. This is evidence at those cuts, not a proof for every bar pair.
- `repaint_test.mjs` has no `--bars` option. A first T46 attempt on the whole ES 5m and BTC 1h files (16,786 and
  130,206 bars) ran out of heap. `rc/perturb.py --first-only` therefore writes the first 8,000 rows unchanged, the
  same span as G4's `--bars 8000`.
- The first 8,000 BTC bars are from 2012, before the 15m file starts, so that run reads no lower-timeframe bars.

## T5 · Start-point parity (the milestone)

Command: `T5_JOBS=1 step_gate.sh 20`, milestone stage (`t5/t5_eval.py milestone`), on the whole NQ 1h (6,271 bars) and
ES 5m (16,786 bars) files, skips 250, 1,000 and 1,009. The runs use the hooked scratch copy (R-151).

**Controls first.** All nine planted controls fail, as they must, and each is exercised (its selection inputs differ from its unmodified twin's):

| Control | Pairs that detect it | Which |
|---|---|---|
| D1 | 4 | NQ 1h 1000, ES 5m 250, ES 5m 1000, ES 5m 1009 |
| D2 | 2 | NQ 1h 1009, ES 5m 1009 |
| PC-HD5 | 6 | NQ 1h 250, NQ 1h 1000, NQ 1h 1009, ES 5m 250, ES 5m 1000, ES 5m 1009 |
| PC-HD7 | 3 | NQ 1h 250, NQ 1h 1000, NQ 1h 1009 |
| PC-HD8 | 6 | NQ 1h 250, NQ 1h 1000, NQ 1h 1009, ES 5m 250, ES 5m 1000, ES 5m 1009 |
| PC-HOLD1 | 6 | NQ 1h 250, NQ 1h 1000, NQ 1h 1009, ES 5m 250, ES 5m 1000, ES 5m 1009 |
| PC-1 | 6 | NQ 1h 250, NQ 1h 1000, NQ 1h 1009, ES 5m 250, ES 5m 1000, ES 5m 1009 |
| PC-3 | 1 | ES 5m 250 |
| PC-5 | 2 | NQ 1h 1009, ES 5m 1009 |

**Unmodified copy.** Each cell gives differing bars / bars until the runs agree for good / share of
non-warm-up attributed disagreement among the compared bars (cap 2 %). Every differing bar has a named cause; unattributed bars are 0 everywhere, and the last
1,000 bars agree 100 %.

| Data | Skip | Target ▲ | Target ▼ | DOL side | Pair verdict |
|---|---|---|---|---|---|
| NQ 1h | 250 | 24 / 56 / 0.1831 % | 42 / 42 / 0.4827 % | 53 / 64 / 0.6658 % | PASS, M20 NOT RUN; R7 coverage NOT RUN on 5 plot bars |
| NQ 1h | 1,000 | 32 / 52 / 0.3614 % | 26 / 50 / 0.2472 % | 18 / 48 / 0.0951 % | PASS, M20 NOT RUN; R7 coverage NOT RUN on 15 plot bars |
| NQ 1h | 1,009 | 39 / 64 / 0.4953 % | 19 / 19 / 0.1143 % | 33 / 64 / 0.381 % | PASS, M20 NOT RUN; R7 coverage NOT RUN on 3 plot bars |
| ES 5m | 250 | 7 / 7 / 0.0 % | 38 / 194 / 0.1513 % | 33 / 196 / 0.121 % | PASS |
| ES 5m | 1,000 | 37 / 88 / 0.1522 % | 87 / 2303 / 0.4692 % | 71 / 2303 / 0.3677 % | PASS |
| ES 5m | 1,009 | 29 / 79 / 0.1015 % | 78 / 2294 / 0.4123 % | 64 / 2294 / 0.3235 % | PASS |

- **DEV-72 labels:** no pair passes only under the floored tolerance or only under the amended rule, so neither label
  appears.
- **M20 class (DEV-56):** NOT RUN on the three NQ 1h pairs, because the file is too short to fill the k = H rings. It
  binds and passes on the three ES 5m pairs. NOT RUN is never counted as a pass.
- **R7 coverage (R-112):** the session-derived bars listed in the NQ 1h verdicts are NOT RUN, because the later run's
  lower-timeframe bars start after its first bar.
- **K4 identity (`k4On`, `reachUp`, `reachDn`):** NOT RUN on every pair (R-95).
- **Dist ▲ / ▼ (seed law) and `vState` / Vol percentile (tail):** pass on all six pairs.
- **Draw Score (R-94 ring class, `behavioural/S20.sh` B7):** PC-DS1 to PC-DS6 each fail by their named clause, and the
  unmodified copy passes every pair.
- **Missing timeframe (DEV-62, B6):** the planted NQ 1h pair without `--lower` comes out NOT RUN "missing timeframe".
- **Same as S20a:** every target, side, seed-law and tail line equals the one S20a recorded with the hooks in the file.

## T7 · Live approximation (offline)

Each run is `repaint_test.mjs --mode live --alerts` with the fresh engine, which re-runs every tick from history with a
simulated clock. Labelled **approximated (offline)**: this is not TradingView's realtime engine or Bar Replay (Bar
Replay is on the checkpoint 3 checklist).

| Run | Live bars × ticks | Confirmed mismatches | Alerts on unconfirmed ticks | Plots that moved before the close | Result |
|---|---|---|---|---|---|
| NQ 1h, 3,000 bars, window 1,200, 3 synthetic ticks per bar | 24 × 4 updates (96 executions) | 0 on all 14 plots | 0 of 5 events | 0 of 72 ticks, every plot | PASS |
| ES 1h with real 5m sub-bars (`--ticks-from ES_5m@5`), window 1,200 | 6 × 13 updates (78 executions) | 0 on all 14 plots | 0 of 1 event | 0 of 72 ticks, every plot | PASS |

**Reading of "provisional churn".** `repaint_test.mjs` counts a provisional tick as churn when its value differs from
the bar's final value. This also counts a value that changes only at the close. Some plots show churn:
- NQ 1h: `Dist ▼ ATR` 72 / 72, `Draw Score ▼` 69 / 72, `Vol percentile` 69 / 72, and others.
- ES 1h: `Dist ▼ ATR` 72 / 72, `Vol percentile` 72 / 72, and others.

Every plot also shows **"moved intrabar 0 / 72"**: no provisional value differs from the previous bar's confirmed
value. So these plots hold the last confirmed value while the bar forms and change only when it closes. They behave as
confirmed-only values, and none of them moves intrabar. OFFLINE_TOOLCHAIN's wording ("churn > 0 only on plots labelled
provisional") predates this split of the counter, which is why it is stated here. Under the strict reading (churn
counted only before the close) the count is 0 on every plot.

## T8 · Reference parity per module (cited)

T8 is the step gates' parity against the Python references in `apex/validation/python`, one module at a time, on at
least two datasets. It was run and recorded at each build step and is not re-run on the release candidate.

| Step | Reference | Result |
|---|---|---|
| S3 | `ref_s3_atr` | PASS |
| S4 | `ref_s4_htf_levels` | exact |
| S5 | `ref_s5_structure` | exact |
| S6 | `ref_s6_sessions` | PASS |
| S9 | `ref_s9_vol` | ≤ 1e-9 |
| S10 | `ref_s10_prior` | C1 / C2, 0 mismatches |
| S11 | `ref_s11_cone` | MATCH |
| S12 | `ref_s12_calib` | MATCH |

The release candidate's shipped outputs equal S20a's on every bar of the whole NQ 1h and ES 5m files. This is
B9 (below). S20b changed no engine logic (it removed
test hooks and definitions that nothing read), so the per-step parity results carry over.

**"Nine-digit comparison" (ARCH §20.2 R-72; VALIDATION_PLAN DEV-51 class (c)).** These are parity residuals that
SUT-R's raw re-run explains as a nine-digit rounding tie. None were found: S10 B6's raw / tv9 split was 0, and S11's
log reads "class (c) residuals: none". No residual of this class arose at S16-S20.

## T9 · Data perturbation

Command: `rc_tests.sh T9`. The perturbed files come from `rc/perturb.py`, built from the first 3,000 rows of NQ 1h.

Runs:
- **volnan:** every volume cell empty, read as NaN.
- **del:** every 37th row deleted from row 500 on.
- **roll:** +150 points spliced from row 1,500.
- **dst_spring_ES5:** ES 5m bars 6,000-10,500, across the March DST change.
- **dst_autumn_ES60:** ES 1h bars 1,200-5,400, across the November change.
- **ES1m:** a 1m chart.
- **ES1D:** a 1D chart, the whole file (277 bars).
- **bars300:** NQ 1h `--bars 300`.

| run | bars | warnings | unknown / missing | titles | core non-na after warm-up | drawings at end | ms/bar | result |
|---|---|---|---|---|---|---|---|---|
| T9_ES1D | 277 | 0 | none | 14 ✓ | n/a (277 bars ≤ warm-up 513) | labels 1, boxes 1 | 36.6 | PASS · core coverage NOT RUN |
| T9_ES1m | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 19.6 | PASS |
| T9_bars300 | 300 | 0 | none | 14 ✓ | n/a (300 bars ≤ warm-up 513) | labels 1, lines 1 | 27.8 | PASS · core coverage NOT RUN |
| T9_del | 2933 | 0 | none | 14 ✓ | 2420/2420 | labels 1, lines 1 | 28.2 | PASS |
| T9_dst_autumn_ES60 | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 28.1 | PASS |
| T9_dst_spring_ES5 | 4500 | 0 | none | 14 ✓ | 3987/3987 | labels 1, lines 1 | 22.6 | PASS |
| T9_roll | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 26.9 | PASS |
| T9_volnan | 3000 | 0 | none | 14 ✓ | 2487/2487 | labels 1, lines 1 | 28.8 | PASS · label "◐ volume unavailable [L1]": yes |

`rc_report.py`: "T9: PASS".

Notes:
- The volume-NaN run shows the declared confidence reduction, the label line "◐ volume unavailable [L1]".
- Tick-size presets (§7.1's list) were not run as a separate perturbation, because the S20 card's T9 list does not
  name them. T2 runs four symbols with different minimum ticks.
- No NaN or infinite value appears in the 14 plots of any run (`rc_report.py` counts infinities; na is Pine's own
  "no value").

## T10 · Objects and cost proxy

**Objects after every bar** (`rc_tests.sh T10`: `rc/t10_pools.pine` appended, `label.all.size()` and its siblings plotted on each
bar; "allon" is Display Debug with every drawing toggle on; NQ 1h whole, ES 5m first 8,000 bars):

| run | bars | largest number alive after any bar | budget | result |
|---|---|---|---|---|
| T10_NQ60_default | 6271 | labels 1, lines 0, boxes 1, polylines 0, tables 0 | labels 400, lines 400, boxes 400, polylines 8, tables 4 | PASS |
| T10_NQ60_allon | 6271 | labels 49, lines 35, boxes 29, polylines 2, tables 4 | labels 400, lines 400, boxes 400, polylines 8, tables 4 | PASS |
| T10_ES5_default | 8000 | labels 1, lines 1, boxes 0, polylines 0, tables 0 | labels 400, lines 400, boxes 400, polylines 8, tables 4 | PASS |
| T10_ES5_allon | 8000 | labels 52, lines 38, boxes 24, polylines 2, tables 4 | labels 400, lines 400, boxes 400, polylines 8, tables 4 | PASS |

**Cost proxy.** Command: `rc_report.py --b9` on B9's four runs (`behavioural/S20.sh`), made with `run_pinets.mjs --drawings` on the whole files.
S20a's runs are cached from 2026-12-20; the closeout pass can delete `idA_*` to repeat the pair back to back. The previous commit is the S20a file (`ed596a7`, sha256 `a018b714…`).

| Dataset | Bars | S20a ms/bar (2026-12-20) | First S20b build `6cf2af8f…`, back to back with S20a | This file (2026-12-22), not back to back | Drawings at the end, S20a / this file | Result |
|---|---|---|---|---|---|---|
| NQ 1h (whole file) | 6,271 | 22.98 | 23.58, ratio 1.03 | 24.75, ratio 1.08 | labels 1, boxes 1 / labels 1, boxes 1 | ratio <= 2 |
| ES 5m (whole file) | 16,786 | 24.76 | 26.49, ratio 1.07 | 21.98, ratio 0.89 | labels 1, boxes 1 / labels 1, boxes 1 | ratio <= 2 |

`rc_report.py`: "T10: PASS". The drawings at the end are within the ARCH §16.3 budget in every run listed in this file
(T2 and T9 tables above).

Caveats:
- PineTS ms/bar is a regression proxy for "no large cost added since the previous commit". It is not a TradingView
  figure. The Profiler run is on checkpoint 3's checklist.
- The per-bar counts are PineTS's; TradingView's own garbage collection (`max_*_count`) is not exercised, because the pools stay far below the caps.

## S17's synthetic gate table (BUILD_PLAN S20, rulings 2026-12-18)

This table repeats S17b's gate (`tools/dol_hold_eval.py` on the synthetic walks of `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py`; STEP_LOG S17b and its review,
B10). It compares the S16 file with the release candidate's DOL hold, which S20b left unchanged.

| Measure | S16 file | Release candidate |
|---|---|---|
| shown-target changes | 23.958 | 14.737 |
| reach | 0.745 | 0.699 |
| rival / candidate share | 0.031 | 0.094 |
| abandoned, then reached | 0.312 | 0.175 |
| ping-pong | 0.172 | 0.035 |
| zone short | 0.240 | 0.000 |

S17b's gates passed. **No rate was computed on any D1-D10 file**, here or at S17b. These are synthetic-generator values
only, not evidence about real markets.

## Size report (BUILD_PLAN S20; ARCH §16.5 R-116)

Command: `python -I rc/size_report.py`. It is a static estimate. TradingView's own variable count and its compiled-token
count are read only at checkpoint 3.

| File | Lines | Code lines | Functions / methods / types | var / varip (global) | Global-scope declarations | Largest local scope |
|---|---|---|---|---|---|---|
| S11 baseline (R-116) | 6,184 | 4,440 | 148 / 44 / 28 | 110 (96) | 871 | 47 |
| S16 (compiled "No errors" at checkpoint 2) | 6,987 | 5,046 | 170 / 44 / 29 | 114 (100) | 984 | 72 |
| **Release candidate** | **7,546** | **5,482** | 182 / 42 / 30 | 131 (115) | **998** | 80 (`if barstate.isconfirmed and dataOK`, L5499) |
| **Closeout build** (gate pending) | **7,542** | **5,463** | 188 / 42 / 30 | 129 (115) | **943** | 80 (`if barstate.isconfirmed and dataOK`, L5503) |

The release candidate has:
- 8 `request.*` calls;
- 14 `plot()` and 8 `alertcondition()` calls (22 of 64);
- 0 transient parity plots.

The T5 probe is PineTS-only and is not counted (DEV-57). The Phase 6 probe `apex/validation/stress/probes/apex_probe.pine`
does not exist yet (Phase 6 G12).

**Risk.** Pine allows 1,000 variables per scope, the global scope is compiled inside a function, and the compiler adds
hidden variables. The static estimate for the global scope was 998 (417 of them constants) on `1dc279c5…` and is 943 (412) on the closeout build, against 984 (419) for the S16 file that compiled. Whether the compiler counts constants, and how many it adds or drops, is not documented. The
estimate cannot be checked offline. The compile at checkpoint 3 is the test, and the error to watch for is named there.

## Release blockers and release wording

- **R-110's three disclosures:** `behavioural/S20.sh` B1 scans the release candidate's string literals. On the release candidate every check passes: the "formed <date>" text on the 3 alert lines that name a level (S16), the first-bar sentence in the target tooltip (S17) and the Detailed history-start sentence (S18).
- **DEV-61 release-wording check:** B1 scans the header comment block for a K4 "%" figure and for "calibrated
  probabilit". On the release candidate's 70 header lines it finds neither. The USER_GUIDE and the release notes do not exist yet (Phase 7 repeats the scan).
- **R-106:** no BUY/SELL text. The header states "No BUY/SELL signals", and every alert message says "not a trade
  signal".

## Not run here, and open items

- **TradingView:** compile, Bar Replay, live alerts, the Profiler, the IL-token count and the per-scope variable count
  are on checkpoint 3's checklist (`COMPILE_FEEDBACK.md`).
- **K4 identity:** NOT RUN on every SUT-P dataset (DEV-48, DEV-54, ARCH §20.2 R-95). It is reported and never counted
  as passed.
- **The shown target in P6-S1:** NOT RUN "SUT-R hold pending" until SUT-R implements R-142 / R-144 / R-146 (BUILD_PLAN
  S20, rulings 2026-12-18).
- **Open architect questions (STEP_LOG S20b notes):**
  - R-82's crypto M-row;
  - the S17 probe-only fields `h sU` / `h sD` / `h nU` / `h nD`, which are not in `contracts/apex.json` because they
    belong to the S17 probe;
  - the Advanced age-cap input, which does not exist (S20a deviation 7).
