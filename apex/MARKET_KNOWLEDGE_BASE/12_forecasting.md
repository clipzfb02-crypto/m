# 12 · Forecasting and Forward Projection

**Author role:** R8, forecasting and probability calibration (mathematical forecasting engineer).
**Covers:** APEX ULTIMATE spec §14 (forecasting and forward projection engine). Also linked to §13 F (Forecast Quality Score), §15 (probability), §17 (clean chart), §18 (forecast alerts), §19.1 (repainting), §20 and §25. It also answers the APEX ∞ additions that touch forecasting: §16 (forecasting theory, horizons 5-120, six target definitions, invalidation), §23.1 (path requirements) and §28.4 (forecast metrics).
**Status:** research knowledge base (Phase 3). No production code was edited.
**Revision:** 2 (resume pass), 2026-11-28. The first complete version was written before a usage-limit interruption. In the resume pass every number was re-checked against the E1 report, the E4 report and the R8 check outputs (`r8_tools/out/*.json`), the synthetic check was re-run, and the corrections listed in §0.4 were applied. The E1 experiment report (same role) is the main evidence base. The companion document 13 was written in the resume pass.
**Companion:** `13_probability_calibration.md` (spec §15). Shared statistics live in `11_statistical_mathematics.md` (R5); this document cites its sections instead of repeating them.

---

## 0. Read this first

### 0.1 The decision in one paragraph

