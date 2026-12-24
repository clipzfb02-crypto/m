# APEX red-team stress suite (E13)

A reusable stress-test suite for spec §21 (red-team testing) and the APEX ∞ Part XXI data, structure and Pine tests.
It runs the same scenarios through **PineTS** (the Pine script) and through a **Python reference**, and judges both
with **one** implementation of the pre-registered checks.

Results and data live in `out/` (git-ignored; regenerate with the commands below). The experiment report is
`apex/research/experiments/E13_stress_suite.md`.

## Files

| File | Role |
|---|---|
| `make_stress.py` | Generates the 56 scenarios (generator 1.2.0: S01-S50, the volume controls S15c-S18c, and the planted-level scenarios S43b and S48b; real CME/BTC segments and seeded synthetic series) as PineTS JSON and CSV, plus `out/manifest.json` (purpose, expected behaviour, provenance, events and applicable checks per scenario). Standard library only; data files byte-identical on re-run (verified 2026-12-03 with generator 1.1.0, and again 2026-12-06 with 1.2.0: all 106 S01-S50 data, tick and lower-timeframe files equal to the 1.1.0 generation; see the changelog). |
| `run_stress.mjs` | Runs a Pine v6 script in PineTS over the suite (full run, prefix run for the repaint check, tick-by-tick real-time replay). Writes raw results only. |
| `run_python_ref.py` | Runs a Python reference module over the suite and writes the same result schema. |
| `check_stress.py` | The pre-registered checks C1-C9 (definitions in `make_stress.CHECKS`, copied into the manifest). Writes `summary.json` and `summary.md`. |
| `contracts/*.json` | Per-implementation contract: which plots mean what (target price/side/top/bottom/id, signal plots, confirmed-only events, live events, ranges, warm-up, calculation window). |
| `probes/*.pine` | Optional snippet appended to the script at run time to expose internal state as data-window plots (the baseline needs one; APEX should expose these plots natively). |
| `example_ref.py` | A tiny causal Python model used only to prove the Python side of the pipeline. Not APEX. |
| `planted_ref.py`, `selftest.py` | Positive controls: 13 planted defects (lookahead, na, Inf, out-of-range value, duplicate alert on one bar, alert storm, wrong-side target, touched target still active, target 100 ATR away, out-of-bounds drawing, confirmed event on an unconfirmed tick, live/historical mismatch, scale-dependent alert rule). `selftest.py` asserts each is detected and that the clean model passes C1, C2, C4-C8 (C3 is expected to flag the toy model's target re-announcements). |
| `contracts/apex_TEMPLATE.json` | Starting point for the APEX contract: the plots APEX must expose and the fields Phase 6 fills in once the plot names exist. |
| `dst_check.py` | Harness-validity check for S30-S32 (killzones, trading-day and week boundaries versus exchange-local clock time across the DST changes); needs a run with `contracts/dol_v2_dst.json`. |
| `e13_baseline_analysis.py` | Root-cause tables for the DOL v2 "before" picture (re-announcements, storms, C4/C5 details, C6 calculation-window control, volume sensitivity, C7, C8, determinism) and the per-scenario `expect` measurements; `--catalogue` prints the scenario catalogue, the section-21 coverage and the APEX ∞ Part XXI (tests 1-60) coverage. Exploratory. |
| `r10_e13_checks.py` | R10 red-team checks (2026-12-04): re-derives the R10 corrections to the E13 report from `out/` (S43 is not a repeated sweep of one level, the S42 re-announcement spacing, the S49 stale iFVG box, the S02 PoT gap, the C8 rounding cause); `--write-exact-trio DIR` writes an exact integer-tick trio and `--exact-trio RESULTS MANIFEST` judges it with the unchanged C8 code. Its check 1 is about S43; the planted-level scenario that answers it is S43b (2026-12-06). |
| `controls/r10_planted_controls.pine`, `contracts/r10_planted*.json` | Pine positive controls for C6 and C7 (HTF lookahead leak, chart-length dependence, unconfirmed "confirmed" event, real-time counter, and a developing HTF value that C7 cannot see). Not an indicator. |

## Quick start

```bash
cd apex/validation/stress
PY=python3                                   # any Python >= 3.9; no packages needed
$PY -I make_stress.py                        # writes out/*.json, out/*.csv, out/manifest.json
$PY -I selftest.py                           # the checks catch every planted defect

# PineTS (node 22; the harness and pinets live in ../pine)
nice -n 10 node run_stress.mjs --script ../../APEX_ULTIMATE.pine --contract contracts/apex.json --tag apex --jobs 2   # apex.json: copy of apex_TEMPLATE.json, filled in
$PY -I check_stress.py --tag apex --contract contracts/apex.json      # -> out/results/apex/summary.md

# Python reference
$PY -I run_python_ref.py --module <your_module> --tag apex_py
$PY -I check_stress.py --tag apex_py --contract contracts/<your_contract>.json
```

Useful flags: `--only S01,S47` (id prefixes), `--skip S45,S46` (the two 20,000-bar runs), `--no-repaint`, `--no-realtime`.
Since generator 1.2.0 a prefix can match two scenarios: `--only S43` selects S43 and S43b (likewise S48/S48b and
S15-S18/S15c-S18c); write `--only S43_` for S43 alone.

## Scenarios

56 scenarios in six groups (generator 1.2.0: the 50 of the report's catalogue plus S15c-S18c, S43b and S48b; full catalogue with
events in the report and in `out/manifest.json`):

- **A, volatility and price action:** low volatility, a 400-bar flat line, x10/x30 volatility shocks, the real April 2025 NQ
  tariff crash, gaps of 3-40 ATR, wick spikes and a bad print, the real 490-point NQ 1-minute bar, OU chop, strong up and
  down trends, V and inverted-V reversal days, and a construction where the daily trend is up and every intraday leg is down.
- **B, sessions and data quality:** real holiday sessions, a thin 1-minute tape with missing minutes, volume all 0, all na,
  partly na, and spiked (S15-S18, each with a control S15c-S18c: the same 1,500 NQ 1h bars with the original volume, for the
  X-VOLINV comparison of VALIDATION_PLAN §4.1), 12/50/150-bar histories, real CL data holes of 23 and 10 days, real NQ and ES roll steps (including the
  mid-week ES switch), real GC interleaved back-month prints, synthetic rolls, 1-minute overnight sessions, GC and CL, and the real US
  and EU DST weeks (1h autumn, 1-minute US spring, 5-minute US and EU spring).
- **C, tick size, asset class, timeframe:** one normalised path rendered at 0.00001/0.25/1.0 ticks (the scale trio, C8), ATR about
  one tick, FX with the FX preset, BTC 24/7, weekly and daily BTC (with a 60-minute lower series), and 1-minute NQ.
- **D, structure:** 27 swing highs at exactly 101.00 and 27 lows at exactly 100.00; twelve wicks 1-4 ticks above 20,000.00 then
  acceptance (S43: nothing prints 20,000.00 before the first wick and each later wick is a lower high, so it is not a repeated sweep
  of a pre-existing level and serves sweep tests as parity only); a real pre-existing level swept repeatedly (S43b: three equal
  highs at exactly 20,000.00 that are strict pivots, after a 1,040-bar preamble, then twelve wicks of 4-1 ticks above it that close
  back below, then acceptance with 14 closes above); stacked overlapping bull/bear FVGs; and 20,000-bar real 1-minute and
  object-maximising synthetic series.
- **E, real time:** the last 6 bars of a real series replayed 8 ticks each; a bar whose close crosses 20,000.00 back and forth
  (S48, cut from S43, so parity only for the level clauses); and the first sweep of the S43b planted level replayed tick by tick
  (S48b: S43b cut at its first wick bar; tick 1 reaches 20,000.00 exactly, tick 3 is the first trade above it, the bar closes below).
- **F, lifecycle and forecast constructions:** 24 explicit bullish FVGs (10 partly mitigated, 10 fully mitigated, 4 never
  revisited) and a trend that decays, stalls and reverses (APEX ∞ Part XXI tests 28-30, 33, 37, 42, 47, 48).

Every manifest entry also lists `expect`: what the scenario is built to provoke and which check catches it; `[inspect]`
marks expectations no automatic check enforces yet (`e13_baseline_analysis.py` measures several for the baseline).

Conventions: times are epoch ms UTC labelled by bar open (the CME files are UTC: the daily halt sits at 22:00 UTC in winter and 21:00 UTC in summer); `closeTime = openTime + timeframe`; missing volume is `null` in JSON and
`NaN` in CSV; `symbol` is a preset of `../pine/run_pinets.mjs` with optional `symbol_info` overrides.

## Checks (pre-registered; full text in `out/manifest.json` → `checks`)

| Check | Pass rule (short) |
|---|---|
| C1 run | no transpile/runtime error in the full, prefix and real-time runs |
| C2 defined | always-defined plots finite after warm-up; no ±Inf or \|v\| > 1e12; bounded plots in range; jointly-defined plots all-na or all-finite |
| C3 alerts | no (type,id) twice on one bar; no level alert (`kind: … @ price`) repeated within 10 bars; no (type,id) on ≥ 4 of 5 consecutive bars. APEX sends all its classes through one `alert()` call: its text is split into lines, each class is held to the same limits, and a line of no known class fails |
| C4 target side | zone integrity; buy-side target never closed through (close > top), sell-side never (close < bottom); a target traded through on bar *i* is not still active on *i+1*; \|price − close\| ≤ 50·max(ATR14, tick) |
| C5 bounds | final drawings and projection plots finite and within [min low − 10 ATR, max high + 10 ATR] of the last 500 bars; drawing counts ≤ caps |
| C6 repaint | prefix run (N − k bars) equals the full run on every common bar (signal plots and alert events), inside the calculation window if the contract declares one |
| C7 real time | confirmed values after replay equal the historical run; confirmed-only events and once-per-bar-close alerts never fire on an unconfirmed tick; live flicker reported |
| C8 scale | tick-size trio: pairwise alert Jaccard ≥ 0.80 and target-side agreement ≥ 90% |
| C9 perf | wall time, bars/s, drawing counts (information only; PineTS time is a relative proxy) |

Sensitivity note (from `selftest.py`): a lookahead that flips a ±1 value at a single bar is caught by one prefix cut only when the
two values differ (about 50% per scenario); continuous values or lookaheads spanning several bars are caught almost surely, and with
46 scenarios carrying a cut (51 with generator 1.2.0) a systematic lookahead is very unlikely to escape every one.

## Contract schema

```json
{
  "probe": "probes/x.pine" | null,         // appended to the script at run time (PineTS only)
  "inputs": {},                             // input overrides by title
  "warmup": 50,
  "always_defined": ["..."], "always_defined_after": {"plot": 14},
  "ranges": {"plot": [lo, hi]},
  "joint_defined": [["plotA", "plotB"]],
  "target": {"price": "...", "side": "...", "top": "...", "bottom": "...", "id": "..."},
  "projection_plots": ["forecast endpoint plot", "..."],
  "signal_plots": ["plots compared by C6 and C7(a)"],
  "confirmed_events": ["0/1 plots that may only be 1 on confirmed bars"],
  "confirmed_plot": "_p confirmed",          // barstate.isconfirmed as 0/1 (C7 emulation-validity check)
  "live_events": ["0/1 plots allowed to change intrabar"], "live_plots": ["..."],
  "calc_window_bars": 5000 | null,
  "max_drawings": {"lines": 500, "boxes": 500, "labels": 500, "polylines": 100}
}
```

For APEX, expose these as `display.data_window` plots in the script itself (side as +1/−1, ids as numbers, events as 0/1), so no
probe is needed and the same plots serve the user's Data Window.

## Result schema (what `run_python_ref.py` and `run_stress.mjs` write)

```json
{ "id": "S01_...", "tag": "...", "n_bars": 1500, "mintick": 0.25,
  "full":   {"ok": true, "ms": 1234, "times": [openTime...], "plots": {"name": [number | null | "Inf" | "-Inf"]},
             "alerts": [{"type": "alert|alertcondition", "id": "...", "message": "...", "freq": "...", "bar": 12, "time": 0}],
             "drawings": {"lines": [{"y1","y2"}], "boxes": [{"top","bottom"}], "labels": [{"y","yloc"}], "polylines": [{"points": [{"price"}]}], "tables": 1},
             "warnings": [{"message": "...", "count": 1, "firstBar": 0}]},
  "prefix": {"ok": true, "bars": 1350, "times": [], "plots": {}, "alerts": []},
  "realtime": {"ticks": [{"bar": 800, "seq": 0, "final": false, "ok": true, "last": {"plots": {}, "alerts": []}, "prev": {...}, "confirmed_last": 0}],
               "post": {"bar": 805, "ok": true, "last": {...}}} }
```

## Limits

- PineTS is an emulator ("experimental" native v6). A pass here does not prove TradingView compiles the script or behaves the same.
  The in-platform items (compile, Profiler, Bar Replay, live alerts, symbol and timeframe change, chart reload) stay NOT RUN until a
  human runs them in TradingView.
- The real-time replay is a fresh run per tick with `Date.now()` pinned inside the partial bar. It reproduces rollback between ticks,
  but the confirming run recomputes the bar as historical, so it cannot see a committed real-time value that differs from what a reload
  computes (developing HTF values, `barstate.isrealtime`/`ishistory` branches, `timenow`, `varip`), nor PineTS's own streaming code
  (R10, 2026-12-04: the planted `devD` control in `controls/r10_planted_controls.pine` passes C7). Lint those constructs statically.
- Higher timeframes are aggregated from the chart series by `../pine/run_pinets.mjs` (session-aware for futures). TradingView's exact
  HTF bar alignment is not verified offline.
- Synthetic scenarios are constructions, not market models; they target code paths, not statistics.

## Changelog

### 2026-12-23: generator 1.3.0 (lower timeframe for the hourly scenarios)

Every hourly scenario now ships `<ID>.lower15.json`: four 15-minute bars for each hourly bar, made from that bar alone (`split_15m`; VALIDATION_PLAN
DEV-102 a). They let `request.security_lower_tf` be tested; they are not market data. All older files are byte-identical, `manifest.json` is not.

### 2026-12-06: generator 1.2.0 (S43b, S48b, S15c-S18c) and harness audit

Written by the harness and stress-suite audit of 2026-12-06. No pre-registered test definition changed: `VALIDATION_PLAN.md`
stays as frozen and no Deviations entry was added (results seen: no).

**Why.** R10 (2026-12-04; check 1 of `r10_e13_checks.py`, E13 report R10.2) showed that S43 does not build what its title said.
No bar prints 20,000.00 before the first wick, so the first wick is the first trade at that price, not a sweep of an existing level,
and each later wick is a lower high, so it takes out no pool at or above 20,000.00. S48 is S43 cut at bar 770 and inherits this.
VALIDATION_PLAN DEV-23 to DEV-28 (entered 2026-12-05T07:57Z with "results seen: no") already fix the remedy: S01-S50 stay
byte-identical, S43 and S48 stay for parity only, and generator 1.2.0 adds S43b (a planted pool swept repeatedly) and S48b (S43b cut
at a wick bar whose ticks cross the planted level). Rebuilding S43 and S48 in place would change data that VP-0b, VP-0d, the E13
baseline and the plan pin by hash, so this entry follows the DEV entries instead. The plan's §4.1 also places S15c-S18c in generator
1.2.0; they are added now so that one generator version and one VP-0d re-run cover both.

**`make_stress.py` 1.1.0 → 1.2.0**

- New `S43b_planted_sweep_synth` (2,600 bars, NQ preset, tick 0.25, seed 1443; L = 20,000.00, a = 50 points). A 1,040-bar preamble
  stays at least 2·a below L, so the pool forms after APEX's 513-bar warm-up. Three bars then print exactly 20,000.00 (bars 1064,
  1121, 1181; strict pivots of strength ≥ 10, measured 56, 56, 59) and no other bar reaches L before the first wick. Twelve wicks
  follow (first trade-through bar 1242; overshoots 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1, 1 ticks); each opens and closes below L and no
  wick after the first makes a new high, so the first wick is the only trade-through of the pool and the other eleven re-trade a
  dead key. Between events price stays
  within 2.6·a of L (measured 122.75 points), well inside the registry's 15·atrE ejection distance. Acceptance: closes above L from
  bar 2028 for 14 bars (third close at 2030; lowest close after acceptance 20,000.50), then a trend away to L + 12·a. The generator
  asserts each of these properties and records them in `events`. Some wicks also take out minor 3x3 pivots below L
  (`events.minor_pivot_takeouts_3x3`); those are other keys.
