# APEX ∞ · Mathematics (canonical)

- **Status:** Phase 4 mathematical specification, written 2026-12-03 by the specification writer (maths). It states every formula APEX ∞ computes: symbols, units, normalisation, edge cases (na, zero, warm-up), the bar at which each value becomes knowable, a worked example recomputed in Python, and the evidence id of every parameter. Part A is the foundations section required by APEX ∞ Part V §8, limited to what APEX uses or rejects.
- **REMOVED by R-106 (user decision 2026-12-16; ARCH §20.2 R-106):** M22 and M23 are not built. B13 (M22 risk: stop, costs, ratios, survival-weighted breaks, tradeability) and B14 (M23 signal: qualified state, persistence, confirmation, ledgers, verdict), with the worked examples that serve only them, are kept for the record and bind nothing. Every other formula stands.
- **Authority:** this document is subordinate to `apex/APEX_ARCHITECTURE.md` (cited "ARCH §n") and to `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (cited "row N", "C-NN"; ARCH's errata to it are "A-NN"). Where I found ARCH or the ledger internally inconsistent or under-specified, I did **not** diverge silently: the point is listed in **Part E · Architecture issues** (AI-1 … AI-17). In the formula sections the ARCH rule is stated as written, and a gap I had to fill is marked **[spec-fill]** with its AI number.
- **Governing specs:** APEX ∞ (`dev-notes/brief/APEX_INFINITY_SPEC.md`) Parts I, V, XIII-XVIII, XXV-XXVII, XXIX; APEX ULTIMATE where not overridden. Control document: `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` (this file absorbs the earlier `MATHEMATICAL_SPECIFICATION.md`).
- **Reproduction:** every worked example is tagged **EX-nn** and recomputed by `apex/APEX_TESTS/math/apex_math_reference.py` (pure-Python formulas using `math` only; numpy only for seeded Monte Carlo cross-checks). Output: `apex/APEX_TESTS/math/apex_math_examples.out.txt`. SHA-256 prefixes at writing: script `06ce60825d77cbff`, output `eced18be193252a5`; after the RT_math additions (EX-19, EX-28, EX-30 extended): script `325b43f3f8a0cbd9`, output `149f5f2b64236fc4`; after the rulings of 2026-12-06 (ARCH §20.2 R-40 block-ring constants in EX-21, R-37 0.42156 in EX-11): script `e6bd2ebcfedbe4d1`, output `2107e1371b8ada0c`. The K4-gate simulation cited in B12.3 is `apex/APEX_TESTS/math/rt_math_gate_sim.py` (output `rt_math_gate_sim.out.txt`). Run with `$SP/apexvenv/bin/python -I apex/APEX_TESTS/math/apex_math_reference.py`. The script's functions are the Python twins that Phase 5 compares Pine debug plots against (BUILD_PLAN S10, S11, S16 acceptance).
- **Verification register** (read 2026-12-03, reconciled 2026-12-05; as ARCH §1.3): E1, E3, E4, E5, E6, E7, E8, E9, E10, E11, E12, E15, E16, E17 are R10-verified with corrections (VC; E10 and E11 on 2026-12-04; E17 by R10 + R10b on 2026-12-04, [P-E17] resolved 2026-12-05, with the corrections noted at each use). Provisional: **[P-E2]**. E14 is VC (R10 2026-12-04; PineTS only, TradingView compile, Bar Replay and realtime alerts NOT RUN) and E13 is VC on DOL v2 but not yet run on APEX, so both flags are cleared; no "non-repainting" wording before VALIDATION_PLAN AC-4/AC-7. Every formula or parameter resting on a pending item carries its flag.
- **Not claimed:** no TradingView compile, Bar Replay, realtime alert or Profiler run; no new experimental result. Every number is quoted from the cited report section or "computed here" from published coefficients by the script above.

---

## 0. Conventions

### 0.1 Time, bars and indexing

| Symbol | Meaning |
|---|---|
| t | the decision bar: the last **confirmed** chart bar. Every engine formula runs inside `if barstate.isconfirmed and dataOK` (ARCH §2 principle 3) |
| O_t, hi_t, lo_t, C_t | open, high, low, close of bar t (hi/lo are written so to keep H free for the horizon) |
| Δ | chart bar duration in ms (`timeframe.in_seconds()·1000`) |
| τ_t = ⌊time_t / Δ⌋ | the timestamp index. Every periodic stride (probe issue, coverage origins, placebo opens, calibration blocks) is keyed on τ, never on `bar_index`, whose origin moves with the loaded history (ARCH principle 6) |
| k | a count of confirmed chart bars (Pine history offset `x[k]`); differences of `bar_index` are reload-stable, absolute values are not |
| H | horizon in chart bars, H ∈ 𝓗 = {20, 40, 60, 80, 100, 120}; Custom adds 5 and 10 (ARCH §17.3; E17 D.1) |
| σ ∈ {+1, −1} | side of a level: +1 above price (buy-side liquidity, BSL), −1 below (SSL). s ∈ {+1, −1}: side of a marker (BUY = +1) |
| 𝒞, 𝒢 | asset class and TF group (§B10.1) |

**Knowable at (KA).** For every quantity, "KA" names the bar at whose close the value is final. A value is never used before its KA bar, and confirmed values never change afterwards. HTF values are read `[1]`-shifted with `lookahead_on`, so the HTF bar j is KA on the first chart bar of HTF bar j + 1 (ARCH §15 rules 2-3; E14 P6, VC in PineTS; TradingView NOT RUN).

### 0.2 Units

| Unit | Definition | Used for |
|---|---|---|
| price | instrument price units | levels, stops, costs c |
| tick | `syminfo.mintick`; tick value TV = `syminfo.mintick × syminfo.pointvalue` | costs (E12 C3) |
| ATR | A_t = ATR14 at t (§B1) | every distance d, every cone residual z, every threshold (row 6, row 7) |
| R | S = abs(C_decision − I), the planned risk | ledger outcomes, CRR, drag (E12 C1; E17 T6) |
| bp | 10⁻⁴ of price | percent-fee symbols |

No formula mixes points, percentages and indicator values without normalisation (spec §22.1). No probability or threshold is ever expressed in points or percent of price: a percent threshold keeps only 21% of 36 futures roots in band, one ATR multiple keeps all of them (row 6).

### 0.3 Edge-case conventions (apply everywhere unless a formula says otherwise)

- **na:** an output whose input is na is na, and carries that input's data-quality state (VALID, NEUTRAL, MISSING, INSUFFICIENT, INVALID, UNAVAILABLE; ARCH §6.3). A gate whose input is not VALID evaluates to NOT-PASSED with that reason. A display shows "n/a: <reason>". No na is ever replaced by 0 or by a constant that creates confidence (spec §22.3; ARCH §7.5). The one tested imputation is the slot ratio 1.0 (F-17).
- **Zero and sign:** A_t ≤ 0 or na makes every ATR-unit quantity INVALID on that bar (no distance, no ranking, no cone append). C_t ≤ 0 makes A/C (the tercile input) INVALID. Denominators that are counts (n, G, n_b) give na at 0.
- **Warm-up:** the thresholds are collected in §B2. A quantity in warm-up is INSUFFICIENT, never 0.
- **Pine numerics:** float64. ⌊x⌉ is Pine `math.round` (nearest, ties up). ⌈x⌉ is `math.ceil`. Integer arithmetic stays below 2⁵³, so it is exact both as int64 and as a double (`time` itself is an int near 1.8·10¹², so Pine ints are wider than 32 bits).
- **Comparisons:** a comparison operator on floats (`<`, `<=`, `>`, `>=`, `==`, `!=`) compares both operands rounded to nine fractional digits (TradingView's documented rule); built-in internals (`ta.*`, `array.binary_search_*`, sorting) compare raw doubles. The Python references default to this rule, and a raw run is the PineTS diagnostic (ARCH §20.2 R-72).

### 0.4 Typed outputs and evidence levels (ARCH §7)

K1 feature score, K2 rank, K3 uncalibrated or research-calibrated model estimate, K4 calibrated probability (only after this chart's gate, §B12.3), R realised rate (always with n and an interval). L1 observed, L2 derived, L3 objectively defined event, L4 model interpretation, L5 never shown as fact. The only code that may print "%" is `f_fmtProb` (K4, R). Every formula below names the type and level of what it produces.

---

## Part A · Foundations (APEX ∞ Part V §8), limited to what APEX uses or rejects

### A1. Returns, price differences and units

- **Definitions.** Simple return r_t = P_t/P_{t−1} − 1; log return ℓ_t = ln(P_t/P_{t−1}). Log returns aggregate by addition over time (ℓ_{t→t+k} = Σℓ), simple returns compound (1 + r_{t→t+k} = Π(1 + r)). ℓ = ln(1 + r) = r − r²/2 + …, so at intraday sizes the two differ by about r²/2 (2·10⁻⁴ at a 2% move).
- **What APEX uses: price differences scaled by an origin-fixed ATR.** z_{s,k} = (C_{s+k} − C_s)/A_s (cone, §B11), d = abs(P − C_t)/A_t (distance, §B1). Reasons:
  1. every tested coefficient is in chart-TF ATR14 units (row 7; E3 B.7; E4 §6.3);
  2. ATR units travel across instruments and price levels, percentages and points do not (row 6);
  3. over a fixed origin normaliser A_s, z is additive in price, which is what the cone needs;
  4. horizons are ≤ 120 bars, where the log/simple distinction is second order.
- **Tick-normalised quantities** are used only for costs (c in ticks, F-56) and the tick grid of levels.
- **Scaling with horizon is never assumed.** The width of the H-bar move grows like H^α with α between 0.39 and 0.77 across 17 datasets (E17 B4), so √H scaling (U1) fails (E1 §8.1), and a 5-bar surface used unrescaled at 60 bars under-predicts touch by 42-45 pp (E17 B2); √H rescaling is not a fix either: √H-rescaled 5-bar bands cover 0.71-0.78 and fail the tercile criterion on 5m/15m/1h, and the √H touch form L1 is 4-6 pp high at H ≤ 20 (E17 Part D item 1 [R10]). Every horizon has its own empirical distribution (§B11) and its own prior cell (§B10).
- **Arithmetic vs geometric averages.** Ledger outcomes are additive R-multiples per trade, so the arithmetic mean net R is the right estimand of expectancy per trade. Geometric growth (Kelly, compounding) is never shown (row 210).
- **Rejected:** percentage thresholds (row 6); v2's σ50 = stdev of 50 close changes as a unit (C-22; KB 17 Q7: below the median of 8-10 volatility forecasts); √H scaling of any surface or band.

### A2. Descriptive statistics and robust standardisation

- **Fat tails make means and SDs unstable.** On CME and BTC returns at 1-60 minutes, SD/(1.4826·MAD) is 1.51-2.15 (normal = 1), the Hill tail index is 2.4-4.6 (the 4th moment may not exist), and BTC 1h excess kurtosis ranges from 7.5 to 115 across calendar years (atlas 11 §3.2, §3.5). Raw 5m excess kurtosis falls from 154-343 to 3.1-6.0 after time-of-day deseasonalisation (atlas 11 §3.3). The CME figures were computed on the unrepaired vendor files, and R10 recomputed only GC (atlas 11 R10), so off-contract prints and unadjusted roll steps may still affect the other roots (YM and RTY have both). The figures justify robust scales qualitatively and are not on-chart constants. The rerun on repaired files is open (`APEX_DATA_LIMITATIONS.md` §5 N19; VALIDATION_PLAN RT-11).
- **What APEX uses:**
  - **ATR (Wilder RMA of true range)** as the scale (§B1). It is an EWMA of a range, robust enough at these sizes and the unit of every coefficient.
  - **Percentile ranks** over a trailing window for the volatility state and the tercile (§B6). Pine's `ta.percentrank(x, L)` = 100·#{i = 1…L : x_{t−i} ≤ x_t}/L counts **previous** values only, so it cannot leak the current bar into its own reference set.
  - **Empirical quantiles** (Hazen, F-38) instead of mean ± k·SD for every range statement. Gaussian ±1.28σ bands over-cover CME by up to 8 pp (E1 §8.1 U4).
  - **Medians** where a typical value is shown: M_{H,g} = median abs(z) (F-41); the placebo geometry uses the median a/A and b/A of the last 30 markers (F-65).
  - **Bounded transforms:** clamp(d, 0.25, 6) inside the prior; clamp(p, 0.01, 0.99) for displayed values (F-50).
- **Robust z** z_rob = (x − median)/(1.4826·MAD), with 1.4826 = 1/Φ⁻¹(0.75) (EX-01): documented, **not used in v1**, because no shipped feature needs a standardised scale beyond ATR units and percentile ranks. Winsorisation is not used (clamps are the bounded transform).
- **Leakage rule:** only trailing windows and rings of already-realised values. No full-sample or expanding normalisation of any learned quantity: expanding (cumulative) state never converges across chart start points (E14 E.3), so every learned quantity lives in a bounded window (ARCH principle 5).
- **Rejected:** kurtosis or skew as displayed features (atlas 11 §3.5: unstable); `ta.dev` (mean absolute deviation) as a robust scale; P² streaming quantiles (atlas 11 §3.4: 9.5-12.3% error on real 5m data).

### A3. Probability

- **Outcome registry.** A probability may refer only to a registered outcome (ARCH §10.1): O1 (displayed target traded through within H), O5 (every probed candidate), O2a (first touch), O6 (cone coverage), O7 (the marker as a trade). Each is a fixed-horizon Bernoulli or a bounded payoff decided at a known bar.
- **Conditional probability and base rates.** Every K3 number is P(outcome | d, lvr, H); its base rate is the zero-drift p₀ (F-28), and climatology is the secondary baseline (atlas 13 §3.3). Every R rate is shown with n and an interval, never alone.
- **Independence fails by construction.** Overlapping H-bar outcomes share one price path: design effects are 4-28 for every-bar first-passage rates (row 174; E5 §7). APEX therefore counts samples in bars or blocks, never raw outcomes (§A8).
- **First passage and the reflection principle.** For a driftless Brownian path with per-bar sd σ₁ (in ATR), P(max over (0, H] ≥ d) = 2Φ(−d/(σ₁√H)) (F-28). σ₁ = 0.625 ATR is the Brownian range constant: E[range of a Brownian bar] = √(8/π)·σ = 1.596·σ, so σ ≈ ATR/1.6 (E4 R4; 1/√(8/π) = 0.6267).
- **Competing risks; joint, marginal and conditional.** Target vs stop vs "neither within H" is a three-outcome race (F-34). Its zero-drift solution is the two-barrier series. (Π↑, Π↓, N) is the joint distribution of the first event by H; Π↑ + N = 1 − Π↓ is the marginal "stop not hit first"; P↑ = Π↑/(Π↑ + Π↓) is the conditional probability of "up first" given "decided within H". "Neither" is reported separately because it is 18-41% at H = 12 (E8 P1c). Bayes' theorem in the form P(A | B) = P(B | A)·P(A)/P(B) is not computed on the chart; the posterior means of §A4 are its only use.
- **Censoring and survival.** Probes are fixed-horizon binaries resolved at exactly t₀ + H even after an early hit (cohort-delayed, E4 BB50c), so no outcome is censored and no survivor bias enters. ETA-given-hit (survivor-biased: 9 bars shown where the truth was 19-25, row 157) is excluded; ETA50 is unconditional (F-35). Position survival N(k) (F-58) is the zero-drift probability that neither barrier is reached by k.
- **Direction is not profitability (spec §8.4).** For a stop at distance b and a target at distance a from the entry, under zero drift the target is hit first with probability b/(a + b) (H → ∞). The gross break-even hit rate is 1/(1 + a/b) = b/(a + b): **the same number**. So E[R_gross] = (b/(a+b))·(a/b) − (a/(a+b))·1 = 0, for any geometry, and the time exit at H does not change it (optional stopping at a bounded time); the O7 same-bar rule (stop first) only adds a small negative bias. Net of costs, the zero-edge expectation is −c/S = −CRR in O7's unit R = S (E16 A.4, E17 T6), and −c/(S + c) = −CRR/(1 + CRR) in E12's unit R = S + c (E12 C1); the two differ by under 0.002 R at CRR 0.03 and by 0.017 R at 0.14 (EX-10; AI-17). This identity is the mathematical reason why every tested geometry rule is negative after costs (E17 T6: no positive net R in any of 32 cells, with the CI below 0 in 22 and the other 10 indistinguishable from 0 [R10b]; E16: before costs every setup ≈ a random entry with the same geometry, except TC_RETEST 1h, which is significantly worse (INVERSE_CONTEXT, E16 R10); E2 C3 −0.086 R [P-E2]), and why a first-passage probability is not a win probability (E17 T3/T6: as a win probability its BSS is −0.30 to −0.39 at H = 5).

### A4. Bayesian reasoning (priors, likelihood, updating, shrinkage)

APEX v1 builds one Bayesian computation (1); the second (2) belongs to a RESEARCH term that v1 does not build (E11 R10). Each specifies its prior, target and update. Neither is called "Bayesian" on the chart.

1. **OE50, the on-chart level learner (F-50), is a Beta-Binomial posterior mean.** Target: the bucket's hit rate for outcome O5 at H. Prior: Beta(m·p̄_b, m·(1 − p̄_b)) with m = 50 pseudo-outcomes centred on the bucket's mean prior p̄_b = E_b/n_b (E4 §6.3). Likelihood: K_b hits in n_b resolved probes. Posterior mean (K_b + m·p̄_b)/(n_b + m); minus the prior mean p̄_b this is exactly
   shift_b = (K_b − E_b)/(m + n_b)
   (EX-18: n 200, K 130, E 120 → 0.0400 both ways). Update: cohort-delayed at t₀ + H; the window is bounded (F-47-F-49), which is the forgetting. Interpretation: m = 50 means "the prior is worth 50 resolved outcomes" as the learner counts them; in **independent** outcomes it is worth 50/deff, with deff = max(1, V/Σp̂(1 − p̂)) the window's design effect (§A8), so its protection shrinks as the chart's deff grows. Measured per-bucket design effects are 1.3-2.1 with sparse probing and 3.8-12.5 in E4's grid design (KB15 §7 G). The constant m = 50 is unchanged; RT-5's m = 50·deff arm tests the alternative (agent 07 D15 and decision 14; MD1 Part 3; VALIDATION_PLAN DEV-68).
2. **The sister-swept term (RESEARCH, not built in v1) would be a normal-normal posterior mean:** β_live = (β_prior/0.04² + β̂/se²)/(1/0.04² + 1/se²), with β_prior = +0.05 logit and prior sd 0.04 (E11 §9.4). E11 R10 found that E11's OOS rows are 40.4% of the sample that discovered the effect (pooled +0.0777 [+0.023, +0.133]: earlier 60% +0.047 [−0.030, +0.125], later 40% +0.138 [+0.058, +0.218]), so C2 is not an independent confirmation and the grade stays weak. The term is built only if C2, re-run unchanged on bars after 2026-04-15, passes (ARCH §21, §22.2).

**Rejected:** Bayesian logistic regression, hierarchical models and regime-specific priors as on-chart learners (E15: no model beats HEUR2; E4 §6.2: regime rows add ≤ 0.3% log loss; C-14: no on-chart directional learner); BB50 (bucket-constant, plateaus at 2.7-3.7 pp CE, E4 §5.4); online isotonic and 10-bin recalibration (worse than the prior in 48/48 comparisons, E4 R4 #2); naive-Bayes lifts, `f_calMult` (a noise multiplier ≥ 10% off 1 for 33-66% of families under the null, row 167), `f_raceAdj` (row 168); gated online Platt (the Phase 6 challenger only, C-06; atlas 11 rank 7 is overridden by C-06).

### A5. Regression

- **Logistic regression is used offline only, to fit the frozen prior.** The RESEARCH cell (F-29) is E3 B.7's pooled in-sample MLE `logit p = a + b1·ln d + b2·(ln d)² + c·lvr` with date-clustered SEs; any future cell goes through ARCH §8.2's export protocol (logistic MLE, leave-one-instrument-out and fresh-period acceptance). Nothing is fitted on the chart.
- **On the chart, the only regression is the calibration slope** (gate clause (d), §B12.3): a two-parameter logistic regression of y on logit p̂, fitted by IRLS on 20 binned sufficient statistics.
- **Quantile information is used non-parametrically.** Quantile regression on the volatility state lowers OOS pinball loss at τ = 0.9 by 5.6-15.3% (KB 16 Q3, 6/6 series), but APEX implements the same conditioning as tercile-conditional empirical quantiles (U3, §B11), which E1 tested and which needs no fitting.
- **Rejected, with evidence:**
  - mean-return regressions (OLS, Huber, ridge, lasso, elastic net, WLS): OOS R² ≤ +0.12% against the zero forecast, 39 of 42 cells negative; cross-validated lasso sets every coefficient to zero on 5/6 series (KB 16 Q1);
  - logistic sign models: OOS log loss worse than the base rate on 6/6 series, AUC 0.475-0.543 (KB 16 Q2);
  - regression-line extension as a path: 7-118% worse than the random walk (E1 §10; row 191); rolling-regression paths 3-42% worse; the Kalman local-trend path ≈ the random walk (PMAE ratios 0.9975-1.065, 0 of 192 tests significant; its slope is effectively frozen on the 10 CME/NQL datasets, interior on BTC_1h and CL_1h, and its deviation from the RW is the extrapolated training-drift slope, E17 T5, R10.3; row 189); no trend estimator beats the random walk at H = 1, 12 or 60 (KB 17 Q8);
  - any regression t-statistic or R² as a displayed "significance" (atlas 11 rank 21).
- **Diagnostics that shaped the design:** overlapping-horizon residuals are autocorrelated by construction (Durbin-Watson 0.166-0.175 for 12-bar sums, theory 2/12; KB 16 Q4), hence block variances (§A8); heteroskedasticity is universal (Breusch-Pagan p < 1e-10 on 6/6), hence ATR units and volatility conditioning; multicollinearity among trend features (VIF 8.6-24.4; E9: 22 features ≈ 2.6 effective dimensions), hence zero trend weight rather than many correlated votes.

### A6. Time series

| Property (evidence) | Consequence in APEX |
|---|---|
| Prices are not stationary (unit-root pattern on 12/12 intraday series); returns are (KB 17 Q1) | every statistical quantity is built on differences (z, d, TR), never on price levels |
| Returns have no exploitable linear memory: lag-1 ACF within ±0.042 on 12/12 series; AR/ARMA OOS R² negative everywhere (KB 17 Q2) | zero drift everywhere (row 96; E1 0/99; ARCH principle 7) |
| Volatility clusters strongly: ACF of abs(r) 0.20-0.35 at lag 1, still 0.12-0.22 at lag 20 (KB 17 Q3) | volatility conditioning of ranges (U3 terciles) and of the reach level (lvr) |
| Volatility mean-reverts: when ATR14 is high relative to ATR100, a target a fixed ATR14 away is reached less often (E3 B.6: lvr −1.36 (1h) / −0.55 (5m)) | lvr enters the RESEARCH prior level; unconditional bands under-cover in low volatility and over-cover in high (E1 §8.1) |
| GARCH(1,1) sits on the integrated boundary α + β ≈ 1 on all raw 1h/5m sets (KB 17 Q5) | no GARCH in Pine (row 104); ATR is an EWMA with α = 1/14 |
| Intraday seasonality of volatility is huge and stable (profile correlation 0.86-0.94 half to half on CME); mean returns by hour are not (KB 17 Q11) | the volatility percentile is deseasonalised on ≤ 1h charts (F-17); the session clause (e′) guards the K4 label (§B12.3); no time-of-day direction term |
| "Breaks" found by BIC segmentation appear as often on no-break simulations (KB 17 Q9) | no break detection; bounded windows forget instead |
| Markov-switching labels flip every 4-6 bars and never beat EWMA (KB 17 Q10); trend/range label persistence equals window mechanics on direction-randomised data (E4 R5) | regime labels are descriptive (§B6), with hysteresis; no logic switches on them |

Pine forms used: Wilder RMA (EWMA, α = 1/n) for ATR14, ATR100, ATR200 and the deseasonalised TR; hysteresis state machines (Hys-B, ER20) for stable labels. **Rejected:** ARIMA mean forecasts, Kalman or regression slopes as drift, GARCH estimation in Pine, rolling Hurst or variance-ratio regime switches, Ljung-Box p-values on raw returns as evidence of predictability (they over-reject on 90.7% of simulated GARCH paths, KB 17 Q4).

### A7. Information theory and scoring

- **Log loss is cross-entropy:** LL = −(1/n)Σ[y ln p + (1 − y) ln(1 − p)]; the surprise of one outcome is −ln p(y). It is the primary offline skill score for model selection (E4 R4, E15; KB 18 §5). Brier = (1/n)Σ(p − y)². Information gain = LL(baseline) − LL(model).
- **On the chart:** no information-theoretic number is displayed. Calibration is monitored with the CITL confidence sequence and slope (§B12.3); the ECE is a Debug readout beside its noise floor (F-54).
- **Mutual information** (copula-KSG, offline, always paired with a rank screen) is a research tool for the feature registry only. **MI with a signed return is never directional evidence**: volatility features carry MI with the signed return because they predict its spread, not its sign (KB 18 §0.4).
- **Signal-to-noise:** I = ½·ln(1 + SNR) nats converts any reported IC or R² into information (KB 18 §5).
- **Rejected as features:** permutation entropy, Lempel-Ziv complexity, ordinal persistence, SampEn, entropy of the binned return distribution, "surprise/shock" scores. Of 528 pre-registered OOS tests, every one fails for both the big-move and the direction target (row 234; KB 18 §0.1). High entropy is not bullish, bearish or "random" (spec §8.8).

### A8. Dependence, significance and practical value

- **Design effect.** For records grouped in G blocks with residual sums E_g and counts N_g, ē = S/n:
  V = G/(G − 1)·Σ_g (E_g − N_g·ē)²,  deff = max(1, V/Σp̂(1 − p̂)),  n_eff = n/deff   **[spec-fill: the max(1, ·) floor, AI-11]**
  (atlas 13 §3.17; E5). Every interval on an overlapping outcome uses n_eff (the Wilson interval is applied to (k/deff, n/deff)).
- **Anytime-valid confidence sequence** (Howard et al. 2021 eq. 14, verified by study B; atlas 13 §3.17):
  u(v) = √((v + ρ)·ln((v + ρ)/(ρ·α²))),  ρ = 10,  α = 0.05 two-sided.
  For a sum S with block variance V, {S/n ± u(V)/n} holds simultaneously over all looks (asymptotically, because V is estimated). This replaces fixed-α re-testing, which produced a false "✓ EDGE" on 13.5% of 288 no-skill paths (row 171). Values: u(10) 11.56, u(100) 30.38, u(1,000) 103.50, u(10,000) 359.35 (EX-19).
- **Materiality.** Statistical significance is not practical value (spec §10.2). APEX's materiality bounds: 5 pp for calibration in the large (gate clause (c)), 2 pp / 0.02 R for verdicts (F-67). The zero-edge cost drag (F-57) is the practical benchmark every R record is compared against.
- **Multiple testing and overfitting control** (Holm, BH, DSR, PBO, block bootstrap, Diebold-Mariano with HAC) are offline validation tools (E5; atlas 11 §3.20-3.24). They decide what enters APEX; none runs on the chart.

---

## Part B · The formulas, in engine order (ARCH §4.2)

Each formula is numbered F-nn. "Type" uses §0.4. "Evidence" gives the id of every parameter.

### B1. M02 Instrument normalisation (units)

**F-01 True range.** TR_t = max(hi_t − lo_t, abs(hi_t − C_{t−1}), abs(lo_t − C_{t−1})); at the first bar (C_{t−1} na) TR = hi − lo (Pine `ta.tr(true)`). Units: price. KA: t. Type L2.

**F-02 ATR family.** Wilder RMA with α = 1/n, seeded by the SMA of the first n values (Pine `ta.rma`; `ta.atr(n)` = `ta.rma(ta.tr(true), n)`):
- A_t = ATR14 (E3, E4, E12, E15, E17: the unit of every coefficient; row 7). Fixed length, no input (ARCH §17.5).
- Ā_t = ATR100 = RMA(TR, 100) (row 8; E3 B.6).
- ATR200 and atrE_t = max(A_t, ATR200_t) for the ejection and re-entry rules only, with atrE_t = A_t while ATR200 is na (bar < 199; v2 L926-930, as built in S3; ARCH §20.2 R-53).
Edge: first valid A at bar 13, Ā at bar 99 (0-based). A ≤ 0 (flat or broken data) → INVALID (§0.3). KA: t. Type L2.

**F-03 Volatility ratio and blended unit.** lvr_t = ln(A_t/Ā_t); u_t = √(A_t·Ā_t). lvr is na until Ā is valid; then the prior cell is NONE (§B10.1). Identity used to avoid unit mixing (C-22): d_u = D/u = d·exp(lvr/2), so a u-distance must never be fed into ATR14 coefficients. EX-05: A 26.667, Ā 22.0 → lvr 0.1924, u 24.221; D = 48 → d 1.800, d_u 1.982. KA: t. Type L2.

**F-04 Distance to a level.** d_i = abs(P_i − C_t)/A_t (ATR units, chart TF, decision close; ARCH §8.1; C-22). d_tk,i = abs(P_i − C_t)/mintick for display. P_i is on the tick grid (`math.round_to_mintick`). Edge: A invalid → d na → candidate not ranked. KA: t. Type L2.

**F-05 Asset class and TF group.** 𝒞 = EQIDX if `syminfo.type == "futures"` and `syminfo.root` ∈ {ES, MES, NQ, MNQ, YM, MYM, RTY, M2K}; ENERGY {CL, MCL}; METALS {GC, MGC, SI} (each root set only for futures: a stock whose root is CL is OTHER, E12 R10 pass 2); CRYPTO if `syminfo.type == "crypto"`; OTHER otherwise (ARCH §8.2). TF group for the prior: "≤ 15 min" (`timeframe.in_seconds() ≤ 900`) or not. Type L1.

### B2. M01 Data integrity and warm-up

**F-06 Integrity flags.** GAP_t = abs(O_t − C_{t−1}) > 4·A_{t−1}; HOLE_t iff the gap [time_close_{t−1}, time_t) minus its overlap with the session template's scheduled breaks (the daily halt and the weekend, F-24) exceeds 4 h. Holidays and early closes are not predicted; their gap is a HOLE only when its unscheduled part exceeds 4 h: a full-day closure is a HOLE, while the CME holiday halt (12:00 CT stop, 17:00 CT reopen: exactly 4.0 h net) and a 13:00 ET equity early close (3.0 h net) are not (ARCH §20.2 R-60). With no template every > 4 h gap is a HOLE (REG DQ-02) (ARCH §20.2 R-25) (ARCH §3.1 M01; E4 §1.0 integrity check uses the same 4·ATR open-gap rule). integInH_t = any GAP/HOLE flag in (t − H, t], over every chart bar, engine bar or not (evaluated in Phase A; ARCH §20.2 R-77) (v1 defines no separate roll flag: Pine has no historical roll marker, so a roll counts only as a GAP; ARCH §12.2 as amended by RT_pine; REGISTRY RI-2). Type L3. KA: t.

**F-07 Warm-up thresholds** (each output is INSUFFICIENT before its threshold):

| Quantity | Valid from | Evidence |
|---|---|---|
| A (ATR14) | bar 13 | Wilder seed |
| Ā (ATR100), lvr | bar 99 | Wilder seed |
| 500-bar percentile of A or A/C (pct_raw, tercile g) | bar ≥ 513 (500 + 14 − 1) | E14 Addendum A |
| pct_ds (≤ 1h charts) | every one of the last 500 engine bars read a TR slot with ≥ 5 sessions; latched (F-17; the earlier "+ 514 bars" reading is withdrawn, ARCH §20.2 R-32) | ARCH §6.3; **AI-5** |
| Draw Score | ring ≥ 100 values, entries only after bar 513 | ARCH §8.4 |
| cone | n_eff ≥ 10 in the current tercile (F-40) | E1 §11.5 |
| K4 | gate clause (a) (§B12.3) | atlas 13 §3.18 |
| markers | all of the above that the Q and V checks read (F-60) | ARCH §12.2 |

Q-data check (ARCH §12.2): `dataOK` ∧ `chart.is_standard` ∧ bar ≥ 513 with Ā and the percentile valid ∧ ¬integInH ∧ cost model not INCOMPLETE. There is no delayed-feed gate (`timenow` exists only in realtime; A-2).

### B3. M03 Market structure geometry (weight 0 in every score)

**F-08 Fractal pivot, leftmost wins** (E7 §E; C-23). Bar i is a swing high of order p if
hi_i > max(hi_{i−p} … hi_{i−1})  and  hi_i ≥ max(hi_{i+1} … hi_{i+p}),
strict on the left, non-strict on the right, so among equal highs the leftmost wins (swing lows mirror with min and reversed inequalities). p = 3 internal, p = 5 swing; HTF rows use p = 3 (v2 `biasLen`) (E7 §E; C-16). KA: bar i + p. **Pine form [spec-fill, AI-14]:** at the confirmation bar t = i + p, `high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)`. This needs no assumption about `ta.pivothigh`'s undocumented tie rule (a post-filter on `ta.pivothigh` cannot restore a pivot it rejected). Edge: na highs inside the window → no pivot. Type L3.

**F-09 Close-rule break.** BOS/CHoCH at bar t when C_t closes beyond the protected reference (v2 `f_structure` L797-820); failed break = on an internal I(3) break, a strict re-close back through the broken level within 5 engine bars (S(5) breaks carry none; ARCH §20.2 R-80); MSS = a raid of a swing then a close through the pre-run swing within 8 bars; EQH/EQL = two swing extremes within 0.10·A (row 23, 26, 27, 30; E7 §E). Structure state s_str ∈ {−1, 0, +1}. KA: t. Type L3 events, L4 state; directional weight 0 (E7 Q6: the state's 20-bar hit rate is 2.1-3.7 pp below the drift baseline).

**F-10 Displacement (attribute only).** Body_t = abs(C_t − O_t), ρ_t = Body_t/(hi_t − lo_t); displacement up if C_t > O_t and [(Body_t ≥ 1.2·A_{t−1} and ρ_t ≥ 0.6) or (two-candle leg: ρ_t, ρ_{t−1} ≥ 0.5, Body_t + Body_{t−1} ≥ 1.8·A_{t−1}, both up)] (v2 L949-956, `dispMult` 1.2; row 28). KA: t. Type L3, weight 0.

### B4. M07 Imbalance geometry (weight 0)

**F-11 FVG.** Bullish FVG at t: lo_t > hi_{t−2} and lo_t − hi_{t−2} ≥ k_f·A_t; bearish: hi_t < lo_{t−2} and lo_{t−2} − hi_t ≥ k_f·A_t. k_f = 0.15 (v2 `fvgMin`, kept) **[spec-fill, AI-15: ARCH does not state k_f; E3 tested ≥ 0.10]**. Bounds [hi_{t−2}, lo_t] (bull), CE = midpoint, formation ATR A_t. As a target: a bullish FVG is a downside target with near edge = top, a bearish FVG an upside target with near edge = bottom (E3 A.0). Mitigation level ∈ {0 none, 1 touch, 2 CE, 3 full}. Same-direction FVGs from consecutive bars merge (void merge, row 79). iFVG: a full close through the far edge inverts the zone (row 81). KA: t (the third bar). Type L3. Evidence: FVG levels behave like random levels at the same distance (row 45, E3 H4a), so type weight is 0.

**F-11b FVG quality (clutter filter, chart FVGs only;** v2 L958-965, L2061-2083; ARCH §17.4; DOL_V2_MIGRATION M022, M105, M129; ARCH §20.2 R-10**).**
- **Bullish chart FVG confirmed at t** (middle candle t−1), with A″ = nz(ATR14_{t−2}, ATR14_t) and ρ_{t−1} = Body_{t−1}/(hi_{t−1} − lo_{t−1}) (0 when the range is 0):
  q = 0.40·min(1, Body_{t−1}/(1.2·A″)) + 0.20·ρ_{t−1} + 0.20·min(1, (lo_t − hi_{t−2})/(0.75·A″)) + 0.20·𝟙[t − bosUpBar ≤ 3].
- **Direction penalty:** q is halved unless C_{t−1} > O_{t−1}. A bearish FVG is mirrored.
- **Gate:** the FVG becomes a candidate iff q ≥ 0.45 (`fvgQMin`, a fixed constant). It is tracked in `imFvg` either way.
- **BOS tracker** (M129): `obSwingH` = the price of the latest chart swing-5 pivot high (M03). BOS_up_t = C_t > `obSwingH`, tested before this bar's pivot update. On a BOS, `bosUpBar` = t and the tracker is set to na. Mirrored for lows.
- **Constants:** 1.2 is `dispMult` (fixed, M026).
- **HTF FVGs** carry their own quality (0.6·min(1, b₁/(1.2·a₁)) + 0.4·ρ₁ on the HTF) as an attribute only, with no gate.
- **Never** in d, rank, pPrior or any probability. Type L3 attribute.

### B5. M04-M06 Candidates, distance band and lifecycle thresholds

**F-12 Candidate eligibility for ranking** (ARCH §8.1, §6.2). Candidate i is Active and rankable at t when
- st_i ∈ {4 Active, 5 Approaching, 6 Touched, 11 Partially consumed} (DOL §8.1, AI-1; ARCH §20.2 R-15), it entered the pool at a bar < t (edge E-5: inserts of bar t enter the lifecycle at t + 1);
- **zones only** (FVG, OB; DOL AI-3; ARCH §20.2 R-1): origin lockout passed: chart zones (t − confBar_i ≥ 3) ∧ (maxAway_i ≥ 1); HTF zones maxAway_i ≥ 1 only. maxAway_i = max over u ∈ (confBar_i, t] of (P_i − lo_u)/A′_u for σ = +1 and (hi_u − P_i)/A′_u for σ = −1, A′_u = A_{u−1}, skipping u with A′_u na or ≤ 0; an HTF zone starts on its arrival bar with that bar's term, floored at 0 (v2 L680-690, L726-730; row 55; DOL Z1-Z2). Point levels have no lockout;
- 0.25 ≤ d_i ≤ 6 (E3 candidate domain; row 147). A retained incumbent outside the band (retention: st ∈ {4, 5, 6, 11} and 0 ≤ d ≤ 6.6, DOL §8.3; ARCH §20.2 R-16) is ranked at d̃.

**F-13 Merge at creation.** A new same-side candidate within 0.10·A_t of a live level merges into it: the outer price is kept (max for BSL, min for SSL) and eqCount += 1 (E6 D.1; row 53; 40.2 / 39.0 / 22.9% of candidates merge on 1h / 15m / 5m). Type L2.

**F-14 Resource rules.** Ejection when d measured in atrE exceeds 15 (abs(P − C_t)/atrE_t > 15); budget trim to 40 pool entries, farthest first, never T₊/T₋, ties: the larger key (kind, keyTk, formT) goes; registry entries evicted farthest-in-atrE first (ARCH §6.1; ARCH §20.2 R-4). These are resource rules, not evidence (E6 B.6 + R10.3: no age at which a level is robustly reached differently; the 1h 5-9 day and 5m 1 day hits are bootstrap-seed knife edges, and none passes against the hour-matched baseline).

**F-14b Price regions (M05, reason codes only, weight 0).** Per side, sort the live levels by distance; open a region at the nearest level and add the next level while (its price − the region's first price)·σ ≤ 0.75·A_t, else open a new region (bounded span, so one region cannot chain without limit). Region attributes: centre = (lo + hi)/2 (DOL §4.3; ARCH §20.2 R-13), primary member = the nearest, span, nMembers, nIndep = number of distinct formT, source mask (ARCH §3.1 M05; row 57) **[spec-fill, AI-15: the span bound is v2's `clusATR` 0.75; ARCH does not state it]**. Rebuilt every bar, ≤ 40 regions in total (implied by the 40-entry pool; ARCH §20.2 R-13), O(P log P). Source families for `RC_CONFLUENCE` (≥ 2): structure {SWING, STF, HTF}, calendar {PD, PW, PM}, session {sessions, OR}, range, imbalance (any zone member).

**F-15 Lifecycle thresholds** (E6 D.1, universal across 5m-1h, VC). Shown for BSL; SSL mirrors. A = A_{t−1} (the previous close), ts = the first bar with hi > P.

| Transition | Condition | Parameter (evidence) | KA |
|---|---|---|---|
| 4/5 → 6 Touched | P − tick ≤ hi_t ≤ P | 1 tick (definition) | t |
| → 7b Swept | hi_ts > P and C_ts > P; GAP flag if O_ts > P | strict trade-through (E3 A.0; row 62) | ts |
| → 8 Rejected | hi_ts > P and C_ts ≤ P; label WP if pen < 0.33·A, else SR, pen = (hi_ts − P)/A | 0.33 (E6 T3: 0.319-0.343; label only) | ts |
| 7b → 9 Reclaimed | first close ≤ P at k = 1 or 2 | N = 3 closes incl. ts (E6 T3) | ts + 1 or + 2 |
| 7b → 10 Accepted | closes > P at k = 0, 1, 2 | K = 3 (E6 C9) | ts + 2 |
| 10 → 9 (FB) / 12 | a close ≤ P within 11 bars after ts + 2, else Consumed | M = 11 (E6 C9) | ≤ ts + 13 |

The intrabar "provisional sweep" (7a) is `…Live` display only: a live breach closes back inside 49-51% of the time (E6 B.4). One event per side per bar in any aggregate (E6 D.3). No transition writes any score.

### B6. M09/M16 Volatility percentile, Hys-B, tercile, shock; M08 ER20

**F-16 Raw volatility percentile** (charts > 1h): π_t = `ta.percentrank(A, 500)` = 100·#{i = 1…500 : A_{t−i} ≤ A_t}/500 (E4 §1.0, §6.1). Valid from bar 513 (`ta.percentrank` returns na if any value in the window is na). Type L2.

**F-17 Deseasonalised percentile pct_ds** (charts ≤ 1h; E4 §1.0 4th definition, §6.1 + R10; C-01). Slots: 30-minute home-zone slots (60-minute on 1h charts), slot index j(t) (ARCH §6.4; BUILD_PLAN S6).
- Per session and slot, store the mean TR of the slot's bars; keep the last 20 sessions per slot (48 × 20 floats).
- m_{j,t} = mean of the stored slot means for j(t) over the last min(n_j, 20) **previous** sessions (the current session excluded; n_j = sessions available).
- ratio_t = TR_t/m_{j(t),t} if n_j ≥ 5 and m > 0, else 1.0 (the one tested imputation, E4; BUILD_PLAN S6; m ≤ 0 → 1.0, ARCH §20.2 R-32). The table is written from the first engine bar (bar 13). With no session template `slotIdx` is na: π = pct_raw, and there are no slot tables (ARCH §20.2 R-28).
- x_t = RMA(ratio, 14); pct_ds,t = `ta.percentrank(x, 500)`.
- WARMUP until every one of the last 500 engine bars read a slot with ≥ 5 sessions, then **latched**; Hys-B is fed π masked to na until then, and π is read only once its 500-bar window holds no na (ARCH §20.2 R-32). **warm = ≥ 5 sessions** (resolved: ARCH §6.3 now uses the 5-session rule, RT_pine, as AI-5 proposed; it said ≥ 20 sessions, which needs more bars than a 5,000- or 10,000-bar chart loads on 1m and 5m). The bar counts this implies are large on short TFs (EX-24, CME 23 h/day): 1m 28,114 bars at 20 sessions (7,414 at 5); 5m 6,034 (1,894); 15m 2,354 (974); 1h 974 (629). **AI-5.**
KA: t. Type L2.

**F-18 Hys-B state machine** (E4 §6.1, `e4lib.classify`; E14 P4 parity, VC in PineTS). Parameters (lo_in, lo_out, hi_in, hi_out, D) = (15, 35, 85, 65, 10); Hys-A = (20, 30, 80, 70, 5) as an input. State st ∈ {C, N, E}, dwell counter dw; updated on confirmed bars only; π na → state and counter hold.
```
if st undefined (first valid π):  st = C if π ≤ lo_in; E if π ≥ hi_in; else N;  dw = 0
elif dw < D:                       dw += 1                 (no transition is evaluated)
else:  N: π ≤ lo_in → C;  π ≥ hi_in → E
       C: π ≥ hi_in → E;  π > lo_out → N
       E: π ≤ lo_in → C;  π < hi_out → N
       on a change dw = 0, else dw += 1
