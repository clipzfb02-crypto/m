# APEX Pine v6 research prototypes (E14)

Six small, separate indicators. Each one tests a single mechanism that APEX Phase 5 needs.

- **They are research code, not production code.** The demo signals inside them (SMA bias, EMA score, prior 50-bar extremes) are placeholders, not validated signals.
- **Full report:** [`../experiments/E14_pine_prototypes.md`](../experiments/E14_pine_prototypes.md). It covers the method, every number, the controls, and what could not be run.
- **Pre-registration:** `apex/validation/python/experiments/E14_pine_prototypes/PREREG.md`, plus Addenda A and B.
- **Test drivers:** in the same folder, with results in `out/`. That folder is git-ignored and can be regenerated.

None of this was compiled on TradingView. No TradingView compiler or runtime is reachable from here, so **the TradingView compile is NOT RUN for all six files**. Everything below comes from offline tools:

- the `pinescript-v6-validator` 0.4.3 static checker plus the APEX lints;
- the pynescript syntax parser;
- the PineTS 0.13.1 runtime on real CME NQ 1h data (6,271 bars, 2025-03-21 → 2026-04-15).

Session 3 (2026-11-30) re-checked everything after a usage-limit stop:
- the script hashes are unchanged;
- the headline numbers, recomputed from the raw run files, match;
- the missing P6 parse was run;
- the validator, the full prefix suite (with the harness self-test and the leak control) and the P6 test were re-run on the newest shared harness, and every verdict and count was identical (report Part A).

**R10 red-team verification (2026-12-04).** An independent verifier re-ran everything on the harness as it stood that day:
- the validator, the parser, every PineTS run, the parity, the P1/P4/P5/P6 drivers, the prefix suite and the start-point spot checks;
- a separate Python recomputation of every headline number from the CSV.

Every verdict and count reproduced; the raw run outputs are identical value for value. R10 made four corrections:
- one wrong sentence about the n_eff CI (above);
- the far-bucket prior ratio, which is about 1.9-2.9×, not 2-3×;
- the parity-register IDs;
- a precision note on the synthetic ticks.

It added four exploratory findings:
- the P3 label is an unlabelled live preview;
- P2 and P3 pass a live approximation E14 had not run;
- the 240 prefix test is exercised at only 2 of its 3 cuts;
- the two effective-n options for P3 differ 4-8×.

Details are in the report, section "Red-team verification (R10)".

## What each file does and what passed

| File | Mechanism | Validator | Parser | PineTS on NQ 1h | Prefix repaint test |
|---|---|---|---|---|---|
| `P1_forward_path.pine` | One dotted/dashed `polyline` of H+1 points (H 20-120, default 60), green bull / red bear, drawn into the future from the last **confirmed** bar. Rebuilt only on the last bar when its signature changes. Optional band (one closed polyline). | 0 errors, 0 warnings | 34/34 chunks OK | Runs. 1 polyline (2 with the band) + 1 label; 1 build per load. Drawn points equal the formula (max rel. error 2e-15) | IDENTICAL at 3 cuts; the drawing of each prefix run equals the full-run recompute |
| `P2_residual_quantiles.pine` | Zero-drift forecast errors in ATR units, realised h bars later. Kept in a bounded ring per horizon (10/30/60) × volatility tercile, with a sorted mirror, so q10/q50/q90 cost O(1). Out-of-sample coverage self-check. | 0 / 0 | 49/49 OK | Runs. Python parity 0 mismatches on 22 series × 6,271 bars (U3 and U0). Builtin `array.percentile_linear_interpolation` vs explicit Hazen formula: max \|diff\| 1e-10 (PineTS rounding) | IDENTICAL |
| `P3_online_calibration.pine` | Beta-Binomial (prior strength m) per distance bucket. Updated only when a probe resolves (touch within H, or expiry). Wilson CI. Shows "P(touch) %" only when n ≥ N_min and half-width ≤ W, otherwise "Draw Score". | 0 / 0 | 75/75 OK | Runs. Parity 0 mismatches on 30 series. Pending queue max 40 ≤ bound 42 | IDENTICAL |
| `P4_regime_hysteresis.pine` | ATR14 percentile over 500 bars. COMPRESSED/NORMAL/EXPANDED with enter/exit thresholds (15/35, 85/65) and a 10-bar minimum dwell (E4 Hys-B). Confirmed bars only. | 0 / 0 | 31/31 OK | Runs. Parity with E4's own `classify()`: 0 mismatches. Live approximation: 0 intrabar state churn | IDENTICAL |
| `P5_signal_alerts.pine` | STRONG BUY / BUY / NEUTRAL / SELL / STRONG SELL with K-bar persistence. One `alert(…, alert.freq_once_per_bar_close)` per transition, plus 5 `alertcondition`s. At most 20 labels alive, the oldest deleted explicitly. | 0 / 0 (2 info: alert APIs) | 36/36 OK | Runs. Parity 0 mismatches. Alerts = transitions (529 BALANCED, 2,053 FAST), 1 per bar. Live: 0 alerts on unconfirmed ticks, 0 duplicates | IDENTICAL, including alerts |
| `P6_safe_htf.pine` | One tuple `request.security(…, [high[1], low[1], close[1], time[1]], lookahead_on)`. Guard against an HTF at or below the chart's. Local developing bar flagged provisional. Reference symbol with `ignore_invalid_symbol` → weight 0, "n/a". | 0 / 0 | 53/53 OK | Runs. D: 275 consistency checks, 0 mismatches. A missing or throwing reference symbol: the script continues, other outputs unchanged. Control with ignore = false halts | IDENTICAL (D, and 240 with HTF-time detection) |