- New `S48b_realtime_planted_cross_synth` (1,243 bars): S43b's bars 0-1242, with the last bar (the first wick) replayed in 8 ticks
  whose closes are L − 2t, L, L − 1t, L + 1t, L − 1t, L + 2t, L − 3t and the final close. Tick 1 reaches 20,000.00 exactly (equality,
  not a trade-through: ∞#40), tick 3 is the first trade above it, and the bar closes below L. Asserted.
- New `S15c`-`S18c` `_vol_control_real`: the 1,500 NQ 1h bars of S15-S18 with the original volume (X-VOLINV controls, VALIDATION_PLAN
  §4.1). Their spec tag is deliberately not a "∞#" or §21 tag, so they add no catalogue coverage.
- S43 and S48: data unchanged. Title, spec tags, purpose, notes and `expect` now say what they build and mark them as parity only for
  ∞#24/25/27/41 and the §21 repeated-sweep item (S43) and for ∞#25 and ∞#40 (S48).
- `EXPECT` is looked up by the id before the first `_` (it was `id[:3]`, which would have given S43b the S43 entries).

**`r10_e13_checks.py`:** the same lookup fix (line 94). Its output is unchanged; the S43 findings reproduce.

**Hashes (sha256).** `make_stress.py` `6152d067…` → `3a6671e5…`; `out/manifest.json` `80ded0e1…` (1.1.0, kept as
`out/manifest_1.1.0_20261203T100704Z.json`) → `997e3bda…` (1.2.0, 56 scenarios). `out/` was regenerated with
`--only S15c,S16c,S17c,S18c,S43,S48`, which wrote 14 new files and left every existing file byte-identical. `VP0_CONTROLS.md` §2.3 and the
E13 report's §1 keep the 1.1.0 hashes as the record of 2026-12-04; both now carry a dated 2026-12-06 note (the VP0_CONTROLS
addendum gives the 1.2.0 hashes in full).

