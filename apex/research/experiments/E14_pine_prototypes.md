# E14_pine_prototypes · Six isolated Pine v6 prototypes for Phase 5 (R9)

- **Role:** R9 senior Pine v6 engineer. **Key:** `E14_pine_prototypes`.
- **Spec:** §14.3 (forecast uncertainty), §15 (probability and calibration), §17-18 (clean chart, alerts), §19 / §19.1 (Pine engineering, repainting), §20.1 (required tests), §21 (red team), §25 (final directive).
- **Prototypes:** `apex/research/prototypes/P1…P6_*.pine`, summarised in `apex/research/prototypes/README.md`.
- **Code:** `apex/validation/python/experiments/E14_pine_prototypes/` (outputs in `out/`, git-ignored):
  - `PREREG.md`, the pre-registration, with Addenda A and B;
  - `e14lib.mjs`, the PineTS helpers: historical run, fresh-engine tick replay, `liveCheck`;
  - `p1_test.mjs`, `p4_test.mjs`, `p5_test.mjs`, `p6_test.mjs`;
  - `e14ref.py`, the independent Python references for P2-P5;
  - `e14_stats.py`, the reported statistics for P2 and P3;
  - `parity_controls.py`;
  - `controls/*.pine` and `static_controls.sh`, the static-layer negative controls (session 3);
  - `rerun_prefix.sh` and `compare_rerun.py`: the first re-runs every prefix test, the leak control and the harness self-test with the current harness; the second compares the results with the originals per cut and per signal (session 3).
- **Tools:**
  - `apex/validation/pine/validate.cjs` (pinescript-v6-validator 0.4.3 + APEX lints);
  - `$SP/tools/pine_parse.sh` (pynescript);
  - `apex/validation/pine/run_pinets.mjs` and `repaint_test.mjs` (PineTS 0.13.1, Node 22).
- **Data:** CME NQ 1h, `study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv`. UTC, 6,271 bars, 2025-03-21 → 2026-04-15, SHA-256 `324da92b…`.
  - P6 also uses ES 1h (reference symbol and chart), GC 1h, and BTC 1h (the last 6,000 bars of `classic_tools/btc_1h.csv`).

**Headline.** All six prototypes pass the static layer, run in PineTS on real NQ 1h data, and pass the prefix no-repaint test on every plot, at 3 cuts.

| Check | Result |
|---|---|
| Static layer | validator 0 errors / 0 warnings; parser every chunk OK |
| Prefix no-repaint test | every plot, 3 cuts; P5 also compares alert events |
| Python parity (P2-P5) | 0 mismatches over 6,271 bars on every compared series |
| Live tick-replay approximation (P1, P4, P5, P6) | 0 confirmed-value mismatches, 0 intrabar churn in confirmed state, 0 alerts on unconfirmed ticks, 0 duplicate alerts |
| Reproduction on the current harness (session 3) | validator, prefix suite, self-test, leak control and the P6 test re-run: every verdict and count identical |

Every test layer was shown to be able to fail (Part B.2).

**The substantive findings are constraints, not passes:**
1. **The naive Wilson gate is not honest.** Probes issued on consecutive bars overlap, so the naive Wilson half-width on the raw probe count opens the "probability" gate on **73.8%** of bars. With n_eff = n/H it opens on **2.1%** (P3).
2. **`alertcondition()` is protected only by the script's own confirmed-bar gate.** PineTS fires it on unconfirmed ticks: the ungated control produced 10 intrabar events and 3 duplicated bars (P5).
3. **`timeframe.change()` and `request.security()` can disagree on intraday HTF bar boundaries.** At 240, 1,693 of 1,699 consistency checks failed. Detecting the new period from the request's own `time[1]` gives 0 of 1,634 (P6).
4. **Two documented future/close-time features cannot be tested offline.** PineTS returns na for `time(…, bars_back < 0)` and the HTF *open* for `time_close(htf)` (P1, P6).
5. **The static layer is weak.** The validator passed an undeclared identifier and a type error.

**The TradingView compile, Bar Replay and realtime alert delivery are NOT RUN** (no TradingView access).

---

## Part A · Pre-registration and resume history

- `PREREG.md` defines P1-P6, the pass rules and the reported statistics. It was written before any prototype was coded or run.
- **Hash history** (`out/prereg_sha256.txt`):

| SHA-256 (start) | Time (UTC) | Content | Written before |
|---|---|---|---|
| `a3d08e25…` | 2026-11-29 08:07 | original | any run |
| `d4b5e5d2…` | 2026-11-29 08:12 | + Addendum A | after the P1 run, before the P2-P6 runs |
| `2f4b6532…` | 2026-11-30 09:48 | + Addendum B | after the P1 test and the P2/P3 parity runs, before any P4/P5/P6 code was run |

- **Addendum A:**
  - the percentrank warm-up guard (`bar_index ≥ 513`), because PineTS ranks na window entries as "not ≤";
  - PineTS's 10-decimal rounding, which turns the P2 builtin check into |diff| ≤ 1e-9.
- **Addendum B** fills gaps the main text left open. It changes no P1-P3 definition. It covers:
  - P4/P5/P6 plot names;
  - the P5 warm-up rule (r = 0 while s is na);
  - the P6 status semantics (2 = developing bar final, else 0; "conf ok" separately);
  - `ignore_invalid_symbol` as an input;
  - the throwing-provider definition;
  - the live windows;
  - the prefix cuts;
  - re-running the static checks.

**Resume history.** The first session was stopped by a usage limit. It had produced the following, and nothing for P4-P6, the report or the README:
- P1-P3 `.pine`;
- `e14lib.mjs`, `p1_test.mjs`, `e14ref.py` (P2/P3 only);
- `out/p1_test.json`;
- the P2/P3 PineTS runs and parity files.

Session 2 (2026-11-30, about 09:45-10:20 UTC) did the following:
- **Re-verified the existing work:**
  - the script hashes of P1-P3 are unchanged since their runs (`e1f6e316…`, `7de9a8b4…`, `c2c352f0…`);
  - re-ran the validator and the parser;
  - re-ran `p1_test.mjs`, with the same result as session 1;
  - re-ran P2 parity (default and U0) and ran the P2/P3 prefix tests that were missing.
- **Built the rest:** P4-P6, their references and drivers, the live tests, the controls, this report and the README.

**Session 3 (2026-11-30, 14:40-15:10 UTC; resumed after another usage limit).** Session 2 had stopped with these items unfinished:
- the P6 parse (its output file was empty);
- the Part C.7 parser table (a placeholder) and the "see report" parser cells in the README;
- the files `out/static/validate_all.*` and `out/static/static_controls.txt`, which the report cited but which did not exist.

Session 3 did the following. Nothing it found required a change to any prototype, so the six script hashes are unchanged.
1. **Re-checked inputs.**
   - The six script hashes equal `out/static/script_sha256.txt`.
   - `PREREG.md` equals its last recorded hash (`2f4b6532…`).
   - Every parse output is newer than its script.
2. **Recomputed the headline numbers from the raw PineTS run files,** independently of `e14_stats.py`. All match the tables in Part C:
   - P2 inside/total and both Wilson intervals at each horizon;
   - P3 gate-open bars (4,628 of 6,271, first at bar 756), pending max 40, and the 7 bucket n/K;
   - P4 187 switches on 5,758 valid bars;
   - P5 transitions and raw flips in both modes, and 20 labels alive.
3. **Completed the static layer.**
   - The P6 parse: 53/53 OK.
   - `validate_all.*`, regenerated with the current `validate.cjs`, which now includes APX7.
   - The static controls, made reproducible (`controls/`, `static_controls.sh`; Part B.2).
4. **Re-ran the dynamic tests on the current harness.** The harness had changed since the session-2 runs, and it was edited again during session 3: `validate.cjs` and `run_pinets.mjs` at 14:52-14:53 UTC, uncommitted.
   - **Prefix suite** (`rerun_prefix.sh`, harness `repaint_test.mjs` `bda841eb…`, `run_pinets.mjs` `270e42f4…`), compared by `compare_rerun.py`:
     - every prototype prefix test, the leak control and the harness self-test agree with the session-2 results on every cut and every originally compared signal (`out/rerun_prefix/compare.txt`: ALL IDENTICAL);
     - the current self-test has one extra control ("prefix flags a value back-dated with offset = -5"), and it is OK;
     - the leak control now compares all 20 plots: the 17 it had not compared before show 0 mismatches.
   - **P6 test** (`p6_test.mjs`): re-run because its BTC (24×7) run uses the grid aggregation that the `run_pinets.mjs` change touched. Excluding timings, 0 differences from session 2 (`out/p6_test_session2.json` vs `out/p6_test.json`).
   - **Not re-run:** the P1, P4 and P5 drivers request no HTF data, so the aggregation change cannot affect them.
