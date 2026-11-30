# E14 Pine prototypes: pre-registration

Written before any prototype was coded or run. Its SHA-256 is recorded in the report. If a definition changes after a run, the report lists it as a deviation and gives the reason.

## Common

- **Data:** NQ 1h (`study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv`, UTC, 6,271 bars). Smoke runs also use ES 1h and GC 1h.
- **Tools** (pinned; see `apex/research/OFFLINE_TOOLCHAIN.md`):
  - `apex/validation/pine/validate.cjs`: pinescript-v6-validator 0.4.3 plus the APEX lints APX1-APX5;
  - `tools/pine_parse.sh`: the pynescript syntax parser;
  - `run_pinets.mjs` / `repaint_test.mjs`: PineTS 0.13.1.
- **Static pass:**
  - validator: 0 errors;
  - APX1 and APX3: 0 errors;
  - every APX2 warning fixed;
  - parser: every chunk "OK".
- **Reference parity:** Python references are written from this document, independently of the Pine code. Every plotted debug series is compared on every bar:
  - integers and booleans must match exactly;
  - floats must match to a relative error of at most 1e-9;
  - na must coincide with na.
- **Repaint (prefix):** `--cuts -500,-250,-13`, every plot. PASS means identical. P5 also compares alert events (`--alerts`).
- **Live approximation (P4, P5, P6):** `--mode live`, `fresh` engine, synthetic ticks. Report:
  - confirmed-value mismatches (must be 0);
  - provisional churn;
  - alerts on unconfirmed ticks (must be 0);
  - duplicate alerts per bar (must be 0).
  This is an approximation, not TradingView realtime.
- **CIs:** Wilson 95% (z = 1.96). Overlapping outcomes are autocorrelated, so an effective-n CI is also given (n_eff = n / h for horizon-h errors).

## P1: forward path (polyline)

- **Inputs:**
  - H: int, 20-120, default 60;
  - style: Dotted (default) / Dashed / Solid;
  - width: 2;
  - mode: "Target scenario" (default) / "Zero drift";
  - uncertainty band: off by default; multiplier m = 1.0;
  - xloc: bar_index (default) / bar_time.
- **Demo bias** (placeholder, not a validated signal): sign(C − SMA(C, 50)) gives +1 bull (green), −1 bear (red), 0 neutral (gray).
- **Demo scenario level T:**
  - bull: highest(high, 100)[1] if it is above C, else C + 2·ATR14;
  - bear: lowest(low, 100)[1] if it is below C, else C − 2·ATR14;
  - neutral: C.
- **Path:**
  - p_k = C + (T − C)·(1 − exp(−3k/H)), for k = 0..H;
  - zero drift: p_k = C.
- **Band (placeholder):** p_k ± m·ATR14·√k, drawn as one closed, filled polyline. Phase 5 replaces it with P2 quantiles.
- **Anchor:** the last confirmed bar (its bar_index and close).
- **Draw rule:**
  - draw only when `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)`;
  - rebuild only if the signature (anchor bar, bias, H, mode, T in ticks) changed;
  - delete the old polyline before creating the new one.
- **x-coordinates:**
  - bar_index: anchor + k;
  - bar_time: `time(timeframe.period, bars_back = -k)`, which the docs allow for k = 1..500.
- **Pass:**
  - (a) static pass;
  - (b) full historical run: exactly 1 live polyline (2 with the band), at most 1 label, and a build count of 1;
  - (c) the drawn path has H + 1 points; point 0 = (anchor, C); the last x = anchor + H, at most last bar_index + 500; y at k = H/2 and k = H equal the plotted series "P1 path mid" / "P1 path end" (relative error ≤ 1e-9);
  - (d) prefix test identical; for every prefix run n, the polyline's points equal those recomputed from the full run's plotted series at bar n − 1;
  - (e) informational: whether PineTS supports the bar_time path (`time` with a negative `bars_back`).

## P2: rolling out-of-sample residual quantile buffer (E1 design U3 / U0)

- **Inputs:**
  - horizons h1 = 10, h2 = 30, h3 = 60;
  - window factor c = 33 (W_h = c·h per tercile buffer);
  - conditioning: "Volatility tercile (U3)" (default) / "Pooled (U0)".
