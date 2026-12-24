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

---

## Part B · RESULTS

Written 2026-11-30 (second resume). Part A above is byte-identical to `out/prereg_frozen.md`
(SHA-256 `0daeb889…2b759`, frozen 2026-11-28T20:52:56Z). The DEV choices were frozen as
`out/dev_choices.json` (SHA-256 `4c2c8ed9…bcd3d`, 2026-11-29T08:10:26Z) before the final TEST evaluation
(08:14 UTC). **TEST was evaluated twice.** The first evaluation was in a run with a session-id bug, and one
analysis change (C1) was made after that first look. Both are disclosed in Part C. All numbers below are from the
corrected run. Source files: `out/results_{dev,test}.json`, `out/summary_{dev,test}.md`, `out/tables.md` and
`out/trade_desc.md`.

### B0. Integrity checks

- **Brute-force label check** (`e17_verify2.py` → `out/verify2.txt`): T, I, both touch times, y_liq, y_fp, Z_H, the
  window validity and the I1/I3 flags were re-derived from first principles for 150 random scenario origins in each
  of NQL_1h, ES_5m, RTY_1m and BTC_1h. Mismatches: 0 of 600 in every field. The pivot and pool logic is
  independent of the numba stack.
- **Kernel unit cases** (`e17_verify.py` → `out/verify.txt`):
  - trade fills: the target needs a 1-tick trade-through; a stop on the entry bar is handled; invalid fills are
    skipped;
  - the touch rule;
  - the analytic Brownian race against a Monte-Carlo run, e.g. (a, b, H) = (1, 3, 60): 0.750 vs 0.735, and
    (4, 4, 10): 0.206 vs 0.194;
  - no truncated windows.
- **Independent recomputation** (`e17_verify3.py` → `out/verify3.txt`, added on this resume): 44 headline TEST point
  estimates were recomputed directly from the `.npz` files with plain numpy. All match `results_test.json` to
  < 1e-6. These include the L2/F3/D6 BSS and ECE at H = 60, U3 coverage, the P1/P4 PMAE ratios, trade net R, L2 5→60
  ECE, and U3 5→60 coverage (raw and √-rescaled).
- **Prior-session extreme as the selected target** (after the C2 fix): 5.7% (NQL_1h), 4.2% (BTC_1h), 0.5% (NQL_15m),
  0.1% (NQL_5m), 0.0% (ES_5m, RTY_1m) of scenarios (`out/pdh_share.txt`).
- **TEST sample sizes** at H = 60 (origins / scenario origins / non-overlapping trades). [R10b: the "origins"
  column is the directional row count, with ties C_{t+H} = C_t excluded (598 / 130 / 15 / 23). All valid TEST origins
  at H = 60, the magnitude/path n, are 112,483 / 81,862 / 20,737 / 33,912.]

  | family | origins | scenario origins | non-overlapping trades |
  |---|---|---|---|
  | 1m | 111,885 | 102,053 | 6,349 |
  | 5m | 81,732 | 73,022 | 1,331 |
  | 15m | 20,722 | 17,573 | 336 |
  | 1h | 33,889 | 30,901 | 557 |

  WF-dev blocks are ~1.33× larger. Pooled families are dominated by their long datasets: NQL in 1m/5m/15m (2022-12 →
  2025-12) and BTC in 1h (73k of 105k scenario origins). The CME 1m/5m sets cover only 2026-01-20 → 2026-04-15.

### B1. Q1: skill and calibration by target and horizon (TEST, pooled per family)

#### T1 Directional (close above the reference after H): no skill at any horizon

D6 logistic BSS vs climatology / ECE:

| family | H=5 | H=10 | H=20 | H=40 | H=60 | H=80 | H=100 | H=120 |
|---|---|---|---|---|---|---|---|---|
| 1m | 0.000 / 0.006 | 0.000 / 0.005 | 0.000 / 0.008 | −0.001 / 0.009 | −0.002 / 0.009 | −0.004 / 0.016 | −0.005 / 0.018 | −0.006 / 0.019 |
| 5m | −0.001 / 0.009 | −0.003 / 0.012 | −0.007 / 0.017 | −0.009 / 0.024 | −0.010 / 0.021 | −0.015 / 0.026 | −0.009 / 0.022 | −0.006 / 0.026 |
| 15m | 0.001 / 0.003 | 0.001 / 0.001 | 0.002 / 0.007 | −0.000 / 0.007 | −0.004 / 0.008 | −0.004 / 0.004 | −0.001 / 0.004 | −0.003 / 0.029 |
| 1h | 0.001 / 0.018 | −0.001 / 0.030 | 0.000 / 0.035 | 0.004 / 0.034 | 0.001 / 0.040 | −0.007 / 0.049 | −0.012 / 0.047 | −0.020 / 0.056 |

- **Spec 28.2 rule baselines** (trend D2, momentum D3, mean reversion D4, structure bias D5): BSS lies in
  [−0.018, +0.004] in every cell.
- **Pre-registered tests:** 0 of 160 show skill under either p-value version. AUC is 0.49-0.53 at every H.
  [R10: that range holds for D6; over all five directional models it is 0.47-0.53, with the minimum at 0.468 (D3
  momentum, 15m, H = 40).]
- **Base rates:** the up-rate rises with H, from 0.506-0.533 at H = 5 to 0.529-0.572 at H = 120. This is the drift of
  the 2022-2025 sample; climatology already carries it.
- **Model selection:** the PBO of choosing the best directional model at H = 60 is 0.58 (1m), 0.61 (5m), 0.65 (15m)
  and 0.72 (1h). The in-sample winner is usually below the out-of-sample median.
- **Calibration and horizon:** D6 calibration degrades with H on 1h (ECE 0.018 → 0.056), with no skill to show for
  it. Direction gets no more predictable with horizon. Only its base rate drifts.

#### T2 Liquidity (the selected pool touched within H): large, calibrated skill that declines with H

Base rates are 0.20-0.22 at H = 5, 0.63-0.65 at H = 60 and 0.73-0.75 at H = 120.

L2 per-H isotonic distance surface, BSS vs climatology / ECE:

| family | H=5 | H=10 | H=20 | H=40 | H=60 | H=80 | H=100 | H=120 |
|---|---|---|---|---|---|---|---|---|
| 1m | 0.256 / 0.006 | 0.242 / 0.009 | 0.214 / 0.008 | 0.180 / 0.006 | 0.159 / 0.005 | 0.140 / 0.004 | 0.126 / 0.004 | 0.115 / 0.004 |
| 5m | 0.248 / 0.008 | 0.238 / 0.007 | 0.215 / 0.013 | 0.178 / 0.015 | 0.150 / 0.014 | 0.129 / 0.017 | 0.115 / 0.016 | 0.104 / 0.013 |
| 15m | 0.222 / 0.010 | 0.220 / 0.017 | 0.196 / 0.012 | 0.163 / 0.011 | 0.147 / 0.014 | 0.139 / 0.019 | 0.122 / 0.016 | 0.117 / 0.020 |
| 1h | 0.185 / 0.019 | 0.182 / 0.024 | 0.189 / 0.027 | 0.151 / 0.026 | 0.128 / 0.025 | 0.113 / 0.016 | 0.092 / 0.022 | 0.083 / 0.025 |

- **Significance:** 96 of 96 model × H × family tests are present and meaningful under the SE-based Holm of C1. The
  95% CI of L2 at H = 60 is [0.148, 0.168] (1m), [0.136, 0.165] (5m), [0.118, 0.178] (15m) and [0.103, 0.153] (1h).
- **L2 calibration:** calibrated (ECE ≤ 0.05, |CITL| ≤ 0.03, slope 0.8-1.2) at all 8 H in all 4 families.
  [R10: this is the pre-registered pooled criterion. Per dataset (`out/r10/prob_per_dataset.txt`, slope not
  checked), L2 is outside the ECE/CITL bounds in 29 of 136 dataset × H cells, and F3 in 24 of 136. The failures are
  concentrated in ES/YM/RTY/CL 1h (ES_1h L2 CITL +0.046 to +0.071 at H ≥ 40; CL_1h F3 CITL +0.07 to +0.13 at H ≥ 60)
  and in CME 5m (ES/YM at long H; RTY_5m L2 at H = 10-60, CITL up to +0.057). BTC_1h L2 has CITL −0.036/−0.034 at
  H = 20/40. All five 1m datasets pass everywhere. The NQL datasets pass everywhere except NQL_15m F3 at H = 120.
  The pooled 1h result is carried by BTC, and the pooled 5m/15m results by NQL.]
- **L3 compact logistic** (ln a, (ln a)², lvr): also calibrated everywhere, and its BSS is ≥ L2 in every cell. The
  margin is +0.001-0.003 on 1m and +0.002-0.016 on 1h. It grows with H on 5m (+0.034 at H = 120) and reaches +0.08 on
  15m (0.227 vs 0.147 at H = 60).
- **L1 horizon-scaled Brownian formula** (σ̂₁ fitted once, scaled by √H):
  - BSS is 0.02-0.03 below L2 at short H [R10: 0.017-0.030 below at H = 5, and 0.006-0.030 over H ≤ 20];
  - it over-predicts by +4 to +6 pp (CITL) at H ≤ 20 and is calibrated only at long H on 1m/5m/15m (never on 1h);
  - the theory transfer across H is roughly right in ranking but not in level.
- **Ranking power** falls with H: L2 AUC drops from 0.78-0.83 at H = 5 to 0.69-0.73 at H = 120. Far pools become
  reachable, so distance separates less.
- **WF-dev vs TEST** L2 BSS at H = 60: 0.150/0.159 (1m), 0.132/0.150 (5m), 0.131/0.147 (15m), 0.155/0.128 (1h).
- **[R10, added; descriptive, not pre-registered] The touch skill is distance geometry, not pool identity.** Every
  E17 touch and first-passage model (L1-L3, F1-F3) uses only a, b, H and lvr. R10 tested whether the *selected pool*
  is touched more often (magnet) or less often (barrier) than an arbitrary price level at the same ATR distance. The
  benchmark GEN_bias is the training survival function of side- and bias-matched maximum excursions.
  - On TEST, BSS(L2) − BSS(GEN_bias) is −0.007 to +0.001 in all 32 family × H cells. It is significantly negative
    (the generic level is better) at H ≤ 10 in every family, for example 1h at H = 5: −0.0069 [−0.0093, −0.0041].
  - |CITL(GEN_bias)| ≤ 0.027 everywhere. WF-dev gives the same picture.
  - Under the rule stated before the run, the pool adds nothing measurable in any family. The probability is that of
    *a level at this distance*.
  - Details are in "Red-team verification (R10)", section R10.4.

#### T3 First passage (target before invalidation, within H): calibrated only when fitted per horizon

BSS vs climatology / ECE:

| family | model | H=5 | H=20 | H=60 | H=120 |
|---|---|---|---|---|---|
| 1m | F1 martingale b/(a+b) (horizon-blind) | −0.590 / 0.349 | 0.068 / 0.152 | 0.165 / 0.046 | 0.173 / 0.018 |
| 1m | F2 analytic finite-H race | 0.236 / 0.047 | 0.206 / 0.051 | 0.183 / 0.027 | 0.175 / 0.014 |
| 1m | F3 per-H logistic | 0.259 / 0.010 | 0.218 / 0.009 | 0.185 / 0.007 | 0.177 / 0.006 |
| 5m | F1 | −0.602 / 0.349 | 0.077 / 0.148 | 0.174 / 0.034 | 0.177 / 0.008 |
| 5m | F2 | 0.235 / 0.043 | 0.217 / 0.040 | 0.188 / 0.013 | 0.178 / 0.005 |
| 5m | F3 | 0.253 / 0.005 | 0.225 / 0.011 | 0.191 / 0.016 | 0.182 / 0.016 |
| 15m | F1 | −0.609 / 0.347 | 0.081 / 0.153 | 0.164 / 0.064 | 0.189 / 0.031 |
| 15m | F2 | 0.199 / 0.054 | 0.214 / 0.051 | 0.184 / 0.044 | 0.192 / 0.027 |
| 15m | F3 | 0.231 / 0.011 | 0.231 / 0.019 | 0.205 / 0.011 | 0.194 / 0.031 |
| 1h | F1 | −0.730 / 0.360 | 0.043 / 0.159 | 0.144 / 0.063 | 0.167 / 0.033 |
| 1h | F2 | 0.158 / 0.059 | 0.178 / 0.057 | 0.158 / 0.045 | 0.168 / 0.030 |
| 1h | F3 | 0.192 / 0.015 | 0.193 / 0.014 | 0.166 / 0.017 | 0.169 / 0.019 |

- **Significance:** 88 of 96 tests are present and meaningful. The 8 failures are all F1 at H ≤ 10.
- **F3 calibration:** calibrated in 31 of 32 family × H cells; the exception is 15m at H = 120 (CITL +0.030).
- **F1 martingale ratio b/(a+b):**
  - it is the infinite-horizon answer, so at short H it is badly wrong: it over-predicts by 35 pp at H = 5;
  - its skill becomes positive only from H ≈ 20, and it approaches calibration at H ≥ 80-120 (1m, 5m).
- **F2 zero-drift analytic two-barrier formula** (σ̂₁ only): it ranks as well as F3 (BSS within 0.03 [R10: within
  0.034; the largest gap is 1h at H = 5]) but
  over-predicts by +4 to +6 pp at short H.
- **Ranking power:** AUC of F3 falls from 0.79-0.83 (H = 5) to 0.73-0.76 (H = 120).

#### T4 Magnitude (quantiles of |C_{t+H} − C_t|/ATR14_t): vol conditioning pays only at longer horizons

Median |move| in ATR14 units grows roughly like √H (0.79-0.91 at H = 5 → 3.3-3.6 at H = 60 → 4.8-5.4 at H = 120).

Pinball skill vs per-H unconditional quantiles G0 / [q10, q90] coverage:

| family | model | H=5 | H=20 | H=40 | H=60 | H=120 |
|---|---|---|---|---|---|---|
| 1m | G2 per-H × vol tercile | 0.001 / 0.801 | 0.002 / 0.801 | 0.003 / 0.800 | 0.002 / 0.799 | 0.002 / 0.800 |
| 5m | G2 | 0.001 / 0.803 | 0.003 / 0.803 | 0.008 / 0.803 | 0.010 / 0.802 | 0.039 / 0.808 |
| 15m | G3 blended unit | −0.005 / 0.810 | 0.017 / 0.821 | 0.051 / 0.841 | 0.059 / 0.841 | 0.047 / 0.825 |
| 1h | G2 | 0.005 / 0.790 | 0.014 / 0.781 | 0.027 / 0.783 | 0.031 / 0.781 | 0.027 / 0.789 |
| 1h | G3 | 0.004 / 0.791 | 0.011 / 0.784 | 0.024 / 0.784 | 0.028 / 0.779 | 0.024 / 0.793 |

- **Significance:** 21 of 96 tests present; 16 are also meaningful (skill ≥ 0.02): 1h G2/G3 at H ≥ 40 and 15m G3
  at H ≥ 40 (G2 at H = 40).
- **5m:** G3 shows 0.032 [0.021, 0.043] at H = 120, but it fails the per-dataset criterion.
- **1m:** no meaningful skill at any H.
- **G1 Brownian transfer:** worse than G0 everywhere (−0.4% to −3.7%) and under-covers at long H (5m H = 120: 0.694).
  [R10: worse in 29 of 32 cells, not everywhere. On 15m at H = 80/100/120 it is +0.002/+0.010/+0.004, with CIs
  spanning 0.]
- **Prior falsified.** The prior expected magnitude skill to be largest at short H. It is largest at H = 40-80.
  Mechanism: at short H, ATR14_t already sets the scale, and the DEV band widths of the three vol terciles are nearly
  equal at H = 5 (NQL_5m: [−1.77, +1.77] / [−1.74, +1.78] / [−1.76, +1.73] ATR). Over longer horizons volatility mean-reverts. In ATR14_t units, a
  low-vol origin then realises much larger moves than a high-vol origin (NQL_5m [q10, q90] at H = 120: low tercile
  [−17.3, +20.5], high tercile [−6.0, +6.7]).

#### T5 Path: the zero-drift random walk is not beaten at any horizon

PMAE ratio vs P0 (zero-drift RW, the E1 winner; < 1 = better). RW PMAE in ATR14 units in brackets:

| family | method | H=5 | H=20 | H=60 | H=120 |
|---|---|---|---|---|---|
| 1m | RW PMAE | [0.90] | [1.71] | [3.03] | [4.45] |
| 1m | P1 rolling OLS raw | 1.028 | 1.087 | 1.214 | 1.361 |
| 1m | P3 Kalman LLT raw | 1.0025 | 1.0007 | 1.0004 | 1.0004 |
| 1m | P4 Kalman shrunk | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 1m | P5 / P6 regime drift raw / shrunk | 1.0004 / 1.0004 | 1.0002 / 1.0002 | 1.0011 / 1.0006 | 1.0028 / 1.0014 |
| 5m | RW PMAE | [0.86] | [1.69] | [3.14] | [4.83] |
| 5m | P1 | 1.041 | 1.119 | 1.263 | 1.402 |
| 5m | P3 / P4 | 1.0035 / 1.0001 | 1.0010 / 1.0004 | 1.0007 / 1.0007 | 1.0014 / 1.0008 |
| 5m | P5 / P6 | 1.0008 / 1.0007 | 1.0022 / 1.0014 | 1.0035 / 1.0009 | 1.0064 / 1.0003 |
| 15m | RW PMAE | [0.87] | [1.75] | [3.35] | [4.82] |
| 15m | P1 | 1.042 | 1.129 | 1.254 | 1.419 |
| 15m | P3 / P4 | 1.0018 / 1.0004 | 0.9997 / 1.0009 | 0.9987 / 1.0026 | 0.9975 / 1.0046 |
| 15m | P5 / P6 | 0.9992 / 0.9992 | 0.9985 / 0.9985 | 1.0046 / 1.0031 | 0.9996 / 0.9982 |
| 1h | RW PMAE | [0.88] | [1.77] | [3.23] | [4.79] |
| 1h | P1 | 1.032 | 1.098 | 1.198 | 1.309 |
| 1h | P3 / P4 | 1.0070 / 1.0000 | 1.0197 / 1.0037 | 1.0403 / 1.0060 | 1.0647 / 1.0083 |
| 1h | P5 / P6 | 1.0009 / 1.0008 | 1.0038 / 1.0035 | 1.0048 / 1.0038 | 1.0082 / 1.0033 |

- **Significance:** 0 of 192 tests present. No ratio is below 0.9975. The largest improvement is 15m P3 at H = 120
  (−0.25%, 95% CI [0.9929, 1.0017]), against a pre-registered "meaningful" threshold of 2%.
- **Raw rolling regression extrapolation** is 3% (H = 5) to 42% (H = 120) worse, as in E1.
- **Model selection:** the PBO of selecting the best path method at H = 60 is 0.00 (1m), 0.08 (5m), 0.70 (15m) and
  0.11 (1h). A low PBO here only means that the near-RW variants (P4/P2) keep their rank. They are ≈ RW.