```
Minimum completed run after a switch: D + 1 = 11 bars. EX-16: from N, a 4-bar burst to π = 90 inside the first dwell is ignored; a later run of π = 10 enters C and holds 14 bars. The label gates exactly one thing (no marker in EXPANDED or WARMUP); every quantitative consumer reads the continuous π (E4 §6.1). Type L4 label, L2 percentile.

**F-19 Cone tercile.** ψ_t = `ta.percentrank(A/C, 500)`; g_t = 0 if ψ < 33.33, 1 if ψ < 66.67, else 2 (E1 §11.4; E17 A3). Edge: C ≤ 0 or A invalid → g na (no cone append from that origin). Valid from bar 513. Type L2.

**F-20 Shock.** shock_t = TR_t ≥ 3·A_{t−1}; shockAge = bars since the last shock. The V check fails while shockAge < ⌈H/4⌉ (E17 B3, descriptive: even re-anchored cones under-cover after a shock, −11 pp on 15m and −3 pp on 5m at H = 60, −17 / −9 / −6 / −1 pp on 15m / 5m / 1m / 1h at H = 20; ⌈H/4⌉ is E17 B4 rule 4's suggested minimum window, not a measured duration; E17 VC; row 101). Type L3.

**F-21 ER20 trend state (descriptive, weight 0).** ER_t = abs(C_t − C_{t−20}) / Σ_{i=0}^{19} abs(C_{t−i} − C_{t−i−1}) (0 if the denominator is 0). State from its 500-bar percentile with hysteresis: TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40; else TRANSITION; dwell 5 (E4 R5, §6.5; ledger 3.3) **[spec-fill, AI-15: ARCH M08 does not name thresholds; row 93 also quotes absolute 0.46/0.36]**. Its persistence equals the window mechanics on direction-randomised data (E4 R5), so it is labelled "descriptive". Type L4, weight 0.

### B7. M10 Volume trust (readouts only, weight 0; E10 VC)

**F-22** wFeed = 1.0 (`syminfo.type` "futures"); else 0.4 (`syminfo.volumetype` "tick", or type "forex"); else 0 (type "index", "economic" or "fundamental"); else 0.6 (every other type, including "crypto", "stock", "fund", "dr", "spot", "commodity", "swap", "spread", "option" and unknown). The v6 reference list of types has no "cfd": a CFD with tick volume is caught by `volumetype`, and what broker CFDs and spot metals report is the REG RI-4 user check (E10 G1 as corrected by E10 R10). wV = 0 if Σ_{50} nz(volume) = 0, or volume is constant (stdev over 100 = 0, or ≥ 20 identical values); else wFeed × (0.5 if the zero-volume share over 100 bars > 10% else 1) (E10 G1; ledger 3.10). wV = 0 (INSUFFICIENT, readouts hidden) until bar 99, when both windows are full, and on any bar whose volume is na; the windows use nz(volume) (ARCH §20.2 R-34). Only the order of the wFeed values is supported by E10 (row 12). RVOL_t = volume_t / the median of the slot's last 20 stored values (≥ 10 required; row 108), where each session's occurrence of a slot stores its **mean volume per bar** (ARCH §20.2 R-33); no template → RVOL and THIN na (ARCH §20.2 R-28); THIN_t = RVOL_t ≤ 0.3 (row 109). wV decides whether volume readouts appear and how they are labelled; volume enters no score (E10 Q1-Q4).

### B8. M12 Sessions and calendar; M14 Events

**F-23 Session-membership exactness.** Sessions are defined in home IANA zones (Asia 09:00-13:00 Asia/Tokyo, London 07:00-10:00 Europe/London, NY AM 09:30-12:00 and NY PM 13:30-16:00 America/New_York; E8 D.2, VC; C-24), with boundaries recomputed per day via `timestamp(tz, …)` (DST-correct). A chart bar [time, time_close) straddles a boundary b when time < b < time_close. Bar-open membership is exact iff no bar straddles either boundary (E8 H2a: 0 errors in 148 on-grid cells, exact by construction, so this checks E8's code; wrong on 50-95% otherwise, a rate whose transfer to TradingView depends on the bar anchor; E8 R10.5 #7). For a straddled day the session H/L comes from the R7 lower-TF arrays (ltfTf divides every boundary) and is flagged EXACT; without them it is flagged APPROX. Session H/L is final at the close of the chart bar that contains the session end (E8 D.2.3). Type L1/L3.

**F-24 Break calendar.** Scheduled breaks inside the plan horizon: CME daily halt (17:00-18:00 ET), weekend (Fri 17:00 → Sun 18:00 ET); exchange holidays (row 130) are not predicted in v1 (see below; ARCH §20.2 R-60). A break [B_s, B_e) belongs to the plan iff B_e ≥ time_close_t and B_s < the horizon end (ARCH §20.2 R-26). The horizon end is the open of the time-exit bar (the emission bar + H) in trading time, so a listed break has k_b ≤ H − 1 and its reopen bar is a held bar; a break that starts inside the time-exit bar, or at its close, is not listed (ARCH §20.2 R-66). A break in progress at the decision bar's close (B_s < time_close_t ≤ B_e) belongs with k = 0, N = 1. The rule is inclusive at the decision bar's close, so the halt that starts when bar t closes (after the 16:55 5m or the 16:00 1h bar) is this plan's break, never the next day's (E12 R10.4c: the exclusive rule left 60 of 720 NQ 5m bars unflagged). For a break at time T_b and entry bar open T_e, its bar offset counts trading time: k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉), with D_b = the summed length of the template's scheduled breaks inside [T_e, T_b) (bars held before the break; a break before the entry bar has k_b = 0 and N = 1) **[spec-fill, AI-13; trading time per ARCH §20.2 R-27]**. Holidays and CME early closes are not predicted: the calendar assumes a 17:00 ET halt every weekday (E12 R10.4). An unlisted closure therefore shows no gap risk in advance and is flagged afterwards by HOLE when it exceeds 4 h (F-06). "CME symbols" = `syminfo.type == "futures"` with a CME, CBOT, COMEX or NYMEX prefix (E12 C4 rule 7, R10 pass 2). THIN_WINDOW_t = the decision bar's open lies in 16:00-18:00 ET on CME symbols (E12 A4, C3). Unknown session template → thin multiplier off and gap risk INCOMPLETE (E12 C4.7).

**F-25 Event windows** (manual list, America/New_York, empty by default; E12 C5 + R10, VC; C-25). Tier windows [e − pre, e + post): A-FOMC (5, 120 min), A (5, 45), B (2, 15). A bar [time, time_close) is in the window iff time < e + post ∧ time_close > e − pre. The **POOR part** of a tier-A window is [e − pre, e + 15 min), half-open like every window: an interval [a, b) is POOR iff a < e + 15 min ∧ b > e − pre (ARCH §20.2 R-85); the remainder of a tier-A window and every tier-B window are MARGINAL. Checked on the decision bar t and on the entry bar (FAST: t + 1; BALANCED: t + 1 when deciding at t and t + 2 at emission), whose interval is approximated by [time_close_t, time_close_t + Δ) (ARCH §11.3). An event inside the plan horizon, e ∈ (time_close_t, time_close_t + H·Δ], is MARGINAL. Empty or stale list → "event risk unknown": disclosed, never blocking (ARCH §22.1 Q3). Parsing: a line whose date, time or tier (∉ {A-FOMC, A, B}) does not parse is rejected and counted, never given a default tier; "n read, m rejected" is displayed (ARCH §11.3; E12 R10.4: unknown tiers silently became A and malformed lines were skipped silently). EX-26 (5m bars, FOMC 14:00): [13:55, 14:00) POOR, [14:00, 14:05) POOR, [14:15, 14:20) MARGINAL, [15:55, 16:00) MARGINAL, [16:00, 16:05) clear. Type L1 input, L2 state.

### B9. M13/M18 HTF reads and MTF consensus

**F-26 HTF read.** x^HTF_t = `request.security(sym, f_tfSafe(tf), x[1], lookahead = barmerge.lookahead_on)`: on every chart bar inside HTF bar j it returns HTF bar j − 1's final value (KA: the first chart bar of HTF bar j). New HTF period at t ⇔ the request's own `time[1]` changes (E14 P6: 0/1,634 mismatches vs 1,693/1,699 for `timeframe.change` at 240; VC in PineTS, TradingView NOT RUN). A row with HTF ≤ chart TF is discarded (q_k = 0). A row is stale (q_k = 0) when its age, (time − t1) minus its overlap with the template's scheduled breaks (calendar time without a template), exceeds HTF_AGE·tf with HTF_AGE = 2.0 (ARCH §20.2 R-54, R-82). A leaked read inflates accuracy by 4.8-18.5 pp (E11 §6; row 3), so no other form is allowed.

**F-27 Consensus and effective rows** (E11 §9.2, VC). Rows k (the style's three context TFs) with states s_k ∈ {−1, 0, +1} from confirmed reads, quality q_k ∈ {0, 1}, equal weights:
A_c = s·Σ_k q_k·s_k / Σ_k q_k ∈ [−1, 1] toward the marker side s; undefined when Σq_k = 0 (then no abstention).
n_eff,rows = (Σ q_k)² / Σ_j Σ_k q_j q_k ρ_jk, ρ_kk = 1, priors (top-mid, mid-chart, top-chart) = (0.22, 0.31, 0.06) Day, (0.25, 0.36, 0.08) Scalp. EX-23: n_eff = 9/4.18 = 2.15 (Day), 9/4.38 = 2.05 (Scalp); BUY with rows (−1, −1, −1) gives A_c = −1 (BALANCED abstains, N17), with (−1, −1, 0) −0.667 and (−1, +1, −1) −0.333 (no abstention). λ = 0: A_c enters no score or probability. Type L4 readout.

### B10. M17 Priors, ranking, Approaching, Draw Score, race, ETA

**B10.1 Prior cell** (ARCH §8.2; A-9):
cell(𝒞, TF, H) = RESEARCH if 𝒞 ∈ {EQIDX, ENERGY} ∧ chart TF ≤ 15 min ∧ H = 60 ∧ lvr valid; NONE otherwise. No cell is VALIDATED at launch. The cell is fixed for a run once the warm-up (bar 513) is passed, which is when Draw Score and probe state begin.

**F-28 Fallback prior p₀** (E4 §6.3, R4; row 164): p₀(d, H) = 2·Φ(−d/(σ₁·√H)), σ₁ = 0.625, d in ATR14. **Uncapped** (v2 `f_pot` caps at 0.95; see AI-4). Φ via the v2 Numerical Recipes erfc (fractional error < 1.2e-7; EX-01: max abs(Φ_NR − Φ) = 4.2e-8). p₀ = 0.5 at d = Φ⁻¹(0.75)·σ₁·√H = 0.42156·√H. Edge: d ≤ 0 → 1 (never reached inside the prior: both cells evaluate at d̃ = clamp(d, 0.25, 6), ARCH §8.2 as amended by RT_math, so a retained incumbent at d → 0 cannot put an infinite logit into the DS ring). Accuracy: within 1-6 pp of the leave-stream-out truth before any learning (E4 R4: 4.2-5.9 pp on 1h, 1.2-2.4 on 5m, 0.9-2.5 on BTC). Known biases: the analytic Brownian touch formula over-predicts by +4-6 pp at H ≤ 20 (E17 T2 L1, with a fitted σ̂₁ and a non-strict touch; VC: R10 puts L1's BSS gap to L2 at 0.006-0.030 over H ≤ 20); regime-blind. **As shipped** (σ₁ = 0.625, strict hi/lo touch, every-bar origins, both sides pooled), the mean of p₀ − observed over d ∈ {0.5, 1, 1.5, 2, 3, 4, 5} is −0.3 to −1.8 pp on NQL 1m/5m, ES 5m, CL 5m and BTC 1h at every H ∈ {5, 20, 60, 120}, and −5.1 to −5.8 pp on NQL 1h and ES 1h at H ≥ 20: a small under-prediction, large on CME 1h, where it is concentrated on 00-11 UTC origins (a clock lag of ATR14). The grouped calibration slope at H = 5 is 0.58-0.80 on every real set (too steep) [agent 05 QM1, `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.out.txt` summary; KB15 §3 G]. E17's +4-6 pp comes from E17's scale: the SD of one-bar close changes is 1.16-1.43 × 0.625 on the same seven sets, and re-scoring with it gives +3.7 to +9.2 pp at H = 5 and +2.1 to +10.3 pp at H = 20, against −1.0 to −0.3 and −5.5 to −0.6 pp with 0.625 [agent 05 QM4, `…/checks/qm4_sd_scale_citl.out.txt`]. So it is not a bias of p₀ as shipped. L2. EX-02:

| H | d = 0.5 | 1 | 2 | 4 | p₀ = 0.5 at |
|---|---|---|---|---|---|
| 20 | 0.858 | 0.721 | 0.474 | 0.152 | 1.885 |
| 60 | 0.918 | 0.836 | 0.680 | 0.409 | 3.265 |
| 120 | 0.942 | 0.884 | 0.770 | 0.559 | 4.618 |

Type K3 · L4 ("regime-blind prior", never shown as %).

**F-29 RESEARCH prior** (E3 B.7 5m-like, pooled IS fit with checked OOS transfer; side term set to 0, C-03):
η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr,  d̃ = clamp(d, 0.25, 6),  p_prior = 1/(1 + e^(−η)).
SEs (E3 B.7): 0.037, 0.058, 0.032, 0.045. Monotone on [0.25, 6] because the turning point d* = exp(−β1/(2β2)) = 0.0485 ATR < 0.25 (EX-03), so within a side the rank is the distance order for any lvr. Leave-one-instrument-out level within ±4.3 pp on 6/6 held-out 5m instruments (ECE 0.02-0.05). Never K4 by itself (C-05). EX-03 (d = 0.5 / 1 / 2 / 4): lvr −0.3: 0.914 / 0.848 / 0.712 / 0.481; lvr 0: 0.900 / 0.825 / 0.676 / 0.439 (E3's illustrative row); lvr +0.3: 0.883 / 0.798 / 0.637 / 0.397. Band edges at lvr 0: p(0.25) = 0.935, p(6) = 0.290. Type K3 · L4 ("research-calibrated on CME index/energy futures 5m 2025-26").
**Not used at launch:** the 1h-like curve (β = 1.494, −1.019, −0.259, −1.341; ≈ 78% BTC rows; under-predicts CME 1h by 6.6-10.5 pp; A-9); any curve at H ≠ 60.

**F-30 Ranking (K2).** Within side σ, Active candidates in the band ordered by pPrior descending; because lvr is common to all candidates at a bar and both priors are monotone in d, this is the distance order, nearest first (E3 B.6: distance and lvr move levels but cannot reorder; row 147). Ties: smaller d, then smaller key (ARCH §20.2 R-17). Eligible states {4, 5, 6, 11} (F-12). Rank 1 = T_σ (best target). Display stability: a challenger replaces the incumbent after leading 2 confirmed bars (BALANCED) or 1 (FAST), or immediately when the incumbent dies (row 154). KA: t. Type K2 · L4.

**F-30b Challenger update as a pure function** (ARCH §20.2 R-23; DOL §8.3). The inputs at engine bar t, per side σ, are:
- the incumbent T (or none) and whether it is alive and retained (st ∈ {4, 5, 6, 11}, 0 ≤ d ≤ 6.6);
- the rank-1 eligible candidate c (or none) with pPrior(c);
- the stored challenger key κ and the counter ch;
- n_ch (BALANCED 2, FAST 1).

The rules:
1. **Incumbent gone:** if T is none, removed this bar, or not retained, then T ← c, κ ← none and ch ← 0.
2. **Challenger leads:** else if c ≠ T and pPrior(c) > pPrior(T) + 10⁻⁶, then ch ← (key(c) = κ ? ch + 1 : 1) and κ ← key(c). If ch ≥ n_ch, then T ← c, κ ← none and ch ← 0.
3. **Otherwise** ch ← 0 and κ ← none.

The function has no other state. S10 exports key(c) and pPrior(c) per side so that an offline replay reproduces T exactly.

**F-31 Leading destination.** Side σ leads when T_σ exists and either T_{−σ} does not exist or pPrior(T_σ) > pPrior(T_{−σ}) + 10⁻⁶; equal priors → no leading side (N10) (ARCH §8.3). With one curve on both sides this is "the nearer liquidity in ATR". Its measured content is geometric only: the nearer level is touched first 66-70% of the time, within 2 pp of b/(a + b) (E8 P1c; E3 H1a); toward-nearest **travel** is 49.4-53.0% (E3 H1b). Type L4 description, never a forecast.

**F-32 Approaching (derived state 5).** Approaching(T) ⇔ pPrior(T, H) ≥ 0.5; fallback d ≤ d_app(H) = 0.33·H^0.57 while lvr warms up (E6 T7, D.1; row 70). Thresholds (EX-04):
- RESEARCH at H = 60 crosses 0.5 at d = 3.810 / 3.397 / 3.019 ATR for lvr = −0.3 / 0 / +0.3, so the N11 status text ("needs ≤ x") must be computed live;
- p₀ crosses at 0.42156·√H (1.885 at H = 20; 3.265 at 60; 4.618 at 120);
- d_app(H) = 1.820 / 2.702 / 3.405 / 4.011 / 4.555 / 5.054 at H = 20 … 120. E6 fitted d50 = c·H^β on H ∈ {3, 5, 10, 20} only, so every grid value above 20 is an extrapolation (AI-7).
- **NONE-cell scale on CME 1h** (agent 05 §3 G, derived from QM1; L4, not measured on engine output): at H = 20 the observed 0.5 crossing of the strict touch rate is d ≈ 2.15-2.17 on NQL 1h and ES 1h (interpolated between d = 2 and 3) against p₀'s 1.885. So Approaching there is about 13% stricter in distance than intended (the threshold sits 12-13% below the observed crossing, 1 − 1.885/2.15…2.17, computed here): conservative, fewer Approaching flags, never more. On the 5m sets the observed crossing is 1.83-1.91, within ±3% of 1.885. Ranking (F-30) and the Draw Score (F-33) are order statistics of a function monotone in d̃ and are not affected.
KA: t. Type L4 state; "imminent" sub-flag d ≤ 0.18 (E6 d80 at H = 3), optional.

**F-33 Draw Score (K2 · L4, temporal percentile)** (ARCH §8.4; A-16):
η*_{σ,t} = logit(clamp(pPrior(T_σ), 10⁻⁶, 1 − 10⁻⁶)) at t, the same form in both cells (RESEARCH: equal to η up to rounding; p₀: the logit of an uncapped p₀(d̃, H), d̃ = clamp(d, 0.25, 6), so the logit is finite: p₀ ≤ 0.971 at H = 120; RT_math; ARCH §8.2; ARCH §20.2 R-18);
𝓡 = the ring of η*_{+1,u} and η*_{−1,u} for the bars u ∈ [t − 499, t] (by `bar_index`), u ≥ 513, on which the engine ran and that side had a best target (≤ 1,000 values; a skipped bar's slot is empty), **including bar t** (pushed in step E10 before DS is read) **[spec-fill on the order; window per ARCH §20.2 R-18]**;
DS_σ = ⌊100·#{x ∈ 𝓡 : x ≤ η*_{σ,t}}/#𝓡⌉; "DS —, ranking warms up" while #𝓡 < 100.
DS ∈ [0, 100] (with the current value in 𝓡 the count is ≥ 1, but 100/#𝓡 rounds to 0 once #𝓡 > 200). Ties count as "≤". The ring is emptied when H, the asset class or the TF changes (the chart recomputes). Per-bar computation uses a sorted mirror and `array.binary_search_rightmost` with the equality fix of ARCH §8.4: #{x ≤ v} = i + 1 if the element at i equals v, else i (O(log 1,000)); `binary_search_leftmost` alone is off by one (DOL AI-6; ARCH §20.2 R-18). ⌊·⌉ rounds half up (`math.round`). EX-17 (H = 60, p₀ source, a 400-value deterministic ring): best target at d = 1.0 → DS 87; 1.8 → 73; 3.0 → 52; 5.0 → 18. Meaning: "easier to reach within H, by distance and volatility regime, than DS of every 100 leading targets this chart showed over the last 500 bars"; an order statistic, not an outcome frequency.

**F-34 Zero-drift two-barrier race** (v2 `f_raceH` with μ = 0; E17 T3 F2; ARCH §8.5). For the up target at a ATR and the down target at b ATR, L = a + b, σ₁ = 0.625: The first-touch tilt of ARCH row 18 is tiltUp = P_up/(P_up + P_dn) on T₊ and T₋ (na when a target is missing or the sum is 0; Detailed/Debug only, K3; ARCH §20.2 R-80).
Π(a, b; H) = P(+a reached before −b and within H) = b/L − Σ_{n≥1} [2(−1)^{n+1}/(nπ)]·sin(nπb/L)·exp(−n²π²σ₁²H/(2L²)).
Terms: n_T = 400 if L/(πσ₁)·√(80/H) ≥ 400, else max(12, ⌈L/(πσ₁)·√(80/H)⌉) (the first dropped term has decayed by e^(−40)); result clamped to [0, b/L]. Edge: a ≤ 0 → 1; b ≤ 0 → 0. Outputs P↑ = Π(a,b)/(Π(a,b) + Π(b,a)) and N = 1 − Π(a,b) − Π(b,a) ("neither within H"). Limit H → ∞: b/(a + b).
EX-06: (a, b, H) = (1, 2, 20): Π↑ 0.6591, Π↓ 0.3257, neither 0.0152 (BUILD_PLAN S10 assert "0.659 ± 0.002" holds). Seeded Monte Carlo with 20 sub-steps per bar gives 0.648 / 0.328; with one step per bar 0.600 / 0.331. The series is the continuous-monitoring answer; bars observe highs and lows, which is closer to continuous monitoring than one step per bar. Discrete observation was named as one candidate explanation for F2's measured over-prediction of +4 to +6 pp at short H (E17 T3). **Tested since** (agent 05 §4, QM2): discrete monitoring moves the race by about 1 pp or less (the Gaussian control scored at its own scale; a 64-sub-step simulation moves the (1, 2, 20) race by 0.4 pp, KB15 check Part 3). On seven real sets the shipped race (σ₁ = 0.625) leaves "neither" low by up to 6.2 pp at H = 5-20 (four-bracket means), with each side over-predicted by at most 3.6 pp, and the decided split within 1.7 pp of b/(a + b) at H ≥ 20 [QM2, `…/checks/qm2_race_breakeven.out.txt` summary; agent 05 §0 row 5, §15 D2]. The rest is the fat-tailed shape of short-horizon moves. L2 (control) + L4 (attribution); no formula change. (1.8, 2.1, 60): P↑ = 0.538 = b/(a + b), neither 0.001.
Display only in Detailed/Debug as K3, as the joint triple (Π↑, Π↓, N), which sums to 1: "▲ first ≈0.50 · ▼ first ≈0.28 · neither within 60 bars ≈0.22 est. (distance race, zero drift)". P↑ is shown only in Debug, labelled "of races decided within H". (RT_math pass 2, ARCH §8.5: conditional P↑ printed beside the unconditional N invites the reading Π↓ = 1 − P↑ − N, which is 0.14 where the truth is 0.28 at a = 3.23, b = 5.03, H = 60.) never on markers or alerts, never K4 in v1 (E17 D.2: as a win probability its BSS is −0.30 to −0.39 at H = 5). KA: t (computed on the last bar). Type K3 · L4.

**F-35 ETA50** (ARCH §8.5): ETA50(d) = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d, H′) ≥ 0.5} ⇔ the smallest grid H′ ≥ (d/0.42156)²; "> 120 bars" when d > 0.42156·√120 = 4.618. Coding (ARCH §20.2 R-63): the grid int; 999 = "> 120 bars" (right-censored: a label, never averaged or plotted as bars); na = no target. d and the clamped d̃ give the same code (5 below 0.25, 999 above 6). EX-12: d 0.4 → 5; 1.0 → 10; 1.8 → 20; 3.0 → 60; 4.6 → 120; 4.7 → "> 120". Label "model, unconditional". Type K3 · L4. **Known bias** (agent 05 §3 G, derived from QM1; L4): ETA50 inherits p₀'s scale. On CME 1h NONE cells the implied scale σ₁* at d = 2 is about 0.71-0.77 rather than 0.625 (QM1: NQL 1h 0.711, 0.743, 0.770 and ES 1h 0.706, 0.764, 0.834 at H = 20, 60, 120), so the true median time to touch is about (0.625/σ₁*)² ≈ 0.66-0.77 of the printed value before grid rounding: ETA50 over-states it by about 1.3-1.5× (ES 1h at H = 120: ratio 0.56, computed here). On NQL 1m/5m, ES 5m, CL 5m and BTC 1h σ₁* is 0.608-0.661 at every H (QM1), a ratio of 0.89-1.06 (computed here). No formula change in v1 (agent 05 §14 D4).

### B11. M20 Forecast: Expected Path, U3 cone, magnitude, coverage, FQS

**F-36 Expected Path.** P^E_t(k) = C_t for k = 0 … H (zero drift; E1 §11.1: 0 of 99 pre-registered tests beat it; E17 D.4, VC: its Kalman trend path is ≈ RW, and where the slope moves (BTC_1h) extrapolating it hurts, R10.3; row 189). It is **not** the rolling q50 (E1 §8.1: the trailing q50 exceedance was 0.41-0.43 on CME 1h at k = 120). Type L4 statement "no drift detected".

**F-37 Cone residual rings** (E1 §11.4; E14 P2, VC in PineTS). Anchors K(H) = {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, de-duplicated (EX-14): H = 20 → {1, 3, 7, 10, 13, 17, 20}; 60 → {1, 3, 10, 20, 30, 40, 50, 60}; 120 → {1, 3, 20, 40, 60, 80, 100, 120}; Custom 5 → {1, 2, 3, 4, 5}; 10 → {1, 2, 3, 5, 7, 8, 10}.
On each confirmed bar t and each k ∈ K(H), with origin s = t − k:
z = (C_t − C_s)/A_s, appended to ring R_{k, g_s} (capacity W_g = 33·H; push up to W_g, then overwrite the oldest; no na pre-fill),
skipped if A_s ≤ 0 or na, if g_s is na, or if a HOLE flag lies in (s, t] (GAP windows are kept, as in the tested U3: E1 had no gap filter and E17 cut segments only at holes and rolls; FORECAST FI-1, RT_math). The values come from `close[k]`, `atr14[k]`, `g[k]`, so no origin queue is needed. KA of z: bar s + k = t. Memory at H = 120: 24 rings × 3,960 = 95,040 floats (each array < 100,000).

**F-38 Hazen quantile.** For a ring sorted ascending x_(0) ≤ … ≤ x_(n−1) and p ∈ [0, 100]: position κ = p·n/100 − 0.5; Q = x_(0) if κ ≤ 0, x_(n−1) if κ ≥ n − 1, else x_(i)·(1 − f) + x_(i+1)·f with i = ⌊κ⌋, f = κ − i (Hyndman-Fan type 5; E14 P2 `quant`; parity with the builtin `array.percentile_linear_interpolation` within 1e-10 in PineTS, whose rule is undocumented on TradingView). Edge: n = 0 → na. EX-13: z = {−3.1, −2.2, −1.4, −0.9, −0.3, 0.2, 0.6, 1.1, 1.9, 2.8, 4.0} → q10 −2.56, q50 0.20, q90 3.28 (numpy `method='hazen'` agrees). The k = H anchor keeps a sorted mirror per tercile (O(log W) insert/evict, O(1) quantile, every bar); the other anchors are sorted on the last bar (A-19).

**F-39 √k interpolation** (E1 §11.4: **NOT RUN**; atlas 12 R8-I exploratory within 0.6 pp at H = 60, 1.0 pp at H = 120; P6-F1). For k between adjacent anchors k_a < k < k_b:
Q̃_k = Q̂_{k_a} + (Q̂_{k_b} − Q̂_{k_a})·(√k − √k_a)/(√k_b − √k_a), with Q̃_0 = 0.
Exact for a √k law; EX-14: under a k^0.7 law the error at k = 25 between anchors 20 and 30 is +0.28%.

**F-40 Drawn cone and status.** lower(k) = C_t + A_t·Q̃_{k,g_t}(10), upper(k) = C_t + A_t·Q̃_{k,g_t}(90), re-anchored every confirmed bar (a frozen fan loses 10-25 pp of coverage after I1-I3 events, E17 B3, VC). Status with n_eff = count(R_{H,g_t})/H (E1 §11.5; ARCH §6.3):
- n_eff ≥ 25 NORMAL; 10 ≤ n_eff < 25 PROVISIONAL (expected coverage ≈ 0.74-0.80, E1 §8.3); n_eff < 10 NONE;
- U0 fallback (pooled over the three terciles, "not regime-adjusted", same thresholds on the pooled count) **when the current tercile's ring is below 10 but the pooled count is not** (E1 §11.4) **[spec-fill, AI-6: ARCH's trigger "tercile WARMUP" cannot fire with data, because appends need a valid g_s]**;
- on 15m-30m with H > 20 the status is capped at PROVISIONAL (E17 B1 T5; confirmed per dataset, R10.5);
- on EQIDX and ENERGY charts from 5m to 1h with H ≥ 40 the status is capped at PROVISIONAL (ARCH §6.3, decision 2026-12-05; E17 R10.5: per-dataset DEV-fitted bands fail ±5/±8 pp on TEST in every CME 5m set at H ≥ 40-60 and on CME 1h; Part D item 5 [R10b]). A capped cone carries no coverage claim; the cap lifts per root and TF only on VP-D4 fresh-data evidence (±5 pp pooled, ±8 pp per tercile at n_eff ≥ 25).
History needed in the current tercile, with terciles ≈ 1/3 of origins (EX-15): NORMAL ≈ 75·H + 500 + H bars (H = 20: 2,020; 60: 5,060; 120: 9,620); PROVISIONAL ≈ 30·H + 500 + H (1,120; 2,360; 4,220). Wording: "80% of closes H bars ahead fell inside this range", a statement about this chart's past, not a promise; the tooltip adds that out-of-sample coverage ran lower on some markets in testing (CME 5m beyond 40 bars, CME 1h: as low as 0.69; E17 R10.5), with no "%" outside the whitelisted phrase (never "the path stays inside": 17-59% of paths do, E17 D.5). Type L2.

**F-41 Typical H-bar move.** M_{H,g} = median of abs(z) over R_{H,g} (Hazen at 50% of the multiset of abs(z)); EM_H = A_t·M_{H,g_t} (ARCH §9.3; A-18). From the sorted mirror of z, the order statistics of abs(z) are the merge of the reversed negative part and the positive part, so the needed one or two order statistics come from a two-sorted-array selection in O(log W). EX-13: median abs(z) = 1.40. Fallback while R_{H,g_t} has n_eff < 10: EM_H = A_t·0.42156·√H, labelled "model" (the zero-drift median abs move, EX-01). Typical values at H = 60 are 3.2-3.6 ATR (E17 T4: 3.3-3.6). Type L2.

**F-42 Live coverage self-check (R · L2)** (E1 §11.7; ARCH §9.3). Origins at bars with τ mod S = 0, S = max(1, ⌊H/12⌉); freeze (q10, q90) of R_{H,g} at the origin; at the origin + H bars score cover = 1{q10 ≤ z ≤ q90} (and below / above). Ring of the last ⌈25·H/S⌉ origins (≈ 25 independent horizons; rounded up, because at H = 40, S = 3 rounding to nearest gives 333 origins, n_eff 24.975 < 25, and the readout would never leave "calibrating"; FORECAST FI-2, RT_math). ĉ overall and per tercile; Wilson interval (z = 1.959964) on n_eff = count·S/H (ARCH §20.2 R-87). EX-29: at H = 60, S = 5, the ring holds 300 origins (n_eff 25); ĉ = 231/300 = 0.770 has Wilson [0.576, 0.892] on n_eff, which is why the readout shows "calibrating" below n_eff 25 and prints n always.

**F-43 Forecast Quality Score (K1 · L4)** (ARCH §9.3; C-29): FQS = 100·Q_n·Q_cov·Q_data·Q_reg with Q_n = min(1, n_eff,cone/25) (n_eff,cone = size(R_{H,g_t})/H); ĉ_s = (n_eff,cov·ĉ + 25·0.80)/(n_eff,cov + 25) (n_eff,cov = count·S/H of F-42; FORECAST FI-3); Q_cov = max(0, 1 − abs(ĉ_s − 0.80)/0.10); Q_data = 1 − share of the last H bars with an integrity flag; Q_reg = 1 if the tercile has been unchanged for ≥ ⌈H/6⌉ bars, else 0.8. EX-22: n_eff 14, ĉ 0.77 → ĉ_s 0.7892, Q_n 0.56, Q_cov 0.892 → FQS 50.0. Never uses directional or MTF agreement.

### B12. M21 Calibration: probes, blocks, OE50, drift audit, the K3 → K4 gate

**B12.1 Probes** (ARCH §10.2; E4 §6.3-6.4).
- **F-44 Stride and buckets.** S_p = max(1, ⌊H/12⌉) (5 at H = 60, 10 at H = 120). An issue bar has τ mod S_p = 0 and bar ≥ 513. Buckets b = 1…7 with edges {0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6} ATR (E4's edges with 0.30 → 0.25, A-20); bucket b holds e_{b−1} ≤ d < e_b (the last bucket includes 6).
- **F-45 Issue.** On each side, at most one probe per bucket: the nearest eligible candidate in that bucket (st ∈ {4, 5, 6, 11}, F-12; ≤ 14 per issue bar; ARCH §20.2 R-20). Each probe freezes (side, b, key, P, d, p̂ = p_disp at issue, p_prior, τ₀, issue bar index, g, session bucket, role). Role 1 = that side's best target T_σ while it is eligible: in T_σ's bucket the probe is T_σ itself, even when another candidate there is nearer (challenger periods); there is no role-1 probe while T_σ lies outside [0.25, 6] (a retained incumbent). p̂ uses the O5 shift of bucket b(d̃) (ARCH §20.2 R-20; DOL AI-5). Session bucket s ∈ {Asia, London, NY, other} by the issue bar's open time against the F-23 templates (NY AM and NY PM pooled as NY); used by gate clause (e′) on charts ≤ 1h.
- **F-46 Resolution (cohort-delayed, O(1)).** At exactly H bars after issue: y = 1{`ta.highest(high, H)` > P} (BSL) or 1{`ta.lowest(low, H)` < P} (SSL); on that bar the built-in covers exactly (t₀, t₀ + H] (`ta.highest` includes the current bar and ignores na). Strict inequality: an exact touch is not a hit (E3 A.0). **[spec-fill, AI-8]** If the engine block does not run on that bar (`dataOK` false), resolve on the first later engine bar with j = (bars since issue) − H via `ta.highest(high, H)[j]`; a probe whose window contains a HOLE flag is discarded and counted (GAP windows are kept, as in E4's probes; FORECAST FI-1, RT_math).
- Pending bound: 14·(⌈H/S_p⌉ + 1) (EX-21: 154 at H = 20, **210 at H = 40**, 182 at H = 60, 182 at H = 80, 196 at H = 100, 182 at H = 120; AI-3).

**B12.2 Window, blocks, OE50 and the drift audit** (ARCH §10.3-10.4):
- **F-47** W_cal = max(10,000, 1,300·S_p) bars (10,000 for every grid H ≤ 80, 10,400 at H = 100, 13,000 at H = 120; the 10,000 floor binds for H < 90, EX-21). Derivation: clause (c) needs n ≈ 790 / 5,180 / 8,950 resolved records at deff 1 / 5 / 8 (EX-19 recomputes 789 / 5,172 / 8,949); at ≈ 7 occupied buckets per issue bar (a design assumption, P6-P1), 8,950 records need ≈ 1,280 issue bars, so W_cal ≥ 1,280·S_p. **RT_math:** with (e)/(e′) as equivalences the per-cell count binds: each tercile holds ≈ 1/3 of the records, so W_cal = 10,000 at H = 60 supports K4 only while deff ≲ 4.6 (deff 5 / 8 need ≈ 11,100 / 19,200 bars; 20,000 supports deff ≲ 8.3). The default is unchanged; P6-P1 chooses W_cal on its grid.
- **F-48** W_blk = max(2H, min(max(4H, B_d), W_cal/25)) bars, with B_d = ⌊86,400/`timeframe.in_seconds()`⌉ bars per calendar day **[spec-fill: ARCH does not define B_d]**. Block index = ⌊τ₀/W_blk⌋. Ring capacity B_max = ⌈W_cal/W_blk⌉ + 3, with W_blk floored at ⌈W_cal/250⌉, so B_max ≤ 253 (ARCH §10.4, RT_pine P-1; ARCH §20.2 R-40). EX-21 (recomputed with R-40, 2026-12-06): at H = 60, W_blk = 400 (1m), 288 (5m), 240 (15m-4h); B_max 28-45. The largest grid value is B_max = 128 (H = 20 on 1h/4h); Custom H = 10 and H = 5 give 253 on 1h/4h (at H = 5 the floor raises W_blk from 24 (1h) / 20 (4h) to 40). The pre-R-40 print (+ 2, no floor) was 27-44, 127, 252, and 419 (1h) / 502 (4h) (AI-3). **[RT_pine amendment, adopted in ARCH §10.4]** (i) With the allowed input W_cal = 20,000, Custom H = 5 on a 4h or daily chart gives B_max = 1,002 blocks = 144,288 floats, over Pine's 100,000-element collection limit (a runtime halt), so W_blk is floored at ⌈W_cal/250⌉, which bounds B_max ≤ 253 (+3 slack) and the ring ≤ 36,432 floats. (ii) τ advances across session breaks, so a block of W_blk τ-units holds only ρ_tpl·W_blk bars (CME 0.68, FX 0.71, RTH equities ≈ 0.19); the block index is ⌊τ₀/⌈W_blk/ρ_tpl⌉⌋, and a full ring evicts its oldest block (counted) instead of growing.

**F-49 Block sufficient statistics** (142 statistics per block as ARCH §10.4 lists them, flat array): n, k = Σy, S = Σ(y − p̂), SV = Σp̂(1 − p̂) (4); per bucket n_b, K_b = Σy, E_b = Σp_prior (21); per tercile n, S, SV (9); per session bucket {Asia, London, NY, other} n, S, SV (12); role-1 n, S, SV (3); 20 logit bins × (n, k, Σ logit p̂) (60); 10 probability bins × (n, Σy, Σp̂) (30); distinct issue bars (1); prior-only S₀ = Σ(y − p_prior), SV₀ (2). **[spec-fill, AI-3]** Each block also stores the `bar_index` of its first and last issue bar (2 floats, 144 in all): blocks are keyed on τ (calendar time), which advances across weekends without bars, so membership in a window measured in bars needs a bar stamp, and `bar_index` differences are reload-stable. The window 𝒲 = the blocks with bar_index_t − lastIssueBar_g ≤ W_cal (closed ones plus the open ones); the window sums are running accumulators (add on resolution, subtract an evicted block's vector; between-block variance from running Σ S_g², Σ S_g N_g, Σ N_g²), O(142) per resolution bar **[RT_pine; ARCH §10.4]**: a recomputation over the ring is B × 142 reads, not O(B·10). A block is **closed** when τ_t ≥ (index + 1)·W_blk and none of its probes is pending **[spec-fill]**.

**F-50 OE50 level learner** (E4 §5.4, §6.3, VC; C-06; row 165). Over 𝒲, per bucket: shift_b = (K_b − E_b)/(50 + n_b); p_disp,i = clamp(p_prior,i + shift_{b(i)}, 0.01, 0.99). ON for every cell at launch (all are NONE or RESEARCH). Derivation: §A4 (Beta-Binomial posterior mean, prior worth m = 50 outcomes). EX-18: n_b 200, K_b 130, E_b 120 → +0.040. Evidence: never worse than its prior by more than 0.85% log loss; repairs a wrong prior (BTC with a cross-asset prior: −0.93% to −1.39%); costs 0.3-1.3% when the prior is already right (E4 R4 #3-#4).
**Monotone projection** (ARCH §10.3, untested D-15): ARCH evaluates p_disp at the bucket midpoints {0.5, 1.0, 1.5, 2.125, 3.0, 4.25, 5.5}, applies pool-adjacent-violators so the values never increase with distance, and re-derives the shifts. **This does not deliver the stated property at bucket edges (AI-2):** EX-18 keeps every midpoint value decreasing (0.900, 0.825, 0.749, 0.728, …) so PAV changes nothing, yet p_disp(1.7499) = 0.712 < p_disp(1.7501) = 0.782. Weighted PAV applied to the shifts themselves (non-increasing in b, weights 50 + n_b) guarantees it for any lvr (EX-18: shifts become 0.0175 on buckets 1-4 and both sides of 1.75 read 0.729), because p_prior is decreasing in d.

**F-51 Drift audit** (ARCH §10.3). S₀ = Σ(y − p_prior) over 𝒲, V₀ = its centred block variance; it fires when abs(S₀)/n − u(V₀)/n > 0 and clears when abs(S₀)/n < 0.01. Debug readout in v1.

**B12.3 The K3 → K4 gate** (ARCH §10.5; C-04; A-6, A-7; atlas 13 §3.18 [R8-G exploratory]; per outcome O5/O1 and per H). Statistics over 𝒲 on the frozen p̂:
n, k, S = Σ(y − p̂), G = closed blocks, ē = S/n, V = G/(G − 1)·Σ_g(E_g − N_g·ē)², deff = max(1, V/Σp̂(1 − p̂)) **[floor: AI-11]**, u(·) from §A8.

| Clause | Condition (all must hold to switch ON) | Evidence |
|---|---|---|
| (a) sample | k/deff ≥ 100 ∧ (n − k)/deff ≥ 100; G ≥ 20; resolved span ≥ 1,000 bars; ≥ 500 distinct issue bars | atlas 13 (a); E4 §6.4 |
| (b) frozen | the graded number is the bar-close displayed value, uncapped | atlas 13 (b) |
| (c) CITL equivalence | abs(S)/n + u(V)/n ≤ 0.05 | atlas 13 (c) |
| (d) slope | b̂ ∈ [0.8, 1.25] (F-52), refreshed every 50 bars; a point estimate | atlas 13 (d), R10 |
| (e) tercile | for the current g, an **equivalence**: abs(S_g)/n_g + u(V_g)/n_g ≤ 0.05 (RT_math; first written "not (abs(S_g)/n_g − u(V_g)/n_g > 0.05)", which fails open, see below) | atlas 13 (e); E4 §6.2; ARCH A-22 |
| (e′) session (≤ 1h) | the same equivalence for the current session bucket | E3 B.6 5m session ΔBrier +55.7e-4; A-8 |
| (f) selected | once N_sel/deff ≥ 30: not (abs(S_sel)/N_sel − u(V_sel)/N_sel > 0.05) on role-1 probes | atlas 13 (f) |
| (g) bucket | n_b/deff ≥ 150 for the displayed target's bucket (overall deff) | E4 §6.4 |

OFF when (c), (e) or (e′) fails at 0.06, when b̂ ∉ [0.75, 1.33], or when (a) or (f) fails (hysteresis untested; P6-P1). Evaluated on resolution bars only. The resolved span is bar_index_t − (firstIssueBar of the oldest block in 𝒲) − H **[spec-fill]**. It is implied by "≥ 500 distinct issue bars" whenever S_p ≥ 2 (500 issue bars every ≥ S_p bars span ≥ 500·S_p ≥ 1,000 bars), so it binds only at Custom H ≤ 17.
**What availability to expect** (EX-19, p(1 − p) ≈ 0.21): clause (c) alone needs n ≥ 789 / 5,172 / 8,949 at deff 1 / 5 / 8 for a perfectly calibrated display, and 2,361 / 15,638 / 26,901 with a true CITL of 2 pp (ARCH quotes the rounded 2,400 / 15,650 / 26,950). A slightly miscalibrated display therefore stays "Draw Score" for a long time; that is the gate working. These n assume S = 0 exactly: with its sampling noise (|S| ≈ |N(0, V)|) a perfectly calibrated display passes (c) with probability ½ only at n ≈ 1,199 / 7,536 / 12,848 (EX-19, RT_math). Since (e)/(e′) are equivalences, the same n applies to the current tercile and session cell.
**Why the cell clauses are equivalences (RT_math; `rt_math_gate_sim.py`).** OE50 corrects only bucket averages, so a prior off by ±0.10 in one cell stays ≈ ±0.06-0.07 off there while S overall is ≈ 0 and (c) passes. With (e)/(e′) written as "no proven bias" the gate was ON with the current cell off by > 0.05 in 72-86% of one-tercile and 96-99% of one-session ±0.10 streams (150 zero-drift streams each at 10,000 and 20,000 bars, H = 60): a guaranteed P6-P1 failure that no W_cal or hysteresis value repairs. The equivalence form blocked all of them and was ON at the end of 95% / 100% of calibrated streams (10k / 20k bars). The same simulator gives deff 3.8 for 14 probe slots per issue bar (2.2 for 8; up- and down-side residuals of one path cancel), 8.6-8.9 with a persistent tercile bias, and a block variance V that under-states Var(S) by 5-9% at W_blk 120-400 bars (CS ≈ 3-5% narrow).

**F-52 Calibration slope (IRLS on binned statistics)** **[spec-fill on the bins]**. 20 equal-width bins of x = logit p̂ on [−4.595, +4.595] (p̂ is clamped to [0.01, 0.99]), each with (n_j, k_j, x̄_j = Σx/n_j). Fit logit P(y = 1) = a + b·x̄_j by IRLS from (a, b) = (0, 1): μ_j = 1/(1 + e^(−(a + b·x̄_j))), w_j = n_j·μ_j(1 − μ_j), z_j = a + b·x̄_j + (k_j − n_j·μ_j)/w_j, weighted least squares of z on x̄; stop when abs(Δb) < 10⁻⁶ or after 25 iterations. Empty bins are skipped; fewer than two non-empty bins or non-convergence → clause (d) NOT-PASSED. Using bin means instead of individual logits is the grouped-data approximation; with bin width 0.46 its attenuation is negligible at the gate's tolerance.

**F-53 Interval next to a K4 number** (ARCH §10.5): hw = max(0.05, 1.96·√(deff·p(1 − p)/n_b)); printed "PoT 60b 64% ±7" through `f_fmtProb`. EX-20: p 0.64, n_b 900, deff 5 → ±7.0 pp; n_b 2,000 → ±5.0 (floor); n_b 3,000, deff 2 → ±5.0.

**F-54 ECE readout with its noise floor** (Debug only; no ECE veto in v1, A-6). Ten fixed-width probability bins: ECE = Σ_k (n_k/n)·abs(ȳ_k − p̄_k). Expected ECE of a perfectly calibrated forecast: floor ≈ Σ_k (n_k/n)·√(2/π)·√(deff·p̄_k(1 − p̄_k)/n_k). Shown only with ≥ 2,000 resolved records over ≥ 1,000 bars (E4 §6.4). EX-20: 10 bins × 100 records, deff 5 → floor 7.08 pp; E4 R10 measured median ECE 5.5-8.7 pp for a perfect grid forecast at 1,000 outcomes, which is why a fixed 6 pp veto was dropped.

### B13. M22 Risk: stop, costs, ratios, survival-weighted breaks, tradeability

**F-55 Plan geometry** (ARCH §11.1; E17 A3, VC: R10b brute-force check, 0 mismatches in 11,695 labels; A12 §3.14). For side s at the decision bar t: entry reference C_t; target T_s (§B10), D = abs(T_s − C_t), a = D/A_t; structural stop I = the nearest opposite-side Active **pool** (FVG zones excluded) with 0.5 ≤ b ≤ 8, b = abs(C_t − I)/A_t (if the nearest is inside 0.5 ATR, the next one is used); S = abs(C_t − I). No qualifying pool → INCOMPLETE ("no structural stop"); there is no fallback stop (prohibition 17). The 0.5-ATR floor exists because a 1-ATR touch within 60 bars has p₀ = 0.836 (EX-02). KA: t. Type L2/L3.

**F-56 Round-trip cost** (E12 A3, C3, VC; row 203). For tick-priced symbols c_ticks = s_RT·m + 2·ε·m + 2·F/TV and c = c_ticks·mintick, with s_RT the round-trip spread (ticks), ε slippage per side (ticks), F fee per side (account currency), TV the tick value and m = 1.5 in THIN_WINDOW else 1.0. Percent-fee symbols: the crypto preset uses c = C_t·bp/10⁴ (bp round trip), and in Manual mode every non-futures symbol replaces the cash-fee term by 2·bp/10⁴·C_t (bp per side; ARCH §20.2 R-43 D6, R-75); the cash-fee term 2·F/TV is used only when `syminfo.type == "futures"` (E12 R10 pass 2: EURUSD Manual cost 5.76 price units, ≈ 500% of price). Presets apply only to `syminfo.type == "futures"` (the roots above) or `"crypto"` (12.5 bp; it understates spot base-tier fees, ≈ 10 bp per side at the largest venue, unverified); m = 1.5 only on CME symbols (F-24). Scenarios: LOW = 2F/TV only; BASE = the preset; STRESS = spread × 2 and slippage 1.5 ticks per side. EX-08 (LOW / BASE / STRESS ticks; thin BASE): ES 0.46 / 2.46 / 5.46 (3.46); MES 1.46 / 3.46 / 6.46; NQ 1.15 / 3.65 / 7.15; MNQ 3.64 / 6.14 / 9.64 (7.39); YM 1.15 / 3.15 / 6.15; RTY 1.15 / 3.40 / 6.65; GC 0.63 / 3.13 / 6.63; CL 0.60 / 2.60 / 5.60; crypto 10 / 12.5 / 17 bp. Every preset is labelled ESTIMATED (spread and slippage are assumptions; fees partly verified). Any other symbol, or `pointvalue` na/0, is INCOMPLETE until Manual costs are entered; zero cost is never assumed (E12 C4.1). The four Manual inputs default to 0, so Manual with c = 0 on the symbol is INCOMPLETE (ARCH §20.2 R-75). Type L1/L2.

**F-57 Ratios** (ARCH §11.2; E12 C1-C2, VC):

| Quantity | Formula | Bands / role |
|---|---|---|
| CRR | c/S | the gate under risk-based sizing: OK < 0.05, MARGINAL 0.05-0.10, POOR ≥ 0.10 (E12 C2) |
| RR_gross | D/S | display |
| RR_net | (D − c)/(S + c) | display |
| BE | (1 + CRR)/(1 + D/S) = (S + c)/(D + S) = 1/(1 + RR_net) | break-even hit rate, printed as a decimal (never "%") |
| drag_R | −CRR (O7 unit R = S; ARCH §11.2 as amended by RT_math pass 2, AI-17) | zero-edge expected net R per trade (§A3); in E12's unit R = S + c it is −CRR/(1 + CRR). Not −CRR′: O7 fills gaps through T at the open as it does gaps through I, so §A3's E[R_gross] = 0 holds with breaks in the horizon, and the break term is a loss tail beyond the stop (E12 T3d tested the drag without it; RSK-03) |
| gap_R | CRR′ − CRR = Σ_j N(k_j)·g_j | gap-risk readout: expected loss beyond the stop from scheduled breaks; part of the CRR′ permission, never of an expectation (RT_math pass 2) |
| CRR′_fix | (c + S·Σ_j N(k_j)·g_j)/(1.9·A_t) | the gate under fixed-contract sizing, with the CRR bands 0.05 / 0.10 (ARCH §11.2, A-21; AI-1 option (b): CMR·M_{H,g}/1.9 = c/(1.9·A) whatever M, so the cone ring is not needed) |
| CMR | c/EM_H | readout only; C-28's bands 0.07 / 0.135 are not used (they are CRR 0.05 / 0.10 at E12's EM = 1.4 ATR, EX-11) |
| CMR_H | c/EM_H at the selected H | "H too short for costs" when > 0.10 (E17 A7 (c)); the same number as the CMR readout |
| L_real | 1R + CRR + Σ_j N(k_j)·g_j | expected worst-case loss readout (E12 C5) |

EX-10 (ARCH §11.2): CRR 0.03, RR_net 0.81 → D/S = 0.81·1.03 + 0.03 = 0.8643, BE = 1.03/1.8643 = 0.5525 = 1/1.81. POOR example: CRR 0.14 (no break) → drag −0.140 R in the O7 unit (N13 prints "≈ 0.14 R"), −0.1228 R in E12's unit. With a weekend in the horizon (CRR 0.03, gap_R 0.139, CRR′ 0.169: POOR) the drag stays −0.03 R and N13 prints the 0.14 R separately as gap risk (RT_math pass 2). Band drags (E12 unit): −0.048 R at CRR 0.05, −0.091 R at 0.10.

**F-58 Survival-weighted break cost** (ARCH §11.2, A-3; a design amendment, untested, P6-B1). With a = D/A, b = S/A, σ₁ = 0.625:
N(k) = 1 − Π(a, b; k) − Π(b, a; k) = Σ_{n odd} (4/(nπ))·sin(nπb/L)·exp(−n²π²σ₁²k/(2L²)) (EX-07 confirms the two forms agree to 4 decimals);
g_j = P_thr,j·E[excess_j] in R with the E12 C5 defaults: daily halt 0.02·1R = 0.02 R; weekend or holiday 0.15·1.5R = 0.225 R; RTH-only overnight 0.33·1R = 0.33 R;
CRR′ = CRR + Σ_{breaks j in the plan horizon} N(k_j)·g_j, with k_j = bars from the entry bar to break j (F-24); terms with N < 0.005 dropped; at most 3 terms; computed on every engine bar where its inputs exist (ARCH §20.2 R-43 D7: data-window plot 12 and the placebo permission need it). The plan horizon runs from the entry bar to the emission bar + H (FAST entry t + 1, BALANCED entry t + 2) **[spec-fill, AI-13]**, and a break is in it iff k_j ≤ H − 1 (its reopen bar is held; ARCH §20.2 R-66); a break that starts at or after the decision bar's close and before the entry bar, or is in progress at that close (B_s < time_close_t ≤ B_e; ARCH §20.2 R-26), also belongs to the plan, with k = 0 and N = 1 (F-24: I and T are frozen at the decision bar, and E12 R10.4c showed the reopen gap acting on them).
EX-07: a = b = 2: N(6) = 0.617, N(24) = 0.0707 (ARCH's "≈ 0.07"); a halt placed uniformly 1-23 bars after entry costs 0.0079 R on average (ARCH "≈ 0.01 R"); a weekend 6 bars after entry costs N(6)·0.225 = 0.139 R (ARCH "≈ 0.13 R"; POOR on its own). Why weighting: E12 R10 states gap and event rates per position held, and a blanket "break inside the horizon → MARGINAL" blocks every CME 1h marker at H ≥ 23.

**F-59 Tradeability state per side** (ARCH §11.3; E12 C1 + R10; worst reason wins, recomputed every confirmed bar): 1 INCOMPLETE (no cost model; or no session template: "gap risk unknown", CRR′, CRR′_fix and gap_R na, ARCH §20.2 R-42) → 2 POOR (tier-A POOR part on the decision or entry bar, F-25) → 3 POOR (CRR′ ≥ 0.10; fixed contracts: CRR′_fix ≥ 0.10) → 4 INCOMPLETE (no structural stop) → 5 MARGINAL (0.05 ≤ CRR′ < 0.10, fixed 0.05 ≤ CRR′_fix < 0.10; tier-B window; rest of a tier-A window; registered event inside the horizon; CMR_H > 0.10) → 6 OK. Good tradeability never raises any score (ARCH principle 11).

**EX-09, the marker of ARCH §12.7 recomputed** (MNQ 5m BUY, C 21,402.25, T 21,450.25, I 21,346.25, BASE, H = 60): A = 48/1.8 = 26.667 pts; a = 1.800, b = 2.100; c = 6.14 × 0.25 = 1.535 pts; CRR = 0.0274; a daily halt 15 bars after entry: N(15) = 0.1889, +0.0038 R; CRR′ = 0.0312 ("0.03 OK", "+0.004"); drag −0.0302 R in E12's unit, −0.0312 R in the O7 unit (both print "−0.03 R"); RR gross 0.857, net 0.808; BE 0.553; L_real 1.031 R; ETA50 = 20 bars. Every geometry and cost number printed in the ARCH tooltip reproduces (its range line depends on the chart's own ring and is not recomputed).

### B14. M23 Signal: qualified state, persistence, confirmation, ledgers, verdict

**F-60 Qualified state** (ARCH §12.2; A-13, A-14; user decision 1). Q_{s,t} = Q·Data ∧ V ∧ C·Horizon ∧ D·Draw ∧ C·Cost:
- **Q · Data:** F-07's Q-data check.
- **V:** Hys-B ∉ {EXPANDED, WARMUP}; shockAge ≥ ⌈H/4⌉; cone status NORMAL or PROVISIONAL (NORMAL only as an input).
- **C · Horizon:** CMR_H ≤ 0.10.
- **D · Draw:** T_s exists, Active, 0.25 ≤ a ≤ 6, outside the origin lockout; s is the leading destination (F-31); Approaching (F-32); a structural stop with 0.5 ≤ b ≤ 8 exists (F-55). No race threshold.
- **C · Cost:** tradeability(s) = OK (F-59).
None of these adds evidence; each can only remove a marker.
**Derived property (computed here from the definitions): every marker has b > a**, when T_{±s} are the current rank-1 targets (the display challenger of F-30 can lag that by 1-2 bars) **and the stop pool is itself a rankable candidate** (state Active/Approaching, inserted before t). RT_math: F-55 takes the stop from "live" point pools, so a Touched pool (state 6) or a pool inserted at bar t can sit nearer than T_{−s} and break the property; the conclusion below (expected gross R = 0 under zero drift) does not depend on it, only "RR_gross < 1" and "BE > 0.5" do. If T_{−s} exists, the stop is the nearest opposite Active pool at ≥ 0.5 ATR, so b ≥ d(T_{−s}), and s leads only if a < d(T_{−s}); if T_{−s} does not exist, every opposite Active pool is outside [0.25, 6], so b > 6 ≥ a. Hence RR_gross = a/b < 1 and the gross break-even 1/(1 + a/b) = b/(a + b) > 0.5, which is exactly the zero-drift probability that the target is touched first (§A3): the expected gross R of every marker is 0 under zero drift, and its expected net R is −CRR′ in the O7 unit (≈ the printed drag). This is the arithmetic behind the "not an edge" text; for comparison, E12's unconstrained nearest-target geometry has a median net R:R of 0.6-1.0 (row 207). The evaluation order and reason codes N0-N19 are ARCH §12.3; the first failing check is the NEUTRAL reason.

**F-61 Persistence and emission** (ARCH §12.2, §12.4; E16 B.8). Emit on the first confirmed bar at which (s, key(T_s)) satisfies Q_{s,t} and: key(T_s) ∉ the marked set (one marker per (side, level), 200 keys FIFO); ≥ 6 confirmed bars since the last marker on side s; no LIVE scenario on side s. Key = (kind, ⌊P/mintick⌉, formT) (reload-stable; ARCH §6.1).

**F-62 BALANCED confirmation (E16 A.6).** Qualify at t, then emit at t + 1 iff s·(C_{t+1} − C_t) > 0 ∧ the bar touched neither T nor I (BUY: hi_{t+1} < T and lo_{t+1} > I) ∧ the Q and V checks and the tier-A test for the entry bar t + 2 still pass ∧ A_c ≠ −1. T, I and S stay frozen at t. Expected participation: 40% / 40% / 35% of signals confirm on 5m / 15m / 1h (E16 B.7), with the same expectancy per trade and about −0.4 R paid per confirmed trade for waiting (mechanical).

**F-63 O7 trade arithmetic** (E17 T6 fills exactly, VC: R10's independent reimplementation reproduces T6; ARCH §12.8). Entry fill e = O at the bar after emission (FAST O_{t+1}, BALANCED O_{t+2}); an open already beyond I or T is an invalid fill (skipped, counted). For BUY (SELL mirrors): stop by touch lo ≤ I filled at I (at the open if the open gaps through I); target needs hi ≥ T + tick, filled at T (at the open on a gap); both on one bar → stop first; time exit at the close of the emission bar + H. Net R = (s·(exit − e) − c)/S, with c charged once and S = abs(C_decision − I). EX-09: with an entry fill of 21,403.00 the target exit is +0.816 R and the stop exit −1.041 R (ARCH §14's "−1.04 R").

**F-64 Mirror record:** direction −s, target = the I-side pool, stop = T, same engine (E17 T6 mirror).

**F-65 Causal placebo ledger** (ARCH §12.8). At bars with τ mod H = 0, the Q-data check true and the non-directional permissions true for the placebo's own side and geometry (V; C horizon; C cost OK, i.e. CRR′ < 0.05 or CRR′_fix < 0.05 from `f_crrP(side, S = b·A, D = a·A)` with this record's own geometry (ARCH §20.2 R-88), no tier-A/B window or registered event in its horizon; skipped slots counted; RT_math pass 2), open one record in a deterministic pseudo-random direction; geometry a = median a/A and b = median b/A of this chart's last 30 markers (until 30 exist: a = 2.0, b = 1.9, E12 C2 medians); same costs and O7 engine; ring of 300. Records opened with the default geometry (before 30 markers exist) are shown but **excluded from the verdict** (RT_math, ARCH §12.8): the default has a > b while markers have b > a, and the zero-edge drags −c/S differ between geometries, which biases marker − placebo under the null. **Direction hash [spec-fill, AI-9]:** with P_h = 2²⁶ − 5 = 67,108,859 (prime) and x = τ mod P_h, h₁ = (x² + 12,345) mod P_h, h₂ = (h₁² + 54,321) mod P_h, side = +1 if h₂ > ⌊P_h/2⌋ else −1. Every intermediate is < 2⁵³ (exact in int64 and in doubles). EX-27, on τ = 5,600,000 + j·H for 20,000 draws: share of +1 0.500-0.507, lag-1 autocorrelation −0.008 to +0.012, longest run 13-14 (a fair coin gives ≈ 14.3). A linear congruential hash (τ·48,271 mod 2³¹ − 1) fails on these arithmetic sequences: lag-1 autocorrelation +0.99, runs of 186-1,113.

**F-66 R rates.** Hit share k/n (target before stop) with the deff-adjusted Wilson interval: Wilson(k/deff, n/deff), Wilson(k, n) = [c ± m] with c = (p̂ + z²/(2n))/(1 + z²/n), m = z·√(p̂(1 − p̂)/n + z²/(4n²))/(1 + z²/n), z = 1.96 (v2 `f_wilson`, L509-521). EX-20: 412/950 → iid [0.402, 0.465]; with deff 2.82, [0.382, 0.487]. Mean net R with its block CS (F-67). "record: collecting (n = k)" below 20 resolved markers.

**F-67 Three-way verdict, marker vs placebo** (ARCH §12.8; atlas 13 §3.17; materiality 0.02 R). **As amended by RT_math:** one CS on the difference, the statistic ARCH §12.8 names (a CS on the difference of block-aggregated mean R before costs; ARCH §20.2 R-45) and P6-M1 uses, so on-chart and offline verdicts are one statistic. With μ̂_L = mean net R of ledger L ∈ {M, P} and S_{L,g}, n_{L,g} its sum and count in common time block g (width W_blk): V̂_Δ = G/(G − 1)·Σ_g [(S_{M,g} − n_{M,g}·μ̂_M)/n_M − (S_{P,g} − n_{P,g}·μ̂_P)/n_P]², Δ̂ = μ̂_M − μ̂_P, CS = Δ̂ ± u(n_M²·V̂_Δ)/n_M. **The records enter in R before costs** (r_i = net R_i + CRR_i; RT_math pass 2): under zero drift E[net R_i] = −CRR_i, so a net-R difference has expectation CRR̄_P − CRR̄_M under the null, which favours whichever ledger passes the stricter cost filter (+0.017 R toward BEATS in R2-10 when only markers were cost-gated). Gross R removes the cost mix exactly. The permission-matched placebo (F-65) keeps both ledgers in the same tradeable conditions, and each ledger's net mean stays on its own line. BEATS if the CS lies above +0.02 R; WORSE if below −0.02 R; NO MATERIAL EDGE if inside ±0.02 R; otherwise INCONCLUSIVE with MDE ≈ 0.02 + h + 0.84·√V̂_Δ (the margin included; the earlier h + 0.84·√V̂_Δ omitted it). No verdict words before ≥ 30 effective markers (n_eff,M ≥ 30 − 1e-9: singleton blocks give n − 1 in floats, e.g. 29.999999999999996; ARCH §20.2 R-45) and ≥ 20 blocks; the words "edge"/"no edge" appear only through this builder. EX-28: 31 markers vs 33 placebos over 21 blocks: Δ̂ = +0.021 R, CS [−0.25, +0.29] → INCONCLUSIVE (MDE ≈ 0.32 R with the margin; 0.30 R without). EX-30: with per-trade variance 1 R² and independent ledgers, the difference CS is ±0.79 R at 30 records per ledger, ±0.26 R at the full 300-record ring, and NO MATERIAL EDGE needs ≈ 78,000 records per ledger. (The spec-fill first written here used two one-ledger CS at α/2 with a union bound: valid but wider, ±1.25 / ±0.39 R and ≈ 171,000 records; EX-28 prints both.) On one chart the honest outcome is "INCONCLUSIVE (MDE x R)"; only the pooled offline P6-M1 can fire the kill rule.

### B15. M24/M25 Number formatting (the typed-display rules as arithmetic)

- **F-68** `f_fmtProb(p, k, hw)` returns "" unless k ∈ {K4, R} and p is not na; otherwise "⌊100p⌉% ±⌊100·hw⌉" (ARCH §7.3). K4 hw from F-53; R intervals from F-66 or the coverage Wilson.
- **K3** prints a decimal with "≈ … est." and its source (e.g. "reach ≈0.69 est. (research curve)"), never "%" (ARCH §7.1).
- **L2 measurements:** distance "1.8 ATR" and "+48.00 pts" (`format.mintick`), CRR and BE as decimals ("CRR′ 0.03", "break-even 0.55").
- **DS** prints "DS 74 (rank)" with the word "rank" visible.
- Lints L-PCT and L-WORDS (ARCH §7.3) enforce that no other path prints "%" or the banned words.

---

## Part C · Parameter register (every numeric constant, with its evidence)

| Symbol | Value | Unit | Used in | Evidence | Status |
|---|---|---|---|---|---|
| ATR length | 14 (fixed) | bars | everything | row 7; E3, E4, E12, E15, E17 | VC |
| slow ATR | 100 | bars | lvr, u | row 8; E3 B.6 | VC |
| ejection ATR | 200; 15·atrE | bars; ATR | F-14 | v2 L927-930; E6 D.2 state 13 | resource rule |
| σ₁ | 0.625 | ATR per √bar | p₀, race, survival, EM fallback | E4 R4 (σ = ATR/1.6) | VC |
| RESEARCH β | 1.548, −1.053, −0.174, −0.573 (side 0) | logit | F-29 | E3 B.7; C-03; A-9 | VC (exploratory transfer) |
| candidate band | 0.25-6 | ATR | F-12 | E3 A.0/B.7 | VC |
| origin lockout | 3 bars and 1 ATR | bars, ATR | F-12 | v2 L148, L726-730; row 55 | A |
| merge tolerance | 0.10 | ATR | F-13 | E6 D.1 (not calibrated) | VC |
| pool budget | 40 (registry 60) | entries | F-14 | v2 caps; E6 D.2 | resource rule |
| N, K, M | 3, 3, 11 | closes, closes, bars | F-15 | E6 D.1 | VC |
| WP/SR boundary | 0.33 | ATR | F-15 label | E6 T3 | VC (label only) |
| d_app | 0.33·H^0.57 | ATR | F-32 fallback | E6 T7 (fit H ≤ 20) | VC; extrapolated (AI-7) |
| imminent | 0.18 | ATR | F-32 option | E6 d80(3) | VC |
| percentile window | 500 | bars | F-16, F-17, F-19 | E4 §1.0 | VC |
| Hys-B | 15/35, 85/65, dwell 10 | percentile, bars | F-18 | E4 §6.1; C-01 | VC; Pine: E14 VC (PineTS only) |
| Hys-A | 20/30, 80/70, dwell 5 | percentile, bars | F-18 option | E4 §6.1 | VC |
| slot table | 30-min slots (60 on 1h), 20 sessions, ≥ 5 else ratio 1 | — | F-17 | E4 §1.0; BUILD_PLAN S6 | VC; warm-up AI-5 |
| tercile cuts | 33.33 / 66.67 | percentile of A/C | F-19 | E1 §11.4; E17 A3 | VC |
| shock | TR ≥ 3·A[1]; window ⌈H/4⌉ | ATR, bars | F-20 | E17 B3 (descriptive under-coverage), B4 rule 4 (suggested minimum window); row 101 | design (E17 VC) |
| ER20 hysteresis | 70/60, 30/40, dwell 5 | percentile | F-21 | E4 R5, §6.5 | VC (descriptive) |
| FVG minimum | 0.15 | ATR | F-11 | v2 `fvgMin`; E3 used 0.10 | design (AI-15) |
| displacement | body ≥ 1.2·A[1], body/range ≥ 0.6 | ATR | F-10 | v2 `dispMult`; E7 Q3 | VC (attribute) |
| pivots | p = 3 / 5; HTF 3 | bars | F-08 | E7 §E; C-16, C-23 | VC |
| horizon grid | 20-120 step 20 (+5, 10) | bars | all | E17 D.1, B4; A-12 | VC |
| Auto H | 60; 20 on 15m-30m | bars | — | E17 B4 (15m usable 5-20; on 1h, 60 passes on TEST but lies outside the frozen WF-dev Swing set: a post-TEST judgement, R10) | VC |
| cone window | W_g = 33·H | origins | F-37 | E1 §11.4 | VC (post-hoc rule) |
| cone thresholds | n_eff 25 / 10 | horizons | F-40 | E1 §11.5 | VC |
| coverage stride | S = max(1, ⌊H/12⌉); 25·H/S origins | bars | F-42 | E1 §11.7; ARCH §9.3 | design |
| FQS | 25, 0.80, 0.10, 0.8 | — | F-43 | atlas 12 §3.19 + R10 | design (K1) |
| probe stride | S_p = max(1, ⌊H/12⌉) | bars | F-44 | ARCH §10.2 | design |
| buckets | 0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6 | ATR | F-44 | E4 §6.3; A-20 | VC |
| OE50 m | 50 | pseudo-outcomes | F-50 | E4 §6.3 | VC |
| display clamp | [0.01, 0.99] | probability | F-50 | ARCH §10.3 | design |
| drift audit clear | 0.01 | CITL | F-51 | ARCH §10.3 | product parameter |
| W_cal | max(10,000, 1,300·S_p) | bars | F-47 | ARCH §10.4 (from clause (c)) | design; P6-P1 |
| W_blk | max(2H, min(max(4H, B_d), W_cal/25)) | bars | F-48 | atlas 13 §3.17 | design |
| CS | ρ = 10, α = 0.05 | — | §A8 | Howard et al. 2021 via atlas 13 §3.17 | A |
| gate | 100/100 effective; G ≥ 20; 1,000 bars; 500 issue bars; δ 0.05 on / 0.06 off; slope [0.8, 1.25] on / [0.75, 1.33] off; N_sel/deff 30; n_b/deff 150 | — | B12.3 | atlas 13 §3.18 [R8-G]; E4 §6.4; C-04 | exploratory; P6-P1 |
| K4 interval | max(0.05, 1.96·√(deff·p(1 − p)/n_b)) | probability | F-53 | E4 §6.4; ARCH §10.5 | VC |
| ECE readout | ≥ 2,000 records over ≥ 1,000 bars; 10 bins | — | F-54 | E4 §6.4 | VC |
| stop band | 0.5 ≤ b ≤ 8 | ATR | F-55 | A12 §3.14; E17 A3 | design; VC |
| cost presets | EX-08 | ticks | F-56 | E12 A3, C3 | VC (ESTIMATED) |
| thin multiplier | 1.5 (16:00-18:00 ET) | — | F-56 | E12 C3 | assumption |
| CRR bands | 0.05 / 0.10 | — | F-57 | E12 C2 | VC |
| CMR bands | not used (CMR is a readout); fixed contracts use CRR′_fix with the CRR bands | — | F-57 | E12 C2 (derived at H = 12); ARCH A-21 | VC; AI-1 applied |
| CMR_H limit | 0.10 | — | F-57, F-60 | E17 A7 (c) | VC (pre-registered rule; on TEST it removes H = 10 on BTC_1h, 0.154, R10) |
| break defaults | halt 0.02 R; weekend 0.225 R; overnight 0.33 R | R | F-58 | E12 C5 + R10 | VC |
| survival cut | N < 0.005 dropped; ≤ 3 terms | — | F-58 | ARCH §11.2 | design; P6-B1 |
| event tiers | A-FOMC 5/120, A 5/45, B 2/15 min; POOR to e + 15 | minutes | F-25 | E12 C5 | VC |
| cooldown | 6 | bars | F-61 | E16 B.8 | VC |
| marked set | 200 keys | — | F-61 | ARCH §12.2 | resource rule |
| challenger | 2 (BALANCED) / 1 (FAST) bars | bars | F-30 | row 154 | display stability |
| placebo | every H bars; median of last 30; default a 2.0, b 1.9 | ATR | F-65 | ARCH §12.8; E12 C2 | design |
| verdict | δ = 0.02 R; ≥ 30 effective markers, ≥ 20 blocks | R | F-67 | atlas 13 §3.17; ARCH §12.8 | A |
| MTF ρ priors | 0.22/0.31/0.06 Day; 0.25/0.36/0.08 Scalp | — | F-27 | E11 §5.4 | VC |
| volume trust | 1.0 / 0.6 / 0.4 / 0 | — | F-22 | E10 G1 (order only; type strings per E10 R10) | VC |
| DS ring | 500 bars × 2 sides; ≥ 100 values | — | F-33 | ARCH §8.4 | design |
| warm-up | bar 513 | bars | F-07 | E14 Addendum A | E14 VC (PineTS) |

---

## Part D · Worked examples (index)

All examples are recomputed by `apex/APEX_TESTS/math/apex_math_reference.py`; the full output is `apex/APEX_TESTS/math/apex_math_examples.out.txt`.

| EX | What it checks | Where used |
|---|---|---|
| 01 | v2 erfc accuracy (4.2e-8); Φ⁻¹(0.75) = 0.67449; 0.42156; 1.4826 | F-28, F-41, §A2 |
| 02 | p₀ tables at H = 5 … 120, crossings | F-28, F-32, F-55 |
| 03 | RESEARCH and 1h-like curves; d* = 0.0485 / 0.1399 | F-29 |
| 04 | Approaching thresholds vs lvr; d_app vs p₀ crossing | F-32, AI-7 |
| 05 | d_u = d·exp(lvr/2) | F-03 |
| 06 | race series vs Monte Carlo; S10's 0.659 assert | F-34 |
| 07 | survival N(k); halt and weekend costs | F-58 |
| 08 | cost presets LOW / BASE / STRESS / thin | F-56 |
| 09 | the ARCH §12.7 marker, every number | B13, F-63 |
| 10 | break-even identity; POOR drag; the drag in both R units | F-57, AI-17 |
| 11 | CMR bands vs horizon | AI-1 |
| 12 | ETA50 | F-35 |
| 13 | Hazen quantiles; median abs(z) | F-38, F-41 |
| 14 | anchors per H; √k interpolation error | F-37, F-39 |
| 15 | cone history per H | F-40 |
| 16 | Hys-B dwell semantics | F-18 |
| 17 | Draw Score | F-33 |
| 18 | OE50 = Beta-Binomial; PAV edge violation and its fix | F-50, AI-2 |
| 19 | u(v); clause (c) sample sizes | §A8, B12.3 |
| 20 | deff, Wilson, K4 interval, ECE floor | F-53, F-54, F-66 |
| 21 | S_p, W_cal, W_blk, B_max, pending bound | F-44-F-48, AI-3 |
| 22 | FQS | F-43 |
| 23 | A_c and n_eff of rows | F-27 |
| 24 | slot warm-up bars by TF | F-17, AI-5 |
| 25 | where a 0.95 cap would bind | F-28, AI-4 |
| 26 | event-window overlap | F-25 |
| 27 | placebo hash quality | F-65, AI-9 |
| 28 | three-way verdict | F-67 |
| 29 | coverage ring and Wilson on n_eff | F-42 |
| 30 | on-chart verdict resolution | F-67, AI-10 |

---

## Part E · Architecture issues

Each item names the ARCH or ledger text, what the maths shows, and a proposed resolution. None is applied silently above: where a formula needed a decision, it is marked **[spec-fill]** and points here. Severity: **H** changes behaviour or a gate; **M** a budget, a definition or wording that a builder could get wrong; **L** cosmetic or mock-up text.

| # | Sev. | Where | Finding (with the arithmetic) | Proposed resolution (for the lead architect) |
|---|---|---|---|---|
| AI-1 | H | ARCH §11.2 CMR / CMR_H; C-28; A-18 | E12 derived the CMR bands 0.07 / 0.135 as the CRR bands 0.05 / 0.10 translated at the median stop S ≈ 1.9 A and E12's EM = 1.4 A, which is the median move at **H = 12** (CRR ≈ 0.74·CMR). A-18 redefined EM_H = A·M_{H,g} at the selected H (≈ 3.3 A at H = 60). The same bands applied to the new EM are about 2.3× more lenient at H = 60: CRR 0.05 / 0.10 correspond to CMR 0.029 / 0.058 there (EX-11; 0.019 / 0.037 at H = 120). Also CMR and CMR_H are one number with two thresholds. | Under "Fixed contracts", either (a) keep E12's H = 12 move for CMR only (EM₁₂ = A·M_{12}), or (b) state the fixed-contract bands as CRR-equivalent, CMR_OK = 0.05·1.9/M_{H,g} and CMR_POOR = 0.10·1.9/M_{H,g}. Keep CMR_H > 0.10 (E17 A7 (c)) as the separate horizon check. Default sizing (risk-based) is unaffected. |
| AI-2 | H | ARCH §10.3 monotone projection (D-15) | PAV at the 7 bucket midpoints does not guarantee "a farther target never shows a higher value": p_disp jumps at bucket edges by the shift difference. EX-18: midpoints stay decreasing (PAV is a no-op) but p_disp(1.7499) = 0.712 < p_disp(1.7501) = 0.782. | Apply weighted PAV (weights 50 + n_b) to the **shifts** (non-increasing in b). Because p_prior is decreasing in d, this guarantees global monotonicity for every lvr and needs no evaluation of the prior at midpoints (EX-18: both sides of 1.75 read 0.729). Report its effect in P6-P1 as planned. |
| AI-3 | M | ARCH §6.1, §6.4 vs §10.4; §6.4 pending row; §10.4 "H ≤ 92" and "the last W_cal bars" | Blocks are keyed on τ (calendar time) but 𝒲 is defined in bars; τ advances across weekends and holidays without bars, so window membership needs a bar stamp per block (F-49 adds two, 144 floats). §6.1/§6.4 say 135 statistics per block and B_max ≤ 250 (33,750 floats); §10.4 lists 142 statistics and "≤ 252 blocks (worst case H = 20 on a 1h chart) → ≤ 36,000 floats". Recomputed (EX-21): 142 statistics; on the grid the worst is 127 blocks (H = 20, 1h/4h) = 18,034 floats at 142 (18,288 at 144); 252 occurs at Custom H = 10; Custom H = 5 reaches 419 (1h) and 502 (4h) blocks = 71,284 floats at 142 (72,288 at 144; still under the 100,000-element array limit, but double the stated memory). The pending-probe bound is 210 at H = 40 and 196 at H = 100, not ≤ 182. The W_cal floor binds for H < 90, not H ≤ 92. | Use 142 + 2 bar stamps = 144 everywhere; size the block ring for B_max = 502 (or cap Custom H ≥ 10 on charts ≥ 1h); size the probe queue for 210. Correct "H ≤ 92" to "H < 90". |
| AI-4 | H | BUILD_PLAN S10 "p₀ via v2 `f_pot` with μ = 0 and σ = 0.625·√H" | `f_pot` caps its result at 0.95. On the band this binds for d ≤ 0.304 / 0.351 / 0.392 / 0.429 ATR at H = 60 / 80 / 100 / 120 (EX-25): near targets tie in pPrior (rank by distance breaks unless a tie-break by d is added), the DS logits are clipped, and the graded p̂ violates gate clause (b) "uncapped". Also `f_pot`'s `sig` argument is the **per-bar** σ (it multiplies by √h itself); passing 0.625·√H would scale by √H twice. | Implement p₀ as a separate uncapped function `f_p0(d, H) = 2·f_phi(−d/(0.625·√H))` (F-28) and keep `f_pot` out of the prior. |
| AI-5 | H | ARCH §6.3 "pct_ds stays WARMUP until every slot used in the last 500 bars has ≥ 20 sessions"; BUILD_PLAN S6 "≥ 5 occurrences … WARMUP until slots are warm"; N0 "warming up 412/513" | The two documents disagree on "warm" (20 vs 5 sessions), and either way the volatility WARMUP lasts far longer than 513 bars on short TFs (EX-24, CME): 1m 28,114 bars (20 sessions) or 7,414 (5); 5m 6,034 or 1,894; 15m 2,354 or 974; 1h 974 or 629. Since V requires Hys-B ∉ WARMUP, Scalping markers on 1m are effectively unavailable on typical loaded histories under the 20-session rule. The N0 counter would show "513/513" while V still fails. | Decide "warm" = 5 sessions for the WARMUP exit (the ratio uses min(n_j, 20) sessions, as specified in F-17), print the true counter in N0 ("volatility slots 3/5 sessions"), and add the 1m warm-up to P6-M2's marker-availability measurement. |
| AI-6 | M | ARCH §6.3 / §9.2 "tercile WARMUP → U0" | Ring appends require a valid g_s, so while g_t is in warm-up the pooled rings are empty too: the U0 trigger as written never shows a band. E1 §11.4 specifies U0 "when per-tercile history is too short". | Trigger U0 when n_eff of R_{H,g_t} < 10 but the pooled count is ≥ 10 (F-40). |
| AI-7 | L | ARCH §6.2, §8.3 "E6's d50 is 3.40 ATR at H = 60"; d_app fallback | E6 fitted d50 = c·H^β on H ∈ {3, 5, 10, 20} only; values at H ≥ 40 are extrapolations (at H = 60, 3.405 vs RESEARCH 3.397 and p₀ 3.265; at H = 120, 5.054 vs p₀ 4.618, EX-04). Also the fallback never binds: when lvr is invalid the cell is NONE, so pPrior = p₀ always exists whenever d does. | State "extrapolated" next to the H ≥ 40 values; either delete the d_app fallback or document it as dead code kept for a future lvr-only cell. |
| AI-8 | M | ARCH §10.2 resolution "at exactly t₀ + H"; §9.3 coverage scoring | The engine is gated by `dataOK`; if it does not run on the resolution bar, `ta.highest(high, H)` on a later bar covers a shifted window and the outcome is wrong. | Resolve on the first engine bar with j = (bars since issue) − H using `ta.highest(high, H)[j]`; discard (and count) probes whose window contains a GAP/HOLE flag; same rule for coverage origins (F-46). |
| AI-9 | M | ARCH §12.8 "an integer hash of τ" | Unspecified. A linear congruential hash of τ = τ₀ + j·H gives lag-1 autocorrelation +0.99 and runs of 186-1,113 identical sides (EX-27), i.e. a trending, not random, placebo. | The two-round quadratic hash of F-65 (balanced, lag-1 within ±0.012, runs ≈ fair coin). |
| AI-10 | M | ARCH §12.8 three-way verdict; §12.7 "Placebo … verdict" | The two-ledger CS is not specified (F-67 fills it; RT_math replaced the union bound with the paired-block statistic ARCH and P6-M1 name). Its resolution on one chart: with ≤ 300 records per ledger the difference CS is at least ±0.26 R at σ_R = 1 (EX-30, paired; ±0.39 R with the union bound); NO MATERIAL EDGE (±0.02 R) needs ≈ 78,000 records per ledger. The on-chart verdict will read INCONCLUSIVE with an MDE of 0.3-0.8 R essentially always; BEATS/WORSE fire only for effects of ≳ 0.3 R. | Keep the builder, print the MDE prominently, and say in the user guide that the kill rule (P6-M1) is decided offline on pooled data, not by the on-chart line. |
| AI-11 | L | ARCH §10.5 deff = V/Σp̂(1 − p̂) | With few blocks or negatively correlated blocks deff can fall below 1, which would loosen clauses (a), (g) and the K4 interval below iid. | Floor deff at 1 (§A8, B12.3). |
| AI-12 | L | ARCH §12.7 "6/14 … [24–66%]"; §11.2 weekend "≈ 0.13 R"; §6.2 d_app "5.06" | Wilson 95% for 6/14 is [21–67%] (EX-20); the weekend example is 0.139 R (EX-07); d_app(120) = 5.054. Mock-up strings should be produced by the formatter, not typed. | Regenerate mock-up numbers from `apex_math_reference.py` when the user guide is written. |
| AI-13 | L | ARCH §11.2 CRR′ "k_j = bars from entry to break j"; "(t, t + H]" | The time origin of N(k) and the horizon end for BALANCED (entry t + 2, exit at t + 1 + H) and the bar offset of a future break are not defined. | F-24 (k_b = ⌈(T_b − T_e)/Δ⌉) and F-58 (horizon from the entry bar to the emission bar + H). |
| AI-14 | L | ARCH §4.1 "`ta.pivothigh/low` … with the leftmost-wins correction" | If TradingView's `ta.pivothigh` is strict on the right (undocumented, C-23), a post-filter cannot recover a leftmost-equal pivot it rejected. | Compute the pivot condition directly with `ta.highest` (F-08). |
| AI-15 | L | ARCH M05, M07, M08 | The region span bound (v2 `clusATR` 0.75 ATR), the FVG minimum size (v2 0.15 ATR; E3 tested 0.10) and the ER20 thresholds (E4 §6.5 percentile hysteresis vs row 93's absolute 0.46/0.36) are not stated. All carry weight 0. | F-14b keeps 0.75; F-11 keeps v2's 0.15; F-21 uses E4 §6.5. |
| AI-16 | L | ARCH §8.3 N11 "needs ≤ 3.4" | The RESEARCH crossing moves from 3.0 to 3.8 ATR as lvr moves from +0.3 to −0.3 (EX-04). | Compute the N11 threshold live from the active prior. |
| AI-17 | M | ARCH §11.2 drag_R = −CRR′/(1 + CRR′) vs §12.8 O7 net R = (s·(exit − fill) − c)/S | The drag is E12's zero-edge expectation in E12's R unit S + c (E12 A7: R_net = (d(exit − entry) − c)/(S_e + c)); the O7 ledger, the placebo and the quoted E16/E17 records use R = S, where the zero-edge expectation is −CRR′. One tooltip therefore compares numbers in two units: −0.123 vs −0.140 R at CRR′ 0.14 (EX-10). | Print drag_R = −CRR′ (the O7 unit) on markers and in N13, so the drag, the live record, the placebo and the tested record share one R. Keep CRR's bands (they are ratios). |

**Status after the Phase 4 red teams (RT_math, 2026-12-03):** AI-2, AI-3, AI-5, AI-8, AI-14 were applied in ARCH by RT_pine; AI-1 (as CRR′_fix, A-21), AI-7, AI-11, AI-12, AI-16, AI-17 by RT_math; AI-10 is resolved by the paired F-67. AI-4 (`f_pot` cap) is a BUILD_PLAN S10 instruction, corrected there. RT_math also changed gate clauses (e)/(e′) to equivalences (B12.3; ARCH A-22).

**RT_math pass 2 (2026-12-04; checks in `apex/APEX_TESTS/math/rt_math2_checks.py` and `.out.txt`):** AI-17 is superseded. The drag is −CRR, not −CRR′, and the break term is the separate gap-risk readout gap_R (F-57, §A3). The race display is the joint triple (F-34). The placebo is permission-matched and F-67 compares R before costs (F-65, F-67). MDEs include the 0.02 R margin (F-67, EX-28). `apex_math_reference.py` is unchanged, so its SHA-256 prefixes stay valid. Its EX-28 line prints the margin-free MDE 0.298; the margin-inclusive 0.318 is R2-4.

**Checked and consistent** (no issue): every geometry and cost number of the ARCH §12.7 marker tooltip (EX-09); the break-even worked example (EX-10); d* = 0.05 ATR; the crossings 3.40 / 3.27 ATR; d_app at 20-100; W_cal at H = 100 and 120; the pending bound at H = 60 and 120; u/n = 0.0500 at n = 5,180, deff 5; the 790 / 5,180 / 8,950 sample sizes; the cone ring memory (95,040 floats at H = 120); the history needed for NORMAL and PROVISIONAL cones; E11's n_eff ≈ 2.1 / 2.0; S10's Π(1, 2; 20) = 0.659 assert; the survival example ≈ 0.07 at 24 bars and the halt cost ≈ 0.01 R; the zero-drift median-move constant 0.4216.

---

## Part F · Provisional dependencies of this document

| Flag | Formulas that change if the pending verification reverses |
|---|---|
| [P-E17] (resolved 2026-12-05: E17 VC after R10 + R10b) | nothing pending. All listed items stand: F-20 shock window (descriptive evidence, B4 rule 4 minimum), F-36, F-40 15m cap (now also the CME 5m-1h cap at H ≥ 40, R10.5), F-55 stop geometry, F-57 CMR_H limit, F-63 O7 fills, the horizon grid and Auto H (Swing 60 a disclosed post-TEST judgement) |
| [P-E2] | none of the formulas; only the static record text of the marker tooltip (ARCH §12.7) |
| E14 (cleared: VC 2026-12-04, PineTS only) | the Pine mechanics behind F-18, F-26, F-37, F-38 (rings, Hys-B, HTF read, Hazen builtin parity) still change if the user's TradingView compile or Bar Replay disagrees with PineTS |
| E13 (cleared: VC on DOL v2; APEX run in Phase 6) | no formula; any "non-repainting" wording waits for VALIDATION_PLAN AC-4 and AC-7 |
| exploratory | the gate parameters (B12.3, atlas 13 R8-G; P6-P1), √k interpolation (F-39; P6-F1), the cone window rule W_g = 33·H (E1 §8.3 post hoc), survival-weighted break costs (F-58; P6-B1), the PAV projection (F-50; AI-2) |

*End of APEX_MATHEMATICS.md. Every number is quoted from the cited report sections or computed here by `apex/APEX_TESTS/math/apex_math_reference.py` from published coefficients. No new experimental result is claimed.*