- **Forecast:** zero drift, f_s = C_s; scale ATR14_s.
- **Realised error at bar t for horizon h:** z = (C_t − C_{t−h}) / ATR14_{t−h}. Recorded on confirmed bars only, when both values are non-na.
- **Tercile:**
  - pr_s = ta.percentrank(ATR14/close, 500);
  - g_s = 0 if pr_s < 100/3, 1 if pr_s < 200/3, else 2; na if pr_s is na;
  - in U0, g ≡ 0.
- **Buffers:**
  - per (h, g), a chronological ring of capacity W_h plus a sorted mirror;
  - z is pushed into buffer (h, g_{t−h}), the origin's tercile;
  - when the ring is full, the oldest value is evicted from both the ring and the mirror.
- **Quantile:** the Hazen position, the formula PineTS documents as TradingView's `array.percentile_linear_interpolation`:
  - k = p·n/100 − 0.5;
  - k ≤ 0 gives v[0]; k ≥ n − 1 gives v[n−1];
  - otherwise linear interpolation between v[floor k] and v[floor k + 1].
- **Order within a bar:**
  1. coverage check;
  2. push;
  3. current quantiles for g_t.
- **Outputs per h:**
  - q10, q50, q90 in z units, from the current tercile's buffer;
  - n, the size of that buffer;
  - the gate: 0 if n/h < 10, 1 if 10 ≤ n/h < 25, 2 if n/h ≥ 25 (E1 §11.5);
  - cumulative coverage counts.
- **Coverage (out of sample):** at bar t, the realised z is inside if q10_{t−h} ≤ z ≤ q90_{t−h}, using the quantiles plotted at the origin bar. It is counted only if gate_{t−h} ≥ 1.
- **Builtin check** (input "verify builtin", on for the test run): `array.percentile_linear_interpolation` on the current ring, compared with the sorted mirror. The max absolute difference is plotted.
- **Pass:**
  - static pass;
  - Python parity on q10/q50/q90, n, gate and the coverage counts for all 3 horizons;
  - builtin difference = 0 on every bar;
  - prefix identical.
- **Reported, not pass/fail:** coverage of [q10, q90] per h with Wilson CIs, naive and n_eff = n/h. E1's expectation is 0.75-0.80.

## P3: online calibration (Beta-Binomial per distance bucket)

- **Demo levels** at confirmed bar t:
  - U = highest(high, 50)[1] and D = lowest(low, 50)[1];
  - d_up = (U − C)/ATR14 and d_dn = (C − D)/ATR14.
- **Issue rule:**
  - a side issues a probe if 0.3 ≤ d < 6;
  - bucket edges are 0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6 ATR (buckets 0-6, E4 §6);
  - sides are pooled; at most one probe per side per bar.
- **Resolution** (H = 20 by default):
  - for t < j ≤ t + H, an up probe succeeds if high_j ≥ U, a down probe if low_j ≤ D;
  - if bar t + H is reached without a hit, the probe fails;
  - updates happen only at resolution, on confirmed bars;
  - the pending queue is bounded (at most 2(H + 1)).