**Verification (2026-12-06)**

- S01-S50: a full 1.2.0 generation in a scratch directory gives all 106 data, tick and lower-timeframe files byte-identical to the
  1.1.0 generation, and the `out/` hashes before and after the in-place regeneration agree.
- VP-0d re-run on 1.2.0: `selftest.py` SELFTEST PASS, 13/13 planted defects detected and the clean model passes C1, C2, C4-C8; the
  output is line for line the 2026-12-04 VP-0d log (C8 clean pairs S33/S34 1.0/1.0, S33/S35 0.9941/0.9995). Pine positive controls
  (`controls/r10_planted_controls.pine`, tag `vp0d_r10_gen120`, S01, S41, S47): `leakD` caught by C6 on 17 bars (S01) and 882 bars
  (S41) and by C7 with 5 parity mismatches (S47), the E13 R10 numbers.
- An independent script that reads only the written files (the R10 S43 logic) confirms S43b and S48b: before the first wick only the
  three touches print L; the touches are 3x3 and 10x10 pivots; exactly the 12 wicks trade above L before acceptance and none closes
  at or above it; only the first wick makes a new high; S48b equals S43b's first 1,243 bars and its ticks are as listed above.
- `r10_e13_checks.py` exits 0 on the 1.2.0 manifest.
- Not run yet: S43b and S48b through DOL v2 or APEX. The E13 §8 step 6 regression target stays withdrawn until S43b has been run.

