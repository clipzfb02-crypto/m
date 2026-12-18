# K1 econometrics / time series: pre-registration

Written 2026-11-28 06:17 UTC by R5 (key K1_econometrics_ts), before any test result in this folder was computed.
Only file listings and header lines of the data files had been looked at. Earlier results by other agents that I had read
(MARKET_KNOWLEDGE_BASE 09/11, E1) are cited as priors. Any later deviation is listed in RESULTS.md under "Deviations".
The SHA-256 of this file is stored in `out/prereg.sha256` immediately after writing.

## 0. Data (fixed)
- **1h:** NQ, ES, YM, RTY (2025-03-21 to 2026-04-15), CL (2025-06-01 to 2026-04-15); BTC 1h (2016-01-01 to 2025-01-07).
  GC 1h is EXCLUDED (interleaved contract months; E1 verified 747 jumps > 1.5%, 289 jump-and-back).
- **5m:** NQ, ES, YM, RTY, CL, GC, resampled from the 1-minute files (2026-01-20 to 2026-04-15) into UTC 5-minute
  left-labelled bins; empty bins skipped. Intrabar realised variance RV_5m = sum of squared 1-minute log returns ending in the bin.
- **Daily:** CME trading day 18:00 to 17:00 New York (from 1h bars); BTC UTC day (from 1h bars).
- Returns r_t = ln(C_t / C_{t-1}) between consecutive bars as the chart sees them (session gaps included, flagged).
- Timestamps are UTC (verified by E1). New York time is derived with tz conversion (DST-aware).

## 1. Splits and causality (fixed)
- Every forecast at bar t uses data <= t. Parameters are fitted on a chronological training block only.
- Out-of-sample (OOS) = second chronological half unless stated. Refits use an expanding window.
- Overlapping H-bar targets use Newey-West (Bartlett) HAC with lag H (minimum 1) for Diebold-Mariano (DM) tests.

## 2. Tests and predictions

### T1 Unit roots (ADF, KPSS, PP)
- Series: log price, log return, |return| on 1h (6) and 5m (6); log daily RV on daily (6 incl. BTC).
- ADF (autolag AIC; 'ct' for log price, 'c' otherwise), KPSS ('c' and 'ct' for log price; 'c' otherwise; auto lags),
  Phillips-Perron (arch; same trends). 5% level. Full sample and each chronological half.
- **P1:** log price: ADF fails to reject AND KPSS rejects (I(1) pattern) in >= 10 of 12 intraday series.
- **P2:** returns: ADF and PP reject in 12/12; KPSS does not reject in >= 9 of 12 (KPSS may reject because of
  volatility non-stationarity; that would be reported, not hidden).
- **P3:** log daily RV: ADF rejects in >= 4 of 6.
- T1b (synthetic): OLS of one independent Gaussian random walk on another (n = 1000, 2000 sims):
  share of |t| > 1.96 is > 50% in levels and about 5% in differences (Granger-Newbold spurious regression).
  Real-data cointegration (Engle-Granger) on log NQ~ES, ES~YM, ES~RTY 1h: EXPLORATORY, no prediction.

### T2 ACF, PACF, Ljung-Box, AR forecasting
- r and |r| on 1h (6) and 5m (6). rho_k for k = 1..20 plus daily lags (1h: 23, 24; 5m: 276, 288).
  Robust SE_k = sqrt(sum x_t^2 x_{t-k}^2) / sum x_t^2 (demeaned x). Ljung-Box Q(10), Q(20) and robust portmanteau
  Q*(m) = sum_k (rho_k / SE_k)^2 ~ chi2(m).
- **P4:** |rho_1(r)| < 0.05 in >= 11 of 12 series.
- **P5:** rho_k(|r|) > 0 and robustly significant (t > 2) for every k = 1..10 in >= 11 of 12 series.
- **P6:** standard Ljung-Box Q(20) on r rejects in at least as many series as the robust Q*(20).
- **P6b:** on 5m, dividing |r| by a time-of-day profile estimated on the first half reduces the daily-lag (288) ACF of |r|
  in the second half in >= 5 of 6 series.
- AR(p) (p by AIC, max 10) and ARMA(1,1) on returns, expanding refit (1h every 500 bars, 5m every 1000, BTC every 5000),
  1-step forecasts over the OOS half. OOS R^2 = 1 - sum(r - f)^2 / sum r^2 (zero benchmark).
