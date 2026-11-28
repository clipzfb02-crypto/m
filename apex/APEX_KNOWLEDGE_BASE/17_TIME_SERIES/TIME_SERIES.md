# 17 · Time-Series Analysis

APEX ∞ knowledge base, folder 17. Role: R5 econometrician / time-series analyst. Key: `K1_econometrics_ts`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md`, Part V §8.7 and Part VII (§13 regimes, §13.2 transitions, §14 sessions).
Companion document: `16_ECONOMETRICS/ECONOMETRICS.md` (regression, diagnostics, HAC, regularisation, forecast-evaluation tests).
Written 2026-11-28. Every number in this document marked **[K1-Tn]** was computed in this session by the code in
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
| 1 | Are prices stationary? | ⟦PENDING:T1summary⟧ | [K1-T1] |
| 2 | Do returns have linear memory a chart could exploit? | No. Lag-1 ACF of returns is within ±0.045 on all 12 intraday series; once the standard error is made robust to volatility clustering, 0-1 of the first 20 lags is significant per series; AR(p)/ARMA(1,1) out-of-sample R² is negative (−1.5% to 0.0%) on every series. | [K1-T2] |
| 3 | Does volatility cluster? | Yes, strongly. ACF of \|r\| at lag 1 is 0.20-0.28 (1h) ⟦PENDING:T2abs5m⟧, robustly significant at every lag 1-10 on every series, still 0.07-0.20 at lag 20. | [K1-T2] |
| 4 | Does the standard Ljung-Box test tell the truth on returns? | No. Under volatility clustering it over-rejects: on 1h CME, Ljung-Box Q(20) "finds" autocorrelation in 5/5 series, the robust portmanteau in 0/5. Simulated GARCH with zero linear autocorrelation: ⟦PENDING:T0lb⟧. | [K1-T2, T0] |
| 5 | What does GARCH(1,1) look like on intraday futures? | On raw 1h CME returns it sits on the integrated boundary (α ≈ 0.33-0.41, β ≈ 0.59-0.67, α + β = 1.000) with Student-t ν ≈ 2.9. That is a misspecification signature of the deterministic intraday volatility pattern, reproduced in simulation ⟦PENDING:T0season⟧. | [K1-T3, T0] |
| 6 | Which volatility forecast wins out of sample? | Models that divide out the intraday clock win by a wide margin at short horizons. On 1h at H = 1 the clock models cut normalised QLIKE by ~13-15% vs every non-clock model (DM t −5 to −8). Without a clock, calibrated ATR14 ≈ GARCH(1,1) > EWMA > rolling-50 SD > historical. Post-hoc: a Garman-Klass (range) EWMA × clock is best at H = 1 on all 11 intraday sets. | [K1-T3, T3b] |
| 7 | Does the baseline engine's volatility unit (rolling 50-bar SD of price changes) hold up? | It is one of the weakest forecasts tested: worse than calibrated EWMA, ATR14, GARCH and every clock model at every horizon on 1h and 5m. | [K1-T3] |
| 8 | Does a Kalman local-linear-trend slope estimate trend better than a rolling regression slope? | ⟦PENDING:T4summary⟧ | [K1-T4] |
| 9 | Are there structural breaks in volatility? | ⟦PENDING:T5summary⟧ | [K1-T5] |
| 10 | Do Markov-switching regimes add anything? | ⟦PENDING:T6summary⟧ | [K1-T6] |
| 11 | Seasonality? | Hour-of-day volatility is huge and stable (Wald p ≈ 0, half-to-half profile correlation 0.86-0.94 on CME, 0.71 on BTC). Hour-of-day *mean* returns are not significant and flip sign between halves on 5/6 series. | [K1-T7] |

**What APEX should do** (details in §11):
- INCLUDE-CORE in Pine: a range-based EWMA variance divided by an intraday clock (time-of-day factor) as the volatility
  unit and horizon variance; calibrated ATR14 as the fallback; returns, never price levels, for every statistical feature.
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
  gives |t| > 1.96 in ⟦PENDING:T1b_lv⟧ of cases (median R² ⟦PENDING:T1b_r2⟧, median Durbin-Watson ⟦PENDING:T1b_dw⟧);
  in first differences the rate is ⟦PENDING:T1b_d⟧ (the nominal 5%). Newey-West HAC(12) SEs do not repair it
  (⟦PENDING:T1b_hac⟧ rejection) because the problem is non-stationarity, not mis-measured variance.
- **Power** [K1-T0]: ⟦PENDING:T0adf⟧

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
⟦PENDING:T1table⟧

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
- Cointegration between instruments (e.g. NQ-ES spread) → **RESEARCH-ONLY**; see ECONOMETRICS §9 for results.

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
  Watson ≈ 2/H [K1-T0 check: ⟦PENDING:T0ovl⟧]. Any test on overlapping H-bar outcomes must use HAC SEs with lag ≥ H − 1.
- **Online (Pine) EWMA autocorrelation:** c_k ← c_k + α(x_t x_{t−k} − c_k), v ← v + α(x_t² − v), ρ̂_k = c_k / v [atlas 11 §3.7].

### E. Data
Close (returns), optionally high/low for range-based volatility proxies.

### F. Implementation
Offline: `t2_acf.py` (robust SE, LB, Q*, PACF, deseasonalised ACF, AR/ARMA). Pine: `ta.correlation(x, x[k], L)` gives a
rolling Pearson ACF [DOC: reference/ta.md, opened]; the EWMA form above is O(1) with `var float`.

### G. Reliability — results [K1-T2]
Returns (r):

⟦PENDING:T2tableR⟧

Absolute returns (|r|):

⟦PENDING:T2tableA⟧

Reading:
- **Returns have no exploitable linear memory.** ⟦PENDING:T2readR⟧
- **Ljung-Box over-rejects.** Standard Q(20) rejects on ⟦PENDING:T2lbcount⟧; the robust Q*(20) on ⟦PENDING:T2qcount⟧.
  The difference is volatility clustering, not predictability. Simulation with zero linear autocorrelation
  (GARCH(1,1) α = 0.10, β = 0.88, t4 innovations, n = 6,000, 300 paths) confirms it: ⟦PENDING:T0lb⟧.
- **Volatility clusters everywhere.** ρ(|r|) is positive and robustly significant at all lags 1-10 on
  ⟦PENDING:T2abscount⟧ series, and still ≥ 0.06 at lag 20.
- **Intraday seasonality dominates the long lags of |r| on 5m.** ⟦PENDING:T2season⟧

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
⟦PENDING:T2tableAR⟧

Every AR and ARMA forecast is worse than predicting zero. AIC chose p = 7-9 on the 1h index futures in most refits: in-
sample criteria happily fit noise that does not survive out of sample. This replicates the study's conclusion that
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
  - Verified numerically against arch's analytic forecast: ⟦PENDING:T0garch⟧ [K1-T0].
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
  The QLIKE-optimal constant scale for a forecast F is c² = mean(RV/F) (closed form; verified numerically:
  ⟦PENDING:T0qlike⟧ [K1-T0]). Any fixed-unit estimator (ATR, rolling SD) is calibrated this way on the training block.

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
  h := na(h) ? r * r : omega + alpha * nz(r[1] * r[1]) + beta * nz(h[1], r * r)
  // H-step cumulative variance from the term structure
  float phi = alpha + beta
  float vbar = omega / (1 - phi)
  float vH = H * vbar + (h - vbar) * (1 - math.pow(phi, H)) / (1 - phi)
  ```
  Functions used are documented in the local Pine v6 reference (`math.log`, `math.pow`, `nz`, `na`, `var`) [DOC, opened].
  GARCH maximum-likelihood estimation in Pine is **not feasible** in a robust way (no optimiser; a grid search over
  (α, β) on every bar would hit the 500 ms loop limit on long histories [DOC: writing_scripts/limitations.md, opened]).

