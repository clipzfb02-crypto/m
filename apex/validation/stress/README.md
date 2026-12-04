# APEX red-team stress suite (E13)

A reusable stress-test suite for spec §21 (red-team testing) and the APEX ∞ Part XXI data, structure and Pine tests.
It runs the same scenarios through **PineTS** (the Pine script) and through a **Python reference**, and judges both
with **one** implementation of the pre-registered checks.

Results and data live in `out/` (git-ignored; regenerate with the commands below). The experiment report is
`apex/research/experiments/E13_stress_suite.md`.

## Files

| File | Role |
|---|---|
| `make_stress.py` | Generates the 50 scenarios (real CME/BTC segments and seeded synthetic series) as PineTS JSON and CSV, plus `out/manifest.json` (purpose, expected behaviour, provenance, events and applicable checks per scenario). Standard library only; data files byte-identical on re-run (verified 2026-12-03 with generator 1.1.0: all 50 data, tick and lower-timeframe files equal to the previous generation). |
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
| `r10_e13_checks.py` | R10 red-team checks (2026-12-04): re-derives the R10 corrections to the E13 report from `out/` (S43 is not a repeated sweep of one level, the S42 re-announcement spacing, the S49 stale iFVG box, the S02 PoT gap, the C8 rounding cause); `--write-exact-trio DIR` writes an exact integer-tick trio and `--exact-trio RESULTS MANIFEST` judges it with the unchanged C8 code. |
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

## Scenarios

50 scenarios in six groups (full catalogue with events in the report):

- **A, volatility and price action:** low volatility, a 400-bar flat line, x10/x30 volatility shocks, the real April 2025 NQ
  tariff crash, gaps of 3-40 ATR, wick spikes and a bad print, the real 490-point NQ 1-minute bar, OU chop, strong up and
  down trends, V and inverted-V reversal days, and a construction where the daily trend is up and every intraday leg is down.
- **B, sessions and data quality:** real holiday sessions, a thin 1-minute tape with missing minutes, volume all 0, all na,
  partly na, and spiked, 12/50/150-bar histories, real CL data holes of 23 and 10 days, real NQ and ES roll steps (including the
  mid-week ES switch), real GC interleaved back-month prints, synthetic rolls, 1-minute overnight sessions, GC and CL, and the real US
  and EU DST weeks (1h autumn, 1-minute US spring, 5-minute US and EU spring).
- **C, tick size, asset class, timeframe:** one normalised path rendered at 0.00001/0.25/1.0 ticks (the scale trio, C8), ATR about
  one tick, FX with the FX preset, BTC 24/7, weekly and daily BTC (with a 60-minute lower series), and 1-minute NQ.
- **D, structure:** 27 swing highs at exactly 101.00 and 27 lows at exactly 100.00, twelve 1-4 tick sweeps of 20,000.00 then
  acceptance, stacked overlapping bull/bear FVGs, and 20,000-bar real 1-minute and object-maximising synthetic series.
- **E, real time:** the last 6 bars of a real series replayed 8 ticks each, and a bar whose close crosses a swept level back and forth.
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
| C3 alerts | no (type,id) twice on one bar; no level alert (`kind: … @ price`) repeated within 10 bars; no (type,id) on ≥ 4 of 5 consecutive bars |
| C4 target side | zone integrity; buy-side target never closed through (close > top), sell-side never (close < bottom); a target traded through on bar *i* is not still active on *i+1*; \|price − close\| ≤ 50·max(ATR14, tick) |
| C5 bounds | final drawings and projection plots finite and within [min low − 10 ATR, max high + 10 ATR] of the last 500 bars; drawing counts ≤ caps |
| C6 repaint | prefix run (N − k bars) equals the full run on every common bar (signal plots and alert events), inside the calculation window if the contract declares one |
| C7 real time | confirmed values after replay equal the historical run; confirmed-only events and once-per-bar-close alerts never fire on an unconfirmed tick; live flicker reported |
| C8 scale | tick-size trio: pairwise alert Jaccard ≥ 0.80 and target-side agreement ≥ 90% |
| C9 perf | wall time, bars/s, drawing counts (information only; PineTS time is a relative proxy) |

Sensitivity note (from `selftest.py`): a lookahead that flips a ±1 value at a single bar is caught by one prefix cut only when the
two values differ (about 50% per scenario); continuous values or lookaheads spanning several bars are caught almost surely, and with
46 scenarios carrying a cut a systematic lookahead is very unlikely to escape every one.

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