**BTC scenarios and H-9.** OFFLINE_TOOLCHAIN §11 asked for the BTC scenarios (S38-S40, `grid` aggregation) to be re-run after
harness fix H-9 (commit 0217ef8, 2026-12-01 09:35 UTC). The stored `baseline_v2` BTC results were written at 09:55 that day, after
H-9. A re-run under the current harness (tag `baseline_v2_btc_rerun_20261206`) is identical to them in the full and prefix runs, and
`check_stress.py` gives the same verdicts (C3 FAIL; C1, C2, C4, C5, C6 PASS; C7 n/a). The pre-H-9 results of 2026-11-29 differ only
by the later `full.offsets` schema field. This closes OFFLINE_TOOLCHAIN §11 issue 2.

**Harness audit (`../pine/`).** Six commits touched `validate.cjs`, `run_pinets.mjs`, `repaint_test.mjs` and `README.md` from
2026-12-03 to 2026-12-04, all from the R10 red-team review of the toolchain (OFFLINE_TOOLCHAIN §4.5; the commit messages are generic
workflow syncs, so authorship comes from the R10 markers in the code): 232affe, 9496b8c and e3e0eb0 (2026-12-03 10:28 UTC, pass 1:
H-10 coarser `--symbol-data` leak, H-12 empty volume cells, H-14 lint defects), c096979 (2026-12-03 21:20, H-11 alert messages,
H-13 missing control plots), 4942c5a (2026-12-04 09:43, pass 2: H-15 lint false negatives, H-16 wording, R-13 APX5 entries) and
1ffeb99 (2026-12-04 20:14, pass 3: H-17 computing-bar comparison of offset plots, H-18 lints, H-19 CSV loader, H-20 exit code 2).
Each change was read against its §4.5 row; none weakens a check. Re-runs on the current files, which this entry does not change:
`repaint_test.mjs --self-test --with-live` 12/12 on NQ 1h, GC 1h, ES 5m and BTC 1h (data lab, 130,206 bars, `grid` mode), each with
the §4.3 numbers (leak per cut, live mismatches, pivot churn) and 0 computing-bar mismatches for `backHi`, which closes
OFFLINE_TOOLCHAIN §11 issue 11 (T3 after H-17 on all four datasets); `validate.cjs` on
`indicators/dol_engine.pine` 0 errors; `apex/APEX_TESTS/phase5/lint_selftest.sh` PASS; the R10 controls C3 (positive offset: prefix
FAIL through computing-bar mismatches) and C4 (runtime error on unconfirmed ticks: `RESULT: HARNESS ERROR`) behave as §4.5 states.