### G. Reliability — results [K1-T3]

**G1. In-sample fits (Student-t, unit-variance scaling).**

⟦PENDING:T3insample⟧

**G2. Why 1h GARCH looks integrated: the intraday clock.** ⟦PENDING:T3seasonexplain⟧

**G3. Out-of-sample horse race, 1-hour (origins = every bar of the second half; expanding refits; normalised QLIKE,
lower is better; "cal" = scaled by the training QLIKE-optimal constant).**

⟦PENDING:T3race1h⟧

**G4. Out-of-sample horse race, 5-minute (target: next-H-bar realised variance from 1-minute returns).**

⟦PENDING:T3race5m⟧

**G5. Post-hoc: range-based EWMA × clock** (written after G4 was seen; exploratory, not a pre-registered test).

⟦PENDING:T3b⟧

**Scorecard of the pre-registered predictions:** ⟦PENDING:T3score⟧

### H. Failure
- **Seasonality misspecification:** fitting GARCH to raw intraday returns produces α ≈ 0.3-0.4 and α + β = 1, because
  the model uses its shock term to chase the deterministic daily cycle. Forecasts then over-react.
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
- **INCLUDE-CORE:** range-based (Garman-Klass + gap) EWMA variance, deseasonalised by the intraday clock, as the volatility
  unit and the horizon variance V(H) = L_t Σ_k s(τ_{t+k}); the fast/slow level pair with mean reversion (atlas 09
  "GARCH-lite") gives a GARCH-like term structure without MLE. Calibrated ATR14 stays as the fallback unit and for
  daily/weekly charts.