No candidate drift method beats a zero-drift random walk out of sample. The methods tested were regression extrapolation, momentum with decay, volatility-scaled drift, state drift, a bridge to the DOL target, and a shrinkage blend. The test covered 99 pre-registered cells: 6 CME futures at 5 minutes, 5 at 1 hour and BTC at 1 hour, at H = 20, 60 and 120 [E1]. Several of these methods are measurably *worse* than the flat line. What *can* be estimated honestly is the **uncertainty**. Horizon-specific empirical quantiles of past realised moves, conditioned on the volatility tercile, are calibrated to within about 2-3 pp of nominal once enough independent horizons are stored [E1]. APEX therefore draws:
1. **one Scenario Path**: the typical path of past moves that went the bias direction. It is linear in bars [R8-S], it ends at the conditional median move, and it is coloured by the bias state (green or red). Its label says it is a scenario and shows the scenario's measured track record;
2. **an uncertainty cone** (q10-q90), from rolling out-of-sample residual quantiles, which is optional but recommended as a minimal on-by-default cue;
3. **a structural invalidation level** with a random-walk race probability that has been calibrated on real bars [study:quant_pot]. *(R10: that calibration used DOL v2-style barriers on 6 CME 5-minute futures at H = 30; with APEX's structural invalidation level it is untested, F6.)*

The statistically optimal point forecast, the **Expected Path**, stays flat until the chart's own ledger proves directional skill, and the online evaluation scores it against the random walk on every confirmed bar.

### 0.2 Evidence conventions

- **[E1]**: `apex/research/experiments/E1_forecast_paths.md`. Pre-registered walk-forward experiment, re-run end to end on 2026-11-28 and read in full this session. Code: `apex/validation/python/experiments/E1_forecast_paths/`. Holdout is the headline result.
- **[E4]**: `apex/research/experiments/E4_regime_calibration.md`. Pre-registered; read in full this session.
- **[study:key]**: a combined study report `brief/study/<key>.final.md` (or `<key>.md` for the x1 lenses) in the session scratchpad. Numbers are quoted with the sample the study gives. "Verified by study B" means the study's second researcher re-opened the source.
- **[R8-I]**: new exploratory check run in this pass, `scratchpad/r8_tools/r8_cone_interp.py`, outputs `r8_tools/out/cone_interp.json` and `cone_interp_A8.json`. It tests √k interpolation of the cone between anchor horizons, an item E1 left NOT RUN. It reuses E1's loader on data that E1 had already seen, so it is **post hoc and exploratory**. Its pass rule was written into the script header before the run.
- **[R8-S]**: new descriptive check, `r8_tools/r8_scenario_shape.py`, output `r8_tools/out/scenario_shape.json`. It measures the shape of realised scenario paths. Nothing is fitted, so there is no holdout risk; it is still descriptive, not a skill test.
- **[R8-D]**: synthetic formula check, `r8_tools/r8_deff_sign.py` (design effect of overlapping direction outcomes). Synthetic numbers check formulas only.
- **[docs]**: the local Pine v6 mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`, opened this session: `visuals/lines_and_boxes.md` (polyline signature; 10,000 points; 100 polylines; `xloc.bar_index` up to 500 bars into the future); `reference/array.md` (`array.percentile_linear_interpolation`); `writing_scripts/limitations.md` (collections up to 100,000 elements); `reference/time.md`, cited via [study:quant_pot] (`time(..., bars_back = -j)` for expected future bar times, −1 … −500).
- Literature not opened in this session is cited through the study that verified it, or marked **(unverified)**.
- Line numbers refer to the frozen DOL Engine v2 copy `brief/baseline_v2.pine` (2,448 lines).
- The scratchpad can be cleared. The lead should copy `r8_tools/` to `apex/validation/python/experiments/R8_kb/` if it is to be kept; R8 was assigned only the two Markdown outputs.

### 0.3 New numbers produced in this pass

| Check | Result | Sample |
|---|---|---|
| [R8-I] √k interpolation, 6 anchors {H/6, …, H} | Between anchors: \|coverage(interp) − coverage(direct)\| ≤ 0.6 pp; interval-score ratio 0.995-1.003. **Below the first anchor it fails**: +1.5 to +4.2 pp over-coverage, interval-score ratio up to 1.022. | 8,531 CME 5m, 1,442 CME 1h and 3,800 BTC 1h evaluation origins at H = 60; 7,703 CME 5m and 3,797 BTC at H = 120. W_g = 25·H per tercile. |
| [R8-I] 8 anchors {1, 3, H/6, …, H} | Max \|Δcoverage\| 1.0 pp (CME 5m, H = 120, k = 10: 0.810 vs 0.800); interval-score ratio ≤ 1.003. **Passes** the stated rule (≤ 1.5 pp, ≤ 1.01). *(R10: the 8-anchor set was added after the 6-anchor run failed below its first anchor, so this pass is post hoc on the same data.)* | same |
| [R8-I] single-anchor √(k/H) scaling from H | Over-covers short k by up to +6.3 pp (CME 5m H = 60, k = 5; at H = 120, k = 5: 0.861 vs 0.800); interval-score ratio up to 1.18 (CME 5m H = 120, k = 2). **Fails.** | same |
| [R8-S] shape of realised scenario paths, H = 60 | median(s·z_k \| s·z_H > 0)/median(s·z_H \| s·z_H > 0) lies within ±0.054 of k/H at every k in every pool, and the mean ratio within ±0.02. √(k/H) is off by up to 0.26. | 93,418 CME 5m, 26,267 CME 1h and 78,371 BTC 1h origins |
| [R8-S] conditional terminal magnitude | median \|z_60\| = 3.56 / 3.61 / 3.18 ATR14 (CME 5m / CME 1h / BTC). The conditional median given the scenario side equals the unconditional median of \|z\| to 0.01 ATR. | same |
| [R8-S] how clean realised scenarios are | Of the paths that *ended* on the scenario side, 54.8% / 59.1% / 50.0% at some point during the H bars went more than 1 ATR the other way, and 32.3% / 38.7% / 26.3% more than 2 ATR. | same |
| [R8-D] design effect of every-bar direction outcomes | deff/H = 0.60-0.72 in the 400-rep run (theory 1 + 2H(1 − 2/π) ≈ 0.73·H). Re-run in the resume pass: 0.72 / 0.60 / 0.69 at H = 20 / 60 / 120, identical to the first run (fixed seed). **R10 correction:** the 0.60 at H = 60 is Monte Carlo noise (400 reps give a relative SE of about 7%). A 3,000-rep re-run gives 0.70 / 0.73 / 0.73, and the exact finite-n theory gives 0.73 / 0.73 / 0.72. Use deff ≈ 0.73·H. | synthetic iid Gaussian, 400 reps × 6,000 origins (R10: 3,000 reps) |

### 0.4 Changes in the resume pass

- Verified against source outputs, unchanged: every E1 number in §0-§8 (re-located in `E1_forecast_paths.md` §3-§11), the [R8-S] shape and magnitude table, the [R8-I] interpolation summary, and every DOL v2 line reference (re-grepped in `baseline_v2.pine`).
- Corrected rounding slips in the [R8-I] and [R8-S] rows (§0.3, §3.10, §3.13): 4.1 → 4.2 pp, 1.023 → 1.022, 0.25 → 0.26, and the single-anchor maxima (+6.3 pp; interval-score ratio 1.18).
- **Substantive fix in §3.11.** The first version shrank the Expected Path's directional probability toward 0.5 using raw scenario hits, Σ(y − 0.5). That credits the window's drift as skill (always-up was right 53.7% of the time on CME 1h at H = 60 [E1 §5]) and quietly re-introduces the historical-drift method a2, which E1 rejected. The tilt now uses the drift-adjusted excess Σ(y − b_t) of §3.17 and doc 13 §3.17.
- Doc 13's section numbers cited here (§3.1 number types, §3.5 shadow ledger, §3.17 anytime-valid inference, §3.18 typed labels and the label gate, §3.19 survivorship-free readouts) match the companion document as written.

---

## 1. Scope and role in APEX

The spec (§14) asks the forecasting engine to answer six questions. This document maps each to an output and an evidence status.

| Spec question | APEX output | Module | Evidence status |
|---|---|---|---|
| 1. Current directional bias? | Scenario side s ∈ {−1, 0, +1}, read from the confirmed Bias state | M3 BIAS (input to M7) | Direction at H ≈ random walk [E1]; the bias is a *description of structure*, not a forecast |
| 2. Most relevant liquidity target? | Best target on the scenario side, drawn as an overlay, never as the path | M4 DOL | Reach ≈ a random level at the same distance [study:skeptic, calib_ml] |
| 3. Expected path under the current scenario? | **Scenario Path** P^S (one path, bias-coloured) | M7 FCST | Shape: E + [R8-S]; magnitude: empirical; direction: unproven |
| 4. What could invalidate it? | Structural invalidation level L_inv, a statistical range break, and the race P(target before L_inv) | M7 FCST + M4 DOL | Race maths correct; driftless race with forward variance has calibration slope 1.00 [study:quant_pot] |
| 5. How uncertain? | q10-q90 cone from rolling out-of-sample residual quantiles, tercile-conditioned, with live coverage | M7 FCST + M6 FQ | Calibrated within ±3 pp once n_eff ≥ 25 [E1 §8.3, post hoc on an already-seen holdout] |
| 6. Selected horizon? | H ∈ [20, 120], default 60; every statistic is kept per H | M7 FCST | Per-horizon statistics are mandatory (APEX ∞ §16.1) |

**Module IDs.** This document uses R5's proposed IDs from `11_statistical_mathematics.md` §1: M1 NORM, M2 REGIME, M3 BIAS, M4 DOL, M6 FQ, M7 FCST, M8 CAL and MV (the offline validation harness). The architect may rename them.

**What M7 FCST consumes and produces.**
- **Consumes:**
  - confirmed close C_t, ATR14_t (M1);
  - the volatility percentile and tercile (M2);
  - the confirmed bias state (M3);
  - the target and the opposing structural level (M4 and the structure engine);
  - optionally, the forward-variance clock V_t(j) (M1, [study:quant_pot] QPOT-05 / [study:ict_time] TIME-3).
- **Produces:**
  - the Scenario Path, the Expected Path, the cone quantiles at anchor horizons, L_inv and the scenario state;
  - the stored forecasts that M6/M8 score when they resolve;
  - alert events ("forecast direction changed", "forecast invalidated").

**Governing facts for forecasting** (each is detailed in §3):
1. Direction is close to a random walk at chart horizons; volatility is structured [E1; study:quant_regime; study:ict_time].
2. Every drift extrapolation tried is worse than, or no better than, zero drift out of sample. The in-sample "wins" vanish on the holdout [E1].
3. ATR-normalised moves are larger after quiet periods and smaller after loud ones. Unconditional bands under-cover in low volatility (0.63-0.73 at k = 60) and over-cover in high volatility (0.85-0.89) [E1].
4. Coverage depends on the number of independent horizons in the window (c = W/k), not on W itself. An "80%" band covers 0.68-0.79 at c = 5 and 0.78-0.80 at c ≥ 25 [E1 §8.3, post hoc].
5. Given that the scenario played out, the typical path is a straight bridge in bar time (or in average variance time). It is neither front-loaded nor √k-shaped [R8-S].
6. Bending the path toward the nearest liquidity level makes it measurably less accurate (2.3-6.7% worse MAE, all 9 cells significant), even when the bend is discounted by the historical reach rate [E1].

---

## 2. Classification table

E = established mechanics or mathematics; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Zero-drift random walk (flat median at last close) | E/A | strong | yes | Baseline. Nothing tested beats it [E1] |
| Historical mean drift | A | moderate (null) | yes | MAE 1.000-1.011 vs RW; it is buy-and-hold in disguise [E1]. R10: E1's power table shows the null is uninformative on CME 1h at H ≥ 60 and at H = 120 |
| Rolling OLS drift extrapolation (50/100/200) | C | strong (against) | yes | 7-118% worse than RW [E1] |
| Momentum with a fixed decay (DOL v2 style EMA of normalised returns) | C | strong (against) | yes | 6.5-23% worse [E1] |
| Fitted AR(1)/OU momentum decay, half-life | A | moderate (null) | yes | 0.997-1.006; the coefficient changes sign by instrument; slightly but significantly *worse* than RW on CME 5m and BTC at H = 60 [E1 §4.2 R10] |
| Volatility-scaled drift with a time-of-day clock | A | moderate (null as drift) | yes | 0.999-1.008; κ changes sign; significantly worse on CME 5m at H = 60, 1.006 [1.002, 1.011] [E1] |
| √time scaling and the volatility clock as a *time axis* | E/A | moderate | proxy (future bar times) | Valid for bands and shape; fails as a stand-alone PoT on GC/CL [study:quant_pot, ict_time] |
| State-dependent drift (structure bias × volatility tercile) | C | moderate (against, overfit) | yes | 6% better in sample, 2% worse out of sample [E1] |
| Target-aware bridge toward the DOL, weighted by reach rate | C | strong (against, as a point forecast) | yes | 2.3-6.7% worse, all 9 cells [E1] |
| Barrier effects (opposing pools or FVGs in the path) | D/C | weak (contested) | proxy | −2 to −3 pp per opposing FVG in [study:ict_liq], but the pre-registered E3 H4b test failed: the 1h coefficient comes from BTC only (CME-only +0.053, p 0.36) and OOS skill is nil [E3]; crowding is heterogeneous [study:academic_sr] |
| Trend-regime-conditioned scenarios | C | moderate (against) | yes | Trend labels have random-walk persistence; no momentum/reversion switch [E4 R5; study:quant_regime] |
| Shrinkage blend / ensemble of drift components | A | moderate (null) | yes | Converges to RW by design [E1] |
| Kalman local-level / local-trend, Bayesian model averaging | A | weak/none (for drift here) | yes | Local level ≈ lagged level (worse than last close); local trend = drift extrapolation |
| **Scenario Path** (bias-conditional bridge to the conditional median move) | E (shape) + A (magnitude) + C (direction) | moderate (shape) / none (direction) | yes | The one drawn path; explicitly conditional |
| **Expected Path** with a calibrated directional tilt | A | strong for the flat default; the tilt rule is untested (F5) | yes | Statistically correct point forecast |
| Empirical horizon-specific residual quantiles | A | strong | yes | Honest uncertainty [E1] |
| Volatility-tercile conditioning of the quantiles (U3) | A | moderate | yes | Removes the 13-27 pp tercile coverage spread [E1] |
| √k interpolation between anchor horizons (8 anchors) | A | moderate (exploratory, post hoc) | yes | ≤ 1.0 pp vs direct quantiles [R8-I] |
| Gaussian ±1.28σ√k or ATR·√k bands | C | moderate (against) | yes | Over-cover CME by up to 8 pp; fail the tercile test [E1] |
| Structural invalidation level | D (concept) / E (race maths) | weak (the rule is untested, F6; the geometry facts are strong) | yes | Must be confirmed by close; a touch is too noisy |
| Target-before-invalidation race (driftless, forward variance) | E/A | strong | yes | Slope 1.00 on 479,485 decided races [study:quant_pot] |
| Target position within the cone; reflection consistency | E/A | strong | yes | P(touch ≤ H) = 2·P(beyond at H), ratio 1.99-2.02 on real bars [study:quant_pot] |
| Point error vs RW (MAE/RMSE ratio, Diebold-Mariano) | A | strong | yes | Scored online and offline |
| Directional hit rate with Wilson CI vs drift baseline | A | strong | yes | Must use n_eff ≈ n/(0.75H) or non-overlapping origins |
| Interval coverage, tail rates, interval score | A | strong | yes | Gneiting-Raftery interval score (cited via E1) |
| Forecast Quality Score (M6) | A (components) | n/a (heuristic score) | yes | Built from sample adequacy and live coverage, never from direction agreement |
| Non-repainting recompute schedule | E | strong | yes | Confirmed-bar recompute; stored forecasts frozen |
| Higher-timeframe alignment as a forecast component (added by R10, §3.21) | D (claim) / C (as a drift or side rule) | moderate (against) | yes | Pre-registered E3 H3: no gain over distance; doc 14 §1.1: no skill at 20-120 bars |

---

## 3. Features

Notation (extends `11_statistical_mathematics.md` §1):
- t = the decision bar (its confirmed close). C_t = close. A_t = Wilder ATR(14) at t.
- H = selected horizon (20-120, default 60). k = 1..H indexes future bars.
- z_{t,k} = (C_{t+k} − C_t)/A_t is the normalised k-bar move from origin t. It is **knowable at t + k** (its realisation bar).
- g_t ∈ {0, 1, 2} is the volatility tercile at t:
  - p_t = `ta.percentrank(ATR14/close, 500)`;
  - g = 0 if p_t < 100/3, g = 1 if p_t < 200/3, else g = 2.
  - This is the definition E1 validated. It is computed from bars ≤ t.
- s_t ∈ {−1, 0, +1} is the scenario side, read from the confirmed Bias state (M3).
- Q̂_{k,g}(τ) is the empirical τ-quantile of realised z_{·,k} in tercile g (§3.12).

### 3.1 Zero-drift random walk and the flat median path (the baseline)

- **Classification:** E/A; strong.
- **Definition:** the point forecast P̂(t,k) = C_t for every k. It is the conditional median and mean of a martingale with symmetric increments. The flat line at the last confirmed close is the forecast every other path must beat.
- **Market mechanism:** in liquid markets, competition between informed traders, arbitrageurs and liquidity providers removes predictable drift at short horizons. Whoever takes the other side of a drift forecast is, on average, a counterparty with equal information. Remaining effects are small and time-varying (intraday R² 1.2% out of sample, Gao, Han, Li & Zhou 2018, verified via [study:ict_time] B2; cited by [study:quant_pot]).
- **Mathematical implementation:**
  - P̂_RW(t,k) = C_t, k = 1..H.
  - Terminal error in ATR units: e_RW(t,H) = −z_{t,H}.
  - Reference losses, used by every ratio in §3.16: MAE_RW(H) = mean|z_{t,H}| and RMSE_RW(H) = √mean z²_{t,H}.
  - Measured holdout MAE_RW in ATR units [E1]: CME 5m 2.68 / 5.10 / 7.93, CME 1h 2.72 / 4.62 / 5.91, BTC 1h 2.58 / 4.91 / 7.45, at H = 20 / 60 / 120.
  - Knowable at t. No parameter.
- **Required data:** close.
- **Pine v6 availability:** trivial. Feasible.
- **Proxy limitations:** none. On continuous futures without back-adjustment, roll gaps add spurious z outliers (§6).
- **Useful when:** always, as the reference and as the default Expected Path.
- **Fails when:** never as a baseline. As a display it carries no direction, which spec §14's colour rule must handle (§3.10).
- **Validation experiment:** it is the comparator in F1-F10 (§8). No separate test.
- **Existing evidence:** 0 of 99 pre-registered tests beat it on MAE (best ratio 0.997, p = 0.28). The best path-MAE ratio was 1.000 [E1, 42,459 CME 5m, 10,751 CME 1h and 37,969 BTC holdout origins].
- **APEX recommendation:** **INCLUDE-CORE** (M7 baseline and default Expected Path centre). Redundancy: identical to the shrinkage blend's limit (§3.9).
- **Sources:** [E1] §4-6, §10-11; [study:quant_pot] §1.10.

### 3.2 Historical mean drift

- **Classification:** A; moderate (null result). *(R10: downgraded from strong. E1's own power table shows that a real 2% gain would usually have been missed for a2 on CME 1h at H ≥ 60 (power 0.31 / 0.03 at H = 60) and at H = 120 everywhere. The null is informative on CME 5m and BTC at H ≤ 60.)*
- **Definition:** extrapolate the training-sample mean per-bar move: P̂(t,k) = C_t + μ̂·k·A_t, with μ̂ = mean over training origins of (C_{s+1} − C_s)/A_s.
- **Market mechanism:** a positive equity risk premium or a crypto bull market produces a drift. It is tiny per bar and regime-dependent; whoever sells to the drift-follower is paid the same premium in reverse when the regime turns.
- **Mathematical implementation:** walk-forward μ̂ from purged training origins (s ≤ T − H − 1), refit every R bars. Knowable at t. Standard error of μ̂ over n bars: σ/√n; shrink with positive-part James-Stein, μ_eff = μ̂·max(0, 1 − (σ²/n)/μ̂²) [study:quant_pot §1.10].
- **Required data:** close, ATR.
- **Pine v6 availability:** feasible (`ta.sma` of normalised changes). Cheap.
- **Proxy limitations:** none. The problem is statistical, not data.
- **Useful when:** never for the path. The always-up hit rate it implies (50-54%) is window drift, not skill [E1 §5].
- **Fails when:** regimes turn. CME 1h WF-dev ratio 0.948 vs holdout 1.011 [E1].
- **Validation experiment:** none further; superseded by F5 (the Expected Path safety test).
- **Existing evidence:** holdout MAE ratio at H = 60: 1.002 (CME 5m), 1.011 (CME 1h), 1.002 (BTC). The BTC "economic" win (+1.37 ATR per trade, 316 trades) is buy-and-hold in 2020-2025; DSR 0.296 [E1 §7].
- **APEX recommendation:** **EXCLUDE** from the path. Its only use is as the "drift baseline" for the directional test (§3.17).
- **Sources:** [E1] method a2.

### 3.3 Regression-based drift (rolling OLS extrapolation)

- **Classification:** C; strong (against).
- **Definition:** fit close on bar index over the last L bars and extend the slope: P̂(t,k) = C_t + β_L·k (anchored at the last close), or ŷ_t + β_L·k (anchored at the line end).
- **Market mechanism:** the claim is that recent trend persists. Short-horizon trends in liquid futures revert before they become statistically significant (Safari & Schmidhuber 2025, via [study:quant_regime], verified by study B). The counterparty to trend extension is the liquidity provider who earns the reversal.
- **Mathematical implementation:**
  - β_L = Σ(i − ī)(C_i − C̄)/Σ(i − ī)², over i = t−L+1..t.
  - O(1) rolling form with cumulative sums: `roll_ols` in E1 `e1_run.py`, or `ta.linreg` in Pine.
  - Knowable at t.
- **Required data:** close.
- **Pine v6 availability:** `ta.linreg(close, L, 0) − ta.linreg(close, L, 1)` gives the slope. Feasible.
- **Proxy limitations:** none.
- **Useful when:** as a *descriptive* trend feature only (`10_momentum.md`), never as a forecast.
- **Fails when:** always, out of sample. It gets worse with longer H and shorter L.
- **Validation experiment:** none; settled.
- **Existing evidence:** 7% to 118% worse than RW in every pool, horizon and symbol (0 of 12 symbols below 1 in any cell). CME 1h H = 120 b50: 2.176 [1.858, 2.535] [E1 §4.2]. Directional accuracy on CME 1h is significantly *below* always-up (b50 −0.126 [−0.200, −0.044]) [E1 §5].
- **APEX recommendation:** **EXCLUDE.** Spec §14.1 lists "regression trend" as a component to *evaluate*; it was evaluated and failed. Redundancy: it is the same information as EMA slope and momentum (spec §8 redundancy rule).
- **Sources:** [E1] methods b50/b100/b200/bL100.

### 3.4 Momentum persistence with decay (AR(1)/OU drift decay, half-life estimation)

- **Classification:** C for the fixed-decay engine style; A (moderate null) for the fitted decay.
- **Definition:** project recent normalised momentum m_t forward with a decaying weight. The k-step drift is b·m_t·Σ_{j≤k} φ^{j−1}, with φ = 0.5^{1/h} for half-life h.
  - The OU form, dX = −θ(X − μ)dt + σdW, gives E[X_{t+k} | X_t] = μ + (X_t − μ)e^{−θk} for mean reversion of a level.
  - The AR(1) form on returns, r_{t+1} = φ·r_t + ε, gives E[Σ_{j=1}^{k} r_{t+j}] = r_t·φ(1 − φ^k)/(1 − φ).
- **Market mechanism:** order-flow persistence (split meta-orders) produces short-lived return autocorrelation; inventory-driven liquidity provision produces reversal. The sign depends on horizon and market. Intraday session momentum exists but is narrow and session-specific (Baltussen et al. 2021; Gao et al. 2018; via [study:quant_regime], verified by study B).
- **Mathematical implementation:**
  - **Engine-style (c0):** m_t = EMA_20 of x_t = ΔC_t/A_{t−1}; drift A_t·m_t·Σ_{j≤k} 0.5^{(j−1)/12}. Knowable at t.
  - **Fitted (c):**
    - estimate the response curve c_k = Σ_s m_s·y_{s,k}/Σ_s m_s², with y_{s,k} = (C_{s+k} − C_{s+k−1})/A_s, k = 1..120, from purged training origins;
    - fit c_k = b·φ^{k−1} by least squares, with the half-life on the grid {1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120, 200, 500, ∞};
    - path: A_t·b̂·m_t·Σ_{j≤k} φ̂^{j−1}.
  - **Half-life estimate:** ĥ = ln 0.5/ln φ̂. The OU equivalent θ̂ = −ln φ̂ per bar.
  - Parameters are only usable if b̂ is stable in sign across refits. It is not (see Existing evidence).
- **Required data:** close, ATR.
- **Pine v6 availability:** feasible with frozen coefficients (cheap). Online refitting of the 120-point response curve is feasible but heavy (O(120) per bar). Feasible.
- **Proxy limitations:** none. The issue is non-stationarity.
- **Useful when:** never shown. The fitted coefficient is a useful *diagnostic* of the market's short-term autocorrelation sign (a research readout in MV).
- **Fails when:** the autocorrelation sign flips between instruments and periods.
- **Validation experiment:** promotion rule only (F5 harness, E1 §11.9). A new momentum variant replaces zero drift only if it passes Holm-corrected pooled DM on a fresh holdout, beats RW on a majority of symbols with the same sign in WF-dev, and gains ≥ 2% MAE.
- **Existing evidence:**
  - c0 (engine style): 6.5-23% worse everywhere, every CI above 1 [E1].
  - c (fitted): holdout MAE 0.997-1.006 at H = 60. The best cell is CME 1h H = 60, 0.997 [0.987, 1.007], p = 0.28.
  - b̂ is negative on every NQ/ES 1h block (median −0.20 and −0.27, short-term reversal), mixed on 5m and positive on BTC [E1 §4.2]. E1's red team extends this to 87 of 88 CME 1h blocks.
  - *(R10 addition.)* Not significantly better anywhere, but significantly *worse* in two H = 60 cells: CME 5m 1.002 [1.001, 1.003] and BTC 1.006 [1.001, 1.010] [E1 §4.2, R10 correction]. The excess is negligible (0.1-0.6%).
  - E4 R5: trend/range states do not set the sign of momentum vs reversion on CME; BTC ER is a near miss (Holm 0.11/0.06) [E4 §5.5].
- **APEX recommendation:** **EXCLUDE** from the path (both forms). **RESEARCH-ONLY** as an MV diagnostic of autocorrelation sign per instrument. Redundancy: overlaps with §3.3 and with every momentum oscillator in `10_momentum.md`.
- **Sources:** [E1] methods c0, c; [E4] R5; [study:quant_regime] §0.11.

### 3.5 Volatility-scaled movement and the volatility clock (√time scaling)

- **Classification:** E/A; moderate. Valid as a time axis and for scaling uncertainty; null as a drift.
- **Definition:**
  - **√time scaling:** for increments that are uncorrelated with stable variance, Var(z_k) = k·Var(z_1), so spread scales as √k.
  - **Volatility (business) time:** replace k by the integrated forecast variance V_t(k) = Σ_{i=1..k} σ̂²_{t+i}, where σ̂²_{t+i} is the expected variance of the i-th *future* bar, given its time of day and weekday and the current clustering level.
- **Market mechanism:** volatility is strongly periodic. ES 5-minute variance at 09:30 ET is 4.67× the day mean and 0.20× at 23:30 [study:quant_pot]. About 75% of daily S&P 500 variance falls in the 6.5 cash hours (Hansen et al. 2012, via [study:quant_pot], verified by study B). Volatility also clusters: the deseasonalised log-range ACF on ES 5m is 0.63 at lag 1 and 0.27 at one day [study:quant_pot].
- **Mathematical implementation:**
  - **Drift use (tested, rejected):** P̂(t,k) − C_t = κ̂·clip(z̃_t, ±3)·σclk(t,k), where z̃_t is a normalised 100-bar move and σclk(t,k) = C_t·√(ℓ_t·Σ_{j≤k} v(slot_{t+j})) [E1 method d].
  - **Time-axis use (recommended where validated):** forward variance from [study:quant_pot] QPOT-05 / [study:ict_time] TIME-3:
    - V_t(j) = Σ_{i≤j} s²(bucket(t_i), weekday(t_i))·[L_s + φ^i(L_f − L_s)], with φ = 0.5^{1/30};
    - L_f and L_s are fast and slow deseasonalised levels; s² is the additive, floored seasonal factor keyed to the exchange time zone;
    - t_i is the open time of the i-th future bar, from `time(timeframe.period, "", bars_back = -i)` (−1 … −500; holidays unknown) [docs via study:quant_pot].
  - Shape fraction for the Scenario Path: φ_clk(k) = V_t(k)/V_t(H) ∈ [0, 1] (§3.10).
  - Knowable at t: the seasonal table and the levels use bars ≤ t; the future *schedule* is known from the session calendar.
- **Required data:** OHLC, timestamps, session time zone.
- **Pine v6 availability:** feasible. Cost is O(H) per evaluation with the open-cell walk, or O(min(H, 500)) `time()` calls on the last bar only [study:quant_pot]. Feasible.
- **Proxy limitations:** holidays and early closes are unknown, so V is overstated on those days and outputs should be labelled "≈". Scheduled news is not in the clock unless a manual event window is used ([study:ict_time] TIME-8, variance in σ² units).
- **Useful when:** intraday charts where H × timeframe spans a material part of the daily cycle (1-2 h up to about a day) [study:quant_pot §1.8].
- **Fails when:**
  - as a drift: κ̂ changes sign (CL 1h −0.34, BTC +0.17, NQ 5m −0.06) [E1];
  - as a stand-alone PoT: it loses on CL (−1.8% LL) and GC (−1.2%) and fails on GC 1h (−9.8% Brier) [study:quant_pot, ict_time];
  - as a cone (U2): it fails on CME 1h (k = 20 coverage 0.746; worst tercile 11.8 pp from nominal, the high-volatility tercile at 0.682) [E1 §8.1; R10 wording fix: 11.8 pp is not a spread].
- **Validation experiment:** F3 (§8). Does the clock-bent Scenario Path have lower conditional path-MAE than the linear one on intraday charts?
- **Existing evidence:**
  - Drift use: holdout MAE 0.999-1.008 at H = 60, never significantly better than RW, and significantly worse on CME 5m, 1.006 [1.002, 1.011] [E1 §4.1-4.2]. *(R10: the earlier "n.s." was wrong for CME 5m.)*
  - Time-axis use in the race: σ_eff = √(V_H/H) gives calibration slope 1.00 and +0.74% LL over the trailing σ [study:quant_pot, 479,485 decided races].
  - Clock-keyed PoT surfaces: +3.9% / +5.5% Brier on 5m (H = 30 / 60) [study:ict_time].
- **APEX recommendation:**
  - Drift use: **EXCLUDE**.
  - Time axis for the Scenario Path's bend and for the race σ_eff: **INCLUDE-OPTIONAL**. Off by default; switched on per chart only by the M6/M8 scorecard (TIME-4).
  - √k scaling of the cone *from a single anchor*: **EXCLUDE** ([R8-I], §3.13).
  - Redundancy: the clock and the volatility tercile both describe volatility state. The cone uses the tercile (validated); the clock only bends the path's time axis.
- **Sources:** [E1] method d and U2; [study:quant_pot] §1.8-1.9, QPOT-05; [study:ict_time] §0.3, TIME-3; Andersen & Bollerslev 1997 and Engle & Sokalska 2012 (via [study:quant_pot], verified by study B).

### 3.6 State-dependent drift by regime and bias state

- **Classification:** C; moderate (against: overfits).
- **Definition:** a per-state mean move M_state(k) = mean of z_{s,k} over training origins in the same state; path A_t·M_state(k). E1 used 9 states: structure bias (direction of the last BOS) × volatility tercile.
- **Market mechanism:** the claim is that bullish structure in a given volatility state drifts up. Measured states carry no stable directional content: trend labels have random-walk persistence [E4 R5; study:quant_regime], and the structure vote D has no side skill [study:quant_regime §0.4].
- **Mathematical implementation:** state means fitted on purged training origins, with a minimum of 300 origins per state (else 0). Knowable at t (the state uses confirmed pivots, available p bars after the pivot).
- **Required data:** OHLC; confirmed pivots.
- **Pine v6 availability:** feasible (9 × H means). Cheap.
- **Proxy limitations:** the state definition is arbitrary; other definitions may behave differently, but every family failed in the same direction [E1 §12].
- **Useful when:** never for drift. The bias state is still the right *scenario side* for the Scenario Path (§3.10), because there it is a stated condition, not a forecast.
- **Fails when:** state means are not stable enough to extrapolate.
- **Validation experiment:** F4 measures the directional frequency of the bias state; F5 is the promotion harness.
- **Existing evidence:** the clearest overfit in E1. CME 1h H = 60: in-sample MAE ratio 0.939, holdout 1.021. It is 0.6-4.8% worse out of sample overall, and on CME 1h it is significantly worse than always-up in direction (−0.025 [−0.050, −0.002]) [E1].
- **APEX recommendation:** **EXCLUDE** as a drift. Redundancy: the bias state enters once, as the scenario side.
- **Sources:** [E1] method e; [E4] R5; [study:quant_regime].

### 3.7 Target-aware trajectory shaping (bridge toward the DOL target, weighted by reach rate)

- **Classification:** C; strong (against, as a point forecast).
- **Definition:** shift the path toward the DOL level L by its empirical reach rate p̂ and median hitting time k̂*:
  - P̂(t,k) − C_t = p̂(bucket, H)·(L − C_t)·min(1, k/k̂*(bucket));
  - the bucket is the distance bucket of L in ATR.
  - The target is never assumed to be hit; the shift is discounted by p̂.
- **Market mechanism:** the DOL thesis is that resting stops above highs and below lows attract price. Stop clusters exist (Osler 2003/2005, via [study:quant_pot] and [study:academic_sr]). Measured reach of engine-like pools equals that of a random level at the same distance within ±2 pp [study:calib_ml; study:skeptic]. A liquidity destination is not a drift.
- **Mathematical implementation:**
  - Candidates: untaken prior-day high/low and unbroken confirmed swings on the bias side.
  - Buckets in ATR: [0, 0.5, 1, 1.5, 2, 3, 4, 6, 10, ∞).
  - p̂ = training reach rate within H; k̂* = training median bars-to-hit among hits within 120 bars; buckets with fewer than 50 origins get 0 [E1 method f].
  - Knowable at t (the level is confirmed at t).
  - **Why it must fail as a mean forecast:** under a martingale, E[C_{t+k}] = C_t whatever the target. The expected terminal position given "reached within H" is shifted, but the expected position given "not reached" is shifted the other way by exactly the compensating amount (optional stopping). A bridge weighted by p̂ keeps the first term and drops the second.
- **Required data:** OHLC; level registry.
- **Pine v6 availability:** feasible. Cheap.
- **Proxy limitations:** inherits every limit of the level registry.
- **Useful when:** as a *separately labelled conditional overlay*: "if the target is reached, the typical time is ≈ k̂* bars". It must not shape the drawn path.
- **Fails when:** used as the expected path: it is worse than flat in every symbol.
- **Validation experiment:** F3 includes a target-bent scenario shape as a comparator for *conditional* path accuracy (given the target was reached). This is the one setting in which shaping could be legitimate.
- **Existing evidence:** 2.3-6.7% worse MAE, all 9 pool × horizon CIs exclude 1 on the worse side (CME 1h H = 60: 1.067 [1.033, 1.104]); never better than RW in any symbol. Directional accuracy on CME 1h −0.110 [−0.192, −0.021] vs always-up [E1].
- **APEX recommendation:** **EXCLUDE** from the drawn path. The target stays an overlay with its own calibrated reach statistics (doc 13). Redundancy: the reach rate is already shown by M4 (PoT); shaping the path would show it twice.
- **Sources:** [E1] method f, §11.3; [study:calib_ml] §0.1; [study:skeptic] §0.1-0.2.

### 3.8 Barrier effects from opposing liquidity and FVGs

- **Classification:** D (practitioner claim: opposing levels "block" the path); C as a measured effect (contested: one study found it, the pre-registered E3 test did not); weak.
- **Definition:** levels between price and the target (opposing pools, untouched opposing FVGs, high-volume nodes) slow or stop the move. As a path feature: stall, or reduce the slope, at each barrier.
- **Market mechanism:** take-profit and limit orders cluster at salient levels and can absorb flow. Stops beyond them can accelerate it once crossed (Osler 2005, via [study:academic_sr]). Both directions exist, so the net effect is ambiguous.
- **Mathematical implementation (candidate):**
  - For each barrier i between C_t and the target at distance d_i (ATR), multiply the reach probability of anything beyond d_i by an empirically learned ratio ρ_i = P(reach | barrier type)/P(reach | random level at the same distance).
  - On the path, nothing: a barrier changes *probabilities of reaching*, not the conditional median path, which stays a bridge [R8-S].
  - ρ_i would be learned per chart in the shadow ledger (doc 13 §3.5) with shrinkage to 1.
  - Knowable at t.
- **Required data:** level registry (pools, FVGs), optional volume profile.
- **Pine v6 availability:** feasible in the probability model (M4). Bending the path at barriers is feasible but unsupported.
- **Proxy limitations:** FVG and volume-profile proxies come from OHLCV, not order books (`03` microstructure doc).
- **Useful when:** possibly as a small reach modifier, if the chart's ledger shows it.
- **Fails when:** hard-coded. Path crowding reverses sign between markets: negative on clean CME 1h (−2.6 / −3.3 / −12.1 pp), positive on BTC 1h (+2.2 / +4.9 / +8.0), near zero at 1m/5m with the engine's ejection rule [study:academic_sr §0.4].
- **Validation experiment:** **ACAD-4/ICT replication in MV.**
  - H0: untouched opposing FVGs between price and a pool do not change touch-within-H beyond distance.
  - Outcome: pool touched within H (strict trade-through).
  - Sample: shadow ledger, 6 CME futures + BTC, 5m and 1h.
  - Baseline: the distance-matched random level with the same distance.
  - Metric: offset-logit coefficient with a cluster-robust SE.
  - Test: Holm over barrier types × timeframes.
  - Pass: coefficient < 0 with Holm p < 0.05 on ≥ 2 of 3 pools and the same sign in both halves.
- **Existing evidence** *(R10: rewritten; the first version cited the wrong study and omitted the pre-registered test)*:
  - For: each untouched opposing FVG between price and a pool lowers reach within 30 bars by −2.8 ± 0.8 pp on 1H (n 4,757) and −2.1 ± 1.0 pp on 5m (n 3,387), negative in 11 of 12 datasets [study:ict_liq §0.4]. This is the source of the HANDOFF headline, not ict_pd.
  - Against: the pre-registered E3 H4b test is **not supported**. The pooled 1h coefficient (−0.105 per FVG, Holm 0.003) comes entirely from BTC; CME-only it is +0.053 (p 0.36); OOS ΔBrier +0.58 [−3.42, +4.51] ×10⁻⁴ [E3 §B, R10 table]. HANDOFF itself now says the effect is BTC-only.
  - Against: arrays in the path show no reaction at first touch (≈ 50%), so study ict_pd B advises against an opposing-array penalty [study:ict_pd §1, row 22].
  - Crowding is heterogeneous [study:academic_sr].
- **APEX recommendation:** **RESEARCH-ONLY** for path shaping. A barrier term may enter M4's reach model only after the test above, and per market (BTC vs CME differ). Redundancy: overlaps with M4's path-cost and crowding terms; count it once, in M4.
- **Sources:** [study:ict_liq] §0.4; [E3] H4b (Part B and its R10 table); [study:ict_pd] row 22; [study:academic_sr] §0.4, §0.6; Osler 2005 (via study).

### 3.9 Regime-conditioned scenarios, ensembles and state-space models

- **Classification:** C for trend-regime scenarios; A (moderate, null) for shrinkage ensembles; A (theory) for Kalman and BMA.
- **Definition:**
  - (a) Switch the drift model by regime (trend → momentum, range → mean reversion).
  - (b) A shrinkage-weighted blend of drift components, P̂ = (1/m)·Σ_i β̂_i·(P̂_i − C_t), with β̂_i ∈ [0, 1] fitted out of sample.
  - (c) State-space forecasts:
    - local level: y_t = μ_t + ε, μ_{t+1} = μ_t + η;
    - local linear trend: adds a slope state;
    - forecast from the Kalman-filtered state.
  - (d) Bayesian model averaging over (a)-(c).
- **Market mechanism:** none established for chart-level trend regimes: trend/range labels persist exactly as long as on direction-randomised data [E4 R5].
- **Mathematical implementation:**
  - (b): β̂_m = least-squares slope through the origin of the realised H-move on component m's walk-forward forecast, clipped to [0, 1], needing ≥ 1,000 origins [E1 method g].
  - (c): the local-level model's steady-state Kalman filter is an EWMA with gain K = f(q), q = σ²_η/σ²_ε. Its k-step forecast is flat at the filtered level μ̂_t, which lags C_t; for a near-martingale that is worse than C_t. The local linear trend's forecast μ̂_t + k·β̂_t is a drift extrapolation (§3.3).
  - Knowable at t for all.
- **Required data:** OHLC.
- **Pine v6 availability:** feasible (an EWMA or a small 2×2 Kalman filter). Cheap.
- **Proxy limitations:** none.
- **Useful when:** (b) as a safety mechanism: it shrinks to RW when components carry nothing, which is what it did.
- **Fails when:** components carry no out-of-sample information. The blend then adds code and nothing else.
- **Validation experiment:** F5 harness (promotion rule) for any future component.
- **Existing evidence:**
  - g: holdout MAE 1.000 [0.999, 1.001] (CME 5m), 1.002 (CME 1h), 1.000 (BTC). Fitted weights were 0 in many blocks; YM 5m and GC 5m made exactly zero forecasts on 4,738 and 4,272 holdout origins.
  - The only nominal wins (RMSE 0.996-0.999 on BTC) are not significant after Holm (≥ 0.67) and are 5-20 times smaller than the 2% threshold [E1].
  - E4 R5: no trend measure (ER, ADX, VR) sets the momentum/reversion sign on CME [E4].
  - Kalman and BMA: no APEX test (theory only).
- **APEX recommendation:** (a) **EXCLUDE**; (b) **EXCLUDE** from production (it equals RW) but keep it as the MV harness's promotion mechanism; (c)-(d) **RESEARCH-ONLY**. Redundancy: every ensemble member is already excluded individually.
- **Sources:** [E1] method g; [E4] R5; [study:quant_regime] §0.1-0.4.

### 3.10 The Scenario Path (APEX's one drawn path)

- **Classification:**
  - shape: E (property of exchangeable increments), confirmed by [R8-S]; moderate;
  - magnitude: A (empirical conditional median); moderate;
  - direction: C, no skill measured [E1]; grade none.
- **Definition:** the typical path that price followed in the past, over H bars, *in the cases where the move ended on the scenario side*. It is drawn from the last confirmed close in the bias direction. It answers spec question 3, "the expected path under the current scenario", as a conditional statement. It is not a forecast of direction.
- **Market mechanism:** none is claimed. The construction is geometric:
  - Conditional on the terminal move, the expected path of a process with exchangeable increments is the straight bridge, E[z_k | z_H] = (k/H)·z_H.
  - Under deterministic time-varying variance it is the bridge in volatility time, E[z_k | z_H] = (V(k)/V(H))·z_H. *(R10: this second identity is exact for independent Gaussian increments; for other increment laws it is an approximation.)*
  - The magnitude is the median of past realised moves.
  - Who is on the other side: nobody; it is an illustration of "if right, typically this far, about this fast".
- **Mathematical implementation:**
  1. **Scenario side:**
     - s_t = +1 if the confirmed Bias state (M3) is BUY or STRONG BUY;
     - s_t = −1 if it is SELL or STRONG SELL;
     - s_t = 0 otherwise.
     - It uses the same persistence and hysteresis as the signal states, so the path colour cannot flicker.
  2. **Terminal magnitude (ATR units):** M_{H,g} = median{|z_{s,H}| : s in the realised window of tercile g = g_t}. It is read from the same k = H ring buffer as the cone (§3.12), so no extra state is needed.
     - Under a symmetric terminal distribution, median|z| = q75(z) and equals the conditional median given the side. Measured equality to 0.01 ATR [R8-S].
     - Typical values at H = 60: 3.56 / 3.61 / 3.18 ATR14 (CME 5m / CME 1h / BTC) [R8-S].
  3. **Shape:** φ(k) = k/H by default. With the validated clock (§3.5), φ(k) = V_t(k)/V_t(H).
     - Empirical support for the default: the conditional median ratio lies within ±0.054 of k/H and the conditional mean ratio within ±0.02, at k = 5..60 in all three pools; √(k/H) would be off by up to 0.26 [R8-S].
  4. **Path:** P^S_t(k) = C_t + s_t·A_t·M_{H,g_t}·φ(k), k = 0..H.
  5. **Neutral:** if s_t = 0, draw the flat Expected Path (§3.11) in the neutral colour, labelled "No directional scenario".
  6. **Sample gate:** draw the coloured path only when the k = H buffer of tercile g_t holds ≥ 10·H realised origins (n_eff ≥ 10; same rule as the cone, §3.12).
     - Otherwise use M_H = 0.674·√H/κ (in ATR units) as a placeholder, labelled "provisional". The per-bar sd is ≈ A_t/κ in price, i.e. 1/κ in ATR units, with κ = √(8/π) ≈ 1.6 (the Brownian range constant; [study:skeptic] measured κ = 1.39-1.54 on clean CME data). At H = 60 this gives 3.26 ATR (3.60 with κ = 1.45), close to the measured 3.18-3.61. *(R10 unit fix: the first version wrote 0.674·(A_t/1.6)·√H, a price quantity, which step 4 would then multiply by A_t a second time.)*
  7. **Knowable at:** t (confirmed close). All inputs are realised by t.
- **Honesty obligations (part of the feature, not optional):**
  - The label says "Scenario", never "forecast" or "prediction".
  - The label shows the scenario's **track record**: the share of past scenarios on this chart and horizon whose move ended on the scenario side, with a Wilson CI on n_eff (§3.17). Expected value: about 50% plus or minus the window's drift. In [E1] at H = 60 the 11 methods ranged 0.41-0.55 (pooled), against always-up 0.50-0.54. *(R10: the first version said 48-55%; CME 1h went down to 0.411.)*
  - The tooltip states the adverse-excursion fact: about half of realised scenarios at some point moved more than 1 ATR against the scenario (50.0-59.1% [R8-S]).
  - The path is never bent toward the DOL target (§3.7). The target is a separate marker. The point where the path crosses the target level gives "if the scenario plays out, the target is typically reached near bar k_x".
- **Required data:** close, ATR, tercile, bias state; optional clock.
- **Pine v6 availability:** feasible. O(1) per bar (it reads the median from the existing buffer); H + 1 polyline points on redraw (§3.20).
- **Proxy limitations:** the direction comes from a structure-based bias, not from any measured edge. On asset classes where the realised distribution is skewed (single stocks around earnings, crypto liquidation cascades), median|z| ≠ conditional median; the side-specific median is available from the same buffer if needed.
  - *(R10 addition.)* [R8-S] conditioned only on the *terminal sign* of all origins. It did not condition on the M3 bias state, so the shape and magnitude given "bias bullish and the move ended up" are untested (F3). [R8-S] and [R8-I] also used E1's raw loader, not the repaired data of E1 R.2 (off-contract 1h bars, the GC 5m thin tail, roll gaps). E1's own conclusions did not change after repair, but these two checks were not re-run.
- **Useful when:** the trader wants to see "how far and how fast, if my bias is right", in volatility-consistent units. It is visible: about 3.2-3.6 ATR at H = 60, which meets spec §14's visibility requirement without inventing drift.
- **Fails when:** read as a forecast. The track record must stay on the label. A "clean" path suggests clean moves, but realised scenarios are noisy (32-39% go more than 2 ATR adverse on CME [R8-S]); the cone shows this.
- **Validation experiment:** F3 and F4 (§8).
  - F3 asks whether, among realised scenarios, the linear bridge has the lowest conditional path-MAE against √k-shaped, clock-bent and target-bent alternatives.
  - F4 asks whether the scenario side beats the drift baseline (expected: no).
- **Existing evidence:** [R8-S] shape and magnitude (descriptive, 198,056 origins in total; R10 recomputed the summary from `scenario_shape.json`: max |median ratio − k/H| 0.053, max |mean ratio − k/H| 0.020, max |√(k/H) − median ratio| 0.263); [E1] direction ≈ 50% (no method beats always-up; the pooled accuracy range of the 11 methods at H = 60 is 0.41-0.55, and 28 of 99 holdout cells are significantly *worse* than always-up [E1 §5]).
- **APEX recommendation:** **INCLUDE-CORE** as the single drawn path (M7), with the honesty obligations above. Redundancy:
  - its magnitude equals the cone's |q| at k = H and, by the reflection identity, the 50% reach-band distance of M4 (`f_reachD(·, 0.5)`, lines 1325-1338);
  - these three must agree within sampling error (cross-module consistency check in MV);
  - the direction is M3's state, counted once.
- **Sources:** [R8-S]; [E1] §5, §11; [study:quant_pot] §1.1 (reflection identity); bridge property: standard result for exchangeable increments (unverified here; checked empirically by [R8-S]).

### 3.11 The Expected Path (statistical point forecast with a calibrated directional tilt)

- **Classification:** A; strong for the flat default (it equals §3.1). It is flat unless skill is demonstrated. *(R10: the shrink-and-gate tilt rule itself is untested; F5 is NOT RUN.)*
- **Definition:** the point forecast that minimises expected absolute error, given the chart's measured probability that the scenario side is right.
- **Market mechanism:** none. This is the decision-theoretic consequence of §3.1 and §3.17.
- **Mathematical implementation:**
  - Let π̃ be the shrunk, gated probability that the scenario side is right at H, **beyond the window's drift**:
    - X = Σ(y_t − b_t), the drift-adjusted excess hits over resolved, non-overlapping scenario horizons (b_t is the drift baseline of §3.17), and N_eff = their effective number;
    - π̃ = 0.5 + X/(N_eff + m), with m = 200 (a prior worth 200 independent horizons of zero excess);
    - π̃ := 0.5 unless the anytime-valid confidence sequence on Σ(y − b) excludes 0 (doc 13 §3.17).
    - Why not raw hits: Σ(y − 0.5) credits the window's drift as skill (always-up was right 53.7% of the time on CME 1h at H = 60 [E1 §5]). It would re-introduce the historical-drift method a2, which E1 rejected (holdout MAE ratio 1.002-1.011).
  - Let G be the CDF of |z_H| in the current tercile (from the k = H buffer). *(R10: the buffer stores residuals e = z − f. While π̃ = 0.5, f = 0 and e = z. Once a tilt is active, rebuild z = e + f from the stored centre, or G describes the wrong variable.)*
  - The median of the mixture "side right with probability π̃, magnitude ~G" is:
    - m_H = s·G⁻¹((π̃ − 0.5)/π̃) if π̃ > 0.5;
    - m_H = 0 if π̃ = 0.5;
    - m_H = −s·G⁻¹((0.5 − π̃)/(1 − π̃)) if π̃ < 0.5. *(R10 addition: the first version had no case for a confirmed negative excess. E1 found several methods significantly worse than always-up on CME 1h, so this case is realistic. The architect may instead clip π̃ at 0.5 for display; then the Expected Path is no longer the scored median and the Debug row must say so.)*
  - Path: P^E_t(k) = C_t + A_t·m_H·φ(k).
  - **Size of the tilt for realistic skill:** with π̃ = 0.55 and a half-normal |z| whose median is 3.56 ATR, m_H = 5.28·Φ⁻¹(0.5455) ≈ 0.6 ATR. Even 55% directional skill moves the median path only about 0.6 ATR at H = 60, against a cone half-width of about 7 ATR. *(R10 recomputed: σ = 3.56/0.6745 = 5.278, G⁻¹(0.0909) = 0.603 ATR, and a 2-million-draw Monte Carlo of the mixture gives a median of 0.603; the half-normal q80 is 6.76 ATR.)*
  - Knowable at t.
- **Required data:** as §3.10, plus the scenario ledger.
- **Pine v6 availability:** feasible. G⁻¹ comes from the buffer's percentile (§3.12).
- **Proxy limitations:** none beyond the ledger's sample size.
- **Useful when:**
  - as the path that is *scored* against RW (§3.16), which keeps APEX's forecast claims auditable;
  - as an optional display mode ("Path: Expected (statistical)").
- **Fails when:** the scenario ledger is too short; π̃ then stays at 0.5 by construction (safe).
- **Validation experiment:** F5 (safety): on fresh data, the Expected Path's MAE ratio vs RW must be ≤ 1.005 at every H and pool. A gated, shrunk tilt should never hurt.
- **Existing evidence:** follows from [E1] §5 (no directional edge) and the shrinkage results in [study:calib_ml] (gated learners cost ≤ 0.26% on clean data).
- **APEX recommendation:** **INCLUDE-CORE** as the scored forecast and the cone's centre. Display mode **INCLUDE-OPTIONAL**. Redundancy: equals §3.1 while π̃ = 0.5.
- **Sources:** [E1]; [study:calib_ml] §0.2; doc 13 §3.17.

### 3.12 Forecast uncertainty: rolling out-of-sample residual quantiles (horizon-specific, tercile-conditioned)

- **Classification:** A; strong for the method, moderate for the tercile conditioning.
- **Definition:**
  - Store each forecast made at t. When it realises at t + k, store the residual e_{t,k} = z_{t,k} − f_{t,k}, where f is the stored centre in ATR units (0 for the zero-drift centre).
  - The band at horizon k is the empirical quantile of the stored residuals for that horizon, taken from the most recent window within the current volatility tercile.
  - These are honest prediction intervals: each band is built only from forecasts that could have been made, and errors that had been realised, before the current bar.
- **Market mechanism:** volatility clusters and mean-reverts. ATR14-normalised moves are therefore larger after quiet periods and smaller after loud ones [E1 §8.1; E4 §5.1]. Conditioning on the tercile captures this. Fat tails make Gaussian multipliers wrong in a level-dependent way (`11` §0, fact 5).
- **Mathematical implementation:**
  1. **Anchors:** K = {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, deduplicated.
  2. **Ring buffers:** R_{k,g} for k ∈ K and g ∈ {0, 1, 2}, each of capacity W_g = 33·H (E1's default, 1,980 at H = 60).
     - On every confirmed bar t and each anchor k: let s = t − k. If s is past warm-up, append e_{s,k} = (C_t − C_s)/A_s − f_{s,k} to R_{k,g_s}, using circular indexing (`array.set` at position count mod W_g; avoid `array.shift`).
     - In Pine, C_s = `close[k]`, A_s = `atr[k]`, g_s = `g[k]`; `max_bars_back` must cover 120.
     - *(R10 edge cases.)* Skip the append when A_s is na or ≤ 0 (warm-up, zero-range data) or g_s is na (the first 500 bars of `ta.percentrank`). Grow each buffer with `array.push` until it holds W_g values, then overwrite cyclically. Do not pre-fill it with na: the Pine docs say array statistics skip na values but return na for an empty or all-na array, and they do not say explicitly how `percentile_linear_interpolation` ranks around na entries.
  3. **Quantiles:** Q̂_{k,g}(τ) = `array.percentile_linear_interpolation(R_{k,g}, 100τ)`, for τ ∈ {0.10, 0.50, 0.90}, plus {0.05, 0.95} for the statistical invalidation (§3.14, untested).
  4. **Interpolation** to every k = 1..H (§3.13).
  5. **Cone:** lower(k) = C_t + A_t·(f_{t,k} + Q̃_{k,g_t}(0.10)) and upper(k) = C_t + A_t·(f_{t,k} + Q̃_{k,g_t}(0.90)).
  6. **Sample rule** (counting independent horizons, n_eff = count(R_{H,g_t})/H) [E1 §11.5]:
     - n_eff ≥ 25: show normally (expected coverage 0.776-0.799 [E1 §8.3]);
     - 10 ≤ n_eff < 25: show dashed, labelled "provisional" (expected 0.74-0.80);
     - n_eff < 10: no band; show "not enough history for a range". Calling such a band "80%" would be misleading: expected 0.68-0.79, typically 0.70-0.75.
     - Fallback **U0**: the same buffers pooled over terciles, labelled "not regime-adjusted", with the same thresholds on the pooled count. At W = 2,000 it is 2-18 pp too narrow in the low tercile and 3.5-9 pp too wide in the high tercile [E1 §11.4; R10: E1's third pass corrected "4-9" to "3.5-9"].
  7. **History needed** (H = 60): 25·60 = 1,500 realised origins per tercile ≈ 4,500 + 500 (percentile warm-up) + 60 bars ≈ 5,100 bars. H = 120 needs about 9,600 bars. On short charts the fallback and provisional rules apply.
  8. **Cost:**
     - memory 8 anchors × 3 terciles × 33·H floats = 95,040 at H = 120 in 24 arrays (each ≤ 3,960 elements, under the 100,000 limit [docs]);
     - each update O(1);
     - the quantile query sorts, so evaluate it on the last bar for display and on a stride (every max(1, ⌊H/12⌉) bars) for the self-check (§3.18), or use an incremental histogram tracker (§5).
  9. **Knowable at:** a residual enters the buffer only at its realisation bar t = s + k. The band at t uses only residuals with s + k ≤ t. No backdating.
- **Required data:** close, ATR, tercile; stored centres.
- **Pine v6 availability:** feasible; partial for the full per-bar self-check unless strided.
- **Proxy limitations:**
  - Past quantiles cannot foresee future volatility *shifts*: a residual 1-2 pp under-coverage persists at k = 120 even at c = 50 [E1].
  - They cannot foresee drift-regime shifts either: CME 1h, q50 exceedance 0.40-0.46 and coverage 0.73-0.76 at k ≥ 35 late in the holdout, even with direct per-k quantiles [R8-I].
  - Roll gaps contaminate buffers (§6).
  - *(R10 addition.)* On 5-minute charts the ATR-percentile state's information about the next-H absolute range is mostly time-of-day seasonality: a 30-minute clock table alone gives R² 0.27, and the state adds nothing reliable beyond it [E4 R10.2]. On 5m the tercile therefore partly acts as a clock proxy. The coverage result itself is direct [E1], but the clock × tercile cone (U2 × U3) is untested.
- **Useful when:** always, with the sample rule. It is the main honest content of the forecast.
- **Fails when:**
  - history is short (n_eff < 10);
  - right after a structural break (a new contract with a different volatility, a halving, an exchange outage);
  - at very long horizons on short charts.
- **Validation experiment:** F1 (§8): confirmatory coverage test on fresh data.
- **Existing evidence** [E1 §8, holdout, W = 2,000]:
  - U3 coverage at k = 20 / 60 / 120: CME 5m 0.786 / 0.777 / 0.757; CME 1h 0.786 / 0.778 / 0.794; BTC 0.789 / 0.768 / 0.744.
  - Tercile spread at k = 60 falls from 13-27 pp (U0) to 1-6 pp (U3).
  - U3 passes the pre-registered band criterion on CME 5m and CME 1h. It fails BTC at k = 120 (0.744). That is consistent with W/3 = 667 giving only c ≈ 5.6 independent horizons, which motivates the W_g = 33·H rule (post hoc, E1 §8.3). *(R10: E1's weekly-block CIs straddle the pass line, e.g. BTC U3 k = 120 0.744 [0.711, 0.773] and CME 5m 0.757 [0.708, 0.815], so "passes CME, fails BTC" is not a resolved difference [E1 §8.1 R10 note].)*
  - No scheme passes all three pools as pre-registered.
  - Gaussian U4 over-covers CME by up to 8 pp; ATR·√k U1 and U0 fail every tercile test.
- **APEX recommendation:** **INCLUDE-CORE** (M7 cone; M6 inputs). Redundancy:
  - the cone at k = H, the Scenario Path magnitude (§3.10) and M4's reach bands are three views of one distribution;
  - the regime tercile here is M2's raw tercile, not its hysteresis display state (E4 recommends Hys-B for display; the validated cone uses raw terciles at the origin).
- **Sources:** [E1] §1.4, §8, §11.4-11.5; [E4] §5.1; [docs] array percentile and collection limits.

### 3.13 Anchor horizons and √k interpolation of the cone

- **Classification:** A; moderate (exploratory, post hoc on seen data; the 8-anchor set was chosen after the 6-anchor run failed below its first anchor).
- **Definition:** store residual quantiles only at a few anchor horizons, and interpolate linearly in √k between neighbouring anchors to obtain a continuous cone for k = 1..H.
- **Market mechanism:** none. Between anchors the spread grows roughly like √k, and linear interpolation in √k absorbs the slow change in tail shape. Short horizons are more leptokurtic than √k scaling from a longer horizon implies, so extrapolating below the first anchor over-states width.
- **Mathematical implementation:**
  - For k_a ≤ k ≤ k_b (adjacent anchors): Q̃_k(τ) = Q̂_{k_a}(τ) + [Q̂_{k_b}(τ) − Q̂_{k_a}(τ)]·(√k − √k_a)/(√k_b − √k_a).
  - Anchors as in §3.12 (8 anchors). With k = 1 an anchor, no extrapolation is ever needed.
  - Do not use a single anchor at H with √(k/H) scaling.
  - Knowable at t.
- **Required data:** the anchor buffers.
- **Pine v6 availability:** feasible. O(H) on redraw.
- **Proxy limitations:** the check reuses E1's already-seen holdout (exploratory).
- **Useful when:** always (memory: 8 anchors instead of H buffers).
- **Fails when:** anchors are too sparse at the short end (6-anchor variant below the first anchor).
- **Validation experiment:** included in F1, which reports coverage at non-anchor k ∈ {2, 5, 7, 15, 25, 35, 45, 55} (H = 60) and the equivalent set at H = 120. Pass: |Δcoverage vs direct| ≤ 1.5 pp and interval-score ratio ≤ 1.01 at every tested k.
- **Existing evidence** [R8-I]:
  - **6 anchors** {10, …, 60}:
    - k ≥ 15: |Δ| ≤ 0.6 pp (CME 5m ≤ 0.4; CME 1h ≤ 0.6; BTC ≤ 0.4); interval-score ratio 0.995-1.003.
    - k = 3: Δ = +1.6 (CME 5m), +4.2 (CME 1h), +2.2 pp (BTC); interval-score ratio up to 1.022.
    - H = 120, k = 5: +2.7 (CME 5m), +4.1 pp (BTC).
  - **8 anchors** {1, 3, 10, …, 60}: max |Δ| 0.6 pp at H = 60 and 1.0 pp at H = 120 (CME 5m k = 10); interval-score ratio ≤ 1.002. *(R10 recomputed from `cone_interp_A8.json`: 0.62 / 0.62 / 0.45 pp at H = 60 and 1.03 / 0.82 pp at H = 120; the first version said 0.7 pp.)*
  - **Single anchor** √(k/H): CME 5m H = 120 k = 5 coverage 0.861 vs 0.800, interval-score ratio 1.15 (1.18 at k = 2).
  - Samples: 8,531 / 1,442 / 3,800 evaluation origins at H = 60; 7,703 / 0 (insufficient history) / 3,797 at H = 120 (CME 5m / CME 1h / BTC); W_g = 25·H.
- **APEX recommendation:** **INCLUDE-CORE** with the 8-anchor set. Redundancy: none.
- **Sources:** [R8-I]; [E1] §11.4 (marked the interpolation NOT RUN).

### 3.14 Structural invalidation and the scenario lifecycle

- **Classification:** D for the concept ("a scenario is wrong when structure breaks against it"); E for the probability maths used with it. Overall weak: the rule itself is untested (F6), only the geometry is strong. *(R10: downgraded from "moderate overall".)*
- **Definition:** a scenario has explicit conditions under which APEX stops presenting it (spec §14 Q4; APEX ∞ §16.4).
- **Market mechanism:** a confirmed break of the structural reference that defines the bias (the protected swing) changes the structure description itself. A move beyond the range of most past same-horizon moves signals a volatility regime the buffers have not seen. Neither predicts the next move; both mean the stated condition no longer describes the market.
- **Mathematical implementation:**
  1. **Structural level L_inv** (bullish scenario; mirror for bearish):
     - the protected low, i.e. the latest confirmed swing low whose close-break flips the structure bias (the CHoCH reference from the structure engine), minus a buffer b = max(1 tick, 0.10·A_t);
     - require C_t − L_inv ≥ 0.5·A_t, else use the next older confirmed swing low;
     - if none lies within the cone's lower q10 at k = H, use L_inv = C_t + A_t·Q̃_{H,g}(0.10) (statistical fallback, labelled "range-based").
     - This mirrors DOL v2's `f_invalidation` logic (lines 1343-1364: the nearest opposing pool, else the execution swing, else 1.5 ATR) but anchors it to the structure reference that defines the bias.
  2. **Confirmation:** invalidated at the first confirmed close beyond L_inv. A wick touch is not enough. Touch-based invalidation would fire too often: a driftless path touches a level 1 ATR away within 60 bars with probability 2Φ(−1/(σ√60/A)) ≈ 0.84 when σ ≈ A/1.6, and 0.84-0.86 with the measured κ = 1.39-1.54 (reflection formula, [study:quant_pot] §1.1). *(R10 recomputed: 2Φ(−1.6/√60) = 2Φ(−0.207) = 0.836. The first version said 0.88, which would need κ ≈ 1.17.)* And realised scenarios at some point go more than 1 ATR adverse in 50-59% of cases [R8-S].
  3. **Statistical range break:** the elapsed path leaves the 90% two-sided band, z_{t0,j} < Q̃_j(0.05) for a bullish scenario started at t0 (elapsed j bars). This is labelled "outside expected range", a volatility-shock flag; the 5%/95% quantiles are untested in E1 and need F1's extension.
  4. **Bias flip:** M3's confirmed state changes side → the scenario is *replaced* ("forecast direction changed" alert), not invalidated.
  5. **Regime change:** M2 enters EXPANDED (with hysteresis) → the cone is recomputed with the new tercile, and the label says "uncertainty re-estimated". Not an invalidation.
  6. **Expiry:** j = H bars after the scenario started.
  - **States:** ACTIVE → INVALIDATED (close beyond L_inv) | REPLACED (bias flip) | EXPIRED (j = H) | OUT-OF-RANGE (statistical flag, may coexist with ACTIVE).
  - All transitions happen on confirmed bars only.
  - Knowable at the confirming bar.
- **Required data:** confirmed pivots and structure state, close, ATR, cone quantiles.
- **Pine v6 availability:** feasible. O(1).
- **Proxy limitations:** the protected-swing definition depends on pivot length; a confirmed pivot is known only p bars after it formed (`06` structure doc).
- **Useful when:** always. It tells the user when the drawn scenario no longer applies.
- **Fails when:** the level is very close (frequent invalidation by noise) or very far (never invalidated). The 0.5-ATR floor and the range fallback limit both.
- **Validation experiment:** F6 (§8). Frequency of each terminal state per pool and H; the share of INVALIDATED scenarios whose terminal move would have ended on the scenario side (the cost of the rule); calibration of the race of §3.15.
- **Existing evidence:**
  - The geometry numbers above (reflection formula; [R8-S] adverse excursions).
  - No APEX test of a structure-based invalidation rule yet: NOT RUN.
- **APEX recommendation:** **INCLUDE-CORE** (M7 lifecycle; alerts "Forecast invalidated" and "Forecast direction changed", spec §18). Redundancy: shares the structure reference with M3 and the signal engine; computed once in the structure engine.
- **Sources:** [study:quant_pot] §1.1, §1.4; [R8-S]; DOL v2 `f_invalidation` (1343-1364).

### 3.15 Target-before-invalidation race and the target's position in the cone

- **Classification:** E/A; strong.
- **Definition:**
  - (a) P(target first | decided within H): the probability that the DOL target (distance a) is touched before the invalidation level (distance b), among races decided within H.
  - (b) The target's percentile within the terminal distribution: F̂_H(d/A_t).
  - (c) The reflection cross-check: P(touch within H) ≈ 2·(1 − F̂_H(d)) for a side-symmetric process.
- **Market mechanism:** first-passage geometry of a near-martingale. Optional stopping gives b/(a+b) for decided infinite-horizon races. Finite-horizon conditioning favours the nearer barrier, by an amount set by the forward variance [study:quant_pot §1.2-1.3].
- **Mathematical implementation:**
  - (a) Driftless finite-horizon race: P = P_W/(P_W + P_L), with P_W = `f_raceH(a, b, σ_eff, 0, H)` and P_L = `f_raceH(b, a, σ_eff, 0, H)` (DOL v2 lines 466-482).
    - σ_eff = C_t·√(V_t(H)/H) with the clock (QPOT-05), else the trailing σ.
    - Drift is fixed at 0 (QPOT-01/02).
  - (b) F̂_H(x) = the share of R_{H,g_t} with z ≤ x (count from the buffer). Report "target at the p-th percentile of 60-bar outcomes".
  - (c) Consistency check: |PoT_surface(d) − 2·(1 − F̂_H(d))| ≤ 5 pp over d ∈ [0.5, 4] ATR in MV.
  - Knowable at t.
- **Required data:** target, L_inv, σ or V(H), buffers.
- **Pine v6 availability:** feasible. `f_raceH` exists: series truncated at e^{−40}, ≤ 400 terms.
- **Proxy limitations:**
  - Brownian motion over-predicts P(decided within H) by 3-7 pp at mid distances, so the unconditional finite-horizon win probability must not be displayed without calibration [study:quant_pot §1.3].
  - Same-bar double touches affect ≤ 0.3 pp of WIN% [study:skeptic §0.12].
- **Useful when:** next to the target overlay, as "target before invalidation ≈ x%".
- **Fails when:** a drift is added: slope 0.69 with the engine's drift [study:quant_pot].
- **Validation experiment:** F6 (race calibration slope in [0.9, 1.1], |CITL| ≤ 3 pp on fresh data). The number-type label follows doc 13 §3.18.
- **Existing evidence:** 598,178 races (479,485 decided within H = 30) on 6 CME 5m futures. Calibration slope: b/(a+b) 1.20; driftless σ₅₀ 0.89; engine drift 0.69; driftless σ_eff 1.00, the best log-loss (+4.29% over the engine, CI +3.38 … +5.11%) [study:quant_pot §2.3a]. Reflection ratio 1.99-2.02 at 0.5-4 ATR (5m H = 30; 1h H = 12) [study:quant_pot]. *(R10: the races used DOL v2's barriers (nearest opposing pool, else the execution swing, else 1.5 ATR) at H = 30, not APEX's structural L_inv at H = 60. The σ₅₀ → σ_eff gain was +0.74% overall but −0.05% on GC [study:quant_pot §2.3].)*
- **APEX recommendation:** **INCLUDE-CORE** for (a) as a model probability (doc 13 typed label) and (c) as an MV consistency test; **INCLUDE-OPTIONAL** for (b) in the tooltip. Redundancy: (a) is the same race as M4's WIN≤H; compute it once.
- **Sources:** [study:quant_pot] §1.1-1.3, §2.3, QPOT-01/02; [study:skeptic] §0.12.

### 3.16 Online evaluation: point error against the random walk

- **Classification:** A; strong.
- **Definition:** the chart scores its own stored Expected Path forecasts against realised prices, as a ratio to the zero-drift baseline, at every anchor horizon.
- **Market mechanism:** none (measurement).
- **Mathematical implementation:**
  - Evaluation set: origins t on a stride S = max(1, ⌊H/12⌉) after warm-up.
  - At t, freeze f_{t,k} for k ∈ K (ATR units).
  - At t + k: a = |z_{t,k} − f_{t,k}| and a_RW = |z_{t,k}|; accumulate Σa, Σa_RW, Σa², Σa²_RW per anchor in `var` arrays (rolling windows by ring buffer, or exponential forgetting with half-life 25·H origins).
  - Ratios: MAE ratio = Σa/Σa_RW; RMSE ratio = √(Σa²/Σa²_RW).
  - Path-MAE: mean over anchors of a, ratio to the RW equivalent.
  - **Significance (offline in MV, optional on chart):** Diebold-Mariano on d_t = a_t − a_RW,t with a Newey-West variance at Bartlett lag H and the Harvey-Leybourne-Newbold correction (`11` §3.20). On chart, show the ratio with "±" from 2H-block variance only when blocks G ≥ 20.
  - While π̃ = 0.5 the ratio is exactly 1 and the row is hidden ("Expected path = random walk").
  - Knowable at the realisation bar.
- **Required data:** stored forecasts, close, ATR.
- **Pine v6 availability:** feasible. O(|K|) per bar.
- **Proxy limitations:** overlapping forecasts → use block variances; few blocks at long H on short charts.
- **Useful when:** a non-zero centre is in use (any future promoted drift component; π̃ > 0.5).
- **Fails when:** treated as significance without block correction.
- **Validation experiment:** F7 (implementation parity): the on-chart MAE ratio equals the offline value on the same bars within 0.001.
- **Existing evidence:** [E1] §4: all 33 tests per pool fail; the method is standard (Diebold-Mariano; HLN), cited via [E1].
- **APEX recommendation:** **INCLUDE-CORE** in M6 (computed), displayed only in the Debug dashboard. Redundancy: M6's FQS uses coverage, not this ratio, while the centre equals RW.
- **Sources:** [E1] §1.4; `11_statistical_mathematics.md` §3.20.

### 3.17 Online evaluation: directional scenario frequency with a Wilson CI against a drift baseline

- **Classification:** A; strong.
- **Definition:** the share of resolved scenarios whose move at H ended on the scenario side, with an honest interval and a fair baseline.
- **Market mechanism:** none (measurement). Any market drift makes "always long" look skilful, so the baseline must remove it.
- **Mathematical implementation:**
  - Hit: y_t = 1{s_t·z_{t,H} > ε} for s_t ≠ 0; ties with |z_{t,H}| ≤ ε are excluded and counted, with ε = max(1 tick, 0.01·A_t)/A_t.
  - **Drift baseline:** over the same window, u = share of all origins (any s) with z_{t,H} > ε among |z| > ε. Baseline for a scenario hit: b_t = u if s_t = +1, 1 − u if s_t = −1. Excess = mean(y − b).
  - **Effective sample:** every-bar outcomes overlap; deff ≈ 0.73·H for sign outcomes ([R8-D] theory, confirmed by R10's 3,000-rep re-run: 0.70-0.73; the 0.60 in R8-D's 400-rep run was Monte Carlo noise). This is for iid Gaussian increments only; quant_pot uses n/(0.6H) for touch indicators. Two honest options:
    - (i) score only non-overlapping origins (every H-th bar from the scenario start);
    - (ii) score all, with n_eff = n/(0.75·H) (slightly conservative). *(R10: changed from n/(0.7·H), which is about 4% anti-conservative against the theory.)*
    - Recommended: (i) for the label, (ii) only in Debug.
  - **Wilson 95% CI** on k/n_eff hits (`f_wilson`, DOL v2 lines 492-503, with Kish deflation k/deff and n/deff).
  - **Anytime validity:** the label may say "edge" only via the mirror-controlled confidence sequence in doc 13 §3.17. Repeatedly checking a fixed-time Wilson CI inflates false claims (10-20% within 100-1,000 looks [study:calib_ml]).
  - Knowable at t + H.
- **Required data:** stored scenario side, close, ATR.
- **Pine v6 availability:** feasible. O(1).
- **Proxy limitations:** non-overlapping scoring wastes data (about H× fewer records); per 5,000 bars at H = 60 that leaves about 80 records → CI half-width ≈ ±11 pp.
- **Useful when:** on the Scenario label ("track record 51% [40-62], n 80"), so users see that the bias is a description.
- **Fails when:** shown as a probability of the current scenario. It is the realised frequency of a class of past scenarios.
- **Validation experiment:** F4 (§8).
- **Existing evidence:** at H = 60 the 11 methods' accuracy ranged 0.482-0.513 (CME 5m), 0.411-0.554 (CME 1h) and 0.497-0.529 (BTC), with always-up 0.502 / 0.537 / 0.529; none beat always-up with a CI excluding 0 [E1 §5]. Only 2 per-symbol cells had a Wilson lower bound above 50%, consistent with chance.
- **APEX recommendation:** **INCLUDE-CORE** (M6/M8; Scenario label). Never displayed as "probability" or "accuracy %" of the path [E1 §11.8]. Redundancy: the same ledger feeds π̃ (§3.11).
- **Sources:** [E1] §1.4, §5; [R8-D]; [study:calib_ml] §2.2e; doc 13 §3.17.

### 3.18 Online evaluation: interval coverage, tail rates and interval score

- **Classification:** A; strong.
- **Definition:** the realised share of outcomes inside the displayed cone, at each anchor, with tail balance and a proper score.
- **Market mechanism:** none (measurement).
- **Mathematical implementation:**
  - At the stride origins, freeze (q10, q50, q90) at each anchor. At t + k:
    - cover = 1{q10 ≤ z ≤ q90}; below = 1{z < q10}; above = 1{z > q90}; median exceedance = 1{z > q50};
    - interval score (α = 0.2): IS = (q90 − q10) + (2/α)(q10 − z)·1{z < q10} + (2/α)(z − q90)·1{z > q90} (Gneiting & Raftery 2007, cited via [E1]).
  - Summaries per anchor and per tercile over the last N_c resolved cones, with N_c = 25·H/S stride origins (≈ 25 independent horizons).
  - Interval for coverage: Wilson on n_eff = (resolved count)·min(1, S/k). *(R10 fix: the first version used count·S/k, which exceeds the raw count, an impossible effective sample, at anchors k < S, e.g. k = 1 or 3 with S = 5 at H = 60.)*
  - Display (Detailed mode): "range check: 77% inside the 80% band (last 25 horizons)". Shown only when n_eff ≥ 25; otherwise "range check: calibrating".
  - Optional proper score for the whole forecast distribution: CRPS approximated by the pinball loss summed over τ ∈ {0.05, 0.1, …, 0.95}, if more quantiles are stored. RESEARCH-ONLY.
  - Knowable at t + k.
- **Required data:** stored quantiles; close; ATR.
- **Pine v6 availability:** feasible; partial if the stride is not used (sort cost).
- **Proxy limitations:** a perfectly calibrated band scored on few horizons shows large random deviations. At c = 5 independent horizons coverage scatters over 0.68-0.79 [E1 §8.3]. Show coverage only above the sample rule.
- **Useful when:** always. It is the live honesty check E1 recommended ("last 200 cones: 77% inside the 80% band").
- **Fails when:** shown without the sample rule; or pooled over terciles only (marginal coverage can be right while terciles are wrong by 13-27 pp [E1]).
- **Validation experiment:** F1 and F7 (§8).
- **Existing evidence:** [E1] §8 (coverage tables; interval score at k = 60: 21.3-27.6 ATR).
- **APEX recommendation:** **INCLUDE-CORE** (M6 input; Detailed/Debug readout). Redundancy: the same coverage statistics drive the FQS (§3.19).
- **Sources:** [E1] §1.4, §8, §11.7.

### 3.19 Forecast Quality Score (spec §13 F)

- **Classification:** A for the components; the score itself is a **heuristic score** (number type K1, doc 13 §3.1), not a probability.
- **Definition:** a 0-100 summary of how reliable the *uncertainty statement* is on this chart, horizon and volatility state.
- **Market mechanism:** none (measurement). Directional agreement must not enter: no directional skill was detected [E1 §11.7].
- **Mathematical implementation:**
  - FQS = 100 · Q_n · Q_cov · Q_data · Q_reg, with:
    - **sample adequacy** Q_n = min(1, n_eff/25), with n_eff = count(R_{H,g_t})/H (§3.12);
    - **live coverage** Q_cov = max(0, 1 − |ĉ − 0.80|/0.10), with ĉ the resolved coverage at k = H in the current tercile when its n_eff ≥ 10, else Q_cov = 0.5 ("unmeasured");
    - **data quality** Q_data = 1 − (share of the last H bars carrying an integrity flag: gap > 4 ATR, missing session, roll-like jump-and-back; M0 DATA), floored at 0;
    - **regime stability** Q_reg = 1 if the tercile has been unchanged for ≥ H/6 bars, else 0.8 (a fresh state means the buffers describe the old state's neighbours).
  - Optional (only after promotion): × (1 + 0.2·1{the anytime CS on direction excludes 0.5}).
  - Display: "Forecast quality 72 (score)". Tooltip lists the four factors.
  - Knowable at t.
- **Required data:** buffers, ledger, M0 flags, M2 state.
- **Pine v6 availability:** feasible. O(1).
- **Proxy limitations:** weights are set by hand. It summarises; it does not predict.
  - *(R10 addition.)* Q_cov is mostly sampling noise at the allowed sample sizes. With n_eff = 10 the SE of ĉ is about 12.6 pp, and even at the buffer's maximum n_eff = 33 it is about 7 pp, against a 10-pp scale in Q_cov. Consider shrinking ĉ toward 0.80 (for example (n_eff·ĉ + 25·0.80)/(n_eff + 25)), or using ĉ only at n_eff ≥ 25 to match §3.18's display rule. F10 decides.
- **Useful when:** deciding how much weight to give the cone and the scenario on an unfamiliar chart.
- **Fails when:** read as a probability or as "chance the forecast is right".
- **Validation experiment:**
  - Pre-registered H0: across charts in MV, FQS does not rank charts by realised |coverage − 0.80| over the next 25·H bars.
  - Metric: Spearman correlation between FQS and the realised coverage error.
  - Sample: 12 series × 3 horizons × rolling windows.
  - Baseline: Q_n alone.
  - Pass: ρ < −0.2 with a block-bootstrap CI excluding 0, and better than Q_n alone.
- **Existing evidence:** components are evidenced ([E1] §8.3 for n_eff; §8.1 for tercile effects). The composite is untested.
- **APEX recommendation:** **INCLUDE-CORE** (M6) as a labelled score. Redundancy: it must not reuse M3/M4 scores (it is orthogonal by design).
- **Sources:** [E1] §11.7; `11_statistical_mathematics.md` §3.18 (M6 derives from scoring rules).

### 3.20 Drawing the path in Pine v6 (objects, colour, schedule, non-repainting)

- **Classification:** E (platform mechanics); strong.
- **Definition:** how the single path, the optional cone, the target marker and the invalidation line are drawn so that history never changes and the chart stays clean (spec §17, §19.1).
- **Market mechanism:** none.
- **Mathematical implementation (engineering spec):**
  1. **State updates** only `if barstate.isconfirmed`:
     - append realised residuals;
     - update ledgers;
     - recompute s_t, M_{H,g}, L_inv, the lifecycle state and the stored forecasts.
     - On realtime ticks, `var` state rolls back each tick and commits at the close (Pine execution model, as relied on by DOL v2's ledger [study:calib_ml §3.1]).
  2. **Redraw condition:** `barstate.islastconfirmedhistory or (barstate.isrealtime and barstate.isconfirmed)`.
     - Delete the previous path objects, then create new ones from the last *confirmed* close.
     - On an open realtime bar the path stays anchored at the last confirmed bar (index bar_index − 1 on that tick).
     - An optional "live preview" may redraw intrabar from the live close, labelled "provisional", and is excluded from alerts (spec §19.1).
  3. **Path object:**
     - `polyline.new(points, curved = false, closed = false, xloc = xloc.bar_index, line_color = col, line_style = line.style_dotted, line_width = 2)` [docs];
     - points = `chart.point.from_index(x0 + k, P(k))` for k = 0..H (H + 1 ≤ 121 points; limit 10,000);
     - x0 + H ≤ bar_index + 500 [docs]: H ≤ 120 is safe.
     - `curved = false` avoids spline overshoot.
     - Alternative: one `line.new` segment per anchor interval (8 segments) when a per-segment fade is wanted. Objects in use: 8 lines vs 1 polyline.
  4. **Colour:** s = +1 → bullish green; s = −1 → bearish red; s = 0 → neutral grey; INVALIDATED → grey with `line.style_dashed` until the next scenario; provisional (sample gate) → 50% transparency. Width 2-3 px so it is "large enough to be useful" (spec §14).
  5. **Cone (optional):** one closed polyline (upper(k) for k = 0..H, then lower(k) for k = H..0), `closed = true`, `fill_color` at about 90% transparency, `line_color = na`. Two polylines in total, so `max_polylines_count = 4` leaves headroom.
     - Minimal default cue: two short whisker ticks at x0 + H marking q10 and q90, plus a label "80% range ±x ATR" (two `line` objects).
  6. **Target and invalidation:**
     - target = a small marker on the path where P^S crosses the target price (if it does);
     - L_inv = a short dashed horizontal line from x0 to x0 + H/6 with a "invalidation" tooltip;
     - both are created only on redraw.
  7. **History:**
     - past paths are never redrawn;
     - an optional "scenario origin ghost" freezes the path drawn at each scenario *start* (one polyline per scenario, capped at N = 5, oldest deleted first) so that misses stay visible ([study:x1_behavioral] X1B-3; outcome-symmetric record).
  8. **Cost:** O(H) on redraw only; O(|K|) per confirmed bar for buffers and ledgers.
  - Knowable at: as above.
- **Required data:** n/a.
- **Pine v6 availability:** feasible [docs].
- **Proxy limitations:** `bar_index`-based future x-coordinates assume regular bars; on charts with session gaps the future bars are bar slots, not clock time. A time-based x-axis (`xloc.bar_time` with `time(timeframe.period, "", bars_back = -k)`) is possible for k ≤ 500, but holidays are unknown.
- **Useful when:** always.
- **Fails when:** redraws use live values in history (repainting). The redraw condition prevents this.
- **Validation experiment:** F8 (§8): PineTS prefix-truncation test. For every bar t, the stored forecast record and the drawn path parameters computed on data[:t] equal those computed on the full data. Pass: 0 mismatches over 3 symbols × 2 timeframes. Bar Replay and live behaviour: NOT RUN offline (`SPEC_RECONCILIATION` §5).
- **Existing evidence:** platform documentation [docs]. The DOL v2 ledger pattern is leak-free on confirmed bars [study:calib_ml §3.1].
- **APEX recommendation:** **INCLUDE-CORE** (M7 Visual). Redundancy: replaces DOL v2's tether line (lines 2234-2235) as the main forward visual; keep the target zone.
- **Sources:** [docs] `visuals/lines_and_boxes.md` (polyline signature, 10,000 points, 100 polylines, 500 future bars), `reference/chart.md` (`chart.point.from_index`); [study:x1_behavioral] X1B-3; [study:ux_design] §1.11 (uncertainty displays improve decisions: Fernandes et al. 2018; Joslyn & LeClerc 2012, via study, verified by study B).

### 3.21 Higher-timeframe alignment as a forecast component (added by R10)

*Spec §14.1 lists "higher-timeframe alignment" among the components to evaluate. The first version of this document did not cover it. This entry was added by R10 from sources opened in the review: E3 H3 and `14_multi_timeframe.md` §1.1.*

- **Classification:** D as a practitioner claim ("trade with the higher timeframe"); C as a drift, side or path-shaping rule (tested and unsupported); moderate (against).
- **Definition:** using the direction of a confirmed higher-timeframe structure, trend or candle to tilt the path, to choose the scenario side, or to raise the reach probability of targets aligned with it.
- **Market mechanism:** the claim is that larger participants trade on higher timeframes, so their direction persists. Measured HTF direction carries no out-of-sample skill at 20-120 bars once distance and drift are controlled. The raw "aligned targets hit more often" gap is geometry: aligned targets are closer and, in a bullish sample, mostly upside [E3 B.3].
- **Mathematical implementation (as tested):**
  - E3 H3: a logistic reach model, BASE (spline of ln d, volatility ratio, side, dataset) plus an aligned / counter / none indicator. The HTF bias is taken from the last *completed* HTF bar (`[1]` basis, so it is knowable at t). Calendar-block CIs.
  - For a path: drift = κ·HTF side. Nothing was fitted, because the reach and direction tests failed first.
  - Knowable at t only with the confirmed HTF read (doc 14 F2).
- **Required data:** OHLC on a higher timeframe via `request.security` with the confirmed `[1]` pattern.
- **Pine v6 availability:** feasible (doc 14 F2); it costs request budget.
- **Proxy limitations:** HTF structure definitions vary (pivot lengths, trading day vs clock hour). Other definitions might behave differently, but every family tested failed the same way (doc 14 §1.1).
- **Useful when:** as context only: HTF levels as targets (doc 14 F9, F11), the volatility state, and lower Forecast Quality when the HTF data are missing or disagree (doc 14 F8, F14). Never as a direction vote in the path.
- **Fails when:** used as a drift or side rule. Choosing the target side by a multi-timeframe vote was worse than pure geometry on all 5 datasets in study bias_dol (via doc 14 §1.1, not re-opened by R10).
- **Validation experiment:** covered by F4. Report the scenario-side excess for "M3 side agrees with the HTF side" vs "disagrees", Holm-adjusted together with F4's cells. Expected null.
- **Existing evidence:**
  - E3 H3 (pre-registered, out of sample): ΔBrier vs the distance and volatility base +0.26 [−0.79, +1.31] ×10⁻⁴ (1h, OOS n 99,798) and −1.87 [−4.26, +0.45] ×10⁻⁴ (5m, OOS n 45,128). The aligned-vs-counter coefficient is −0.009 (p 0.90) on 1h and +0.064 (p 0.34) on 5m. **Not supported** [E3 §B.3].
  - Doc 14 §1.1 (R7) compiles further tests from the studies: HTF swing bias calls the next ±1.5 ATR move 48.3-52.4% of the time vs 47.8-51.8% for matched random walks (8 markets, study ict_struct); D/4H/1H agreement has an excess over drift of −4.3 pp [−8.2, −0.6] on CME 1h and +1.3 pp [−0.7, +3.6] on BTC 1h. These numbers are quoted via doc 14 and were not re-opened by R10.
- **APEX recommendation:** **EXCLUDE** as a path drift, a side tilt or a reach bonus. HTF context stays in M11 MTF (doc 14) for levels, the volatility state and data-quality flags. Redundancy: M3's bias already contains the structure information; adding an HTF vote would count direction twice (§4).
- **Sources:** [E3] H3 (§A.3 pre-registration, §B.3 results); `14_multi_timeframe.md` §1.1, F2, F8, F9, F11, F14 (R7); [study:ict_struct], [study:bias_dol], [study:quant_regime] via doc 14.

---

## 4. Interactions and redundancy

**One distribution, many views.** The k = H residual buffer of the current tercile is the single source for:
- the cone width at H (§3.12);
- the Scenario Path magnitude, median|z_H| ≈ q75 (§3.10);
- the target's percentile (§3.15b);
- by reflection, the 50% reach band (M4 `f_reachD`).

These must not be presented as independent evidence. The UI shows one number per concept, and MV checks that they agree (reach50 ≈ median|z_H| within sampling error; PoT(d) ≈ 2·(1 − F̂_H(d))).

**Direction enters once.** The scenario side s_t is M3's confirmed state. It must not be re-used to:
- tilt the path (§3.11 uses only the ledger's measured π̃, never M3's score);
- bend the target (§3.7);
- add a "trend regime" drift (§3.6, §3.9).

The same structure facts that make M3 say "bullish" (EMA stack, BOS, swing sequence) are correlated measurements (spec §8). They are already consolidated in M3.

**Volatility enters through two consistent channels.**
- The tercile g_t conditions the cone (validated).
- The forward-variance clock V_t(k) may bend the Scenario Path's time axis and supply σ_eff for the race (validated for the race; optional for the path).

Both describe volatility. Neither adds direction. Using the clock *and* the tercile for the cone (U2 × U3) was not tested and must not ship without F1.

**DOL target vs path.** The target is chosen by M4 (Draw Score) and graded by M8. The path is not shaped by it. Their only coupling is geometric: the path's crossing of the target price (§3.10), and the race (§3.15), which needs the target and L_inv.

**Invalidation vs structure.** L_inv is the structure engine's protected swing. The "Forecast invalidated" alert and a CHoCH alert at the same bar describe one event; the alert engine must deduplicate them (spec §18: "do not trigger duplicate alerts").

**Forecast Quality vs Setup Quality vs Draw Score.** FQS (M6) measures the reliability of the uncertainty statement. The Setup Quality Score (M5) and the Draw Scores (M4) measure location and target attractiveness. Do not average them into one score (spec §13: "do not collapse everything into one score prematurely").

**Consolidation table.**

| Overlapping items | Keep | Drop or merge |
|---|---|---|
| Regression drift, EMA slope, momentum with decay, state drift, target bridge | none in the path | all excluded from the path; descriptive uses stay in M3 / `10_momentum.md` |
| Cone at H, Scenario magnitude, M4 reach bands | one buffer (§3.12) | reach bands computed from the same distribution or cross-checked |
| U0 / U1 / U2 / U3 / U4 bands | U3 (+ U0 fallback) | U1, U2, U4 excluded |
| DOL v2 WIN≤H and the M7 race | one driftless σ_eff race | duplicate computation |
| Path direction label, BUY/SELL marker | M3 state, once | no separate "forecast direction" score |

---

## 5. Data requirements and assumptions

**Required data.**
- **Core:** OHLC and the bar timestamp only. Volume is not needed by M7.
  - The cone and the Scenario Path work on every asset class with regular OHLC bars: futures, FX, equities, ETFs, crypto spot and perpetuals.
  - Tick size (`syminfo.mintick`) is used only for ε and buffers.
- **Optional:** the session time zone and the future bar schedule (clock, §3.5). Confirmed pivots and structure state (M3, the structure engine). Integrity flags (M0).

**Assumptions** (each is a potential failure mode, §6):
1. Approximate stationarity of the ATR-normalised move distribution within a volatility tercile over a window of about 33·H realised origins.
2. Side symmetry of the terminal distribution (for median|z| as the scenario magnitude). Check it with the side-specific median from the same buffer.
3. Approximately exchangeable increments conditional on the terminal move (for the bridge shape). Supported on average by [R8-S]; locally violated by the intraday clock (hence the optional clock bend).
4. Bars are regular slots. Horizons are counted in bars, not clock time (spec §14 defines horizons in bars).
5. Roll gaps, bad prints and session-reopen gaps are either rare or flagged. TradingView continuous futures are not back-adjusted by default (TradingView help, via [study:calib_ml], verified by study B).

**Engineering assumptions and options.**
- **Quantile engine.** Exact `array.percentile_linear_interpolation` on the ring buffers at redraw. For the strided self-check, use either:
  - (a) the same call every S bars; or
  - (b) an **incremental histogram tracker** per (k, g):
    - bins of width 0.05·√k ATR over ±8·√k·ATR (321 bins) plus two overflow bins;
    - a ring buffer of bin indices for removals;
    - for each τ, track the current bin b_τ and the count at or below it. Each insertion or removal changes it by at most one unit, and b_τ moves by amortised O(1).
  - Quantisation error ≤ 0.025·√k ATR, small against an 80% width of about 14 ATR at k = 60.
  - (b) is an engineering alternative that needs F2's parity test before use.
- **Exponential forgetting** of the histogram (instead of a hard window) avoids storing the ring buffer, but it is **untested** against the validated hard windows. RESEARCH-ONLY.
- **Per-horizon statistics.** Changing the input H re-runs the script over loaded history and rebuilds every buffer for the new H. No calibration is transferred between horizons (APEX ∞ §16.1).

---

## 6. Limitations and failure modes

**Statistical.**
- **Short history.** n_eff = count/H. At H = 120 the normal cone needs about 9,600 bars. Many charts will show "provisional" or "no range" at long horizons. That is the honest state. Plan bar limits differ by subscription (typical TradingView loads range from about 5,000 to 20,000+ bars; **unverified** exact figures).
- **Volatility shifts.** Past quantiles lag: there is a residual 1-2 pp under-coverage at k = 120 even at c = 50 [E1 §8.3]. The k = 120 label should read "≈78% range" unless live coverage says otherwise.
- **Drift regime shifts.** CME 1h late-holdout q50 exceedance was 0.40-0.46 with direct quantiles [R8-I]. A window that contains a strong rally carries a skewed band into a falling market. The median line stays at zero drift (§3.11), so the centre is protected; the band's asymmetry is not.
- **Overlap.** Every resolved statistic uses n_eff, not raw counts (design effect ≈ 0.73·H for direction [R8-D theory; R10 re-run]; VIF/H 0.21-0.83 for touches [study:quant_pot]).
- **Multiple looks.** Fixed-time intervals re-checked every bar overstate certainty. Claims of "edge" need anytime-valid inference (doc 13 §3.17).

**Asset-class differences.**
- **CME index futures (NQ, ES, YM, RTY):** E1's main evidence. Strong intraday clock and a cash-open drive at 09:20-09:59 ET (+10 to +15 pp vs the clock [study:ict_time]). Daily halt and weekend gaps exist.
- **Energy and metals (CL, GC):** the clock-based PoT fails on CL/GC [study:quant_pot]. GC 1h in the local data interleaves contract months (747 jumps > 1.5%, 289-290 jump-and-back [E1, E4]): exactly the roll/bad-print risk that contaminates buffers. CL had genuine shock bars in March 2026, which are kept.
- **FX:** no E1 test. The 24-hour session has a different clock (the London/NY overlap; the 16:00 London fix is a real FX flow event [study:ict_time]). Volume is tick volume (irrelevant to M7). The cone should transfer (it is distribution-free) but must be confirmed (F1 extension).
- **Equities and ETFs:** no APEX data. Overnight gaps (open ≠ prior close) put a large share of variance at the open bar. Earnings and dividends create skewed and jump outcomes. The buffers mix gap and non-gap horizons. A per-session-boundary flag is recommended (Open question Q4).
- **Crypto spot and perpetuals:** 24/7, no gaps. Periodicity peaks around 16 UTC, troughs near 05 UTC, with spikes at the 00/08/16 UTC funding times (Hansen, Kim & Kimbrough 2024, via [study:quant_pot], verified by study B). BTC tails are heavier at long k: U3 at W/3 fails k = 120 (0.744 [E1]), and Gaussian bands under-cover once H ≥ 30 (`11` §0). Use W_g = 33·H. BTC 20-bar breakouts fail more than they extend in every volatility state [E4 R3c] (a context note, not a drift).

**Session and DST issues.**
- Horizons are in bars, so DST does not change k.
- The clock (§3.5) must be keyed to the exchange time zone, not UTC; a UTC key straddling the 8 Mar 2026 US DST change lost accuracy (+3.9% vs +3.5% Brier) [study:quant_pot].
- Session-gap bars: a 60-bar horizon on a futures 5m chart spans the 17:00 ET halt; the cone includes such horizons in its buffers (it learns them), but the clock shape must skip the halt via the real future-bar calendar [study:quant_pot QPOT-05].
- Holidays and early closes are unknown to `time(..., bars_back)`; label clock-based outputs "≈".

**Data integrity.**
- Roll gaps and bad prints enter buffers as huge |z|.
- Mitigation:
  - (i) skip origins whose window [s, s + k] contains an M0 flag (a gap > 6·ATR followed by a return within 3 bars; or an open-to-prior-close gap > 4·ATR);
  - (ii) winsorise stored residuals at ±(Q̂(0.999) of the clean buffer).
- E4 repaired 4 single prints on YM/RTY 5m and documented them [E4 D2].

**Behavioural.**
- A clean dotted line invites over-reading. The label's track record and the cone are the counterweights ([study:x1_behavioral] §0.6: decision aids without reliability information lead users to follow wrong advice; Goddard et al. 2012 via study).

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Zero-drift Expected Path as the scored point forecast; flat until the chart's own anytime-valid directional ledger proves skill (π̃ shrunk with m = 200) | INCLUDE-CORE | M7 FCST, M6 FQ |
| 2 | Uncertainty cone: rolling out-of-sample residual quantiles at 8 anchors {1, 3, H/6 … H}, √k-interpolated, tercile-conditioned (U3), W_g = 33·H; show / provisional / hide at n_eff ≥ 25 / 10-25 / < 10; U0 fallback labelled | INCLUDE-CORE (cone display optional; a minimal q10/q90 whisker cue on by default) | M7 FCST |
| 3 | One drawn **Scenario Path**: bias-coloured bridge to median\|z_H\| of the current tercile, linear in bars; label "Scenario", with track record and adverse-excursion note | INCLUDE-CORE | M7 FCST (visual) |
| 4 | Structural invalidation by confirmed close beyond the protected swing (≥ 0.5 ATR, range fallback); lifecycle ACTIVE / INVALIDATED / REPLACED / EXPIRED / OUT-OF-RANGE; alerts deduplicated with CHoCH | INCLUDE-CORE | M7 FCST, alert engine |
| 5 | Driftless finite-horizon race (σ_eff when the clock is validated) for "target before invalidation", typed per doc 13 | INCLUDE-CORE | M4 DOL / M7 |
| 6 | Live self-checks: coverage by anchor and tercile, interval score, directional track record vs drift baseline on non-overlapping origins, MAE ratio (Debug) | INCLUDE-CORE | M6 FQ, M8 CAL |
| 7 | Forecast Quality Score = sample × coverage × data × regime-stability (heuristic score) | INCLUDE-CORE | M6 FQ |
| 8 | Non-repainting draw schedule: confirmed-bar state; redraw on `islastconfirmedhistory` or realtime close; scenario-origin ghosts (cap 5) | INCLUDE-CORE | M7 visual, R9 |
| 9 | Forward-variance clock as the Scenario Path's time axis and the race σ_eff | INCLUDE-OPTIONAL (scorecard-gated) | M1 NORM / M7 |
| 10 | Target percentile in the cone and the reflection consistency check | INCLUDE-OPTIONAL (tooltip) / MV test | M7, MV |
| 11 | Barrier terms (opposing FVGs/pools) in reach probabilities only, after the MV test | RESEARCH-ONLY | M4, MV |
| 12 | Fitted momentum decay as an autocorrelation-sign diagnostic | RESEARCH-ONLY | MV |
| 13 | Kalman/BMA, CRPS multi-quantile bands, exponential-forgetting histograms | RESEARCH-ONLY | MV |
| 14 | Regression extrapolation, engine-style momentum, state drift, target-bent path, trend-regime switching, Gaussian/ATR·√k bands, single-anchor √k scaling, HTF-alignment drift or side tilt (§3.21, added by R10) | EXCLUDE | — |

**What changes from DOL Engine v2.**
- v2 has no forward path; its forward visuals are the target zone and a dotted tether to the target (lines 2215-2235).
- APEX adds the Scenario Path and cone and keeps the target zone as an overlay.
- v2's race `f_invalidation` (1343-1364) is preserved with drift removed and σ_eff optional.
- v2's ETA|hit (2107-2126, HUD 2240) is survivorship-biased (it shows 9 bars at 2 ATR where the true median is 19-25 [study:skeptic]) and is reworked in doc 13 §3.19.

---

## 8. Open questions and Phase 6 experiments (pre-registered)

**Confirmatory data rule.** F1-F6 must use data not used by E1, E4 or [R8-I/S]:
- the NQ 1-minute 2022-2025 set from the data lab (`apex/validation/data/`), resampled to 5m/15m/1h;
- plus any FX, equity or ETF data obtained in Phase 6.

The CME Jan-Apr 2026 and BTC 2016-2025 sets may be used only as a secondary replication.

| ID | Hypothesis (pre-registered) | Outcome | Sample | Horizon | Baseline | Metric | Test | Pass criterion |
|---|---|---|---|---|---|---|---|---|
| F1 | The U3 cone with 8 √k-interpolated anchors, W_g = 33·H and the n_eff ≥ 25 rule is calibrated | 1{q10 ≤ z_k ≤ q90} at anchors and at non-anchor k | Fresh NQ 2022-25 5m/15m/1h, every 5th origin after warm-up; chronological second half | H ∈ {20, 40, 60, 80, 100, 120} | U0 (unconditional) and direct per-k quantiles | Coverage by k and tercile; interval score | Wilson on n_eff = n·min(1, S/k); block bootstrap (block 2H) | Coverage within ±3 pp of 80% at every k; each tercile within ±5 pp; interpolated vs direct within 1.5 pp; better tercile balance than U0 |
| F2 | The Pine cone equals the Python reference | Quantiles at anchors | PineTS run on 3 symbols × 2 timeframes | H = 60, 120 | Python `numpy.quantile` (linear) | Max \|Δq\| in ATR | Exact comparison | ≤ 0.01 ATR (exact percentile); ≤ 0.03·√k ATR (histogram tracker) |
| F3 | Among realised scenarios, the linear bridge has the lowest conditional path error | PMAE over k = 1..H of P^S vs C_{t+k}, given s·z_H > 0 | As F1; scenarios from M3 | H = 60 (primary), 20, 120 | √k shape; clock-bent bridge; target-bent shape (p̂-weighted to the DOL) | Conditional PMAE ratio | HAC-DM (lag H), Holm over 3 comparisons × 3 H | Linear ≤ √k and ≤ target-bent (ratio ≤ 1.00, Holm p < 0.05 for √k); clock-bent replaces linear only if it wins with Holm p < 0.05 on intraday charts |
| F4 | M3's scenario side has no directional skill at H (null expected) | y = 1{s·z_H > ε} | As F1, non-overlapping origins | H = 20, 60, 120 | Drift baseline b_t (same-window up rate) | Excess hit rate | Wilson; paired block bootstrap; Holm over 3 H × pools | Report only. "Skill" is declared only if the excess CI excludes 0 after Holm in ≥ 2/3 pools, the same sign in both halves, and ≥ 2 pp |
| F5 | The gated, shrunk Expected Path never hurts | Terminal \|error\| | As F1 | H = 20, 60, 120 | RW | MAE ratio | One-sided DM (H1: worse) | MAE ratio ≤ 1.005 at every H and pool; no DM rejection at 5% |
| F6 | The driftless σ_eff race is calibrated, and structure invalidation is not mostly noise | Target-first among decided races; terminal states | Fresh data; DOL targets and L_inv from APEX rules | H = 60 | b/(a+b); σ_trailing race | Slope, CITL, LL; INVALIDATED share and share later ending on the scenario side | Logistic slope with block-bootstrap CI | Slope ∈ [0.9, 1.1], \|CITL\| ≤ 3 pp; report INVALIDATED share (no pass threshold; descriptive) |
| F7 | On-chart self-check statistics equal the offline values | Coverage, MAE ratio, track record | PineTS export vs Python on the same bars | H = 60 | — | Absolute difference | Exact | ≤ 0.001 for ratios; identical counts |
| F8 | No repainting | Stored forecasts and path parameters | PineTS prefix truncation, 3 symbols × 2 TF | all | — | Mismatches | Exact | 0 mismatches |
| F9 | Stress: the cone stays within ±8 pp in shock windows and identifies them (OUT-OF-RANGE flag rate) | Coverage in labelled shock windows (CL Mar 2026, GC 1h roll gaps, weekend gaps) | E13 stress suite | H = 60 | Same cone in calm windows | Coverage gap; flag rate | Descriptive with Wilson CIs | Report; a failure becomes a documented limitation, not a tuned fix |
| F10 | FQS ranks reliability (§3.19) | Realised coverage error, next 25·H bars | 12 series × 3 H rolling | as stated | Q_n alone | Spearman ρ | Block bootstrap | ρ < −0.2, CI excluding 0, better than Q_n |

**Open questions.**
- Q1. Should the Scenario Path start from the last close (rolling, the default here) or stay anchored at the scenario start until a lifecycle event (a "committed scenario")? Committed paths are more accountable but go stale. Proposal: rolling path plus frozen origin ghosts (§3.20); a user test in Phase 6.
- Q2. Is the blended unit u = √(ATR14·ATR100) better than ATR14 + tercile for the cone? It removes most state bias in PoT surfaces at H = 20 but only about half at H = 60, and it loses to regime rows on 5m [E4 P3, §6.2 R10 caveat]. It was not tested for cones. Add a variant to F1.
- Q3. 90% bands (q05/q95) for the statistical invalidation: E1 validated only 80%. F1 should report 90% coverage too.
- Q4. Equities and ETFs: should horizons that cross the overnight gap be buffered separately? Needs equity data.
- Q5. Does conditioning the Scenario magnitude on the side (skewed markets) beat median|z|? Test inside F3 on BTC and equities.
- Q6. Should the scenario side come from M3's BUY/SELL state or from a slower bias state? This is an architecture choice. F4 reports both.

---

## 9. Sources

**APEX experiments and checks (read or run in this session)**
- E1 · Forecast paths: `apex/research/experiments/E1_forecast_paths.md`; code `apex/validation/python/experiments/E1_forecast_paths/` (`e1_run.py`, `e1_eval.py`, `e1_bands_posthoc.py`, `e1_summary.py`, `e1_verify.py`).
- E4 · Regime and calibration: `apex/research/experiments/E4_regime_calibration.md`; code `apex/validation/python/experiments/E4_regime_calibration/`.
- [R8-I] `scratchpad/r8_tools/r8_cone_interp.py` → `r8_tools/out/cone_interp.json`, `cone_interp_A8.json` (exploratory, post hoc).
- [R8-S] `scratchpad/r8_tools/r8_scenario_shape.py` → `r8_tools/out/scenario_shape.json` (descriptive).
- [R8-D] `scratchpad/r8_tools/r8_deff_sign.py` (synthetic formula check).

**Study reports (combined A + B, read this session; numbers re-located in the text)**
- `quant_pot.final.md`: reflection identity on bars; finite-horizon race calibration (slope 1.00 with σ_eff); drift removal; volatility clock; ETA quantiles; BGK correction.
- `calib_ml.final.md`: the distance-matched baseline is calibrated; gated learners; peeking; TradingView back-adjustment default.
- `quant_regime.final.md`: trend labels not persistent; random-walk noise floors; blended unit.
- `skeptic.final.md`: base rates; ETA/EV survivorship; anytime-valid mirror EDGE; adverse-excursion facts.
- `ict_time.final.md`: clock; cash-open drive; DST keying; arcsine baselines.
- `academic_sr.final.md`: barrier and crowding heterogeneity; stale-pool effect.
- `ict_liq.final.md` §0.4 (added by R10): the −2 to −3 pp opposing-FVG barrier estimate.
- `ict_pd.final.md` row 22 (added by R10): arrays in the path show no reaction at first touch.
- E3 · DOL hypotheses (added by R10): `apex/research/experiments/E3_dol_hypotheses.md` H3 (HTF alignment) and H4b (FVG barriers), with its R10 table.
- `14_multi_timeframe.md` §1.1 (R7; added by R10): HTF direction evidence.
- `x1_tv_validation.md`: strategy-twin evaluation; grid protocol; MDE per sample.
- `x1_behavioral.md`: automation bias; outcome-symmetric visual record; intrabar PoT swings.
- `ux_design.final.md`: uncertainty displays improve decisions (Fernandes et al. 2018; Joslyn & LeClerc 2012), verified by study B.

**Literature cited through the studies (not opened in this session)**
- Gao, Han, Li & Zhou (2018), Market intraday momentum, J. Financial Economics 129(2). Verified by study (ict_time B2).
- Andersen & Bollerslev (1997), Intraday periodicity and volatility persistence, J. Empirical Finance 4. Shape verified by study; numbers not re-verified.
- Engle & Sokalska (2012), J. Financial Econometrics 10(1). Verified by study B (quant_pot).
- Hansen, Kim & Kimbrough (2024), Periodicity in cryptocurrency volatility and liquidity, J. Financial Econometrics 22(1). Verified by study B.
- Safari & Schmidhuber (2025), trend vs reversion by time scale. Verified by study B (quant_regime).
- Baltussen, Da, Lammers & Martens (2021); Li, Sakkas & Urquhart (2022). Via quant_regime B.
- Osler (2003, 2005), stop-loss and take-profit clustering. Via quant_pot and academic_sr.
- Gneiting & Raftery (2007), strictly proper scoring rules and the interval score. Cited by E1 and calib_ml (unverified here).
- Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997). Cited by E1 (unverified here).
- Fernandes, Walls, Munson, Hullman & Kay (2018), CHI; Joslyn & LeClerc (2012), JEP: Applied 18(1). Verified by study B (ux_design).
- Goddard et al. (2012), automation bias review. Via x1_behavioral.

**Pine Script v6 documentation (local mirror, opened this session)**
- `visuals/lines_and_boxes.md`: polyline signature; up to 10,000 points; 100 polylines per script; `xloc.bar_index` up to 500 bars into the future and 10,000 into the past; garbage collection.
- `reference/chart.md`: `chart.point.from_index(index, price)`.
- `reference/array.md`: `array.percentile_linear_interpolation(id, percentage)`.
- `reference/line.md`: line styles (`line.style_dotted`, `line.style_dashed`).
- `writing_scripts/limitations.md`: collections ≤ 100,000 elements; loop time limits.
- `reference/time.md` (via quant_pot, consistent with doc 11's re-check): `time(timeframe.period, "", bars_back = -j)`, j ≤ 500.

**DOL Engine v2 (frozen copy `brief/baseline_v2.pine`)**
- Race and PoT maths 430-482; Wilson 492-503; `f_empPoT` 1284-1300; `f_potModel` 1303-1311; `f_potBase` 1314-1322; `f_reachD` 1325-1338; `f_invalidation` 1343-1364; `f_raceAdj` 1367-1373; ETA 2107-2126; target visuals 2215-2240.

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and quality assurance (2026-11-30). R10 did not write this document. The author's structure is kept; every edit in the body is marked *(R10 …)*.

**What R10 did.**
- Checked the 12 required fields for all 20 features: all present. Added the missing spec §14.1 component (higher-timeframe alignment) as §3.21, with all 12 fields.
- Opened and fact-checked every number in §0-§8 against E1 (§3-§11 and its R10 passes), E3 (H3, H4b), E4 (§5.2, §5.4, §5.5, §6, R10), the study reports quant_pot, calib_ml, skeptic, ict_time, ict_liq, ict_pd, academic_sr and x1_behavioral, `14_multi_timeframe.md` §1.1, the R8 outputs `cone_interp.json`, `cone_interp_A8.json` and `scenario_shape.json`, and the frozen `baseline_v2.pine`.
- Re-ran [R8-D] (seed-identical) and a 3,000-rep version, and recomputed the [R8-I] and [R8-S] summaries from their JSON outputs.
- Recomputed eight worked examples numerically (`scratchpad/r10_r8/worked_examples.py`): the touch probability in §3.14, the tilt in §3.11 (closed form and a 2-million-draw Monte Carlo), the provisional magnitude in §3.10, the Wilson half-width in §3.17, the §3.12 memory count, and three from doc 13.
- Verified the Pine claims against the local docs mirror: the `polyline.new` signature, 10,000 points, 100 polylines, `xloc.bar_index` 500 bars into the future, collections ≤ 100,000 elements, the 500 ms loop limit, `time(…, bars_back = −1 … −500)`, `array.percentile_linear_interpolation` (na on an empty array), `chart.point.from_index`, `barstate.islastconfirmedhistory`, and `max_polylines_count` (default ≈ 50).
- Spot-checked 40 DOL v2 line references: all correct.

**Changes made (each is marked in the text).**
1. **§3.14, maths error.** P(touch 1 ATR within 60 bars) is 2Φ(−1.6/√60) = 0.836, not 0.88; it is 0.84-0.86 with the measured κ. The same 0.88 appears in the author's recommendation R8-F04; the lead should carry the fix there.
2. **§3.10 step 6, unit error.** The provisional magnitude was written in price units (0.674·(A_t/1.6)·√H) and then multiplied by A_t again in step 4. Corrected to 0.674·√H/κ in ATR units (3.26 ATR at H = 60).
3. **§3.18, effective-sample error.** n_eff = count·S/k exceeds the raw count for k < S. Corrected to count·min(1, S/k), here and in F1.
4. **§3.17 and §6, design effect.** deff/H "0.60-0.73" rested on a 400-rep Monte Carlo whose H = 60 value (0.60) is noise. Theory and a 3,000-rep re-run give 0.70-0.73. The overlapping-origin rule changes from n/(0.7H) to n/(0.75H).
5. **§3.11, missing case.** The tilt formula had no branch for a confirmed negative excess (π̃ < 0.5). R10 added the median −s·G⁻¹((0.5 − π̃)/(1 − π̃)) and noted that G must be rebuilt from z, not from the residuals, once f ≠ 0.
6. **§3.8 and §2, wrong source and overstated evidence.** The "2-3 pp" barrier effect comes from study ict_liq, not ict_pd. The pre-registered E3 H4b test **failed**: the effect is BTC-only and CME-only is +0.053 (p 0.36). Reclassified D/C, weak (contested).
7. **§3.5 and §2, wrong "n.s." / tercile wording.** Drift method d is significantly worse on CME 5m (1.006 [1.002, 1.011]). Method c is significantly worse on CME 5m and BTC (§3.4). U2's 11.8 pp is the worst tercile's distance from nominal, not a spread (E1's own R10 correction).
8. **Downgraded grades:**
   - historical drift a2: strong → moderate (null), because E1's power table makes the null uninformative on CME 1h at H ≥ 60;
   - structural invalidation: moderate → weak (the rule is untested);
   - the Expected Path's grade now applies to the flat default only (the tilt rule is untested).
9. **§3.10 and §3.13, rounding and wording.**
   - The E1 directional range is 0.41-0.55, not 0.48-0.55.
   - The 8-anchor maximum at H = 60 is 0.6 pp, not 0.7.
   - The [R8-S] adverse excursion is "at some point", not "first".
   - The 8-anchor set is flagged as post hoc.
10. **§3.12, edge cases and caveats.**
    - Guards added for na or zero ATR and for the tercile warm-up; buffers grow by push and are not pre-filled with na.
    - The U0 high-tercile figure is corrected from 4-9 to 3.5-9 pp (E1's third pass).
    - "Fails BTC because c ≈ 5.6" is softened to "consistent with", since E1's CIs straddle the pass line.
    - E4's finding that the 5m state is mostly time-of-day seasonality is added.
11. **§3.10 and §3.15, scope notes.**
    - [R8-S] conditioned on the terminal sign, not on the bias state, and used unrepaired data.
    - The race calibration used v2 barriers at H = 30, not APEX's L_inv at H = 60.
12. **§3.19.** Q_cov is mostly sampling noise at n_eff 10-33 (SE 7-13 pp against a 10-pp scale); R10 suggested shrinkage.
13. **§3.21 (new).** Higher-timeframe alignment: EXCLUDE as a drift or side tilt (E3 H3 not supported; doc 14 §1.1).

**What R10 confirmed unchanged:**
- every E1 headline number in §0-§8 (0 of 99, MAE ratios, coverage tables, the c-sweep, the interval scores, the U3/U4 verdicts);
- the [R8-I] 6-anchor and single-anchor figures;
- the [R8-S] shape and magnitude figures (to the stated rounding);
- the quant_pot race, reflection and clock numbers;
- the Brownian identities (bridge, reflection, interval score, mixture median);
- the non-repainting draw schedule;
- the Pine object budget.

**Residual concerns (not fixed; for the architect and Phase 6).**
- Every result that makes the cone shippable is post hoc or exploratory on already-seen data: the c ≥ 25 rule, W_g = 33·H, 8-anchor interpolation and the Scenario shape. F1 and F3 on fresh data are the real tests. Until they run, the cone's "80%" is a design target, not a confirmed property.
- E1's CIs around coverage (±3-6 pp on the 1h pools) are as wide as the pass criteria, so "calibrated within ±3 pp" is a point-estimate statement.
- The Scenario Path is drawn in the bias colour with no demonstrated directional skill. The honesty obligations (Scenario label, track record, cone) carry the whole burden. A user test (Q1, the X1B behaviour work) should confirm that users do not read it as a forecast.
- The structural invalidation rule, the FQS composite, the Expected Path tilt and the clock-bent path are all untested (F3, F5, F6, F10).
- The scratchpad tools ([R8-I/S/D]) can be lost; the lead should copy `r8_tools/` (and R10's `scratchpad/r10_r8/`) into `apex/validation/python/experiments/`.
- Bar Replay and live realtime behaviour of the draw schedule are NOT RUN (offline only).

**Verdict for this document: PASS WITH FIXES.** The core conclusion is sound and well evidenced: no drift beats a random walk, so honesty lies in the uncertainty cone. R10 found three formula errors (the touch probability, a unit error, an effective-sample bound), one missing formula case, one mis-sourced and overstated evidence claim (FVG barriers), several overstated grades and one missing spec component. All are corrected in place.
