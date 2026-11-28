# E17 · Forecast behaviour across horizons, per target; transfer danger; invalidation rules; path components

Role: R8 forecasting researcher. Key: `E17_horizons_targets`. Spec: Part VIII §16-16.4, Part IX §17, Part XIX §27.2, Part XX §28.
Code: `apex/validation/python/experiments/E17_horizons_targets/` (outputs in `out/`, git-ignored).
Python: `$SP/venv_E17_horizons_targets` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, numba 0.68.1).

Status: PRE-REGISTRATION (Part A) written 2026-11-28, before any label, outcome, forecast or metric of this
experiment was computed. Only data-structure QC had been run (bar counts, spans, segment and bad-bar counts, the GC
integrity counts below). The SHA-256 of Part A is stored with a UTC timestamp in `out/prereg.sha256` before the first
outcome run. Results go in Part B; any change from Part A is listed in Part C with both versions.

---

## Part A · PRE-REGISTRATION (frozen)

### A0. Questions and prior

Q1. For each of the six separate targets of spec §16.2, how do out-of-sample skill (vs the appropriate baseline) and
calibration change with the horizon H ∈ {5, 10, 20, 40, 60, 80, 100, 120} bars?
Q2. How badly is a 5-bar calibration miscalibrated when it is applied at 60 bars (spec §16.1: "never transfer")?
Q3. Do scenarios invalidated by the §16.4 rules perform worse afterwards than still-valid scenarios, beyond what the
new geometry implies, so that withdrawing the displayed scenario is justified?
Q4. Do a Kalman local-trend filter or a regime-conditioned drift improve the path over the zero-drift random walk
(the E1 winner) and over rolling regression?
Q5. Defaults per trading style (Scalping, Day, Swing): horizon range, uncertainty bands by horizon, invalidation rules.

Prior evidence (cited, not re-tested here): E1 (0/99 path methods beat the zero-drift RW at H = 20/60/120; regression
extrapolation 7-118% worse; vol-tercile empirical bands U3 calibrate on CME); E3 (distance in ATR + vol regime carry
the touch information; factors neutral; geometry explains races); E4 (Hys-B ATR-percentile regime; blended unit;
TOD seasonality dominates 5m state information); E15 (ML ≈ heuristics; no direction skill); E16 (setups ≈ random
entries before costs, negative after).

Prior expectation (stated before running): direction skill ≈ 0 at every H; touch and first-passage models have large
skill vs climatology that comes from distance and grows with H in absolute Brier terms, with calibration holding at
every H only for per-H fitted surfaces; magnitude skill from vol conditioning is largest at short H and decays with H;
no path component beats the RW; the trade outcome is ≈ the random-entry baseline before costs and negative after,
worst at short H on 1m (costs); a 5-bar touch surface applied at 60 bars under-predicts by tens of pp; invalidated
scenarios reach their target less often in raw terms but not less than geometry implies.

### A1. Data (structure QC only, `out/qc_data.txt`)