- **REWORK:** the baseline engine's `potSig = ta.stdev(ta.change(close), potLen=50)` is the rolling-50 family, which ranks
  near the bottom in every OOS comparison here. Replace it with the clock-deseasonalised range EWMA (and drop `potMu`,
  see §6 and ECONOMETRICS §3).
- **RESEARCH-ONLY:** GARCH/GJR/EGARCH estimation (offline benchmark and calibration of the fast/slow decay rates).
  Asymmetry: GJR γ is positive and significant on 1h equity indices (G1); an asymmetric update is a candidate for a
  Phase 6 test, not a default.
- **EXCLUDE:** GARCH MLE in Pine; uncalibrated GARCH on raw intraday returns.

### K. Sources
See B; arch package documentation (model API) [DOC, used]; Pine v6 reference and limitations pages [DOC, opened];
atlas 09 §"Volatility clustering" and §"Intraday volatility clock" for the GARCH-lite and clock design [atlas].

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
  update b_t = b_{t−1} + β*(ℓ_t − ℓ_{t−1} − b_{t−1}) = b_{t−1} + β*α v_t, so β*α = k₂. Verified numerically: ⟦PENDING:T4holt⟧.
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

⟦PENDING:T4synth⟧

**G2. Real data, out of sample (LLT and local level fitted by MLE on the first half, filtered states on the second half).**

⟦PENDING:T4real⟧

### H. Failure
- When the signal-to-noise ratio is high (price-like data), the filter's level is just the last price and its slope is
  a long average of returns: the "trend" it reports carries no forecast information beyond the in-sample mean drift.
- MLE of σ²_ζ often hits zero (a fixed slope); the filter then extrapolates the training-period drift forever.
- Any slope (Kalman, OLS, EMA) is the same object: a weighted average of past returns [atlas 11 §3.10 gives the OLS
  identity b = Σ w_j Δy_j]. Treating them as separate confirmations double-counts (spec Part XXVII.15).