- **Q4 answer, Kalman local linear trend.** Per dataset, the Gaussian MLE gives:
  - r ≈ 0.21-0.34·ATR (observation noise) and q_μ ≈ 0.59-0.72·ATR (level noise);
  - **q_β ≈ 1e-9 to 3e-3·ATR (slope noise): the slope state is effectively frozen.** [R10: except on BTC_1h, below.]

  The likelihood prefers a local-level model: there is no time-varying trend for the filter to track. P3's deviation
  from RW comes from the level offset μ_{t|t} − C_t (a pull back towards the filtered level). That deviation is
  −0.25% to +6.5% across families: worst on 1h, ≈ 0 elsewhere.

  [R10 correction (`r10/r10_kalman.py` → `out/r10/kalman.txt`; profile likelihood on the TEST-fit training span for
  12 datasets).
  - **The q_β ≈ 0 MLE is real on CME/NQL, not an optimiser artefact.** With (r, q_μ) re-maximised, fixing
    q_β = 1e-2 lowers the log-likelihood by 14 to 2,168 across the 10 CME/NQL datasets (NQL_1h −24.4, NQL_1m −2,168).
  - **BTC_1h is the exception.** Its MLE is interior (q_β = 2.6e-3), and q_β = 1e-4 is rejected (ΔLL −26.1). Its
    filtered slope moves: the sd of β_{t|t}/ATR on TEST is 0.034, against 0.001-0.009 elsewhere. CL_1h is also
    interior (1.2e-3), but its likelihood is flat (−0.7 at 1e-4).
  - **The mechanism sentence above is wrong.** The deviation comes from the *slope* term k·β_{t|t}, the training
    drift extrapolated over k bars, not from the level offset.
    - Level-only P3 has a TEST PMAE ratio of 0.9997-1.0014 in all 12 datasets checked.
    - Slope-only matches the full P3 ratio to within 0.0003: at H = 120, 0.984 (NQL_1h), 1.044 (YM_1h) and 1.088
      (BTC_1h). The recomputed full P3 ratio matches the stored value to 4 decimals.
      [R10b: "within 0.0003" holds at H = 120 only. At H = 60 the level part adds up to +0.0006, and at H = 20 up to
      +0.0014 (NQ_5m: slope-only 0.9997, full 1.0011). At short H the two parts are of the same, negligible size;
      the slope dominates only where P3 deviates materially from the RW.]
    - The 1h family's +6.5% at H = 120 is mostly BTC's moving slope, with YM's frozen drift adding to it.]
- **Shrink coefficients** γ_k (`out/verify3.txt`): fitted on DEV, they are small and change sign across instruments of
  the same family. Examples:
  - P2 OLS at k = 60: +0.023 (NQL_1m), −0.18 (ES_5m), −0.29 (CL_1h), +0.12 (BTC_1h);
  - P4 often hits the clip bound −1 on CME 5m.

  This is the signature of "no stable trend component".
- **Q4 answer, regime-conditioned drift** (Hys-B regime × structure bias, 6 cells): no improvement. Raw ranges from
  −0.15% to +0.8% worse; shrunk from −0.2% to +0.4%.

**Path uncertainty (the calibratable part).** Terminal coverage of the [q10, q90] band at H (nominal 0.80), with the
min-max over vol terciles in brackets:

| family | band | H=5 | H=20 | H=60 | H=120 |
|---|---|---|---|---|---|
| 1m | U0 unconditional | 0.809 (0.80-0.82) | 0.808 (0.78-0.83) | 0.804 (0.78-0.84) | 0.806 (0.79-0.83) |
| 1m | **U3 vol-tercile** | 0.809 (0.80-0.82) | 0.808 (0.80-0.82) | 0.803 (0.79-0.82) | 0.805 (0.80-0.81) |
| 1m | U4 Gaussian ±1.28σ̂₁√k | 0.860 | 0.850 | 0.830 | 0.809 |
| 5m | U0 | 0.806 (0.79-0.83) | 0.804 (0.78-0.84) | 0.808 (0.76-0.88) | 0.812 (0.71-0.93) |
| 5m | **U3** | 0.805 (0.79-0.82) | 0.804 (0.80-0.80) | 0.801 (0.76-0.83) | 0.803 (0.74-0.84) |
| 5m | U4 | 0.857 | 0.829 | 0.782 | 0.729 |
| 15m | U0 | 0.808 (0.78-0.83) | 0.811 (0.75-0.88) | 0.848 (0.74-0.96) | 0.858 (0.78-0.95) |
| 15m | **U3** | 0.808 (0.81-0.81) | 0.811 (0.78-0.83) | 0.825 (0.73-0.90) | 0.850 (0.81-0.89) |
| 15m | U4 | 0.857 | 0.813 | 0.767 | 0.788 |
| 1h | U0 | 0.781 (0.74-0.83) | 0.782 (0.70-0.85) | 0.779 (0.66-0.88) | 0.789 (0.67-0.88) |
| 1h | **U3** | 0.775 (0.77-0.78) | 0.774 (0.76-0.79) | 0.777 (0.74-0.81) | 0.785 (0.77-0.80) |
| 1h | U4 | 0.847 | 0.811 | 0.791 | 0.783 |

- **U3** passes the pre-registered band calibration (pooled ±5 pp, every tercile ±8 pp) at all 8 H on 1m, 5m and 1h,
  for both terminal and path-mean coverage. On 15m (NQL only) terminal coverage passes only at H ≤ 20 (path-mean
  coverage passes at all H). At H ≥ 40 the TEST low-vol tercile over-covers (0.89-0.90), and the high-vol tercile
  under-covers at H = 40-80 (0.73-0.77). WF-dev in those cells: low 0.78-0.81, high 0.75-0.77.
  [R10: the pass is the pre-registered pooled criterion. Per dataset (`out/r10/u3_per_dataset.txt`), U3 terminal
  coverage fails the same ±5/±8 pp rule in 49 of 136 dataset × H cells on TEST.
  - **All four CME 5m sets** fail at H ≥ 40-60, with 0.69-0.75 at H = 120 and tercile minima down to 0.57.
  - **NQL_15m** fails at H ≥ 40.
  - **CME 1h:** YM_1h fails at every H (0.70-0.76), ES_1h at H = 10-80 (0.69 at H = 40) and RTY_1h at 4 of 8 H.
  - **CL_1h** fails at H ≥ 40, with terciles of 0.33-1.00 (small n).
  - **NQL_1h** over-covers (0.85-0.86 at H = 20-60).
  - All five 1m datasets pass at every H. The pooled 5m pass is carried by NQL_5m, and the 1h pass by BTC_1h.
  - The CME 1m/5m TEST windows are about one month, so part of this is noise. However, the long-H under-coverage
    appears in all four CME 5m datasets.]
- **U0** fails at long H on 5m, 15m and 1h because it ignores the vol state.
- **U4 Gaussian band** over-covers at short H (0.85-0.86 at H = 5, from fat tails) and under-covers at long H on 5m.
- **A pointwise 80% band is not an 80% path envelope.** The share of realised paths entirely inside the U3 band falls
  from 0.54-0.59 (H = 5) to 0.17-0.27 (H = 120).

#### T6 Trade outcome (the scenario as a trade: stop at I, target at T, time exit at H)

Mean R per trade (all valid TEST scenario origins, overlapping), gross / **net** [95% CI] / edge vs matched random
[95% CI]:

| family | H=5 | H=20 | H=60 | H=120 |
|---|---|---|---|---|
| 1m | −0.005 / **−0.103** [−0.120, −0.088] / −0.003 [−0.018, 0.011] | −0.008 / **−0.106** [−0.125, −0.088] / +0.002 [−0.017, 0.018] | −0.012 / **−0.110** [−0.131, −0.087] / −0.000 [−0.023, 0.019] | −0.012 / **−0.109** [−0.131, −0.088] / −0.000 [−0.023, 0.020] |
| 5m | +0.003 / **−0.034** [−0.047, −0.020] / +0.007 [−0.005, 0.019] | +0.018 / **−0.018** [−0.045, 0.009] / +0.025 [−0.000, 0.050] | +0.027 / **−0.009** [−0.048, 0.030] / +0.033 [−0.006, 0.071] | +0.031 / **−0.005** [−0.045, 0.035] / +0.036 [−0.003, 0.076] |
| 15m | −0.012 / **−0.028** [−0.048, −0.009] / −0.005 [−0.025, 0.015] | −0.026 / **−0.043** [−0.087, 0.002] / −0.014 [−0.060, 0.032] | −0.034 / **−0.050** [−0.109, 0.008] / −0.020 [−0.079, 0.038] | −0.046 / **−0.063** [−0.119, −0.001] / −0.032 [−0.089, 0.031] |
| 1h | −0.012 / **−0.101** [−0.119, −0.083] / −0.020 [−0.037, −0.004] | −0.031 / **−0.120** [−0.155, −0.085] / −0.039 [−0.075, −0.006] | −0.040 / **−0.130** [−0.173, −0.081] / −0.048 [−0.091, 0.000] | −0.043 / **−0.135** [−0.182, −0.088] / −0.052 [−0.099, −0.006] |

- **Outcome:** net mean R is negative at all 32 family × H cells, and no gross CI lies above 0. [R10b: these are
  point estimates. The net CI lies entirely below 0 in 22 of 32 cells. In the other 10 (5m at H ≥ 20, and 15m at
  H = 20-80) net R is indistinguishable from 0, not demonstrably negative. No cell is positive, so the verdict "no
  positive trade outcome" stands.] The gross CIs at H = 60
  are [−0.031, 0.004] (1m), [−0.011, 0.065] (5m), [−0.092, 0.024] (15m) and [−0.081, 0.006] (1h).
- **DSR** over the 32 trials is ≤ 0.036 everywhere (the largest is 15m H = 80). Positive trade outcome: 0 of 32.
- **5m by instrument:** the 5m gross is positive but its CI includes 0, and it does not hold per instrument. At
  H = 60 net R is −0.004 for NQL_5m and +0.033 for NQ_5m (n = 78), and negative for ES, YM and RTY
  (`out/trade_desc.md`).
- **1h vs matched random:** the scenario trade is worse than random entries with the same geometry at several H. The
  structural target/stop placement subtracts value. [R10: this attribution is wrong. The matched random entries copy
  a and b in ATR units and keep the direction, so the edge cannot isolate target/stop placement. It measures the
  *timing* of scenario origins. The negative 1h edge, with CIs excluding 0 at H = 5, 20 and 120 (upper limit 0.000
  at H = 60), says that scenario origins are worse entry times than random origins with the same geometry.
  [R10b: the CI also excludes 0 at H = 40: −0.049 [−0.089, −0.009]. The correct list is H = 5, 20, 40 and 120. The
  upper limits are +0.0003 at H = 10 and 60, and +0.001/+0.002 at H = 80/100.]]
- **Mirror scenario** (opposite direction, swapped levels), net R at H = 60: −0.148 (1m), −0.115 (5m), −0.018 (15m),
  −0.061 (1h). Matched random: −0.109, −0.042, −0.030, −0.082.
- **Spec 28.3 descriptive metrics** (non-overlapping TEST trades, `out/trade_desc.md`), e.g. at H = 60 net:

  | family | profit factor | per-trade SR | win rate |
  |---|---|---|---|
  | 1m | 0.80 | −0.08 | 0.54 |
  | 5m | 0.94 | −0.02 | 0.56 |
  | 15m | 0.78 | −0.09 | 0.52 |
  | 1h | 0.62 | −0.19 | 0.49 |

  Net expectancy is negative in every vol tercile on 1m and 1h at every displayed H.
- **Not computed:** time in market, turnover and per-session splits are not produced by the E17 trade arrays (exit
  bars are not stored). They are descriptive only, and E2/E12/E16 cover them for the signal studies.
- **A first-passage probability is not a trade-win probability (spec §16.2).** Using F3 as P(net R > 0) gives BSS vs
  the climatology of net > 0 of:
  - −0.30 to −0.39 at H = 5 (ECE 0.26-0.31 [R10: 0.25-0.30]), where 66% of trades end at the time exit;
  - +0.12 to +0.18 only at H ≥ 60.

  The first-passage success rate at H = 60 is 0.49-0.52; P(net > 0) is 0.53-0.56.
- **Cost in R** is fixed per trade because the stop distance does not depend on H. It is ≈ 0.098 R on 1m, 0.036 R on
  5m, 0.017 R on 15m and 0.089 R on 1h (BTC 12.5 bp). The net-gross gap is therefore flat across H.

### B2. Q2: transfer danger (fit at H_fit = 5, apply at H_eval = 60; TEST)

| family | target | ECE 5→60 | ECE native 60 | CITL 5→60 | BSS 5→60 | BSS native 60 | danger (A5) |
|---|---|---|---|---|---|---|---|
| 1m | L2 touch | 0.419 | 0.005 | −0.419 | −0.649 | +0.159 | yes |
| 1m | F3 first passage | 0.296 | 0.007 | −0.296 | −0.218 | +0.185 | yes |
| 1m | D6 direction | 0.020 | 0.009 | −0.020 | −0.002 | −0.002 | no |
| 5m | L2 | 0.439 | 0.014 | −0.439 | −0.738 | +0.150 | yes |
| 5m | F3 | 0.316 | 0.016 | −0.316 | −0.255 | +0.191 | yes |
| 5m | D6 | 0.029 | 0.021 | −0.029 | −0.004 | −0.010 | no |
| 15m | L2 | 0.437 | 0.014 | −0.437 | −0.718 | +0.147 | yes |
| 15m | F3 | 0.290 | 0.011 | −0.290 | −0.179 | +0.205 | yes |
| 15m | D6 | 0.022 | 0.008 | −0.022 | −0.001 | −0.004 | no |
| 1h | L2 | 0.448 | 0.025 | −0.448 | −0.762 | +0.128 | yes |
| 1h | F3 | 0.311 | 0.017 | −0.311 | −0.260 | +0.166 | yes |
| 1h | D6 | 0.020 | 0.040 | +0.000 | +0.005 | +0.001 | no |

- **Touch target:** the 5-bar surface predicts a mean touch probability of 0.22 / 0.21 / 0.21 / 0.18 (1m / 5m / 15m
  / 1h) where the realised 60-bar rate is 0.64 / 0.65 / 0.64 / 0.63. That is an under-prediction of 42-45 pp.
- **Transferred models still rank:** at moderate transfers (5 → 10) the BSS is still positive (0.10-0.19), but
  calibration is gone (ECE 0.10-0.13). The error grows monotonically with H_eval:

  | 5 → H_eval | 10 | 20 | 40 | 60 | 80 | 100 | 120 |
  |---|---|---|---|---|---|---|---|
  | L2 ECE, 1m | 0.10 | 0.23 | 0.35 | 0.42 | 0.46 | 0.49 | 0.52 |

  The full 8 × 8 matrices are in `results_test.json` → `transfer`.
- **Direction:** nothing to lose; its ECE changes by −0.020 to +0.014, and there is no skill either way.
- **Bands:** the 5-bar U3 band applied unchanged at 60 bars covers 0.28-0.30 (nominal 0.80).

  | family | √(60/5)-rescaled coverage | low / mid / high tercile | native 60-bar U3 |
  |---|---|---|---|
  | 1m | 0.779 | 0.76 / 0.76 / 0.81 | 0.803 |
  | 5m | 0.727 | 0.67 / 0.71 / 0.80 | 0.801 |
  | 15m | 0.707 | 0.58 / 0.69 / 0.86 | 0.825 |
  | 1h | 0.710 | 0.64 / 0.71 / 0.78 | 0.777 |

  The pre-registered ±10 pp danger rule flags the raw transfer in every family but not the √-rescaled one. The
  rescaled band nevertheless fails the ±8 pp tercile criterion on 5m, 15m and 1h, because volatility mean-reverts
  (B1 T4). The √H rule is only roughly right on 1m, where the band-width exponent α ≈ 0.51-0.59.
- **Verdict:** demonstrated. Spec §16.1 "never transfer" is confirmed for every target with skill. Every probability
  surface and every band must be fitted per horizon.

### B3. Q3: invalidation rules (landmark design, TEST)

Landmark j = H/4. Population: scenarios whose target was still untouched at the landmark.

H = 60 (j = 15 bars):

| family | rule | fire rate | raw reach fired / not | O1 excess-over-geometry diff [95% CI] | origin-band coverage fired / not | re-anchored band coverage fired / not |
|---|---|---|---|---|---|---|
| 1m | I1 structural break | 0.46 | 0.336 / 0.464 | +0.006 [−0.008, 0.021] | 0.771 / 0.886 | 0.805 / 0.808 |
| 1m | I2 opposing sweep + displacement | 0.17 | 0.304 / 0.426 | −0.009 [−0.027, 0.011] | 0.690 / 0.862 | 0.801 / 0.808 |
| 1m | I3 vol shock (TR ≥ 3·ATR) | 0.08 | 0.335 / 0.412 | −0.029 [−0.062, 0.003] | 0.633 / 0.851 | 0.810 / 0.806 |
| 1m | I4 regime change | 0.16 | 0.399 / 0.407 | +0.004 [−0.013, 0.020] | 0.797 / 0.840 | 0.802 / 0.808 |
| 5m | I1 | 0.44 | 0.338 / 0.488 | −0.023 [−0.061, 0.013] | 0.756 / 0.884 | 0.794 / 0.809 |
| 5m | I2 | 0.17 | 0.326 / 0.442 | −0.011 [−0.055, 0.034] | 0.677 / 0.859 | 0.783 / 0.807 |
| 5m | I3 | 0.11 | 0.371 / 0.428 | −0.008 [−0.063, 0.044] | 0.602 / 0.855 | 0.774 / 0.806 |
| 5m | I4 | 0.22 | 0.396 / 0.429 | −0.029 [−0.058, 0.002] | 0.805 / 0.834 | 0.832 / 0.794 |
| 15m | I1 | 0.48 | 0.374 / 0.432 | +0.039 [−0.012, 0.088] | 0.799 / 0.898 | 0.809 / 0.846 |
| 15m | I2 | 0.18 | 0.359 / 0.414 | −0.003 [−0.069, 0.063] | 0.721 / 0.879 | 0.777 / 0.839 |
| 15m | I3 | 0.15 | 0.344 / 0.415 | −0.043 [−0.109, 0.018] | 0.649 / 0.887 | 0.736 / 0.845 |
| 15m | I4 | 0.35 | 0.384 / 0.415 | −0.014 [−0.064, 0.036] | 0.845 / 0.854 | 0.860 / 0.811 |
| 1h | I1 | 0.45 | 0.347 / 0.442 | +0.021 [−0.021, 0.062] | 0.742 / 0.855 | 0.771 / 0.771 |
| 1h | I2 | 0.22 | 0.301 / 0.428 | −0.007 [−0.059, 0.040] | 0.677 / 0.841 | 0.783 / 0.768 |
| 1h | I3 | 0.22 | 0.327 / 0.420 | −0.039 [−0.086, 0.002] | 0.670 / 0.842 | 0.774 / 0.771 |
| 1h | I4 | 0.34 | 0.388 / 0.405 | −0.002 [−0.042, 0.040] | 0.784 / 0.814 | 0.776 / 0.769 |

**Raw outcomes.** Invalidated scenarios do reach their target less often (−5 to −15 pp for I1/I2/I3). The drop is
fully explained by the new geometry at the landmark: the target is farther away in current-ATR units, and the
geometry-only surface p̂(d_L, R) already predicts it. [R10: "fully" is too strong. The tests find no excess beyond
geometry; they do not show it to be zero. I3 (vol shock) has a negative O1 at H = 120 on TEST in 1m, 5m and 15m
with unadjusted CIs that exclude 0: −0.023 [−0.039, −0.004], −0.079 [−0.135, −0.016] and −0.091 [−0.160,
−0.014]. WF-dev shows the same sign in those cells. None survives Holm, and the sign is positive at H = 20 on 5m in
both splits.]

**Pre-registered tests.**
- **O1 excess reach:** 1 of 48 tests significant (SE-based Holm < 0.05): 15m, H = 120, I2, −0.127 [−0.205, −0.055].
  It is one family at one horizon. At H = 60, 0 of 16.
- **O2 scenario-signed return:** 0 of 48. The point estimates change sign across families: I1 at H = 60 is +0.28 ATR
  on 1m, −0.17 on 5m, +0.22 on 15m and +0.00 on 1h.
- **A6 withdraw decision:** **no rule justifies withdrawing the scenario on TEST** (literal and SE versions agree).

**Cone re-anchoring.** The A6 re-anchor rule passes in 4 of 4 families for I1, I2 and I3, and fails for I4.
- After I1/I2/I3 fire, the cone anchored at the scenario origin under-covers by 10-25 pp at H = 60 (15-42 pp at
  H = 20). A cone re-anchored at the landmark bar (C_L, ATR14_L, tercile at L) restores 0.74-0.81. The 0.74 is 15m
  after a vol shock.
- **Descriptive, not pre-registered:** after a vol shock (I3), even the re-anchored cone under-covers relative to
  not-fired scenarios: −11 pp (15m, H = 60), −3 pp (5m), +0.4 pp (1m) [R10b: +0.3 pp; JSON +0.0032], +0.3 pp (1h). At H = 20 the gaps are −17
  (15m), −9 (5m), −6 (1m) and −1 pp (1h). The vol tercile lags a shock.

**Practical behaviour of the rules.**
- I1 fires on 15% of pending scenarios within 5 bars and on 72-76% within 30 bars, because the length-5 structure
  bias flips often. As a withdrawal trigger it would blank most displayed scenarios with no information gain.
- I5 (exploratory loss of persistence) fires on 38-42% of pending scenarios within 5 bars and on 93-95% within 30
  bars, and is not significant on O1. Its O2 is mixed: −0.93 ATR
  [−1.76, −0.14] on 1h at H = 60, positive point estimates on 1m and 15m.

**WF-dev vs TEST (see C4).** On WF-dev, I3 passed the withdraw rule in 15m and 1h at H = 60 under the SE-based p:
O1 = −0.109 and −0.079, p_Holm 0.004 and 0.007. Under the literal percentile p it did not pass (0.096). It **did not
replicate on TEST**: O1 is −0.043 and −0.039, p_Holm 1.0, and 0 families pass. The TEST point estimates for I3 at
H = 60 are negative in all four families (−0.008 to −0.043), but small and not significant.

### B4. Q5: recommended defaults per trading style

The usable sets below are frozen on WF-dev by the A7 rules and re-checked on TEST. Criteria per H:
(a) U3 band calibrated; (b) L2 calibrated; (c) round-trip cost ≤ 10% of the median |move| in every dataset;
(d) n_eff ≥ 50.

| style (chart TF tested) | usable H, WF-dev (frozen) | frozen default H | TEST re-check of (a)-(c) | what excludes the rest |
|---|---|---|---|---|
| Scalping (1m: NQL, ES, NQ, YM, RTY) | 60, 80, 100, 120 | 60 | same: H ≥ 60 pass; H ≤ 40 fail (c) | Cost. At H = 5 a round trip is 23-31% of the median 5-bar move on NQL/ES/YM/RTY 1m (NQ 10%); at H = 40 it is 7.6-10.7%. |
| Day (5m: NQL, ES, NQ, YM, RTY) | 10, 20, 40, 60, 80, 100, 120 | 10 | same: H ≥ 10 pass | H = 5 cost (ES 13.7%, RTY 13.1%, YM 10.5%) |
| Day (15m: NQL only) | 5-120 (all 8) | 5 | **only 5, 10, 20 pass**; H ≥ 40 fail (a) (low-vol tercile over-covers by 9-10 pp) | none on DEV; single dataset, weaker evidence |
| Swing (1h: NQL, ES, YM, RTY, CL, BTC) | 10, 20, 40, 80, 100, 120 | 20 | 10-120 all pass (H = 60 passes on TEST) [R10 correction: **20-120 pass**. H = 10 fails (c) on TEST, where the BTC_1h cost burden is 0.154 (0.098 on WF-dev); at H = 5 BTC is 0.231] | H = 5 cost (BTC 15%; CL 9.6% just passes). H = 60 excluded on DEV by L2 CITL −0.0303 vs bound ±0.03, a knife-edge |

The A7 default rule (highest WF-dev L2 BSS) mechanically picks the shortest usable H, because BSS vs climatology falls
with H as the base rate rises. **The default is therefore a convention, not a quality ranking across horizons.** Any
usable H is equally honest if its own per-H surface and band are used.

**Uncertainty bands by horizon** (DEV-fitted U3 [q10, q90] of z_H = (C_{t+H} − C_t)/ATR14_t for the primary dataset,
by origin vol tercile low / mid / high; width ≈ a·H^α):

| style | H | low-vol tercile | mid | high-vol tercile |
|---|---|---|---|---|
| Scalping (NQL_1m) | 60 | [−6.79, +6.84] | [−6.70, +6.91] | [−6.71, +6.59] |
| Scalping (NQL_1m) | 120 | [−10.09, +10.06] | [−10.48, +10.61] | [−9.85, +9.66] |
| Scalping (NQL_1m) | α (width ∝ H^α) | 0.536 | 0.549 | 0.532 |
| Day (NQL_5m) | 10 | [−2.62, +2.63] | [−2.56, +2.57] | [−2.52, +2.46] |
| Day (NQL_5m) | 60 | [−8.60, +8.70] | [−9.31, +9.83] | [−5.18, +5.54] |
| Day (NQL_5m) | 120 | [−17.32, +20.50] | [−15.48, +17.27] | [−5.95, +6.67] |
| Day (NQL_5m) | α | 0.721 | 0.725 | 0.407 |
| Day (NQL_15m) | 5 / 20 | [−1.97, +1.92] / [−5.19, +5.67] | [−1.76, +1.78] / [−4.62, +4.77] | [−1.68, +1.72] / [−2.78, +3.01] |
| Swing (NQL_1h) | 20 | [−5.61, +5.73] | [−4.69, +4.84] | [−3.31, +4.14] |
| Swing (NQL_1h) | 60 | [−9.42, +10.33] | [−7.48, +9.19] | [−5.80, +7.40] |
| Swing (NQL_1h) | 120 | [−12.54, +15.21] | [−9.31, +13.50] | [−8.19, +11.11] |
| Swing (NQL_1h) | α | 0.525 | 0.551 | 0.593 |

- **α varies widely:** across all 17 datasets it ranges from 0.39 to 0.77 (`out/tables.md`). On 5m it is ≈ 0.6-0.77
  for low/mid vol and ≈ 0.39-0.44 for high vol.
- **Do not hard-code √H or one α.** Estimate per-H, per-tercile empirical quantiles on the instrument's own history
  (E1: window W ≥ 25·H), or use the per-dataset power-law fit only as a smoother.
- **Pooled TEST coverage of these bands** (all datasets of the family): 0.80-0.81 (1m), 0.80-0.81 (5m), 0.77-0.79
  (1h), 0.81-0.85 (15m).

**Invalidation rules (all styles; identical evidence in every family).**
1. **Hard invalidation (definitional, not an E17 test).** When the invalidation boundary I is touched before the
   target, the first-passage scenario has resolved against itself. Mark it "invalidated" and stop showing its target
   probability.
2. **Do not withdraw the displayed scenario on I1 (structure break), I2 (opposing sweep with displacement), I3 (vol
   shock) or I4 (regime change).** On TEST none carries information beyond the current geometry. Recompute the touch
   and first-passage probabilities each bar from the current distance and ATR; that already absorbs the lower reach.
   [R10: more precisely, none passes the pre-registered test. That is absence of evidence. I3 leans negative: at H = 60
   it is negative in all four families on TEST (n.s.). At H = 120 the unadjusted CIs exclude 0 in three families (B3).
   On WF-dev, 10 of 48 O1 tests were significant under the SE-based Holm, against 1 of 48 on TEST.]
3. **Re-anchor the cone.** After I1, I2 or I3, the cone drawn from the scenario origin is wrong (−10 to −25 pp
   coverage). Draw it from the current bar each bar (rolling), never as a frozen fan from the scenario origin.
4. **After a vol shock, widen the cone** for at least the next H/4 bars (e.g. use the high-vol tercile's quantiles or a
   TR-inclusive unit). This is supported descriptively only (B3) and needs a pre-registered follow-up before it
   becomes a default.
5. **Show I4 regime changes as context only;** they affect neither reach nor coverage.

---

## Part C · DEVIATIONS FROM PART A (both versions stated)

**C1. p-values for the Holm tests (changed after the first, buggy TEST look).**
- **Part A:** one-sided block-bootstrap p = share of replicates with skill ≤ 0 (B = 1000), Holm-adjusted.
- **Problem:** that p has a floor of 1/(B+1) = 0.000999. Times any Holm multiplier ≥ 51 it exceeds 0.05, so with
  families of 96-192 tests the A7 "present" rule could never pass, whatever the effect size.
- **Used:** p from the bootstrap SE (normal approximation, SE = CI width / 3.92), Holm-adjusted. Both versions are
  stored for every test (`p_holm`, `p_holm_literal`).
- **Results under the literal version:** the A7 "present" flag is False for every test, including the L2 liquidity BSS,
  whose 95% CI is [0.148, 0.168] on 1m at H = 60 (smallest literal p_Holm = 96 × 0.000999 = 0.096). This shows that the
  rule is degenerate, not that the skill is absent. The substantive TEST conclusions do not depend on C1: the
  liquidity and first-passage CIs sit far from 0, and the path, direction, trade and invalidation results are null
  under both versions.
- **Exception:** the WF-dev I3 withdraw pass exists only under the SE version (C4).
- **Timing:** this change was written into `e17summ.py` at 2026-11-29 07:37 UTC, one minute after the first (buggy)
  TEST evaluation (07:36). It is therefore not blind to TEST.

**C2. Session-id bug in the first run; TEST was seen twice.**
- **The bug:** in run 1 (2026-11-28 21:08 → 2026-11-29 07:37), the session id divided pandas-3 `datetime64[us]` values
  by nanoseconds-per-day. Every dataset collapsed into 1-5 session ids, so prior-session extremes were almost never
  pools.
- **Discovery:** it was found after run 1 had been evaluated on DEV and TEST. Those outputs are kept unchanged in
  `out/run1_bug_sessid/`.
- **Fix and rerun:** the session id now comes from `datetime64[D]` (`e17feat.py`). Every dataset was rerun from
  scratch (07:48-08:01), DEV choices were re-frozen under a new hash (08:10), and TEST was evaluated once more
  (08:14).
- **Nothing else changed between the runs** apart from C1. The DEV choices changed only for 1h: the usable set lost
  H = 60 and the default moved from 10 to 20.
- **Impact:** after the fix, the prior-session extreme is the selected target in ≤ 5.7% of scenarios (B0).

**C3. Generic touch surface p̂(d, R) for O1.**
- **Part A:** "levels at fixed distances, isotonic in d".
- **Implemented:** the empirical survival function of the training-origin maximum excursions (both sides) over R
  bars. This is the exact touch rate for a level at every distance d, monotone by construction, without binning.

**C4. The A7.4 invalidation choice was not hash-frozen.**
- **Part A:** A7.4 makes the invalidation defaults a WF-dev decision ("per A6"). `dev_choices.json` froze only the
  horizon, band and cost choices.
- **What exists instead:** the WF-dev invalidation decision is a deterministic function of `results_dev.json`, which
  was saved at 08:10 before the TEST run. `decisions_dev.json` was regenerated from it at 08:14, together with the
  TEST summary.
- **The conflict:** the WF-dev decision says "withdraw on I3" (15m, 1h; SE-p only); TEST does not confirm it.
- **Resolution:** I report both and recommend against I3 withdrawal (B4). This is a post-TEST judgement: the
  confirmatory set failed to replicate a DEV result whose significance depended on C1.

**C5. Added after TEST was read (descriptive only, no decision uses them):**
- `e17trade_desc.py`: spec 28.3 metrics, per instrument and per vol tercile;
- `e17_verify3.py`: the independent recomputation;
- the I3 re-anchored-coverage observation in B3.

**C6. Matched random entries.** Random origins are drawn from all valid origins of the same dataset and the same
evaluation block that have a full 120-bar window, not only from scenario origins. This is consistent with A4 "random
valid origins of the same dataset and split".

**C7. PBO rows.** The CSCV PBO uses all out-of-sample rows (the 4 WF-dev blocks plus TEST), aggregated by session day.
Part A did not specify the rows.

**C8. 15m family.** It contains one dataset (NQL_15m), so the "≥ 2/3 of datasets" criterion reduces to that dataset,
and its bootstrap resamples one instrument's days.

---

## Part D · DESIGN IMPLICATIONS FOR APEX (R8)

1. **Horizon is part of every forecast's identity.** Fit the touch and first-passage surfaces (L2/L3, F3) and the U3
   bands separately for each H the user can select. Never reuse a 5-bar surface or band at another H, or rescale it by
   √H (B2: −42 to −45 pp touch bias, 28-30% band coverage). A user-facing "horizon" input must switch to that
   horizon's own fitted tables.
   [R10: the −42 to −45 pp and 28-30% figures are for the *unrescaled* transfer and do not measure √H rescaling.
   √H-rescaled bands cover 0.71-0.78. That is not flagged by the pre-registered ±10 pp rule, although the tercile
   criterion fails on 5m/15m/1h. The √H-scaled Brownian touch formula L1 over-predicts by 4-6 pp at H ≤ 20 and is
   roughly calibrated at long H on 1m/5m/15m. Fitting per H remains the better rule, but B2 does not show that √H
   rescaling is catastrophic.]
2. **Target-specific labels.** The liquidity-touch and first-passage probabilities are the only forecast numbers with
   out-of-sample skill and calibration at every horizon. Label them as such ("touch within H", "target before stop
   within H"). They must never be shown as "win probability" or "direction probability": the trade outcome is negative
   net, and F3 as a win probability has BSS −0.30 to −0.39 at H = 5.
   [R10, three qualifications:
   - They are the only *probability* forecasts with skill. The magnitude quantiles G2/G3 also have present and
     meaningful skill, in 16 cells (1h and 15m, H ≥ 40).
   - The touch/first-passage skill is distance geometry (B1 T2, GENERIC benchmark). Any level at the same ATR
     distance gets the same probability, so the label must not suggest that the pool itself is special.
   - Calibration holds pooled. Per instrument it fails in 29/136 (L2) and 24/136 (F3) cells, mostly CME/CL 1h, so
     per-instrument tables are needed.]
3. **Direction:** show no directional probability at any horizon. The bias colour stays descriptive.
4. **Path:** keep E1's zero-drift scenario cone. The Kalman local trend (slope variance → 0 under MLE [R10: on
   CME/NQL; interior on BTC_1h and CL_1h, where the extrapolated slope makes P3 worse]), rolling
   regression (3-42% worse) and regime-conditioned drift all fail to improve it at any H. The DOL target remains a
   separately labelled scenario endpoint, not a drawn route.
5. **Cone:**
   - use the vol-tercile empirical quantiles per H (U3), re-anchored every bar;
   - state "80% of closes at H", not "the path stays inside": only 17-59% of paths stay entirely inside;
   - widen the cone after a TR ≥ 3·ATR shock, pending a follow-up test;
   - on 15m, flag the band as provisional beyond 20 bars (TEST tercile miscoverage).
   - [R10b: fit the U3 quantiles per instrument, as for L2/F3 in item 2. The pooled pass hides 49 of 136 failing
     dataset × H cells on TEST (R10.5). Every CME 5m set under-covers at H ≥ 40-60, YM_1h fails at every H, and
     NQL_1h over-covers at H = 10-60. Treat the CME 5m/1h cone beyond about 40 bars as provisional.]
6. **Magnitude:**
   - the vol-tercile (or blended-unit) quantiles of |move|/ATR add 2-6% pinball skill only on 1h and 15m at H ≥ 40
     (present but < 2% at H = 20);
   - on 1m and 5m the unconditional per-H quantiles are as good;
   - never use the Gaussian √H magnitude (worse everywhere) [R10b: worse in 29 of 32 cells, as corrected in B1 T4;
     the 3 exceptions (15m, H ≥ 80) have CIs spanning 0, so it is never demonstrably better].
7. **Invalidation:** "invalidated" means the boundary is touched. I1-I4 events only re-anchor the cone (and widen it
   after shocks); they do not hide the scenario. This satisfies spec §16.4 ("do not continue displaying a forecast
   after its defining conditions have clearly failed"): the defining condition is the boundary, and the probabilities
   are recomputed from current geometry every bar.
8. **Style presets:**

   | style | chart | horizon range | default |
   |---|---|---|---|
   | Scalping | 1m | 60-120 bars | 60 |
   | Day | 5m | 10-120 bars | 10 |
   | Day | 15m | 5-20 bars | 5 |
   | Swing | 1h | 10-120 bars | 20 (60 acceptable) |

   Below these ranges, round-trip costs exceed 10% of the typical move.
   [R10, Swing row: TEST supports 20-120 only, because H = 10 fails the cost rule on BTC_1h in TEST (B4). Making
   H = 60 "acceptable" overrides the frozen WF-dev exclusion after TEST was read, so it is a post-TEST judgement.
   The frozen WF-dev usable set is {10, 20, 40, 80, 100, 120}.]

### Caveats

- The CME 1m/5m datasets span only about 3 months (2026-01 → 2026-04); CME 1h spans 13 months. Pooled results are
  dominated by NQL (2022-2025) and BTC (2016-2025). GC is excluded; CL is used at 1h only.
- TEST was evaluated twice (C2), and C1 was introduced after the first look. The null findings are robust to this.
  The positive liquidity and first-passage findings have CIs far from zero and match WF-dev to within ±0.03 BSS.
  [R10b: within ±0.035. One of the 96 L2/L3/F3 cells is beyond 0.03: 1h L2 at H = 100, TEST − WF-dev = −0.034.]
- The block bootstrap resamples session days jointly across instruments but cannot capture longer regime dependence.
  Single-family results (15m) are weaker.
- All results use the length-5 pivot pool definition and the nearest-pool scenario of A3. Other pool hierarchies
  (E3: neutral) were not re-tested here.
- No separate "previous-high/low target model" (spec 28.2) was fitted. The prior-session extreme is part of the pool
  set, and E3 found prior-day labels neutral.
- [R10] Pooled calibration hides per-instrument failures: U3 fails in 49/136, L2 in 29/136 and F3 in 24/136
  dataset × H cells. The touch skill is generic distance geometry. The NQL dataset of every family is built from
  the same NQ 1-minute history (registry source `Dataset_NQ_1min`), and NQL dominates the 1m/5m/15m pools. The four
  families are therefore not independent replications. See "Red-team verification (R10)".

---

## Red-team verification (R10)

Written 2026-12-04 (R10 red-team pass; a first partial pass ran on 2026-12-03). That pass was interrupted before
it filled two result cells of R10.1. A **second, independent R10 pass (R10b, 2026-12-04)** did not trust the first
one. It re-verified it with its own code, completed it, and made 9 further corrections, marked "[R10b …]". See
R10.9.
- **Code:** `apex/validation/python/experiments/E17_horizons_targets/r10/`, made up of `r10_rerun.py`,
  `r10_lookahead.py`, `r10_claims.py`, `r10_indep.py`, `r10_eval_repro.py`, `r10_kalman.py`, `r10_generic.py` and
  `r10_tablecheck.py` (first pass), plus `r10b_second_pass.py` (second pass; it shares no code with the `r10_*.py`
  files).
- **Outputs:** `out/r10/` (git-ignored).
- **What R10 left untouched:** no E17 production file (`e17*.py`) and no file in `out/` outside `out/r10/` was
  changed. Part A (still identical to `out/prereg_frozen.md`, SHA-256 `0daeb889…2b759`) and Part C are unchanged.
- **Edits:** corrections inside Parts B and D are marked "[R10 …]".

**Verdict: confirmed with corrections.**
- **What stands:**
  - every headline number reproduces exactly, and no leakage was found;
  - the null results stand: no directional skill, the random walk is not beaten, the trade outcome is net-negative,
    and no invalidation rule passes the withdraw test;
  - the per-horizon transfer danger stands.
- **What was corrected:** the interpretation.
  - The touch and first-passage skill is distance geometry, not a pool property.
  - The Kalman mechanism was misattributed.
  - Pooled calibration hides per-instrument failures.
  - On TEST the 1h usable set is 20-120, not 10-120.
  - Several Part D statements overreach.
  - 13 smaller numeric slips were fixed: 8 table cells and 5 text ranges.
- **Second pass (R10b, R10.9).** Independent code confirms all of the above. 17 of 17 datasets rerun bit-identical,
  and the evaluation reruns byte-identical. Nine more slips are corrected. The most material are:
  - net trade R is significantly negative in only 22 of 32 cells; the other 10 (5m and 15m) are ≈ 0, not negative;
  - the 1h edge CI also excludes 0 at H = 40;
  - the U3 cone must be fitted per instrument.

### R10.1 What was reproduced

| # | check | scope | result |
|---|---|---|---|
| 1 | Pre-registration and DEV freeze | report vs `out/prereg_frozen.md`; `dev_choices.json` | The frozen file appears verbatim at offset 0 of this report. Both SHA-256 values match their stamp files. A fresh `dev_choices.json` from the unchanged code (check 3) has the frozen hash `4c2c8ed9…bcd3d`. |
| 2 | Bit-identical rerun of `e17run.py` (`r10_rerun.py`, written to `out/r10/rerun/`) | all 17 datasets × 66 stored arrays | All 17 × 66 arrays are bit-identical (`out/r10/rerun_compare.txt`), with every Kalman MLE and every split size unchanged. The first pass covered 16 datasets. NQL_1m was interrupted and was rerun to completion by the second pass (`out/r10/rerun3_NQL_1m.log`). |
| 3 | End-to-end evaluation rerun (`r10_eval_repro.py`): unchanged `e17eval.py` and `e17summ.py` in a sandbox, fixed bootstrap seeds | WF-dev and TEST, 4 families | The fresh `dev_choices.json` has the frozen SHA-256 `4c2c8ed9…bcd3d`. `results_dev.json`, `results_test.json`, `decisions_dev.json`, `decisions_test.json` and `summary_test.md` are byte-identical to the originals (`out/r10/evalrepro.txt`; `cmp` by the second pass). Every CI, p-value, Holm decision, PBO and DSR therefore reproduces exactly. |
| 4 | Independent reimplementation from raw bars (`r10_indep.py`): own list-scan pivots and pools, own PAV isotonic, sklearn logistic, own U3/P1/trade code | NQL_1h, ES_5m, RTY_1m, CL_1h, NQL_15m, BTC_1h; TEST; H = 5/20/60/120 | Identical: TEST origins, side s, a, b, tercile, lvr, touch times, every label. L2 and F3 predictions: max diff 0. D6: ≤ 1.3e-13. U3 coverage, P1 ratio, trade n and net R: equal to 4 decimals. In all 6, the last training label bar precedes the first TEST origin, so the 121-bar purge holds. |
| 5 | Lookahead perturbation (`r10_lookahead.py`): every bar after a cut N replaced by a random walk | NQL_1h and ES_5m; cuts inside TEST and inside wf3 | At t ≤ N, nothing changes: no prediction, feature, label with t + 120 ≤ N, or Kalman parameter. Only lm*_phat differs, the landmark outcome term, which by design uses bars after t + j. **Positive control** (purge = 0): the perturbation then reaches pre-cut predictions (ES_5m pliq changes in 6 of 6 rows; NQL_1h pdir, qmag and u3term change), so the test has power. |
| 6 | Report tables vs JSON (`r10_tablecheck.py`) | 922 cells in B0-B4, at printed precision | 8 rounding slips of ≤ 0.001 in 7 places, corrected (R10.6). A rerun on the corrected report gives 0 mismatches in 922. |
| 7 | Text claims vs JSON (`r10_claims.py`, plus inline checks) | about 120 numeric statements | 5 wrong numeric ranges, 1 wrong factual claim (the Swing TEST set) and 6 interpretive overclaims, corrected (R10.6) |
| 8 | Timeline (file mtimes and logs) | C1, C2 | C1 was written one minute after the first, buggy TEST evaluation, as disclosed. `e17eval.py` was not modified after the final TEST evaluation. Run 1 (`out/run1_bug_sessid/`) and run 2 differ by small amounts, and no conclusion changes, consistent with C2. |

### R10.2 Leakage and overfitting audit

- **Future pivots.** A length-5 pivot becomes a pool only at p + 5. The independent list-scan engine (check 4)
  reproduces s, a and b exactly, and the perturbation test (check 5) shows that no pre-cut pool depends on later bars.
- **Incomplete higher-timeframe bars.** E17 has no cross-timeframe features. The 5m/15m/1h bars are resampled with
  label = left and closed = left, and every feature at origin t uses bars ≤ t. At most one partial final bar per
  dataset is possible, which is negligible.
- **Full-sample normalisation.** None found:
  - D6 is standardised on training rows;
  - the percentile rank uses the past 500 bars;
  - ATR is a causal RMA;
  - the vol-tercile cuts, isotonic bins, logit coefficients, γ_k and band quantiles are fitted on training rows only.
- **Target overlap and purge.** A training origin needs orig + 121 ≤ the first evaluation origin. Since 121 = max H + 1,
  no training label window reaches the evaluation block. The Kalman MLE uses bars before the first evaluation origin.
  Both were verified independently.
- **Feature selection or tuning on TEST.**
  - The features, bins (0.25 ATR), logistic C and model lists are fixed in Part A.
  - The only estimated hyperparameters are the Kalman variances, fitted by training MLE.
  - The DEV choices were hash-frozen before the final TEST run, and that run reproduces (checks 1 and 3).
  - Disclosed post-TEST changes (C1, C2, C4) do not move a substantive conclusion. R10 checked this against both
    p-value versions stored in the JSON.
  - One undisclosed post-TEST judgement was found: Part D's "Swing 60 acceptable" overrides the frozen exclusion. It
    is now labelled.
- **Statistics.**
  - The block bootstrap resamples session days with a block length that grows with H (1h at H = 120: 8 days).
  - Holm is applied over the declared families. DSR covers the 32 trials, and PBO uses CSCV.
  - The C1 SE-based p is a normal approximation. It is irrelevant for L2/F3, whose CIs are far from 0, but it decides
    the marginal WF-dev I3 cells (C4).
- **Costs.** The E16 BASE round-trip costs are used, with BTC at 12.5 bp. The gross−net gap in R is flat across H, as
  it must be: 0.0973-0.0976 R on 1m and 0.0886-0.0915 R on 1h.
- **ML.** E17 fits no ML model and has no `deploy_candidate.json`. For Pine feasibility see R10.7.

### R10.3 Kalman local linear trend: profile likelihood and decomposition (`out/r10/kalman.txt`)

For each dataset, q_β was fixed on a grid, (r, q_μ) were re-maximised by Nelder-Mead on the TEST-fit training span,
and ΔLL = LL(q_β) − LL̂ is reported. A drop > 1.92 rejects at 5% (χ²₁). The stored LL̂ was recomputed exactly for
every dataset. The P3 forecast on TEST origins was then split into its level part (μ_{t|t} − C_t)/ATR and its slope
part k·β_{t|t}/ATR.

| dataset | q̂_β (TEST fit) | ΔLL at q_β = 1e-4 / 1e-3 / 1e-2 | sd β_{t\|t}/ATR (TEST) | H = 120 PMAE ratio: level-only / slope-only / full P3 |
|---|---|---|---|---|
| NQL_1m | 1.1e-06 | −32.9 / −367.3 / −2168.2 | 0.0010 | 1.0002 / 0.9991 / 0.9992 |
| RTY_1m | 2.2e-05 | −1.3 / −17.8 / −120.3 | 0.0046 | 0.9998 / 1.0050 / 1.0048 |
| NQL_5m | 3.5e-06 | −7.5 / −57.2 / −563.0 | 0.0014 | 1.0002 / 0.9987 / 0.9989 |
| ES_5m | 4.5e-05 | −0.1 / −4.2 / −33.7 | 0.0024 | 1.0001 / 1.0016 / 1.0017 |
| NQ_5m | 8.7e-05 | −0.0 / −2.3 / −26.8 | 0.0047 | 1.0002 / 1.0017 / 1.0019 |
| NQL_15m | 1.3e-05 | −1.7 / −13.6 / −149.9 | 0.0022 | 1.0001 / 0.9974 / 0.9975 |
| NQL_1h | 2.1e-09 | −0.2 / −3.2 / −24.4 | 0.0029 | 1.0001 / 0.9840 / 0.9840 |
| ES_1h | 3.3e-09 | −0.0 / −1.3 / −15.4 | 0.0035 | 0.9998 / 1.0091 / 1.0088 |
| YM_1h | 1.2e-09 | −0.0 / −1.8 / −14.1 | 0.0051 | 0.9999 / 1.0443 / 1.0443 |
| RTY_1h | 3.3e-09 | −0.0 / −1.5 / −15.4 | 0.0024 | 0.9997 / 0.9991 / 0.9988 |
| CL_1h | 1.2e-03 | −0.7 / −0.0 / −7.7 | 0.0086 | 0.9998 / 0.9873 / 0.9871 |
| BTC_1h | 2.6e-03 | −26.1 / −5.2 / −33.4 | 0.0336 | 1.0003 / 1.0881 / 1.0882 |

- **"Slope variance → 0" is a genuine likelihood result on the 10 CME/NQL datasets.** The longer the series, the more
  sharply a moving slope is rejected.
- **BTC_1h is the exception:** an interior MLE, q_β = 1e-4 rejected, and a slope sd 4-34× larger than elsewhere.
- **The P3 deviation from the RW is the slope term.** At H = 120 the slope-only ratio equals the full P3 ratio to
  ±0.0003. The level-only ratio is 0.9997-1.0014 in all 12 datasets and all three H checked (20, 60, 120).
- **The B1 statement that the deviation comes from the level offset was therefore wrong, and is corrected in place.**
  The frozen slope is the training drift, extrapolated linearly: favourable where TEST drifted the same way (NQL_1h;
  CL_1h at H = 120 only), harmful where it did not (YM_1h, BTC_1h).

### R10.4 GENERIC benchmark: is the selected pool special? (`r10_generic.py` → `out/r10/generic.txt`)

**Question and decision rule.** Both were written in the script header before it was run.
- **Question:** is the selected pool touched more often (magnet) or less often (barrier) than an arbitrary price
  level at the same ATR distance?
- **Benchmark GEN_bias:** for a scenario with s = ±1, the training survival function of the same-side maximum
  excursion over H, taken over the training origins whose structure bias equals s. It is fitted per dataset, split
  and H on exactly the E17 training origins.
- **Decision rule:** if |BSS(L2) − BSS(GEN_bias)| < 0.01 and |CITL(GEN_bias)| < 0.03, the skill is generic geometry.
- **Status:** descriptive. It has 64 comparisons, no Holm correction, and was run after TEST had been read.
- **Label identity:** y_liq = 1{own-side excursion ≥ a} was checked on every scenario row of all 17 datasets and
  holds everywhere.

| split | family | BSS L2 (H = 5 → 120) | L2 − GEN_bias, range | cells with CI < 0 / > 0 | CITL L2, range | CITL GEN_bias, range |
|---|---|---|---|---|---|---|
| TEST | 1m | 0.256 → 0.115 | −0.0023 to −0.0003 | 2 (H = 5, 10) / 0 | −0.0014 to +0.0070 | −0.0032 to +0.0046 |
| TEST | 5m | 0.248 → 0.104 | −0.0025 to −0.0011 | 2 (H = 5, 10) / 0 | −0.0130 to −0.0006 | −0.0160 to +0.0031 |
| TEST | 15m | 0.222 → 0.117 | −0.0033 to +0.0009 | 2 (H = 5, 10) / 0 | −0.0135 to +0.0184 | −0.0031 to +0.0266 |
| TEST | 1h | 0.185 → 0.083 | −0.0069 to +0.0014 | 3 (H = 5, 10, 20) / 0 | −0.0260 to −0.0122 | −0.0039 to +0.0044 |
| WF-dev | 1m | 0.255 → 0.113 | −0.0026 to −0.0011 | 5 (H = 5, 10, 20, 80, 100) / 0 | +0.0033 to +0.0056 | −0.0003 to +0.0029 |
| WF-dev | 5m | 0.233 → 0.094 | −0.0031 to −0.0006 | 4 (H = 5, 10, 20, 120) / 0 | +0.0021 to +0.0049 | +0.0015 to +0.0063 |
| WF-dev | 15m | 0.218 → 0.103 | −0.0049 to −0.0008 | 1 (H = 10) / 0 | −0.0009 to +0.0140 | +0.0052 to +0.0205 |
| WF-dev | 1h | 0.198 → 0.112 | −0.0071 to −0.0025 | 2 (H = 5, 10) / 0 | −0.0303 to −0.0138 | −0.0126 to +0.0064 |

- **Result.** In all 4 families and both splits the rule says "generic geometry". The arbitrary level at the same
  distance is never worse than L2 (no CI > 0) and is often slightly better. Its estimate uses all training origins,
  not only the scenario rows, and is not binned.
  - The unmatched version GEN_both (both sides, all origins) gives the same picture, with |CITL| ≤ 0.021 on TEST.
  - There is no material magnet or barrier effect.
    - On 5m at H ≥ 40, pools are touched 1.1-1.6 pp more than a generic level on TEST, but 0.15-0.30 pp less on
      WF-dev: the sign does not replicate.
    - On 15m at H ≥ 40 they are touched 1.4-2.7 pp less on TEST and 0.6-2.1 pp less on WF-dev. That is a small
      barrier tendency, below the ±3 pp threshold, in a single dataset.
- **Implication.** E17's "liquidity" probability is the probability that price travels a distance within H. That
  distance is set by where the nearest pool happens to be, but the pool itself adds nothing measurable to the
  probability. The same holds for F3, whose inputs are a, b, H and lvr only.
  - Wording: APEX may label it "P(price reaches this level within H)". It should not present it as evidence that
    liquidity attracts price.
  - Practical upside: the surface can be estimated from every bar's excursions, which gives more data and no
    pool-specific labels (R10.7).
- **Side observation.** On 1h, L2 under-predicts the touch rate (CITL −0.012 to −0.026 on TEST, and −0.0303 at H = 60
  on WF-dev, the knife-edge that excluded H = 60 from the Swing set). GEN_bias does not (|CITL| ≤ 0.013 on both
  splits). The 1h L2 calibration miss is therefore most likely an estimation artefact of the binned scenario-row
  surface (fewer rows, 0.25-ATR bins), not a property of the target. R10 did not isolate which of the two causes it.

### R10.5 Per-instrument calibration (descriptive; `out/r10/u3_per_dataset.txt`, `out/r10/prob_per_dataset.txt`)

The A7 calibration rules apply to the pooled family. R10 applied the same bounds per dataset on TEST:
- U3: ±5 pp pooled and every tercile ±8 pp;
- L2/F3: ECE ≤ 0.05 and |CITL| ≤ 0.03 (slope not checked).

The table lists the number of the 8 H that fail.

| dataset | U3 band | L2 touch | F3 first passage |
|---|---|---|---|
| NQL_1m, ES_1m, NQ_1m, YM_1m, RTY_1m | 0 | 0 | 0 |
| NQL_5m | 0 | 0 | 0 |
| ES_5m | 5 (H = 40-120) | 2 (H = 100, 120) | 3 (H = 80-120) |
| NQ_5m | 5 (H = 40-120) | 0 | 2 (H = 60, 80) |
| YM_5m | 4 (H = 60-120) | 3 (H = 80-120) | 0 |
| RTY_5m | 4 (H = 60-120) | 4 (H = 10-60) | 1 (H = 40) |
| NQL_15m | 5 (H = 40-120) | 0 | 1 (H = 120) |
| NQL_1h | 4 (H = 10-60, over-coverage) | 0 | 0 |
| ES_1h | 5 (H = 10-80) | 6 (H = 20-120) | 5 (H = 40-120) |
| YM_1h | 8 | 3 (H = 60-100) | 2 (H = 10, 120) |
| RTY_1h | 4 (H = 10, 60-100) | 4 (H = 20, 40, 100, 120) | 5 (H = 10, 20, 80-120) |
| CL_1h | 5 (H = 40-120) | 5 (H = 20, 60-120) | 5 (H = 40-120) |
| BTC_1h | 0 | 2 (H = 20, 40) | 0 |
| **total (of 136)** | **49** | **29** | **24** |

- **1m.** Calibrated per instrument everywhere.
- **5m and 1h.** The pooled passes are carried by NQL_5m and BTC_1h (73k of 105k 1h scenario origins).
- **The CME 5m long-H band under-coverage is systematic.** All four instruments are at 0.69-0.75 at H = 120.
- **The CME 1h cells are small.** Their TEST span is about 4 months, so part of their failures is noise.
- **Caveat.** These per-dataset tables carry no multiplicity control.
- **Design consequence.** APEX must fit and monitor its tables per instrument. A family-pooled table would be
  miscalibrated on ES/YM/RTY/CL 1h.

### R10.6 Corrections made (all in place, marked [R10 …])

Numbers:
1. **Table rounding slips (8 cells in 7 places), corrected:**
   - path 1m P1 H = 20: 1.088 → 1.087;
   - path 1h P1 H = 60: 1.199 → 1.198;
   - B2 15m F3 BSS 5→60: −0.180 → −0.179;
   - B3 1m I1 O1: +0.007 → +0.006;
   - B3 15m I1 CI: [−0.013, 0.089] → [−0.012, 0.088];
   - B3 15m I4 CI upper: 0.037 → 0.036;
   - B3 1h I2 fire rate: 0.23 → 0.22.
2. **T1 AUC:** 0.49-0.53 holds for D6 only. All five models give 0.47-0.53, minimum 0.468 (D3, 15m, H = 40).
3. **T2 L1 gap to L2:** 0.017-0.030 at H = 5 and 0.006-0.030 over H ≤ 20 (was "0.02-0.03").
4. **T3 F2 gap to F3:** up to 0.034 (was "within 0.03").
5. **T4 G1:** worse than G0 in 29 of 32 cells, not "everywhere". On 15m at H = 80/100/120 it is +0.002/+0.010/+0.004,
   with CIs spanning 0.
6. **T6 F3-as-win ECE at H = 5:** 0.25-0.30 (was 0.26-0.31).

Interpretation:

7. **T5 Kalman mechanism.** The deviation comes from the slope term, not the level offset. BTC_1h has an interior
   q_β (R10.3). Part D item 4 is qualified accordingly.
8. **T2 GENERIC benchmark added.** The touch skill is distance geometry (R10.4). Part D item 2 now says so.
9. **Per-instrument calibration added** to B1 (L2/F3 and U3) and to the caveats (R10.5).
10. **T6 matched random.** The 1h negative edge measures the timing of scenario origins, not target/stop placement,
    because the random entries copy a and b.
11. **B3 "fully explained by geometry"** is softened to "no evidence beyond geometry". At H = 120 on TEST, I3 is
    negative with unadjusted CIs excluding 0 in 1m, 5m and 15m, with the same sign on WF-dev. Holm is not significant.
12. **B4 Swing TEST re-check.** It passes for 20-120, not 10-120, because H = 10 fails the cost rule on BTC_1h in TEST
    (0.154). Part D item 8 now states this, and labels "60 acceptable" as a post-TEST override of the frozen
    WF-dev set.
13. **Part D item 1.** The −42 to −45 pp and 28-30% figures belong to the unrescaled transfer, not to √H rescaling.
    √H-rescaled bands cover 0.71-0.78, and L1 (a √H model) is 4-6 pp off at short H.
14. **Part D item 2.** "Only forecast numbers with skill" is qualified: G2/G3 magnitude skill exists in 16 cells. The
    geometry caveat and the per-instrument caveat are added.
15. **B4 invalidation item 2.** "None carries information beyond geometry" is changed to "none passes the
    pre-registered test", with the WF-dev count (10/48 O1 significant vs 1/48 on TEST) and the I3 lean.

No code change was needed. R10 found no defect in `e17*.py` that alters any stored number. Every R10 analysis lives
in `r10/`.

### R10.7 Pine feasibility of the Part D recommendations

- **Touch probability.** Given R10.4, the cheapest valid on-chart estimator is the empirical survival function of
  past maximum excursions in ATR units, per H.
  - Per bar it needs one running max/min over the last H bars, plus a sorted array or a fixed-bin histogram per H.
  - Only origins whose H-bar window has completed (origin ≤ t − H) may enter the sample; otherwise the estimate looks
    ahead.
  - With 8 H × about 5,000 stored excursions, it stays well inside Pine's array limits. Offline per-instrument tables
    of the isotonic L2 bins work as well.
- **F3 first passage.** Four coefficients per H per instrument (an offline table), evaluated with one `math.exp`.
- **U3 cone.** Per-H, per-tercile q10/q90 tables, either offline or estimated on-chart under the same completed-window
  rule. For the per-k fan (k = 1..H), use the per-tercile power-law smoother a·k^α instead of storing H × 3 × 2
  quantiles. Re-anchoring at the current bar is trivial.
- **Invalidation.** Invalidation means a touch of the boundary, a single comparison per bar.
- **Scope.** None of this needs `request.security` or future bars. Everything required is computable causally in
  Pine v6.

### R10.8 Remaining caveats (not fixable by R10)

- **TEST was evaluated twice, and C1 was introduced after the first look.** Both are disclosed. R10 confirms that no
  substantive conclusion depends on them; the WF-dev I3 withdraw signal is the only result that does.
- **R10 analyses are descriptive and post-TEST.** This covers the GENERIC benchmark (R10.4) and the per-instrument
  tables (R10.5). They correct interpretations, not pre-registered decisions.
- **The families are not independent.** The NQL datasets of all four families come from one NQ 1-minute history
  (2022-12 → 2025-12; the source file is cut at the 1,048,575-row spreadsheet limit), and NQL dominates the
  1m/5m/15m pools.
- **CME 1m/5m TEST windows are about one month,** so per-instrument TEST statistics for them are imprecise.
- **E17's own brute-force label and kernel checks** (`e17_verify*.py`) were not rerun. The independent
  reimplementation (R10.1 check 4) covers the same fields for 6 datasets.
  [R10b: rerun since. All three reproduce byte-identical outputs (R10.9).]

### R10.9 Second red-team pass (R10b): what was re-verified, with independent code

**Why.** The first R10 pass was interrupted: R10.1 checks 2 and 3 had no result, and its NQL_1m rerun had not
finished. R10b treated E17 and the first pass as untrusted and re-derived the main claims of both with its own code.
- **Code:** `r10/r10b_second_pass.py`, which shares no code with `r10_*.py` and uses only `e17data.load` and the
  stored `.npz` arrays; and `r10/r10b_runverify.py`.
- **Outputs:** `out/r10/second_pass_{A..E}.txt`, `out/r10/rerun3_NQL_1m.log` and `out/r10/rerun_verify*.txt`.
- **Untouched:** no `e17*.py`, no first-pass `r10_*.py`, and no file in `out/` outside `out/r10/`.

| # | check (R10b) | result |
|---|---|---|
| 1 | NQL_1m rerun of the unchanged `e17run.py`, the dataset the first pass left unfinished | 66/66 arrays bit-identical; **17 of 17 datasets now reproduce bit for bit** |
| 2 | `cmp` of the first pass's sandboxed `e17eval`/`e17summ` rerun against the originals | `results_{dev,test}.json`, `decisions_{dev,test}.json`, `dev_choices.json` and `summary_test.md` are byte-identical |
| 3 | Hashes and timeline | `prereg_frozen.md` and `dev_choices.json` match their stamped SHA-256 values. The first 18,106 bytes of this report are byte-identical to `prereg_frozen.md`. No `e17*.py` changed after the final TEST evaluation (08:14 UTC on 2026-11-29) except the disclosed descriptive `e17trade_desc.py` and `e17_verify3.py` (C5). |
| 4 | Own reading of `e17run/feat/core/eval/summ.py` for leakage | No leakage found. **Purge:** `orig + 121 ≤ orig[e0]`. **Pivots and pools:** confirmed at p + 5, the pool stack stays monotone, and structure bias uses bars ≤ t. **Training-only fits:** every fit (logit standardisation, isotonic bins, D4 cuts, σ̂₁, tercile quantiles, γ_k, regime cells, `pwin_clim`) uses training rows. **Kalman:** the likelihood ends at the first evaluation origin − 1 and the forecasts use the filtered state, not the smoothed one. **Other:** `dev_bands` reads only DEV-fitted parameters. |
| 5 | Own numpy Kalman filter with the stored TEST-fit parameters (NQL_1h, YM_1h, BTC_1h, NQ_5m; H = 20/60/120) | The level-only, slope-only and full P3 ratios equal the R10.3 numbers and the stored P3 ratio to 4 decimals |
| 6 | Own per-dataset ECE/CITL and U3 coverage code (R10.5) | 49 / 29 / 24 failing cells of 136, the same cells as the first pass |
| 7 | Own structure-bias engine (plain loops from A3), forward excursions, window validity and origin set; GEN_bias for the 15m and 1h families (7 datasets) on TEST | The own origin sets equal E17's, and the label identity y_liq = 1{excursion ≥ a} holds. Own GEN_bias equals the first pass's (max diff 0). Family BSS and CITL equal `generic.txt` at all 8 H. |
| 8 | Brute-force scenario geometry from A3 on 3 datasets the first pass did not cover (YM_1h, RTY_5m, NQ_1m; 500 random TEST scenarios each) | 0 mismatches in T/a, I/b, y_liq and y_fp over 1,500 scenarios and 11,695 (origin, H) labels |
| 9 | E17's own `e17_verify.py`, `e17_verify2.py` and `e17_verify3.py`, rerun with output redirected | All three outputs are byte-identical to `out/verify{,2,3}.txt` |
| 10 | Headline ranges of Parts B/D and of the first-pass corrections re-read from the JSON (`second_pass_A.txt`, 56 lines), plus `r10_tablecheck.py` rerun on the edited report | All headline ranges reproduce (e.g. T1 BSS −0.0195..+0.0040; L2 ECE max 0.027; F3 31/32 calibrated; path min 0.9975; DSR max 0.0356 at 15m H = 80; transfer L2 5→60 ECE 0.419-0.448). Tables: 922 cells, 0 mismatches. The 9 text slips below were found. |

**Corrections made by R10b** (all in place, marked "[R10b …]"):
1. **R10.1 checks 2 and 3:** the empty result cells are filled (rows 1-2 above).
2. **B1 T6, first-pass edit:** the 1h edge vs matched random has a CI excluding 0 at H = 5, 20, **40** and 120. The
   first pass omitted H = 40 (−0.049 [−0.089, −0.009]).
3. **B1 T6 outcome:** "net negative at all 32 cells" is about point estimates. The net CI excludes 0 in only 22 of
   32. For 5m at H ≥ 20 and 15m at H = 20-80, net R is indistinguishable from 0.
4. **B1 T5, first-pass edit:** "slope-only = full P3 within 0.0003" holds at H = 120 only. The level part adds up to
   +0.0006 at H = 60 and +0.0014 at H = 20 (NQ_5m).
5. **B3 descriptive I3:** the 1m re-anchored gap at H = 60 is +0.3 pp, not +0.4 pp.
6. **B0:** the "origins" column is the directional count, with ties excluded. All valid origins at H = 60 number
   112,483 / 81,862 / 20,737 / 33,912.
7. **Part D item 6:** "Gaussian √H magnitude worse everywhere" becomes 29 of 32 cells, and never demonstrably
   better. The first pass fixed B1 but not Part D.
8. **Part D caveats:** WF-dev vs TEST agreement is ±0.035 BSS, not ±0.03 (1h L2 at H = 100: −0.034).
9. **Part D item 5:** the U3 cone must be fitted per instrument (49/136 per-dataset failures). The CME 5m/1h cone
   beyond about 40 bars is provisional.

**Assessment of the first R10 pass.**
- Its reproductions and its four new analyses hold under independent code. These are the profile likelihood, the
  GENERIC benchmark, the per-instrument calibration and the lookahead perturbation.
  - The lookahead perturbation was not rerun; its stored arrays were re-checked instead. Every pre-cut difference,
    in `lm*_phat` only, is at a row whose landmark t + j lies after the cut. There are 0 differing rows with
    t + j ≤ N in all 4 cuts × 3 H.
- Its 15 corrections were re-checked against the JSON. The two that R10b re-touched (items 2 and 4 above) were
  incomplete, not wrong in direction.
- **One nuance on R10.4.** GEN_bias is estimated from far more rows than L2 and without binning. Its small BSS
  advantage (≤ 0.007) is therefore partly estimation efficiency, not evidence against pools. The "no magnet, no
  barrier" conclusion rests on a different number: GEN_bias stays calibrated on the scenario rows themselves
  (|CITL| ≤ 0.027 on TEST). A magnet would make it under-predict there, and a barrier would make it over-predict.
  - The ±0.03 CITL tolerance cannot exclude a pool effect of up to about 2-3 pp.
  - The only consistent sign is a small barrier tendency on 15m at H ≥ 40, +1.4 to +2.7 pp on TEST.

**R10b verdict: confirmed with corrections.**
- E17's stored numbers are computationally exact. They reproduce bit for bit from raw data (17/17 datasets) and
  byte for byte through evaluation.
- No leakage, test-set tuning or undisclosed hyperparameter search was found. The only TEST-informed changes are the
  disclosed C1/C2/C4 and the first-pass-labelled Swing "60 acceptable".
- The substantive conclusions stand:
  - no directional, path or trade edge;
  - touch and first-passage probabilities are skilful and calibrated per H (pooled), and are distance geometry;
  - per-H fitting is mandatory;
  - no withdrawal on I1-I4; re-anchor the cone.
- The corrections are numeric precision and scope (per-instrument calibration, the CI status of the net trade
  result). None reverses a conclusion.
- **ML:** E17 fits no ML model and writes no `deploy_candidate.json`, so there is nothing to deploy-check.
- **Pine:** the R10.7 feasibility notes are sound.
  - Touch probabilities need only `ta.highest`/`ta.lowest` over completed windows and per-H histograms. Keep them
    split by structure bias for GEN_bias: 2 × 8 histograms, well inside the 100,000-element array limit.
  - F3 needs 4 coefficients per H and instrument.
  - The U3 cone is a per-instrument, per-H, per-tercile table.