5. **Added the TradingView compile-risk desk review** (Part E.4) and the P1 point-constructor note (Part C, P1).

## Part B · Method

### B.1 Test layers (the same for every prototype)

1. **Validator** (`validate.cjs`): pinescript-v6-validator 0.4.3 plus the APEX lints. PREREG names APX1-APX5. The current harness also has APX6 (negative plot offsets) and APX7 (`lookahead_off` on another timeframe; added during session 3, uncommitted), and session 3 re-ran the validator with both. Pass = 0 errors, 0 APX1/APX3, 0 APX2 warnings. Full output: `out/static/validate_all.txt` and `.json`.
2. **Parser** (`pine_parse.sh`): pynescript parses every top-level chunk. Pass = every chunk "parsed OK". Output: `out/static/parse_<P>.txt`.
3. **PineTS run** on NQ 1h (all 6,271 bars).
4. **Python parity** (P2-P5). An independent reference, written from PREREG, is compared bar by bar on every debug series:
   - integers and booleans must match exactly;
   - floats must match to a relative error ≤ 1e-9;
   - na must coincide with na.
   For P4 the reference imports E4's own `classify()`.
5. **Prefix repaint test** (`repaint_test.mjs --mode prefix --cuts -500,-250,-13`): every plot, and alert events for P5. Each prefix run sees partial HTF bars, exactly as a live chart would. PASS = identical.
6. **Live approximation** (P1, P4, P5, P6) with `liveCheck` / `liveFresh` in `e14lib.mjs`.
   - Each replayed bar runs as 4 synthetic intrabar ticks along the path O → near extreme → far extreme → C, plus a close update, with a simulated clock. Each tick is a fresh PineTS run, so `barstate.isconfirmed` is false until the close.
   - *(R10 precision note.)* The 4 ticks are interpolated points on that path, at 3/4 of O → near extreme, half-way between the extremes, 1/4 of far extreme → C, and C (`e14lib.mjs`, `liveFresh`). So no unconfirmed tick reaches the bar's true high or low; only the close update carries the full range. A behaviour triggered only by a bar's extreme (a P3 touch, a P6 developing high) is first seen at the close update. No verdict depends on this.
   - Each plot is classed as one of:
     - **carry**: updated at the close only, so every unconfirmed tick must show the previous bar's final value;
     - **stable**: known at the open, so it must be constant within the bar;
     - **provisional**: churn is counted, not failed.
   - Every plot's value at the close must equal a historical run on the same rows.
   - This is an approximation of TradingView's realtime engine, not a reproduction of it.

### B.2 Controls (each layer must be able to fail)

| Control | Expected | Observed | File |
|---|---|---|---|
| Harness self-test on NQ 1h: leaky `lookahead_on` without offset, `lookahead_off`, `last_bar_index` window, cumulative state | flagged | all 4 flagged; `[1]`+`lookahead_on` and a late-confirmed pivot pass | `out/prefix/selftest_nq60.txt` |
| P6 copy whose tuple has no `[1]` | prefix FAIL | **FAIL** at all 3 cuts (1, 20 and 11 bars differ); APX3 error from the lint | `out/prefix/control_P6_leak.txt`, `out/static/static_controls.txt` |
| Parity with a wrong parameter: P2 c = 30, P3 m = 40, P4 dwell = 9, P5 FAST reference vs BALANCED run | mismatches | 40,886 / 5,449 / 5,186 / 18,560 mismatches | `out/parity_controls.json` |
| P5 with the confirmed-bar gate removed (FAST), live replay | churn / intrabar alerts | state churn 37. `alertcondition`: 10 events on unconfirmed ticks, 3 bars duplicated. `alert()`: 0 (PineTS gates `freq_once_per_bar_close` itself) | `out/p5_test.json` |
| P6 control, `ignore_invalid_symbol = false` + throwing provider | halt | **halted** ("symbol not found: ES1!") | `out/p6_test.json` |
| Validator on a file calling an unknown builtin (`ta.foo`) and `ta.sma` without its length | errors | **2 errors** (undefined function; missing required parameter) | `out/static/static_controls.txt` |
| Parser on a file with an unclosed parenthesis | FAIL | **FAIL** on that chunk (the validator: 0 errors, missed) | same |
| Validator on a copy with an undeclared identifier (`bar_indexx`) | error | **0 errors, missed.** PineTS: transpile error | same |
| Validator on a copy with `int raw = "x" + na(p)` (type error) | error | **0 errors, missed.** PineTS ran it without error | same |

**What the static layer can and cannot catch:**
- The validator catches built-in signature errors: unknown functions and missing required arguments.
- The APX3 lint catches the lookahead leak.
- The parser catches syntax errors.
- None of the three catches undeclared user identifiers or type errors.

A "0 errors" result therefore does not mean the file compiles on TradingView.

**Reproducibility of the static controls (session 3).**
- Session 2 ran the static controls, but `out/static/static_controls.txt` and `validate_all.*` were never written before the usage limit stopped it.
- Session 3 copied the five control files from the scratchpad into `controls/`.
  - `ctl_leak` (from P6), `ctl_undefined` and `ctl_type` (from P4) are each a prototype with one deliberate one-line defect, confirmed by `diff`.
  - `ctl_fn` and `ctl_syntax` are minimal standalone files.
- `static_controls.sh` now regenerates `out/static/static_controls.txt` from them. The verdicts are the same as the table above:
  - validator: 2 errors on `ctl_fn`; APX3 error on `ctl_leak`; 0 errors on `ctl_syntax`, `ctl_undefined` and `ctl_type`;
  - parser: FAIL on `ctl_syntax` (chunk at line 3); 31/31 OK on `ctl_undefined` and `ctl_type`;
  - PineTS: transpile error on `ctl_undefined` ("Undeclared identifier", exit 1); `ctl_type` runs (exit 0, 10 plots, 1,000 bars, no error).
- `validate_all.txt` / `.json` were regenerated with the harness's current `validate.cjs` (SHA-256 `f9a0d324…`). That version adds an APX7 lint (`lookahead_off` on another timeframe) after the session-2 runs. All six prototypes still give 0 errors and 0 warnings; P5 keeps its 2 APX4 info notes.

---

## Part C · Results per prototype

Script hashes of the final files are in `out/static/script_sha256.txt`. The NQ 1h run times below are PineTS times on a shared 4-CPU machine. They show relative cost only; they are not TradingView performance.

### P1 · Forward path (`P1_forward_path.pine`, 107 lines)