Every count above is "chunks parsed OK / chunks". No chunk failed in any file (report Part C.7).

## API constraints found (docs + offline probes)

- **Future x-coordinates.**
  - `xloc.bar_index` drawings reach at most **500 bars into the future** (`writing_scripts/limitations.md`, "Maximum bars forward") and 10,000 bars into the past.
  - `time()` / `time_close()` with `bars_back = -1…-500` return the *expected* time of a future bar (`reference/time.md`). **PineTS returns na for every negative `bars_back`**, so a `xloc.bar_time` path cannot be tested offline (60 of 61 points had no time). Use `xloc.bar_index` for the path.
- **Polylines.**
  - At most 100 per script, each with up to 10,000 points.
  - The namespace has only `new`, `delete` and `all`, with **no setters**. Every change is a delete + new, so rebuild only when a signature changes.
- **Labels, lines and boxes:** 500 IDs at most (about 50 by default), after which garbage collection deletes the oldest. P5 deletes the oldest label itself and stays under `max_labels_count`.
- **Alerts.**
  - `alert.freq_once_per_bar_close` fires only when a realtime bar closes (`concepts/alerts.md`). PineTS applies the same gate.
  - `alertcondition()` has **no frequency argument**, and PineTS fires it on unconfirmed ticks. Only the script's own `barstate.isconfirmed` gate keeps it from firing intrabar. The ungated control fired 10 events on unconfirmed ticks and duplicated on 3 bars; the gated script fired 0.
- **`time_close(htf)`:** PineTS returns the **HTF bar's open**, not its close (274 of 276 session ends). The "developing bar is final" status (P6 status 2) therefore cannot be tested offline.
- **`timeframe.change("240")`:** in PineTS this fires on a UTC 4-hour grid, while the harness builds CME 4-hour bars from the 17:00 CT session open. The local developing bar and the confirmed tuple then describe different bars: 1,693 of 1,699 checks disagree. Detecting the new period from the request's own `time[1]` gives 0 of 1,634. TradingView's own 4-hour anchor for CME is unverified.
- **`ignore_invalid_symbol`:** it is an *input bool*.
  - With `true`, a throwing provider gives na and the script continues.
  - With `false`, the script halts, as documented.
  - An *empty* series gives na and does not halt, even with `false`.
- **`array.percentile_linear_interpolation`:** TradingView does not document its interpolation rule. PineTS uses the Hazen position. The prototypes use an explicit formula, so they do not depend on the builtin.
- **`chart.point` constructors.** `from_index` fills only the index and `from_time` only the time; `polyline.new` reads only the field its `xloc` names. P1 uses `chart.point.new(time, index, price)` so that the xloc input can switch. With `xloc.bar_index` the result is the same as with `from_index`.
- **v6 integer division:** `int / int` that does not divide evenly always gives a fraction, whatever the qualifiers (v6 migration guide). P3's Wilson `k*(n−k)/n` is therefore float on TradingView, as it is offline. Use `int()` wherever truncation is intended.
- **History buffers.** TradingView sizes each `[]` buffer from the offsets used on the first 244 bars (`errors/RE10143.md`).
  - P2's input offsets are constant from bar 0, so they are covered.
  - An offset that can grow after load needs `max_bars_back()`.
