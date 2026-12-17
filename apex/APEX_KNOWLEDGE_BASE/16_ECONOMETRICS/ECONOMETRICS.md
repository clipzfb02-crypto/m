# 16 · Econometrics: Regression, Diagnostics and Forecast Evaluation

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 16. Role: R5 econometrician / time-series analyst. Key: `K1_econometrics_ts`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md`, Part V §8.6 (regression) with §8.3 (normalisation without
leakage), §8.4 and Part XX (validation). Companion document: `17_TIME_SERIES/TIME_SERIES.md` (stationarity, ACF,
ARMA, GARCH/EWMA, Kalman, breaks, Markov switching, seasonality).
Written 2026-11-28; completed 2026-11-30 (resumed attempt: the unit-root/spurious-regression/cointegration block T1 was
re-run to completion and filled in; the other numbers were re-checked against the saved outputs). Every number tagged
**[K1-Tn]** was computed by the code in
`apex/validation/python/kb/K1_econometrics_ts/` (outputs in its `out/` folder). Predictions were pre-registered in
`PREREG.md` (SHA-256 `d298efd3c93b2dca1e33ed371794f7a33d9ba43c23244f16730b15878b1c1e8e`, stored in `out/prereg.sha256`
at 06:18 UTC, before any result; the hash was re-verified on 2026-11-28 20:38 UTC and 2026-11-30 09:43 UTC, unchanged). **[atlas 11]** = `apex/MARKET_KNOWLEDGE_BASE/
11_statistical_mathematics.md`; **[E1]**, **[E3]**, **[E4]**, **[E5]**, **[E9]**, **[E15]** = reports in
`apex/research/experiments/`; **[study:x]** = DOL research study report `x.final.md`.

This document does **not** repeat what atlas 11 already established and verified: the OLS-slope identity (§3.10), robust
slope estimators (§3.11), logistic calibration machinery (§3.14), HAC/Diebold-Mariano mechanics (§3.20), bootstrap
(§3.21), multiple testing (§3.22), walk-forward and purging (§3.25-3.26). It cross-references them and adds what was
missing: multivariate predictive regression on real data with the full diagnostic battery, regularisation, logistic
and quantile regression as forecasting tools, spurious regression and cointegration, and the forecast-evaluation
econometrics that decide whether any regression may enter the Pine engine.

---

## 0. Executive summary

**Tested in this session on real data** (1-hour bars: NQ, ES, YM, RTY 2025-03-21 → 2026-04-15, CL 2025-06-01 →
2026-04-15, BTC 2016-01-01 → 2025-01-07; chronological 60/40 split with a 12-bar purge; target = forward 12-bar log
return in units of the EWMA σ at t):

| # | Question | Answer from the data | Evidence |
|---|---|---|---|
| 1 | Do 14 standard technical features (returns 1/6/24, three trend slopes, efficiency ratio, distances to 20-bar extremes, volatility ratio and level, hour of day) predict the 12-bar return? | In sample they look weakly "significant" (R² 0.6-1.4 %, F-test p < 0.01 on 5/6). Out of sample every mean model (OLS, Huber, ridge, lasso, elastic net, raw-target OLS, WLS) has R² ≤ +0.12 % against the zero forecast, and 39 of the 42 model × series cells are **negative** (down to −7.5 %); the three non-negative cells are all RTY (ridge +0.12 %, lasso and elastic net +0.02 %, which equal the training mean). Cross-validated lasso and elastic net set **all** coefficients to zero on 5/6 series. | [K1-T8] |
| 2 | Does logistic regression predict the sign of the 12-bar return? | No. OOS log loss is **worse** than the training base rate on 6/6 series (by 0.0009 to 0.021 nats); AUC 0.475-0.543. | [K1-T8] |
| 3 | Is the conditional *distribution* predictable even though the mean is not? | Partly. Quantile regression on volatility state lowers OOS pinball loss at τ = 0.9 by 5.6-15.3 % (6/6) and at τ = 0.1 by 2.2-6.9 % (≥ 5 % on 2/6); at the median the gain is −0.8 % to +0.6 %. The pre-registered "≥ 5 % at both tails" holds on only 2/6. | [K1-T8] |
| 4 | Do the classical diagnostics fire on these regressions? | All of them: Breusch-Pagan and White p < 1e-10 on 6/6; Durbin-Watson 0.166-0.175 (theory for 12-bar overlapping sums: 2/12 = 0.167); Ljung-Box(12) p ≈ 0; VIF of the trend trio 8.6-24.4 (max > 10 on 6/6). | [K1-T8, T0] |
| 5 | Does HAC inference change conclusions? | Yes. Coefficients with \|t\| > 2: 0-8 per series with classical SEs vs 0-4 with Newey-West(12) SEs (fewer on 5/6, tie on 1). | [K1-T8] |
| 6 | Are collinear trend features stable? | No. Fitting the same OLS on the two halves of the training block flips the sign of 1-3 of the 3 trend-slope coefficients on every series and of 4-10 of 14 coefficients overall (exploratory). | [K1-T8] |
| 7 | Does regressing one random walk on another produce nonsense? | Yes. Two independent Gaussian random walks (n = 1,000, 2,000 simulations): \|t\| > 1.96 in 92.6 % of level regressions (median \|t\| 13.7, median R² 0.16, median DW 0.015), 5.0 % in first differences. Newey-West(12) SEs still reject in 75.8 %. The median \|t\| grows like √T (0.46-0.48·√T for T = 100 to 10,000). | [K1-T1b, T0b] |
| 8 | Are the equity-index futures cointegrated? | Not demonstrably. Engle-Granger on 1h log prices does not reject "no cointegration" at 5 % for NQ~ES, YM~ES or RTY~ES in the full year or in either half (p 0.08-0.71), although the level regressions show R² 0.43-0.99 with Durbin-Watson 0.003-0.017, the spurious-regression signature. Level betas move 11-71 % between halves (YM~ES 0.68 → 1.17); return betas move 1-11 % (YM~ES 0.857 → 0.850; HAC t 38-90). | [K1-T1] |
| 9 | Is the volatility-forecast skill real once tested properly? | Yes, and it is the one positive econometric result in this folder pair: see TIME_SERIES §5 (Diebold-Mariano with HAC, QLIKE). | [K1-T3] |

**Formulas verified numerically in this session** [K1-T0b, T0c]: OLS normal equations (2e-16), ridge closed form and SVD
shrinkage (1e-16), lasso = soft-thresholding on an orthonormal design (4e-16), VIF = 1/(1 − ρ²) (10.276 = 10.276 at ρ =
0.95), DW ≈ 2(1 − ρ̂₁) (e.g. 0.9921 vs 0.9923 at φ = 0.5), Breusch-Pagan LM = n·R²(aux) (identical), own Newey-West SE
= statsmodels (identical), quantile-regression slope on σ = z_τ (−1.278 vs −1.282 at τ = 0.1), spurious-regression |t|
growing like √T, recursive least squares = batch weighted least squares (2e-16 with P symmetrised; **0.43 error
without symmetrisation under forgetting**, see §2.F).

**What APEX should do** (details in §13):
- **INCLUDE-CORE** (as *offline fitting tools whose fixed outputs ship in Pine*): logistic regression for the
  touch-probability surface (the E3/E4 distance + volatility model), quantile/volatility-scaled bands for the forecast
  cone, robust (HAC) inference and DM tests for every acceptance decision.
- **INCLUDE-CORE design rules**: returns or ATR/σ-normalised quantities only; one feature per information family;
  HAC with lag ≥ H − 1 on any overlapping target; training-only standardisation; purge ≥ H.
- **RESEARCH-ONLY**: ridge/lasso/elastic net, Huber/LAD, cointegration, Markov/structural-break regressions.
- **EXCLUDE**: any mean-return regression (linear or logistic) as a directional signal or forecast drift; R²/t-stat
  displays; level-on-level regressions between instruments; online re-fitting of regression coefficients in Pine.

---

## 1. Scope, notation and conventions

- y: target; X (n × k): regressors including a constant; β: coefficients; u: errors; û: residuals; H: forecast horizon in
  bars. r_t = ln(C_t / C_{t−1}); σ_t: EWMA volatility (λ = 0.94) at t; forward target y_t = (ln C_{t+H} − ln C_t)/σ_t,
  dimensionless.
- "OOS" = a chronological test block never used for fitting, scaling or tuning. "Purge" = dropping training rows whose
  target window overlaps the test block.
- Evidence levels (spec §1.3): L1 observed (OHLCV, time); L2 derived measurement (returns, slopes, σ̂, residuals); L3
  objectively defined event (a test rejection, a sign change); L4 model interpretation (a fitted conditional mean, a
  probability, a forecast); L5 discretionary hypothesis. A regression coefficient is L2; a regression forecast is L4.
- Source labels: **[PR]** peer-reviewed; **[DOC]** official documentation; **[EDU]** educational/textbook/standard
  result; **[PH]** practitioner hypothesis. Verification: **[search-verified]** title, authors, venue, volume and pages
  confirmed through a web search result in this session (abstract-level, full text not read); **[atlas-verified]**,
  **[study-verified]** verified in an earlier report; **[used]** software API exercised in the code; **[unverified]**.

**Data** (loader `kbdata.py`; details and quality notes in TIME_SERIES §1): CME 1h files are UTC; GC 1h is excluded
(interleaved contract months). T8 split dates: CME index futures train 2025-03-21 → 2025-11-10 (minus a 12-bar purge),
test 2025-11-10 → 2026-04-15; CL test from 2025-12-22; BTC train 2016-01 → 2021-05-30, test 2021-05-30 → 2025-01-07.

---

## 2. The linear regression model: OLS (simple, multiple, polynomial, rolling)

### A. Concept
Least squares fits y = Xβ + u by minimising Σ û². In APEX terms it estimates a conditional mean E[y | x] that is linear
in the features. Simple regression has one regressor; multiple regression several; polynomial regression adds powers
of a regressor (still linear in β); rolling regression refits on a sliding window.

### B. Foundation
Least squares (Legendre, Gauss) and the Gauss-Markov theorem (OLS is the best linear unbiased estimator when errors are
uncorrelated and homoskedastic with mean zero given X) [EDU, standard result]. The predictive-regression literature in
finance shows that in-sample predictability of returns rarely survives out of sample: Welch & Goyal (2008), *Review of
Financial Studies* 21(4):1455-1508 [PR, search-verified: abstract states the predictors performed poorly both in- and
out-of-sample for 30 years]; Campbell & Thompson (2008), *RFS* 21(4):1509 (OOS R² framework) [PR, search-verified in
TIME_SERIES session].

### C. Mechanism
If a feature carried information about future returns that other traders ignore, a regression would detect a non-zero
slope. In liquid futures that information is competed away quickly, so the true conditional-mean slopes at 1-12 hour
horizons are tiny relative to return noise. A regression then mostly fits noise, which shows as an in-sample R² that
collapses out of sample.

### D. Mathematics
- **Estimator:** β̂ = (X′X)⁻¹X′y; fitted ŷ = Xβ̂; residual û = y − ŷ. Under E[u|X] = 0 and Var(u|X) = σ²I:
  Var(β̂|X) = σ²(X′X)⁻¹, σ̂² = û′û/(n − k).
- **Dimensions:** β_j has units [y]/[x_j]. With y in σ units and x_j in σ or ATR units every coefficient is dimensionless,
  which is what makes coefficients comparable across instruments and timeframes (spec Part XVI).
- **R²** = 1 − RSS/TSS; **adjusted R²** = 1 − (1 − R²)(n − 1)/(n − k); **F** = [R²/(k − 1)] / [(1 − R²)/(n − k)].
  With one regressor R² = ρ²(x, y), so an information coefficient (IC) of 0.03 means R² = 0.09 % and IC 0.10 means 1 %
  [K1-T0b]. A "good" feature in liquid markets therefore has R² well below 1 %.
- **Out-of-sample R²** against a benchmark forecast f⁰: R²_OOS = 1 − Σ(y − ŷ)²/Σ(y − f⁰)². For returns the honest
  benchmark is f⁰ = 0 (atlas 11 §3.20; E1). Against the *historical mean* the benchmark is weaker than it looks: in T8 the
  training mean alone has OOS R² −0.1 % to −1.1 % vs zero on 5/6 series [K1-T8].
- **Polynomial regression:** y = β₀ + β₁x + β₂x² + …; powers are highly collinear (corr(x, x²) is large for positive x),
  so centre x first or use orthogonal polynomials. APEX's one validated polynomial term is E3's concave distance law:
  touch log-odds ≈ −1.0·ln d − (0.17…0.26)·(ln d)² in ATR distance units [E3, OOS-checked there].
- **Rolling regression:** the OLS slope of price on time over n bars equals a parabolic-weighted mean of returns,
  b = Σ w_j Δy_j with w_j = 6j(n − j)/(n(n² − 1)) [atlas 11 §3.10, verified there]. It is a smoother, not a separate
  information source; TIME_SERIES §6 shows it is a worse slope estimator than a Kalman local-trend filter on synthetic
  data (+12-17 % RMSE at the best window in the three trend settings) and that neither forecasts real returns.
- **Recursive least squares (online form):** with forgetting factor λ, gain g_t = P_{t−1}x_t/(λ + x_t′P_{t−1}x_t),
  β_t = β_{t−1} + g_t(y_t − x_t′β_{t−1}), P_t = (P_{t−1} − g_t x_t′P_{t−1})/λ. It reproduces batch weighted least
  squares with weights λ^{n−1−t} exactly [K1-T0c: 2.2e-16 for λ = 0.995 when P is re-symmetrised each step].

### E. Data
L1 OHLCV → L2 features. All regressors must be stationary transforms (returns, ATR/σ-normalised distances, log
volatility ratios): regressions on price levels are spurious (§10).

### F. Implementation
- **Offline (Python):** `statsmodels.OLS` (inference, diagnostics), scikit-learn for penalised fits (`t8_regression.py`).
- **Pine v6:** `ta.linreg(source, length, offset)` gives the fitted value intercept + slope·(length − 1 − offset) of a
  regression on time (`length` is `series int`) [DOC: reference/ta.md, opened in the local mirror
  `$SP/docsrc/jabez4jc_pinescriptv6`]. Multivariate OLS is possible with `matrix.inv`/`matrix.pinv` and `matrix.mult`
  on small designs [DOC: reference/matrix.md, opened], or with O(k²) RLS on `var` scalars.
- **Two traps for any online regression in Pine** (both from this session):
  1. **Delayed outcomes.** A forward-H target y_t is only known at t + H. An online update at bar t may only use the
     pair (x_{t−H}, y_{t−H}); updating with (x_t, y_t) is look-ahead. (Spec Part XXVII.7.)
  2. **Numerical stability.** RLS with forgetting and a very diffuse start (P₀ = 10⁸·I) lost positive-definiteness
     (minimum eigenvalue −0.033) and ended 0.43 away from the exact solution; re-symmetrising P = ½(P + P′) each bar
     restored exactness (2e-16), while starting with P₀ = 10⁴·I without symmetrising cut the error to 5e-6 (accurate,
     not exact) [K1-T0c; R10 re-run identical]. If Pine floats are 64-bit like numpy, the same applies
     [unverified: R10 found no statement of float precision in the local Pine v6 docs mirror].
- Cost: `matrix.inv` on every bar of a long history counts against the total execution-time limit; loops are limited to
  500 ms per bar [DOC: writing_scripts/limitations.md, opened]. Fit offline; ship coefficients.

### G. Reliability — results [K1-T8]

In-sample OLS on the training block (14 features, n_train 2,678-47,400):

| Series | n_train | R² | adj R² | F p | BP p | White p | DW | LB(12) p | \|t\|>2 classical | \|t\|>2 HAC(12) |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ 1h | 3,729 | 0.0058 | 0.0023 | 0.062 | < 1e-10 | < 1e-10 | 0.166 | ≈ 0 | 0 | 0 |
| ES 1h | 3,728 | 0.0080 | 0.0045 | 0.0052 | < 1e-10 | < 1e-10 | 0.169 | ≈ 0 | 3 | 0 |
| YM 1h | 3,728 | 0.0080 | 0.0045 | 0.0051 | < 1e-10 | < 1e-10 | 0.175 | ≈ 0 | 3 | 0 |
| RTY 1h | 3,728 | 0.0089 | 0.0055 | 0.0015 | < 1e-10 | < 1e-10 | 0.170 | ≈ 0 | 3 | 1 |
| CL 1h | 2,678 | 0.0106 | 0.0057 | 0.0081 | < 1e-10 | < 1e-10 | 0.173 | ≈ 0 | 1 | 0 |
| BTC 1h | 47,400 | 0.0139 | 0.0136 | < 1e-10 | < 1e-10 | < 1e-10 | 0.172 | ≈ 0 | 8 | 4 |

Out of sample (R² against the zero forecast; DM t of squared-error differential vs zero, HAC lag 12; positive t =
worse than zero):

| Model | NQ | ES | YM | RTY | CL | BTC |
|---|---|---|---|---|---|---|
| training mean | −1.08 % | −1.06 % | −0.32 % | +0.02 % | −0.22 % | −0.14 % |
| OLS (σ-scaled target) | −0.77 % | −1.71 % | −1.81 % | −0.35 % | −6.15 % (t 3.5) | −0.53 % |
| Huber | −2.14 % | −3.00 % | −1.65 % | −0.33 % | −3.21 % (t 2.5) | −0.23 % |
| Ridge (TS-CV) | −0.99 % | −1.03 % | −0.34 % | **+0.12 %** | −0.30 % (t 2.1) | −0.47 % |
| Lasso (TS-CV) | −1.08 % (0 kept) | −1.06 % (0) | −0.32 % (0) | +0.02 % (0) | −0.22 % (0) | −0.48 % (12 kept) |
| Elastic net (TS-CV) | −1.08 % (0) | −1.06 % (0) | −0.32 % (0) | +0.02 % (0) | −0.22 % (0) | −0.45 % (10) |
| OLS raw target | −3.57 % | −7.24 % (t 3.1) | −7.51 % (t 2.6) | −3.74 % | −3.19 % (t 3.2) | −1.92 % (t 2.9) |
| WLS raw target, w = 1/σ² | −1.59 % | −3.16 % (t 2.1) | −5.09 % | −0.79 % | −6.99 % (t 3.9) | −0.20 % |

Reading:
- **The in-sample "evidence" is an artefact of how it is measured.** F-tests reject at 1 % on 5/6 series, but the
  residuals have DW ≈ 2/H (the overlapping-target signature) and strong heteroskedasticity, so classical SEs are invalid
  (§3-§4). Under HAC(12) SEs almost nothing survives (0-1 coefficients on CME; 4 of 14 on BTC with 47,400 rows).
- **Out of sample nothing beats zero.** The best cell is ridge on RTY at +0.12 % (DM t −0.32, i.e. noise). The
  table had left one significantly *worse*-than-zero cell unflagged: CL ridge, DM t 2.09, now marked (CL training mean,
  lasso and elastic net are at t 1.98) [K1-T8 `t8_oos.csv`; added by R10]. Pre-registered
  P19 ("every mean model ≤ 0.5 % OOS R² on ≥ 5/6") → **pass, 6/6**.
- **Regularisation "works" by switching the model off.** Time-series cross-validated lasso and elastic net chose the
  all-zero solution on all five CME series: the CV itself concluded there was no signal. Ridge shrinks toward zero and is
  correspondingly less bad than OLS on 5/6.
- **Raw-return targets are worse** than σ-scaled targets on 5/6 (CL the exception): fat-tailed, heteroskedastic targets
  let a few high-volatility bars dominate the fit (§3).
- These results agree with every earlier APEX experiment that forecast direction: E1 (0/99 tests beat the random walk),
  E9 (trend/momentum features redundant, 2-3 effective dimensions, as quoted in E15's prior) and study:quant_regime
  (signed trend features never improve OOS log loss by more than 0.25 %, as quoted in E9's prior). E15 (ML vs
  heuristics, results now in its report; R10 update): at H = 20 and 60 no model beat the ZERO/TREND baselines on any of
  12 dataset cells, and the ML models were often much worse (median log-loss change vs ZERO at H = 20: gradient boosting
  −11.3 %, logistic −6.2 %); no ML deployment was justified [E15, read by R10].

### H. Failure
Regression forecasts fail (spec §8.6 asks for this explicitly) when: the target overlaps (inflated t, DW ≈ 2/H); errors
are heteroskedastic (classical SEs wrong, raw-return fits dominated by volatile bars); regressors are collinear
(unstable signs); regressors are non-stationary (spurious fits, §10); the relation drifts (breaks, TIME_SERIES §7); the
feature set or specification was chosen after looking at the data (snooping, atlas 11 §3.22); and when the "signal" is
really volatility seasonality leaking into a mean model (hour-of-day mean effects flip sign between halves, TIME_SERIES
§9). See §12 for the consolidated list.

### I. Validation (pre-registered for Phase 6)
**EC-V1 (mean-forecast gate):** a regression may feed M18 (Directional) or M20 (Forecast drift) only if, on data after
2026-04-15 (fresh CME 1h/5m and BTC 1h when available), its OOS R² against zero is > 0.5 % with a one-sided DM (HAC lag
H, HLN-corrected) p < 0.05 after Holm across candidates, in ≥ 2/3 of instruments and in both halves of the fresh period.
Today every candidate fails this gate.

### J. APEX integration
- Mean-return OLS as a directional signal (M18) or forecast drift (M20) → **EXCLUDE**.
- OLS as an offline estimation tool (fitting fixed coefficients, residual diagnostics) → **RESEARCH-ONLY**.
- `ta.linreg` slope as a trend *descriptor* in M08 → covered by atlas 11 §3.10 (**INCLUDE-CORE as one descriptor**, ATR
  units, never as significance, never extrapolated).
- Online RLS in Pine → **EXCLUDE** by default (no candidate passes EC-V1; if ever needed, delayed updates and
  symmetrised P are mandatory).

### K. Sources
Welch & Goyal (2008) [PR, search-verified]; Campbell & Thompson (2008) [PR, search-verified]; Gauss-Markov [EDU];
atlas 11 §3.10 [atlas]; E1, E3, E9, E15 [APEX experiments]; Pine v6 reference `ta.linreg`, `matrix.inv`, `matrix.pinv`,
limitations page [DOC, opened local mirror]; statsmodels 0.15.0, scikit-learn 1.9.1 [DOC, used].

---

## 3. Heteroskedasticity: tests (Breusch-Pagan, White) and remedies (robust SEs, WLS, volatility scaling)

### A. Concept
Heteroskedasticity means Var(u_t | x_t) varies across observations. OLS stays unbiased but its classical standard
errors are wrong and it is no longer efficient.

### B. Foundation
Breusch & Pagan (1979), *Econometrica* 47(5):1287-1294, doi 10.2307/1911963: a Lagrange-multiplier test computable from
two least-squares regressions [PR, search-verified]. White (1980), *Econometrica* 48(4):817-838: a covariance estimator
consistent under heteroskedasticity of unknown form, and a direct test that compares it with the classical one [PR,
search-verified]. Weighted least squares (Aitken / GLS) [EDU].

### C. Mechanism
Return volatility clusters and follows the intraday clock (TIME_SERIES §5, §9), so the variance of any return-based
target changes by factors of 4-30 across hours and regimes. Any regression of returns on features inherits that.

### D. Mathematics
- **Breusch-Pagan (Koenker studentised form):** regress û² on the regressors Z; LM = n·R²_aux ~ χ²_{k−1} under
  homoskedasticity. Checked: statsmodels' LM equals n·R²_aux exactly [K1-T0b, 321.035 = 321.035].
- **White test:** the auxiliary regression adds squares and cross-products of the regressors; LM = n·R²_aux ~ χ²_q.
- **Heteroskedasticity-consistent (HC0) covariance:** V̂ = (X′X)⁻¹ X′ diag(û_t²) X (X′X)⁻¹.
- **WLS:** with known or estimated variances σ_t², β̂_WLS = (X′WX)⁻¹X′Wy, W = diag(1/σ_t²). It is identical to OLS on
  (y_t/σ_t, x_t/σ_t). Dividing only the target by σ_t ("volatility-scaled target") is a different model: it assumes the
  conditional mean is proportional to σ_t, which is the natural assumption for returns (Sharpe-like signals).
- **Volatility scaling and the forecast cone:** if y = μ(x) + σ(x)ε, the conditional quantiles are μ(x) + σ(x)F⁻¹(τ),
  so heteroskedasticity is *information about the distribution* even when μ(x) ≈ 0 (§9).

### E. Data
Residuals from any fitted model; a variance proxy σ_t (EWMA, ATR, range-based — TIME_SERIES §5).

### F. Implementation
Offline: `statsmodels.stats.diagnostic.het_breuschpagan`, `het_white`; `fit(cov_type="HC0"|"HAC")`; `sm.WLS`.
Pine: there is no inference to run on the chart; the Pine consequence is the design rule "scale targets and features by
a volatility unit" (ATR, σ_EWMA or the clock unit of TIME_SERIES §5).

### G. Reliability — results [K1-T8]
Breusch-Pagan and White p < 1e-10 on 6/6 training blocks even after the target is divided by σ_t: residual variance
still depends on the features (volatility level, hour of day). OOS, the σ-scaled-target OLS beats the raw-target OLS on
5/6 series (e.g. ES −1.7 % vs −7.2 %); WLS with w = 1/σ² improves on raw OLS on 5/6 but is never better than zero.

### H. Failure
- Treating classical t-statistics as evidence when BP/White reject (always, for returns).
- WLS with *estimated* weights that use future data (e.g. a σ computed over the whole sample) is leakage.
- WLS/σ-scaling helps efficiency, not predictability: it cannot create signal that is not there.

### I. Validation
**EC-V2:** every coefficient table APEX publishes (feature registry, model cards in atlas 11 §5.2) must show HC/HAC SEs;
a reviewer test in Phase 6 re-computes them and fails the card if any reported significance disappears.

### J. APEX integration
- Robust/HAC SEs → **INCLUDE-CORE** in the offline validation stack (M21 model cards, Phase 6).
- σ-scaling of targets and features → **INCLUDE-CORE** design rule in M02 (Instrument Normalisation) and M15 (Feature
  Registry).
- BP/White tests themselves → **RESEARCH-ONLY**.

### K. Sources
Breusch & Pagan (1979) [PR, search-verified]; White (1980) [PR, search-verified]; statsmodels diagnostics [DOC, used].

---

## 4. Autocorrelated residuals, overlapping targets and HAC inference

### A. Concept
When residuals are serially correlated, OLS SEs understate uncertainty. The most common cause in trading research is
self-inflicted: a forward-H target observed every bar overlaps H − 1 bars with its neighbour.

### B. Foundation
Durbin & Watson (1950), *Biometrika* 37:409-428 [PR, search-verified through secondary citations only]. Newey & West
(1987), *Econometrica* 55(3):703-708: a HAC covariance matrix that is positive semi-definite by construction [PR,
search-verified]. Breusch-Godfrey LM test [EDU]. Hansen-Hodrick standard errors for overlapping forecasts [EDU,
unverified as a specific citation].

### C. Mechanism
Two consecutive 12-bar forward returns share 11 one-bar returns. Their correlation is 11/12 ≈ 0.92 even when every
one-bar return is independent. A regression on such targets sees n rows but only about n/H independent outcomes.

### D. Mathematics
- **Durbin-Watson:** DW = Σ(û_t − û_{t−1})²/Σû_t² ≈ 2(1 − ρ̂₁). Checked on AR(1) residuals: 2.0002 vs 2.0002 (φ = 0),
  0.9921 vs 0.9923 (φ = 0.5), 0.2040 vs 0.2042 (φ = 0.9) [K1-T0b].
- **Overlapping sums:** if y_t = Σ_{j=1}^{H} r_{t+j} with iid r, then ρ₁(y) = (H − 1)/H and DW ≈ 2/H. Checked for
  H = 12 [K1-T0; value in TIME_SERIES §3]. The T8 residual DW of 0.166-0.175 sits exactly at 2/12 = 0.167: the features
  explain nothing of the overlap structure.
- **Newey-West:** Ω̂ = Γ̂₀ + Σ_{l=1}^{L} w_l(Γ̂_l + Γ̂_l′), w_l = 1 − l/(L + 1), Γ̂_l = n⁻¹Σ x_t û_t û_{t−l} x_{t−l}′;
  V̂ = (X′X)⁻¹ nΩ̂ (X′X)⁻¹. For overlapping targets L ≥ H − 1. Own implementation = statsmodels to 6 decimals for the SE of a
  mean (0.033717 both, AR(1) φ = 0.6, lag 10; the iid SE 0.018 is about half) [K1-T0b].
- **Effective sample size:** n_eff ≈ n/H for overlapping targets; E5 measured design effects of 4-28 for first-passage
  hit rates on NQ/ES 1h [E5]. A Wilson or iid CI on such rates is too narrow by √(design effect).
- **HAC is necessary, not sufficient:** it fixes variance estimation for stationary dependence. It does not fix
  non-stationarity (spurious regression: NW(12) SEs still reject 75.8 % of the time, §10) or specification search.

### E. Data
Residual series; the horizon H.

### F. Implementation
Offline: `fit(cov_type="HAC", cov_kwds={"maxlags": H})`, `kbdata.nw_se_mean`, `kbdata.dm_test`. Purge ≥ H bars between
training and test (atlas 11 §3.26); `TimeSeriesSplit(gap=H)` in cross-validation (used in T8).

### G. Reliability — results [K1-T8]
Coefficients with |t| > 2: classical 0, 3, 3, 3, 1, 8 vs HAC 0, 0, 0, 1, 0, 4 (NQ, ES, YM, RTY, CL, BTC). Pre-registered
P22a ("classical produces more significant coefficients than HAC on ≥ 5/6") → **pass, 5/6** (NQ ties at 0/0).

### H. Failure
- HAC with too short a lag (L < H − 1) under-corrects; with very long lags in short samples it is noisy (use HLN-type
  small-sample corrections for DM, §11).
- HAC does not repair look-ahead, purging failures, or data snooping.

### I. Validation
**EC-V3:** the Phase 6 statistics library check (E5 style): on simulated iid returns with H ∈ {12, 30, 60} overlapping
targets, the HAC-based DM test must have size within [0.03, 0.08] at nominal 5 % for n ≥ 2,000; otherwise increase L or
switch to non-overlapping sampling.

### J. APEX integration
HAC SEs and DM-with-HAC → **INCLUDE-CORE** in the offline validation stack (every acceptance test in Phase 6 and in
M21 recalibration). DW/LB on residuals → **RESEARCH-ONLY** diagnostics.

### K. Sources
Durbin & Watson (1950) [PR, search-verified via secondary citations]; Newey & West (1987) [PR, search-verified]; atlas
11 §3.20 and §3.26 [atlas]; E5 [APEX experiment].

---

## 5. Multicollinearity

### A. Concept
Regressors that are nearly linear combinations of each other make individual coefficients poorly determined.

### B. Foundation
Variance inflation factors and condition numbers [EDU]. Ridge regression was introduced precisely for "nonorthogonal"
designs (Hoerl & Kennard 1970, §7).

### C. Mechanism
Many technical indicators are transformations of the same few quantities. The OLS slope, the rate of change and the
EMA slope are all weighted averages of past returns (atlas 11 §3.10 gives corr(OLS slope, ROC) ≈ 0.93 under iid returns
for windows of the same 20 returns; with T8's windows, a 20-bar slope spanning 19 returns against a 20-bar ROC, the iid
value is 0.911 [R10 C1]), so they carry one piece of information, not three (spec Part XXVII.15).

### D. Mathematics
- VIF_j = 1/(1 − R_j²), where R_j² is from regressing x_j on the other regressors; the SE of β̂_j is inflated by √VIF_j.
  For two regressors with correlation ρ, VIF = 1/(1 − ρ²): ρ = 0.95 gives 10.26 and an SE inflation of 3.2× (checked:
  10.276 vs 10.276 at sample ρ = 0.9501) [K1-T0b].
- Collinearity does not bias OLS; it makes β̂_j unstable while the fitted value Xβ̂ along the shared direction stays
  well determined. Penalties (ridge) trade bias for variance along the poorly determined directions (§7).
- Condition number κ(X′X) = λ_max/λ_min of the standardised design; κ > 30 (on X, i.e. > 900 on X′X) is a common warning
  threshold [EDU, unverified as a specific source].

### E. Data
The feature matrix.

### F. Implementation
`statsmodels.stats.outliers_influence.variance_inflation_factor`; correlation matrices; in APEX, the feature registry
(M15) records each feature's family and computes it once.

### G. Reliability — results [K1-T8]
- VIF of the trend trio (OLS slope 20, ROC 20, EMA-20 slope, all in σ units): slope 8.6-9.8, ROC 10.7-13.1, EMA slope
  21.8-24.4. Max VIF > 10 on 6/6 → pre-registered P22b **pass**.
- Exploratory (not pre-registered): fitting the same OLS on the two halves of each training block flipped the sign of
  1-3 of the 3 trend coefficients on every series (e.g. YM: −1.67/+0.57, −1.37/+1.27, +4.04/−4.85) and of 4-10 of all 14
  coefficients. Individual coefficients of collinear technical features are not interpretable.

### H. Failure
- Reading a collinear feature's sign as "the market rewards X".
- Counting collinear features as independent confluence votes (E9 measured 2-3 effective dimensions among the trend/
  momentum family).

### I. Validation
**EC-V4:** before any score combines features, the registry computes pairwise correlations and VIFs on ≥ 2 instruments
and both halves; any pair with |ρ| ≥ 0.9 or VIF ≥ 10 must be merged into one factor (consistent with TIME_SERIES TS-V5).

### J. APEX integration
VIF/correlation audit → **INCLUDE-CORE** as a design-time rule for M15 (Feature Registry) and M14/M18 scoring; the audit
itself is **RESEARCH-ONLY** (offline).

### K. Sources
Hoerl & Kennard (1970) [PR, search-verified]; atlas 11 §3.10 [atlas]; E9 [APEX experiment]; statsmodels VIF [DOC, used].

---

## 6. Robust regression (Huber M-estimation, least absolute deviations)

### A. Concept
Estimators that down-weight large residuals, so a few extreme bars do not drive the fit.

### B. Foundation
Huber (1964), *Annals of Mathematical Statistics* 35(1):73-101, doi 10.1214/aoms/1177703732 [PR, search-verified]. LAD is
quantile regression at τ = 0.5 (Koenker & Bassett 1978, §9).

### C. Mechanism
Return distributions are fat-tailed (Student-t ν ≈ 2.5-3 on 1h futures, TIME_SERIES §5), so OLS is sensitive to the
largest bars; robust losses reduce that sensitivity.

### D. Mathematics
Huber loss ρ_c(u) = u²/2 for |u| ≤ c, c|u| − c²/2 otherwise (c = 1.345 in units of a robust scale); solved by
iteratively re-weighted least squares with weights min(1, c·s/|û|) (details and Pine form in atlas 11 §3.11).

### E. Data
As OLS.

### F. Implementation
`sklearn.linear_model.HuberRegressor` (T8); Pine Huber IRLS on a 2 × 2 slope problem is feasible (atlas 11 §3.11).

### G. Reliability — results [K1-T8]
OOS R² of Huber: −2.1 %, −3.0 %, −1.7 %, −0.3 %, −3.2 %, −0.2 % (worse than zero on 6/6, worse than OLS on 2/6: NQ and ES). Robustness
to outliers does not create predictive content.

### H. Failure
When the "outliers" are the informative observations (volatility shocks), down-weighting them discards exactly the
bars a risk model must see.

### I. Validation
Atlas 11 §3.11 already pre-registers the relevant test (direction-flip rate of a robust slope on thin sessions).

### J. APEX integration
Huber as a forecasting regression → **EXCLUDE** (T8). Huber slope as an optional robust *descriptor* → per atlas 11
§3.11 (**INCLUDE-OPTIONAL**, off by default). Huber/LAD offline → **RESEARCH-ONLY**.

### K. Sources
Huber (1964) [PR, search-verified]; atlas 11 §3.11 [atlas]; scikit-learn HuberRegressor [DOC, used].

---

## 7. Regularisation: ridge, lasso and elastic net

### A. Concept
Add a penalty on coefficient size to the least-squares objective to reduce variance (ridge), select variables (lasso),
or both (elastic net).

### B. Foundation
Hoerl & Kennard (1970), "Ridge regression: biased estimation for nonorthogonal problems", *Technometrics* 12(1):55-67,
doi 10.2307/1267351 [PR, search-verified: adds small positive quantities to the diagonal of X′X; biased estimates with
smaller MSE]. Tibshirani (1996), *JRSS B* 58(1):267-288 [PR, search-verified]. Zou & Hastie (2005), *JRSS B*
67(2):301-320 [PR, search-verified: combines lasso and ridge penalties; selects groups of correlated variables].

### C. Mechanism
With many weak, correlated features and a low signal-to-noise ratio, unpenalised OLS over-fits. Shrinking coefficients
toward zero lowers estimation variance; when the true signal is near zero, the optimal amount of shrinkage is "almost
all of it".

### D. Mathematics
- **Ridge:** β̂ = argmin ‖y − Xβ‖² + λ‖β‖² = (X′X + λI)⁻¹X′y (centred data, intercept unpenalised). With the SVD
  X = UDV′, β̂ = Σ_j v_j [d_j/(d_j² + λ)] u_j′y: each principal direction is shrunk by d_j²/(d_j² + λ). Checked against
  scikit-learn (1.1e-16) and the SVD form (1.7e-16) [K1-T0b].
- **Lasso:** β̂ = argmin (1/2n)‖y − Xβ‖² + α‖β‖₁ (scikit-learn's scaling). On an orthonormal design (X′X = nI) the
  solution is soft-thresholding of OLS, β̂_j = sign(b_j)·max(|b_j| − α, 0); checked to 4.4e-16, with 2 of 5 coefficients
  set exactly to zero [K1-T0b].
- **Elastic net:** (1/2n)‖y − Xβ‖² + α[ρ‖β‖₁ + (1 − ρ)/2·‖β‖²] (ρ = `l1_ratio`).
- **Bayesian reading:** ridge = posterior mode under a Gaussian prior β ~ N(0, σ²/λ·I); lasso = posterior mode under a
  Laplace prior [EDU]. This is the honest version of "shrink toward no effect" (spec §8.5).
- **Tuning without leakage:** standardise with training statistics only; choose λ by time-ordered cross-validation
  with a gap ≥ H between folds (`TimeSeriesSplit(n_splits=5, gap=H)`), never k-fold shuffling.

### E. Data
Standardised features (training mean/SD).

### F. Implementation
Offline: `RidgeCV`, `LassoCV`, `ElasticNetCV` with `TimeSeriesSplit(gap=12)` (T8). Pine: a fitted penalised model is just
fixed coefficients (a dot product, feasible); fitting it in Pine is unnecessary.

### G. Reliability — results [K1-T8]
- CV-chosen lasso and elastic net kept **0** of 14 features on all five CME series (so their forecast equals the training
  mean) and 12 / 10 of 14 on BTC (OOS R² −0.48 % / −0.45 %).
- Ridge OOS R²: −0.99 %, −1.03 %, −0.34 %, +0.12 %, −0.30 %, −0.47 %; better than OLS on 5/6, never significantly better
  than zero.
- Interpretation: in a near-zero-signal problem, a correctly tuned penalty converges to the null model. The penalty is a
  good *detector of no signal*, not a source of signal.

### H. Failure
- Tuning λ on the test block, or with shuffled CV on overlapping targets, makes regularised models look predictive.
- Lasso's variable "selection" among correlated features is unstable across samples (it picks one of a group
  arbitrarily); elastic net is more stable but still selects noise when the signal is zero.

### I. Validation
**EC-V5:** if a future candidate feature set is offered for M18/M20, its ridge and lasso fits must be tuned by gap-H
time-series CV on training data only; if CV selects the null model, the candidate is rejected without further testing.

### J. APEX integration
Ridge/lasso/elastic net → **RESEARCH-ONLY** (offline model fitting and a "no-signal" screen). In Pine → **EXCLUDE**
(nothing to ship: CV chose the null model).

### K. Sources
Hoerl & Kennard (1970); Tibshirani (1996); Zou & Hastie (2005) [PR, search-verified]; scikit-learn 1.9.1 [DOC, used].

---

## 8. Logistic regression

### A. Concept
A generalised linear model for a binary outcome: P(y = 1 | x) = σ(x′β) = 1/(1 + e^{−x′β}).

### B. Foundation
Maximum-likelihood GLM theory [EDU]. Proper scoring rules and calibration are covered in atlas 11 §3.14 and §3.18 and in
atlas 13 [atlas].

### C. Mechanism
Logistic regression is the natural tool for "will price touch level L within H bars?" and "is r_{t,t+H} > 0?". The first
target has strong, stable structure (distance and volatility, E3/E4); the second does not (T8, E1).

### D. Mathematics
- Log-likelihood ℓ(β) = Σ [y_t ln p_t + (1 − y_t) ln(1 − p_t)]; gradient X′(y − p); Hessian −X′diag(p(1 − p))X; Newton
  steps = iteratively re-weighted least squares. L2-penalised version: ℓ(β) − ‖β‖²/(2C) (scikit-learn's C = 1 in T8).
- **Log loss** = −ℓ/n; the base-rate model at p = 0.5 scores ln 2 = 0.69315 nats; at p = 0.52 it scores 0.69235
  [K1-T0b]. A direction model must beat the training base rate *out of sample*; a gain of 0.002 nats is ~0.3 %.
- **AUC** = P(score of a random positive > score of a random negative); 0.5 = no discrimination. AUC ignores calibration.
- **Offset logistic:** logit p = logit p₀(x) + z′γ adds adjustments z to a prior surface p₀ (used by E3/E4 for the touch
  surface; atlas 11 §3.14).
- **Online form** (if ever used): β ← β + η(y_{t−H} − p_{t−H})x_{t−H}, updated only when the outcome resolves (delayed).

### E. Data
Binary outcome defined causally (sign of the forward return; first passage of a level).

### F. Implementation
Offline: `sklearn.linear_model.LogisticRegression`, `statsmodels.Logit`. Pine: evaluating a fitted logistic model is
`1 / (1 + math.exp(-z))` (feasible); E3/E4 already define the coefficients and the minimum-sample rules for labelling a
number as a probability (ECE ≤ 0.05 and ≥ 200 resolved targets in E3; ≥ 150 per bucket and ECE ≤ 6 pp over ≥ 1,000
outcomes in E4).

### G. Reliability — results [K1-T8] and cross-references
Direction of the 12-bar return (14 features, L2-penalised, same split as §2):

| Series | OOS log loss model | base rate | gain (nats) | AUC |
|---|---|---|---|---|
| NQ 1h | 0.69589 | 0.69491 | −0.00098 | 0.514 |
| ES 1h | 0.70116 | 0.69519 | −0.00597 | 0.504 |
| YM 1h | 0.71050 | 0.69494 | −0.01556 | 0.475 |
| RTY 1h | 0.69485 | 0.69392 | −0.00093 | 0.543 |
| CL 1h | 0.71183 | 0.69065 | −0.02118 | 0.501 |
| BTC 1h | 0.69678 | 0.69503 | −0.00174 | 0.528 |

The model is worse than the base rate on 6/6. Pre-registered P20: gain < 0.002 nats on ≥ 5/6 → **pass, 6/6**; AUC in
[0.47, 0.54] → **5/6** (RTY 0.543, while its log loss is still worse than the base rate). R10 tested the RTY AUC: a
moving-block bootstrap of the test block (blocks of 48 bars, 2,000 draws) gives a 95 % interval of [0.501, 0.593], with
2.4 % of draws ≤ 0.5 (NQ 0.514: [0.482, 0.563]). So the RTY ranking is marginally better than chance, not clearly
noise. It would not survive Holm across the six series (a one-sided p of about 0.024 against a 0.0083 threshold), and
with worse log loss it is the "ranks slightly, miscalibrated" case in H below [R10 C6, `redteam_R10/out_r10/`].
Cross-reference (where logistic regression does work): E3's OOS-checked touch model (log distance, its square,
ln(ATR14/ATR100)) and E4's empirical first-passage surface. E15's prior (from study:calib_ml, as quoted in E15 §A0)
is that no online learner beat the distance-matched touch baseline on clean data (best −0.06 … +0.15 % log loss). E15's
results are now complete (read by R10; this sentence replaces "results section still empty"). Only the 15-feature
logistic (LR15) beat the recalibrated driftless first-passage benchmark (HEUR1): 8/12 datasets by bootstrap, exactly
7/12 under the HAC and day-level sign-flip tests of E15's own red-team pass. No model beat HEUR2, which is E3's
low-dimensional logistic (distance spline + ln(ATR14/ATR100) + side). LR15 failed coefficient sign stability (7/12
against the 8 required), so no ML model was deployed [E15]. This supports the low-dimensional logistic surface over
richer learners.

### H. Failure
- Probabilities from a direction logistic look "calibrated" near 0.5 because they never leave 0.5: calibration without
  resolution is worthless (atlas 13).
- Overlapping binary targets inflate apparent significance exactly as in §4.
- AUC > 0.5 with worse log loss means the model ranks slightly but its probabilities are miscalibrated.

### I. Validation
**EC-V6:** a direction logistic may display a probability only if it beats the base rate in OOS log loss with DM (HAC
lag H) p < 0.05 on ≥ 2/3 instruments; otherwise APEX shows no directional probability (consistent with spec Part XXVII.6
and E3's "Draw Score" rule).

### J. APEX integration
- Logistic touch-probability surface fitted offline (E3/E4) and evaluated in Pine → **INCLUDE-CORE** (M17 DOL Ranking,
  M21 Calibration), subject to E3/E4's calibration gates.
- Logistic direction model → **EXCLUDE** (T8).
- Online logistic re-fitting in Pine → **EXCLUDE** (E4 found online recalibration lost 48/48 comparisons; only the shrunk
  per-bucket shift is allowed).

### K. Sources
atlas 11 §3.14, §3.18; atlas 13 [atlas]; E3, E4, E15 [APEX experiments]; scikit-learn LogisticRegression [DOC, used].

---

## 9. Quantile regression

### A. Concept
Estimate a conditional quantile Q_τ(y | x) instead of the conditional mean, by minimising the asymmetric absolute
("check" or pinball) loss.

### B. Foundation
Koenker & Bassett (1978), "Regression quantiles", *Econometrica* 46(1):33-50 [PR, search-verified].

### C. Mechanism
In markets the mean is nearly unpredictable but the scale is predictable (volatility clustering and the intraday clock).
Under y = μ + σ(x)ε the conditional quantiles are μ + σ(x)F⁻¹(τ), so quantile regression on volatility features should
predict the tails and not the median. That is the econometric basis of the honest forecast cone (E1's U3 bands).

### D. Mathematics
- Check loss ρ_τ(u) = u(τ − 1[u < 0]); β̂_τ = argmin Σ ρ_τ(y_t − x_t′β); solved by linear programming / interior point.
- Location-scale identity, checked: with y = x·ε, ε ~ N(0, 1), x ∈ [0.5, 2], the fitted slopes are −1.278, −0.026,
  +1.257 at τ = 0.1, 0.5, 0.9 against z_τ = −1.282, 0, +1.282 [K1-T0b].
- Pinball loss is a proper scoring rule for quantiles; coverage P(y ≤ Q̂_τ) should equal τ.
- **Volatility-scaled empirical quantiles** (E1 U3: Q̂_τ = σ̂_H × empirical quantile of standardised residuals, per
  volatility tercile) are a constrained quantile regression with σ̂_H as the single scale regressor.

### E. Data
Forward returns; volatility state (log EWMA σ, ln(ATR14/ATR100), |r_t|, hour of day).

### F. Implementation
Offline: `statsmodels.regression.quantile_regression.QuantReg` (T8). Pine: evaluating fixed quantile coefficients or
σ̂_H × stored quantiles is a few multiplications (feasible, and already the E1 recommendation).

### G. Reliability — results [K1-T8]
Raw forward 12-bar return (%) on [log EWMA σ, ln(ATR14/ATR100), |r_t|, hour sin/cos]; OOS pinball loss vs the
unconditional training quantile:

| Series | gain τ = 0.1 | gain τ = 0.5 | gain τ = 0.9 | coverage τ = 0.1 (model / uncond.) | coverage τ = 0.9 (model / uncond.) |
|---|---|---|---|---|---|
| NQ | 5.0 % | 0.2 % | 10.5 % | 0.117 / 0.133 | 0.926 / 0.893 |
| ES | 2.2 % | 0.3 % | 13.6 % | 0.122 / 0.126 | 0.933 / 0.891 |
| YM | 4.4 % | −0.1 % | 10.7 % | 0.126 / 0.129 | 0.908 / 0.892 |
| RTY | 6.4 % | 0.6 % | 15.3 % | 0.121 / 0.131 | 0.877 / 0.871 |
| CL | 6.9 % | −0.8 % | 10.1 % | 0.147 / 0.176 | 0.745 / 0.713 |
| BTC | 4.8 % | 0.0 % | 5.6 % | 0.091 / 0.071 | 0.918 / 0.936 |

- Pre-registered P21 ("≥ 5 % gain at both τ = 0.1 and 0.9 on ≥ 5/6; < 1 % at the median") → tails **fail (2/6)**,
  median **pass (6/6)**. NQ's lower-tail gain is 4.98 %, just below the threshold.
- The pattern is the predicted one (scale, not location, is forecastable), but it is **asymmetric**: upper-tail gains
  (5.6-15.3 %) exceed lower-tail gains (2.2-6.9 %) on 6/6. Post-hoc reading (unverified): the OOS blocks contain sharp
  sell-offs (CME: Nov 2025 - Apr 2026; CL coverage at τ = 0.9 only 0.745 shows a regime shift), so a symmetric scale model
  under-predicts the lower tail. Volatility-tercile conditioning (E1 U3) or separate lower/upper scale terms are the
  candidate fixes; not tested here.

### H. Failure
- Quantile crossing when quantiles are fitted separately (enforce monotonicity or fit σ and standardised quantiles).
- Distribution shifts (CL above) break coverage; a live coverage self-check is required (E1 recommendation).
- Quantile regression with many features over-fits the tails, which have few observations.

### I. Validation
**EC-V7:** for M20's cone, on fresh data: OOS pinball loss of σ̂_H-scaled quantiles must beat unconditional quantiles by
≥ 3 % at τ ∈ {0.1, 0.9} on ≥ 2/3 of series, and rolling 500-bar coverage must stay within ±5 pp of nominal on ≥ 80 % of
windows (DM with HAC lag H for the loss difference).

### J. APEX integration
Volatility-scaled quantiles (σ̂_H × stored standardised quantiles, per regime tercile) → **INCLUDE-CORE** in M20 Forecast
(cone) and M22 Risk (invalidation distance), fitted offline. Full multi-feature quantile regression → **RESEARCH-ONLY**.

### K. Sources
Koenker & Bassett (1978) [PR, search-verified]; E1 (U3 bands) [APEX experiment]; statsmodels QuantReg [DOC, used].

---

## 10. Spurious regression and cointegration

### A. Concept
Regressing one non-stationary (I(1)) series on another produces large t-statistics and R² even when the series are
independent (spurious regression). If a linear combination of I(1) series is stationary, they are cointegrated and the
level regression is meaningful.

### B. Foundation
Granger & Newbold (1974), *J. Econometrics* 2(2):111-120 [PR, search-verified in the TIME_SERIES session]. Phillips (1986),
"Understanding spurious regressions in econometrics", *J. Econometrics* 33(3):311-340, doi
10.1016/0304-4076(86)90001-1, derived the asymptotics (the t-statistic diverges) [PR, search-verified by R10:
bibliographic record only]. Engle & Granger (1987), "Co-integration and error correction: representation, estimation, and testing",
*Econometrica* 55(2):251-276 [PR, search-verified: representation theorem, two-step estimator, tests with Monte-Carlo
critical values].

### C. Mechanism
Two random walks wander; over any finite sample their paths are correlated by chance, and OLS treats the shared drift
as signal. Cointegration would arise from arbitrage tying prices together (index futures vs their constituents; calendar
spreads); between different indices it is an empirical question.

### D. Mathematics
- Spurious regression: with independent random walks, t_β̂ = O_p(√T), R² does not converge to zero, and DW → 0. Checked:
  median |t| = 4.59, 14.65, 48.30 at T = 100, 1,000, 10,000, so |t|/√T ≈ 0.46-0.48 is stable [K1-T0b].
- Engle-Granger: (1) OLS y_t = a + b x_t + e_t on levels; (2) unit-root test on ê_t with EG critical values (not the
  ordinary DF values, because b̂ was estimated). Error-correction model: Δy_t = c + α ê_{t−1} + Σ γ_j Δx_{t−j} + … with α < 0.
- Return regression (the valid alternative for non-cointegrated I(1) prices): Δy_t = a + β Δx_t + u_t gives the hedge
  ratio / beta with ordinary (HAC) inference.

### E. Data
Log prices on common timestamps (inner join), 1h.

### F. Implementation
Offline: `statsmodels.tsa.stattools.coint` (EG), OLS on levels and on returns with HAC(24) (`t1_unitroot.py`). Pine:
level regressions between symbols via `request.security` are feasible but meaningless unless cointegration holds; return
betas and correlations (`ta.correlation` on returns) are the valid form [DOC: reference/ta.md, opened].

### G. Reliability — results [K1-T1, T1b]
**Spurious regression (simulation, [K1-T1b] in `t1_unitroot.py`; growth rate from [K1-T0b]).** Independent Gaussian
random walks y, x, n = 1,000, 2,000 pairs, OLS y on (1, x):

| Regression | share \|t\| > 1.96 (nominal 5 %) | median \|t\| | median R² | median DW |
|---|---|---|---|---|
| levels, classical SE | **92.6 %** | 13.69 | 0.158 | 0.015 |
| levels, Newey-West(12) SE (500 pairs) | **75.8 %** | — | — | — |
| first differences, classical SE | 5.0 % | — | — | — |

Median |t| = 4.59, 14.65, 48.30 at T = 100, 1,000, 10,000 (|t|/√T = 0.46-0.48) [K1-T0b]: more data makes the nonsense more
"significant", not less. P(T1b) passes (> 50 % in levels, ≈ 5 % in differences).

**Engle-Granger on equity-index futures (real data, 1h log closes on common timestamps; exploratory, no prediction).**

| Pair (y ~ x) | sample | n | EG stat | EG p | levels β | levels R² | levels DW | returns β (HAC(24) t) | returns R² |
|---|---|---|---|---|---|---|---|---|---|
| NQ ~ ES | full | 6,270 | −3.02 | 0.107 | 1.237 | 0.988 | 0.0057 | 1.183 (86.9) | 0.935 |
| NQ ~ ES | half 1 | 3,135 | −3.15 | 0.079 | 1.281 | 0.993 | 0.0129 | 1.151 (89.9) | 0.942 |
| NQ ~ ES | half 2 | 3,135 | −1.87 | 0.594 | 1.088 | 0.761 | 0.0048 | 1.247 (75.3) | 0.925 |
| YM ~ ES | full | 6,270 | −2.56 | 0.253 | 0.808 | 0.950 | 0.0054 | 0.855 (82.6) | 0.803 |
| YM ~ ES | half 1 | 3,135 | −3.00 | 0.110 | 0.684 | 0.962 | 0.0171 | 0.857 (71.7) | 0.812 |
| YM ~ ES | half 2 | 3,135 | −2.39 | 0.331 | 1.171 | 0.763 | 0.0083 | 0.850 (44.6) | 0.785 |
| RTY ~ ES | full | 6,270 | −2.55 | 0.259 | 1.278 | 0.940 | 0.0051 | 1.224 (51.3) | 0.745 |
| RTY ~ ES | half 1 | 3,135 | −3.13 | 0.083 | 1.103 | 0.962 | 0.0159 | 1.180 (37.9) | 0.744 |
| RTY ~ ES | half 2 | 3,135 | −1.62 | 0.714 | 1.224 | 0.427 | 0.0034 | 1.310 (40.4) | 0.751 |

Reading:
- **No cointegration is demonstrated** in any of the 9 pair × sample tests at 5 % (p 0.08-0.71). The first halves come
  closest (p 0.08-0.11), the second halves are far away (p 0.33-0.71). Neither half rejects at 5 %, so no half can be
  called "mean-reverting"; the pattern only shows that a spread's apparent tightness changes from one half to the next
  (R10 removed an overclaim here). One year is short for an EG test (low power, H below), so this is "not
  demonstrated", not "proved absent".
- **The level regressions look excellent and mean nothing:** R² up to 0.99 with DW ≈ 0.005 is exactly the simulated
  spurious-regression pattern above. Level betas move 11-71 % between halves (YM ~ ES 0.68 → 1.17).
- **The return regressions are the valid object:** betas 0.85-1.31 with HAC t 38-90 and R² 0.74-0.94, and they move
  1-11 % between halves (YM ~ ES 0.857 → 0.850; NQ ~ ES 1.15 → 1.25; RTY ~ ES 1.18 → 1.31). The NQ and RTY changes are
  economically meaningful (a 10 % hedge-ratio drift in six months), so even return betas need a rolling or EWMA estimate,
  not a constant.

### H. Failure
- Level-on-level regressions or "spreads" between indices treated as mean-reverting without a cointegration test.
- Engle-Granger has low power in one-year samples and is sensitive to breaks; a "cointegrated" verdict in one half and
  not the other is the norm, not the exception.
- Correlation of *levels* (e.g. a rolling correlation of closes) is a spurious-regression statistic.

### I. Validation
**EC-V8:** any M14 feature that uses a spread or level relationship between two instruments must show EG rejection at
5 % in both halves of ≥ 1 year of data and a negative, HAC-significant error-correction coefficient; otherwise the feature
must be built from returns.

### J. APEX integration
- Return correlations and betas → per the intermarket atlas (M14); this document adds the rule **returns, not levels**
  (**INCLUDE-CORE** design rule).
- Cointegration / ECM → **RESEARCH-ONLY**.
- Level regressions, level correlations, "regression channels" between symbols → **EXCLUDE**.

### K. Sources
Granger & Newbold (1974) [PR, search-verified]; Phillips (1986) [PR, search-verified by R10]; Engle & Granger (1987)
[PR, search-verified]; statsmodels `coint` [DOC, used].

---

## 11. Forecast-evaluation econometrics (the acceptance machinery)

### A. Concept
Statistical tests that decide whether one forecast is better than another out of sample, accounting for dependence,
estimation noise and nesting.

### B. Foundation
Diebold & Mariano (1995), "Comparing predictive accuracy", *J. Business & Economic Statistics* 13(3):253-263 [PR,
search-verified; the CR-6 pass opened the publisher's page on 2026-12-17, which gives vol. 13, no. 3, pp. 253-263].
Harvey, Leybourne & Newbold (1997), "Testing the equality of prediction mean squared errors", *Int. J.
Forecasting* 13:281-291 (small-sample correction) [PR, search-verified]. Clark & West (2007), "Approximately normal tests
for equal predictive accuracy in nested models", *J. Econometrics* 138(1):291-311 [PR, search-verified: a larger model
nesting the true smaller one has higher OOS MSPE because of estimation noise; adjust for it]. Mincer & Zarnowitz (1969),
"The evaluation of economic forecasts", NBER volume *Economic Forecasts and Expectations*, pp. 3-46 [EDU/PR chapter,
search-verified]. Patton (2011) robust volatility loss functions [PR, atlas-verified]. Welch & Goyal (2008) [PR,
search-verified].

### C. Mechanism
In-sample fit rewards complexity; out-of-sample comparisons with the right loss and the right standard errors are the
only defence against fitting noise.

### D. Mathematics
- **DM:** d_t = L(e₁,t) − L(e₂,t); DM = d̄/√(V̂_HAC(d̄)), lag ≥ H − 1; asymptotically N(0, 1) for non-nested forecasts.
- **HLN correction:** multiply DM by √[(n + 1 − 2h + h(h − 1)/n)/n] and use t_{n−1} critical values. The factor is
  0.9998 (n = 3,000, h = 1), 0.9962 (n = 3,000, h = 12), 0.9410 (n = 500, h = 30) [K1-T0b]: it matters only for short
  samples with long horizons.
- **Clark-West** (nested: model 2 adds regressors to model 1): f̂_t = (y − ŷ₁)² − [(y − ŷ₂)² − (ŷ₁ − ŷ₂)²]; test mean(f̂) > 0
  with a one-sided HAC t. Relevant when "zero forecast" is nested in "regression forecast": the plain DM is then
  conservative against the larger model. (Not run in T8: every regression lost to zero by margins far larger than the
  Clark-West adjustment could reverse; stated, not tested.)
- **Mincer-Zarnowitz:** RV_t = a + b F_t + u_t; an unbiased forecast has a = 0, b = 1; the MZ R² measures information
  content. Against a noisy proxy, MZ R² is low even for good forecasts (TIME_SERIES §5: MZ R² rose 4-7× when the 5m
  proxy changed from squared returns to 1-minute realised variance).
- **Losses:** squared error for means; log loss/Brier for probabilities; pinball for quantiles; QLIKE for variances
  (robust to proxy noise, Patton 2011).
- **Multiple comparisons:** Holm within each family of tests (atlas 11 §3.22).

### E. Data
Paired forecast and outcome series on identical origins.

### F. Implementation
`kbdata.dm_test` (Bartlett HAC, lag H); atlas 11 §3.20 gives the Pine-independent spec; `apexstats.py` (E5) holds the
tested library versions for Phase 6.

### G. Reliability — every OOS comparison in this folder pair
| Forecast family | Benchmark | Result | Source |
|---|---|---|---|
| AR(p), ARMA(1,1) mean | zero | OOS R² −1.47 % to −0.01 % on 12/12 series (6 1h + 6 5m); AR(p) significantly worse than zero (DM t > 2) on 6/12 | [K1-T2] |
| Kalman / rolling-OLS / baseline drift | random walk | 0/12 beat by ≥ 1 % at H = 1, 12, 60 | [K1-T4] |
| OLS/Huber/ridge/lasso/EN/WLS mean | zero | ≤ +0.12 %, 39/42 cells negative | [K1-T8] |
| Logistic direction | base rate | worse on 6/6 | [K1-T8] |
| Quantile regression tails | unconditional quantiles | +2.2 % to +15.3 % | [K1-T8] |
| Volatility models (clock, ATR, GARCH, EWMA) | EWMA / rolling-50 | large, significant gains (DM t to −12.8) | [K1-T3] |

The forecastable objects are second moments and distribution shape; first moments are not.

### H. Failure
- DM on overlapping losses without HAC; "OOS" blocks that were used for tuning; choosing the best of many models and
  testing only the winner (use Holm or a reality-check style correction; White 2000 and Hansen 2005 SPA [PR, search-verified by R10:
  bibliographic records only, §16]).
- Using MSE to compare volatility forecasts against squared returns (dominated by outliers; use QLIKE).

### I. Validation
These tests *are* the validation machinery; EC-V1, V6, V7 and TIME_SERIES TS-V3/V4 specify their use.

### J. APEX integration
DM (HAC, HLN), Clark-West for nested candidates, MZ, QLIKE/pinball/log loss with Holm → **INCLUDE-CORE** in the offline
validation stack (Phase 6, M21 recalibration). None runs in Pine except the simple live coverage/calibration self-checks
already specified by E1/E4.

### K. Sources
Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997); Clark & West (2007); Mincer & Zarnowitz (1969); Welch &
Goyal (2008) [search-verified]; Patton (2011) [atlas-verified]; atlas 11 §3.20, §3.22 [atlas].

---

## 12. Where a regression forecast fails — consolidated (spec §8.6)

| Failure | Symptom | Evidence here | Guard in APEX |
|---|---|---|---|
| Overlapping targets | DW ≈ 2/H, inflated t | DW 0.166-0.175 at H = 12; classical \|t\|>2 counts up to 8 vs HAC 4 | HAC lag ≥ H − 1; purge ≥ H |
| Heteroskedasticity | BP/White reject; raw-return fits dominated by volatile bars | BP/White p < 1e-10 on 6/6; raw-target OLS worse than σ-scaled on 5/6 | σ-scaling; robust SEs |
| Collinearity | VIF > 10, sign flips | trend-trio VIF up to 24.4; 1-3 sign flips of 3 between training halves | one feature per family (M15) |
| Non-stationary regressors | spurious t, R², DW → 0 | independent random walks: \|t\| > 1.96 in 92.6 % (NW-HAC 75.8 %); index-futures levels: R² 0.43-0.99, DW ≤ 0.017, EG never rejects | returns, not levels |
| No signal | OOS R² < 0, CV picks the null model | 39/42 cells negative; lasso/EN keep 0 features on 5/6 | EC-V1 gate; zero drift |
| Calibration without resolution | probabilities near 0.5, worse log loss | logistic gain −0.0009 to −0.021 nats | "Draw Score" until calibrated (E3/E4) |
| Distribution shift | coverage breaks | CL τ = 0.9 coverage 0.745; lower-tail QR gains smaller than upper | live coverage self-check (E1) |
| Data snooping | in-sample significance, OOS failure | F p < 0.01 on 5/6 in-sample, no OOS gain > 0.12 % | pre-registration, Holm |
| Seasonality leaking into means | hour "effects" that flip | hour mean profile correlation between halves −0.44 to +0.39 (TIME_SERIES §9) | no hour/weekday mean effects |
| Look-ahead in online fits | unrealistically good live fit | (design rule) | delayed updates only |

---

## 13. Conclusions for APEX: which regression tools in Pine, which offline

| Tool | Pine v6 form | Feasible? | Decision | Module(s) | Evidence level of output / test |
|---|---|---|---|---|---|
| OLS mean-return forecast | dot product of fixed β | yes | **EXCLUDE** | M18, M20 | L4; T8 OOS ≤ 0.12 % |
| `ta.linreg` slope as descriptor | `ta.linreg` | yes | per atlas 11 §3.10 (one trend descriptor) | M08 | L2 |
| Rolling multivariate OLS / RLS | `matrix.inv`, `var` RLS | costly / yes | **EXCLUDE** (no signal; look-ahead and stability traps) | — | T8, T0c |
| Robust SE / HAC / DM / HLN / Clark-West | — | — | **INCLUDE-CORE** offline | Phase 6, M21 | L3 tests; T0b |
| BP / White / DW / LB / VIF diagnostics | — | — | **RESEARCH-ONLY** (audit) ; VIF rule **INCLUDE-CORE** at design time | M15 | T8 |
| σ-scaling of targets/features | `ta.atr`, EWMA σ | yes | **INCLUDE-CORE** design rule | M02, M15 | L2; T8 |
| Huber / LAD forecast | IRLS | yes | **EXCLUDE** (forecast); descriptor per atlas 11 §3.11 | — | T8 |
| Ridge / lasso / elastic net | fixed β | yes | **RESEARCH-ONLY** (null-model screen) | offline | T8 |
| Logistic touch surface (E3/E4) | `1/(1+math.exp(-z))` | yes | **INCLUDE-CORE** (fixed, offline-fitted coefficients, calibration gates) | M17, M21 | L4; E3/E4 |
| Logistic direction | same | yes | **EXCLUDE** | M18 | T8 |
| Online logistic/RLS re-fitting | `var` updates | yes | **EXCLUDE** (E4: 48/48 losses for online recalibration) | — | E4 |
| σ̂_H-scaled quantiles (cone) | multiplications | yes | **INCLUDE-CORE** | M20, M22 | L4; T8, E1 |
| Multi-feature quantile regression | fixed β per τ | yes | **RESEARCH-ONLY** | offline | T8 |
| Level regressions / level correlations between symbols | `request.security` + OLS | yes | **EXCLUDE** | M14 | T1, T1b |
| Cointegration / ECM | offline | — | **RESEARCH-ONLY** | offline | T1 |
| Polynomial term (log distance)² in touch model | fixed β | yes | **INCLUDE-CORE** within the E3 surface | M17 | E3 |

---

## 14. Pre-registered prediction scorecard (ECONOMETRICS part of `PREREG.md`)

| ID | Prediction (abridged) | Result | Verdict |
|---|---|---|---|
| T1b | Spurious regression: share \|t\| > 1.96 > 50 % in levels, ≈ 5 % in differences | levels 92.6 % (> 50 %); differences 5.0 % | **pass** |
| T1-coint | Engle-Granger on NQ~ES, YM~ES, RTY~ES (exploratory, no prediction) | no EG rejection at 5 % in 9/9 pair × sample tests (p 0.08-0.71); levels R² 0.43-0.99 with DW ≤ 0.017 | exploratory |
| P19 | Every mean model OOS R² ≤ 0.5 % on ≥ 5/6 | max +0.12 %; 6/6 | **pass** |
| P20 | Logistic OOS gain < 0.002 nats on ≥ 5/6; AUC in [0.47, 0.54] | gain < 0.002 on 6/6 (all negative); AUC in range 5/6 (RTY 0.543, bootstrap 95 % CI [0.501, 0.593]) | **pass on the log-loss clause (6/6); AUC clause 5/6**. The clause has no "≥ 5/6" of its own, so read per series it **fails** on RTY (R10) |
| P21 | QR gain ≥ 5 % at τ = 0.1 and 0.9 on ≥ 5/6; < 1 % at τ = 0.5 | tails 2/6 (τ = 0.9 alone: 6/6; τ = 0.1 alone: 2/6); median 6/6 | **fail** (tails), pass (median) |
| P22 | Classical SE more \|t\| > 2 than HAC on ≥ 5/6; max VIF of trend trio > 10 | 5/6; 6/6 | **pass** |

Deviations from PREREG: (1) T8's first run (06:29 UTC) was cut off by the session limit after the CME series; the rerun
(20:48 UTC) replaced a Python rolling-apply by an exact convolution for the 20-bar OLS slope (verified identical, max
difference 0.0) and added an exploratory, non-pre-registered sign-stability check (§5). (2) P20's AUC clause is scored
literally above: 5/6 in range. PREREG gives that clause no count of its own, so the "≥ 5/6" reading is the author's;
R10 reports both readings. No threshold was changed. (3) `PREREG.md` says deviations go in a `RESULTS.md`; none
exists, and the deviations are recorded here and in TIME_SERIES §12 instead (R10).

---

## 15. Open issues

1. **Fresh data.** Every gate (EC-V1 … V8) needs data after 2026-04-15; the current samples are one year (CME 1h) and three
   months (CME 5m). BTC 1h (9 years) is the only long sample.
2. **Asymmetric tails.** The lower-tail quantile gain is smaller than the upper-tail gain on 6/6; a regime-tercile or
   asymmetric scale model for the M20 cone should be tested (EC-V7), not assumed.
3. **Clark-West not run.** Stated in §11; unnecessary for T8's clear losses, but required in Phase 6 for any nested
   candidate that comes close to zero.
4. **Reality-check / SPA corrections** (White 2000; Hansen 2005): R10 verified the bibliographic records (§16) but
   none was run here; the Phase 6 library (E5) uses Holm and DSR/PBO instead.
5. **Phillips (1986)**: bibliographic record verified by R10 (§16); the full text was not read.
6. **NQ 5m long sample** (2022-2025, used by E2/E3/E15) was not used here; repeating T8 on it would test whether three
   years change any conclusion.
7. **Return betas drift.** Between the two halves of the year, the 1h return beta of NQ on ES moved 1.15 → 1.25 and of
   RTY on ES 1.18 → 1.31 (§10 G). M14 therefore needs a rolling or EWMA beta; which window minimises out-of-sample
   hedge error was not tested here.
8. **Cointegration power.** One year of 1h data gives Engle-Granger little power (first halves p 0.08-0.11). A
   multi-year test (or Johansen on the three indices) is needed before "not cointegrated" is stated as a finding rather
   than "not demonstrated".

---

## 16. Sources (K, consolidated)

Peer-reviewed [PR], all **search-verified** in this session (bibliographic record and abstract-level content through a
web search result; full text not read) unless marked otherwise:
- Breusch, T. S. & Pagan, A. R. (1979). A simple test for heteroscedasticity and random coefficient variation.
  *Econometrica* 47(5):1287-1294. doi 10.2307/1911963.
- Clark, T. E. & West, K. D. (2007). Approximately normal tests for equal predictive accuracy in nested models.
  *Journal of Econometrics* 138(1):291-311.
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*
  13(3):253-263. doi:10.1080/07350015.1995.10524599 (publisher record opened 2026-12-17).
- Durbin, J. & Watson, G. S. (1950). Testing for serial correlation in least squares regression I. *Biometrika*
  37:409-428. [search-verified only through secondary reference lists]
- Engle, R. F. & Granger, C. W. J. (1987). Co-integration and error correction: representation, estimation, and testing.
  *Econometrica* 55(2):251-276.
- Granger, C. W. J. & Newbold, P. (1974). Spurious regressions in econometrics. *Journal of Econometrics* 2(2):111-120.
  [search-verified in the TIME_SERIES session]
- Harvey, D., Leybourne, S. & Newbold, P. (1997). Testing the equality of prediction mean squared errors.
  *International Journal of Forecasting* 13:281-291.
- Hoerl, A. E. & Kennard, R. W. (1970). Ridge regression: biased estimation for nonorthogonal problems. *Technometrics*
  12(1):55-67. doi 10.2307/1267351.
- Huber, P. J. (1964). Robust estimation of a location parameter. *Annals of Mathematical Statistics* 35(1):73-101.
  doi 10.1214/aoms/1177703732.
- Koenker, R. & Bassett, G. (1978). Regression quantiles. *Econometrica* 46(1):33-50.
- Mincer, J. & Zarnowitz, V. (1969). The evaluation of economic forecasts. In J. Mincer (ed.), *Economic Forecasts and
  Expectations*, NBER, pp. 3-46.
- Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation
  consistent covariance matrix. *Econometrica* 55(3):703-708.
- Tibshirani, R. (1996). Regression shrinkage and selection via the lasso. *JRSS B* 58(1):267-288.
- Welch, I. & Goyal, A. (2008). A comprehensive look at the empirical performance of equity premium prediction.
  *Review of Financial Studies* 21(4):1455-1508. doi 10.1093/rfs/hhm014.
- White, H. (1980). A heteroskedasticity-consistent covariance matrix estimator and a direct test for
  heteroskedasticity. *Econometrica* 48(4):817-838.
- Zou, H. & Hastie, T. (2005). Regularization and variable selection via the elastic net. *JRSS B* 67(2):301-320.
- Campbell, J. Y. & Thompson, S. B. (2008). Predicting excess stock returns out of sample. *RFS* 21(4):1509-1531.
  [search-verified in the TIME_SERIES session]
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *J. Econometrics*
  160(1):246-256. [atlas-verified]
- Search-verified by R10 (2026-12-10; bibliographic record and abstract only, full text not read; previously listed
  here as unverified):
  - Phillips, P. C. B. (1986). Understanding spurious regressions in econometrics. *Journal of Econometrics*
    33(3):311-340. doi 10.1016/0304-4076(86)90001-1.
  - White, H. (2000). A reality check for data snooping. *Econometrica* 68(5):1097-1126. doi 10.1111/1468-0262.00152.
  - Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business & Economic Statistics*
    23(4):365-380. doi 10.1198/073500105000000063.

Educational / standard results [EDU]: Gauss-Markov theorem; GLS/WLS; VIF and condition numbers; logistic GLM and IRLS;
Bayesian interpretation of ridge/lasso; Breusch-Godfrey and Hansen-Hodrick SEs (unverified as specific citations).

Official documentation [DOC]: TradingView Pine Script v6 reference, local mirror
`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/jabez4jc_pinescriptv6`
(`reference/ta.md`: `ta.linreg` — formula intercept + slope·(length − 1 − offset), `length` series int, `offset` simple
int; `ta.ema` — `length` simple int, α = 2/(length + 1); `ta.correlation`; `reference/matrix.md`: `matrix.inv`,
`matrix.pinv`, `matrix.mult`; `writing_scripts/limitations.md`: 500 ms per-loop limit, 5,000-bar history buffer for most
series, 100,000-element collections) [opened]. statsmodels 0.15.0, arch 9.0.0, scikit-learn 1.9.1, scipy 1.18.1
[used].

APEX internal: atlas 11 (§3.10, 3.11, 3.14, 3.18, 3.20-3.22, 3.25-3.26), atlas 13; experiments E1, E3, E4, E5, E9, E15;
TIME_SERIES.md (this folder pair).

Code and outputs (all in `apex/validation/python/kb/K1_econometrics_ts/`): `t8_regression.py` → `out/t8_regression.txt`,
`t8_diag.csv`, `t8_oos.csv`, `t8_quant.csv`; `t0b_econ_checks.py` → `out/t0b_econ_checks.txt`; `t0c_rls_check.py` →
`out/t0c_rls_check.txt`; `t1_unitroot.py` → `out/t1_unitroot.txt` (T1b and Engle-Granger); `PREREG.md`.

---

## Red-team review (R10)

Independent red team, 2026-12-10. R10 did not write this document and checked it against the code and outputs in
`apex/validation/python/kb/K1_econometrics_ts/`, the APEX experiment reports and the local Pine v6 docs mirror. R10's
own scripts and outputs are in `K1_econometrics_ts/redteam_R10/`:
- `rerun.py` runs the author's scripts unchanged, writing to `out_rerun/`.
- `r10_checks.py`, modes c1-c6, writes to `out_r10/` (seed 20261210).

**Verdict: pass with fixes.** The tables and conclusions reproduce. The fixes are corrections of detail, stale
cross-references, two overclaims and source upgrades. No decision category changed.

### Changes made in this document
1. **§2 F (RLS):** "P₀ ≤ 10⁴·I restored exactness" was wrong. `t0c_rls_check.txt` shows a 5e-6 error without
   symmetrisation, so it now reads "accurate, not exact"; only symmetrisation gives 2e-16. "Pine floats are 64-bit" is
   now marked unverified: the local Pine v6 mirror does not state float precision.
2. **§2 G:** the CL ridge cell now shows its DM t of 2.1 (`t8_oos.csv`: 2.09); the reading notes it. The stale "E15 had
   no results yet" is replaced by E15's actual result: direction 0/12 against ZERO and TREND, and no ML deployment.
3. **§5 C:** corr(slope, ROC) ≈ 0.93 holds for equal windows. With T8's windows (a 20-bar slope over 19 returns against
   a 20-bar ROC) the iid value is 0.911 (R10 C1).
4. **§8 G:** "this AUC is within noise — not tested formally" is replaced by a test. The RTY 1h AUC of 0.543 has a
   moving-block bootstrap 95 % CI of [0.501, 0.593], with 2.4 % of draws ≤ 0.5. That is marginal, and it would not
   survive Holm over six series. The stale "E15 results section still empty" is replaced by E15's touch-model results:
   - LR15 beat HEUR1 on 8/12 by bootstrap and on 7/12 under robust tests;
   - no model beat HEUR2;
   - LR15 failed sign stability.
5. **§10 B, G, K:** Phillips (1986) is now search-verified. In §10 G, "a spread that looked tight … stopped
   mean-reverting" was removed: neither half rejects at 5 % (p 0.08-0.11 at best), so no half can be called
   mean-reverting.
6. **§11 H, §15 items 4-5, §16:** Phillips (1986), White (2000) and Hansen (2005) moved from "unverified" to
   search-verified, with full records: volume, issue, pages and DOI.
7. **§14 P20:** the AUC clause has no "≥ 5/6" of its own. The verdict now gives both readings: log-loss clause 6/6; AUC
   clause 5/6, which fails if read per series. A third deviation was added: `PREREG.md` promises a `RESULTS.md` that does
   not exist.

### What R10 reproduced
- **PREREG hash:** `sha256(PREREG.md)` = d298efd3…1e8e, the same as `out/prereg.sha256`.
- **T8:** re-run end to end with the author's code.
  - `t8_regression.txt` is identical apart from progress lines.
  - `t8_quant.csv` is byte-identical.
  - `t8_oos.csv` and `t8_diag.csv` differ by ≤ 1.5e-14 at most, which is floating-point noise.
  - Every T8 number in §0, §2, §3, §5, §7, §8 and §9 matches.
- **T0b and T0c:** re-run byte-identical (OLS, ridge, lasso, VIF, DW, BP, NW, QR, spurious |t|/√T, RLS).
- **Lookahead:**
  - **Prefix test (C5):** T8 features computed on the full history and on prefixes ending at 5 cut points agree exactly
    (max difference 0.0 over 14 features), so no feature uses future bars.
  - **Code reading:** the scaler is fit on train only; the purge drops 12 rows; TimeSeriesSplit uses gap 12; the target
    uses close[t+12] by construction.
- **Re-derived independently (C1):** the OLS-slope identity, exact to 1e-10; the HLN factors (0.9998, 0.9962, 0.9410);
  the VIF value 1/(1 − ρ²).
- **Cross-references opened and confirmed:**
  - E1: 0 of 99 tests pass.
  - E3: b2 ≈ −0.17 to −0.26.
  - E4: 48/48 recalibration losses.
  - E5: design effects 4-28.
  - E9: participation ratio 2.51-2.75.
  - E15: the figures quoted above.
  - atlas 11 §3.10: corr 0.934.
- **Pine claims checked in the mirror:**
  - `ta.linreg`: formula; `length` series int.
  - `ta.ema` and `ta.rma`: simple int.
  - `ta.correlation`: series int.
  - `matrix.inv`, `matrix.pinv` and `matrix.mult` exist.
  - Limits: 500 ms per loop and 100,000-element collections.
- **T1 (spurious regression and Engle-Granger):** re-run end to end with the author's code.
  - `t1_unitroot.txt` is byte-identical: T1b 92.6 % / 75.8 % / 5.0 %, and every Engle-Granger and beta line.
  - `t1_unitroot.csv` differs by at most 1.5e-9, which is floating-point noise.
  - Every number in §10 G matches.

### Residual concerns (not fixed here)
- **Short samples:** one year of CME 1h; every gate (EC-V1 … V8) still needs data after 2026-04-15.
- **The RTY AUC** is marginally above 0.5 and miscalibrated. It is harmless under the EXCLUDE decision, but EC-V6 should
  test it on fresh data instead of calling it noise.
- **No `RESULTS.md`** despite PREREG's instruction. The deviations live in §14 and TIME_SERIES §12–13, which is
  acceptable but not what was pre-registered.
- **Source verification is abstract-level only:**
  - R10 read no full texts.
  - The Durbin-Watson record is verified only through secondary lists.
  - Breusch-Godfrey and Hansen-Hodrick remain unverified as specific citations.
- **Pine snippets were not compiled.** This document has none beyond `ta.linreg` and the logistic evaluation.