**Design.**
- ONE `polyline.new` of H+1 `chart.point`s (H 20-120, default 60), starting at (last confirmed bar, close).
  - Dotted by default; also Dashed or Solid.
  - Green (#00E676) when the demo bias is bullish, red (#FF5252) when bearish, gray when neutral.
- The path is either the "Target scenario" (an exponential approach to a demo level) or "Zero drift".
- The optional band is ONE closed, filled polyline of 2(H+1) points.
- Drawing happens only when `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` is true, and only if the signature has changed: (anchor bar, bias, H, mode, target in ticks, band, xloc). The old polyline and label are deleted first.
- `max_polylines_count = 4`, `max_labels_count = 2`.
- x-coordinates: `bar_index + k` (default), or `time(timeframe.period, bars_back = -k)` with `xloc.bar_time`.
- **Point constructor.** Each point is built with `chart.point.new(time, index, price)`, which fills both x fields.
  - `chart.point.from_index(index, price)` sets only the index, and `chart.point.from_time(time, price)` sets only the time (`reference/chart.md:121-167`).
  - `polyline.new(..., xloc)` reads only the field that `xloc` names (`reference/polyline.md:44`).
  - Filling both fields lets the xloc input switch without changing how points are built. With `xloc.bar_index` the result is identical to `from_index`.

**Results.**

| Item | Result |
|---|---|
| Validator | 0 errors, 0 warnings, 0 info (lints 0) |
| Parser | 34/34 chunks OK |
| PineTS, 6 configurations (default; H20; H120; band; zero-drift dashed; `bar_time`) | All run, 1-2 s each. At the end: exactly 1 polyline (2 with the band), 1 label, build counter 1 |
| Point geometry | H+1 points; point k has `bar_index` = anchor + k; the farthest is 60 (120) bars ahead, ≤ 500; prices equal the formula recomputed from the run's own series (max rel. error 2.0e-15); the mid and end points equal the plotted "P1 path mid/end" |
| Prefix (drawing level, cuts 5,771 / 6,021 / 6,258) | PASS. Each prefix run's polyline equals the path recomputed from the full run at bar n−1 (rel. error ≤ 2.03e-15). 0 plot mismatches (the "P1 builds" last-bar counter is excluded by design) |
| Live approximation (6 bars × 5 executions) | PASS. On unconfirmed ticks the path stays anchored at bar−1 and is identical to the previous bar's final path; it moves to the bar at its close. 1 polyline per execution |
| `xloc.bar_time` (informational, PREREG P1 e) | **Not testable in PineTS.** `time(tf, bars_back = -k)` returns na, so 60 of 61 points have no time. TradingView documents −1…−500 as supported (`reference/time.md:298`) |

`p1_test.mjs` was re-run in session 2 with the identical verdict (`out/p1_test.json`; session 1's copy is `out/p1_test_session1.json`).

### P2 · Rolling out-of-sample residual quantiles (`P2_residual_quantiles.pine`, 168 lines)

**Design.** For each horizon h ∈ {10, 30, 60}, the forecast made at bar s is zero drift.
- The realised error is z = (C_t − C_{t−h}) / ATR14_{t−h}. It is recorded on the confirmed bar t = s + h.
- No pending queue is needed: Pine's history (`close[h]`, `atr14[h]`, `g[h]`) holds the forecast exactly.
- z goes into a ring of capacity W = 33·h for the **origin's** volatility tercile (U3), or into one pooled ring (U0).
- Each ring has an ascending sorted mirror: binary-search insert and evict, then O(1) Hazen quantiles q10/q50/q90.
- The coverage self-check scores each realised z against the q10/q90 that was plotted at its origin bar, so it is out of sample by construction.
- Gate: 0 if n/h < 10, 1 if 10-25, 2 if ≥ 25.

**Results.**

| Item | Result |
|---|---|
| Validator / parser | 0 / 0; 49/49 chunks OK |
| PineTS | Runs: about 9 s on 6,271 bars with the verification off, about 17 s with the builtin check on (PineTS) |
| Python parity, U3 default | PASS: 22 series × 6,271 bars, 0 mismatches (`out/p2_parity_default.json`; session 1's verify run, `out/p2_parity.json`, also PASS) |
| Python parity, U0 pooled | PASS: 22 series, 0 mismatches (`out/p2_parity_u0.json`) |
| Builtin `array.percentile_linear_interpolation` on the ring vs the explicit sorted-mirror formula | max \|diff\| = **1e-10** over 5,748 / 5,722 / 5,676 bars (h1/h2/h3). This is PineTS's 10-decimal rounding; the Addendum A rule (≤ 1e-9) holds, exact 0 does not |
| Prefix | IDENTICAL on all 25 plots at 3 cuts |
| Memory | ≤ 2 · 3 terciles · 33 · (10 + 30 + 60) = 19,800 floats in 18 arrays |

**Reported: out-of-sample coverage of the nominal 80% band [q10, q90]** (`out/p2_stats.json`). It is scored only where the gate at the origin bar was ≥ 1.

| h | Scored n | Coverage | Wilson 95% (naive n) | n_eff = n/h | Wilson 95% (n_eff) | Gate 1 / Gate 2 coverage |
|---|---|---|---|---|---|---|
| 10 | 5,425 | **0.773** | [0.761, 0.784] | 542 | [0.736, 0.806] | 0.711 (n 450) / 0.778 (n 4,975) |
| 30 | 4,770 | **0.759** | [0.747, 0.771] | 159 | [0.687, 0.819] | 0.780 (1,335) / 0.751 (3,435) |
| 60 | 3,750 | **0.735** | [0.721, 0.749] | 62 | [0.615, 0.829] | 0.749 (2,688) / 0.702 (1,062) |

- E1 expected 0.75-0.80. h = 10 and h = 30 fall inside that range; h = 60 is slightly below it.
- The naive CIs exclude 0.80 at every horizon, so the band is somewhat too narrow.
- With n_eff, all three intervals include 0.80; h = 10's only just (upper end 0.806). *(R10 correction: an earlier version said h = 10's interval excluded 0.80.)*
- On this one dataset the evidence cannot separate "slightly too narrow" from sampling noise.

### P3 · Online calibration, Beta-Binomial per distance bucket (`P3_online_calibration.pine`, 168 lines)

**Design.**
- **Demo levels:** the prior 50-bar high U and low D.
- **Probes:** on each confirmed bar, a side issues a probe if 0.3 ≤ d < 6 ATR. There are 7 buckets, with edges 0.3 / 0.75 / 1.25 / 1.75 / 2.5 / 3.5 / 5 / 6.
- **Resolution:** a probe resolves at its first touch (success), or at bar issue + H, with H = 20 (failure).
- **Updates:** counts change only at resolution and only on confirmed bars. The pending queue is bounded at 2(H+1), and the "seen" map holds at most H+1 keys.
- **Estimate:** p̂ = clamp(p0(d) + (K_b − E_b)/(m + n_b)), with m = 50 and p0 = 2Φ(−d/(0.625√H)). This is the Beta-Binomial posterior mean with prior Beta(m·p0, m(1−p0)).
- **Label rule:** "P(touch ≤ H bars) ≈ x% [Wilson ±, n]" only if n_b ≥ 150, the Wilson half-width ≤ 0.10, and there are ≥ 500 distinct issue bars. Otherwise "Draw Score NN (uncalibrated …)".

**Results.**

| Item | Result |
|---|---|
| Validator / parser | 0 errors, 0 warnings; parser 75/75 chunks OK |
| PineTS | Runs (about 5.6 s) |
| Python parity | PASS: 30 series × 6,271 bars (n, K, E for 7 buckets; target bucket, d, p0, p̂, Wilson hw; gate; distinct issue bars; pending; pending max), 0 mismatches. Checked on session 1's run (`out/p3_parity.json`) and on a fresh run in session 2 (`out/p3_parity_session2.json`) |
| Queue bound | pending max **40** ≤ 2(H+1) = 42 |
| Prefix | IDENTICAL on all 30 plots at 3 cuts |

**Reported: per-bucket touch rate vs prior** (`out/p3_stats.json`; final cumulative counts; demo levels only).

| Bucket (ATR) | n | Touched | Rate | Wilson 95% (n) | Wilson 95% (n_eff = n/20) | Mean prior of resolved probes | Prior at midpoint |
|---|---|---|---|---|---|---|---|
| 0.30-0.75 | 728 | 631 | 0.867 | [0.840, 0.890] | [0.721, 0.942] | 0.852 | 0.851 |
| 0.75-1.25 | 859 | 666 | 0.775 | [0.746, 0.802] | [0.631, 0.874] | 0.722 | 0.721 |
| 1.25-1.75 | 864 | 547 | 0.633 | [0.600, 0.665] | [0.484, 0.760] | 0.592 | 0.592 |
| 1.75-2.50 | 1,308 | 647 | 0.495 | [0.468, 0.522] | [0.377, 0.613] | 0.450 | 0.447 |
| 2.50-3.50 | 1,519 | 590 | 0.388 | [0.364, 0.413] | [0.287, 0.501] | 0.288 | 0.283 |
| 3.50-5.00 | 1,951 | 495 | 0.254 | [0.235, 0.273] | [0.178, 0.348] | 0.136 | 0.128 |
| 5.00-6.00 | 914 | 136 | 0.149 | [0.127, 0.173] | [0.073, 0.279] | 0.051 | 0.049 |

**The gate.** With the pre-registered naive Wilson rule, the gate is open on **4,628 of 6,271 bars (73.8%)**, first at bar 756. With the same rule but the half-width computed on n_eff = n/H, it is open on **130 bars (2.1%)**.

- Probes issued on consecutive bars point at the same level and resolve together, so they are far from independent.
- n/H is a rough correction (not shown to be conservative; Part G), but even it shows that the naive gate overstates certainty by a factor of about 4.5 in half-width.
- The prior is close in the near buckets. It underestimates the far buckets by about 1.9× and 2.9× (0.254 vs 0.136; 0.149 vs 0.051), and the gap is larger than the n_eff CIs. *(R10: "2-3×" corrected to the computed ratios.)*
- The P3 shift term (K − E)/(m + n) corrects this as n grows, which is the E4 design. This is an in-sample description of demo levels on one dataset, not a validated probability.

### P4 · Hysteresis regime state machine (`P4_regime_hysteresis.pine`, 90 lines)

**Design.**
- p = `ta.percentrank(ATR14, 500)`, valid from bar 513 (Addendum A).
- The state machine is a step-for-step copy of E4 `classify()`, with Hys-B thresholds:
  - enter COMPRESSED at p ≤ 15, leave at p > 35;
  - enter EXPANDED at p ≥ 85, leave at p < 65;
  - minimum dwell 10 bars.
- `var` state and counter are updated only on `barstate.isconfirmed`.
- A raw 20/80 state is plotted for comparison.
- Background colour by state; thresholds drawn with `hline`.

**Results.**

| Item | Result |
|---|---|
| Validator / parser | 0 errors, 0 warnings; parser 31/31 chunks OK |
| PineTS | Runs (about 2.3 s) |
| Python parity vs E4's own `classify()` | PASS: P4 pr, state, raw, dwell, switches; 0 mismatches over 6,271 bars (`out/p4_parity.json`) |
| Prefix | IDENTICAL, 10 plots × 3 cuts |
| Live approximation | PASS in both windows (30 executions each; window = the full history, so the reference is the full run). Window 1: the last 6 bars. Window 2: ends 3 bars after the switch at bar 6,212 (NORMAL → COMPRESSED replayed). Confirmed mismatches 0; **state/dwell/switches churn on unconfirmed ticks 0**; provisional churn of pr/raw 32 and 20 |

**Reported: switch statistics** (`out/p4_test.json`; 5,758 valid bars).

| Classifier | Switches | Per 1,000 bars | Completed runs | Mean run (bars) | Median | Min | Share C / N / E |
|---|---|---|---|---|---|---|---|
| Hys-B (15/35, 85/65, dwell 10) | 187 | **32.5** | 186 | 30.4 | 17 | 11 | 0.285 / 0.489 / 0.226 |
| Raw 20/80 | 391 | **67.9** | 390 | 14.6 | 9 | 1 | 0.257 / 0.557 / 0.187 |

The minimum completed run is 11 bars, not 10. E4's counter allows a switch only once the counter has reached the dwell value, which happens one bar later. This is E4's definition, reproduced exactly.

### P5 · Signal and alert discipline (`P5_signal_alerts.pine`, 76 lines)

**Design.**
- **Demo score:** s = (C − EMA20)/ATR14.
- **Raw state r:**

| r | State | Condition |
|---|---|---|
| ±2 | STRONG BUY / STRONG SELL | \|s\| ≥ strong |
| ±1 | BUY / SELL | \|s\| ≥ normal |
| 0 | NEUTRAL | otherwise |

- **Modes:** FAST uses 0.5 / 1.5 with K = 1; BALANCED uses 1.0 / 2.0 with K = 3.
- **Published state P:** changes to r only after r has held for K consecutive **confirmed** bars. NEUTRAL obeys the same rule.
- **Alerts:**
  - one `alert(msg, alert.freq_once_per_bar_close)` per transition;
  - 5 `alertcondition()`s, one per destination state.
- **Labels:** one per transition into a non-neutral state. At most 20 are alive; the oldest is deleted explicitly with `label.delete(lbls.shift())`. `max_labels_count = 50`, so garbage collection never acts.

**Results.**

| Item | BALANCED | FAST |
|---|---|---|
| Validator | 0 errors, 0 warnings, 2 info (APX4: `alert()` and `alertcondition()` cannot be tested realtime offline) | same file |
| Parser | 36/36 chunks OK | same file |
| Python parity (score, raw, run, state, changed, transitions) | PASS, 0 mismatches (`out/p5_parity.json`) | PASS, 0 (`out/p5_parity_fast.json`) |
| Raw flips → published transitions | 1,673 → **529** (84.4 per 1,000 bars) | 2,053 → 2,053 (K = 1) |
| `alert()` events (mode all) | 529 = transitions; 1 per bar; exactly on the transition bars | 2,053; same |
| `alertcondition` events | 529, all on transition bars | 2,053 |
| Labels alive at the end | 20 = min(20, 332 non-neutral transitions). They are the 20 newest, in order, and each text matches its state | 20 = min(20, 1,424) |
| Every transition preceded by K equal raw states | yes | yes |
| Prefix, including alert events | IDENTICAL; alerts differ 0 | IDENTICAL; alerts differ 0 |
| Live approximation | 3 windows (2 end 2 bars after a transition, plus the last 6 bars): transitions replayed 1/1/1; alerts at the close 1/1/1; **on unconfirmed ticks 0; duplicate bars 0**; confirmed mismatches 0; state churn 0 | 2 windows: transitions replayed 3/2; alerts at the close 3/2; unconfirmed 0; duplicates 0 |
| `alertcondition` live (FAST window) | gated script: 0 on unconfirmed ticks, 0 duplicate bars, 3 at the close. **Ungated control: 10 on unconfirmed ticks, 3 duplicate bars** | |

### P6 · Safe HTF request (`P6_safe_htf.pine`, 104 lines)

**Design.**
- **Confirmed tuple:** `[sH, sL, sC, sT] = request.security(syminfo.tickerid, reqTf, [high[1], low[1], close[1], time[1]], lookahead = barmerge.lookahead_on)`.
- **Guard:** the HTF is used only if `timeframe.in_seconds(htf) > timeframe.in_seconds()`. Otherwise the request falls back to the chart TF and its outputs are discarded (na).
- **Developing bar:** built locally, reset on a new period, then running max/min/last.
- **Status:**
  - 2 on the confirmed chart bar with `time_close == time_close(htf)` (the developing bar is final);
  - 0 otherwise (provisional);
  - "conf ok" = 1 when the confirmed tuple is present.
- **Consistency check:** on each new period, the confirmed tuple must equal the previous chart bar's developing H/L/C, within half a tick.
- **Reference symbol:** `request.security(refIn, reqTf, [close[1], time[1]], lookahead_on, ignore_invalid_symbol = ignoreIn)`, with `ignoreIn` an `input.bool`, default true. refOk = not na; weight = refOk ? 1 : 0. The status table shows "n/a (weight 0)" when the reference is missing.
- **New-period detection** (input):
  - "timeframe.change", the pre-registered default;
  - "HTF time change": a new period starts when the tuple's `time[1]` changes. This option was added after the 240 smoke run; see Part D.

**Results.**

| Item | Result |
|---|---|
| Validator / parser | 0 errors, 0 warnings (also with the new APX7 lint); parser 53/53 chunks OK (session 3) |
| D on NQ 1h with ES data | 276 new periods, **275 checks, 0 mismatches**. conf ok on 6,267 bars. refOk from bar 4 onward except at 1 bar (below) |
| refOk exception | bar 5,816 (2026-03-18 21:00 UTC = 16:00 CT, inside CME's daily maintenance hour). NQ has a bar there and ES has none, so the ES daily request returns na for that one bar. Explained by the data. **Lesson:** hold the last valid reference value through an isolated na |
| No ES data (unknown ticker, empty series), ignore = true | Runs. refOk = 0 on every bar. **Non-reference outputs identical to the ES run** (0 differences) |
| Throwing provider, ignore = true | Runs, with one PineTS warning ("returns na: symbol not found"). refOk = 0. Non-reference outputs identical (0 differences) |
| **Control:** throwing provider, ignore = false | **Halts** ("symbol not found: ES1!"), as documented |
| Empty series, ignore = false (informational) | Does not halt in PineTS (na). TradingView's behaviour for a valid symbol with no data in range: NOT RUN |
| Guard, htf = "60" on a 60 chart | htf enabled = 0; cH, dH and refC all na on every bar |
| htf = W | timeframe.change: 55 checks, 0 mismatches. HTF time change: 54 checks, 0 mismatches |
| **htf = 240, timeframe.change** (smoke) | **1,693 of 1,699 checks mismatch.** PineTS's `timeframe.change("240")` fires at 00/04/08/12/16/20 UTC (a UTC grid). The harness builds 4h bars from the CME session open (22/02/06/… UTC in CDT; 23/03/07/… in CST), so the developing bar and the tuple describe different bars. This is an offline-tool disagreement. **TradingView's 4h anchor for CME is unverified** |
| htf = 240, HTF time change | **0 of 1,634 mismatches**; prefix IDENTICAL (`out/prefix/P6_safe_htf_240_sec.txt`) |
| htf = D, HTF time change | 274 checks, 0 mismatches |
| Other markets, D, default detection | GC 1h (New York session preset): 273 checks, 0 mismatches. ES 1h: 275, 0. BTC 1h (24×7, last 6,000 bars): 249, 0; the reference is absent, so refOk = 0 and the script continues |
| `time_close(htf)` probe | At 276 session ends, PineTS's `time_close("D")` equals the **HTF bar open** 274 times and the bar's own close once (the maintenance-hour bar). TradingView documents the HTF bar close (`reference/time.md:383-392`). **Status 2 (early-final) is NOT RUN offline.** In PineTS it occurred once, by coincidence |
| Prefix (D, ES data, final script) | IDENTICAL on all 20 plots at 3 cuts |
| Live approximation (window 1,200 bars, ES data) | PASS in both windows: the last 6 bars, and a window replaying the new D period at bar 6,224. Confirmed mismatches 0; churn of the "stable" outputs (cH/cL/cC/cT, refC/refT/refOk, conf ok, newP) 0; checks/mism carry 0; provisional churn of dH/dL/dC/status 38 and 42 (expected) |

### C.7 Parser results (pynescript, every top-level chunk)

`$SP/tools/pine_parse.sh` splits a file into top-level chunks and runs pynescript on each one. A chunk passes when pynescript reports "parsed OK". It checks syntax only: no names, no types, no semantics.

| File | Script SHA-256 (start) | Chunks | Result | Output | Run |
|---|---|---|---|---|---|
| `P1_forward_path.pine` | `e1f6e316…` | 34 | **34 OK, 0 FAIL** | `out/static/parse_P1_forward_path.txt` | session 2 |
| `P2_residual_quantiles.pine` | `7de9a8b4…` | 49 | **49 OK, 0 FAIL** | `out/static/parse_P2_residual_quantiles.txt` | session 2 |
| `P3_online_calibration.pine` | `c2c352f0…` | 75 | **75 OK, 0 FAIL** | `out/static/parse_P3_online_calibration.txt` | session 2 |
| `P4_regime_hysteresis.pine` | `bc97fa31…` | 31 | **31 OK, 0 FAIL** | `out/static/parse_P4_regime_hysteresis.txt` | session 2 |
| `P5_signal_alerts.pine` | `32cfa9f5…` | 36 | **36 OK, 0 FAIL** | `out/static/parse_P5_signal_alerts.txt` | session 2 |
| `P6_safe_htf.pine` | `2a2400f4…` | 53 | **53 OK, 0 FAIL** | `out/static/parse_P6_safe_htf.txt` | session 3 (8 min 26 s wall time on a 4-CPU machine at load ≈ 40) |

- Every parse output was written after the last change to its script, and every script hash still equals `out/static/script_sha256.txt` (re-checked in session 3), so the table describes the final files.
- Session 2 started the P6 parse but was stopped before it finished, which left an empty output file. Session 3 ran it again, completely.
- **Parser control:** a file with an unclosed parenthesis FAILs at that chunk (`FAIL c001_L3`). The undeclared-identifier and type-error copies of P4 parse cleanly (31/31), as expected for a syntax-only check (`out/static/static_controls.txt`).

---

## Part D · Deviations and exploratory additions

1. **P6: a "New-period detection" input was added after the first P6 test run.** That run showed the 240 smoke mismatches.
   - The default stays the pre-registered `timeframe.change`, so every pre-registered P6 result refers to the default.
   - The final script, with the input, was re-run through the validator, the prefix test (D and 240) and the full `p6_test.mjs`. All results above are from the final script, `2a2400f4…`.
   - The first P6 version differed only in that input. Its D results were identical: 275 checks, 0 mismatches.
2. **P6 test driver: rules refined after the first run, without changing the script's pass criteria.**
   - The first driver treated the single refOk gap and the 240 smoke mismatches as failures.
   - The revised driver records the refOk gap as data-explained only if the chart bar has no ES bar at the same time. It scores 240/W/D with the HTF-time-change rule, and reports the 240 timeframe.change run without scoring it, as Addendum B says ("smoke").
3. **P4 live window.** The first run used a 1,200-bar window. It was re-run with the full history, so that the replayed switch is the same switch the full run shows. Both runs passed.
4. **P5 controls** (the ungated script, and the `alertcondition` live pass) were added during session 2. They are controls, not pass criteria of the prototype.
5. **Exploratory, not pre-registered:**
   - the P3 n_eff gate sensitivity;
   - the P2 coverage split by the origin gate;
   - the start-point test (Part E.3);
   - the static negative controls;
   - the P6 runs on GC, ES and BTC.

## Part E · API constraints discovered

### E.1 Documentation (Pine v6 docs mirror, `$SP/docsrc/jabez4jc_pinescriptv6`)

| Constraint | Source |
|---|---|
| `xloc.bar_index` x-coordinates reach at most **500 bars into the future** and 10,000 bars into the past | `writing_scripts/limitations.md:379-381` ("Maximum bars forward"); `visuals/lines_and_boxes.md:1252` |
| `time()` / `time_close()` with `bars_back` −1…−500, and `timeframe_bars_back`, give the *expected* time of a future bar | `reference/time.md:298-299, 391-392`; `release_notes.md:457` |
| `polyline`: at most **100** per script; up to **10,000 points** each; the namespace has only `new`, `delete` and `all`, so it has **no setters** (update = delete + new) | `writing_scripts/limitations.md:135`; `visuals/lines_and_boxes.md:819`; `reference/polyline.md` |
| `polyline.new(points, curved, closed, xloc, line_color, fill_color, line_style, line_width, force_overlay)`; `xloc` picks the `chart.point` field (index or time) | `reference/polyline.md:36-44` |
| Lines, boxes and labels: at most 500 IDs each (about 50 by default); garbage collection deletes the oldest | `writing_scripts/limitations.md:135` |
| `alert.freq_once_per_bar_close`: fires only when the realtime bar closes. `alertcondition()` has no frequency argument; the user sets it in the dialog | `concepts/alerts.md:70` |
| `request.security`: `timeframe` is a *series string* (v6); `lookahead` is simple; `ignore_invalid_symbol` is an **input bool** (false = halt, true = na); `lookahead_on` without an offset leaks the future | `reference/request.md:207-219` |
| `array.percentile_linear_interpolation`: the interpolation rule is **not specified** | `reference/array.md:1090-1103` |
| Rollback: each realtime tick resets the bar's state to the confirmed state at the bar's open | `language/execution_model.md:137` |

### E.2 PineTS 0.13.1 behaviour found here (additions to the OFFLINE_TOOLCHAIN.md parity register)

*R10 note on the IDs.* This table first proposed R-11, R-12 and R-13 for its three rows. Those IDs now mean other things in the register (`OFFLINE_TOOLCHAIN.md` §5): R-11 is the plot-offset display rule and R-12 the missing confirmed-realtime HTF state. The register records all three rows below under one entry, **R-13 (a)-(c)** (time functions on another timeframe). The first column now uses the register IDs.

| Register ID | Divergence or behaviour | Evidence | Handling |
|---|---|---|---|
| R-13 (a) (first proposed here as R-11) | `time(tf, bars_back = -k)` returns na; the source reads `Series.get(-k)` | P1: 60 of 61 points have no time | Test future paths with `xloc.bar_index` only. A `bar_time` path is NOT RUN offline |
| R-13 (b) (first proposed as R-12) | `time_close(htf)` returns the **open** of the HTF period that contains the bar's close time (`tradingPeriodStart(closeTime)`), not the HTF bar's close | P6 probe: 274/276 | Early-final logic (`time_close == time_close(htf)`) is NOT RUN offline. Do not let logic depend on it |
| R-13 (c) (first proposed as R-13) | `timeframe.change("240")` uses a UTC 4-hour grid; the harness's session aggregation anchors at the session open. The two disagree | P6: 1,693/1,699 | Derive period starts from the request's own `time[1]`. TradingView's anchor is unverified |
| (note) | `alert()` with `freq_once_per_bar_close` is gated on `isconfirmed` by PineTS itself; `alertcondition()` is not | P5 control | Intrabar-alert tests must look at `alertcondition`, or at the script's own gate |
| (note) | An empty series never halts, even with `ignore_invalid_symbol = false`; a throwing provider does halt | P6 | A test of "symbol not found" needs a throwing provider |
| (note) | PineTS rounds to 10 decimals; the builtin percentile and the Hazen formula agree to 1e-10 | P2 | Compare floats with a tolerance ≥ 1e-9 |
| (note) | PineTS rejects undeclared identifiers but accepts a string + bool type error; the validator accepts both | static controls | Never treat validator + PineTS as a compile |

### E.3 Start-point dependence (exploratory; reload parity, pine_eng PENG-10)

`repaint_test.mjs --mode start --skips 250,1000` starts the chart 250 or 1,000 bars later and compares the result with the run from bar 0 (`out/start/*.txt`). A FAIL is expected for any learned or cumulative state. The table shows how much a reload or a different chart start changes what the user sees.

| Prototype · output | Start +250: agree %, bars to converge | Start +1,000 | Reading |
|---|---|---|---|
| P4 state | 95.8%, 524 | 90.2%, 524 | Path-dependent, but converges once the 513-bar percentile warm-up has passed |
| P5 published state | 99.98%, 41 | 99.85%, 21 | Converges within about 40 bars (EMA/ATR seeds) |
| P2 h1 / h2 / h3 q50 | 85.1% (1,586) / 63.2% (3,591) / 34.4% (never within the data) | 71.2% / 32.9% / 0.5% (never) | Each tercile ring needs a whole window (W = 33·h) of new errors before its contents agree. h = 60 did not converge within 6,271 bars |
| P3 n_b, K_b (cumulative) | 0%, never | 0%, never | By design: lifetime counts depend on the chart's start |
| P3 p̂ / gate open | 11.9% / 97.2% | 12.0% / 86.5% | The gate mostly agrees; the displayed p̂ does not |

**Consequence for Phase 5 (pine_eng PENG-10).** Learned state (P2 buffers, P3 counts) makes what a user sees depend on how many bars the chart has loaded.
- A probability label that differs between two users, or after a reload, is a reproducibility defect.
- Phase 5 should bound the learning window: the last N resolved outcomes, or a ring like P2's, so that charts with at least N bars converge.
- It should also show n with every learned number.

### E.4 TradingView compile-risk review (session 3; docs-checked, NOT compiled)

The static controls (Part B.2) show that neither the validator nor the parser checks names or types. Session 3 therefore read each prototype line by line against the v6 reference for the constructs most likely to behave differently on TradingView than in PineTS. This is a desk review: it lowers the risk but does not replace the compile.

| Construct | Where | Docs | Finding |
|---|---|---|---|
| `int / int` | P2 `n / h` (gate); P3 `k * (n - k) / n` (Wilson); P2 `(lo + hi) / 2` inside `math.floor` | `migration_guides/to_pine_version_6.md:332-357`; `language/operators.md:57` | In v6, dividing two ints that do not divide evenly **always** gives a fraction, whatever the qualifiers. P3's Wilson half-width is therefore computed in float on TradingView, as it is in PineTS and the Python reference. P2's gate is unaffected either way (`floor(n/h) ≥ 25 ⇔ n/h ≥ 25` for integer thresholds). **Phase 5 rule:** wrap in `int()` wherever truncation is intended. |
| `time(tf, bars_back = -k)` with `k` from a loop | P1 | `reference/time.md:298` | `bars_back` is a **series int**, so a loop variable is legal; −1…−500 gives the expected future time. |
| `str.tostring(bool)` | P1 signature | `reference/str.md:497` | Accepted (series bool). |
| `timeframe.change(htfIn)` | P6 | `reference/timeframe.md:119` | `timeframe` is a series string. P6 calls it on every bar at global scope, not inside a lazy `and`. |
| `polyline.new(..., xloc = xl, line_style = sty)` with variable arguments | P1 | `reference/polyline.md:41-49` | `xloc`, `line_style`, colours and width are all **series**, so variables are legal; only `force_overlay` is const. |
| History references with an input offset (`q10[h]`, `atr14[h]`, `g[h]`) | P2 | `errors/RE10143.md` | The runtime sizes each buffer from the references made on the first 244 bars. P2 uses the same constant offset per call site on every bar from bar 0, so automatic sizing covers it. **Phase 5 rule:** any offset that can grow after load (on realtime bars, or with data-dependent lengths) needs an explicit `max_bars_back()`. |
| Drawings and the time buffer | P1, P3, P5 | `errors/RE10143.md` ("Historical buffer errors in realtime drawings") | Drawings convert x-coordinates to time internally, so anchoring far in the *past* on realtime bars can raise RE10143. P1 anchors at the current bar and extends forward ≤ 120 bars; P3 and P5 draw at the current bar. Not exposed. |
| History-dependent calls inside `if` or loops (warning CW10003) | P2-P6 | `errors/CW10003.md` | Every function that uses `[]` (`f_horizon` in P2) and every history-dependent builtin (`ta.*`, `timeframe.change`) is called at global scope on every bar. The functions called inside `if barstate.isconfirmed` (`add`, `quant`, `f_step`, `f_name`, `f_prior`) use no `[]`. |
| `time()` inside P1's build loop | P1 | `errors/CW10003.md` | Whether TradingView raises the CW10003 *warning* for a `time()` call with a timeframe inside a loop is **unknown offline**. It would be a warning, not an error. If it appears, compute future times as `time + k * timeframe.in_seconds() * 1000` (this ignores session gaps). *R10 addition:* the official docs use the same pattern, `time(timeframe.period, sessionInput, bars_back = -i)` and `time_close(…, bars_back = -i)` inside a `for` loop under `if barstate.islast` (`faq/times_dates_and_sessions.md:300-317`, `concepts/sessions.md:130-137`). So it is documented usage and the warning risk is low, though still unverified. |

**Conclusion.** No construct in P1-P6 is documented to fail compilation or to behave differently from what the offline tests assumed. The open items are TradingView-only: the possible CW10003 warning in P1, plus everything already NOT RUN in Part G.

---

## Part F · Recommendations for Phase 5

1. **Forward path (spec §14).**
   - Use ONE `polyline` with `xloc.bar_index`, anchored at the last confirmed bar.
   - Draw it only when `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` is true and the signature has changed; delete before creating.
   - Budget: 1 path + 1 band + 1 label; `max_polylines_count` ≤ 4.
   - Keep H ≤ 120 (the docs limit is 500).
   - The colour carries the bias. The label must say "scenario (not a forecast)", because E1 found no drift that beats a random walk.
   - If `xloc.bar_time` is ever needed, fall back to `time + k·timeframe.in_seconds()·1000` when `time(…, bars_back = -k)` is na. That fallback is untestable offline and ignores session gaps.
   - **P1's "Target scenario" shape must not ship.** It is an exponential approach to a level, which is exactly what APEX ∞ §16.3 forbids ("must not simply connect current price to the strongest liquidity level"). P1 tests drawing mechanics only; the path's values must come from the Phase 4 forecasting specification.
   - Invalidation (§16.4) fits the same mechanism: when the scenario is invalidated, add an "invalidated" flag to the signature, so the path is deleted and not recreated.
2. **Uncertainty band (§14.3).**
   - Use P2's ring + sorted-mirror buffers per (horizon, volatility tercile), W = 33·h, with Hazen quantiles from the explicit formula.
   - Read the origin forecast from Pine's history, not from a queue.
   - Draw the band as ONE closed polyline. Interpolate q10/q90 between the stored horizons in √k (an assumption to verify in Phase 6), or store more horizons.
   - Show it only at gate ≥ 1 on n_eff = n/h.
   - Keep the live coverage self-check. On NQ 1h it reads 0.73-0.77 for a nominal 0.80.
3. **Probability vs Draw Score (§15, §25).**
   - Keep P3's resolve-only updates and its bounded queue.
   - **Do not use the naive Wilson gate.** Compute the half-width on an effective n (n/H, or distinct target levels), and add E4's ECE ≤ 6 pp over ≥ 1,000 outcomes and ≥ 500 distinct bars.
   - *(R10.)* The two effective-n choices are not interchangeable. On these demo levels the number of distinct (side, level) targets per bucket (258-424) is 4-8× larger than n/H (36-98), because `highest(high, 50)[1]` moves by small steps. Prefer n/H or a block bootstrap; do not use distinct levels unless nearby levels are clustered first.
   - *(R10, spec §19.1.)* P3's last-bar label is computed from the live, unconfirmed close (target, d, p0, p̂, gate), so on a realtime bar its text can change, or switch between "P(touch …)" and "Draw Score", before the bar closes. It is a live preview and must be labelled as one, or computed from the last confirmed bar. See the R10 section for the measured churn.
   - Ship the distance prior with the learned shrunk shift, because the prior is about 1.9-2.9× too low beyond 3.5 ATR on the demo levels.
4. **Regime (§9).** Use P4 as written: confirmed-only `var` state and E4 Hys-B. It halves the switch rate with a minimum run of 11 bars and no intrabar churn. Feed the continuous percentile into the maths; the label is for display and gating only.
5. **Signals and alerts (§13.3, §18).**
   - Put the state machine, `alert()` and `alertcondition()` all behind `barstate.isconfirmed`.
   - Use `alert.freq_once_per_bar_close`.
   - Delete labels explicitly against Lmax, below `max_labels_count`.
   - Persistence K = 3 removes 68% of the published flips on the demo score. It is a display-stability tool, not evidence of edge (E2/E16: no setup qualifies).
6. **HTF and intermarket (§11, §12, §19.1).**
   - Use one tuple with `[1]` + `lookahead_on` per context.
   - Guard against an HTF ≤ the chart TF.
   - Derive the developing bar's period start from the request's own `time[1]`.
   - Use the developing bar for display only, flagged provisional. The status-2 "final" path is untestable offline, so no logic may depend on it.
   - For reference symbols: `ignore_invalid_symbol = true`, weight 0 and "n/a"; hold the last valid value through a single-bar na.
7. **Toolchain (§19.2, §21).**
   - Run every Phase 5 module through validate.cjs (APX3 caught the leak), the parser, the prefix test with cuts, and `liveCheck` with carry/stable/provisional classes.
   - Run the self-test on every dataset.
   - The validator misses undeclared identifiers and type errors, so the **TradingView compile, Bar Replay and a realtime alert test remain mandatory** and are NOT RUN here.

## Part G · Caveats

- **All runtime evidence comes from PineTS 0.13.1,** whose v6 support its authors call experimental. Every parity statement means "PineTS agrees with an independent Python reference", not "TradingView agrees".
- **The live tests are a fresh-engine approximation.** They use 4 synthetic ticks per bar and do not exercise TradingView's `var` rollback. The stream engine was not used, because of R-6.
- **The demo signals are placeholders.** None of the statistics above validate a trading signal:
  - P2 coverage and P4 switch rates describe NQ 1h, 2025-03 → 2026-04 only;
  - P3 hit rates describe demo levels (prior 50-bar extremes), in sample, with heavily overlapping probes.
- **The n_eff = n/h (n/H) correction is a heuristic,** neither exact nor necessarily conservative for every dependence structure.
- **PineTS run times are not TradingView performance.** The TradingView Profiler is NOT RUN.
- **The shared harness was changing during this work.** Another agent edited `apex/validation/pine/*.mjs` and `validate.cjs` during sessions 2 and 3, the last time at 14:52-14:53 UTC on 2026-11-30, uncommitted.
  - Session 3 re-ran the validator, the whole prefix suite (with the self-test and the leak control) and the P6 test on the newest versions: `validate.cjs` `f9a0d324…`, `run_pinets.mjs` `270e42f4…`, `repaint_test.mjs` `bda841eb…`. Every verdict and every per-cut, per-signal count reproduced (Part A, session 3).
  - The P1, P4 and P5 live drivers and the P2-P5 parity runs were not re-run, because the harness changes (gzip input; the closing time of the last partial HTF bar under grid aggregation; the APX7 lint) do not touch them.
  - Later harness changes are not covered.
- **NOT RUN, with the reason:**
  - TradingView compile of P1-P6 (no access);
  - Bar Replay (no access);
  - realtime alert delivery and alert-dialog repaint warnings (server-side);
  - `xloc.bar_time` paths (register R-13 a);
  - early-final status 2 (register R-13 b);
  - TradingView's 4h anchor for CME (unverifiable; register R-13 c);
  - TradingView halting on an existing symbol with no data in range.

## Part H · Reproduction

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
NQ=$SP/brief/study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv; ES=$SP/brief/study/amt_data/cme/ES/ES_1h_20250321_20260415.csv
cd apex/validation/pine
node validate.cjs ../../research/prototypes/P*.pine                              # static
for f in ../../research/prototypes/P*.pine; do bash $SP/tools/pine_parse.sh $f; done
node repaint_test.mjs --self-test --data $NQ --tf 60 --symbol NQ                  # controls
node repaint_test.mjs --script ../../research/prototypes/P2_residual_quantiles.pine --data $NQ --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13
#   (same for P3, P4; P5 with --alerts and --inputs '{"Mode":"FAST"}'; P6 with --symbol-data "ES=$ES@60")
node run_pinets.mjs --script ../../research/prototypes/P4_regime_hysteresis.pine --data $NQ --tf 60 --symbol NQ --out OUT.json
cd ../python/experiments/E14_pine_prototypes
python e14ref.py p2|p3|p4|p5 OUT.json [--inputs '{"mode":"FAST"}']               # parity (apexvenv)
nice -n 10 node p1_test.mjs; nice -n 10 node p4_test.mjs; nice -n 10 node p5_test.mjs; nice -n 10 node p6_test.mjs
python e14_stats.py; python -I parity_controls.py
bash static_controls.sh                      # static negative controls -> out/static/static_controls.txt
bash rerun_prefix.sh && python -I compare_rerun.py   # prefix suite on the current harness, compared with out/prefix/
```

## Red-team verification (R10)

R10 is the red-team verifier, run as one workflow step on 2026-12-04, about 19:50-20:20 UTC. It re-ran E14's scripts, validator, parser and PineTS drivers, and re-derived the headline numbers with separate code. Nothing in this section was pre-registered. R10's additions are exploratory and marked as such.

**Setup.**
- **Prototypes.** The six prototypes were **not edited**. Their SHA-256 prefixes stayed P1 `e1f6e316`, P2 `7de9a8b4`, P3 `c2c352f0`, P4 `bc97fa31`, P5 `32cfa9f5`, P6 `2a2400f4`, so all hash-anchored evidence above is still valid.
- **Harness.** At the start (commit `4942c5a`) the hashes were:
  - `validate.cjs` `25119a8c`
  - `repaint_test.mjs` `621303e5`
  - `run_pinets.mjs` `90eb105c`

  The shared `validate.cjs` and `repaint_test.mjs` then changed again during R10 (19:55-19:57 UTC; uncommitted) to `edad34d4` and `9a318a3a`. R10's validator run and prefix rerun used those newer versions. `run_pinets.mjs` stayed `90eb105c` until every R10 PineTS run had finished (the last at 20:01 UTC). At 20:05 UTC, after all R10 runs, the harness changed once more (`run_pinets.mjs` `1fda93bd`, `repaint_test.mjs` `829e3447`; uncommitted). That change is not covered. PineTS 0.13.1.
- **Workdir.** `$SP/r10v_e14`. It holds:
  - copies of the E14 drivers, with only the paths made absolute;
  - all R10 outputs (`e14/out/`, `parse/`);
  - R10's own scripts: `indep.py`, `indep2.py`, `cmp_tests.py` and `e14/r10_live_p2p3.mjs`.

### R10.1 What was reproduced

Every verdict and number below matches the report.

| Layer | R10 re-run | Result |
|---|---|---|
| Validator (0.4.3 + APX lints, `edad34d4`) | P1-P6 | 0 errors and 0 warnings on all six. P5 has its 2 APX4 info notes. **New:** this lint version also gives APX5 *info* notes on P1 (`time(…, bars_back = -k)`, lines 56 and 85) and P6 (`time_close(htf)`, line 62), which point to register R-13. So the "0 info" in the P1 and P6 tables applies to the earlier lint set only. Info notes are not failures. |
| Parser (pynescript, `pine_parse.sh`) | P1-P6 and the syntax-error control | P1 34/34, P2 49/49, P3 75/75, P4 31/31, P5 36/36, P6 53/53 chunks OK. The control FAILs at chunk `c001_L3`, as designed. |
| PineTS runs (P1, P2 ×3 variants, P3, P4, P5 BALANCED/FAST) | 8 runs | All exit 0. The outputs equal the originals value for value. |
| Parity (`e14ref.py`) | P2 ×3 (22 series), P3 (30), P4 (5), P5 ×2 (6) | 0 mismatches over 6,271 bars, every series. `parity_controls.py`: all 4 parity negative controls detected (5,186-40,886 mismatches). |
| Drivers `p1/p4/p5/p6_test.mjs` | all | Every verdict PASS. The JSON outputs have **0 differences** from the originals, timings excluded (`cmp_tests.py`). This includes: <ul><li>P1's prefix drawings (max rel. error 2.0e-15) and its live anchors;</li><li>P4 and P6 live (0 confirmed mismatches, 0 churn);</li><li>P5's 529 / 2,053 transitions = alert() = alertcondition events, alerts only at close, and the ungated alertcondition control DETECTED (10 unconfirmed events, 3 duplicate bars).</li></ul> |
| Prefix suite (`rerun_prefix.sh` on `9a318a3a`) | self-test, P2-P6, P6 240, leak control | Pass/fail is unchanged everywhere, and the leak control still FAILs. The per-cut content is identical, except that P5 and P5 FAST report "DIFFERENCES FOUND". The only cause is a field the newer harness adds (`differing_messages: 0`) to the alert comparison. |
| Start-point (`--mode start`, P3, P4, P5) | +250 and +1,000 bars | Same as E.3: P4 state 95.8% / 90.2% after 524 bars; P5 state 99.98% (41 bars) / 99.85% (21 bars); P3 p̂ 11.9% / 12.0%, gate 97.2% / 86.5%. P2 start-point was not re-run. |
| Stats (`e14_stats.py`) | P2, P3 | `p2_stats.json` and `p3_stats.json` equal the originals. |

**Independent recomputation** (`indep.py`; numpy only; written from PREREG.md and the report, without importing `e14ref.py`, `e14_stats.py` or E4's `classify()`; read straight from the NQ 1h CSV, N = 6,271). It reproduces:
- **P2.** Coverage 0.7727 / 0.7591 / 0.7355 (n = 5,425 / 4,770 / 3,750). Wilson CIs on n: [0.761, 0.784] / [0.747, 0.771] / [0.721, 0.749]. On n_eff = n/h: [0.736, 0.806] / [0.687, 0.819] / [0.615, 0.829].
- **P3.** All 7 buckets (n, K, rate, both Wilson CIs, midpoint prior). Gate open on 4,628 bars (73.8%), first at bar 756. With n_eff: 130 bars (2.1%). Pending max 40; 5,465 distinct issue bars.
- **P4.** Hys-B: 187 switches (32.48 per 1,000 valid bars). Completed runs: mean 30.38, median 17, min 11. Raw tercile: 391 switches.
- **P5.** BALANCED: 529 transitions out of 1,673 raw flips (68.4% removed). FAST: 2,053 transitions.

**v6 desk checks against the docs mirror** (all consistent with the code):
- **P1 drawing limits.** Horizon maxval 120, so at most 121 points, which is well inside both the 500-bar `xloc.bar_index` future limit (`visuals/lines_and_boxes.md:1252`) and the 10,000-point polyline limit. `max_polylines_count = 4`, but at most 2 are alive at once.
- **P1 lifecycle.** Polylines are deleted, then re-created; polylines have no setters, so this is the documented update pattern. Drawing happens only on `islastconfirmedhistory` or a confirmed last bar, behind a signature check.
- **P1 signature.** `polyline.new` matches the v6 signature.
- **P5 alerts.** `alert()` is called inside `if barstate.isconfirmed` with `alert.freq_once_per_bar_close`. `alertcondition()` correctly has no frequency argument.
- **P5 labels.** They sit in a capped array with `shift` + `delete`, and stay below `max_labels_count = 50`.
- **P6 HTF.** It uses the `[1]` + `lookahead_on` tuple pattern.

### R10.2 Problems found and corrected

| # | Problem | Fix (where) |
|---|---|---|
| 1 | **Wrong statement (P2):** "with n_eff, h = 10's interval excludes 0.80". The recomputed interval is [0.736, 0.806], which contains 0.80. | Corrected in Part C/P2 and in `prototypes/README.md` (P2 bullet). |
| 2 | **Imprecise number (P3):** the far-bucket prior was said to be "2-3×" too low. The computed ratios are 0.254 / 0.136 = 1.87 and 0.149 / 0.051 = 2.92. | "about 1.9× and 2.9×" (Part C/P3); "about 1.9-2.9×" (Part F.3). |
| 3 | **Internal contradiction (P3):** n/H was called "conservative" in Part C, while Part G says it is not necessarily conservative. | Part C/P3 now says "a rough correction (not shown to be conservative; Part G)". |
| 4 | **ID collision:** E.2 proposed register IDs R-11, R-12 and R-13. In `OFFLINE_TOOLCHAIN.md` §5, R-11 is the plot-offset display rule and R-12 is "no confirmed-realtime HTF state"; the three E14 items are R-13 (a), (b) and (c) there. | E.2 table and Part G now use R-13 (a)/(b)/(c), with a note on the first IDs. |
| 5 | **Imprecise method text** (B.1, item 6): the 4 live ticks are interpolated *between* O, the extremes and C. No unconfirmed tick reaches the bar's true high or low. No verdict depends on this. | Precision note in B.1. |
| 6 | **Understated (E.4, CW10003):** the risk was described as unknown, but the official docs use the same `time(…, bars_back = -i)` pattern inside a `for` loop under `barstate.islast` (`faq/times_dates_and_sessions.md:300-317`, `concepts/sessions.md:130-137`). | Evidence added in E.4 and the README; still NOT compiled. |
| 7 | **Missing caution (Part F.3)** on the choice of effective n for P3 (see R10.3 d). | Bullet added in F.3. |
| 8 | **Unflagged §19.1 issue:** P3's last-bar label is a live preview (see R10.3 b). | Bullet added in F.3, plus a README note. The prototype was left unchanged on purpose, so that the hash-anchored evidence stays valid. Phase 5 must label such a value as live, or compute it from the last confirmed bar. |

### R10.3 Exploratory additions (not pre-registered)

**a) P2 and P3 live approximation** (`e14/r10_live_p2p3.mjs`; same fresh-engine replay as P4-P6: K = 6 bars, 4 ticks, 30 executions per window). E14 had not live-tested P2 or P3.
- **P2.** "Carry" outputs (q10, q50, q90, n, gate, inside and total for each h) on 2 windows (last 6 bars; ending at bar 4,000): **PASS**, 0 confirmed mismatches, 0 churn.
- **P3.** The counts (n, k and e per bucket), distinct issue bars, pending and pending max: **PASS** on 2 windows (last 6 bars; ending at bar 3,000), 0 confirmed mismatches, 0 churn. The current-target outputs (bucket, d, p0, p̂, half-width, gate) churn within the bar, as expected for provisional values: 61 and 90 changed values.

**b) P3 label churn** (last 12 bars, 4 ticks each). The label text changed within the bar on **11 of 12** bars:
- it switched between "P(touch …)" and "Draw Score" on **4 of 12**;
- it vanished on at least one tick on **8 of 12** (no qualifying target).

Within single bars, the displayed P(touch) moved 48.4% → 72.7% (bar 6,259) and 53.5% → 80.2% (bar 6,260). At most one label was ever alive, so the object lifecycle is fine. The defect is the unlabelled live preview (spec §19.1). The console line in the run log says "form flips on 9", but that count wrongly includes the no-label ticks; the recount from the JSON gives 4.

**c) P6 240-minute prefix test.** The pre-registered prefix cuts are 5,771, 6,021 and 6,258.
- **Cut 6,021 cannot detect a 240 leak.** The harness aggregates 240 by session (`meta.aggregation = "session"`), and the CME session opens at 22:00 UTC in DST, so the 240 buckets run 22-02, 02-06, 06-10, 10-14 and 14-18 UTC. The 6,021-bar prefix ends with the 17:00 UTC bar, which closes the 14:00-18:00 bucket. With no truncated bucket at the end, a leak has nothing to reveal.
- **The control confirms it.** R10 ran a 240 copy of the leak control (`e14/out/r10_extra/control_P6_leak_240.txt`). It **FAILs at 5,771** (1 bar differs in cH, cL and cC) and **at 6,258** (3 bars differ in cH and cC). At 6,021 it is **IDENTICAL**.
- **Consequence.** The P6 240 prefix PASS rests on 2 effective cuts, not 3. Phase 5 should choose cuts that do not fall on HTF bucket boundaries.

**d) Effective n.**
- **P2** (`indep2.py`). Splitting the scored origins into h non-overlapping sub-samples (origins ≡ o mod h) gives sub-sample sizes of about n/h:
  - h = 10: coverages range 0.747-0.797 (n ≈ 540-545 each);
  - h = 30: 0.717-0.816;
  - h = 60: 0.607-0.812.

  Every sub-sample CI except one (at h = 60) contains the full-sample estimate. For h = 10, the spread is about ±1.4 binomial SD. So n_eff = n/h is consistent with the data for P2.
- **P3.** The number of distinct (side, level) targets per bucket is 258-424; n/H is 36-98. The distinct count is 4-8× larger because `ta.highest(high, 50)[1]` moves in small steps, so distinct levels overstate the information. Weighting each level equally shifts the far-bucket rates up: 0.280 vs 0.254, and 0.227 vs 0.149.

### R10.4 Still NOT RUN

- TradingView compile, Bar Replay, realtime alert delivery and alert-dialog repaint warnings: no access.
- `xloc.bar_time` paths, early-final status 2, and TradingView's 4h anchor: register R-13 (a)/(b)/(c).
- P2's start-point test: not re-run by R10.
- Harness versions: the 19:55-19:57 change is covered for the validator and the prefix suite. The drivers ran on `run_pinets.mjs` `90eb105c`. The 20:05 change (`run_pinets.mjs` `1fda93bd`, `repaint_test.mjs` `829e3447`) came after every R10 run and is not covered.

The tradeability, cost-model and stress-suite checks in the generic red-team brief do not apply to E14 (Pine prototypes, no trading rules): N/A.

### R10.5 Verdict

**Confirmed with corrections.** Every pre-registered verdict, every count and every headline statistic reproduced, through two routes: re-runs bit-identical to the originals, and a separate implementation. There were six text errors or understatements and two missing cautions; all are corrected above, and none changes a PASS/FAIL verdict. Two findings matter for Phase 5:
- the P3 label is an unlabelled live preview;
- the P6 240-minute prefix test is effectively exercised at only 2 of its 3 cuts.