- **Prior:** p0(d) = 2Φ(−d / (0.625·√H)) (E4 R2's Brownian reflection prior), with Φ from Abramowitz-Stegun 26.2.17.
- **Per bucket:**
  - n_b = resolved probes;
  - K_b = successes;
  - E_b = Σ p0(d_i) over the resolved probes.
- **Estimate:**
  - p̂(d) = clamp(p0(d) + (K_b − E_b)/(m + n_b), 0, 1), with m = 50;
  - this is the Beta-Binomial posterior mean with prior Beta(m·p0, m·(1 − p0)), generalised to a distance-specific p0.
- **Wilson** on K_b/n_b: centre (K + z²/2)/(n + z²), half-width z·√(K(n−K)/n + z²/4)/(n + z²).
- **Gate** (show "probability" rather than "Draw Score"): n_b ≥ N_min = 150, hw ≤ W = 0.10, and distinct issue bars with a resolved probe ≥ 500.
- **Current target:** the side with the smaller valid d. Outputs: its bucket, p̂, p0 and the gate flag.
- **Pass:**
  - static pass;
  - Python parity on n_b, K_b, E_b (7 buckets each), the gate and the current-target outputs;
  - queue maximum ≤ 2(H + 1);
  - prefix identical.
- **Reported:** per-bucket hit rate with Wilson CI vs p0 at the bucket midpoint, and the share of bars with the gate open.

## P4: hysteresis regime state machine

- **Signal:** p_t = ta.percentrank(ATR14, 500).
- **Classifier:** E4's `classify` (e4lib.py), with Hys-B defaults: enter C ≤ 15 and leave > 35; enter E ≥ 85 and leave < 65; dwell 10.
  - A switch resets the dwell counter to 0. While it is below `dwell` the counter increments and no switch is allowed.
  - C ↔ E jumps are allowed.
  - When p is na, the state holds and the counter does not move.
  - Updates happen on confirmed bars only.
- **Outputs:**
  - state (−1 undefined, 0 COMPRESSED, 1 NORMAL, 2 EXPANDED);
  - the dwell counter;
  - the raw 20/80 state, with no hysteresis.
- **Pass:**
  - static pass;
  - Python parity: state, raw state and counter exact on every bar, using an independent percentrank and E4's own `classify`;
  - prefix identical;
  - live: 0 confirmed mismatches and 0 state churn on unconfirmed ticks.
- **Reported:** switches per 1,000 bars and mean dwell, Hys-B vs raw.

## P5: signal/alert discipline

- **Demo score** (placeholder, not a validated signal): s = (C − EMA20)/ATR14.
- **Modes:**
  - FAST: thresholds 0.5 / 1.5, K = 1;
  - BALANCED (default): 1.0 / 2.0, K = 3.
- **Raw state:** +2 if s ≥ strong; +1 if s ≥ normal; −2 if s ≤ −strong; −1 if s ≤ −normal; else 0.
- **Published state P:** changes to r when r has held for K consecutive confirmed bars and r ≠ P. Neutral obeys the same rule.
- **Alerts:**
  - one `alert(msg, alert.freq_once_per_bar_close)` per confirmed bar on which P changes;
  - `alertcondition` for each transition kind.
- **Labels:**
  - one per transition into a non-neutral state;
  - at most Lmax = 20 alive, the oldest deleted explicitly;
  - `max_labels_count` is set above Lmax, so garbage collection never acts.
- **Pass:**
  - static pass;
  - Python parity on r and P;
  - `alert()` events (mode all) = the number of P transitions, at most one per bar;
  - prefix identical, including alerts;
  - live: 0 alerts on unconfirmed ticks, 0 duplicates, 0 confirmed mismatches;
  - labels alive = min(Lmax, the number of non-neutral transitions).

## P6: safe HTF request

- **Confirmed tuple:** `[cH, cL, cC, cT] = request.security(syminfo.tickerid, htf, [high[1], low[1], close[1], time[1]], lookahead = barmerge.lookahead_on)`, with htf = "D" by default.
- **Guard:** if timeframe.in_seconds(htf) ≤ timeframe.in_seconds(), the HTF is disabled (no request at or below the chart TF; the outputs are na).
- **Provisional developing bar**, local: reset on timeframe.change(htf), then running max/min/last.
- **Early-final:** on a confirmed bar with time_close == time_close(htf), the developing values are final.
- **Status code:**
  - 0 = provisional;
  - 1 = confirmed via [1];
  - 2 = final at the HTF close.
- **Consistency check:** on the first chart bar of a new HTF period, (cH, cL, cC) must equal the developing (H, L, C) of the previous chart bar. Count mismatches.
- **Reference symbol:** `[rC, rT] = request.security(refSym, htf, [close[1], time[1]], lookahead = barmerge.lookahead_on, ignore_invalid_symbol = true)`.
  - refOk = not na(rC);
  - when the reference is unavailable, the intermarket feature weight is 0 and the status reads "n/a".
- **Pass:**
  - static pass;
  - prefix identical on the confirmed outputs;
  - consistency mismatches = 0, or each one explained by the data;
  - runs with ES data available give refOk = 1 after warm-up;
  - without ES data (empty provider) the script continues with refOk = 0;
  - with a throwing provider and ignore = true, the script continues with refOk = 0;
  - a control variant with ignore = false must halt in PineTS;
  - live: 0 confirmed mismatches on the confirmed outputs (the provisional outputs are expected to churn and are reported).

## Addendum A (2026-11-29, written before any P2/P3/P4/P5/P6 run; P1 had already run)

1. **Percentrank warm-up (P2, P4).** In PineTS 0.13.1 (source `ta/methods/percentrank.ts`, which claims TradingView parity), `ta.percentrank` returns na only while bar_index < length. After that, na window entries count as "not ≤" while the divisor stays `length`, so values are biased low until the window is free of na. E4's `pct_rank` returns na instead. Both prototypes therefore treat the percentrank as valid only when `bar_index >= 500 + 14 − 1` (every value in the 500-bar window has a valid ATR14). This makes the result independent of how na is handled. The Python references apply the same guard.
2. **PineTS rounds** values to 10 decimals (`Context.precision`). The P2 builtin-vs-mirror check therefore passes at |diff| ≤ 1e-9 (the common float rule) instead of exactly 0, and the report states which one held.

## Addendum B (2026-11-30, resume session; written before any P4/P5/P6 run, after the P1-P3 runs listed in the report)

The first session was stopped by a usage limit after the P1 test and the P2/P3 parity runs. These points fill gaps the main text left open. None of them changes a P1-P3 definition.

1. **P4 details.**
   - Plots: "P4 pr" (the guarded percentrank), "P4 state", "P4 dwell", "P4 raw", "P4 switches".
   - Raw state = E4 `classify(raw=True)` with lo = 20, hi = 80: 0 if p < 20, 2 if p > 80, else 1; −1 when p is na.
   - Live: two windows of 6 replayed bars (4 synthetic ticks + the close update each). One window ends at the data's end; the other ends 3 bars after a Hys-B switch found in the full historical run, so that a switch happens on a replayed bar.
   - Switch statistics come from the Pine output: switches per 1,000 valid bars, and the mean length of completed runs (the first and the last run are excluded because they are censored). They are descriptive, so no CI.
2. **P5 details.**
   - When s is na, r = 0.
   - The run counter changes on confirmed bars only: run = 1 if r differs from the previous confirmed bar's r (or there is none), else run + 1.
   - P starts at 0 (NEUTRAL).
   - Plots: "P5 score", "P5 raw", "P5 run", "P5 state", "P5 changed", "P5 transitions" (cumulative), "P5 labels alive".
   - Live: windows whose replayed bars contain a P transition: two in BALANCED and two in FAST, each ending 2 bars after a transition found in the full run, plus the data's last 6 bars in BALANCED.
   - A duplicate is more than one `alert()` event on the same bar across all of that bar's ticks.
3. **P6 details.**
   - `ignore_invalid_symbol` is an `input.bool` (default true). Its documented qualifier is "input bool", so the control variant is an input change, not a second file.
   - Status = 2 when the developing bar is final, else 0. The confirmed tuple is reported separately as "P6 conf ok" (status 1 when cC is not na).
   - Consistency tolerance: half a tick. It is checked only when the previous period was built from its own first bar.
   - The "throwing provider" makes `getMarketData` and `getSymbolInfo` throw for every ticker except the chart's.
   - HTF guard runs: htf = "60" on a 60-minute chart must give "P6 htf enabled" = 0 and na outputs. htf = "240" is also run, as a smoke run.
   - Informational probe: "P6 htf close" (`time_close(htf)`) against the expected daily close of the CME session.
4. **Prefix tests for P2-P6:** `repaint_test.mjs --mode prefix --cuts -500,-250,-13` on every plot (P5 with `--alerts`), default inputs. The harness self-test (its known-bad and known-good controls) is run once on the same NQ 1h file, to show that the prefix test can fail on this dataset.
5. **Static pass for P1-P6** is re-run in this session, for both the validator and the parser, and the full outputs are saved in `out/static/`.