| family | style | datasets | source | span | origin stride |
|---|---|---|---|---|---|
| 1m | Scalping | NQL_1m | `$SP/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` (ET bar-end stamps −1 min, back-adjusted) | 2022-12-26 → 2025-12-11 | 5 |
| 1m | Scalping | ES_1m, NQ_1m, YM_1m, RTY_1m | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` (UTC → ET) | 2026-01-20 → 2026-04-15 | 2 |
| 5m | Day | NQL_5m; ES_5m, NQ_5m, YM_5m, RTY_5m | as above, resampled (E15 `e15data`) | as above | 1 |
| 15m | Day | NQL_15m | as above | 2022-12-26 → 2025-12-11 | 1 |
| 1h | Swing | NQL_1h; ES_1h, YM_1h, RTY_1h (E2 guard v2, Panama at 4 rolls); CL_1h (E15 jump/hole guard); BTC_1h | E15 `e15data` | 2022-12 → 2025-12 (NQL); 2025-03-21 → 2026-04-15; 2025-06 → 2026-04 (CL); 2016-01 → 2025-01 (BTC) | 1 |

- The CME 1m loader mirrors `e15data.load_cme5m` without resampling: the 2026-03-15 22:00 UTC equity-index roll is
  Panama-adjusted and marked bad; an open-gap jump > 8 robust σ of 1m open-to-close moves (not at a session reopen)
  marks a bad bar. NQL is already back-adjusted.
- **GC is excluded on every timeframe.** Evidence (`e15data.qc_gc`, recomputed): GC 1h has 128 open gaps > 4 ATR, 67 of
  them jump-and-back; the jump-and-back bars have median volume 4 against a 257 median (63% of them below 5% of the
  median): prints of another contract month interleaved into the series. GC 1min has 220 gaps > 4 ATR and 104
  jump-and-back. A volume rule would remove only part of them and leave unidentified roll shifts, so no repair is
  attempted (same decision as E15).
- **CL is used at 1h only** (its monthly rolls are not identifiable in the 1-minute file, E9/E15).
- The NQL 1-minute file has exactly 1,048,575 data rows (the spreadsheet row limit) and ends mid-session
  (2025-12-11 20:52 ET): it was probably truncated at the end. Earlier data are unaffected.
- Segments and bad bars as in E15: a new segment after a hole (> 80 h CME, > 3 h BTC) and at every roll bar. **No label
  window (t, t+H] may cross a segment boundary or contain a bad bar; no origin on a bad bar.**
- Session day: CME = ET date of (bar open + 6 h); BTC = UTC date.

### A2. Splits, walk-forward, purge

- Per dataset, by origin index after a 600-bar warm-up: DEV = first 70%, **TEST = last 30% (untouched, evaluated once
  after every DEV-based choice is frozen by hash in `out/dev_choices.json`)**.
- Walk-forward on DEV: 4 expanding folds. Fold i ∈ {1..4}: fit on origins in [0, f_i), evaluate on [f_i, f_i + 10%),
  with f_i = 30%, 40%, 50%, 60% of the origin range. "WF-dev" = the 4 evaluation blocks pooled.
- Final model: fit on DEV, evaluate on TEST.
- **Purge:** a training origin s is used only if s + 121 ≤ the first evaluation origin (every training label, up to
  H_max = 120, is realised before evaluation starts). Features use bars ≤ t only, so no further embargo is needed in
  an expanding scheme; 121 bars are dropped between fit and evaluation for every H.
- Models are fitted per dataset on that dataset's own training origins (no pooled fit across datasets, because the
  datasets cover different calendar periods and a pooled fit would leak later periods into earlier tests).
  Family-level results pool the per-dataset out-of-sample predictions.
- Never shuffled. Bootstrap = circular moving-block bootstrap over the ordered list of session days of the family
  (same-day rows of different symbols resampled together), block length L_d = max(2, ceil(1.5·H·minutes_per_bar /
  1380)) days, B = 1000, seed 20261128. CIs are 95% percentile; one-sided p = share of replicates with skill ≤ 0.

### A3. Common definitions (all at the close of origin bar t, bars ≤ t only)

- ATR14, ATR100: Wilder RMA of true range. lvr = ln(ATR14/ATR100). σ-unit for all normalised quantities: ATR14_t.
- Vol percentile p_t = 100·#{previous 500 ATR14 values ≤ ATR14_t}/500 (Pine `ta.percentrank`). Vol tercile:
  p < 33.33 / < 66.67 / else. Vol regime: E4 Hys-B on p (enter C ≤ 15, leave > 35; enter E ≥ 85, leave < 65;
  dwell 10).
- Pivots: length 5 (strict left, non-strict right); a pivot at bar p is usable only from its confirmation bar p+5.
- Structure bias s_t ∈ {+1, −1, 0}: +1 after a close above the most recent confirmed swing high (once per pivot),
  −1 after a close below the most recent confirmed swing low; 0 before the first break.
- Pools: untaken confirmed swing highs/lows (a swing high is taken when a later high exceeds it), plus the prior
  session high/low (taken when exceeded). Stack implementation; the nearest untaken swing high is the most recent one.
- **Scenario at t** (needs s_t ≠ 0): direction s = s_t; **target T** = the nearest untaken pool (swing or prior-session
  extreme) on side s with distance a = |T − C_t|/ATR14_t ∈ [0.25, 8]; **invalidation boundary I** = the nearest
  untaken *swing* pool on side −s with distance b ∈ [0.25, 8]. No scenario if either is missing (abstention, counted).
- Displacement (v2): body ≥ 1.2·ATR14_{t−1} and body/range ≥ 0.6.
- Costs (E16 BASE round trip, charged once): ES 0.615, NQ 0.913, YM 3.15, RTY 0.340, CL 0.026 price units; BTC 12.5 bp.
  Tick: ES/NQ 0.25, YM 1, RTY 0.1, CL 0.01, BTC 0.01.
- Horizons: H ∈ {5, 10, 20, 40, 60, 80, 100, 120} bars, every target. Labels are computed on the same origins for
  every target where the target is defined (directional, magnitude, path: all valid origins; liquidity, first-passage,
  trade: scenario origins).

### A4. Targets, models and baselines (one test family per target)

**T1 Directional.** y = 1{C_{t+H} > C_t}; ties excluded (counted). Probability models fitted per H on training:
D1 climatology (training up-rate) = **baseline**; D2 trend rule P(y | sign(EMA20 − EMA50)); D3 momentum rule
P(y | sign(C_t − C_{t−H})); D4 mean reversion P(y | quintile of (C_t − EMA20)/ATR14, training cuts); D5 structure
bias P(y | s_t); D6 logistic on [m5, m20, m60, s_t, (C−EMA20)/ATR, p_t/100, lvr] with m_L = (C_t − C_{t−L})/(ATR14·√L),
standardised on training, L2 C = 1. Cell rates use add-one smoothing. Metrics: Brier skill score vs D1 (BSS),
log-loss skill, AUC, ECE (10 equal-width bins), calibration slope and intercept (logistic of y on logit p),
CITL = mean(p) − mean(y).

**T2 Liquidity (selected pool touched within H).** y = 1{T touched in (t, t+H]} (high ≥ T for s = +1, low ≤ T for
s = −1). Models: L0 climatology = **baseline**; L1 analytic Brownian touch 2Φ(−a/(σ̂₁√H)), σ̂₁ = training sd of
(C_{u+1} − C_u)/ATR14_u (fitted once, not per H: a horizon-scaling "theory transfer" model); L2 empirical distance
surface per H: training touch rate in 0.25-ATR bins of a, made non-increasing in a by isotonic regression (the APEX
default per E3/E4); L3 logistic per H: logit p = c0 + b1·ln a + b2·(ln a)² + c·lvr (E3 compact). Metrics as T1.

**T3 First passage (target before invalidation, within H).** y = 1 if T is touched at bar τ_T ≤ t+H and τ_T < τ_I
(same-bar ties count as invalidation first). Models: F0 climatology = **baseline**; F1 martingale b/(a+b)
(horizon-blind); F2 analytic finite-horizon Brownian two-barrier probability (zero drift, σ̂₁, absorbing at both
barriers, series solution, per H; no fitting beyond σ̂₁); F3 logistic per H on [logit(b/(a+b)), ln((a+b)/√H), lvr].
Metrics as T1.

**T4 Magnitude.** y = |C_{t+H} − C_t|/ATR14_t. Quantile forecasts τ ∈ {0.1, 0.5, 0.9}: G0 training quantiles per H =
**baseline**; G1 Brownian transfer |N(0, σ̂₁²H)| quantiles (no per-H fit); G2 per-H quantiles within the current vol
tercile; G3 per-H quantiles of |move|/u_t with the blended unit u_t = √(ATR14·ATR100), rescaled to ATR14_t units.
Metrics: pinball loss (mean over τ) and its skill vs G0; coverage of [q10, q90] (nominal 0.80) and of q50 (0.50).

**T5 Path.** Forecast path P̂(k), k = 1..H; error PMAE_H = mean_k |P̂(k) − C_{t+k}|/ATR14_t; terminal MAE_H at k = H.
Methods (E1 winner as baseline):
- P0 zero-drift random walk P̂(k) = C_t = **baseline** (best path method of E1).
- P1 rolling OLS raw: slope of close on bar index over the last 100 bars, anchored at C_t: C_t + k·β100.
- P2 rolling OLS shrunk: C_t + γ_k·k·β100, γ_k = training OLS-through-origin coefficient of (C_{s+k} − C_s) on k·β100,
  bounded to [−1, 1].
- P3 Kalman local linear trend raw: y_t = μ_t + ε (var (r·ATR14_t)²), μ_{t+1} = μ_t + β_t + η (var (q_μ·ATR14_t)²),
  β_{t+1} = β_t + ζ (var (q_β·ATR14_t)²); (r, q_μ, q_β) by Gaussian MLE on the training span (Nelder-Mead on logs);
  P̂(k) = μ_{t|t} + k·β_{t|t}.
- P4 Kalman shrunk: C_t + γ_k·[(μ_{t|t} − C_t) + k·β_{t|t}], γ_k as in P2.
- P5 regime drift raw: C_t + ATR14_t·M_cell(k), M = training mean of (C_{s+k} − C_s)/ATR14_s per cell =
  vol regime (Hys-B: C/N/E) × structure bias (±1), 6 cells; cells with < 300 training origins get 0.
- P6 regime drift shrunk: M_cell(k)·n_eff/(n_eff + 25), n_eff = n_cell/k.
Path uncertainty (calibration of the path target): bands for z_k = (C_{t+k} − C_t)/ATR14_t from training:
U0 per-k quantiles; U3 per-k quantiles within the origin vol tercile (E1 winner); U4 Gaussian ±1.2816·σ̂₁·√k.
Metrics: PMAE and MAE ratio vs P0 (bootstrap CI and one-sided p), pointwise coverage of [q10, q90] averaged over
k = 1..H, the share of paths entirely inside the band, and per-tercile coverage.

**T6 Trade outcome.** The scenario as a trade: enter at O_{t+1}; stop at I (fill at I; a gap through I exits at the
open); target T needs a 1-tick trade-through (fill at T; a gap through exits at the open); same-bar stop and target =
stop first; time exit at C_{t+H}. Invalid fill (O_{t+1} already beyond I or T) skipped and counted. R = PnL / |C_t − I|.
Gross and net (after the A3 costs) reported separately, in R and ATR. Baselines: no trade (0); **matched random
entries** (M = 3 random valid origins t′ of the same dataset and split, same direction, levels copied in ATR units:
T′ = C_t′ + s·a·ATR14_t′, I′ = C_t′ − s·b·ATR14_t′) — edge = netR − mean(netR of matches); the mirror scenario
(direction −s, target = the I side pool, stop = the T side level). Probability forecast of "net > 0": the F3
first-passage probability (shows that a first-passage probability is not a trade-win probability), compared with the
training climatology of net > 0. Non-overlapping greedy subsample (next trade allowed only after the previous exit
horizon) for Sharpe and the Deflated Sharpe Ratio over the 8 horizons × 4 families = 32 trials.

### A5. Transfer danger (Q2)

Fit at H_fit, evaluate at H_eval on TEST, for all 8 × 8 pairs (headline 5 → 60), per family:
- TR-L: the L2 touch surface (ECE, CITL, BSS vs the native L0 at H_eval).
- TR-F: the F3 first-passage model.
- TR-D: the D6 directional logistic (ECE, slope, BSS).
- TR-B: the U3 [q10, q90] band of z (coverage), raw and with √(H_eval/H_fit) rescaling.
"Danger demonstrated" for a target if the transferred model at 60 has ECE ≥ 2× the native-60 ECE and ≥ 0.03 higher,
or a coverage error ≥ 10 pp (bands).

### A6. Invalidation rules (Q3), landmark design

Population: scenarios (A3) at origins t with valid windows, H ∈ {20, 60, 120} (primary 60), landmark j = H/4
(5, 15, 30 bars). Kept only if the target was not touched in (t, t+j]. A rule "fires" if its event occurs at any bar
u ∈ (t, t+j] (s = scenario direction; bull shown, bear mirrors):
- I1 structural break: the live structure bias s_u becomes −s.
- I2 opposing sweep with displacement: bar u trades below a live untaken swing low (sell-side pool) and is a bearish
  displacement bar (v2 definition).
- I3 volatility shock: TR_u ≥ 3·ATR14_{u−1} (direction-free).
- I4 regime change: the Hys-B vol regime at u differs from the regime at t (direction-free).
- I5 (exploratory, not in the primary family) loss of directional persistence: EMA20 falls for 3 consecutive bars.
Outcomes from the landmark L = t + j over the remaining R = H − j bars:
- O1 excess reach: 1{T touched in (L, t+H]} − p̂(d_L, R), where d_L = |T − C_L|/ATR14_L and p̂ is a generic training
  touch surface (all bars, both sides, levels at fixed distances, isotonic in d) fitted per dataset for that R.
  Raw reach is also reported.
- O2 scenario-signed return s·(C_{t+H} − C_L)/ATR14_L.
- O3 coverage of the original origin-t U3 band over k ∈ (j, H], versus a band re-anchored at L (C_L, ATR14_L, tercile
  at L, steps k − j).
Test per rule × family × H: difference fired − not fired, block-bootstrap CI and two-sided p; Holm over the
4 primary rules × 4 families × 3 H = 48 tests per outcome.
**A rule justifies withdrawing the scenario** if, at H = 60, in ≥ 2 families: O1 difference < 0 with Holm p < 0.05
OR O2 difference < 0 with Holm p < 0.05 (information beyond geometry). **A rule justifies re-anchoring the cone** if
O3 (original band) is ≥ 5 pp lower when fired, CI excluding 0, in ≥ 2 families. Otherwise the rule is display-only.

### A7. Pass criteria and decision rules

- Skill "present" for a model at (family, H): pooled TEST skill > 0 with one-sided bootstrap p_Holm < 0.05 (Holm within
  the target over models × 8 H × 4 families), skill > 0 in WF-dev, and > 0 in ≥ 2/3 of the family's datasets with
  ≥ 30 independent windows (n/H). "Practically meaningful": BSS ≥ 0.01 (probability targets), pinball skill ≥ 0.02
  (magnitude), PMAE reduction ≥ 2% (path).
- "Calibrated" at (family, H): TEST ECE ≤ 0.05 and |CITL| ≤ 0.03 and slope in [0.8, 1.2] (probabilities); [q10, q90]
  coverage within ±5 pp of 0.80 and every vol tercile within ±8 pp (bands, magnitude).
- Trade outcome positive: net mean R > 0 with CI excluding 0 on TEST, edge vs matched random > 0 with CI excluding 0,
  and DSR > 0.95.
- Style defaults (decided on WF-dev only, frozen in `out/dev_choices.json` before TEST is read):
  1. Usable H for a style: (a) U3 band coverage within ±5 pp of 0.80 pooled and every tercile within ±8 pp; (b) L2
     liquidity ECE ≤ 0.05 and |CITL| ≤ 0.03; (c) cost burden = round-trip cost / median |C_{t+H} − C_t| ≤ 0.10 in every
     dataset of the family; (d) n_eff = WF-dev origins / H ≥ 50 in the primary dataset.
  2. Default H = the usable H with the highest WF-dev L2 BSS (ties → smaller H).
  3. Bands: the U3 per-tercile quantiles of z_H at each usable H (estimated on DEV) plus a power-law summary
     q90 − q10 ≈ a·H^α fitted on DEV; TEST coverage reported.
  4. Invalidation: per A6.

### A8. Variant count (declared)

- T1: 5 non-baseline models × 8 H × 4 families = 160 tests. T2: 3 × 8 × 4 = 96. T3: 3 × 8 × 4 = 96.
  T4: 3 × 8 × 4 = 96. T5: 6 × 8 × 4 = 192 (PMAE primary; terminal MAE secondary) + 3 band schemes × 8 × 4 = 96 cells.
  T6: 8 × 4 = 32 trials (+ 2 baselines each). Transfer: 4 targets × 64 pairs × 4 families (descriptive).
  Invalidation: 4 rules × 3 H × 4 families × 3 outcomes = 144 tests (+ I5 exploratory).
- PBO (CSCV, 16 blocks) for selecting the best path method (7 incl. P0) per family at H = 60, and for selecting the
  best directional model.