- **Possible compiler warning:** CW10003 ("should be called on each calculation") may appear for the `time(…, bars_back = -k)` call inside P1's build loop. Whether it does is unknown offline, and it would be a warning, not an error. The official docs use the same pattern (a `time(…, bars_back = -i)` call in a `for` loop under `if barstate.islast`), so the risk is low (R10). Every other history-dependent call in P1-P6 is at global scope. The full desk review is in report Part E.4.
- **Live preview in P3 (R10, spec §19.1).** P3's last-bar label is computed from the unconfirmed close. In the R10 tick replay, its text changed within the bar on 11 of 12 bars and switched between "P(touch …)" and "Draw Score" on 4. Phase 5 must label such a value as live, or compute it from the last confirmed bar.
- **The static layer is weak.**
  - What it caught:
    - the validator, an unknown builtin and a missing required argument;
    - the parser, an unclosed parenthesis (which the validator missed);
    - the APX3 lint, a `lookahead_on` tuple without `[1]`.
  - What it missed: neither the validator nor the parser caught an **undeclared identifier** or a **string + bool type error**.
  - PineTS caught only the undeclared identifier.

A TradingView compile stays mandatory before release.

## Recommendations for Phase 5

1. **Forward path.**
   - Draw ONE `polyline` with `xloc.bar_index`, anchored at the last confirmed bar.
   - Build it only when `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` is true and its signature changed.
   - Label it a *scenario*, not a forecast: E1 found no drift that beats a random walk.
   - Replace the placeholder band with P2's quantiles, interpolated across horizons in √k, and draw it as ONE closed polyline.
   - P1's exponential "Target scenario" shape is a placeholder. APEX ∞ §16.3 forbids a path that simply connects price to the strongest level, so the path's values must come from the forecasting specification.
   - Delete the path when its scenario is invalidated (§16.4).
2. **Uncertainty.**
   - Read the forecast back from Pine's own history (`close[h]`, `atr[h]`, `g[h]`); no pending queue is needed.
   - Keep a ring plus sorted mirror per (horizon, tercile), with W = 33·h.
   - Gate the band on n_eff = n/h.
   - On NQ 1h, OOS coverage of the nominal 80% band was 77.3% (h = 10), 75.9% (h = 30) and 73.5% (h = 60). With n_eff, all three CIs include 0.80; h = 10's only just (upper end 0.806). *(R10 correction: this line used to say that h = 10's CI excluded 0.80.)*
3. **Probability label.**
   - The P3 mechanics work, but **a Wilson gate on the raw probe count is not honest.** Probes from consecutive bars overlap. The gate opened on 73.8% of bars with the naive n and on 2.1% with n_eff = n/H.
   - Phase 5 must compute the gate's CI on an effective n (or on distinct levels), together with E4's ECE and minimum-n rules.
   - The Brownian prior underestimated far-bucket touch rates on the demo levels (bucket 3.5-5 ATR: 0.254 observed vs 0.136 prior). Ship the prior together with the learned shift, as E4 recommends.
4. **Regime.**
   - Use P4 as written: confirmed-only `var` state, E4 Hys-B.
   - It halves the switch rate (32.5 vs 67.9 per 1,000 bars, minimum run 11 bars).
   - Feed the continuous percentile, not the label, into the maths.
5. **Signals and alerts.**
   - Keep state changes, `alert()` and `alertcondition()` behind `barstate.isconfirmed`.
   - Use `alert.freq_once_per_bar_close`.
   - Recycle labels explicitly.
   - K = 3 persistence cut the published flips from 1,673 raw to 529 (−68%).
6. **HTF.**
   - Use one tuple with `[1]` + `lookahead_on`, guarded by `timeframe.in_seconds`.
   - Derive the developing bar's period start from the request's own `time[1]`, not from `timeframe.change`.
   - Never let logic depend on the "final" flag, because `time_close(htf)` cannot be tested offline.
   - For a reference symbol, use `ignore_invalid_symbol = true` with weight 0 and hold the last valid value through a single-bar na. One NQ bar at 16:00 CT had no ES counterpart and dropped refOk for one bar.
7. **Reload parity.** Learned state depends on where the chart starts.
   - In the start-point test, P2's h = 60 quantiles did not converge within 6,271 bars after a later start, and P3's cumulative counts never converge.
   - P4's state converged after 524 bars and P5's after about 40.
   - Bound every learning window (the last N outcomes) and show n beside every learned number.
8. **Before release:**
   - a TradingView compile of every module;
   - Bar Replay;
   - a realtime alert test.

All three are NOT RUN here.