- **P7:** OOS R^2 <= 0.5% in 12/12 1h+5m series for AR(p) and ARMA(1,1); <= 0 in most.

### T3 GARCH family and the volatility-forecast horse race
- In-sample full-sample fits (Student-t innovations, constant mean, returns scaled to unit training SD):
  GARCH(1,1), GJR-GARCH(1,1,1), EGARCH(1,1,1) on NQ, ES, CL, BTC 1h (primary) and YM, RTY 1h (secondary);
  5m NQ, ES, CL raw and deseasonalised (training-half 30-min NY time-of-day profile).
  Report omega, alpha, beta, gamma, nu, persistence (GARCH alpha+beta; GJR alpha+beta+gamma/2; EGARCH beta),
  half-life ln 0.5 / ln(persistence), AIC/BIC, Ljung-Box(10) on squared standardised residuals.
- **P8:** 1h GARCH(1,1) persistence alpha+beta in [0.90, 0.999] for NQ, ES, CL, BTC.
- **P9:** GJR gamma > 0 with |t| > 2 for NQ and ES 1h (leverage). CL, BTC: exploratory.
- **P10 (exploratory):** raw and deseasonalised 5m GARCH persistence differ; direction not predicted.
- OOS horse race. Origins = every bar of the second half. Expanding refits: CME 1h every 250 bars, BTC 1h every 2000,
  5m every 1000. Horizons: 1h H in {1, 6, 30}; 5m H in {1, 12, 30} (H = 30 is the baseline engine's PoT horizon).
  Target RV_H = sum_{k=1..H} r_{t+k}^2 (1h); for 5m, sum of the 1-minute RV of the next H bins (primary) and squared
  5m returns (secondary).
  Forecasts of cumulative variance over (t, t+H]:
  F1 GARCH(1,1)-t term structure; F2 GJR-t term structure; F3 EGARCH-t (H = 1 only);
  F4 EWMA lambda = 0.94 per bar, flat (H * sigma^2); F5 EWMA with lambda fitted on training (grid, 1-step QLIKE);
  F6 rolling 50-bar SD of returns, flat (the baseline engine's potSig family);
  F7 Wilder ATR14 / close, scaled; F8 expanding historical variance (no clustering);
  F9 EWMA x time-of-day clock (CME 1h and 5m only; NY-hour buckets for 1h, 30-min for 5m; training profile);
  F10 GARCH(1,1)-t on deseasonalised returns x clock (5m only).
  F4-F9 are multiplied by a training-block QLIKE-optimal scale c^2 = mean(RV/F) (closed form); raw versions also reported.
  Loss QLIKE L = ln F + RV/F (Patton 2011 robust family; differences are scale invariant); secondary MSE and
  Mincer-Zarnowitz R^2. DM tests (HAC lag H) of each forecast against F4 and against F6.
- **P11:** on 1h at H = 1, GARCH(1,1) and fitted EWMA are close: |mean L_GARCH - mean L_EWMAfit| < 0.02 in >= 3 of 4
  primary series; both have lower mean QLIKE than F6 (rolling 50), F7 (ATR14) and F8.
- **P12:** on 5m, F9 (clock) or F10 beats every non-clock forecast at H = 12 and H = 30 in >= 5 of 6 series.
- **P12b:** at H = 30 on 1h, a mean-reverting forecast (GARCH term structure) beats flat EWMA (F5) in >= 3 of 4 series.

### T4 Kalman local linear trend vs rolling regression slope
- A (synthetic): local linear trend y = mu + eps, mu_t = mu_{t-1} + nu_{t-1} + eta, nu_t = nu_{t-1} + zeta, three
  signal-to-noise settings plus a pure random walk; causal slope estimators: Kalman (true params), Kalman (MLE params on a
  separate training path), Holt with steady-state gains, rolling OLS slope L in {10, 20, 50, 100}. Metric RMSE vs true nu_t.
- **P13:** Kalman (true) has the lowest RMSE in every setting; MLE Kalman within 10% of it; best rolling OLS >= 10% worse.
  Steady-state Holt matches the Kalman filter to < 1% RMSE after burn-in.
- B (real, OOS): y = 100 * log close. LLT and local level fitted by MLE on the first half; filtered (causal) states on the
  second half with fixed params. Rolling OLS (L in {20, 50, 100}); baseline-engine drift 0.5 * mean(dy, 50) (potMu);
  random walk / zero drift.
  (a) 1-step forecast of y_{t+1}; (b) H-step change y_{t+H} - y_t, H in {12, 60}; (c) slope persistence: correlation of the
  slope estimate at t with the realised OLS slope over (t, t+H]. Metric MSE ratio to RW/zero, DM with HAC lag H.
- **P14:** no trend estimator beats RW/zero by >= 1% MSE in >= 2/3 of the 12 series at any H; rolling OLS is worse than
  the Kalman LLT; the baseline potMu drift has MSE ratio > 1 at H = 60 in >= 8 of 12.

### T5 Structural breaks in volatility
- Log daily RV for NQ, ES, YM, RTY, CL (CME days) and BTC (UTC days).
  (i) Inclan-Tiao ICSS (CUSUM of squares) on 1h returns, with and without the Sanso-Arago-Carrion kappa-2 correction;
  (ii) Bai-Perron-style global least-squares segmentation of mean log RV (dynamic programming, min segment 20 days, number
  of breaks by BIC); (iii) Chow test at the pre-specified sample midpoint with HAC SE; (iv) null calibration: the same
  procedures on 500 simulated AR(1) log-RV paths with the fitted persistence and no breaks.
- **P16:** (a) BIC segmentation finds >= 1 break in every series; (b) on the no-break AR(1) null, the same procedure
  "finds" >= 1 break in > 20% of paths, so detected breaks are not proof of regime change; (c) the kappa-2 ICSS finds
  fewer change points than the uncorrected ICSS in every series.

### T6 Markov switching (2-state switching mean and variance)
- BTC daily returns, NQ 1h, ES 1h. Fit on the first half; filtered probabilities over the second half with fixed params.
- **P17:** corr(filtered P(high-vol state), EWMA-variance percentile) >= 0.6 in 3/3; the MS 1-step variance forecast
  (sum_s P(s_{t+1}|t) sigma_s^2) does not beat fitted EWMA on QLIKE in >= 2 of 3.

### T7 Seasonality (hour-of-day, day-of-week)
- 1h CME (5) and BTC 1h. Regressions of r and |r| on hour dummies (NY hour; UTC for BTC) and weekday dummies; HAC Wald.
- **P18:** |r| hour profile: Wald p < 0.001 and first-half/second-half profile correlation > 0.8 in 6/6.
  r mean hour profile: half-to-half correlation < 0.3 in >= 4 of 6.

### T8 Regression suite with diagnostics
- 1h NQ, ES, YM, RTY, CL, BTC. Target y = forward 12-bar log return divided by the EWMA sigma at t (vol-scaled).
  Features at t: past 1, 6, 24-bar returns (vol-scaled); OLS slope 20, ROC 20 and EMA20 slope (all in sigma units,
  intentionally collinear); efficiency ratio 20; distance to 20-bar high and low (ATR units); log(ATR14/ATR100);
  log EWMA sigma; hour sin/cos.
  Train = first 60%, purge 12 bars, test = last 40%.
- In-sample OLS diagnostics: R^2, adj R^2, Breusch-Pagan, White, VIF, Durbin-Watson, Ljung-Box(12) on residuals;
  count of |t| > 2 under classical vs HAC (lag 12) SE.
- OOS: OLS, raw-target OLS vs vol-scaled (WLS-equivalent), Huber, ridge, lasso, elastic net (TimeSeriesSplit CV on train),
  zero. OOS R^2 vs zero. Logistic P(y > 0): OOS log-loss vs training base rate; AUC.
  Quantile regression (tau 0.1, 0.5, 0.9) of the raw forward 12-bar return on log EWMA sigma, log ATR ratio, |r_1|,
  hour sin/cos: OOS pinball loss vs unconditional training quantiles.
- **P19:** OOS R^2 <= 0.5% for every mean model in >= 5 of 6 series.
- **P20:** logistic OOS log-loss improvement over base rate < 0.002 nats in >= 5 of 6; AUC in [0.47, 0.54].
- **P21:** quantile regression lowers OOS pinball loss by >= 5% at tau = 0.1 and 0.9 in >= 5 of 6; by < 1% at tau = 0.5.
- **P22:** classical SE produce more |t| > 2 coefficients than HAC SE in >= 5 of 6; max VIF among the trend trio > 10.

## 3. Multiple testing
Results are reported as effect sizes with CIs. Where a family of DM tests is summarised, Holm correction is applied within
the family (per table). No prediction is changed after results.
