# 17 · Time-Series Analysis

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 17. Role: R5 econometrician / time-series analyst. Key: `K1_econometrics_ts`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md`, Part V §8.7 and Part VII (§13 regimes, §13.2 transitions, §14 sessions).
Companion document: `16_ECONOMETRICS/ECONOMETRICS.md` (regression, diagnostics, HAC, regularisation, forecast-evaluation tests).
Written 2026-11-28; completed 2026-11-30 (resumed attempt: the unit-root, ACF, in-sample GARCH and simulation blocks were
re-run to completion, every number already in the draft was re-checked against the saved outputs, and two labelled post-hoc
checks, T3d and T3e, were added). Every number marked **[K1-Tn]** was computed by the code in
`apex/validation/python/kb/K1_econometrics_ts/` (outputs in its `out/` folder). The predictions were pre-registered in
`PREREG.md` (SHA-256 `d298efd3…1e8e`, written 06:17 UTC before any result). Numbers marked **[atlas]** come from
`apex/MARKET_KNOWLEDGE_BASE/09_volatility.md` or `11_statistical_mathematics.md`; **[E1]** from
`apex/research/experiments/E1_forecast_paths.md`; **[study:x]** from the DOL research study reports `x.final.md`.

---

## 0. Executive summary

**What was tested on real data in this session** (NQ, ES, YM, RTY, CL 1-hour 2025-03 → 2026-04; BTC 1-hour 2016 → 2025;
NQ, ES, YM, RTY, CL, GC 5-minute 2026-01 → 2026-04 built from 1-minute bars; GC 1-hour excluded as corrupted):

| # | Question | Answer from the data | Evidence |
|---|---|---|---|
| 1 | Are prices stationary? | No. Log price shows the unit-root pattern (ADF does not reject, KPSS rejects) on 12/12 intraday series; log returns are stationary by ADF, PP and KPSS on 12/12. \|r\| and log daily RV revert (ADF rejects 12/12 and 6/6), yet KPSS still rejects \|r\| on 11/12, the both-reject signature of long memory or level shifts. On 5 of 24 half-samples ADF "rejects" a unit root in log price (p 0.014-0.034): on a few thousand bars a trending or V-shaped path fools the test. | [K1-T1] |
| 2 | Do returns have linear memory a chart could exploit? | No. Lag-1 ACF of returns is within ±0.042 on all 12 intraday series; once the standard error is made robust to volatility clustering, 0-1 of the first 20 lags is significant per CME series and 3 on BTC 1h (ρ₁ = −0.036, robust Q*(20) p = 0.006); AR(p)/ARMA(1,1) out-of-sample R² is negative (−1.5 % to −0.01 %) on every series, significantly worse than zero on 6 of 12 for AR(p). | [K1-T2] |
| 3 | Does volatility cluster? | Yes, strongly. ACF of \|r\| at lag 1 is 0.20-0.31 (1h) and 0.25-0.35 (5m), robustly significant at every lag 1-10 on 12/12 series, still 0.12-0.22 at lag 20. | [K1-T2] |
| 4 | Does the standard Ljung-Box test tell the truth on returns? | No. Under volatility clustering it over-rejects: on 1h CME, Ljung-Box Q(20) "finds" autocorrelation in 5/5 series, the robust portmanteau in 0/5. Simulated GARCH with zero linear autocorrelation: Ljung-Box(20) rejects on 90.7 % of paths at nominal 5 %, the robust Q* on 4.3 %. | [K1-T2, T0] |
| 5 | What does GARCH(1,1) look like on intraday futures? | It sits on the integrated boundary (α + β = 1.000) on all six raw 1h sets (CME α = 0.33-0.53, β = 0.47-0.67; BTC α = 0.08, β = 0.92; Student-t ν ≈ 2.8-3.3) and on all six raw 5m sets. The intraday clock explains the *large α*: dividing it out cuts 1h CME α 4.6-7.4× (to 0.04-0.10) but leaves α + β ≥ 0.996. Whether an ignored clock lowers or raises fitted persistence depends on the clock: a mild 4× spike lowered it in simulation (0.95 → 0.77), but with the real NQ 1h clock shape (max/min 53) a true persistence of 0.99 was fitted at ≥ 0.999 on 65 % of paths, and a 30× spike put every path on the boundary at 0.95 and 0.99 (R10 re-simulation). BTC fitted one year at a time is still at 0.999-1.000. A long-memory FIGARCH fits better on 6/6 deseasonalised 1h series (d = 0.31-0.54; ΔAIC only −7.5/−6.5 on NQ/ES); long memory is one *candidate* reason for the residual unit persistence, beside level shifts and imperfectly removed periodicity (post-hoc T3d/T3e, L4 interpretation). | [K1-T3, T3d, T3e, T0; R10 C3] |
| 6 | Which volatility forecast wins out of sample? | Forms that divide out the intraday clock. At H = 1 the best clock model beats the best non-clock model by ΔQLIKE −0.12 to −0.31 on all five CME 1h series (DM t vs rolling-50 −5.7 to −10.9 on the four index futures) and on 5/6 CME 5m series; the gain fades by 1h H = 30. Without a clock, calibrated ATR14 is the best single forecast; raw-return GARCH(1,1) is not (integrated fits; the worst forecast at 1h H = 30). Post-hoc (T3c): the atlas-09 fast/slow GK+gap × clock unit beats calibrated ATR14 in 34/36 OOS cells (19 with DM t < −2, 17 after a one-sided Holm correction over the 36 cells; none significantly worse) and is best of seven forms in 24/36; ATR14·ATR100 wins 4 cells (5m YM/RTY, H = 12-30). | [K1-T3, T3b, T3c] |
| 7 | Does the baseline engine's volatility unit (rolling 50-bar SD of price changes) hold up? | Poorly: below the median of the 8-10 tested forecasts at H = 1 on all six 1h sets, never the best anywhere, mid-pack at H = 6-30. Replace it (§5 J). | [K1-T3] |
| 8 | Does a Kalman local-linear-trend slope estimate trend better than a rolling regression slope? | As an estimator, yes: on synthetic local-linear-trend data the Kalman filter (= steady-state Holt) is the best causal slope estimator; the best rolling-OLS window is 12-17 % worse. As a forecaster, neither works: on real data MLE puts the slope-innovation variance at zero on 12/12 series, no trend estimator beats the random walk at H = 1, 12 or 60 (0/12), rolling-OLS slopes are 15-372 % worse (median, by window and horizon), and the baseline drift potMu is worse than zero at H = 60 on 12/12. | [K1-T4] |
| 9 | Are there structural breaks in volatility? | Not demonstrably. BIC segmentation finds 2-8 breaks per series, but a no-break AR(1) with the same persistence produces at least as many in 12-94 % of paths; uncorrected ICSS and OLS-CUSUM reject on 100 % and 49-83 % of no-break paths. Only CL's mid-sample volatility rise survives a HAC Chow test (t 2.09). The detected 'breaks' measure persistence. | [K1-T5] |
| 10 | Do Markov-switching regimes add anything? | No. The two states are volatility states (variance ratio 17-39), the filtered label switches every 4-6 bars, and the MS variance forecast never beats a fitted EWMA (DM t −0.02 to +1.50). | [K1-T6] |
| 11 | Seasonality? | Hour-of-day volatility is huge and stable (Wald p ≈ 0, half-to-half profile correlation 0.86-0.94 on CME, 0.71 on BTC). Hour-of-day *mean* returns are not significant and flip sign between halves on 5/6 series. | [K1-T7] |

**What APEX should do** (details in §11):
- INCLUDE-CORE in Pine: the fast/slow Garman-Klass+gap volatility level deseasonalised by an intraday clock (atlas-09
  form, tested in T3c) as the volatility unit and horizon variance, selected per chart against calibrated ATR14 and
  √(ATR14·ATR100) by a proper-score scorecard; returns, never price levels, for every statistical feature; zero drift.
- RESEARCH-ONLY (offline Python): unit-root tests, GARCH-family estimation, Kalman MLE, Bai-Perron and ICSS break
  detection, Markov switching, all used to audit and calibrate the Pine forms.
- EXCLUDE: AR/ARMA/ARIMA mean forecasts, Kalman/regression slopes as forecast drift, rolling Hurst/VR or
  Markov-switching labels as live regime switches, Ljung-Box p-values on raw returns as evidence of predictability.

---

## 1. Scope, notation and conventions

- Price P_t, log price p_t = ln P_t, log return r_t = p_t − p_{t−1} between consecutive chart bars (session gaps included).
- σ²_t: conditional variance of r_t given information to t−1. RV_H(t) = Σ_{k=1}^{H} r²_{t+k}: realised variance over the
  next H bars (proxy for integrated variance). For 5m bars, RV is also built from 1-minute returns (better proxy).
- "Causal" means computable at the close of bar t from bars ≤ t. Every Pine form below is causal.
- Evidence levels (spec §1.3): L1 observed (OHLCV, time), L2 derived measurement (returns, σ̂, ACF), L3 objectively
  defined event (a detected break date, a sign change), L4 model interpretation (a regime probability, a forecast),
  L5 discretionary hypothesis. Time-series models produce L2 and L4 objects. None of them reveals "intent".
- Source labels: **[PR]** peer-reviewed; **[DOC]** official documentation; **[EDU]** educational/textbook; **[PH]**
  practitioner hypothesis. Verification tags: **[opened]** I read the record/abstract/full text in this session;
  **[search-verified]** bibliographic record (title, authors, venue, DOI) confirmed through a search result in this
  session, abstract not fully read; **[study-verified]** / **[atlas-verified]** verified by an earlier report;
  **[unverified]** not checked.

Data used (see `kbdata.py`): CME files are UTC (E1 verified the missing 17:00 New York maintenance hour in both EST and
EDT). GC 1-hour interleaves two contract months (E1: 747 jumps > 1.5%, 289 jump-and-back) and is excluded. The 5m
series were resampled from 1-minute bars; the ratio Σr²_5m / ΣRV_1m is 0.97-1.00 for the equity indices, 1.13 for CL and
0.70 for GC (the GC 1-minute series has the known negative 1-minute autocorrelation artefact [atlas 11 §3.7]).

---

## 2. Stationarity, unit roots and differencing

### A. Concept
A process is (weakly) stationary if its mean, variance and autocovariances do not depend on time. A unit-root process
(random walk) p_t = μ + p_{t−1} + ε_t has Var(p_t | p_0) = tσ², which grows without bound: no fixed mean to revert to.
Differencing once (r_t = Δp_t = μ + ε_t) makes it stationary: p is "integrated of order 1", I(1).

### B. Foundation
Dickey & Fuller (1979) derived the non-standard distribution of the least-squares unit-root t-statistic [PR,
search-verified]. Phillips & Perron (1988) made it robust to serial correlation and heteroskedasticity non-parametrically
[PR, search-verified]. Kwiatkowski, Phillips, Schmidt & Shin (1992) reversed the null: stationarity is H0 [PR,
search-verified]. Granger & Newbold (1974) showed that regressing one I(1) series on another produces "significant"
nonsense [PR, search-verified].

### C. Mechanism
In an efficient, liquid market, predictable price changes are traded away, so price behaves approximately like a
martingale and changes are close to unpredictable. That is a statement about the conditional mean only: volatility is
strongly predictable (§5), and the variance of returns changes over time, so returns are stationary only in a weak,
heteroskedastic sense.

### D. Mathematics
- **ADF regression:** Δy_t = α + δt + γ y_{t−1} + Σ_{j=1}^{p} φ_j Δy_{t−j} + e_t. H0: γ = 0 (unit root), H1: γ < 0.
  The t-ratio of γ̂ follows the Dickey-Fuller distribution; asymptotic 5% critical values are about −2.86 with a
  constant and −3.41 with constant and trend (statsmodels uses MacKinnon's response surfaces). Lag order p by AIC.
- **Phillips-Perron:** run Δy_t = α + γ y_{t−1} + u_t and correct the t-ratio with a Newey-West long-run variance of û_t
  instead of adding lags.
- **KPSS:** y_t = ξt + r_t + ε_t, r_t = r_{t−1} + u_t; H0: σ²_u = 0. With residuals ê_t of y on (1, t) and partial sums
  S_t = Σ_{i≤t} ê_i, η = T^{−2} Σ S_t² / σ̂²_LR, with σ̂²_LR a Bartlett long-run variance. 5% critical values 0.463 (level)
  and 0.146 (trend).
- **Joint reading:** ADF reject + KPSS accept → stationary; ADF accept + KPSS reject → unit root; both reject → long
  memory, breaks, or heteroskedasticity; neither → low power.
- **Spurious regression** [K1-T1b]: OLS of one independent Gaussian random walk on another (n = 1,000, 2,000 sims)
  gives |t| > 1.96 in **92.6 %** of cases (median |t| 13.7, median R² 0.158, median Durbin-Watson 0.015);
  in first differences the rate is 5.0 % (the nominal 5 %). Newey-West HAC(12) SEs do not repair it
  (75.8 % rejection over 500 simulations) because the problem is non-stationarity, not mis-measured variance.
- **Size and power** [K1-T0 item 4; 300 simulations, 100 for ADF at n = 6,000]: ADF (constant, AIC lag choice, 5 %) has
  the right size on a random walk (5.0 % at n = 1,000 and at n = 6,000) but little power against slow mean reversion:
  against AR(1) φ = 0.999 (half-life 693 bars) it rejects in 5.7 % (n = 1,000) and 12 % (n = 6,000) of samples; against
  φ = 0.99 (half-life 69 bars) in 32 % (n = 1,000) and 100 % (n = 6,000). KPSS (level, 5 %) rejects 4.7 % / 6.7 % of iid
  samples and 6.5 % / 4.0 % of stationary GARCH(0.08, 0.90, t₅) samples, and 98 % / 99.5 % of random walks (n = 1,000 /
  6,000). Consequence: on a chart-length window (≤ 1,000 bars) a random walk and a process with a 700-bar half-life are
  indistinguishable, so "is this market mean-reverting?" cannot be answered by a unit-root test on the chart.

### E. Data
Close prices only (L1). Log transform first so the unit is a percentage, comparable across instruments and price levels.

### F. Implementation
- **Offline (Python):** `statsmodels.tsa.stattools.adfuller(x, regression='ct', autolag='AIC')`,
  `kpss(x, regression='c'|'ct', nlags='auto')`, `arch.unitroot.PhillipsPerron(x, trend=...)` (code: `t1_unitroot.py`).
- **Pine v6:** a rolling ADF needs a regression with lags per bar (feasible with `matrix.inv` on a 3-5 column design,
  but expensive and the result is useless as a live signal: the test has almost no power on chart-sized windows and the
  answer for price is always "unit root"). **Not implemented in Pine.** What Pine must implement is the *consequence*:
  every statistical feature is built from returns, ATR-normalised distances or other stationary transforms, never
  from raw price levels.

### G. Reliability — results [K1-T1]
Full samples; 5 % level; ADF with AIC lag choice; KPSS with automatic Bartlett bandwidth (statsmodels reports p only
inside [0.01, 0.10], shown as ≤ 0.01 / ≥ 0.10); PP from `arch`. "ct" = constant and trend, "c" = constant. Output
`out/t1_unitroot.txt`, `out/t1_unitroot.csv` (also both halves of every series), tables by `t1_tables.py`.

| Series | n | log price: ADF-ct p | KPSS-ct p | KPSS-c p | PP-ct p | returns: ADF p | PP p | KPSS p | \|r\|: ADF p | KPSS p |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ 1h | 6,270 | 0.67 | ≤ 0.01 | ≤ 0.01 | 0.54 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| ES 1h | 6,269 | 0.67 | ≤ 0.01 | ≤ 0.01 | 0.46 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| YM 1h | 6,269 | 0.30 | ≤ 0.01 | ≤ 0.01 | 0.17 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| RTY 1h | 6,269 | 0.24 | ≤ 0.01 | ≤ 0.01 | 0.13 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| CL 1h | 4,519 | 0.87 | ≤ 0.01 | ≤ 0.01 | 0.83 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| BTC 1h | 79,056 | 0.65 | ≤ 0.01 | ≤ 0.01 | 0.64 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| NQ 5m | 16,786 | 0.89 | ≤ 0.01 | ≤ 0.01 | 0.89 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | 0.093 |
| ES 5m | 16,785 | 0.87 | ≤ 0.01 | ≤ 0.01 | 0.87 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| YM 5m | 16,783 | 0.75 | ≤ 0.01 | ≤ 0.01 | 0.73 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| RTY 5m | 16,773 | 0.55 | ≤ 0.01 | ≤ 0.01 | 0.61 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| CL 5m | 16,612 | 0.47 | ≤ 0.01 | ≤ 0.01 | 0.44 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |
| GC 5m | 13,891 | 0.35 | ≤ 0.01 | ≤ 0.01 | 0.36 | < 0.001 | < 0.001 | ≥ 0.10 | < 0.001 | ≤ 0.01 |

Log daily realised variance (sum of squared 1h returns per CME day 18:00-17:00 New York, BTC UTC day; partial days dropped):

| Series | days | log daily RV: ADF stat | ADF p | KPSS p | PP p | ADF p half 1 / half 2 |
|---|---|---|---|---|---|---|
| NQ | 274 | -4.96 | < 0.001 | 0.090 | < 0.001 | 0.30 / < 0.001 |
| ES | 274 | -5.65 | < 0.001 | 0.072 | < 0.001 | 0.029 / < 0.001 |
| YM | 274 | -4.58 | < 0.001 | 0.086 | < 0.001 | 0.004 / < 0.001 |
| RTY | 274 | -4.02 | 0.001 | ≥ 0.10 | < 0.001 | < 0.001 / 0.002 |
| CL | 197 | -2.99 | 0.036 | ≤ 0.01 | < 0.001 | < 0.001 / 0.34 |
| BTC | 3,294 | -4.89 | < 0.001 | 0.019 | < 0.001 | < 0.001 / 0.002 |

Halves (24 intraday half-samples): log price ADF-ct no reject in 19/24, KPSS-ct reject in 23/24; returns ADF reject in 24/24, PP reject in 24/24, KPSS reject in 0/24.

Reading:
- **Prices are I(1); returns are I(0).** All 12 intraday log-price series fail to reject a unit root (ADF-ct p 0.24-0.89,
  PP-ct p 0.13-0.89) and reject stationarity (KPSS ≤ 0.01, level and trend). All 12 return series reject the unit root
  (ADF t −16 to −39) and never reject stationarity (KPSS ≥ 0.10, also on all 24 half-samples). P1, P2 pass.
- **Half-samples are not reliable:** ADF-ct rejects the unit root in 5 of 24 log-price half-samples (YM, RTY, CL 1h and
  ES, RTY 5m, all first halves, p 0.014-0.034), against about 1.2 expected under the null. Four of the five are
  simultaneously rejected by KPSS, so the two tests contradict each other there. Over 2,000-8,000 bars (the 1h first
  halves contain the April-2025 crash and recovery), a deterministic trend plus noise and a random walk are hard to tell
  apart (see the power check in D).
- **Volatility is mean-reverting but persistent.** |r| rejects the unit root everywhere (ADF p < 0.001) but KPSS also
  rejects stationarity on 11/12 full samples and 20/24 halves; log daily RV is ADF-stationary on 6/6 (P3 passes) while
  KPSS rejects on CL and BTC. "Both reject" is the textbook signature of long memory or level shifts, matching the
  FIGARCH and break results (§5 G2, §7). The ADF on log RV loses its rejection in one half for NQ (p 0.30) and CL
  (p 0.34): with 100-140 days, persistence near 0.6 is hard to separate from a unit root.

### H. Failure
- Low power near the unit circle: a slowly mean-reverting series is indistinguishable from a random walk on chart
  windows (see the power check above).
- Structural breaks in level or variance bias ADF toward non-rejection and KPSS toward rejection.
- Volatility clustering distorts KPSS (heteroskedastic but stationary returns) and inflates naive tests.
- Price "stationarity" over a short window is meaningless: a range-bound day is not evidence of a stationary process.

### I. Validation (pre-registered for Phase 6)
**TS-V1 (data contract):** every feature in the APEX feature registry (M15) must pass KPSS(level) at 1% *or* be
explicitly flagged as a level variable used only for geometry (e.g. a liquidity level price). Sample: 6 CME 1h + BTC 1h,
both halves. Pass: no registered statistical feature is a raw price level.

### J. APEX integration
- Rule "returns, not levels" → **INCLUDE-CORE** as a design constraint in M02 (Instrument Normalisation) and M15
  (Feature Registry). Correlations (M14), regressions (M8, M18) and z-scores use returns or normalised distances.
- ADF/KPSS/PP tests → **RESEARCH-ONLY** (offline data audit).
- Cointegration between instruments (e.g. NQ-ES spread) → **RESEARCH-ONLY**; see ECONOMETRICS §10 for results.

### K. Sources
Dickey & Fuller (1979) JASA 74(366a):427-431, doi 10.1080/01621459.1979.10482531 [PR, search-verified]; Phillips &
Perron (1988) Biometrika 75(2):335-346, doi 10.1093/biomet/75.2.335 [PR, search-verified]; Kwiatkowski et al. (1992)
J. Econometrics 54:159-178, doi 10.1016/0304-4076(92)90104-Y [PR, search-verified]; Granger & Newbold (1974) J.
Econometrics 2(2):111-120, doi 10.1016/0304-4076(74)90034-7 [PR, search-verified]; statsmodels and arch documentation
(function signatures used in code) [DOC, used].

---

## 3. Autocorrelation, partial autocorrelation and portmanteau tests

### A. Concept
The autocorrelation function ρ_k = Corr(x_t, x_{t−k}) measures linear memory. The partial autocorrelation φ_kk is the
correlation at lag k after removing lags 1..k−1 (the last coefficient of an AR(k) fit). A portmanteau test asks whether
the first m autocorrelations are jointly zero.

### B. Foundation
Box-Pierce/Ljung-Box (Ljung & Box 1978, Biometrika 65:297-303) [PR, search-verified]. Robust versions for uncorrelated
but dependent (e.g. GARCH) series: Lobato, Nankervis & Savin (2001), Int. Econ. Review 42(1):187-205 [PR,
search-verified, abstract via search]. Stylised facts "no linear autocorrelation of returns, slowly decaying
autocorrelation of absolute returns": Cont (2001), Quantitative Finance 1(2):223-236 [PR, search-verified].

### C. Mechanism
- Returns: competition removes linear predictability at liquid horizons. Residual negative lag-1 autocorrelation at
  the shortest horizons comes from bid-ask bounce and temporary price impact [atlas 11 §3.7, study:quant_regime].
- Absolute returns: information arrives in bursts and participants scale activity to recent volatility, so large moves
  cluster (the GARCH mechanism, §5).

### D. Mathematics
- ρ̂_k = Σ_{t>k}(x_t − x̄)(x_{t−k} − x̄) / Σ_t (x_t − x̄)². Under iid, √T ρ̂_k → N(0, 1), so SE ≈ 1/√T.
- **Robust SE** for an uncorrelated but heteroskedastic series (demeaned x): SE_k = √(Σ x_t² x_{t−k}²) / Σ x_t².
  Under GARCH this is larger than 1/√T because E[x_t² x_{t−k}²] > E[x_t²]E[x_{t−k}²].
- **PACF** by Durbin-Levinson: φ_kk = (ρ_k − Σ_{j=1}^{k−1} φ_{k−1,j} ρ_{k−j}) / (1 − Σ_{j=1}^{k−1} φ_{k−1,j} ρ_j).
- **Ljung-Box:** Q(m) = T(T + 2) Σ_{k=1}^{m} ρ̂_k² / (T − k) ~ χ²_m under iid.
- **Robust portmanteau used here:** Q*(m) = Σ_{k=1}^{m} (ρ̂_k / SE_k)² ~ χ²_m. It uses only the diagonal of the robust
  covariance (Lobato et al. use a fuller version); it is a simplified variant, labelled as such.
- **Overlapping targets:** the sum of H iid returns observed every bar has lag-1 autocorrelation (H − 1)/H and Durbin-
  Watson ≈ 2/H [K1-T0 item 7, 12-bar sums of iid returns: lag-1 autocorrelation 0.917 vs theory 11/12 = 0.917; DW 0.166 vs 2/12 = 0.167]. Any test on overlapping H-bar outcomes must use HAC SEs with lag ≥ H − 1.
- **Online (Pine) EWMA autocorrelation:** c_k ← c_k + α(x_t x_{t−k} − c_k), v ← v + α(x_t² − v), ρ̂_k = c_k / v [atlas 11 §3.7].

### E. Data
Close (returns), optionally high/low for range-based volatility proxies.

### F. Implementation
Offline: `t2_acf.py` (robust SE, LB, Q*, PACF, deseasonalised ACF, AR/ARMA). Pine: `ta.correlation(x, x[k], L)` gives a
rolling Pearson ACF [DOC: reference/ta.md, opened]; the EWMA form above is O(1) with `var float`.

### G. Reliability — results [K1-T2]
Returns (r):

Full sample of each series. "ρ₁/robust SE" is the robust t-ratio; PACF₂ is the lag-2 partial autocorrelation.

| Series | n | ρ₁ | robust SE | iid SE | ρ₁/robust SE | PACF₂ | LB Q(20) p | robust Q*(20) p | lags 1-20 sig. (iid / robust) |
|---|---|---|---|---|---|---|---|---|---|
| NQ 1h | 6,270 | +0.0104 | 0.0276 | 0.0126 | +0.38 | +0.0254 | 7.5e-07 | 0.808 | 6 / 1 |
| ES 1h | 6,269 | -0.0020 | 0.0323 | 0.0126 | -0.06 | +0.0249 | 1.7e-07 | 0.920 | 7 / 0 |
| YM 1h | 6,269 | -0.0269 | 0.0307 | 0.0126 | -0.88 | +0.0035 | 0.0034 | 0.982 | 4 / 0 |
| RTY 1h | 6,269 | -0.0417 | 0.0281 | 0.0126 | -1.48 | -0.0001 | 0.018 | 0.976 | 4 / 0 |
| CL 1h | 4,519 | -0.0071 | 0.0259 | 0.0149 | -0.28 | -0.0114 | 7.3e-14 | 0.272 | 9 / 1 |
| BTC 1h | 79,056 | -0.0363 | 0.0105 | 0.0036 | -3.47 | -0.0319 | 4.3e-43 | 0.006 | 10 / 3 |
| NQ 5m | 16,786 | -0.0060 | 0.0127 | 0.0077 | -0.47 | -0.0063 | 0.0059 | 0.849 | 4 / 0 |
| ES 5m | 16,785 | +0.0087 | 0.0160 | 0.0077 | +0.54 | -0.0320 | 1.2e-07 | 0.909 | 5 / 0 |
| YM 5m | 16,783 | +0.0221 | 0.0232 | 0.0077 | +0.95 | -0.0296 | 8.7e-09 | 0.658 | 6 / 0 |
| RTY 5m | 16,773 | +0.0146 | 0.0312 | 0.0077 | +0.47 | -0.0183 | 2.7e-05 | 0.870 | 5 / 0 |
| CL 5m | 16,612 | +0.0303 | 0.0477 | 0.0078 | +0.63 | -0.0259 | 4.7e-12 | 0.496 | 8 / 1 |
| GC 5m | 13,891 | -0.0340 | 0.0201 | 0.0085 | -1.70 | -0.0126 | 2.8e-05 | 0.689 | 5 / 0 |

Absolute returns (|r|):

| Series | ρ₁(\|r\|) | ρ₅ | ρ₁₀ | ρ₂₀ | ρ at one day (1h: 23, 24; 5m: 276, 288) | lags 1-10 positive with robust t > 2 | 2nd half ρ₂₈₈ raw → deseasonalised | 2nd half ρ₁₂ raw → deseasonalised |
|---|---|---|---|---|---|---|---|---|
| NQ 1h | 0.259 | 0.187 | 0.120 | 0.163 | 0.242, 0.233 | 10/10 | — | — |
| ES 1h | 0.274 | 0.202 | 0.141 | 0.193 | 0.253, 0.239 | 10/10 | — | — |
| YM 1h | 0.283 | 0.170 | 0.099 | 0.189 | 0.252, 0.226 | 10/10 | — | — |
| RTY 1h | 0.254 | 0.138 | 0.065 | 0.161 | 0.224, 0.207 | 10/10 | — | — |
| CL 1h | 0.204 | 0.184 | 0.161 | 0.197 | 0.188, 0.159 | 10/10 | — | — |
| BTC 1h | 0.313 | 0.252 | 0.241 | 0.216 | 0.211, 0.215 | 10/10 | — | — |
| NQ 5m | 0.249 | 0.201 | 0.167 | 0.116 | 0.150, 0.095 | 10/10 | 0.066 → 0.020 | 0.124 → 0.086 |
| ES 5m | 0.247 | 0.207 | 0.161 | 0.122 | 0.132, 0.093 | 10/10 | 0.068 → 0.027 | 0.132 → 0.104 |
| YM 5m | 0.290 | 0.212 | 0.168 | 0.125 | 0.154, 0.108 | 10/10 | 0.070 → 0.022 | 0.134 → 0.097 |
| RTY 5m | 0.326 | 0.219 | 0.172 | 0.132 | 0.148, 0.097 | 10/10 | 0.058 → 0.015 | 0.133 → 0.119 |
| CL 5m | 0.341 | 0.234 | 0.206 | 0.169 | 0.142, 0.109 | 10/10 | 0.042 → 0.044 | 0.147 → 0.175 |
| GC 5m | 0.347 | 0.273 | 0.232 | 0.198 | 0.147, 0.129 | 10/10 | 0.057 → 0.048 | 0.210 → 0.208 |

The two right-hand columns use a 30-minute New York time-of-day profile of |r| estimated on the first half and the ACF computed on the second half only (P6b).

Reading:
- **Returns have no exploitable linear memory.** ρ̂₁ lies between −0.042 (RTY 1h) and +0.030 (CL 5m) on the 12 series; with robust SEs only BTC 1h is significant (ρ̂₁ = −0.036, robust t −3.5; robust Q*(20) p = 0.006, 3 of 20 lags robustly significant). Even there ρ₁² ≈ 0.13 % of variance is the most a linear forecast could capture, and the AR/ARMA forecasts below do not capture it. With iid SEs, 4-10 of the first 20 lags look significant on every series; with robust SEs 0-1 do on the 11 futures series.
- **Ljung-Box over-rejects.** Standard Q(20) rejects on 12/12 series (p ≤ 0.018 everywhere); the robust Q*(20) on 1/12 (BTC 1h, p = 0.006; all CME p ≥ 0.27).
  The difference is volatility clustering, not predictability. Simulation with zero linear autocorrelation
  (GARCH(1,1) α = 0.10, β = 0.88, t4 innovations, n = 6,000, 300 paths) confirms it: at nominal 5 %, Ljung-Box(20)
  rejects on **90.7 %** of paths and the robust Q*(20) on **4.3 %** [K1-T0 item 5].
- **Volatility clusters everywhere.** ρ(|r|) is positive and robustly significant at all lags 1-10 on
  12/12 series, and still 0.12-0.22 at lag 20 and 0.09-0.25 at a lag of one day.
- **Intraday seasonality dominates the long lags of |r| on 5m.** In the second half, the ACF of |r| at the one-day lag (288 five-minute bars) is 0.04-0.07 raw; dividing by the first-half time-of-day profile lowers it to 0.015-0.027 on the four equity indices (a 60-75 % reduction), to 0.048 on GC and not at all on CL (0.042 → 0.044). The one-hour lag (12 bars) falls less (e.g. NQ 0.124 → 0.086) and rises on CL (0.147 → 0.175): what remains after the clock is genuine clustering, which the clock does not remove and should not. P6b passes 5/6.

### H. Failure
- iid standard errors (1/√T) and Ljung-Box on raw returns declare noise "significant" under volatility clustering.
- A whole-sample ACF can come from one sub-period or a data defect (GC 1-minute January artefact, atlas 11 §3.7).
- Intraday ACF mixes sessions; long-lag |r| ACF on intraday data is mostly the deterministic daily cycle.

### I. Validation
**TS-V2:** the robust-SE lag-1 ACF of returns on any new instrument must be within ±0.05 before APEX assumes the
zero-drift random-walk null used by the PoT/race machinery; otherwise flag the instrument in M01 (Data Integrity).
Pass rule is the one already met by the 12 series here (P4 in PREREG).

### J. APEX integration
- ACF of returns as a directional feature → **EXCLUDE**.
- Rolling lag-1 ACF as a data-quality cue (large negative values flag interleaved contracts, bad prints) → **INCLUDE-OPTIONAL**
  in M01, consistent with atlas 11 §3.7.
- ACF of |r| → not a live feature; it is the justification for the volatility model (§5). **RESEARCH-ONLY** as a check.

### K. Sources
Ljung & Box (1978) [PR, search-verified]; Lobato, Nankervis & Savin (2001) [PR, search-verified]; Cont (2001) [PR,
search-verified]; Pine v6 reference `ta.correlation` [DOC, opened local mirror].

---

## 4. AR, MA, ARMA and ARIMA models for the conditional mean

### A. Concept
ARMA(p, q): φ(L) y_t = c + θ(L) ε_t with φ(L) = 1 − φ_1 L − … − φ_p L^p and θ(L) = 1 + θ_1 L + … + θ_q L^q. ARIMA(p, d, q)
applies ARMA to the d-th difference. On log prices, ARIMA(p, 1, q) is ARMA(p, q) on returns.

### B. Foundation
Box-Jenkins methodology (identification by ACF/PACF, estimation, diagnostic checking) [EDU, standard; unverified as a
specific edition]. Wold decomposition: any covariance-stationary series is a deterministic part plus an MA(∞) [EDU].

### C. Mechanism
Linear dependence in returns would arise from slow information diffusion, inventory effects or microstructure bounce.
The tests below show that at 5-minute to 1-hour horizons on these futures it is too small to forecast with.

### D. Mathematics
- Stationarity: roots of φ(z) = 0 outside the unit circle; invertibility: roots of θ(z) = 0 outside the unit circle.
- AR(1): ρ_k = φ^k (geometric decay), PACF cuts off after lag 1. MA(1): ρ_1 = θ/(1 + θ²), ρ_k = 0 for k > 1, PACF decays.
- h-step AR(1) forecast: E_t y_{t+h} = μ + φ^h (y_t − μ); forecast error variance σ² Σ_{j=0}^{h−1} φ^{2j} → σ²/(1 − φ²).
- Order selection: AIC = −2 ln L + 2k; BIC = −2 ln L + k ln T. BIC is consistent, AIC over-fits in large T.
- **Out-of-sample R²** (zero benchmark, appropriate for returns): R²_OOS = 1 − Σ(r_t − f_t)² / Σ r_t².
- **Link to exponential smoothing:** the local-level model (§6) has the ARIMA(0, 1, 1) reduced form
  Δy_t = u_t + θ u_{t−1} with ρ_1(Δy) = −1/(q + 2), q = σ²_η/σ²_ε; the simple-exponential-smoothing weight is α = 1 + θ.
  Check: q = 1 gives θ = (−3 + √5)/2 = −0.382 and α = 0.618, equal to the Kalman steady-state gain (§6).

### E. Data
Returns.

### F. Implementation
Offline: AR(p) with p by AIC (max 10) and ARMA(1, 1), refitted on an expanding window (1h every 500 bars, 5m every
1,000, BTC every 5,000), forecasts over the second half (`t2_acf.py`). Pine: an AR(p) with fixed coefficients is trivial
(`c + φ1*r[1] + …`); fitting it needs `matrix.inv` on a p × p normal-equation matrix (feasible for p ≤ 5 on confirmed
bars). Feasible but pointless given G.

### G. Reliability — results [K1-T2]
Expanding refits (1h every 500 bars, 5m every 1,000, BTC every 5,000); 1-step forecasts over the second half; OOS R² against the zero forecast; DM t > 0 means the model is *worse* than zero (HAC lag 1).

| Series | OOS origins | AR(p) OOS R² | ARMA(1,1) OOS R² | DM t AR vs zero | DM t ARMA vs zero | AIC-chosen p per refit |
|---|---|---|---|---|---|---|
| NQ 1h | 3,135 | -1.06 % | -0.09 % | +2.88 | +0.82 | 9,9,7,7,7,7,7 |
| ES 1h | 3,135 | -1.25 % | -0.16 % | +3.35 | +1.37 | 7,7,7,7,7,7,7 |
| YM 1h | 3,135 | -1.17 % | -0.59 % | +3.47 | +2.74 | 7,7,7,7,7,4,4 |
| RTY 1h | 3,135 | -1.47 % | -1.30 % | +3.76 | +3.53 | 1,1,1,6,6,1,1 |
| CL 1h | 2,260 | -1.19 % | -0.01 % | +1.96 | +0.10 | 0,0,1,4,10 |
| BTC 1h | 39,528 | -0.19 % | -0.05 % | +1.54 | +0.49 | 10,10,10,10,10,10,10,10 |
| NQ 5m | 8,393 | -0.05 % | -0.01 % | +1.10 | +0.70 | 0,0,0,0,0,5,5,5,5 |
| ES 5m | 8,393 | -0.16 % | -0.01 % | +0.98 | +0.16 | 0,5,5,2,10,10,6,6,6 |
| YM 5m | 8,392 | -0.39 % | -0.10 % | +1.16 | +0.32 | 2,7,7,7,10,10,6,6,6 |
| RTY 5m | 8,387 | -1.09 % | -0.25 % | +3.40 | +2.59 | 10,10,10,10,10,10,2,2,2 |
| CL 5m | 8,306 | -0.62 % | -0.37 % | +1.03 | +0.75 | 4,10,10,10,10,10,10,10,10 |
| GC 5m | 6,946 | -0.74 % | -0.22 % | +2.38 | +0.97 | 4,10,10,4,10,4,4 |

Every AR and ARMA forecast is worse than predicting zero (24/24 model × series cells have OOS R² ≤ 0), significantly so
(DM t > 2) for AR(p) on NQ, ES, YM, RTY 1h and RTY, GC 5m and for ARMA(1,1) on YM, RTY 1h and RTY 5m. AIC chose p = 7-9 on
NQ, ES and YM 1h and often the maximum p = 10 on BTC and the 5m series: in-sample criteria happily fit noise that does not
survive out of sample. ARMA(1,1) loses less than AR(p)
(two parameters instead of up to ten). This replicates the study's conclusion that
direction at chart horizons is close to a random walk [study:quant_regime] and E1's finding that every drift
extrapolation loses to the random walk [E1].

### H. Failure
- Treating in-sample significance (or AIC-chosen order) as predictive evidence.
- ARMA fitted on intraday returns spanning session gaps: the overnight return is a different object.
- Regime dependence: any small linear dependence (e.g. BTC 1h variance ratio < 1 [atlas 11 §3.8]) is not stable enough
  to trade after costs.

### I. Validation
**TS-V3:** before any mean-forecast component enters M18/M20, it must beat the zero forecast out of sample with a
Diebold-Mariano HAC test (one-sided p < 0.05 after Holm across candidates) in ≥ 2/3 of instruments and in both
chronological halves, with an MSE reduction ≥ 1%. AR/ARMA fail this today (G).

### J. APEX integration
AR/MA/ARMA/ARIMA mean forecasts → **EXCLUDE** from Pine (M18 Directional, M20 Forecast). The forecast path's central
line stays zero-drift (consistent with E1).

### K. Sources
statsmodels `AutoReg`, `ar_select_order`, `ARIMA` [DOC, used]; Campbell & Thompson (2008) RFS 21(4):1509 (out-of-sample
R² framework) [PR, search-verified]; E1 and study reports as cited.

---

## 5. Volatility models: EWMA, GARCH(1,1), GJR-GARCH, EGARCH

### A. Concept
Model the conditional variance σ²_t = Var(r_t | F_{t−1}) as a function of past shocks. The defining stylised fact is
clustering: large moves follow large moves.

### B. Foundation
ARCH: Engle (1982) [PR, atlas-verified]. GARCH: Bollerslev (1986) [PR, atlas-verified]. Asymmetric (threshold) GARCH:
Glosten, Jagannathan & Runkle (1993), J. Finance 48(5):1779-1801 [PR, opened abstract via search: negative shocks raise
conditional volatility, positive ones lower it]. EGARCH: Nelson (1991), Econometrica 59(2):347-370 [PR,
search-verified]. RiskMetrics EWMA (1996) [DOC, study-verified]. Forecast evaluation with noisy proxies: Andersen &
Bollerslev (1998), Int. Econ. Review 39(4):885-905 [PR, opened abstract/intro via search: squared returns are a noisy
proxy, so low R² against them does not mean a bad volatility model]; Patton (2011) robust loss functions (QLIKE) [PR,
atlas-verified]. "Does anything beat a GARCH(1,1)?" Hansen & Lunde (2005), J. Applied Econometrics 20(7):873-889 [PR,
opened abstract: 330 ARCH-type models; no evidence GARCH(1,1) is beaten on FX, but it is inferior to leverage models on
IBM returns]. Intraday periodicity distorts GARCH estimates: Andersen & Bollerslev (1997) J. Empirical Finance 4:115-158
[PR, study-verified].

### C. Mechanism
Information arrives in bursts; liquidity providers widen and thin out after shocks; risk-targeting participants scale
positions to recent volatility; all of this feeds back into realised volatility. In equity indices, falls raise
volatility more than rises (leverage / volatility-feedback; GJR, Nelson).

### D. Mathematics
- **GARCH(1,1):** r_t = μ + ε_t, ε_t = σ_t z_t, σ²_t = ω + α ε²_{t−1} + β σ²_{t−1}; ω > 0, α, β ≥ 0.
  - Covariance stationarity iff φ = α + β < 1; unconditional variance σ̄² = ω / (1 − φ).
  - ARMA(1, 1) form for ε²: ε²_t = ω + φ ε²_{t−1} + ν_t − β ν_{t−1}, ν_t = ε²_t − σ²_t (a martingale difference).
    So ACF(ε²) decays geometrically at rate φ after lag 1.
  - Term structure: E_t σ²_{t+k} = σ̄² + φ^{k−1}(σ²_{t+1} − σ̄²); cumulative H-step variance
    V_H = H σ̄² + (σ²_{t+1} − σ̄²)(1 − φ^H)/(1 − φ). Half-life of a shock ln 0.5 / ln φ.
  - Verified numerically against arch's analytic forecast on a simulated GARCH(1,1) (fitted φ = 0.982, half-life 39
    bars): max relative difference 4.7e-16 over 30 steps [K1-T0].
  - Kurtosis with Gaussian z: 3(1 − φ²)/(1 − φ² − 2α²), finite iff φ² + 2α² < 1 [EDU].
- **EWMA (RiskMetrics):** σ²_{t+1} = λσ²_t + (1 − λ) r²_t. It is IGARCH(1,1) with ω = 0, α = 1 − λ, β = λ: φ = 1, so the
  term structure is **flat** (E_t σ²_{t+k} = σ²_{t+1} for all k) and there is no long-run level to revert to.
  Conventions [K1-T0 checked]: λ = 0.94 ↔ α = 0.06 ↔ `ta.ema` length 2/(1 − λ) − 1 = 32.3 ↔ `ta.rma` length 16.7, half-life
  11.2 bars; Wilder ATR14 (`ta.rma`, α = 1/14) ↔ λ = 0.929, half-life 9.4 bars.
- **GJR-GARCH(1,1,1):** σ²_t = ω + (α + γ·1[ε_{t−1} < 0]) ε²_{t−1} + β σ²_{t−1}; persistence α + β + γ/2 for symmetric z.
- **EGARCH(1,1):** ln σ²_t = ω + α(|z_{t−1}| − E|z|) + γ z_{t−1} + β ln σ²_{t−1}; no positivity constraints; persistence
  β; leverage shows as γ < 0.
- **Estimation:** (quasi-)maximum likelihood, ln L = −½ Σ [ln σ²_t + ε²_t/σ²_t] (Gaussian) or the Student-t density.
- **Loss for evaluation:** QLIKE L(F, RV) = ln F + RV/F, minimised in expectation by F = E[RV]; robust to noise in an
  unbiased RV proxy (Patton 2011). Normalised form RV/F − ln(RV/F) − 1 ≥ 0 used for reporting ("QLn").
  The QLIKE-optimal constant scale for a forecast F is c² = mean(RV/F) (closed form: d/dc mean[ln(cF) + RV/(cF)] = 0 gives
  c = mean(RV/F); verified numerically, bounded minimiser 1.65021 = closed form 1.65021 [K1-T0]). Any fixed-unit estimator (ATR, rolling SD) is calibrated this way on the training block.

### E. Data
OHLC, time stamps. Range-based proxies (Parkinson, Garman-Klass, Yang-Zhang) use high and low; they are 5-8× more
efficient than squared close-to-close returns for a Brownian path [atlas 09, study:quant_pot].

### F. Implementation
- **Offline:** `arch.arch_model(y, mean='Constant', vol='GARCH'|'EGARCH', p=1, o=0|1, q=1, dist='t')`; expanding refits
  with `fit(last_obs=T)` and `forecast(start=T, horizon=H)` so parameters never see the test data (`t3_garch.py`). My own
  numpy recursion reproduces arch's conditional variance to 3.8e-16 relative error (NQ 1h) [K1-T3].
- **Pine v6 (online, O(1) per bar):**
  ```
  // EWMA variance with a non-integer lambda (ta.ema needs a 'simple int' length, so use a var recursion)
  var float v = na
  float r = math.log(close / close[1])
  v := na(v) ? r * r : lam * v + (1 - lam) * r * r
  // fixed-parameter GARCH(1,1): omega, alpha, beta estimated OFFLINE and entered as inputs
  var float h = na
  h := na(h) ? r * r : omega + alpha * nz(r[1] * r[1]) + beta * nz(h[1], r * r)   // sigma^2_t (uses r_{t-1})
  // H-step cumulative variance from the term structure, starting from sigma^2_{t+1} (r_t is known at the close)
  float h1 = omega + alpha * r * r + beta * h                                       // sigma^2_{t+1}
  float phi = alpha + beta
  float vbar = phi < 0.9999 ? omega / (1 - phi) : na                               // long-run level only if phi < 1
  float vH = phi < 0.9999 ? H * vbar + (h1 - vbar) * (1 - math.pow(phi, H)) / (1 - phi) : H * h1 + omega * H * (H - 1) / 2
  ```
  Functions used are documented in the local Pine v6 reference (`math.log`, `math.pow`, `nz`, `na`, `var`) [DOC, opened].
  *R10 correction:* the original sketch started the term structure from h = σ²_t, which is one bar stale (it ignores
  r_t), and divided by 1 − φ even though every raw intraday fit here has φ = 1.0000 (the corrected line uses the integrated
  form H·σ²_{t+1} + ω·H(H − 1)/2 when φ ≥ 0.9999). On a simulated GARCH(1,1)
  (n = 60,000) the stale start was significantly worse than the correct σ²_{t+1} start: normalised QLIKE +0.011,
  +0.008, +0.006 at H = 1, 6, 30, DM t +5.6, +10.4, +10.1 [R10 C2, `redteam_R10/r10_checks.py c2`]. Neither version was
  compiled in Pine.
- **Pine v6 sketch of the form that won T3c (E: GK+gap proxy, causal clock, fast/slow levels).** Not compiled here;
  every call is documented in the local reference (`math.log/pow/max/floor`, `hour(time, tz)`, `minute(time, tz)`,
  `array.new_float/get/set`, and `time(timeframe.period, bars_back = -k)`, which returns the *expected* timestamp k bars
  ahead for k = 1…500 [DOC: reference/time.md, opened]). The clock here is learned causally (EWMA per bucket, used before
  it is updated), whereas T3c froze a training-half clock: the causal version is the one TS-V4 must score.
  ```
  float lo = math.log(open), lh = math.log(high), ll = math.log(low), lc = math.log(close)
  float lpc = na(close[1]) ? lo : math.log(close[1])
  float x = math.max(0.5 * math.pow(lh - ll, 2) - (2 * math.log(2) - 1) * math.pow(lc - lo, 2) + math.pow(lo - lpc, 2), 1e-12)
  var array<float> bk = array.new_float(48, na)         // per-bucket EWMA of x (30-min New York buckets)
  bucketOf(int t) => math.floor((hour(t, "America/New_York") * 60 + minute(t, "America/New_York")) / 30)
  clock(int b) =>                                       // s(b) = bucket level / mean of known bucket levels
      float m = 0.0, int c = 0
      for i = 0 to 47
          float v = array.get(bk, i)
          if not na(v)
              m += v, c += 1
      float v_b = array.get(bk, b)
      c == 0 or na(v_b) ? 1.0 : math.max(v_b / (m / c), 0.05)
  int b0 = bucketOf(time)
  float s0 = clock(b0)                                  // factor learned from past bars only
  float u = x / s0                                      // deseasonalised proxy
  var float Lf = na
  var float Ls = na
  Lf := na(Lf) ? u : Lf + (2.0 / 21.0) * (u - Lf)                       // fast: EWMA span 20
  Ls := na(Ls) ? u : Ls + (1 - math.pow(0.5, 1.0 / (5 * barsPerDay))) * (u - Ls)   // slow: half-life 5 days
  float prev = array.get(bk, b0)
  array.set(bk, b0, na(prev) ? x : prev + 0.05 * (x - prev))           // update the clock AFTER use
  float phi = math.pow(0.5, 1.0 / 30.0)
  float V = 0.0                                          // forward variance over the next H bars
  for k = 1 to H
      V += clock(bucketOf(time(timeframe.period, bars_back = -k))) * (Ls + math.pow(phi, k) * (Lf - Ls))
  float unitH = close * math.sqrt(c2 * V)                // c2: calibration constant fitted offline per asset class
  ```
  Cost: an H × 48 loop per bar (H = 30 → 1,440 multiply-adds), far inside the 500 ms per-bar loop limit; a cached array
  of normalised clock factors (recomputed once per bar) cuts it to O(48 + H). `barsPerDay`, `H` and `c2` are inputs or
  constants. The 0.05 bucket learning rate and the 0.05 floor are placeholders to be set by TS-V4, not tested values.
  *R10 notes:* (1) the sketch departs from atlas-09 TIME-3 in four places: it has no jump/roll-gap cap (TIME-3: a
  ratio cap of 50 and a level-update cap of 25×, which §5 H below also cites); it normalises the clock by the
  equal-weighted mean of the buckets instead of the bar-weighted mean; it uses a 0.05 learning rate instead of a 40-day
  memory; and it has no weekday factor. A cap on u (e.g. u ≤ 25·Ls) belongs before the two level updates. None of these
  variants was tested here. (2) T3c's forward clock sum used the
  buckets of the bars that actually followed (holiday and early-close gaps included), which a live forecast cannot
  know; the sketch uses the *expected* timestamps from `time(timeframe.period, bars_back = -k)`. The size of this small
  optimism in T3c was not measured (not tested here).
  GARCH maximum-likelihood estimation in Pine is **not feasible** in a robust way (no optimiser; a grid search over
  (α, β) on every bar would hit the 500 ms loop limit on long histories [DOC: writing_scripts/limitations.md, opened]).

### G. Reliability — results [K1-T3]

**G1. In-sample fits (Student-t, unit-variance scaling).**

Full sample; returns divided by the SD of the first half; constant mean; Student-t innovations. Code `t3_garch.py`
(modes `insample`, `insample2`), outputs `out/t3_garch_insample.txt` (NQ, ES, CL 1h) and `out/t3_garch_insample2.txt` (the
rest, run 2026-11-30).

*1-hour bars:*

| Set | n | GARCH α | GARCH β | α + β | ν | GJR γ (t) | EGARCH β | EGARCH γ (t) | lowest AIC | LB(10) on z² p (GARCH) |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ | 6,270 | 0.405 | 0.595 | 1.0000 | 2.88 | +0.269 (5.7) | 0.992 | −0.098 (−8.6) | EGARCH | 0.50 |
| ES | 6,269 | 0.413 | 0.587 | 1.0000 | 2.98 | +0.271 (5.6) | 0.995 | −0.106 (−10.5) | EGARCH | 0.51 |
| YM | 6,269 | 0.523 | 0.477 | 1.0000 | 2.80 | +0.250 (4.0) | 0.806 | −0.099 (−2.7) | EGARCH | 0.29 |
| RTY | 6,269 | 0.529 | 0.471 | 1.0000 | 2.88 | +0.268 (4.2) | 0.800 | −0.103 (−3.2) | EGARCH | 0.95 |
| CL | 4,519 | 0.325 | 0.675 | 1.0000 | 2.95 | −0.095 (−2.0) | 0.997 | +0.044 (5.3) | EGARCH | 1.00 |
| BTC | 79,056 | 0.078 | 0.922 | 1.0000 | 3.26 | +0.012 (3.7) | fit failed | — | GJR | 0.86 |

*5-minute bars, raw vs deseasonalised (30-minute New York time-of-day profile of r² from the first half):*

| Set | n | GARCH α raw → deseas. | α + β raw → deseas. (half-life) | GJR γ raw (t) → deseas. (t) | EGARCH β raw → deseas. | ν raw → deseas. |
|---|---|---|---|---|---|---|
| NQ | 16,786 | 0.151 → 0.088 | 1.0000 → 0.9939 (113 bars ≈ 9.4 h) | +0.085 (8.0) → +0.066 (8.4) | 0.975 → 0.986 | 4.37 → 5.11 |
| ES | 16,785 | 0.144 → 0.084 | 1.0000 → 0.9975 (282 bars ≈ 23.5 h) | +0.073 (7.2) → +0.061 (8.5) | 0.979 → 0.989 | 4.57 → 5.14 |
| YM | 16,783 | 0.162 → 0.109 | 1.0000 → 0.9918 (85 bars ≈ 7.0 h) | +0.041 (3.8) → +0.042 (4.6) | 0.979 → 0.986 | 4.38 → 4.79 |
| RTY | 16,773 | 0.152 → 0.101 | 1.0000 → 0.9931 (100 bars ≈ 8.3 h) | +0.050 (4.8) → +0.057 (7.1) | 0.978 → 0.987 | 4.29 → 4.78 |
| CL | 16,612 | 0.130 → 0.085 | 1.0000 → 1.0000 | −0.010 (−1.0) → −0.022 (−3.1) | 0.991 → 0.995 | 4.54 → 4.46 |
| GC | 13,891 | 0.144 → 0.135 | 1.0000 → 1.0000 | +0.086 (6.3) → +0.083 (5.7) | 0.982 → 0.986 | 3.96 → 3.97 |

Notes:
- **Fat tails dominate the likelihood:** Student-t beats Gaussian innovations by 2,100-2,550 AIC points on each CME 1h series
  and by 30,200 on BTC; ν ≈ 2.8-3.3 on 1h means the fourth moment of the standardised shock does not exist.
- **GARCH removes the clustering signature in-sample:** Ljung-Box(10) on squared standardised residuals has p = 0.29-1.00
  (squared raw returns: p < 1e-16), even though the parameters sit on the boundary.
- **Leverage:** GJR γ > 0 with t ≥ 3.8 on all four equity-index futures at 1h and 5m; CL has the opposite sign (1h t −2.0;
  5m deseasonalised t −3.1); BTC has a small positive γ (0.012, t 3.7).
- **EGARCH on raw intraday returns is fragile:** it has the best AIC on the five CME 1h series, but it lands on two different
  kinds of optimum (β ≈ 0.99 on NQ, ES, CL; β ≈ 0.80 with α ≈ 0.86-1.06 on YM and RTY), it leaves significant clustering in
  z² on NQ and ES (LB p 1e-5, 4e-6), and on BTC 1h the optimiser failed (α = 11.9, AIC 752,976 against 136,185 for GARCH):
  that row is a failed fit, not an estimate.

**G2. Why GARCH(1,1) sits on α + β = 1 on intraday data: the clock explains α; long memory is one candidate reason for
the persistence (R10: weakened, see item 1 and item 4).** PREREG P8 expected 0.90-0.999; the earlier draft of this section then attributed the integrated fits to
the deterministic intraday volatility cycle. The checks below show that this is only half right. G2 items 2-4 are **post-hoc**
(scripts written on 2026-11-30 after G1 was seen; not pre-registered).

1. **Simulation** [K1-T0 item 6]: a GARCH(1,1) with α = 0.05, β = 0.90 (persistence 0.95, t₅) multiplied by a deterministic
   hourly spike (variance 4× at the peak hour), n = 6,000, 20 paths. Fitted on the raw series: median α = 0.143, β = 0.627,
   **α + β = 0.767** (range 0.67-0.92); fitted after dividing out the known clock: α = 0.052, β = 0.893, α + β = 0.946
   (0.93-0.97). An ignored clock inflates α (the shock term chases the cycle) and, with this mild clock, *lowers* the
   persistence.
   **R10 re-simulation with realistic clocks** (`redteam_R10/r10_checks.py c3`, 20 paths each, n = 6,000, t₅ shocks;
   pre-specified criterion "raw-fit median below the deseasonalised median in both settings with the real-shaped
   clock" met in **1/2**):

   | Clock | true α + β | raw fit median (range) | raw fit ≥ 0.999 | raw α median | deseasonalised median |
   |---|---|---|---|---|---|
   | real NQ 1h hour profile (max/min 53.1) | 0.95 | 0.840 (0.788-0.940) | 0 % | 0.291 | 0.953 |
   | real NQ 1h hour profile (max/min 53.1) | 0.99 | 1.000 (0.807-1.000) | 65 % | 0.301 | 0.990 |
   | 30× peak (Gaussian bump over the hours, SD 1.5 h) | 0.95 | 1.000 (all) | 100 % | 0.756 | 0.946 |
   | 30× peak (Gaussian bump over the hours, SD 1.5 h) | 0.99 | 1.000 (all) | 100 % | 0.732 | 0.989 |

   So the earlier claim that an ignored clock "does not create a unit root" holds only for mild clocks: a strong or
   spiky clock, or a true persistence near 0.99, can put the raw fit on the boundary. The *raw* integrated fits in G1
   are therefore not evidence of long memory by themselves; the deseasonalised fits (item 2) are the relevant ones.
2. **Real data, deseasonalised** [K1-T3d, `t3d_persistence.py`]: dividing 1h returns by the first-half hour-of-day
   profile (New York hour; max/min of the mean-r² profile 22-84 on CME, 2.2 on BTC by UTC hour) cuts α from 0.33-0.53 to
   0.04-0.10 on the five CME series and raises ν from 2.8-3.0 to 3.0-3.6, as item 1 predicts, but α + β stays at
   0.996-1.000 (1.0000 on NQ, ES, YM; 0.9957 RTY; 0.9962 CL); BTC goes from 1.0000 to 0.988-0.991 (author 0.9875; an R10 re-run of the same script gave 0.9912 with α 0.075,
   β 0.916, ν 3.34, deterministically over three repeats: the likelihood is flat in this direction, so the third decimal
   is optimiser-dependent). On 5m (G1 table) the same
   operation moves persistence off the boundary on 4/6 (half-lives 7-24 hours) but not on CL and GC.
3. **Sub-samples** [K1-T3d]: BTC 1h fitted one calendar year at a time (2016-2024, 8,760-8,784 bars each, raw and
   deseasonalised) gives α + β = 0.999-1.000 in 9/9 years. Shifts in the volatility level across the nine-year sample,
   which bias GARCH persistence upward (Lamoureux & Lastrapes 1990), are therefore not the whole explanation either.
4. **Long memory** [K1-T3e, `t3e_figarch.py`]: on the deseasonalised 1h series, FIGARCH(1, d, 1)-t has a lower AIC than
   GARCH(1,1)-t on 6/6 (ΔAIC −6.5 to −153; BTC on its last 20,000 bars), with d = 0.31-0.54 (|t| 4.2-10.5). The |r| ACF of
   §3 tells the same story: 0.12-0.22 at lag 20 and 0.16-0.25 at one day on 1h. This is consistent with the long-memory
   description of volatility (Ding, Granger & Engle 1993): a single exponential decay has to set φ ≈ 1 to carry memory
   that decays hyperbolically, so the estimate piles up at the boundary. *Added by R10 from the same output
   (`out/t3e_figarch.txt`):* the FIGARCH gain is small on NQ and ES (ΔAIC −7.5 and −6.5, one extra parameter), and the
   HARCH(1, 24, 120) model fitted in the same script was **worse** than GARCH(1,1) on 6/6 (ΔAIC +415 to +1,810). arch's
   HARCH is an ARCH-type model on squared returns aggregated over 1, 24 and 120 bars, not the HAR-RV regression, so this
   does not test HAR-RV. Deseasonalising with an hour-of-day profile can leave other periodic or level-shift structure
   (weekday, event days, DST), which item 1's re-simulation shows can also hold the fit at the boundary.

Reading (L4 interpretation, supported by the L2 measurements above; FIGARCH is compared in-sample by AIC only and was
not forecast-tested here; R10 rates the long-memory explanation a candidate, not the likely one): GARCH(1,1)
persistence estimated on intraday data is not a usable "half-life of a shock".
The practical consequence is the T3c result below: two exponential levels (fast and slow) with mean reversion between
them approximate multi-scale memory and beat every single-decay form at H ≥ 6-12.

**G3. Out-of-sample horse race, 1-hour (origins = every bar of the second half; expanding refits; normalised QLIKE,
lower is better; "cal" = scaled by the training QLIKE-optimal constant).**

Target: sum of the next H squared hourly returns. QLn = mean(RV/F − ln(RV/F) − 1); for H = 1 against a single squared
return its floor is ≈ 1.27 even for a perfect forecast when shocks are Gaussian (−E ln χ²₁); with fat-tailed shocks it
is higher (≈ 2.0 for unit-variance t₃ shocks, R10 C1 simulation), so compare columns, not absolute levels. GARCH/GJR in
their own (model) scale; F4-F9 calibrated by the training c². Origins 3,105 per CME series (CL 2,230), 39,498 for BTC.
Training-fitted EWMA λ: 0.96-0.985 (raw), 0.96-0.97 (deseasonalised, clock models).

| Set | H | GARCH | GJR | EWMA 0.94 | EWMA fit | roll-50 SD | ATR14 | hist. | EWMA × clock | GARCH × clock |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ | 1 | 2.026 | 2.027 | 2.081 | 2.087 | 2.103 | 2.013 | 2.394 | 1.807 | **1.772** |
| NQ | 6 | 0.837 | 0.834 | 0.870 | 0.850 | 0.870 | 0.820 | 1.095 | 0.587 | **0.567** |
| NQ | 30 | 0.627 | 0.613 | 0.473 | 0.447 | 0.491 | 0.388 | 0.551 | 0.390 | 0.351 (GARCH cal 0.346) |
| ES | 1 | 1.873 | 1.868 | 1.942 | 1.958 | 1.978 | 1.869 | 2.267 | 1.664 | **1.637** |
| ES | 6 | 0.836 | 0.832 | 0.862 | 0.852 | 0.874 | 0.804 | 1.083 | 0.587 | **0.577** |
| ES | 30 | 0.678 | 0.668 | 0.476 | 0.458 | 0.504 | 0.384 | 0.539 | 0.400 | **0.375** |
| YM | 1 | 2.049 | 2.049 | 2.152 | 2.137 | 2.118 | 2.088 | 2.299 | **1.761** | 1.776 |
| YM | 6 | 1.004 | 1.003 | 0.994 | 0.954 | 0.925 | 0.973 | 1.057 | **0.650** | 0.703 |
| YM | 30 | 0.917 | 0.920 | 0.365 | 0.337 | 0.347 | 0.334 | 0.409 | **0.299** | 0.419 |
| RTY | 1 | 2.058 | 2.055 | 2.129 | 2.101 | 2.102 | 2.040 | 2.344 | 1.737 | **1.727** |
| RTY | 6 | 0.991 | 0.988 | 0.982 | 0.891 | 0.915 | 0.924 | 1.103 | **0.606** | 0.639 |
| RTY | 30 | 0.903 | 0.906 | 0.377 | **0.303** | 0.355 | 0.319 | 0.482 | **0.303** | 0.365 |
| CL | 1 | 2.288 | 2.289 | 1.943 | 1.949 | 1.985 | 1.914 | 3.699 | **1.810** | 1.836 |
| CL | 6 | 1.036 | 1.035 | 0.791 | 0.787 | 0.821 | 0.780 | 2.423 | 0.760 | **0.743** |
| CL | 30 | 0.977 | 0.975 | 0.441 | 0.443 | 0.482 | **0.410** | 2.489 | 0.424 | 0.474 |
| BTC | 1 | 1.893 | 1.884 | 1.932 | 1.935 | 2.010 | **1.876** | 2.429 | — | — |
| BTC | 6 | 0.735 | 0.727 | 0.784 | 0.754 | 0.838 | **0.726** | 1.216 | — | — |
| BTC | 30 | 0.416 | **0.397** | 0.505 | 0.435 | 0.543 | 0.455 | 0.829 | — | — |

- **The intraday clock is the largest single improvement.** At H = 1 the best clock model beats the best non-clock model
  by ΔQLIKE −0.12 (CL) to −0.31 (RTY) on all five CME series (QLn ratio 0.85-0.95); at H = 6 by −0.04 to −0.28; at H = 30
  the advantage disappears (ΔQLIKE −0.04 to +0.01), because a 30-hour window averages the clock out. DM t of the clock
  models against rolling-50: −5.7 to −10.9 at H = 1 on the four index futures (CL −1.4 to −1.7, not significant).
- **Without a clock, calibrated ATR14 is the strongest single forecast** at H = 1-6 (best non-clock in 6 of the 10 CME
  cells at H = 1 and 6, and on BTC at H = 1 and 6). ATR uses the bar's range, a more efficient variance proxy than the squared close.
- **Raw-return GARCH is not the benchmark it is in daily data.** In model scale it beats fitted EWMA at H = 1 on NQ, ES,
  BTC (by 0.04-0.09 QLIKE) but loses badly on CL (+0.33); at H = 30 model-scale GARCH and GJR are the two worst forecasts on
  the four index futures, worse even than the historical mean (integrated fits, §G2). Calibrated, it is competitive at H = 30 (best overall on NQ).
- **The baseline engine's unit (rolling-50 SD, calibrated) is below the median at H = 1** on all six 1h sets (rank 6-9 of
  8-10; 5-8 models better) and never the best anywhere; at H = 6-30 it is mid-pack (rank 3-8; on YM 1h H = 6 it is the
  best non-clock forecast). The draft statement "worst at every horizon" was wrong and has been corrected here.

**G4. Out-of-sample horse race, 5-minute (target: next-H-bar realised variance from 1-minute returns).**

Target: sum of the 1-minute realised variance of the next H five-minute bins. Origins 8,276-8,363 (GC 6,916), test
2026-03-04 → 2026-04-15 (GC from 2026-02-24). Training-fitted λ: 0.90-0.98 raw; 0.96-0.97 deseasonalised.

| Set | H | GARCH | GJR | EWMA 0.94 | EWMA fit | roll-50 SD | ATR14 | hist. | EWMA × clock | GARCH × clock |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ | 1 | 0.963 | 0.994 | 0.942 | 0.942 | 0.978 | 0.850 | 1.133 | 0.686 | **0.673** |
| NQ | 12 | 0.663 | 0.667 | 0.643 | 0.643 | 0.648 | 0.509 | 0.744 | 0.467 | **0.451** |
| NQ | 30 | 0.552 | 0.551 | 0.593 | 0.593 | 0.597 | 0.469 | 0.633 | 0.441 | **0.413** |
| ES | 1 | 1.044 | 1.070 | 0.979 | 0.973 | 1.008 | 0.844 | 1.236 | 0.738 | **0.726** |
| ES | 12 | 0.723 | 0.715 | 0.666 | 0.661 | 0.684 | **0.509** | 0.858 | 0.550 | 0.535 |
| ES | 30 | 0.642 | 0.636 | 0.628 | 0.625 | 0.632 | **0.488** | 0.746 | 0.545 | 0.515 |
| YM | 1 | 1.545 | 1.564 | 1.182 | 1.263 | 1.211 | 1.168 | 1.360 | **0.994** | 1.036 |
| YM | 12 | 1.209 | 1.223 | 0.859 | 0.922 | 0.885 | **0.855** | 0.953 | 0.888 | 0.909 |
| YM | 30 | 0.981 | 0.988 | 0.760 | 0.802 | 0.790 | **0.736** | 0.813 | 0.911 | 0.883 |
| RTY | 1 | 1.336 | 1.368 | 1.107 | 1.158 | 1.153 | 1.079 | 1.318 | **1.003** | 1.032 |
| RTY | 12 | 1.035 | 1.034 | 0.770 | 0.815 | 0.812 | **0.719** | 0.908 | 0.849 | 0.901 |
| RTY | 30 | 0.894 | 0.898 | 0.685 | 0.713 | 0.707 | **0.634** | 0.779 | 0.787 | 0.838 |
| CL | 1 | 1.566 | 1.574 | 1.085 | 1.102 | 1.062 | 1.012 | 1.420 | **0.951** | 0.953 |
| CL | 12 | 1.235 | 1.243 | 0.755 | 0.770 | 0.723 | 0.679 | 1.056 | **0.662** | 0.746 |
| CL | 30 | 0.952 | 0.961 | 0.641 | 0.672 | 0.631 | 0.566 | 0.950 | **0.520** | 0.546 |
| GC | 1 | 0.665 | 0.658 | 0.705 | 0.708 | 0.786 | 0.778 | 1.247 | 0.733 | 0.672 (EGARCH best) |
| GC | 12 | 0.374 | 0.372 | 0.427 | 0.419 | 0.473 | 0.487 | 0.820 | 0.417 | **0.365** |
| GC | 30 | 0.395 | 0.400 | 0.435 | 0.421 | 0.458 | 0.497 | 0.730 | 0.390 | **0.368** |

- At H = 1 a clock model is best on 5/6 (ΔQLIKE vs the best non-clock −0.06 to −0.18; GC is the exception, where
  EGARCH is best and the clock is +0.02 worse).
- **At H = 12 and 30 calibrated ATR14 beats the returns-based clock models on ES, YM and RTY** (ΔQLIKE +0.03 to +0.15).
  That is why the pre-registered P12 fails (below). T3b/T3c trace it to two causes: the returns-squared proxy is
  inefficient, and a single fast decay chosen at H = 1 is too noisy for multi-hour horizons.
- MZ R² rose 4-7× when the target changed from squared 5m returns to 1-minute realised variance (both targets are in
  `out/t3_race_5m.csv`), the Andersen-Bollerslev point that a noisy proxy hides forecast skill.

**G5. Post-hoc: which Pine-feasible volatility unit?** (T3b and T3c were written after G3/G4 were seen; exploratory, not
pre-registered tests; same origins, targets and training split as T3; every scale and decay fitted on training only;
DM with HAC lag H against calibrated ATR14.)

Candidates (T3c): **A** ATR14; **B** ATR14 × ATR100 (the geometric-mean unit of E3/E4); **C** GK+gap EWMA × clock, λ
chosen at H = 1 (= T3b); **D** the same with λ chosen separately per horizon; **E** the atlas-09 "GARCH-lite" form,
V(H) = Σ_{k=1}^{H} s(τ_{t+k})·[L_s + φ^k(L_f − L_s)], φ = 0.5^{1/30}, L_f = EWMA span 20 and L_s = EWMA half-life 5 days
of the deseasonalised GK+gap proxy x/s; **F** as E with L_f span 50; **G** returns-squared EWMA × clock, λ per horizon.
Clock s = training mean of the proxy per time bucket (CME: New York 30-min on 5m, 60-min on 1h; **BTC: UTC hour**, the
first clock test on BTC in this folder).

QLn (lower is better):

| tf | Set | H | A ATR14 | B ATR14·ATR100 | C GK×clock | D GK×clock (λ per H) | **E fast/slow-20 × clock** | F fast/slow-50 × clock | G r²×clock (λ per H) |
|---|---|---|---|---|---|---|---|---|---|
| 1h | NQ | 1 / 6 / 30 | 2.013 / 0.820 / 0.388 | 2.032 / 0.803 / 0.361 | 1.654 / 0.526 / 0.356 | 1.654 / 0.541 / 0.371 | **1.640 / 0.516 / 0.348** | 1.674 / 0.543 / 0.365 | 1.796 / 0.587 / 0.393 |
| 1h | ES | 1 / 6 / 30 | 1.869 / 0.804 / 0.384 | 1.896 / 0.794 / 0.360 | 1.547 / 0.538 / 0.366 | 1.547 / 0.544 / 0.376 | **1.533 / 0.524 / 0.358** | 1.567 / 0.557 / 0.383 | 1.659 / 0.583 / 0.404 |
| 1h | YM | 1 / 6 / 30 | 2.088 / 0.973 / 0.334 | 2.077 / 0.912 / 0.287 | 1.675 / 0.630 / 0.297 | 1.675 / 0.622 / 0.284 | **1.670** / 0.621 / **0.274** | 1.685 / **0.614** / **0.274** | 1.763 / 0.657 / 0.299 |
| 1h | RTY | 1 / 6 / 30 | 2.040 / 0.924 / 0.319 | 2.033 / 0.867 / 0.272 | 1.604 / 0.559 / 0.276 | 1.604 / 0.559 / 0.262 | **1.602 / 0.548 / 0.247** | 1.619 / 0.556 / 0.249 | 1.752 / 0.622 / 0.287 |
| 1h | CL | 1 / 6 / 30 | 1.914 / 0.780 / **0.410** | 1.952 / 0.802 / 0.435 | **1.705** / 0.805 / 0.463 | 1.705 / 0.789 / 0.441 | 1.718 / 0.779 / 0.433 | 1.747 / 0.789 / 0.450 | 1.803 / **0.760** / 0.440 |
| 1h | BTC | 1 / 6 / 30 | 1.876 / 0.726 / 0.455 | 1.885 / 0.710 / 0.398 | 1.863 / 0.718 / 0.475 | 1.863 / 0.716 / 0.422 | **1.860 / 0.698 / 0.392** | 1.894 / 0.713 / 0.399 | 1.921 / 0.736 / 0.430 |
| 5m | NQ | 1 / 12 / 30 | 0.850 / 0.509 / 0.469 | 0.864 / 0.518 / 0.463 | **0.618** / 0.424 / 0.435 | 0.618 / 0.423 / 0.402 | 0.627 / **0.385 / 0.351** | 0.659 / 0.398 / 0.358 | 0.683 / 0.455 / 0.424 |
| 5m | ES | 1 / 12 / 30 | 0.844 / 0.509 / 0.488 | 0.879 / 0.538 / 0.490 | **0.645** / 0.468 / 0.503 | 0.645 / 0.479 / 0.485 | 0.655 / **0.441 / 0.417** | 0.699 / 0.465 / 0.430 | 0.730 / 0.550 / 0.531 |
| 5m | YM | 1 / 12 / 30 | 1.168 / 0.855 / 0.736 | 1.074 / **0.734 / 0.638** | 1.000 / 0.883 / 0.878 | 1.000 / 0.875 / 0.867 | 0.982 / 0.781 / 0.678 | **0.975** / 0.775 / 0.678 | 0.994 / 0.888 / 0.883 |
| 5m | RTY | 1 / 12 / 30 | 1.079 / 0.719 / 0.634 | 0.989 / **0.628 / 0.553** | 0.996 / 0.806 / 0.882 | 0.996 / 0.819 / 0.816 | **0.976** / 0.706 / 0.649 | 1.007 / 0.734 / 0.653 | 1.001 / 0.849 / 0.763 |
| 5m | CL | 1 / 12 / 30 | 1.012 / 0.679 / 0.566 | 0.987 / 0.650 / 0.545 | 0.758 / 0.563 / 0.487 | 0.758 / 0.563 / 0.490 | **0.728 / 0.523 / 0.472** | 0.778 / 0.535 / 0.478 | 0.931 / 0.662 / 0.520 |
| 5m | GC | 1 / 12 / 30 | 0.778 / 0.487 / 0.497 | 0.801 / 0.465 / 0.445 | 0.627 / 0.310 / 0.309 | 0.627 / 0.310 / 0.299 | **0.608 / 0.284** / 0.292 | 0.638 / 0.291 / **0.284** | 0.722 / 0.428 / 0.376 |

Summary over the 36 set × horizon cells:
- **E (atlas-09 fast/slow GK+gap × clock) beats calibrated ATR14 in 34/36 cells**, significantly (DM t < −2) in 19 and
  significantly worse in none. After a one-sided Holm correction over the 36 cells, 17 remain significant (1h 13/18,
  5m 4/18) [R10 C4, `redteam_R10/out_r10/c4_t3c_holm.csv`]. These are post-hoc results; TS-V4 is the confirmatory test; it is the best of the seven forms in **24/36** cells (every 1h cell of NQ, ES, RTY, YM and
  BTC except YM H = 6, where F wins). Median ΔQLIKE vs ATR14: −0.35 (1h H = 1), −0.29 (1h H = 6), −0.05 (1h H = 30),
  −0.19 (5m H = 1), −0.10 (5m H = 12), −0.08 (5m H = 30).
- **The fast/slow structure, not the clock alone, fixes the multi-hour horizons**: single-decay GK×clock (C) beats ATR14
  at 5m H = 30 in only 3/6 cells; E in 5/6. Choosing λ per horizon (D) helps less than the explicit mean reversion
  between a fast and a slow level.
- **The range proxy matters**: with λ chosen per horizon in both, GK+gap (D) beats the returns-squared proxy (G) in
  32/36 cells (`out/t3c_extra.txt`).
- **Per-chart selection is still needed**: on 5m YM and RTY at H = 12-30, the clock forms lose to ATR14·ATR100 (B), which
  is best there (4 cells); on CL 1h H = 30 plain ATR14 is best. A plausible cause is that the six-week training clock does
  not transfer to the test weeks on those two contracts (not tested). The atlas-09 recommendation (ship {ATR14,
  √(ATR14·ATR100), clock V(H)} and select per chart by a proper-score scorecard) is supported by this result.
- **BTC with a UTC-hour clock**: E is best at all three horizons, but the gain over ATR14 is small at H = 1 (−0.016
  QLn) and larger at H = 30 (0.455 → 0.392).
- Compared with the baseline engine's rolling-50 SD (T3, same origins and targets), E lowers QLn on NQ 1h H = 1 from
  2.103 to 1.640 and on NQ 5m H = 30 from 0.597 to 0.351 (cross-script comparison of QLn only; DM not computed between
  scripts).
- T3b (the first post-hoc step, GK EWMA × clock with λ chosen at H = 1) found that form best at H = 1 on 10 of 11
  intraday sets (not 11/11 as an earlier draft said: on YM 5m returns-EWMA × clock scores 0.9935 vs 1.0003).

**Scorecard of the pre-registered T3 predictions:**
- **P8** (1h GARCH(1,1) persistence in [0.90, 0.999] for NQ, ES, CL, BTC) → **fail, 0/4**: α + β = 1.0000 (integrated) for NQ, ES, CL
  and BTC (YM and RTY too). See G2 for why.
- **P9** (GJR γ > 0 with |t| > 2 for NQ and ES 1h) → **pass** (γ = 0.269, t 5.7; 0.271, t 5.6). CL γ = −0.095 (t −2.0)
  and EGARCH γ = +0.044 for CL: oil shows the opposite (inverse-leverage) sign, exploratory.
- **P10** (exploratory, raw vs deseasonalised 5m persistence) → they differ in the parameters, not always in the sum:
  raw α + β = 1.0000 on 6/6; deseasonalised 0.992-0.998 on NQ, ES, YM, RTY (half-lives 7-24 h) and 1.0000 on CL and GC;
  α falls 33-42 % on the four equity indices and CL and 6 % on GC.
- **P11** (1h H = 1: |QLIKE GARCH − QLIKE fitted EWMA| < 0.02 in ≥ 3/4 primary series, and both beat rolling-50, ATR14 and
  historical) → **fail, 0/4 on both clauses**. GARCH and EWMA are not close (differences −0.09 to +0.33), and calibrated
  ATR14 beats both on all four (ES: tie with calibrated GARCH, 0.0789 vs 0.0789).
- **P12** (5m: a clock model beats every non-clock model at H = 12 and 30 in ≥ 5/6) → **fail, 3/6** (CL, GC, NQ pass; ES,
  YM, RTY lose to calibrated ATR14). The post-hoc fast/slow GK form E would pass on 4/6 at both horizons (by QLn, comparing
  across the T3 and T3c outputs); that is not a rescue of the prediction, it is a new hypothesis for Phase 6 (TS-V4).
- **P12b** (1h H = 30: GARCH term structure beats flat fitted EWMA in ≥ 3/4) → **fail, 1/4** in model scale (BTC only);
  3/4 after training calibration (NQ, ES, BTC), reported, not substituted.

### H. Failure
- **Seasonality misspecification:** fitting GARCH to raw intraday returns produces α ≈ 0.3-0.5 on 1h because the shock
  term chases the deterministic daily cycle; forecasts then over-react to every open and close (G2 item 1-2).
- **Single-component misspecification:** even after the clock is removed, α + β ≈ 1, plausibly because one exponential
  decay cannot represent multi-scale (long) memory (G2 items 3-4; residual periodicity or level shifts are the competing
  candidates, R10). A GARCH "half-life" estimated on intraday data is not meaningful;
  the term-structure formula then degenerates to a flat forecast, and the long-run level σ̄² = ω/(1 − φ) is undefined.
- **Fat tails:** ν ≈ 2.5-3 on 1h futures means the fourth moment does not exist; Gaussian QMLE standard errors and
  kurtosis-based diagnostics are unreliable. Use Student-t likelihood and robust losses.
- **Jumps and roll gaps** enter the variance recursion at full weight; cap the update (atlas 09: 25× level cap).
- **Flat EWMA at long horizons** over-forecasts after spikes and under-forecasts after calm; a mean-reverting term
  structure helps at H = 30 only when the long-run level is itself well estimated.
- **Low R² against squared returns is not failure** (Andersen & Bollerslev 1998): the proxy is noisy. MZ R² rose
  4-7× when the 5m target switched from squared 5m returns to 1-minute realised variance.

### I. Validation
**TS-V4 (pre-registered for Phase 6, Pine replica):** implement the INCLUDE-CORE unit (range EWMA × clock, fast/slow
pair) in Pine, export it bar by bar, and compare with the Python reference on the same bars: max relative difference
< 1e-6 after warm-up. Then on a fresh period (data after 2026-04-15 when available) require that it beats calibrated
ATR14 by ≥ 5% normalised QLIKE at H = 1 and does not lose at H = 30 (DM HAC one-sided, 6 CME 5m + 5 CME 1h series,
pass in ≥ 2/3).

### J. APEX integration (M09 Volatility, M12 Session, M20 Forecast, M22 Risk)
- **INCLUDE-CORE:** the atlas-09 "GARCH-lite" clock unit, now tested here (T3c form E): Garman-Klass + gap proxy,
  deseasonalised by the intraday clock, fast (span 20) and slow (half-life 5 days) levels with mean reversion φ = 0.5^{1/30}
  in the forward walk, V(H) = Σ_k s(τ_{t+k})[L_s + φ^k(L_f − L_s)]. It beat calibrated ATR14 in 34/36 OOS cells (19
  with DM t < −2, 17 after Holm, 0 significantly worse; post-hoc, pending TS-V4) and was best of seven forms in 24/36. Ship it **with** calibrated ATR14 and
  √(ATR14·ATR100) as candidates and select per chart by the proper-score scorecard (atlas 09), because ATR14·ATR100 won
  5m YM/RTY at H = 12-30 and ATR14 won CL 1h at H = 30. Daily/weekly charts: ATR14 (no clock).
- **REWORK:** the baseline engine's `potSig = ta.stdev(ta.change(close), potLen=50)` is the rolling-50 family: below the
  median of the tested forecasts at H = 1 on all six 1h sets and never best anywhere (mid-pack at H = 6-30). Replace it
  with the scorecard-selected unit above, and drop `potMu` (§6 G2: worse than zero drift on 12/12 at H = 60).
- **RESEARCH-ONLY:** GARCH/GJR/EGARCH estimation (offline benchmark and calibration of the fast/slow decay rates).
  Asymmetry: GJR γ is positive and significant on 1h equity indices (G1); an asymmetric update is a candidate for a
  Phase 6 test, not a default.
- **EXCLUDE:** GARCH MLE in Pine; uncalibrated GARCH on raw intraday returns.
- **Part VII §13.2 "volatility shock to normalisation":** on these data a shock does not decay at one rate (G2: FIGARCH
  d ≈ 0.3-0.5; fast/slow form E beats single-decay forms), so a single "half-life" label is model-dependent (L4). The
  measurable state is the ratio of the fast to the slow deseasonalised level, L_f/L_s (L2), which M16 can threshold for
  expansion / normalisation; the thresholds must be calibrated and tested (TS-V7), not assumed.

### K. Sources
See B; Lamoureux & Lastrapes (1990) JBES 8(2):225-234 [PR, opened abstract] and Ding, Granger & Engle (1993) J. Empirical
Finance 1(1):83-106 [PR, search-verified] for G2; arch package documentation (GARCH, EGARCH, FIGARCH, HARCH model API)
[DOC, used]; Pine v6 reference and limitations pages [DOC, opened]; atlas 09 §"Volatility clustering" and §"Intraday
volatility clock" for the GARCH-lite and clock design [atlas].

---

## 6. Exponential smoothing, state-space form and the Kalman filter

### A. Concept
Exponential smoothing produces level (and trend) estimates as exponentially weighted averages. State-space models write
an observed series as a noisy function of unobserved states that evolve as a Markov process; the Kalman filter computes
the optimal linear estimate of the states from data up to t, and its prediction errors give the exact Gaussian
likelihood.

### B. Foundation
Kalman (1960), J. Basic Engineering 82(1):35-45, doi 10.1115/1.3662552 [PR, search-verified]. Structural time-series
models and the Kalman filter: Harvey (1989), Cambridge University Press [EDU/monograph, search-verified]. statsmodels
`UnobservedComponents` [DOC, used].

### C. Mechanism
If price were "true value + noise" with a slowly drifting true value, filtering would separate signal from noise. For
liquid futures at 5m-1h, the noise component (bid-ask bounce) is tiny relative to the bar-to-bar change, so the
optimal filter tracks price almost one-for-one and the estimated slope is close to constant.

### D. Mathematics
- **State space:** y_t = Z a_t + ε_t, ε ~ N(0, H); a_{t+1} = T a_t + R η_t, η ~ N(0, Q).
- **Kalman recursion:** v_t = y_t − Z a_t; F_t = Z P_t Z' + H; K_t = P_t Z' F_t^{−1};
  a_{t|t} = a_t + K_t v_t; P_{t|t} = P_t − K_t Z P_t; a_{t+1} = T a_{t|t}; P_{t+1} = T P_{t|t} T' + R Q R'.
  Log-likelihood (prediction-error decomposition): ln L = −½ Σ_t [ln(2π F_t) + v_t²/F_t].
- **Local level** (y = μ + ε, μ_t = μ_{t−1} + η): steady-state gain K = (−q + √(q² + 4q))/2 with q = σ²_η/σ²_ε. The
  filter is then simple exponential smoothing with α = K, i.e. `ta.ema` of length N = 2/K − 1.
  Verified: closed form equals the iterated Riccati solution to 6 decimals for q ∈ {0.01, 0.1, 1, 10}
  (K = 0.0951, 0.2702, 0.6180, 0.9161 → N = 20.0, 6.40, 2.24, 1.18) [K1-T4].
- **Local linear trend** (μ_t = μ_{t−1} + ν_{t−1} + η_t, ν_t = ν_{t−1} + ζ_t): in steady state the filter is Holt's
  linear method with α = k₁ and β* = k₂/k₁ (k₁, k₂ the steady-state gains for level and slope). Derivation: Holt's slope
  update b_t = b_{t−1} + β*(ℓ_t − ℓ_{t−1} − b_{t−1}) = b_{t−1} + β*α v_t, so β*α = k₂. Verified numerically: Holt with
  α = k₁, β* = k₂/k₁ reproduces the Kalman filtered slope to 3.0e-10, 2.0e-14 and 5.3e-12 (settings S1-S3 below), and my
  own Kalman filter matches statsmodels' filtered slope to ≤ 1.2e-8 after burn-in [K1-T4].
- **Damped trend** multiplies the slope by φ_d < 1 each step; forecasts flatten (a shrinkage of drift toward zero).

### E. Data
Close (log). Optionally a robust observation noise from the range.

### F. Implementation
- **Offline:** `t4_kalman.py` (own numpy Kalman filter for the LLT, cross-checked against statsmodels; MLE with
  `UnobservedComponents(level='lltrend'|'llevel')`).
- **Pine v6:** the local-level filter with fixed q *is* `ta.ema(close, N)` (length must be a `simple int`, so a
  non-integer N or a time-varying gain needs a `var float` recursion). The LLT in steady state is two `var float`
  recursions (Holt). A full time-varying 2 × 2 Kalman filter is also O(1) per bar with scalar arithmetic (no matrix
  library needed). All feasible.

### G. Reliability — results [K1-T4]

**G1. Synthetic local linear trend (truth known; causal slope RMSE relative to the Kalman filter with true parameters).**

3,000-bar paths, burn-in 500, 100 replications (MLE row: 20, parameters estimated on an independent path from the same
process). Settings (σ_ε, σ_η, σ_ζ): S1 (1, 0.5, 0.02), S2 (1, 0.1, 0.01), S3 "price-like" (0.2, 1, 0.05), S4 pure random
walk (0, 1, 0).

| Setting | RMSE Kalman (true) | Holt, steady-state gains | Kalman, MLE params | rolling OLS L = 10 / 20 / 50 / 100 |
|---|---|---|---|---|
| S1 | 0.1034 (1.000) | 1.000 | 1.018 | 2.02 / 1.34 / **1.12** / 1.29 |
| S2 | 0.0418 (1.000) | 1.000 | 1.011 | 2.79 / 1.28 / **1.13** / 1.48 |
| S3 price-like | 0.2231 (1.000) | 1.000 | 1.007 | 1.62 / 1.25 / **1.17** / 1.42 |
| S4 random walk | 0.0245 (1.000) | 0.402 | 1.226 | 14.3 / 10.0 / 6.3 / **4.4** |

- In the three trend settings the Kalman filter (equivalently steady-state Holt) is the best causal slope estimator;
  the best rolling OLS window is 12-17 % worse and short windows are 1.6-2.8× worse. MLE parameters cost only 0.7-1.8 %.
- S4 is degenerate (σ_ε = σ_ζ = 0, true slope 0 throughout). Holt "wins" because it was initialised at b₀ = 0, the true
  slope, and its steady-state β* = 0.0003 barely moves it; the Kalman filter started from a diffuse prior. That is an
  oracle-initialisation artefact (verified by reading `t4_kalman.py`, line 88), not a property of the estimators.
- Pre-registered P13: Kalman (true) lowest in every setting → **3/4** (fails only in S4, artefact above); MLE within 10 %
  → 3/4 (S4: 22.6 %); best rolling OLS ≥ 10 % worse → **4/4**; Holt within 1 % of Kalman → 3/4. Verdict: **pass in the
  three non-degenerate settings; fail as literally stated**.

**G2. Real data, out of sample (LLT and local level fitted by MLE on the first half, filtered states on the second half).**

y = 100·ln(close). 12 series (NQ, ES, YM, RTY, CL, BTC 1h; NQ, ES, YM, RTY, CL, GC 5m). MSE ratio < 1 means better
than the random walk (H = 1) or the zero-change forecast (H > 1). DM with HAC lag H.

| Estimator | H | ratio ≤ 0.99 | ratio > 1 | median MSE ratio [min, max] | DM t > 2 (significantly worse) |
|---|---|---|---|---|---|
| Kalman LLT (filtered level + slope) | 1 | 0/12 | 11/12 | 1.0008 [0.9999, 1.0196] | 2 |
| Kalman local level | 1 | 0/12 | 10/12 | 1.0008 [1.0000, 1.0194] | 3 |
| OLS-50, anchored at last close + slope | 1 | 0/12 | 12/12 | 1.0235 [1.0185, 1.0330] | 12 |
| OLS-50, regression-line end + slope | 1 | 0/12 | 12/12 | 7.19 [6.46, 8.44] | 12 |
| baseline potMu = 0.5·mean(Δy, 50) | 1 | 0/12 | 12/12 | 1.0047 [1.0025, 1.0097] | 6 |
| Kalman LLT slope × H | 12 | 0/12 | 10/12 | 1.0015 [0.9994, 1.0069] | 0 |
| potMu × H | 12 | 0/12 | 12/12 | 1.0555 [1.0271, 1.1174] | 8 |
| OLS slope × H, L = 20 / 50 / 100 | 12 | 0/12 each | 12/12 each | 1.77 / 1.28 / 1.15 | 12 / 12 / 12 |
| Kalman LLT slope × H | 60 | 0/12 | 10/12 | 1.0075 [0.9970, 1.0365] | 0 |
| potMu × H | 60 | 0/12 | 12/12 | 1.326 [1.209, 1.618] | 12 |
| OLS slope × H, L = 20 / 50 / 100 | 60 | 0/12 each | 12/12 each | 4.72 / 2.44 / 1.70 | 12 / 12 / 11 |

- **MLE says there is no slope dynamics.** σ²_ζ (slope innovation) is estimated at its lower bound (≈ 2.5e-11) on 12/12
  series: the "trend" is one constant drift, so the Kalman slope converges to the training-period mean return. On 5m
  the observation noise σ²_ε is also ≈ 0 on 5/6 series (price is itself the random-walk level); GC 5m is the exception
  (σ²_ε = 0.0022), which matches the known negative 1-minute autocorrelation artefact of the GC file. The local-level
  signal-to-noise ratio q = σ²_η/σ²_ε is 8-120 on 1h, so the optimal smoother is an EMA of length 2/K − 1 ≈ 1.0-1.2
  bars, i.e. no smoothing.
- **No trend estimator beats the random walk**: 0/12 at every horizon. Rolling OLS slopes are 15-77 % worse at H = 12 and
  70-372 % worse at H = 60; the regression-line end used as an anchor is 6-8× worse already at H = 1.
- **The baseline engine's drift** (potMu) is significantly worse than zero at H = 60 on 12/12 series (median +33 % MSE).
- **Slope persistence:** the correlation between the slope at t and the realised OLS slope over (t, t + 12] has median
  −0.04 (Kalman) and ranges −0.23 … +0.08 across estimators and series. With overlapping 12-bar windows the effective n
  is ≈ n/12 ≈ 250 on 1h (SE ≈ 0.06), so most values are noise; RTY 1h (−0.15 to −0.23) and the 20-bar OLS slope on NQ/ES
  1h (−0.17/−0.16) are 2.5-3.5 SE from zero, a weak hint of short-horizon reversal on 1h index futures. Not tested
  further and not used.
- Pre-registered P14 (no estimator beats RW/zero by ≥ 1 % in ≥ 2/3 of series at any H; rolling OLS worse than the
  Kalman LLT; potMu ratio > 1 at H = 60 in ≥ 8/12) → **pass on all three clauses** (0/12; 12/12 at H = 12 and 60;
  12/12). The scoring block of `t4_kalman.py` crashed on a pandas attribute name after the tables were written; it is
  fixed, and `t4_score.py` re-scores the saved `out/t4_real.csv` without refitting (`out/t4_score.txt`).

### H. Failure
- When the signal-to-noise ratio is high (price-like data), the filter's level is just the last price and its slope is
  a long average of returns: the "trend" it reports carries no forecast information beyond the in-sample mean drift.
- MLE of σ²_ζ often hits zero (a fixed slope); the filter then extrapolates the training-period drift forever.
- Any slope (Kalman, OLS, EMA) is the same object: a weighted average of past returns [atlas 11 §3.10 gives the OLS
  identity b = Σ w_j Δy_j]. Treating them as separate confirmations double-counts (spec Part XXVII.15).

### I. Validation
**TS-V5:** any trend estimator used as a forecast *drift* must pass TS-V3 (beat zero out of sample). Any trend estimator
used as a *descriptor* (regime labelling, display) must be shown to be one factor, not several: max pairwise correlation
among the trend family ≥ 0.9 → keep one (see ECONOMETRICS §5 VIF results).

### J. APEX integration (M08 Trend, M16 Regime, M20 Forecast)
- Kalman/Holt slope or rolling OLS slope as a forecast drift → **EXCLUDE** (G2; E1).
- Local-level Kalman as a smoother → it is an EMA; no separate module. **INCLUDE-OPTIONAL** only as a display smoother.
- Kalman LLT/MLE → **RESEARCH-ONLY** (offline estimate of noise-to-signal per instrument, e.g. to set an EMA length).
- Baseline engine drift `potMu = 0.5 × SMA(Δclose, 50)` → **REWORK to zero** (G2 shows it is worse than zero; E1 and the
  study found the same for every drift variant).

### K. Sources
Kalman (1960) [PR, search-verified]; Harvey (1989) [EDU, search-verified]; statsmodels UnobservedComponents [DOC, used];
Pine v6 `ta.ema` reference (alpha = 2/(length + 1), length `simple int`) [DOC, opened].

---

## 7. Structural breaks and change points

### A. Concept
A structural break is a date at which the parameters of the data-generating process (mean, variance, regression
coefficients) change. Break tests ask whether such a date exists and where.

### B. Foundation
Chow (1960) Econometrica 28(3):591-605 (known break date) [PR, search-verified]. Brown, Durbin & Evans (1975) JRSS B 37
(CUSUM and CUSUM of squares of recursive residuals; R10 found volume 37 in a publisher reference and treats the one
search result that gave 35 as an error; the first page appears as 149 in most references and 141 in one) [PR,
search-verified]. Andrews (1993) Econometrica 61(4):821-856 (unknown break date, sup-Wald)
[PR, search-verified]. Bai & Perron (1998, 2003) multiple breaks by global least squares; 2003 J. Applied Econometrics
18(1):1-22 [PR, search-verified]. Inclán & Tiao (1994) JASA 89(427):913-923 (ICSS, variance changes) [PR,
search-verified]. Sansó, Aragó & Carrion-i-Silvestre (2004) Revista de Economía Financiera 4:32-52 (pages per the university repository
record, R10) (ICSS is oversized under
kurtosis/conditional heteroskedasticity; κ-corrected statistics) [PR, search-verified]. Diebold & Inoue (2001) J.
Econometrics 105(1):131-159 (long memory and regime switching are easily confused) [PR, search-verified].

### C. Mechanism
Volatility levels shift with macro regimes (tariff shocks, policy cycles, crises), contract and market-structure changes.
But a persistent stationary process also wanders far from its mean for long stretches, and break tests built for iid
data read that wandering as "breaks".

### D. Mathematics
- **Chow (known date k):** F = [(RSS_pooled − RSS₁ − RSS₂)/p] / [(RSS₁ + RSS₂)/(T − 2p)].
- **sup-F (Andrews):** max over k in a trimmed range [0.15T, 0.85T] of the Chow statistic; non-standard critical values.
- **Bai-Perron:** choose m break dates to minimise total SSR = Σ_segments Σ (x_t − x̄_seg)²; exact by dynamic programming
  in O(m T²); m by an information criterion. Here BIC = T ln(SSR/T) + (2m + 1) ln T (m means plus m dates) with a
  20-day minimum segment.
- **ICSS (Inclán-Tiao):** C_k = Σ_{t≤k} ε_t², D_k = C_k/C_T − k/T, statistic max_k √(T/2)|D_k|; 5% asymptotic critical
  value 1.358 (the sup of a Brownian bridge). Valid for iid Gaussian ε only.
- **κ2 correction (Sansó et al.):** G_k = (C_k − (k/T)C_T)/√(T ω̂₄), with ω̂₄ a Bartlett long-run variance of ε_t² − σ̂²;
  robust to fat tails and conditional heteroskedasticity.

### E. Data
Daily realised variance from intraday returns (CME day 18:00-17:00 New York; BTC UTC day), log-transformed; hourly
returns for ICSS.

### F. Implementation
Offline: `t5_breaks.py` (ruptures `Dynp` with an l2 cost = Bai-Perron global SSR minimiser; own ICSS with IT and κ2
statistics; HAC Chow at the pre-specified midpoint; null simulations). Pine: an *online* change detector (e.g. a Page
CUSUM on ln(r²/σ̂²)) is O(1) and feasible, but **not tested here**.

### G. Reliability — results [K1-T5]

Log daily realised variance (CME day 18:00-17:00 New York from 1h returns; BTC UTC day). "Null ≥ obs" = share of
no-break AR(1) paths (fitted φ, same length; 500 paths, BTC 200) in which the same BIC procedure finds at least as many
breaks as in the real series. ICSS on hourly returns.

| Series | days | AR(1) φ of log RV | BIC breaks (dates) | null: ≥ 1 break | null ≥ obs | Chow at midpoint, HAC t (classical t) | OLS-CUSUM iid p (null rejection rate) | ICSS change points IT / κ2 / κ2 wide-bw |
|---|---|---|---|---|---|---|---|---|
| NQ | 274 | 0.578 | 5 (2025-05-02, 06-25, 10-10, 11-25, 2026-01-19) | 82.4 % | 12.4 % | 0.49 (1.07) | < 1e-4 (54.6 %) | 49 / 3 / 3 |
| ES | 274 | 0.621 | 5 (2025-05-13, 06-25, 10-10, 11-25, 2026-01-29) | 89.8 % | 23.6 % | 0.03 (0.07) | < 1e-4 (62.2 %) | 37 / 2 / 2 |
| YM | 274 | 0.560 | 2 (2025-05-13, 2026-02-27) | 78.2 % | 66.8 % | −0.48 (−1.01) | < 1e-4 (52.2 %) | 41 / 2 / 2 |
| RTY | 274 | 0.508 | 3 (2025-04-24, 11-26, 2026-01-29) | 71.4 % | 28.0 % | −0.33 (−0.66) | 0.001 (48.6 %) | 32 / 5 / 0 |
| CL | 197 | 0.655 | 3 (2025-08-12, 2026-01-05, 03-02) | 89.0 % | 51.4 % | **2.09** (4.96) | < 1e-4 (69.2 %) | 10 / 2 / 2 |
| BTC | 3,294 | 0.662 | 8 = cap (2016-12 … 2022-10) | 100 % | 93.5 % | −1.64 (−4.16) | < 1e-4 (83.0 %) | 484 / 50 / 10 |

ICSS size on a no-break null (stationary GARCH(1,1), α = 0.08, β = 0.90, t₅, n = 6,000, 200 paths, nominal 5 %): IT
rejects on **100 %** of paths (mean 32.5 spurious change points); κ2 with the pre-registered Bartlett bandwidth
m = 4(T/100)^{1/4} = 11 rejects on **71.5 %** (mean 5.0); κ2 with a wider bandwidth m = √T = 77 (post-hoc sensitivity)
on **14.0 %** (mean 0.21). Implementation size check on iid data: IT 4.0 % (Gaussian), κ2 2.5 % (t₅), so the code is
right and the over-rejection comes from persistence. The BIC dynamic programme returned exactly the same break dates as
`ruptures.Dynp` on all six series.

Reading:
- **Detected volatility "breaks" are not evidence of regime change on these samples.** A no-break AR(1) with the fitted
  persistence produces at least as many BIC breaks as observed in 12-94 % of paths; only NQ (12.4 %) is even near a 10 %
  tail. Persistence alone explains the segmentations (Diebold & Inoue 2001). The segment means still differ by 4-29×,
  which shows how far a persistent volatility process wanders, not that it switched.
- **OLS-CUSUM and uncorrected ICSS are useless here**: their nominal 5 % tests reject on 49-83 % of no-break paths (CUSUM)
  and 100 % (IT). Even κ2 needs a long bandwidth to approach its nominal size under realistic persistence.
- **The one robust shift is CL**: mean log RV rose by 0.82 (×2.3 in variance) between the halves, HAC t = 2.09, consistent
  with the March-2026 shock bars that E1 kept as genuine. BTC's classical t of −4.2 falls to −1.6 with HAC.
- With κ2 and the wide bandwidth, CME has 0-3 change points per year of hourly data and BTC 10 in nine years: variance
  changes that large are rare; everything else is clustering.
- Scorecard: P16a (BIC ≥ 1 break in every series) **pass 6/6**; P16b (null false-break rate > 20 %) **pass 6/6** (71-100 %);
  P16c (κ2 fewer than IT) **pass 6/6**. The predictions held, and they say that the break tests mostly measure persistence.
- Deviation: run 1 (`t5_breaks_run1.py`, output `out/t5_breaks_run1_partial.txt`) was cut off by the session limit after
  NQ, ES and part of YM; its numbers agree with run 2 to within simulation noise (e.g. NQ null rate 82.8 % vs 82.4 %).
  Run 2 replaced ruptures inside the null loop by the identical O(1)-cost programme and added two labelled post-hoc
  items (OLS-CUSUM, κ2 wide bandwidth).

### H. Failure
- Under persistence (long memory or high AR), break tests calibrated for iid data report spurious breaks (null rows above).
- ICSS without the κ correction is badly oversized on heavy-tailed, clustered returns (IT vs κ2 counts above).
- Break *dates* are estimated with error of days to weeks; any "regime started on date X" label is L4, not L3.
- Retrospective break dating uses the full sample: it is look-ahead by construction and cannot be used as a live signal.

### I. Validation
**TS-V6:** monitoring rule for Phase 6/7: re-estimate calibration surfaces (PoT, clock profile, EWMA decay) when the
κ2-ICSS on the most recent 1,000 bars rejects at 1% *and* the BIC segmentation of log daily RV over the last 120 days
finds a break that a 500-path AR(1) null produces in < 5% of paths. Metric: out-of-sample QLIKE before vs after
recalibration. Pass: recalibration improves QLIKE in ≥ 2/3 of triggered cases.

### J. APEX integration (M01, M09, M21)
- Break tests → **RESEARCH-ONLY** (offline monitoring of parameter stability; schedule for recalibration in M21).
- A retrospective "break date" on the chart → **EXCLUDE** (look-ahead).
- Online CUSUM-type volatility shift alarm → **RESEARCH-ONLY** until tested (it would duplicate the fast/slow EWMA ratio,
  which already reacts to level shifts).

### K. Sources
As in B. ruptures documentation (Dynp, l2 cost) [DOC, used].

---

## 8. Regime shifts: Markov-switching models

### A. Concept
The data are generated by one of K latent regimes (e.g. calm and turbulent), each with its own parameters; the regime
follows a Markov chain with transition matrix P, p_ij = P(s_t = j | s_{t−1} = i).

### B. Foundation
Hamilton (1989), Econometrica 57(2):357-384, doi 10.2307/1912559 [PR, opened via search: full text excerpt including
the filter steps and expected-duration formula 1/(1 − p)]. Statistical jump models with realised-volatility features
give persistent states that are volatility states (Nystrup, Kolm & Lindström 2020) [PR, study-verified].

### C. Mechanism
Markets alternate between calm, liquid conditions and stressed conditions with wider spreads and larger moves. A
2-state model with switching variance captures this; switching means are rarely identified at intraday horizons.

### D. Mathematics
- y_t = μ_{s_t} + σ_{s_t} z_t. Hamilton filter: predicted ξ_{t|t−1} = P' ξ_{t−1|t−1}; with η_t = [f(y_t | s_t = j)]_j,
  filtered ξ_{t|t} = (ξ_{t|t−1} ⊙ η_t) / 1'(ξ_{t|t−1} ⊙ η_t); likelihood contribution 1'(ξ_{t|t−1} ⊙ η_t).
- Expected duration of regime j: 1/(1 − p_jj). One-step variance forecast:
  Var_t(y_{t+1}) = Σ_j π_j (σ_j² + μ_j²) − (Σ_j π_j μ_j)², π = P' ξ_{t|t}.

### E. Data
Returns (daily for BTC, hourly for NQ/ES here).

### F. Implementation
Offline: statsmodels `MarkovRegression(k_regimes=2, switching_variance=True)` fitted on the first half; `filter(params)`
on the full sample gives causal filtered probabilities (`t6_markov.py`). Pine: a 2-state Hamilton filter with fixed
parameters is a handful of scalar operations per bar (feasible); estimation in Pine is not.

### G. Reliability — results [K1-T6]
2-state switching mean and variance, fitted on the first half (returns scaled to unit training SD), filtered (causal)
probabilities on the second half with fixed parameters.

| Series | n | σ² high / low | P(stay) low / high | expected duration low / high (bars) | label switches per 100 OOS bars | corr(P_high, EWMA-var 500-bar percentile) | corr(P_high, ln EWMA var) | OOS 1-step QLIKE MS vs fitted EWMA (DM t) |
|---|---|---|---|---|---|---|---|---|
| BTC daily | 3,294 | 17.1 | 0.858 / 0.865 | 7.0 / 7.4 | 24.6 | 0.49 | 0.57 | 0.511 vs 0.446 (+1.50) |
| NQ 1h | 6,270 | 34.5 | 0.941 / 0.800 | 16.9 / 5.0 | 17.4 | 0.36 | 0.39 | 0.427 vs 0.429 (−0.02) |
| ES 1h | 6,269 | 38.7 | 0.944 / 0.799 | 17.7 / 5.0 | 16.1 | 0.39 | 0.44 | 0.234 vs 0.165 (+1.45) |

Reading:
- The two states are volatility states (variance ratio 17-39; the state means are ≈ 0 and not different in any useful
  way), exactly as atlas 09 and study:quant_regime describe.
- **They are not regimes a chart can use.** The filtered label switches every 4-6 bars (16-25 switches per 100 bars);
  the high state lasts 5 hours on NQ/ES. A single large return flips it.
- The MS variance forecast is never better than a fitted EWMA (DM t −0.02 to +1.50; worse on BTC and ES).
- Its correlation with a smooth volatility percentile is only 0.36-0.49 (0.39-0.57 with log EWMA variance): the MS
  probability is a jumpy, nearly binary transform of the same squared returns.
- Scorecard P17: corr ≥ 0.6 in 3/3 → **fail (0/3)**; MS not better than EWMA in ≥ 2/3 → **pass (3/3)**. The failed half
  of the prediction went against me in an informative way: the MS state is *less* similar to a smooth volatility state
  than I expected, because it is noisier, not because it carries other information (it forecasts no better).

### H. Failure
- Label switching and local optima (multiple starts needed); states can capture outliers rather than regimes.
- Filtered (causal) probabilities lag; smoothed probabilities look clean but use the future.
- The states are volatility states; a continuous volatility estimate carries the same information with fewer parameters.

### I. Validation
**TS-V7:** a Markov-switching regime probability may enter M16 only if it improves out-of-sample log-loss of the
direction-at-H or touch-within-H targets by ≥ 0.25% over the continuous volatility state (fast/slow ratio) — DM HAC,
≥ 2/3 of instruments.

### J. APEX integration (M16 Regime)
Markov switching → **RESEARCH-ONLY** (offline cross-check of volatility-state labels). In Pine → **EXCLUDE** as a separate
regime engine; it duplicates M09's continuous volatility state (consistent with atlas 09 and study:quant_regime).

### K. Sources
Hamilton (1989) [PR, opened]; Nystrup et al. (2020) [PR, study-verified]; statsmodels MarkovRegression [DOC, used].

---

## 9. Seasonality: intraday and weekly

### A. Concept
Deterministic, calendar-linked patterns: time-of-day (exchange opens, data releases, session hand-offs), day-of-week,
funding times (crypto).

### B. Foundation
Andersen & Bollerslev (1997) intraday periodicity and its distortion of GARCH estimates [PR, study-verified]; Engle &
Sokalska (2012) multiplicative daily × diurnal × intraday GARCH [PR, study-verified]; Ederington & Lee (1993) scheduled
announcements drive much of the pattern [PR, study-verified].

### C. Mechanism
Liquidity and information arrival are scheduled: the New York cash open, economic releases at 08:30 ET, the CME
maintenance break, London/Asia hand-offs; crypto funding at 00/08/16 UTC [atlas 09].

### D. Mathematics
Multiplicative model r_t = σ_day · s(τ_t) · z_t with mean of s² over a day equal to 1. Deseasonalise by r_t/s(τ_t);
horizon variance V(H) = σ²_day Σ_{k=1}^{H} s²(τ_{t+k}). Dummy regression y_t = Σ_h β_h 1[hour_t = h] + e_t with a HAC Wald
test of β_h equal across h.

### E. Data
Time stamps converted to exchange/New York time (DST-aware), returns.

### F. Implementation
Offline: `t7_season.py`. Pine: `hour(time, "America/New_York")`, arrays of 24-48 bucket accumulators updated with
`var` (atlas 09 gives the robust estimator: EWMA buckets, floors, renormalisation).

### G. Reliability — results [K1-T7]

| Series | \|r\| hour Wald p | \|r\| hour profile corr (half 1 vs half 2) | peak hour | r-mean hour Wald p | r-mean hour profile corr | r-mean weekday Wald p | \|r\| weekday Wald p |
|---|---|---|---|---|---|---|---|
| NQ 1h | < 1e-10 | 0.91 | 10 NY | 0.84 | −0.31 | 0.0015 | 0.67 |
| ES 1h | < 1e-10 | 0.89 | 10 NY | 0.92 | −0.30 | 0.011 | 0.64 |
| YM 1h | < 1e-10 | 0.92 | 10 NY | 0.91 | +0.07 | 0.063 | 0.74 |
| RTY 1h | < 1e-10 | 0.94 | 10 NY | 0.94 | −0.44 | 0.11 | 0.86 |
| CL 1h | < 1e-10 | 0.86 | 18 NY | 0.46 | −0.21 | 0.57 | 0.64 |
| BTC 1h | < 1e-10 | 0.71 | 14 UTC | 0.019 | +0.39 | 0.44 | < 1e-10 |

Reading:
- Volatility seasonality is large (ES: busiest NY hour ≈ 4.2× the quietest; the NQ ratio of 68 is inflated by a
  sparsely populated maintenance-break hour) and stable across halves on CME (0.86-0.94). It is the single most
  reliable time-series regularity in these data, and it is why the clock wins the volatility horse race.
- BTC's hour profile is less stable (0.71) and its weekday volatility effect is strong (weekends quieter); CME shows no
  weekday volatility effect in this one-year sample.
- **Mean-return seasonality is not real at the hour level:** Wald p 0.46-0.94 on CME, and the hour profiles of mean
  return are uncorrelated or negatively correlated between halves on 5/6 series. BTC's p = 0.019 is one test among 24
  and its profile correlation is 0.39.
- **Weekday mean returns on NQ (p = 0.0015) and ES (p = 0.011):** with 24 tests in this table, NQ survives a Bonferroni
  threshold (0.05/24 = 0.0021) narrowly and ES does not. One year, ~55 weeks per weekday cell, one tariff-shock April:
  this is **unconfirmed** and must not be used as a design input. For completeness: the weekday mean profiles *are*
  positively correlated between halves on the four index futures (0.92, 0.85, 0.84, 0.76; CL 0.26, BTC 0.57), but each
  correlation is over five points and the four indices move together, so this is one weak replication, not four.

Scorecard: P18 ("|r| hour Wald p < 0.001 and half-correlation > 0.8 in 6/6") → **5/6, fail on BTC (0.71)**; "r-mean hour
profile correlation < 0.3 in ≥ 4/6" → **5/6, pass**.

### H. Failure
DST mismatch weeks between New York and London; holidays and early closes (Pine has no holiday calendar); event days
(CPI, FOMC) produce outliers that a mean profile absorbs unless it is robust (median or winsorised buckets).

### I. Validation
Already pre-registered in atlas 09 (VOL-X2). Add **TS-V8:** weekday mean-return effect on NQ/ES must replicate on data
after 2026-04-15 (HAC Wald p < 0.01 with the same sign pattern) before any mention outside the debug panel.

### J. APEX integration (M12 Session, M09 Volatility)
Intraday volatility clock → **INCLUDE-CORE** (M12 computes, M09/M20 consume). Weekday volatility factor →
**INCLUDE-OPTIONAL** (on for crypto; off by default for CME given no effect here). Hour or weekday mean-return effects →
**EXCLUDE**.

### K. Sources
As in B; Pine `hour()` and `time()` references [DOC, opened local mirror].

---

## 10. Trend persistence

*R10 added the A-K structure below. Spec §8.7 lists trend persistence, and the original section was a two-sentence
cross-reference. It collects existing evidence only: no new test was run for it, and every item not backed by a cited
output is marked "not tested here".*

### A. Concept
Do price changes continue (momentum: variance ratio VR > 1), reverse (VR < 1) or neither (random walk: VR = 1) over
chart horizons? And does a measured trend state (slope, efficiency ratio, Hurst) persist into the next window?

### B. Foundation
Variance-ratio test of the random-walk hypothesis, with a heteroskedasticity-robust z* (Lo & MacKinlay 1988)
[PR, unverified in this session: named in atlas 11 §3.8, record not checked]. Hurst exponent through VR(q) ≈ q^{2H−1}
[EDU]. Long memory and regime switching are easily confused (Diebold & Inoue 2001, §7 B) [PR, search-verified].

### C. Mechanism
Order-flow persistence would produce momentum; liquidity provision and bid-ask bounce would produce short-horizon
reversal. On liquid index futures at chart horizons both are small relative to return noise (G below).

### D. Mathematics
- VR(q) = Var(R_q)/(q·Var(r)) ≈ 1 + 2 Σ_{j=1}^{q−1} (1 − j/q) ρ_j, so VR is a weighted sum of return autocorrelations.
  With |ρ₁| < 0.05 on 12/12 series (§3, P4) there is little room for persistence. Robust z* and its estimator are
  given in atlas 11 §3.8.
- Any trend slope (OLS, EMA, Kalman) is a weighted average of past returns (§6 H; atlas 11 §3.10). Persistence of a slope
  over the next H bars is therefore a statement about autocorrelations at lags < L + H.
- Overlapping windows: the effective n is about n/H, so a slope-persistence correlation on 1h data with H = 12 has an SE
  of about 0.06 (§6 G2).

### E. Data
L1 close → L2 returns; robust (heteroskedasticity-consistent) statistics are required because volatility clusters (§5).

### F. Implementation
Offline: VR with robust z* (atlas 11 §3.8; not implemented in this folder). Pine: VR is feasible at O(q) per bar with
rolling sums (atlas 11 §3.8) [atlas]; slopes via `ta.linreg` [DOC, opened]. Neither is recommended as a live signal.

### G. Reliability — existing evidence (assembled by R10; no new test)
- **Variance ratios** [atlas 11 §3.8, R5 output as quoted there]: ES/NQ/RTY/YM VR(4) and VR(12) = 0.857-1.033 at 1-60
  minutes, every robust |z*| ≤ 1.43. **BTC 1h: VR(4) 0.920 (z* −4.09), VR(12) 0.878 (−3.38)**, a significant
  short-horizon mean reversion over 2017-2025. GC 1-minute reversion is a data artefact (atlas 11 §3.7-3.8).
- **Trend labels do not persist** [study:quant_regime, as quoted in atlas 11 §0 and §3.8; not opened by R10]: the
  next-window correlation of the efficiency ratio is −0.04 … +0.01 and of rolling Hurst −0.08 … +0.01 on 23 series.
- **Slope persistence in this folder** [K1-T4, §6 G2]: the correlation between the slope at t and the realised slope over
  the next 12 bars has median −0.04 (Kalman), range −0.23 … +0.08. RTY 1h and the 20-bar OLS slope on NQ/ES 1h are
  2.5-3.5 SE below zero: a weak hint of reversal, not tested further (L5 hypothesis).
- **Direction forecasts**: AR/ARMA OOS R² ≤ 0 on 12/12 (§4, P7); trend estimators beat the random walk on 0/12 (§6 G2);
  E1: 0 of 99 pre-registered path-forecast tests pass; E15: 0/12 for every model against ZERO and TREND at H = 20 and 60
  [APEX experiments].
- **Redundancy**: the 22 trend/momentum features of E9 hold about 2.6 effective dimensions (participation ratio
  2.51-2.75 on 15 datasets) [E9].

### H. Failure
- Rolling VR, Hurst or efficiency ratio used as a live regime switch: the next-window correlation is ≈ 0 (G).
- The homoskedastic VR z over-rejects under GARCH-type clustering (atlas 11 §3.8, quoting study:quant_regime).
- Overlapping windows inflate the apparent significance of slope persistence (effective n ≈ n/H).
- Data artefacts (GC 1-minute prints) create spurious mean reversion.

### I. Validation
Not tested here. The pre-registered route is atlas 11 §3.8's experiment: per instrument, the bootstrap CI of VR(H) for
H ∈ {12, 30, 60} must lie in [0.9, 1.1] for index futures; for BTC 1h a reversion-adjusted touch surface must beat the
standard one by ≥ 0.5 % OOS log loss to be kept. The 1h index slope-reversal hint (G) would need its own pre-registered
test before any use (not tested here).

### J. APEX integration (M08 Trend, M16 Regime, M17 DOL Ranking, M20 Forecast)
- Trend persistence as a forecast drift or as a live regime-switch input → **EXCLUDE** (G; consistent with §6 J).
- VR as an offline per-instrument check of √H scaling and of the "no drift term" assumption of the touch surface →
  **RESEARCH-ONLY** (atlas 11 §3.8).
- BTC 1h short-horizon reversion → **RESEARCH-ONLY** candidate for a reversion-adjusted surface, pending the atlas 11
  §3.8 test (not tested here).
- At most one trend descriptor in the feature registry (TS-V5; ECONOMETRICS §5).

### K. Sources
atlas 11 §0 (fact 1), §3.7, §3.8, §3.10 [atlas]; study:quant_regime [study, as quoted in atlas 11]; Lo & MacKinlay
(1988) [PR, unverified]; Diebold & Inoue (2001) [PR, search-verified]; E1, E9, E15 [APEX experiments]; §3, §4 and §6 G2
of this document [K1-T2, T4].

---

## 11. Conclusions for APEX: which tools in Pine, which offline

| Tool | Pine v6 form | Feasible? | Decision | Module(s) | Evidence |
|---|---|---|---|---|---|
| Log returns / stationary transforms | `math.log(close/close[1])`, ATR-normalised distances | yes | **INCLUDE-CORE** (design rule) | M02, M15 | L2; T1 |
| ADF / KPSS / PP | matrix regression per bar | costly, useless live | **RESEARCH-ONLY** | offline | T1 |
| ACF of returns | `ta.correlation(r, r[k], L)` or EWMA | yes | **EXCLUDE** as signal; **INCLUDE-OPTIONAL** lag-1 as data-quality cue | M01 | T2 |
| Ljung-Box on returns | — | — | **EXCLUDE** (over-rejects under clustering) | — | T2, T0 |
| AR/ARMA/ARIMA mean forecast | fixed coefficients | yes | **EXCLUDE** (OOS R² < 0 everywhere) | — | T2 |
| EWMA variance (custom λ) | `var float` recursion | yes | **INCLUDE-CORE** | M09 | T3 |
| Fast/slow GK+gap level × intraday clock (atlas-09 "GARCH-lite", form E) | `var` arrays of bucket factors, two EWMAs, forward walk with `time(timeframe.period, bars_back = -k)` | yes | **INCLUDE-CORE** (default candidate) | M09, M12, M20, M22 | T3c (post-hoc): beats ATR14 in 34/36 OOS cells, 17 Holm-significant |
| Single-decay GK EWMA × clock | same, one EWMA | yes | **RESEARCH-ONLY** (dominated by the fast/slow form at H ≥ 12) | — | T3b, T3c |
| √(ATR14·ATR100) unit | `ta.atr` | yes | **INCLUDE-CORE** candidate (won 5m YM/RTY at H = 12-30) | M09 | T3c |
| Per-chart unit selection by proper score (QLIKE) | running loss sums per candidate | yes | **INCLUDE-CORE** (atlas-09 scorecard) | M21 | T3c (no single form wins everywhere) |
| Calibrated ATR14 | `ta.atr(14)` × fixed scale | yes | **INCLUDE-CORE** (candidate, fallback, daily+) | M09, M02 | T3: best non-clock forecast |
| Rolling-50 SD of price changes (baseline potSig) | `ta.stdev` | yes | **REWORK** (replace) | M09 | T3 |
| GARCH(1,1) fixed parameters | 3-line recursion | yes | **RESEARCH-ONLY** (raw-return fits integrated; worst at 1h H = 30; no gain over clock models) | — | T3 |
| GARCH/GJR/EGARCH MLE | none | no | **RESEARCH-ONLY** (offline) | offline | T3 |
| FIGARCH / long-memory volatility | truncated fractional filter (hundreds of weights per bar) or extra EWMA levels | costly / yes | **RESEARCH-ONLY** (in-sample AIC better on 6/6 deseasonalised 1h series, d = 0.31-0.54, but by only 6.5-7.5 on NQ/ES; HARCH(1,24,120) worse on 6/6; no OOS test) | offline; informs M09 decay design | T3e |
| Kalman local level | = `ta.ema` | yes | **INCLUDE-OPTIONAL** (display smoother only) | M08/M25 | T4 |
| Kalman LLT / Holt slope as drift | two recursions | yes | **EXCLUDE** | — | T4, E1 |
| Baseline potMu drift | `ta.sma(chg, 50) × 0.5` | yes | **REWORK to 0** | M20 | T4 |
| Chow / Bai-Perron / κ2-ICSS (wide bandwidth) | offline | — | **RESEARCH-ONLY** (recalibration monitor, always against a persistence null) | M21 (offline) | T5 |
| Uncorrected ICSS / OLS-CUSUM as live alarms | O(1) recursions | yes | **EXCLUDE** (reject on 49-100 % of no-break paths) | — | T5 |
| Markov switching | 2-state filter, fixed params | yes | **RESEARCH-ONLY**; **EXCLUDE** in Pine (label flips every 4-6 bars; no forecast gain) | M16 | T6 |
| Hour-of-day volatility clock | `hour(time, tz)` + arrays | yes | **INCLUDE-CORE** | M12 | T7 |
| Weekday vol factor | arrays | yes | **INCLUDE-OPTIONAL** (crypto on) | M12 | T7 |
| Hour/weekday mean-return effects | — | — | **EXCLUDE** | — | T7 |
| Variance ratio (offline check of √H scaling / no-drift surface) | rolling sums, O(q) | yes | **RESEARCH-ONLY** | offline (M17 surface check) | atlas 11 §3.8 (§10, added by R10) |
| Rolling Hurst / VR / efficiency ratio as a live trend-persistence regime label | rolling sums | yes | **EXCLUDE** (next-window correlation ≈ 0) | M16 | atlas 11 §3.8; §10 |

---

## 12. Pre-registered prediction scorecard (from `PREREG.md`)

PREREG SHA-256 `d298efd3…1e8e` re-verified on 2026-11-28 20:38 UTC and 2026-11-30 09:43 UTC (unchanged since 2026-11-28 06:18 UTC). Regression predictions P19-P22
and T1b are scored in ECONOMETRICS §14.

| ID | Prediction (abridged) | Result | Verdict |
|---|---|---|---|
| P1 | log price I(1) pattern (ADF no reject, KPSS reject) on ≥ 10/12 intraday series | 12/12 (KPSS-ct and KPSS-c both) | **pass** |
| P2 | returns: ADF and PP reject 12/12; KPSS no reject ≥ 9/12 | ADF 12/12, PP 12/12; KPSS no reject 12/12 (and 24/24 halves) | **pass** |
| P3 | log daily RV: ADF rejects ≥ 4/6 | 6/6 (KPSS rejects CL, BTC) | **pass** |
| P4 | \|ρ₁(r)\| < 0.05 on ≥ 11/12 | 12/12 (max \|ρ₁\| 0.042, RTY 1h) | **pass** |
| P5 | ρ_k(\|r\|) > 0 and robust t > 2 for k = 1…10 on ≥ 11/12 | 12/12 | **pass** |
| P6 | Ljung-Box Q(20) rejects at least as often as robust Q*(20) | LB rejects 12/12; robust Q* 1/12 (BTC) | **pass** |
| P6b | deseasonalising lowers the daily-lag \|r\| ACF on ≥ 5/6 5m series | 5/6 (CL 5m 0.042 → 0.044 is the exception) | **pass** |
| P7 | AR(p)/ARMA(1,1) OOS R² ≤ 0.5 % on 12/12 | 12/12 for both (all ≤ 0: AR −1.47 % to −0.05 %, ARMA −1.30 % to −0.01 %) | **pass** |
| P8 | 1h GARCH persistence in [0.90, 0.999] for NQ, ES, CL, BTC | integrated (1.0000) on NQ, ES, CL and BTC (and YM, RTY) | **fail** (0/4) |
| P9 | GJR γ > 0, \|t\| > 2 on NQ and ES 1h | γ 0.269 (t 5.7), 0.271 (t 5.6) | **pass** |
| P10 | raw vs deseasonalised 5m persistence differ (exploratory) | raw 1.0000 on 6/6; deseasonalised 0.992-0.998 on 4/6, 1.0000 on CL, GC; α −6 to −42 % | exploratory |
| P11 | 1h H = 1: GARCH ≈ fitted EWMA (\|Δ\| < 0.02) on ≥ 3/4 and both beat roll-50, ATR14, hist. | 0/4; 0/4 (calibrated ATR14 beats both) | **fail** |
| P12 | 5m: a clock model beats every non-clock model at H = 12 and 30 on ≥ 5/6 | 3/6 (ES, YM, RTY lose to ATR14) | **fail** |
| P12b | 1h H = 30: GARCH term structure beats flat fitted EWMA on ≥ 3/4 | 1/4 model scale (3/4 calibrated) | **fail** |
| P13 | synthetic: Kalman (true) best everywhere; MLE within 10 %; best rolling OLS ≥ 10 % worse; Holt within 1 % | 3/4, 3/4, 4/4, 3/4 (failures only in the degenerate random-walk setting, oracle-initialisation artefact) | **fail as stated**; pass in the 3 trend settings |
| P14 | real: no trend estimator beats RW by ≥ 1 %; rolling OLS worse than Kalman; potMu > 1 at H = 60 on ≥ 8/12 | 0/12; 12/12; 12/12 | **pass** |
| P16 | (a) BIC ≥ 1 break everywhere; (b) no-break null rate > 20 %; (c) κ2 < IT | 6/6; 6/6 (71-100 %); 6/6 | **pass** |
| P17 | MS P(high) vs EWMA percentile corr ≥ 0.6 on 3/3; MS not better than EWMA on ≥ 2/3 | 0/3 (0.36-0.49); 3/3 | **fail** (corr), pass (forecast) |
| P18 | \|r\| hour profile Wald p < 0.001 and half-correlation > 0.8 on 6/6; mean-return hour profile half-correlation < 0.3 on ≥ 4/6 | 5/6 (BTC 0.71); 5/6 | **fail** (vol, BTC), pass (mean) |

Every failed prediction is reported with its number; none was re-scored after the fact. (R10: `PREREG.md` says
deviations go in a `RESULTS.md`, which does not exist. They are recorded in §13 item 8 and ECONOMETRICS §14 instead.) The failures share a theme:
I expected textbook daily-data behaviour (GARCH persistence 0.9-0.99, GARCH ≈ EWMA, a mean-reverting term structure),
and intraday futures data do not behave that way until the intraday clock is removed.

---

## 13. Open issues

1. **Causal clock.** T3/T3b/T3c froze a clock learned on the training half. The Pine version must learn it causally
   (expanding or EWMA buckets); TS-V4 must score that version, plus the bucket learning rate and floor (placeholders in
   the §5 F sketch).
2. **Why the clock fails on 5m YM/RTY at H = 12-30** (ATR14·ATR100 wins there) is unexplained; candidates: the six-week
   training clock does not transfer, or DST/holiday weeks in the test block. Per-chart selection covers it operationally.
3. **Short samples.** CME 1h covers one year, CME 5m three months; BTC 1h nine years. All OOS conclusions need the
   fresh-data replications listed (TS-V1 … V8).
4. **GJR asymmetry** is strong on 1h equity indices and reversed on CL; an asymmetric fast-level update in the clock unit
   is a Phase 6 candidate, not tested here.
5. **Persistence nulls for breaks** used AR(1); a long-memory (ARFIMA/HAR) null would be stricter and is not run.
6. **GC 5m** behaves differently (EGARCH best at H = 1, σ²_ε > 0 in the Kalman fit): consistent with the known 1-minute
   artefact; any GC result needs a cleaned feed.
7. **Weekday mean effects on NQ/ES** (p = 0.0015 / 0.011) are unconfirmed (TS-V8).
8. **Run interruptions.** T2, T3 (in-sample block), T5 and T8 were cut off by the session limit in the first attempt and
   resumed with the identical code (resume modes are labelled in the scripts); T4's scoring block crashed and was
   re-scored from saved output. Partial first-run outputs are kept (`*_run1_partial.txt`). On 2026-11-30 the remaining
   blocks were completed: T1 in full; T2 per series (`t2_acf.py SYM:tf,...` → `out/t2_acf_part_*.csv`, merged by
   `t2_merge.py` into `out/t2_acf_merged.csv`, `t2_merged.txt`, `t2_tables.md`; the five CME 1h series were re-run and
   reproduced the first run's numbers to the printed precision); T3 in-sample (`insample2`); T0 split into modes
   (`basic`, `adf`, `rest`) because the single run stalled under machine load (items 1-3 and the n = 1,000 ADF line are
   from the stalled single run, `out/t0_math_checks.txt`; the n = 6,000 ADF line is `out/t0_math_checks_adf.txt`; KPSS
   and items 5-7 are `out/t0_math_checks_rest.txt`); the ADF power check at n = 6,000 uses 100
   rather than 300 simulations, and the seasonality simulation (item 6) was replicated over 20 paths instead of one.
9. **Long memory is not modelled in Pine.** T3e supports a long-memory reading of volatility (FIGARCH d ≈ 0.3-0.5) in
   sample only; the gain is small on NQ/ES, HARCH(1,24,120) was worse than GARCH on 6/6, and R10's re-simulation shows
   that residual periodicity can also hold GARCH at the boundary (G2 item 1), so the reading is a candidate (L4). Whether a three-level (fast/medium/slow) clock unit, or a HAR-type combination of daily/weekly levels,
   beats the two-level form E out of sample is untested (candidate for TS-V4's Phase 6 extension).
10. **EGARCH fits on raw intraday data are unstable** (two optimum types, one outright failure on BTC). Any EGARCH
   benchmark needs multiple starting values; not done here.

---

## 14. Sources (K, consolidated)

Peer-reviewed [PR]:
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *J. Empirical Finance* 4(2-3):115-158, doi 10.1016/S0927-5398(97)00004-2. [study-verified; R10 search-verified the
  record and abstract: intraday periodicity strongly affects the dynamics of high-frequency returns, and filtering it
  out is needed to recover the long-run dependence in volatility]
- Andersen, T. G. & Bollerslev, T. (1998). Answering the skeptics: yes, standard volatility models do provide accurate
  forecasts. *International Economic Review* 39(4):885-905. [opened: abstract and introduction via search result]
- Andrews, D. W. K. (1993). Tests for parameter instability and structural change with unknown change point.
  *Econometrica* 61(4):821-856, doi 10.2307/2951764. [search-verified]
- Bai, J. & Perron, P. (2003). Computation and analysis of multiple structural change models. *J. Applied Econometrics*
  18(1):1-22, doi 10.1002/jae.659. [search-verified, introduction excerpt read]
- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *J. Econometrics* 31(3):307-327.
  [atlas-verified]
- Brown, R. L., Durbin, J. & Evans, J. M. (1975). Techniques for testing the constancy of regression relationships over
  time. *JRSS B* 37(2):149-192. [search-verified; R10 confirmed volume 37 in a publisher reference; first page given
  as 141 in one secondary source]
- Campbell, J. Y. & Thompson, S. B. (2008). Predicting excess stock returns out of sample: can anything beat the
  historical average? *Review of Financial Studies* 21(4):1509. [search-verified]
- Chow, G. C. (1960). Tests of equality between sets of coefficients in two linear regressions. *Econometrica*
  28(3):591-605, doi 10.2307/1910133. [search-verified]
- Cont, R. (2001). Empirical properties of asset returns: stylized facts and statistical issues. *Quantitative Finance*
  1(2):223-236, doi 10.1080/713665670. [search-verified]
- Dickey, D. A. & Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root.
  *JASA* 74(366a):427-431. [search-verified]
- Diebold, F. X. & Inoue, A. (2001). Long memory and regime switching. *J. Econometrics* 105(1):131-159. [search-verified]
- Ding, Z., Granger, C. W. J. & Engle, R. F. (1993). A long memory property of stock market returns and a new model.
  *J. Empirical Finance* 1(1):83-106. [search-verified 2026-11-30: bibliographic record only]
- Engle, R. F. (1982). Autoregressive conditional heteroscedasticity… *Econometrica* 50(4):987-1007. [atlas-verified]
- Engle, R. F. & Sokalska, M. E. (2012). Forecasting intraday volatility in the US equity market: multiplicative
  component GARCH. *J. Financial Econometrics* 10(1):54-83. [study-verified]
- Ederington, L. H. & Lee, J. H. (1993). How markets process information… *J. Finance* 48(4). [study-verified]
- Glosten, L. R., Jagannathan, R. & Runkle, D. E. (1993). On the relation between the expected value and the volatility of
  the nominal excess return on stocks. *J. Finance* 48(5):1779-1801, doi 10.1111/j.1540-6261.1993.tb05128.x. [opened:
  abstract and introduction via search result]
- Granger, C. W. J. & Newbold, P. (1974). Spurious regressions in econometrics. *J. Econometrics* 2(2):111-120.
  [search-verified]
- Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle.
  *Econometrica* 57(2):357-384, doi 10.2307/1912559. [opened: full-text excerpt via search result]
- Hansen, P. R. & Lunde, A. (2005). A forecast comparison of volatility models: does anything beat a GARCH(1,1)?
  *J. Applied Econometrics* 20(7):873-889, doi 10.1002/jae.800. [opened: EconPapers abstract via search result]
- Inclán, C. & Tiao, G. C. (1994). Use of cumulative sums of squares for retrospective detection of changes of variance.
  *JASA* 89(427):913-923. [search-verified]
- Kalman, R. E. (1960). A new approach to linear filtering and prediction problems. *J. Basic Engineering* 82(1):35-45.
  [search-verified]
- Kwiatkowski, D., Phillips, P. C. B., Schmidt, P. & Shin, Y. (1992). Testing the null hypothesis of stationarity
  against the alternative of a unit root. *J. Econometrics* 54(1-3):159-178. [search-verified]
- Lamoureux, C. G. & Lastrapes, W. D. (1990). Persistence in variance, structural change, and the GARCH model. *J. Business
  & Economic Statistics* 8(2):225-234, doi 10.1080/07350015.1990.10509794. [opened 2026-11-30: EconPapers abstract —
  GARCH persistence is overstated when deterministic structural shifts are ignored; daily stock returns and Monte Carlo]
- Ljung, G. M. & Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika* 65(2):297-303.
  [search-verified]
- Lobato, I., Nankervis, J. C. & Savin, N. E. (2001). Testing for autocorrelation using a modified Box-Pierce Q test.
  *International Economic Review* 42(1):187-205, doi 10.1111/1468-2354.00106. [search-verified]
- Nelson, D. B. (1991). Conditional heteroskedasticity in asset returns: a new approach. *Econometrica* 59(2):347-370.
  [search-verified]
- Nystrup, P., Kolm, P. N. & Lindström, E. (2020). Greedy online classification of persistent market states using
  realized intraday volatility features. *J. Financial Data Science* 2(3):25-39, doi 10.3905/jfds.2020.2.3.025.
  [study-verified; R10 search-verified the record]
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *J. Econometrics*
  160(1):246-256. [atlas-verified]
- Phillips, P. C. B. & Perron, P. (1988). Testing for a unit root in time series regression. *Biometrika* 75(2):335-346.
  [search-verified]
- Sansó, A., Aragó, V. & Carrion-i-Silvestre, J. L. (2004). Testing for changes in the unconditional variance of
  financial time series. *Revista de Economía Financiera* 4:32-52. [search-verified; pages corrected from 32-53 by R10
  per the university repository record, which lists the authors as Sansó, Carrion-i-Silvestre, Aragó]

Monographs / educational [EDU]: Harvey, A. C. (1989). *Forecasting, Structural Time Series Models and the Kalman
Filter*. Cambridge University Press. [search-verified]

Official documentation [DOC]: Pine Script v6 reference (local mirror `docsrc/jabez4jc_pinescriptv6`: `reference/ta.md`
for `ta.ema`, `ta.rma`, `ta.stdev`, `ta.variance`, `ta.linreg`, `ta.correlation`; `reference/matrix.md` for `matrix.inv`,
`matrix.pinv`; `writing_scripts/limitations.md` for the 500 ms loop limit, 5,000-bar history buffer and 100,000-element
collections) [opened]. statsmodels 0.15.0, arch 9.0.0, scikit-learn 1.9.1, ruptures 1.1.10 APIs [used].

Network note: `ideas.repec.org` was not reachable from this session (DNS blocked); several records were verified
through search-result excerpts instead, and the web-search credit of one search provider ran out mid-session.

Code and outputs (all in `apex/validation/python/kb/K1_econometrics_ts/`; Python venv
`scratchpad/venv_K1_econometrics_ts`, statsmodels 0.15.0, arch 9.0.0, scipy 1.18.1, numpy 2.5.5, pandas 3.1.1):
`PREREG.md` (+ `out/prereg.sha256`); `kbdata.py` (loader, NW/DM helpers); `t0_math_checks.py` → `out/t0_math_checks*.txt`
(modes basic/adf/rest); `t1_unitroot.py` → `out/t1_unitroot.txt/.csv`; `t2_acf.py` + `t2_merge.py` → `out/t2_*`;
`t3_garch.py` → `out/t3_garch_*.txt`, `t3_race_*.csv`; `t3_summary.py` → `out/t3_summary.txt`; `t3b_range_clock.py`,
`t3c_vol_unit.py` (post-hoc) → `out/t3b_*`, `out/t3c_*`; `t3d_persistence.py`, `t3e_figarch.py` (post-hoc, 2026-11-30)
→ `out/t3d_*`, `out/t3e_*`; `t4_kalman.py`, `t4_score.py` → `out/t4_*`; `t5_breaks.py` → `out/t5_*`; `t6_markov.py` →
`out/t6_*`; `t7_season.py` → `out/t7_*`.

---

## Red-team review (R10)

Independent red team, 2026-12-10. R10 did not write this document. It checked the document against the code and outputs
in `apex/validation/python/kb/K1_econometrics_ts/`, the atlas and experiment reports, and the local Pine v6 docs
mirror. R10's scripts and outputs are in `K1_econometrics_ts/redteam_R10/`:
- `rerun.py` runs the author's scripts unchanged and writes to `out_rerun/`.
- `r10_checks.py` (modes c1-c6) writes to `out_r10/` with seed 20261210. The criteria for C3 and C4 were written into
  its docstring before it was run.

**Verdict: pass with fixes.** The tables reproduce. Two substantive problems were fixed:
1. A defect in the GARCH Pine sketch.
2. A generalisation about the intraday clock and GARCH persistence that a realistic re-simulation contradicts.

No INCLUDE/EXCLUDE decision changed.

### Changes made in this document
1. **Clock and persistence (§0 row 5; §5 G2 title, item 1, item 2, item 4 and reading; §11 FIGARCH row; §13 item 9).**
   - The claim that an ignored clock "lowers persistence … does not create a unit root" held only for the mild 4×
     clock that was simulated.
   - R10 C3 re-simulated with the real NQ 1h hour profile (max/min 53.1) and with a 30× spike:
     - With the real profile, a true persistence of 0.99 was fitted at ≥ 0.999 on 65 % of paths.
     - With the 30× spike, 100 % of paths were fitted at ≥ 0.999, at both 0.95 and 0.99.
     - The pre-specified criterion was met in only 1 of 2 settings.
   - The long-memory explanation is downgraded from "likely" to "candidate". Two omitted results from
     `out/t3e_figarch.txt` were added:
     - HARCH(1,24,120) was worse than GARCH(1,1) by +415 to +1,810 AIC on 6 of 6 series.
     - The FIGARCH gain on NQ and ES is only −7.5 and −6.5 AIC.
2. **Holm correction (§0 row 6; §5 G5; §5 J; §11 form-E row).** Of the 19 "significant" cells in T3c (E against
   ATR14), 17 survive a one-sided Holm correction over 36 cells: 13 of 18 on 1h and 4 of 18 on 5m (R10 C4). The result
   is labelled post-hoc and pending TS-V4.
3. **GARCH Pine sketch (§5 F).** The term structure started from σ²_t, which is one bar stale, instead of
   σ²_{t+1} = ω + α r_t² + β σ²_t. It also divided by 1 − φ, although every raw intraday fit has φ = 1.
   - The sketch is corrected and the integrated case is guarded.
   - Evidence, R10 C2 on a simulated GARCH with n = 60,000: the stale start is worse by normalised QLIKE +0.011,
     +0.008 and +0.006 at H = 1, 6 and 30 (DM t +5.6, +10.4, +10.1).
   - A Pine line-wrapping pitfall was avoided: a continuation indented by a multiple of four spaces starts a block
     (writing_scripts/style_guide.md).
4. **Form-E Pine sketch (§5 F).**
   - Added a note on where the sketch departs from atlas-09 TIME-3: it lacks the 25× level-update and 50× ratio caps
     that §5 H itself cites; it normalises the clock by equal weights rather than bar weights; it uses a 0.05 learning
     rate rather than a 40-day memory; and it has no weekday factor.
   - Added a note that T3c's forward clock sum used the buckets of the bars that actually followed, which a live
     forecast cannot know. The resulting optimism was not measured.
5. **QLn floor (§5 G3).** The floor of ≈ 1.27 is the Gaussian value. With unit-variance t₃ shocks it is ≈ 1.99 (R10 C1).
6. **§10 trend persistence.** Spec §8.7 requires this item, but it had no A-K structure. R10 added A-K using only
   existing evidence:
   - atlas 11 §3.8 variance ratios;
   - study:quant_regime, as quoted in the atlas;
   - §6 G2 slope persistence;
   - E1, E9 and E15.

   Untested items are marked "not tested here". Two §11 rows were added.
7. **Cross-references.** §2 J pointed to ECONOMETRICS §9 instead of §10 (cointegration). §6 I pointed to §4 instead of
   §5 (VIF).
8. **Sources (§7 B, §14).**
   - Brown, Durbin & Evans: volume 37 confirmed.
   - Sansó et al.: pages 32-52, not 32-53, per the repository record.
   - Nystrup, Kolm & Lindström (2020): full record with DOI.
   - Andersen & Bollerslev (1997): DOI added. Its abstract supports the periodicity-filtering point.

### What R10 reproduced
- **PREREG hash:** matches `out/prereg.sha256`.
- **T3c:** re-run identical. Same text; QLIKE max difference 0.0; DM t max difference 1.3e-15.
- **T3e:** re-run identical.
- **T3d:** re-run identical except one cell, the BTC deseasonalised full-sample fit.
  - R10 re-run: α 0.075, β 0.916, persistence 0.9912, ν 3.34; deterministic over 3 repeats.
  - Author: 0.078, 0.909, 0.9875.

  The likelihood is flat in this direction. The document now gives 0.988-0.991, and the conclusion is unchanged.
- **Saved outputs** (R10 read the files and compared them with the document):
  - The G3 (1h) and G4 (5m) race tables match `t3_race_1h.csv` and `t3_race_5m.csv`.
  - "DM t −5.7 to −10.9 vs roll-50" and "to −12.8" hold.
  - The α cut of 4.6-7.4×, ν 2.8-3.0 → 3.0-3.6 and profile max/min of 22-84 hold.
  - The T1 tables match `t1_unitroot.txt` and `t1_tables.md`.
- **T1:** re-run end to end. `t1_unitroot.txt` is byte-identical (ADF, KPSS, PP for every series and half), and
  `t1_unitroot.csv` differs by at most 1.5e-9.
  - The T0 values quoted match.
- **Re-derived (C1):**
  - Local-level Kalman steady-state gain: the Riccati iteration equals the closed form at q = 0.01, 0.1, 1 and 10
    (K = 0.0951, 0.2702, 0.6180, 0.9161). The equivalent EMA lengths are 20.0, 6.4, 2.24 and 1.18.
  - ARIMA(0,1,1): θ = −0.382, so 1 + θ = 0.618 = K at q = 1.
  - GARCH V(H): the closed form equals the explicit sum (109.088676).
  - Half-lives: 692.8 and 69.0 bars.
  - EWMA conventions: λ 0.94 gives `ta.ema` 32.33, `ta.rma` 16.67, half-life 11.20. Wilder 14 gives λ 0.9286.
- **Lookahead, by reading the code:**
  - T3 refits with `fit(last_obs=T)` and forecasts at the origin.
  - T3b/T3c take the clock, λ and c² from the training half only.
  - T2 fits AR/ARMA on r[:T] and takes the profile from the first half.
  - T3d/T3e use first-half profiles.

  The only optimism found is the realised forward bucket sequence (change 4).
- **Pine mirror:**
  - `time(timeframe.period, bars_back = -k)` returns the expected timestamp, k up to 500.
  - `hour(time, tz)` accepts IANA names.
  - The 500 ms per-loop limit, the 5,000-bar buffer and 100,000-element collections are confirmed.
  - Comma-separated statements on one line are allowed.
  - `ta.ema` and `ta.rma` take a simple int length; `ta.stdev` and `ta.correlation` take a series int length.

### Residual concerns (not fixed here)
- **Causal clock untested.** T3/T3b/T3c froze a clock learned on the training half and used the realised bucket
  sequence ahead. The Pine form learns the clock causally, has a placeholder learning rate and floor, and has no jump
  cap. TS-V4 must score that version on fresh data before the INCLUDE-CORE label is final.
- **Unexplained persistence.** Deseasonalised CME persistence of ≥ 0.996 is still unexplained. Long memory, level
  shifts and residual periodicity (weekday, event days, DST) are all open. C3 used 20 paths per setting and t₅ shocks.
- **Optimiser sensitivity.** Intraday GARCH parameters depend on the optimiser in the third decimal (BTC) and fail
  outright for EGARCH on raw data. Treat every fitted persistence as ±0.005.
- **Pine sketches not compiled.** Neither the GARCH sketch nor the form-E sketch was compiled. Form E's per-bar
  `clock()` scan inside the H loop is O(48·H) and was not timed.
- **Short samples.** CME 5m covers three months; CME 1h covers one year.
- **GC 1-minute artefact.** Every GC result is affected by it.
- **§10 not re-run.** §10 rests on atlas and study evidence that R10 did not re-run. Lo & MacKinlay (1988) remains
  unverified.
- **No `RESULTS.md`.** None exists despite PREREG.