### I. Validation
**TS-V5:** any trend estimator used as a forecast *drift* must pass TS-V3 (beat zero out of sample). Any trend estimator
used as a *descriptor* (regime labelling, display) must be shown to be one factor, not several: max pairwise correlation
among the trend family ≥ 0.9 → keep one (see ECONOMETRICS §4 VIF results).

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
Chow (1960) Econometrica 28(3):591-605 (known break date) [PR, search-verified]. Brown, Durbin & Evans (1975) JRSS B
(CUSUM and CUSUM of squares of recursive residuals; volume given as 37 in most citations, 35 in one search result —
discrepancy unresolved) [PR, search-verified]. Andrews (1993) Econometrica 61(4):821-856 (unknown break date, sup-Wald)
[PR, search-verified]. Bai & Perron (1998, 2003) multiple breaks by global least squares; 2003 J. Applied Econometrics
18(1):1-22 [PR, search-verified]. Inclán & Tiao (1994) JASA 89(427):913-923 (ICSS, variance changes) [PR,
search-verified]. Sansó, Aragó & Carrion (2004) Revista de Economía Financiera 4:32-53 (ICSS is oversized under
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

⟦PENDING:T5table⟧

⟦PENDING:T5read⟧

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
⟦PENDING:T6table⟧

⟦PENDING:T6read⟧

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
  this is **unconfirmed** and must not be used as a design input.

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

## 10. Trend persistence (cross-reference)

Variance ratios, Hurst exponents and their failure as live regime labels are covered in atlas 11 §3.8 and
study:quant_regime (VR ≈ 1 at chart horizons for index futures; rolling Hurst has ≈ 0 next-window correlation). This
session adds one measurement: the correlation between the slope estimated at t and the realised slope over the next H
bars (§6 G2, column "corr").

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
| Range (GK + gap) EWMA × intraday clock | `var` arrays of bucket factors + recursion | yes | **INCLUDE-CORE** | M09, M12, M20 | T3, T3b, atlas 09 |
| Calibrated ATR14 | `ta.atr(14)` × fixed scale | yes | **INCLUDE-CORE** fallback | M09, M02 | T3 |
| Rolling-50 SD of price changes (baseline potSig) | `ta.stdev` | yes | **REWORK** (replace) | M09 | T3 |
| GARCH(1,1) fixed parameters | 3-line recursion | yes | **RESEARCH-ONLY** (no gain over clock models) | — | T3 |
| GARCH/GJR/EGARCH MLE | none | no | **RESEARCH-ONLY** (offline) | offline | T3 |
| Kalman local level | = `ta.ema` | yes | **INCLUDE-OPTIONAL** (display smoother only) | M08/M25 | T4 |
| Kalman LLT / Holt slope as drift | two recursions | yes | **EXCLUDE** | — | T4, E1 |
| Baseline potMu drift | `ta.sma(chg, 50) × 0.5` | yes | **REWORK to 0** | M20 | T4 |
| Chow / Bai-Perron / ICSS | offline | — | **RESEARCH-ONLY** (recalibration monitor) | M21 (offline) | T5 |
| Markov switching | 2-state filter, fixed params | yes | **RESEARCH-ONLY**; **EXCLUDE** in Pine | M16 | T6 |
| Hour-of-day volatility clock | `hour(time, tz)` + arrays | yes | **INCLUDE-CORE** | M12 | T7 |
| Weekday vol factor | arrays | yes | **INCLUDE-OPTIONAL** (crypto on) | M12 | T7 |
| Hour/weekday mean-return effects | — | — | **EXCLUDE** | — | T7 |

---

## 12. Pre-registered prediction scorecard (from `PREREG.md`)

⟦PENDING:scorecard⟧

---

## 13. Open issues

⟦PENDING:open⟧

---

## 14. Sources (K, consolidated)

Peer-reviewed [PR]:
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *J. Empirical Finance* 4(2-3):115-158. [study-verified]
- Andersen, T. G. & Bollerslev, T. (1998). Answering the skeptics: yes, standard volatility models do provide accurate
  forecasts. *International Economic Review* 39(4):885-905. [opened: abstract and introduction via search result]
- Andrews, D. W. K. (1993). Tests for parameter instability and structural change with unknown change point.
  *Econometrica* 61(4):821-856, doi 10.2307/2951764. [search-verified]
- Bai, J. & Perron, P. (2003). Computation and analysis of multiple structural change models. *J. Applied Econometrics*
  18(1):1-22, doi 10.1002/jae.659. [search-verified, introduction excerpt read]
- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *J. Econometrics* 31(3):307-327.
  [atlas-verified]
- Brown, R. L., Durbin, J. & Evans, J. M. (1975). Techniques for testing the constancy of regression relationships over
  time. *JRSS B* 37(2):149-192 (volume per common citation; one search result gave 35). [search-verified]
- Campbell, J. Y. & Thompson, S. B. (2008). Predicting excess stock returns out of sample: can anything beat the
  historical average? *Review of Financial Studies* 21(4):1509. [search-verified]
- Chow, G. C. (1960). Tests of equality between sets of coefficients in two linear regressions. *Econometrica*
  28(3):591-605, doi 10.2307/1910133. [search-verified]
- Cont, R. (2001). Empirical properties of asset returns: stylized facts and statistical issues. *Quantitative Finance*
  1(2):223-236, doi 10.1080/713665670. [search-verified]
- Dickey, D. A. & Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root.
  *JASA* 74(366a):427-431. [search-verified]
- Diebold, F. X. & Inoue, A. (2001). Long memory and regime switching. *J. Econometrics* 105(1):131-159. [search-verified]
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
- Ljung, G. M. & Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika* 65(2):297-303.
  [search-verified]
- Lobato, I., Nankervis, J. C. & Savin, N. E. (2001). Testing for autocorrelation using a modified Box-Pierce Q test.
  *International Economic Review* 42(1):187-205, doi 10.1111/1468-2354.00106. [search-verified]
- Nelson, D. B. (1991). Conditional heteroskedasticity in asset returns: a new approach. *Econometrica* 59(2):347-370.
  [search-verified]
- Nystrup, P., Kolm, P. N. & Lindström, E. (2020). *J. Financial Data Science* 2(3). [study-verified]
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *J. Econometrics*
  160(1):246-256. [atlas-verified]
- Phillips, P. C. B. & Perron, P. (1988). Testing for a unit root in time series regression. *Biometrika* 75(2):335-346.
  [search-verified]
- Sansó, A., Aragó, V. & Carrion-i-Silvestre, J. L. (2004). Testing for changes in the unconditional variance of
  financial time series. *Revista de Economía Financiera* 4:32-53. [search-verified]

Monographs / educational [EDU]: Harvey, A. C. (1989). *Forecasting, Structural Time Series Models and the Kalman
Filter*. Cambridge University Press. [search-verified]

Official documentation [DOC]: Pine Script v6 reference (local mirror `docsrc/jabez4jc_pinescriptv6`: `reference/ta.md`
for `ta.ema`, `ta.rma`, `ta.stdev`, `ta.variance`, `ta.linreg`, `ta.correlation`; `reference/matrix.md` for `matrix.inv`,
`matrix.pinv`; `writing_scripts/limitations.md` for the 500 ms loop limit, 5,000-bar history buffer and 100,000-element
collections) [opened]. statsmodels 0.15.0, arch 9.0.0, scikit-learn 1.9.1, ruptures 1.1.10 APIs [used].

Network note: `ideas.repec.org` was not reachable from this session (DNS blocked); several records were verified
through search-result excerpts instead, and the web-search credit of one search provider ran out mid-session.
