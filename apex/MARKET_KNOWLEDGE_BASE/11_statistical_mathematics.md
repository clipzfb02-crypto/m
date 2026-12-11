# 11 · Statistical Mathematics

**Author role:** R5, quantitative mathematics and statistical modelling.
**Covers:** APEX ULTIMATE spec §10 (statistics and quantitative mathematics) and §20.2 (statistical protections). Also linked to §13 (decision engine), §14.3 (forecast uncertainty), §15 (probability and calibration) and §20.1 (required tests).
**Status:** research knowledge base (Phase 3). No production code was edited.
**Revision:** resume pass, 2026-11-28. The interrupted draft was checked number by number against its raw outputs and the study reports.
- Four errors were corrected:
  - the P² error range;
  - the Hill α̂ range;
  - the stochastic-approximation tracker range;
  - the Poisson-Gamma parameterisation for λ₀ ≠ 1.
- The S3 band hypothesis predicted the wrong direction of Gaussian miscoverage; it was re-specified.
- The now-final x1_tv_validation and x1_behavioral reports were integrated.
- Three items were added: HAC / Diebold-Mariano (§3.20), drift monitoring (§3.17) and online higher moments (§3.5).
- Every feature now uses exactly the required fields, and every validation experiment states all eight design elements.

**R10 review:** 2026-11-29. Independent red-team corrections were applied in place, keeping this structure. Each change, the recomputations and the residual concerns are listed in "Red-team review (R10)" at the end. R10's scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_stats11_tools/` (`math_checks.py`, `data_checks.py`, `gc_check.py` → `out_*.txt`); numbers marked **[R10]** come from there.

**Evidence conventions used in this document**
- **[study:key]**: a number from a combined study report at `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/<key>.final.md`, or `<key>.md` for the x1 lenses.
  - It is quoted with its sample and dataset.
  - "Verified by study" means the study's researcher B re-checked the source.
  - Every study number used here was re-located in the report text in this session.
- **[R5]**: a number computed by R5 in this session or in the interrupted draft session. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r5_stats_tools/`. Each script maps to one output:

  | Script | Output |
  |---|---|
  | `dist_stats.py` | `out_dist.txt` |
  | `dep_stats.py` | `out_dep.txt` |
  | `regr_check.py` | `out_regr.txt` |
  | `verify_formulas.py` | `out_verify.txt` |
  | `quantile_check.py` | `out_quantile.txt` |
  | `outliers.py` | `out_outliers.txt` |
  | `btc_jump_check.py` (resume pass) | `out_btc_jump.txt` |
  | `r5_extra.py` (resume pass) | `out_extra.txt` |
  | `gauss_cover.py` (resume pass) | `out_gauss_cover.txt` |
  | `nw_lag_check.py` (resume pass) | `out_nw_lag.txt` |

  - The scratchpad can be cleared. The lead should copy the folder into `apex/validation/python/r5_stats/` if it is to be kept; R5 was not assigned that path.
  - Real data used by [R5]:
    - CME ES, NQ, RTY, YM, CL and GC continuous 1-minute bars, 2026-01-20 → 2026-04-15, in UTC, 66-84k bars per symbol (`study/amt_data/cme/`), aggregated to 5, 15 and 60 minutes.
    - BTCUSD 1-hour bars, 2017-01-01 → 2025-01-07, 70,272 returns (`study/session_data/btc_1h.pkl`).
  - [R5] numbers marked **synthetic** check formulas only. They are not market evidence.
- **[E1-wip]** (tag kept for traceability): holdout numbers from the APEX experiment E1 (forecast paths, role R8), read from `apex/validation/python/experiments/E1_forecast_paths/out/summary.md`.
  - Its pre-registration is frozen in `apex/research/experiments/E1_forecast_paths.md` §1.
  - **R10 update (2026-11-29):** the results have since been appended to that report (§2-§12) and red-teamed by R10, including a rerun on repaired data that left every conclusion unchanged. R10 re-checked every E1 number used here against that report and corrected the band-coverage ranges and the minimum band window (see the R10 section). E1's band-window rule (§8.3) is post-hoc (exploratory, on a seen holdout) and still needs Phase-6 confirmation.
- **[docs]**: the local Pine v6 reference mirror at `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/jabez4jc_pinescriptv6/`. The claims used here were re-opened this session:
  - `reference/ta.md`: `ta.dev` is the mean absolute deviation from the SMA; `ta.percentrank` returns `na` if the window contains `na`; `ta.linreg` = intercept + slope·(length − 1 − offset).
  - `language/type_system.md`: comparisons round floats to nine fractional digits.
  - `reference/math.md`: a `math.random` seed gives a repeatable sequence.
  - `reference/time.md`: `time(..., bars_back)` accepts −1 to −500 for expected future bar times.
  - `writing_scripts/limitations.md`: 500 ms per loop per bar.
- **Unverified**: classic statistical references cited from knowledge, whose primary texts could not be opened this session (publisher, author and encyclopedia hosts are not reachable from this environment). Each is marked "(unverified)" in §9. Where possible its formula was checked numerically (`verify_formulas.py`, `r5_extra.py`).
- Line numbers in the existing engine refer to the frozen copy `brief/baseline_v2.pine`.

---

## 1. Scope and role in APEX

The specification asks every APEX model to have "a defined target, sample, horizon and validation method" (§10). It also asks for an honest separation of "heuristic score, relative ranking, model confidence, empirically calibrated outcome probability" (§15).

This document supplies the mathematics for both:
- the estimators;
- their Pine-feasible online forms;
- their numerical pitfalls;
- the statistical protections the validation phase must apply.

The model-card template that every APEX model must complete is in §5.2.

**Module map used in this document.** These are R5's proposed IDs; the architect may rename them.

| ID | Module (spec name) | What this document gives it |
|---|---|---|
| M0 DATA | Data quality and integrity (spec §13.2 "explicit data-quality weights", §21) | Roll-gap and bad-print detection; a κ cue; zero-return and tick-discreteness checks; a missing-volume flag; the drift monitor's data side |
| M1 NORM | Feature normalisation (spec §13.1) | Volatility units (ATR, blended unit, forward variance); robust scale (MAD); robust z; percentile rank; bounded transforms |
| M2 REGIME | A. Market Regime Score | Volatility-state statistics with hysteresis; the evidence that trend labels do not persist; regime-conditioned estimates with partial pooling |
| M3 BIAS | B. Directional Bias Score | Drift shrinkage; the redundancy algebra of trend descriptors; offset logistic models behind gates |
| M4 DOL | C/D. Buy-side and sell-side Draw Scores, PoT, race | Base rates; Beta-Binomial and partial pooling; calibration of any probability label |
| M5 SETUP | E. Setup Quality Score | Feature interactions; multiple-testing discipline for setup filters; R-expectancy tests |
| M6 FQ | F. Forecast Quality Score | Proper scoring rules; the calibration hierarchy; reliability; sample-size rules |
| M7 FCST | Forward projection (spec §14) | Drift shrinkage; horizon-specific empirical error quantiles; coverage tests |
| M8 CAL | Probability and calibration (spec §15): ledger and self-grading | Shadow-ledger statistics; design effect; confidence sequences; gated online Platt scaling; mirror control; drift monitor |
| M9 RISK | Risk and execution (spec §16) | Transaction-cost sensitivity; gross and net R; break-even cost |
| M10 INTER | Intermarket (spec §12) | Correlation estimators and their measured instability |
| MV | Offline validation harness (spec §20, Phase 6; Python plus the PineTS runtime in `pine_harness`) | Walk-forward with purge and embargo; HAC/DM; bootstrap; Monte Carlo; DSR; PBO; Holm/BH |

**Notation (used throughout).**
- Bar t ends at its confirmed close, the `barstate.isconfirmed` tick. O, H, L, C are its prices.
- Log return: r_t = ln(C_t/C_{t−1}).
- True range: TR_t = max(H_t, C_{t−1}) − min(L_t, C_{t−1}). ATR_n is Wilder's RMA of TR: ATR_t = ATR_{t−1} + (TR_t − ATR_{t−1})/n.
- τ = `syminfo.mintick`. H = the forecast or outcome horizon in bars.
- 1{·} is the indicator function. Φ and φ are the standard normal CDF and density. σ(z) = 1/(1 + e^{−z}) and logit(p) = ln(p/(1 − p)).
- **Knowable at** is the first bar close at which a value can be computed from the data available then. Learning updates happen only at an outcome's **resolution bar**: the first touch, or t + H.

**Seven governing facts from the evidence.** These set the defaults of this document.
1. **At chart horizons, direction is close to a random walk, but volatility is strongly structured.**
   - Trend labels (ER, CHOP, Hurst) have ≈ 0 correlation between consecutive windows: ER −0.04 … +0.01 on 23 series.
   - The volatility state persists: consecutive-window correlation of 0.49-0.80 [study:quant_regime: 23 series of CME futures, EURUSD and daily indices].
   - [R5]: equity-index futures have variance ratios VR(4) and VR(12) with heteroskedasticity-robust |z*| ≤ 1.43 on every series at 1-60 minutes. The lag-1 ACF of |r| is 0.16-0.42 on all of them (§3.7-3.8).
2. **The baseline that matters is a random level at the same distance.**
   - Base rates are high. A level 1, 2 or 3 ATR away is traded through within 30 bars 75-80%, 54-62% and 39-47% of the time [study:skeptic, CME futures and EURUSD].
   - This matches Brownian first passage, 2Φ(−κd/√H), with κ = 1.39-1.54 [study:skeptic].
3. **Out of sample on clean data, learners do not beat a well-calibrated distance baseline.**
   - The distance-matched baseline has calibration slope 0.93-1.04 on all 13 clean datasets (14 datasets in all, 76,181 candidate probes; the 14th is GC 1-hour with roll gaps) [study:calib_ml].
   - Ungated learners lose log-loss: unregularised online SGD scores −3.6 … −5.5%.
   - Gated learners cost ≤ 0.26% on clean data. On a corrupted base (GC 1-hour with roll gaps) they rescue +5.6 … +10.5% [study:calib_ml].
4. **Drift estimated from recent bars is noise that hurts.**
   - Removing the 50-bar drift improves PoT log-loss by +3.66% on all 6 CME symbols [study:quant_pot]. 95% CI +2.99 … +4.32% by day-block bootstrap over 326 symbol-days (+2.32 … +4.82% clustered by calendar day); about 1.2 M rows, 5-minute bars, H = 30.
   - Extending the drift as a path also loses. Rolling-OLS drift paths (50-200 bars) have holdout MAE 1.07-2.18× the random walk on CME 5-minute, CME 1-hour and BTC 1-hour bars at H = 20-120. No method beat the random walk [E1-wip, 42,459 CME 5-minute holdout origins].
5. **Fat tails make Gaussian bands wrong in a level-dependent way.**
   - With a causal EWMA σ, ±1.2816σ√H covers 0.82-0.88 of H-bar returns instead of 0.80 on CME 5-minute bars at H = 1-60. The excess is significant at H ≤ 30 (≥ 3.2 batch-means SE); at H = 60 it is only 1.1-2.6 SE [R10 `out_data_checks.txt` §1].
   - ±2.5758σ√H covers 0.96-0.98 instead of 0.99, 2.1-10 SE below nominal [R5 `out_gauss_cover.txt`, about 16k overlapping origins per series; SEs by R10].
   - BTC 1-hour under-covers at 90 / 95 / 99% once H ≥ 30 (0.87 / 0.90 / 0.95, 6.7-12 SE below nominal). At 80% it is at or just below nominal: 0.792 ± 0.022 at H = 30 (−1.4 SE) and 0.778 ± 0.032 at H = 60 (−2.7 SE) [R10].
6. **Overlapping outcomes and repeated looks inflate apparent evidence.**
   - Every-bar 30-bar outcomes have a design effect of about 4 [R5].
   - Re-checking z ≥ 2 after every record yields a false "edge" on 10-20% of null runs [study:calib_ml].
   - A two-window "drift changed" rule read the same way false-alarms on 77-99% of null paths [R5 `out_extra.txt`].
7. **Statistics cannot catch look-ahead.** A deliberately leaky oracle with Sharpe 35 survives the deflated Sharpe ratio and PBO [study:skeptic, citing Gençay 2026, abstract re-read by study B]. Construction rules (§3.27) are the only protection.

---

## 2. Classification table

Classes:
- E = established mechanics or exchange documentation;
- A = academic or statistical evidence;
- D = discretionary practitioner theory;
- C = contested or unsupported by tests.

The grade measures the evidence for the concept's **role in APEX**, not the mathematical correctness of the estimator, which is a theorem in most cases.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Welford and EWMA running moments | A | strong | yes | Exact online mean and variance; the infrastructure for every z-score and ledger |
| Standard deviation as volatility scale | A | strong | yes | Efficient under normality, but inflated by jumps: SD/(1.4826·MAD) = 1.51-2.22 on real returns [R5] |
| Median absolute deviation (MAD) | A | strong | yes | Robust scale with 50% breakdown. `ta.dev` is NOT MAD: it is the mean absolute deviation from the SMA [docs] |
| Z-score / robust z-score | A | strong | yes | A normalisation transform, not a probability. Needs bounding (tanh or percentile) |
| Percentile rank / rolling quantiles | A | strong | yes | Scale-free and distribution-free. Built-ins are exact over a lookback [docs] |
| P² streaming quantile | A | moderate | yes | Median error 0.11-0.51% on stationary synthetic streams; 9-12% on real intraday \|r\| [R5]. Not recommended |
| Fat tails: skewness, kurtosis, L-moments, tail index | A | strong (existence) / weak (as features) | yes | Excess kurtosis is unstable: ES 5-minute 343 → 4.9 after trimming 0.1% [R5]. Use L-kurtosis τ₄ for diagnostics |
| Online higher moments (Pébay update) | A | strong (method) | yes | One-pass, exact to about 1e-14. Naive power sums keep only about 4 significant digits of kurtosis on a near-constant series (relative error 1.1e-4) [R5] |
| Gaussian prediction bands ±zσ√H | A | strong (negative) | yes | Over-cover at 80% (significant at H ≤ 30 on CME; BTC from H = 30 is at or below nominal) and at 90% (significant only at H = 1); under-cover at 99% on every series [R5; CIs by R10]; E1's Gaussian σ-clock band at nominal 80% covered 0.79-0.88 (CME 0.81-0.88, BTC 0.79-0.83) [E1-wip] |
| Empirical-quantile forecast bands | A | moderate | yes | Within about 2-3 pp of nominal only once the window holds ≥ 25 independent horizons, i.e. W ≥ 25·H origins (post-hoc, E1 §8.3). Pre-registered minimum W: 1,000-4,000, or never (U1 at k = 120) [E1-wip] |
| Volatility normalisation (ATR, blended unit, volatility clock) | A | strong | yes | The single most useful transform. ATR14 alone is biased by mean reversion of volatility [study:quant_regime] |
| Return autocorrelation | A | strong (≈ 0 at chart horizons) | yes | A diagnostic, not a signal. The real structure is \|r\| autocorrelation (volatility clustering) |
| Variance ratio (Lo-MacKinlay) | A | strong | yes | Robust z* ≈ 0 for index futures; BTC 1-hour VR(4) = 0.920, z* −4.09 [R5]. A rolling VR or Hurst label is noise [study:quant_regime] |
| Hurst-exponent regime labels | C | none (as classifier) | yes | Simulated SD 0.069 at w = 96; labels a random walk "persistent" on 12-16% of bars [study:quant_regime] |
| Pearson / Spearman correlation | A | strong (method) | yes | Rolling-correlation dispersion is 2.1-8.5× the bivariate-normal benchmark [R5] but only 1.2-1.6× a time-shuffled null that keeps the fat tails [R10]. The sign flips in 28-60% of windows for ES-CL and CL-GC [R5] |
| Correlation stability gate | A | weak | yes | Required before any intermarket use (spec §12). The thresholds are an untested R5 rule, and the dispersion must be judged against a shuffled null, not against 1 [R10] |
| OLS linear regression (rolling) | A | strong (method) / weak (as signal) | yes | The slope is a parabolic-weighted mean return, with corr 0.91-0.95 to ROC over the same window (exact identity) [R5] |
| Regression t-statistic / R² as "trend significance" | C | none | yes | On a driftless random walk, \|t\| > 2 in 83% of 50-bar windows and the median R² is 0.44 [R5, synthetic]. Never display |
| Regression-drift path extrapolation | C | strong (negative) | yes | Holdout MAE 1.07-2.18× the random walk [E1-wip] |
| Huber robust regression (IRLS) | A | moderate | yes | Feasible in Pine. Same slope sign as OLS in 98.2% of ES 5-minute windows [R5]: little difference on clean data; the benefit on spiky data is untested |
| Theil-Sen / repeated-median regression | A | moderate | yes | O(n²) per bar. 95.1-95.6% sign agreement with OLS [R5]. Research only |
| Conditional probability with a distance-matched base rate | A | strong | yes | Every displayed rate must be shown against its base rate [study:skeptic] |
| Beta-Binomial updating with shrinkage | A | strong | yes | The posterior mean (k + m·p₀)/(n + m) is already in the engine (`priorM = 30`) |
| Poisson-Gamma lift shrinkage | A | strong | yes | Replaces the noisy `f_calMult`, whose α = 2 is far too weak [study:calib_ml] |
| Empirical-Bayes partial pooling | A | strong | yes | +1.79% log-loss for a volatility-state split [study:quant_pot]. Best design: time-of-day rows plus the blended unit [study:quant_regime] |
| Offset logistic / probit models | A | strong (method) / moderate (benefit) | yes | Only behind a prequential gate [study:calib_ml] |
| Unregularised online SGD logistic | C | strong (negative) | yes | −3.6 … −5.5% log-loss on 13 clean sets [study:calib_ml] |
| Gated online Platt scaling (2-parameter ONS) | A | moderate | yes | Costs ≤ 0.23% on clean data; +5.6% on a broken base [study:calib_ml] |
| Feature interactions | A | weak | yes | Need about 4× the data of main effects. Test only pre-registered interactions |
| Regime-conditioned statistics (stratify + pool) | A | moderate | yes | Key on volatility and the clock, not on trend labels [study:quant_regime] |
| Exponential forgetting (discounted Beta-Binomial, EWMA rates) | A | moderate | yes | Effective memory 1/(1 − λ). Trades variance for adaptivity; no era effect was found to adapt to [study:x1_behavioral] |
| Two-window drift monitor, read after every record | A | strong (negative as specified) | yes | False "changed" on 77% (N = 1,000) to 99% (N = 3,000) of null paths at \|z\| ≥ 2 [R5]. Needs an anytime boundary |
| Proper scores (Brier, log-loss), reliability, calibration slope | A | strong | yes | The only legitimate basis for a "probability" label (spec §15) |
| Wilson interval | A | strong | yes | Exact coverage 0.957-0.979 at n = 20 (0.935-0.979 over n = 20-300), where Wald drops to 0.456 (n = 20, p = 0.97) [R5, exact computation; re-computed by R10] |
| Design effect / overlap-aware variance | A | strong | yes | deff ≈ 4 for every-bar 30-bar touch outcomes on ES/NQ 5-minute [R5] |
| HAC (Newey-West) variance | A | strong | yes | Lag H−1 … 2H matches batch means: deff 3.8-4.4 vs 4.1-4.5 (ES/NQ 5-minute, H = 30) [R5] |
| Diebold-Mariano paired forecast comparison | A | strong | yes (offline; paired grid in Pine) | Cancels the shared price path. Used by E1 with HLN correction [E1-wip] |
| Cluster-robust SE across symbols (calendar-week clusters) | A | strong (method) | yes (offline) | 6 CME symbols count as 3.1 effective; the 4 equity indices as 1.9 [study:x1_tv_validation, 149 grid points: indicative] |
| Confidence sequences (anytime-valid) | A | strong | yes | Peeking at z ≥ 2 gives a 10-20% false "edge" [study:calib_ml]; the boundary fixes it |
| Power / minimum detectable effect (MDE) | A | strong | yes | Anytime MDE ≈ 3.9 SE. Per-chart MDE 5.5-9.5 pp vs effects of 2-5 pp [study:skeptic, x1_tv_validation] |
| Mirror / placebo paired control | A | moderate | yes | False alarms 13.5% → 0.3-0.7% on 288 real null paths, with more power [study:skeptic] |
| iid bootstrap | A | strong (negative for dependent data) | yes | Understates the SE of overlapping outcomes by about 2× [R5] |
| Block / stationary bootstrap | A | strong | yes (offline) | Matches batch means (deff 4.0 vs 4.2) [R5]. Offline only |
| Monte Carlo (synthetic nulls, sign-flip and mirror series) | A | strong | yes (offline) | The tool used to validate every test in the study |
| Bonferroni / Holm (FWER) | A | strong | yes | FWER 0.046-0.048 vs 0.922 unadjusted, m = 55 [R5, synthetic] |
| Benjamini-Hochberg (FDR) | A | strong | yes | FDR 0.046, with more power than Holm [R5, synthetic] |
| Deflated Sharpe Ratio | A | strong (theory) | yes (offline) | Needs the number of trials. The expected-maximum approximation is within 0.0022 of Monte Carlo (≤ 6% relative) [R5, synthetic; R10 exact check]. A confidence level, not a probability of skill |
| Probability of Backtest Overfitting (CSCV) | A | strong (theory) | yes (offline) | Noisy in a single study: 0.15-0.72 under a pure null [R5, synthetic] |
| Walk-forward / prequential evaluation | A | strong | yes | Prequential grading is the in-Pine analogue |
| Purging and embargo | A | strong | yes (offline) | Mandatory whenever labels span H bars |
| Look-ahead / leakage / survivorship rules | E/A | strong | yes (by construction) | Not detectable statistically [study:skeptic] |
| Transaction-cost sensitivity | E/A | strong | yes (needs a cost input) | Gross per-trade content of OHLCV signals is 0.07-1.50 index points vs a 2-point friction on MNQ [study:skeptic, citing Mesfin 2026] |
| "PoT capped at 95%"; a "probability" shown without a base rate | C | none | n/a | A marketing convention, not a model property [study:quant_pot, skeptic] |

---
## 3. Features

Each validation experiment lists the eight design elements:
1. H (hypothesis);
2. Outcome;
3. Sample;
4. Horizon;
5. Baseline;
6. Metric;
7. Test;
8. Pass.

The common protocol (data, walk-forward, block variance, Holm) is in §8.

### 3.1 Running moments: mean, variance and standard deviation (Welford, EWMA, ring buffer)
- **Classification:** A; strong (method). This is infrastructure.
- **Definition:**
  - Sample mean: x̄ = (1/n)Σx_i.
  - Unbiased variance: s² = Σ(x_i − x̄)²/(n − 1). Biased (population) variance: Σ(x_i − x̄)²/n.
  - Pine `ta.stdev` and `ta.variance` default to `biased = true` [docs].
- **Market mechanism:** None in itself. It is the scale against which moves are judged.
  - Returns are heteroskedastic, so any fixed-window SD lags regime changes.
  - An exponentially weighted SD adapts faster but is noisier.
  - Nobody is "on the other side". This is measurement.
- **Mathematical implementation:**
  - **Welford (expanding), exact and stable:** n ← n + 1; δ = x − m; m ← m + δ/n; M₂ ← M₂ + δ·(x − m); s² = M₂/(n − 1).
  - **Windowed, on a ring buffer of length W.** When x_old leaves: n ← n − 1; δ = x_old − m; m ← m − δ/n; M₂ ← M₂ − δ·(x_old − m).
    - Removal accumulates rounding error.
    - Recompute two-pass from the buffer every W bars, and floor M₂ at 0.
  - **EWMA (incremental, West-type):** δ = x − m; m ← m + αδ; v ← (1 − α)(v + αδ²).
    - α = 1 − 0.5^{1/h} for a half-life of h bars.
    - Warm start: α_t = max(α, 1/t). This gives the cumulative mean for the first 1/α bars.
    - RiskMetrics uses λ = 1 − α = 0.94 on daily data [study:quant_pot, citing RiskMetrics 1996].
  - **Defaults:**
    - returns: W = 50, which matches the engine's `potLen` (declared at line 184, used at line 916), or an EWMA half-life of about one session;
    - ledger accumulators: expanding Welford.
  - **Knowable at:** bar t close.
    - On the realtime bar, `ta.*` includes the unclosed bar.
    - Confirmed logic must read `[1]`, or update only when `barstate.isconfirmed`.
- **Required data:** close (or any series). No volume.
- **Pine v6 availability:** feasible.
  - Built-ins: `ta.sma`, `ta.stdev(src, len, biased)`, `ta.variance`, `ta.ema`, `ta.rma`, `math.sum` and `array.stdev/variance/avg` [docs].
  - Welford and EWMA need `var float` state or a `var array<float>`.
  - `var` state rolls back on each realtime tick and commits at the close [docs: execution_model.md, "rollback"].
  - Cost: O(1) per bar.
- **Proxy limitations:** Not a proxy. The numerical pitfalls are:
  1. Pine floats have "internal precision of 1e-16", and **comparison operators round float operands to nine fractional digits** [docs: type_system.md].
     - So `if sigma > 0` is false for σ < 5e-10. That is realistic for a price-unit SD on sub-micro-priced crypto tokens.
     - Compute scale on log returns or in ATR units, never in raw price units, before comparing.
  2. The reference's illustrative "Pine equivalent" of `ta.stdev` snaps |x − mean| ≤ 1e-10 to 0 [docs: ta.md].
     - **R10 caveat:** the same listing, identical in both mirrors, returns the constant 15 for 1e-10 < |x − mean| ≤ 1e-4. That cannot be the built-in's behaviour, because it would break `ta.stdev` on log returns. The listing is therefore not a reliable specification, and whether the built-in snaps small deviations is **unverified**.
     - Test it in PineTS and on TradingView (S13) before relying on it either way. Working in log returns or ATR units avoids the question.
  3. Running sums Σx² − (Σx)²/n: [R5] on ES and NQ 1-minute prices (W = 50), the relative error is median 1e-10, max 3e-8.
     - At ×1000 scale it is median 7e-7, max 6e-4.
     - That is acceptable at futures price scales in float64, but worse for large or near-constant series (volume², cumulative sums over 100k bars).
     - Use Welford, or shift the data by a reference value.
     - Welford vs two-pass on 83,860 ES 1-minute returns: relative difference 3.7e-15 [R5].
  4. `ta.stdev` ignores `na`s and uses the last `length` non-na values [docs]. After a data gap, the window silently spans the gap.
- **Useful when:** always, as a component.
- **Fails when:**
  - jumps dominate the window: one news bar inflates the SD for W bars;
  - the series is non-stationary across sessions, so overnight and RTH mix.

  Use robust scale (§3.2) or deseasonalised returns (§3.6).
- **Validation experiment:** (MV unit test, S13)
  - H: the Pine ports equal a float64 two-pass reference.
  - Outcome: per-bar relative error of the mean and variance.
  - Sample: 10 symbols × 3 timeframes, run in PineTS (`pine_harness`) on exported bars. It must include a sub-micro-priced crypto token and a near-constant series.
  - Horizon: every bar of 20k-bar histories.
  - Baseline: numpy two-pass.
  - Metric: maximum relative error and the count of negative variances.
  - Test: a deterministic tolerance check, plus EWMA step response on a synthetic step.
  - Pass: ≤ 1e-9 error; zero negative variances; half-life lag within ±1 bar.
- **Existing evidence:** standard theory. Numerical results: [R5] above.
- **APEX recommendation:** INCLUDE-CORE (M1 NORM, M8 CAL).
  - Use EWMA for adaptivity and Welford for ledgers.
  - Redundancy: overlaps with §3.2 (robust scale) and §3.6 (volatility units). One scale estimator per role (§4).
- **Sources:** [docs] ta.md (`ta.stdev`, `ta.variance`), type_system.md (precision, comparison rounding), execution_model.md (rollback); Welford 1962 (unverified); West 1979 (unverified); RiskMetrics 1996 via [study:quant_pot]; [R5] `out_dep.txt` F.

### 3.2 Median absolute deviation (MAD) and robust scale
- **Classification:** A; strong.
- **Definition:**
  - MAD = median_i |x_i − median(x)|.
  - The consistent normal-scale estimator is σ̂_MAD = 1.4826·MAD, where 1.4826 = 1/Φ⁻¹(0.75).
  - Its breakdown point is 50%, vs 0% for the SD.
- **Market mechanism:** Intraday returns mix a calm bulk with rare jumps: news, rolls, bad prints and thin-session spikes. A robust scale measures the bulk without being captured by those bars. [R5] examples (`out_outliers.txt`):
  - on 2026-03-23 at 11:05 UTC all six CME futures jumped in the same minute (ES +180 bp, z ≈ 60; CL −458 bp);
  - YM printed ±66 bp jump-and-back bars on 2-29 contracts at 06:59-07:00 UTC on 2026-03-18.
    - **R10 correction:** these are off-contract prints, not market moves. They come three days after the unadjusted 2026-03-15 22:00 UTC roll step (YM +59 bp), and their size matches that calendar spread.
    - The same pattern appears in YM (3 jump-and-back pairs) and RTY (12 pairs of ±58-66 bp on 1-16 lots) on 2026-03-15..18 [R10 `out_data_checks.txt` §3; E1's R10 audit, E1 report §2].
    - They show why a robust scale is needed for *data* defects.
- **Mathematical implementation:**
  - **Exact rolling MAD over W bars:**
    - keep a ring buffer b of the last W values;
    - m = `array.median(b)`;
    - fill d_i = |b_i − m|;
    - MAD = `array.median(d)`.
    - Cost: O(W log W) per confirmed bar.
  - **Cheap lagged variant:** MAD* = `ta.median(math.abs(x − ta.median(x, W)), W)`.
    - It uses each value's deviation from the median at its own time.
    - It is biased slightly upward in trends.
  - **Floors:** σ̂ = max(1.4826·MAD, IQR/1.349, k_τ·τ/C), with k_τ = 0.5.
    - This guards against tick discreteness. If more than 50% of values are equal, MAD = 0.
    - [R5]: the share of exactly-zero 1-minute returns is ES 9.5%, CL 10.1%, RTY 6.5%, YM 5.9%, NQ 2.0% and GC 2.3%.
  - **Tail-ratio diagnostic:** ρ_tail = SD/σ̂_MAD. It is 1 for normal data and 1.51-2.22 on CME and BTC returns at 1-60 minutes [R5].
  - **Knowable at:** bar t close (the W values up to and including t).
- **Required data:** any series.
- **Pine v6 availability:** feasible.
  - `ta.median(src, len)` ignores `na` [docs].
  - `array.median`, `array.percentile_linear_interpolation` (for the IQR) and `array.sort` are available.
  - **Pitfall: `ta.dev` is the mean absolute deviation from the SMA**, by its documented Pine equivalent [docs, re-opened this session]. It is not robust: for normal data it equals 0.798σ.
  - Cost: O(W log W) per bar. Measure it with the Profiler (open question 1).
- **Proxy limitations:**
  - None beyond the floor issue.
  - Rousseeuw-Croux Qn and Sn are more efficient (82% and 58% vs 37% for MAD) but cost O(W²) (unverified). They are not needed.
- **Useful when:** standardising a feature that has occasional spikes, such as volume, range or returns, for z-scores or thresholds.
- **Fails when:**
  - the data are discrete or the window is mostly flat (MAD = 0, hence the floors);
  - the window is very short (W < 20, high variance).
- **Validation experiment:** (S7)
  - H: robust-z thresholds (|z_r| > 3) have a more stable exceedance rate across volatility terciles than SD-z thresholds.
  - Outcome: the share of bars exceeding the threshold, per tercile.
  - Sample: 6 CME futures (5-minute and 1-hour) plus BTC 1-hour; walk-forward by month.
  - Horizon: per bar (contemporaneous).
  - Baseline: the SD-z threshold.
  - Metric: the max/min ratio of exceedance rates across terciles.
  - Test: day-block bootstrap CI of the ratio difference.
  - Pass: the robust ratio is lower, and its CI excludes 0.
- **Existing evidence:**
  - [R5] SD/σ̂_MAD = 1.51-2.22 across 24 CME series and 2.02 on BTC 1-hour. The 2.22 is the defective raw GC 1-minute file (§3.7); with the flagged prints removed it is 1.85, so the clean CME range is 1.51-2.15 [R10 `out_gc_check.txt`].
  - The excess kurtosis trimmed at 0.1% falls by one to two orders of magnitude (§3.5).
- **APEX recommendation:** INCLUDE-CORE (M1 NORM; M0 DATA as a spike detector).
  - Never use `ta.dev` as a robust scale.
  - Redundancy: overlaps with the SD (§3.1) and ATR (§3.6). Use ATR for distances and MAD for standardising features.
- **Sources:** [docs] ta.md (`ta.dev`, `ta.median`), array.md; [R5] `out_dist.txt`, `out_outliers.txt`; Hampel 1974 and Rousseeuw & Croux 1993 (unverified).

### 3.3 Z-score and robust z-score (bounded)
- **Classification:** A; strong as a transform. It is never a probability.
- **Definition:** z_t = (x_t − μ̂_t)/σ̂_t. Robust z: z_t = (x_t − med_t)/(1.4826·MAD_t).
- **Market mechanism:** It puts features on a common scale, as spec §13.1 requires.
  - A z-score does **not** map to a tail probability through Φ, because returns are fat-tailed (§3.5).
  - A "6σ" one-hour BTC move occurs on 0.29% of hours, against about 2e-9 under a Gaussian [R5 `out_btc_jump.txt`, 70,072 hours, causal EWMA σ].
- **Mathematical implementation:**
  - Use statistics estimated **before** x_t enters: z_t = (x_t − μ̂_{t−1})/σ̂_{t−1}. Otherwise a spike shrinks its own z (masking).
  - Bounded transform for scoring: b_t = tanh(z_t/c), with c = 2. Then |b| < 1, and z = 2 maps to 0.76. Alternatively use the percentile rank (§3.4).
  - Winsorise inputs at ±k (k = 5) before they enter running moments. This limits spike contamination.
  - **Knowable at:** bar t close.
- **Required data:** any series plus its scale.
- **Pine v6 availability:** feasible, O(1) with EWMA.
  - Use `ta.sma` and `ta.stdev` with `[1]`.
  - Or use `array.standardize` for one-off arrays [docs].
- **Proxy limitations:** z on volume is meaningless when volume is missing or synthetic. FX spot volume on TradingView is tick count or venue-specific, so M0 must supply a volume-quality flag.
- **Useful when:** combining heterogeneous features, or detecting abnormal bars (spec §9, "abnormal price movement").
- **Fails when:**
  - it is treated as Φ(z);
  - the series has heavy seasonality: a 09:30 ET bar always has a large z unless deseasonalised (§3.6).
- **Validation experiment:**
  - H: deseasonalised robust z-exceedances (|z| > 3) occur at a stable rate across clock hours. Raw z is expected to fail.
  - Outcome: the exceedance indicator per bar.
  - Sample: 6 CME futures (5-minute), BTC 1-hour.
  - Horizon: per bar.
  - Baseline: raw (not deseasonalised) z.
  - Metric: the ratio of exceedance rates across 8 NY 3-hour blocks.
  - Test: χ² uniformity test with a day-block bootstrap null.
  - Pass: no block is outside a 2× ratio, and the bootstrap p-value is > 0.05.
- **Existing evidence:** [R5] raw excess kurtosis on equity-index 5-minute bars falls from 154-343 to 3.1-6.0 after time-of-day deseasonalisation. That shows how much of raw z's "abnormality" is the clock (§3.5).
- **APEX recommendation:** INCLUDE-CORE (M1 NORM), as a bounded transform.
  - EXCLUDE any label that converts z to a "% chance".
  - Redundancy: redundant with the percentile rank (§3.4). Choose one transform per feature (§4).
- **Sources:** [docs] array.md (`array.standardize`); [R5] `out_dist.txt`, `out_btc_jump.txt`.

### 3.4 Percentile rank and rolling quantiles (exact, P², stochastic approximation)
- **Classification:** A; strong for the exact built-ins, moderate for the streaming estimators.
- **Definition:**
  - Percentile rank: PR_t = 100·#{i = 1..L : x_{t−i} ≤ x_t}/L. Pine's `ta.percentrank` uses "how many previous values was less than or equal to the current value" [docs].
  - q-quantile: Q_t(p) is the p-th percentile of the last L values.
- **Market mechanism:** Distribution-free normalisation.
  - "ATR in its 90th percentile" means the same thing on ES and on BTC.
  - It is robust to fat tails because it uses only ranks.
- **Mathematical implementation:**
  - **Exact:** `ta.percentrank(x, L)`, `ta.percentile_linear_interpolation(x, L, p)` or `ta.percentile_nearest_rank(x, L, p)`.
  - **Mid-rank tie correction** (needed for discrete series): PR = 100·(#< + ½·#=)/L. The built-ins count ≤, which biases ranks upward under ties.
  - Map to [−1, 1] with 2·PR/100 − 1.
  - **Defaults:** L = 250 (about a month of 1-hour bars, or one session-week of 5-minute bars). For regime percentiles use L ≥ 500 where history allows (E4 pre-registered W = 500).
  - **P² (Jain-Chlamtac), O(1) memory.**
    - Five markers, with heights q₀..q₄, positions n_i and desired positions n'_i.
    - Each update makes a parabolic or linear adjustment of the interior markers.
    - Implemented and tested in `dep_stats.py`.
  - **Stochastic-approximation (SA) tracker, O(1), a windowed analogue:** q ← q + η·s_t·(p − 1{x_t < q})/max(min(p, 1 − p), 0.05).
    - s_t is an EWMA of |x| (the scale).
    - η = 0.002-0.005.
  - **Empirical quantiles of forecast errors (for M7 bands)** need many *realised* origins. Overlapping H-bar errors carry about n·(1/deff) information, so the window must be long (see evidence).
  - **Knowable at:** bar t close. For error quantiles, only errors whose H-bar outcome has resolved enter (origin ≤ t − H).
- **Required data:** any series.
- **Pine v6 availability:** feasible.
  - The built-ins accept a series-int length.
  - `ta.percentrank` and `ta.percentile_linear_interpolation` return `na` if any value in the window is `na`; `ta.percentile_nearest_rank` ignores `na` [docs]. Guard with warm-up logic.
  - `array.percentrank(id, index)` and `array.percentile_*` work on arrays [docs].
  - Error-quantile windows of max(1,000, 25·H) values (3,000 at H = 120) need a `var array<float>` ring buffer (≤ 100,000 elements [docs: limitations.md]) and a sort on scoring bars only.
  - The built-ins' cost is undocumented. Measure it with the Pine Profiler (pine_eng PENG-2).
- **Proxy limitations:** these are numerical, not data, limits.
  - [R5] P² is accurate on stationary streams: median relative error 0.11-0.51% (max 1.2-6.0%) on iid |N|, |t₃| and GARCH-like series (synthetic, `out_quantile.txt`).
  - On real ES 5-minute |r| its median error against the exact expanding quantile is 9.5-12.3% (`out_dep.txt` G). Intraday seasonality and volatility regimes make the stream non-stationary, so P² converges to a long-run quantile that is not the quantity of interest.
  - The SA tracker with η = 0.002-0.005 follows the exact rolling-500 quantile within 7.7-9.4% (median).
    - That is less than the 10.9-12.7% gap between the rolling-500 and rolling-1000 exact quantiles themselves.
    - Larger η is worse: 26-34% at η = 0.02-0.05 [R5 `out_quantile.txt`].
- **Useful when:** a regime percentile (ATR, range, volume) or a threshold must work on any instrument (spec §13.1).
- **Fails when:**
  - the lookback straddles a structural change, such as a contract roll or a new session schedule;
  - volume is synthetic;
  - fewer than L bars exist. During warm-up return `na` and give a data-quality weight of 0 (spec §13.2).
  - Error-quantile bands also fail with short windows: E1's rolling empirical 80% band covered 0.38-0.68 at W = 100 realised origins vs 0.77-0.80 at W = 2,000-4,000 (CME 5-minute, H = 20-120) [E1-wip]. R10 corrected the draft's "0.79-0.80", which left out H = 120 (0.766-0.780).
    - E1's post-hoc analysis (E1 report §8.3, exploratory) shows that coverage depends on the number of independent horizons c = W/H, not on W itself: 0.68-0.79 at c = 5, and 0.776-0.799 once c ≥ 25.
- **Validation experiment:**
  - H: percentile-normalised features have stable cross-instrument distributions.
  - Outcome: the distribution of PR per instrument and year.
  - Sample: 6 CME futures, BTC 1-hour, EURUSD 1-hour.
  - Horizon: per bar.
  - Baseline: raw ATR in ticks.
  - Metric: the Kolmogorov-Smirnov distance between instruments' PR distributions.
  - Test: KS with a day-block bootstrap null.
  - Pass: KS < 0.05 for PR, against > 0.2 for raw ATR.
  - Also measure cost: Profiler time per bar at L = 250 vs 500 on 20k bars.
- **Existing evidence:**
  - [R5] as above. [E1-wip] window-size effect on band coverage.
  - The early DOL Engine already used `ta.percentrank(atr, 200)` as a volatility filter (`apex/legacy/DOL_Engine_early.pine` line 1022).
- **APEX recommendation:** INCLUDE-CORE (M1 NORM, M2 REGIME), using the exact built-ins.
  - The SA tracker is INCLUDE-OPTIONAL, only for windows too long for the built-ins.
  - P²: EXCLUDE.
  - Error-quantile bands need W ≥ max(1,000, 25·H) realised origins. This is R10's correction of "W ≥ 1,000", following E1 §8.3; it is post-hoc and must be confirmed in Phase 6. Before that the band shows "calibrating" (M7).
    - For H > 200 the rule needs more than 5,000 resolved origins, which exceeds a typical chart's calculation window, so long horizons stay "calibrating" on one chart.
  - Redundancy: redundant with the z-score (§3.3) for the same feature.
- **Sources:** [docs] ta.md (`ta.percentrank`, `ta.percentile_*`), array.md, limitations.md; Jain & Chlamtac 1985 (unverified); Robbins & Monro 1951 (unverified); [R5] `out_dep.txt` G, `out_quantile.txt`; [E1-wip] summary.md "Band minimum sample W".

### 3.5 Return distributions, fat tails, skewness and kurtosis
- **Classification:** A. Strong for the existence of fat tails; weak for moments as forecasting features.
- **Definition:**
  - Central moments: m_k = (1/n)Σ(r − r̄)^k. Skewness g₁ = m₃/m₂^{3/2}. Excess kurtosis g₂ = m₄/m₂² − 3 (normal = 0).
  - **L-moments (Hosking).** b_k = n⁻¹Σ_{i=k+1}^{n} [(i−1)…(i−k)]/[(n−1)…(n−k)]·x_(i), on ascending order statistics.
    - λ₂ = 2b₁ − b₀ and λ₄ = 20b₃ − 30b₂ + 12b₁ − b₀.
    - **L-kurtosis τ₄ = λ₄/λ₂**: normal 0.1226, Laplace 0.2357.
  - **Moors' octile kurtosis:** K_M = [(E₇ − E₅) + (E₃ − E₁)]/(E₆ − E₂), where E_j is the j/8 quantile (normal 1.233).
  - **Hill tail index:** α̂ = [(1/k)Σ_{i=1..k} ln(X_(i)/X_(k+1))]⁻¹ over the top k = 2.5% of |r|. If α̂ < 4 the population kurtosis is infinite, and the sample kurtosis does not converge.
- **Market mechanism:** Fat tails come from four sources:
  1. jumps (news, events, liquidations);
  2. volatility clustering (a mixture of variances);
  3. intraday seasonality (a mixture again);
  4. microstructure (tick discreteness, bad prints, roll gaps).

  Stop-loss cascades once a level is crossed are a candidate mechanism for extra moves at liquidity [study:quant_pot, academic_sr, citing Osler 2005].
  - The documented effect is small: +0.27 to +2.35 hundredths of a percent beyond arbitrary levels, over 15 minutes to 2 hours, in FX; it is gone at 1-2 days. This is study A's reading, graded strong for FX; study B could not re-fetch Osler's papers.
  - How much of the measured tail mass it explains is unmeasured.
  - The counterparties are liquidity providers whose quotes are run through (a mechanism, not measured here).
- **Mathematical implementation:** (descriptive; not for signals)
  - Report τ₄ and the SD/σ̂_MAD ratio rather than g₂.
  - **Online higher moments (Pébay update, one pass).** Per new x, with n₁ = n, n ← n + 1, δ = x − M₁, δ_n = δ/n, t₁ = δ·δ_n·n₁:
    - M₁ += δ_n
    - M₄ += t₁δ_n²(n² − 3n + 3) + 6δ_n²M₂ − 4δ_nM₃
    - M₃ += t₁δ_n(n − 2) − 3δ_nM₂
    - M₂ += t₁

    Apply the updates in that order (M₄ and M₃ use the old M₂ and M₃). Then g₁ = √n·M₃/M₂^{3/2} and g₂ = n·M₄/M₂² − 3.
  - **[R5 `out_extra.txt`]** checks of the Pébay update against two-pass:
    - relative error 2e-15 … 2e-14 on 200k synthetic t(4) values and on ES 1-minute returns;
    - on a near-constant series (the ES log-price level), Pébay keeps the kurtosis to 6.5e-14;
    - naive raw power sums (Σx, Σx², Σx³, Σx⁴) lose it to 1.1e-4.
    - In Pine use Pébay, or power sums only on demeaned or log-return inputs.
  - **Forecast cone (M7):** use empirical H-bar return quantiles in volatility units, not Gaussian ±kσ√H. Gaussian bands miscover in a level-dependent way.
    - Leptokurtic data have more mass both near the centre and in the tails.
    - So a ±1.28σ band over-covers its nominal 80%, and a ±2.58σ band under-covers its nominal 99%.
  - **First passage:** the reflection identity P(touch within H) = 2·P(X_H beyond d) holds on real bars [study:quant_pot].
    - The ratio is 1.99-2.02 at 0.5-4 ATR on 5-minute (H = 30) and 1-hour (H = 12) CME bars.
    - So fat tails enter only through the terminal distribution, and an empirical excursion surface captures them automatically.
  - **Knowable at:** descriptive statistics over a closed window.
- **Required data:** OHLC.
- **Pine v6 availability:** feasible, with caveats.
  - Moments: Pébay on `var float` state, or a ring buffer for windows.
  - τ₄: a sorted ring buffer, O(W log W).
  - No incomplete-gamma or beta function exists.
  - Kurtosis on a HUD is not recommended.
- **Proxy limitations:**
  - OHLC bars cannot separate a genuine jump from a bad print. A cross-instrument simultaneity check helps: the 2026-03-23 jump appeared in all six futures.
  - Continuous-futures roll gaps inflate kurtosis unless back-adjusted. Back-adjustment is off by default on TradingView [study:calib_ml, citing the TradingView help centre via search summary].
- **Useful when:**
  - choosing estimators (robust over moment-based);
  - sizing forecast bands (empirical quantiles);
  - stress tests (spec §21, "news-like spikes").
- **Fails when:**
  - used as a signal ("high kurtosis → reversal"). No evidence was found for that, and the study did not test it.
  - computed over short windows, where moments are dominated by the largest bar.
- **Validation experiment:** (S3, re-specified in this pass)
  - H: empirical-quantile bands in volatility units cover their nominal level within ±2 pp at 80% and 90% and within ±1 pp at 99%. Gaussian ±zσ√H bands with the same σ miss in the level-dependent direction measured below.
  - Outcome: whether the realised H-bar log return falls inside the band.
  - Sample: 6 CME futures (5-minute and 1-hour) and BTC 1-hour, using repaired CME files (§6). Walk-forward, with the band estimated from the last W ≥ max(1,000, 25·H) resolved origins only (E1 §8.3: coverage depends on the number of independent horizons W/H, not on W).
  - Horizon: H ∈ {20, 60, 120}, plus H = 1 as a check.
  - Baseline: the Gaussian band with the same causal σ (EWMA, or σ-clock).
  - Metric: coverage, and coverage by volatility tercile.
  - Test: Kupiec LR_uc = −2ln[(1 − p)^{n−x}p^x] + 2ln[(1 − x/n)^{n−x}(x/n)^x] ~ χ²₁ on a non-overlapping origin grid (every H bars), plus block-bootstrap CIs on the full overlapping set.
  - Pass: empirical bands within tolerance with Kupiec p > 0.05 on ≥ 5 of 7 series, and worst-tercile deviation ≤ 5 pp.
- **Existing evidence:**
  - **Typical values** [R5], intra-session log returns, CME 1-minute source Jan-Apr 2026, BTC 2017-2025:

    | Series (n) | skew | excess kurt | excess kurt, 0.1% trimmed | τ₄ (N = 0.123) | SD/σ̂_MAD | Hill α̂ | zero returns |
    |---|---|---|---|---|---|---|---|
    | ES 1-min (83,860) | +3.63 | 194 | 6.3 | 0.296 | 1.82 | 3.06 | 9.5% |
    | ES 5-min (16,723) | +7.20 | 343 | 4.9 | 0.285 | 1.75 | 3.32 | 4.3% |
    | ES 60-min (1,338) | +0.69 | 7.9 | 3.3 | 0.266 | 1.53 | 3.83 | 1.3% |
    | NQ 5-min (16,724) | +4.04 | 154 | 5.1 | 0.282 | 1.64 | 3.47 | 0.9% |
    | RTY 5-min (16,710) | +4.46 | 175 | 7.7 | 0.314 | 1.86 | 2.99 | 3.1% |
    | YM 5-min (16,721) | +5.70 | 257 | 7.0 | 0.315 | 1.89 | 3.12 | 2.6% |
    | CL 5-min (16,544) | −4.91 | 229 | 14.5 | 0.340 | 2.15 | 2.39 | 4.7% |
    | CL 60-min (1,324) | −1.81 | 20.8 | 8.1 | 0.327 | 1.92 | 2.42 | 1.7% |
    | GC 5-min (13,586) | −0.53 | 20.0 | 8.7 | 0.332 | 1.86 | 2.84 | 1.0% |
    | GC 60-min (1,174) | −1.55 | 14.0 | 5.2 | 0.304 | 1.71 | 4.03 | 0.1% |
    | BTC 1-hour (70,272) | −0.31 | 31.8 | 9.5 | 0.345 | 2.02 | 2.90 | 0.2% |
    | BTC 4-hour (17,568) | −0.35 | 13.8 | 6.6 | 0.329 | 1.93 | 3.30 | 0.1% |
    | BTC 1-day (2,928) | −0.75 | 12.5 | 3.1 | 0.274 | 1.58 | 4.28 | 0.0% |

  - **Kurtosis decomposition** [R5, `out_dist.txt` B]. Each cell runs raw → deseasonalised by NY time-of-day RMS (in-sample, descriptive) → divided by a causal EWMA σ with a half-life of one session-day.

    | Series | excess kurtosis | τ₄ |
    |---|---|---|
    | ES 5-min | 343 → 3.7 → 2.7 | 0.285 → 0.224 → 0.203 |
    | NQ 5-min | 154 → 3.1 → 2.5 | 0.282 → 0.216 → 0.200 |
    | CL 5-min | 229 → 8.8 → 5.9 | 0.340 → 0.313 → 0.227 |
    | GC 5-min | 20.0 → 6.9 → 5.3 | 0.332 → 0.311 → 0.244 |
    | BTC 1-hour | 31.8 → 30.7 → **204** | 0.345 → 0.343 → 0.273 |

  - **Gaussian band coverage** [R5 `out_gauss_cover.txt`]. Causal EWMA σ, all bars including session gaps; about 16k origins per CME series, 70k for BTC. Columns are nominal levels.

    | Series | H | 80% | 90% | 95% | 99% |
    |---|---|---|---|---|---|
    | ES 5-min | 1 | 0.880 | 0.931 | 0.953 | 0.976 |
    | ES 5-min | 30 | 0.847 | 0.906 | 0.940 | 0.971 |
    | ES 5-min | 60 | 0.830 | 0.894 | 0.929 | 0.971 |
    | CL 5-min | 30 | 0.861 | 0.920 | 0.946 | 0.970 |
    | GC 5-min | 30 | 0.854 | 0.915 | 0.940 | 0.966 |
    | BTC 1-hour | 1 | 0.865 | 0.917 | 0.943 | 0.970 |
    | BTC 1-hour | 30 | 0.792 | 0.865 | 0.904 | 0.949 |
    | BTC 1-hour | 60 | 0.778 | 0.853 | 0.894 | 0.943 |

    - **R10 sampling uncertainty.** The origins overlap, so only about n/H are independent. Batch means over blocks of 4H origins give 95% half-widths of ±0.003-0.007 at H = 1, ±0.012-0.029 at H = 30 and ±0.016-0.051 at H = 60.
      - So the CME 80% excess at H = 60 (1.1-2.6 SE) and the BTC 80% shortfall at H = 30 (−1.4 SE) are not individually significant.
      - The 99% shortfall is significant on every row (−2.1 to −29.5 SE) [R10 `out_data_checks.txt` §1].
    - The GC 5-minute row comes from the defective GC 1-minute file (§3.7). The CME rows include session gaps and the unadjusted 2026-03-15 roll step.
    - **E1 (corrected by R10).** E1's pre-registered Gaussian σ-clock band U4 (nominal 80%) covered 0.79-0.88 on holdout: CME 5-minute 0.83-0.87, CME 1-hour 0.81-0.88, BTC 1-hour 0.79-0.83. It passed E1's ±5 pp / ±8 pp-per-tercile criterion on BTC only.
      - The volatility-tercile empirical band U3 passed on CME 5-minute and 1-hour but failed on BTC (k = 120 coverage 0.744).
      - The time-of-day-clock band U2 passed on CME 5-minute and BTC but failed on CME 1-hour.
      - No scheme passed all three pools [E1-wip; E1 report §8.1].
  - **Reading:**
    1. The skew and kurtosis of a three-month intraday sample are set by a handful of bars. Trimming 0.1% takes ES 5-minute from 343 to 4.9. The sign of skew is set by the biggest event: + for the indices and − for CL in this sample.
    2. Hill α̂ is 2.4-4.6 on every series except the raw GC 1-minute file (1.87). That value is a data artefact: with the interleaved prints of 2026-01-20..23 and the thin tail from 2026-03-30 removed, GC 1-minute gives 2.81 [R10 `out_gc_check.txt`; §3.7]. The fourth moment may not exist, so the sample kurtosis is not a stable statistic. This is consistent with the "inverse cubic law" reported in the literature (Gopikrishnan et al. 1999, unverified).
    3. On CME data, the clock plus volatility clustering explain most of the kurtosis. The conditional (vol-standardised) excess kurtosis is still 1.8-5.9.
    4. **On BTC, volatility standardisation makes the conditional tails fatter.** Jumps arrive out of calm states: 2019-04-02 04:00 UTC was +11.2% in one hour against an EWMA σ of 18.5 bp, so z = 60.4 [R5 `out_btc_jump.txt`, recomputed this pass]. A volatility model cannot anticipate these.
    5. BTC 1-hour excess kurtosis by calendar year ranges from 7.5 (2024) to 115 (2020) [R5]: it is unstable across samples.
    6. The 99% Gaussian band under-covers on every series, and BTC under-covers at 90-99% from H = 30 (at 80% it is within about 1-3 SE of nominal). Gaussian "x% bands" are therefore not honest labels (spec §14.3, §15).
  - [study:quant_pot]: Perelló et al. 2011 (paper read by study A) found that the Wiener model under-estimates first passage for x ≳ v_t and over-estimates it for x ≲ 0.1·v_t. An analytic σ₅₀ PoT at 6 ATR gives 0.118 vs a realised 0.150 (5-minute, H = 30).
  - [study:x1_implied_vol] has the option-implied view; it is not used here.
- **APEX recommendation:**
  - RESEARCH-ONLY for moments as features or displays.
  - INCLUDE-CORE for the *consequence*: robust estimators (§3.2), empirical-quantile forecast bands (M7) and the empirical PoT surface (M4).
  - EXCLUDE Gaussian bands labelled with a coverage percentage.
  - The τ₄ diagnostic may go in the debug dashboard, off by default.
- **Sources:** [R5] `out_dist.txt`, `out_outliers.txt`, `out_btc_jump.txt`, `out_extra.txt` §2, `out_gauss_cover.txt`; [E1-wip]; [study:quant_pot] §1.1, §1.6. Unverified: Hosking 1990 (L-moments), Moors 1988, Hill 1975, Pébay 2008 (online moments; formula checked numerically), Kupiec 1995, Cont 2001 (stylised facts), Gopikrishnan et al. 1999 (cubic law).

### 3.6 Volatility normalisation (ATR units, ticks, blended unit, volatility clock)
- **Classification:** A; strong.
- **Definition:** Express every distance and move in units of expected movement.
  - d_ATR = d/ATR14, d_tick = d/τ, d_u = d/u.
  - The blended unit is **u = ATR14^a·ATR100^{1−a}** (a = 0.5).
  - The forward-variance unit is σ_eff = √(V_H/H), where V_H is the forecast integrated variance of the next H bars.
- **Market mechanism:**
  - Volatility clusters and mean-reverts (HAR logic). So ATR14 over-forecasts the next H bars' movement after an expansion, and under-forecasts it after a compression.
  - Intraday seasonality is large: ES 5-minute variance at 09:30 ET is 4.67× the day mean, and 0.20× at 23:30 ET [study:quant_pot, CME Jan-Apr 2026].
- **Mathematical implementation:**
  - **Tick units** for execution maths (costs, stop distances): d_tick = round(d/τ).
  - **ATR units** for user-facing distance semantics.
    - κ = ATR14/σ_bar ≈ √(8/π) = 1.60 for Brownian motion.
    - Measured 1.39-1.54 on clean CME data, and 0.86 on GC 1-hour with roll gaps [study:skeptic].
  - **Blended unit** (intraday only; ATR14 on daily and above). OOS log-loss change of the empirical reach surface [study:quant_regime, 2-fold time split, 81k / 26k / 28k / 63k pool-touch events]:
    - alone: −0.40% (5-minute), −2.79% (15-minute), −0.45% (1-hour), −1.21% (BTC 1-hour);
    - with NY 3-hour time-of-day rows: −3.04%, −5.82%, −0.65% and −1.23%.
  - **Forward variance:** V(j) = Σ_{i=1..j} s²(bucket(t_i))·[L_s + φ^i(L_f − L_s)], with φ = 0.5^{1/30}.
    - L_f and L_s are fast and slow EWMA levels of a deseasonalised range-based variance proxy: x = max(0, ½ln(H/L)² − (2ln2 − 1)ln(C/O)²) + ln(O/C₋₁)², winsorised at 25× the slow level.
    - s² are seasonal factors by exchange-time bucket.
    - t_i is the i-th *future* bar's time, from `time(timeframe.period, "", bars_back = −i)` for i ≤ 500 [study:quant_pot QPOT-05; docs: reference/time.md, re-opened this session].
  - **Knowable at:** bar t close. When learning the outcome of a window that started H bars ago, use `aU[H]`, the unit at the window's start.
- **Required data:** OHLC; the session time zone (`syminfo.timezone` or a user `tz`); future bar times.
- **Pine v6 availability:** feasible.
  - `ta.atr`, `ta.tr`, `math.log` and `time(..., bars_back = −i)`.
  - The forward-variance loop is ≤ H iterations, on scoring bars only.
- **Proxy limitations:**
  - The future-bar calendar does not know holidays or early closes, so V is overstated. Label clock outputs "≈".
  - Range estimators are biased down by tick discreteness and up by bid-ask bounce [study:quant_pot].
  - Yang-Zhang σ vs close-to-close σ alone: +0.28% log-loss, CI −0.10 … +0.66% (not significant) [study:quant_pot].
- **Useful when:** always. Every score and threshold must be instrument-agnostic (spec §2.1, §13.1).
- **Fails when:**
  - on daily charts (the blend hurt there, +0.66%);
  - on jump-prone series: on GC 1-hour the vol clock lost 9.8% Brier [study:quant_pot citing ict_time];
  - on corrupted data (roll gaps).

  Gate the clock per chart with a prequential scorecard (TIME-4).
- **Validation experiment:** (repeats quant_regime REG-1 and quant_pot QPOT-05 on the APEX build's own ledger)
  - H: the blended unit plus time-of-day rows lowers OOS log-loss of the touch surface compared with ATR14 pooled.
  - Outcome: pool touch (strict trade-through) within H.
  - Sample: 6 CME futures × 5/15/60-minute, plus BTC 1-hour; 2-fold time split.
  - Horizon: H = 30 (5-minute), 20 (15-minute), 12 (1-hour).
  - Baseline: the ATR14-unit pooled surface.
  - Metric: ΔLL.
  - Test: day-block bootstrap CI.
  - Pass: the CI excludes 0 on ≥ 4 of 7 sets, and no set is worse than −1%.
- **Existing evidence:**
  - [study:quant_regime] above. The volatility-tercile calibration bias of the ATR14 surface is +3.7 / +1.7 / −8.2 pp (15-minute).
  - [study:quant_pot] a vol-state split gives +1.79% LL (CI +1.45 … +2.13%).
  - [R5] the kurtosis decomposition (§3.5) shows that vol normalisation removes most non-jump tail mass on CME data.
  - [study:smt_inter] short-horizon volatility matters beyond ATR14. Across about 430,000 pool-bars at H = 12:
    - pools are hit at 1.13× the distance-matched rate when the 3-bar mean true range exceeds 1.25 × ATR14 (15% of bars);
    - and at 0.93× when it is below 0.8 (35% of bars).

    A fast-vs-slow volatility term in the unit or the clock should capture this. Test it within REG-1 / QPOT-05; do not add it as a separate vote.
- **APEX recommendation:** INCLUDE-CORE (M1 NORM). Each unit has one role:
  - ATR14 for display distances;
  - ticks for costs;
  - the blended unit for the probability surfaces;
  - the forward-variance clock, behind a per-chart gate.

  Redundancy: ATR, SD, range estimators and MAD are all scale estimates. Use one per role (§4).
- **Sources:** [study:quant_regime] §1.6, §2.6; [study:quant_pot] §1.7-1.9, QPOT-05; [study:skeptic] §1.13; [docs] time.md; Andersen & Bollerslev 1997, Corsi 2009 and Engle & Sokalska 2012, all via [study:quant_pot] (verified there or marked).

### 3.7 Autocorrelation of returns and of absolute returns
- **Classification:** A; strong. Returns have ≈ 0 autocorrelation at chart horizons, while |r| clusters.
- **Definition:** ρ̂_k = Σ_{t>k}(x_t − x̄)(x_{t−k} − x̄)/Σ_t(x_t − x̄)².
- **Market mechanism:**
  - At the shortest horizons, negative lag-1 autocorrelation of returns comes from bid-ask bounce and temporary price impact [study:quant_regime citing Heston, Korajczyk & Sadka 2010].
  - Positive |r| autocorrelation comes from volatility clustering: information arrival and herding (Cont 2001, unverified).
- **Mathematical implementation:**
  - Heteroskedasticity-robust SE of ρ̂_k for demeaned x: SE_k = √(Σx_t²x_{t−k}²)/Σx_t². The iid SE 1/√n over-rejects under volatility clustering.
  - **Effective sample size** of a mean of autocorrelated x: n_eff = n/(1 + 2Σ_{k≥1}(1 − k/n)ρ_k), truncated at the first non-significant lag. This is the bridge to the design effect (§3.19).
  - **Online EWMA version:** c_k ← c_k + α(x_t·x_{t−k} − c_k); v ← v + α(x_t² − v); ρ̂_k = c_k/v. For returns the mean is assumed ≈ 0.
  - **Knowable at:** bar t close.
- **Required data:** close.
- **Pine v6 availability:** feasible.
  - `ta.correlation(x, x[k], L)` gives a rolling Pearson ACF [docs].
  - EWMA via `var`.
- **Proxy limitations:** not a proxy. But intraday ACF mixes sessions, so compute it intra-session or on deseasonalised returns.
- **Useful when:**
  - diagnosing data quality: a large negative ACF suggests jump-and-back prints or interleaved contracts;
  - choosing block lengths for inference (§3.21);
  - justifying volatility forecasting (|r| ACF).
- **Fails when:** used as a directional signal. A whole-sample ACF can come from one sub-period, as the GC example shows.
- **Validation experiment:** (M0 DATA check)
  - H: a rolling 1,000-bar lag-1 ACF below −0.15 flags data defects (interleaved months, bad prints) better than chance.
  - Outcome: a defect confirmed by a jump-and-back scan.
  - Sample: CME 1-hour and 1-minute files. GC 1-hour has 692 jumps > 1.5%, 281 of them jump-and-back [study:academic_sr].
  - Horizon: per 1,000-bar window.
  - Baseline: random flags at the same rate.
  - Metric: precision and recall.
  - Test: Fisher exact test of the flag × defect table.
  - Pass: precision ≥ 0.7 and p < 0.01.
- **Existing evidence:**
  - **Typical values** [R5 `out_dist.txt`]. Lag-1 ACF of returns:
    - within ±0.045 on 23 of 24 CME series (1-60 minutes);
    - −0.033 (BTC 1-hour), −0.051 (BTC daily);
    - the exception is GC 1-minute at −0.164.
      - **R10 correction:** it is −0.33 in January (n = 11,479; recomputed with R5's own functions, the draft's −0.247 could not be reproduced) and ≈ 0 in February-March (n ≈ 27k each).
      - The January value is concentrated in 2026-01-20..23 (−0.48), where E1's R10 audit found 166 interleaved prints about 0.7% off the main contract. 2026-01-24..31 gives +0.005.
      - With those days and the thin tail from 2026-03-30 removed, the whole-file lag-1 ACF is −0.001 [R10 `out_gc_check.txt`]. It is a **data artefact**, not market behaviour.
  - Lag-1 ACF of |r|: 0.16-0.42 (CME; the 0.42 is the raw GC 1-minute file) and 0.30 (BTC 1-hour).
  - Deseasonalised log-range ACF on ES 5-minute: 0.63 (lag 1), 0.49 (1 hour), 0.34 (6.5 hours), 0.27 (1 day) [study:quant_pot].
  - [study:quant_regime] §1.8: SPY daily ρ(1) = −0.081 is magnitude-driven (sign test p = 0.11), citing Portnaya 2026.
- **APEX recommendation:** RESEARCH-ONLY as a feature; INCLUDE-OPTIONAL as an M0 data-quality cue. |r| clustering is used implicitly through the volatility models (§3.6). n_eff is INCLUDE-CORE in MV.
- **Sources:** [R5]; [study:quant_pot] §1.9; [study:quant_regime] §1.8; Cont 2001 (unverified).

### 3.8 Variance ratio (and why rolling Hurst labels are excluded)
- **Classification:** A; strong as a test. C (none) as a rolling regime classifier.
- **Definition:**
  - VR(q) = Var(q-bar return)/(q·Var(1-bar return)) ≈ 1 + 2Σ_{j=1}^{q−1}(1 − j/q)ρ_j.
  - VR = 1 for a random walk, > 1 for momentum, < 1 for mean reversion.
  - Hurst: VR(q) ≈ q^{2H−1}.
- **Market mechanism:** Persistence or reversion of order flow. The evidence says it is negligible at chart horizons for index futures.
- **Mathematical implementation:** (Lo-MacKinlay)
  - With demeaned r̃: σ̂₁² = Σr̃²/T. With overlapping q-sums R_q: σ̂_q² = ΣR_q²/m, where m = q(T − q + 1)(1 − q/T). Then VR = σ̂_q²/σ̂₁².
  - Homoskedastic asymptotic Var(VR) = 2(2q − 1)(q − 1)/(3qT). For q = 4 and T = 96, SE ≈ 0.19 [study:quant_regime].
  - **Heteroskedasticity-consistent statistic:** z*(q) = √T·(VR − 1)/√θ̂, where θ̂ = Σ_{j=1}^{q−1}[2(q − j)/q]²·δ̂_j and δ̂_j = T·Σ_t r̃_t²r̃_{t−j}²/(Σr̃_t²)².
  - The homoskedastic z over-rejects at 10-12% under GARCH [study:quant_regime citing Portnaya 2026].
  - **Knowable at:** closed window.
- **Required data:** close.
- **Pine v6 availability:** feasible, O(q) per bar with rolling sums. Not recommended live.
- **Proxy limitations:** none, but power is tiny at chart windows.
- **Useful when:**
  - offline, to justify √H scaling per instrument;
  - as a per-instrument check that the PoT surface needs no drift or reversion term.
- **Fails when:** used as a live regime switch. The next-window correlation of rolling Hurst is ≈ 0 (−0.08 … +0.01, 23 series) [study:quant_regime].
- **Validation experiment:** (MV; S14 for BTC)
  - H: per instrument, VR(H) deviates from 1 by less than the surface's calibration tolerance (±10%).
  - Outcome: VR(H) on intra-session returns.
  - Sample: 6 CME futures (5-minute, 1-hour), BTC 1-hour.
  - Horizon: q = H ∈ {12, 30, 60}.
  - Baseline: VR = 1.
  - Metric: VR with a stationary-bootstrap CI.
  - Test: robust z* and the bootstrap CI.
  - Pass: the CI lies within [0.9, 1.1] for index futures.
  - For BTC 1-hour: a reversion-adjusted surface must beat the standard one by ≥ 0.5% LL OOS to be kept. The empirical surface may already absorb the effect.
- **Existing evidence:**
  - **Typical values** [R5 `out_dist.txt`], robust z* in parentheses:
    - ES/NQ/RTY/YM: VR(4) and VR(12) = 0.857-1.033 at 1-60 minutes, every |z*| ≤ 1.43.
    - CL 1-minute: VR(4) 1.077 (+2.38).
    - GC 1-minute: 0.738 (−10.0), the January artefact of §3.7; 0.974 (−1.05) with the flagged prints removed [R10 `out_gc_check.txt`].
    - **BTC 1-hour: VR(4) 0.920 (−4.09), VR(12) 0.878 (−3.38).** That is significant short-horizon mean reversion over 2017-2025. BTC 4-hour and daily are not significant.
  - [study:quant_pot] VR at q = 30-60: ES 0.96, NQ 1.02-1.05, CL 1.00-1.03, GC 0.84-0.87, YM 0.91-0.94. √H scaling is acceptable.
  - Random-walk noise floor of the rolling VR-Hurst (q = 4, w = 96): mean 0.48, SD 0.069; above 0.55 on 12-16% of random-walk bars [study:quant_regime].
- **APEX recommendation:** RESEARCH-ONLY (MV).
  - EXCLUDE rolling Hurst, VR, ADX or CHOP thresholds as regime labels.
  - In the display they may appear only with base-rate disclosure (REG-2 tooltips).
- **Sources:** [R5] `out_dist.txt`; [study:quant_regime] §1.4, §2.2; [study:quant_pot] §1.11; Lo & MacKinlay 1988 (via study; unverified here).

### 3.9 Correlation and its instability
- **Classification:** A; strong for the method. Moderate for instability as a fact: the cross-asset pairs exceed a time-shuffled null by 1.45-1.62×, and ES-NQ is borderline (1.18×) [R10].
- **Definition:**
  - Pearson ρ = Cov(x, y)/(σ_xσ_y). Spearman ρ_s is Pearson on ranks.
  - Fisher transform z = atanh(ρ̂), with SE ≈ 1/√(n − 3) for iid bivariate-normal samples.
- **Market mechanism:**
  - Correlations between instruments change with the macro regime and with risk-on/risk-off episodes. Equity-index futures share a common factor.
  - [study:smt_inter]: SMT divergence is not a reversal signal (50.5% vs 50.8% race reversal, n = 16,258 / 16,187).
    - A small, persistent cross-asset effect remains on pool hits: lift 1.035-1.042 (about +1.5 to +1.9 pp), against a placebo of 1.006.
    - That is a modest PoT modifier, not a directional vote.
  - Correlation is not causation (spec §12).
- **Mathematical implementation:**
  - **Rolling:** `ta.correlation(x, y, L)` (`na` values ignored [docs]).
  - **EWMA:** c_xy ← c_xy + α(x̃ỹ − c_xy) with x̃ = x − m_x, and the same for the variances. Then ρ_t = c_xy/√(c_xx·c_yy).
  - **Online Spearman** is not exact. Use ranks inside a ring buffer (O(W log W) on scoring bars), or Pearson on winsorised returns as a proxy.
  - **Stability statistic**, over K non-overlapping windows of length w:
    - z̄ = mean(atanh ρ̂_k) and s_z = sd(atanh ρ̂_k);
    - the instability ratio IR = s_z·√(w − 3). It is 1 for a stable correlation only under bivariate normality. Fat tails alone inflate it: a time-shuffled null (the same joint returns with the time order destroyed, so the correlation is stable by construction) gives IR ≈ 2.0-3.3 at w = 100 on CME 15-minute pairs [R10 `out_data_checks.txt` §4]. Judge IR against such a shuffled null, not against 1;
    - and the sign-flip share.
  - **Gate for use.** All of these must hold, otherwise the intermarket term contributes 0 and its data-quality weight is 0:
    - |tanh(z̄)| ≥ 0.3;
    - |z̄|/s_z ≥ 2;
    - sign-flip share ≤ 10%.
  - Defaults: w = 100 bars of the chart TF; K = 10.
  - Use returns, never price levels. Levels of trending series show spurious correlation.
  - **Knowable at:** bar t close. With `request.security`, use the [1]-offset pattern.
- **Required data:** synchronised returns of two symbols (`request.security`). Timestamps must align, including session differences.
- **Pine v6 availability:** feasible.
  - `ta.correlation`; `request.security` (≤ 40 unique requests, 64 on Ultimate [docs: limitations.md]); EWMA via `var`.
- **Proxy limitations:**
  - Asynchronous trading biases correlation toward 0 (the Epps effect; unverified). CL settles differently, and crypto trades 24/7 while futures halt.
  - Different holiday calendars insert stale prices.
- **Useful when:**
  - configuring intermarket context with an explicit stability gate;
  - computing effective sample sizes when pooling symbols.
- **Fails when:**
  - a single full-sample ρ is treated as structural;
  - Pearson is used under joint jumps (prefer Spearman or a winsorised Pearson);
  - windows are short (n < 50).
- **Validation experiment:** (S8)
  - H: an intermarket feature that passes the stability gate improves OOS log-loss of the direction-at-H model over geometry by ≥ 0.25%.
  - Outcome: sign(r_H).
  - Sample: ES/NQ/RTY/YM/CL/GC, plus DXY and yields where available; walk-forward by month.
  - Horizon: H = 12 (1-hour).
  - Baseline: the geometry-only (zero-drift) model.
  - Metric: ΔLL.
  - Test: a Diebold-Mariano test on the per-origin LL differential with HAC lag H − 1 (§3.20), plus a block bootstrap.
  - Pass: CI > 0 and the same sign in both halves.
  - Expected result given the study: fail. The feature then stays display-only.
- **Existing evidence:**
  - **Typical values** [R5 `out_dep.txt` D]: CME common timestamps, Jan-Apr 2026, 15-minute (n = 4,762) and 60-minute (n = 1,261).

    | Pair | Full-sample ρ (15-min) | Range of 100-bar ρ̂ (15-min) | IR (100 bars) | Sign-flip share |
    |---|---|---|---|---|
    | ES-NQ | +0.96 | +0.89 … +0.99 | 2.8 | 0 |
    | ES-RTY | +0.90 | +0.21 … +0.99 | 4.1 | 0 |
    | ES-YM | +0.91 | +0.40 … +1.00 | 5.3 | 0 |
    | ES-GC | +0.36 | −0.33 … +0.83 | 2.9 | 0.13 |
    | ES-CL | −0.49 (Spearman −0.24) | −0.90 … +0.41 | 4.6 | 0.40 |
    | CL-GC | −0.12 | −0.76 … +0.68 | 3.4 | 0.49 |

    - Rolling correlation varies 2.1-8.5× more than the bivariate-normal benchmark 1/√(w − 3), on every pair and every window (50, 100, 250).
    - **R10 correction:** most of that excess is the fat-tailed sampling distribution of ρ̂, not time variation. Against a time-shuffled null (200 shuffles, w = 100, 15-minute bars) [R10 `out_data_checks.txt` §4]:
      - ES-NQ's observed IR is 1.18× the null median (2.84 vs a null p95 of 2.68): borderline;
      - ES-RTY, ES-YM, ES-GC, ES-CL and CL-GC are 1.45-1.62× the null median, all above the null p95;
      - ES-CL's sign flips (0.40, vs 0.02 under the null) are genuine time variation; CL-GC's (0.49 vs 0.26) are partly sampling noise around ρ ≈ −0.1.

      So the draft's "even ES-NQ is not stable" is not supported, while the cross-asset pairs are genuinely unstable.
    - Pearson and Spearman disagree strongly on ES-CL (−0.49 vs −0.24), because a few joint jump bars (2026-03-23) drive the Pearson value.
  - [study:x1_tv_validation §2.4]: a trend-side picker's paired DOL-vs-mirror residual on a common CME 1-hour grid (149 points) has a mean off-diagonal cross-symbol correlation of 0.18.
    - The 6 symbols are worth **3.1 effective symbols**, and the equity-index block (mean 0.37) is worth 1.9 of 4.
    - Pooling evidence across correlated symbols must use n_eff = k/(1 + (k − 1)ρ̄), or cluster by calendar week across symbols (§3.20).
  - [study:quant_regime]: direction ≈ random walk. [study:smt_inter]: SMT is not a reversal signal; small persistent pool-hit lift 1.035-1.042.
- **APEX recommendation:** INCLUDE-OPTIONAL (M10 INTER, off by default), as context.
  - It requires the stability gate, with Spearman (or winsorised Pearson) as the default estimator.
  - EXCLUDE as a scoring vote unless S8 passes.
  - Cross-symbol effective n is INCLUDE-CORE in MV for pooled statistics.
- **Sources:** [docs] ta.md (`ta.correlation`), limitations.md; [R5] `out_dep.txt` D; [study:x1_tv_validation] §1.12, §2.4; [study:smt_inter]; Fisher 1921 and Epps 1979 (unverified).

### 3.10 Linear and rolling regression (OLS)
- **Classification:** A; strong (method).
  - Weak as a directional signal.
  - C for "regression significance" read off price-on-time fits, and for drift extrapolation as a path.
- **Definition:** Fit y_t = a + b·t + e_t over the last n bars, with t = 0..n−1.
  - b = [nΣty − ΣtΣy]/[nΣt² − (Σt)²], with Σt = n(n−1)/2 and Σt² = (n−1)n(2n−1)/6.
  - Intercept: a = ȳ − b·t̄.
  - Pine `ta.linreg(src, n, offset)` returns a + b·(n − 1 − offset) [docs, re-opened this session]. So b = `ta.linreg(src, n, 0) − ta.linreg(src, n, 1)`.
- **Market mechanism:** None beyond describing recent drift.
  - Intraday predictability is small. For SPY, the first half-hour predicts the last with R² of 1.6% in sample and 1.2% out of sample [study:quant_pot, quant_regime, citing Gao, Han, Li & Zhou 2018, verified by study].
- **Mathematical implementation:**
  - **Exact identity** [R5, derived and checked by Monte Carlo]. With returns Δy_j = y_j − y_{j−1}:
    - b = Σ_{j=1}^{n−1} w_j·Δy_j, where w_j = 6j(n − j)/(n(n² − 1)) and Σw_j = 1.
    - So the OLS slope is a **parabolic-weighted mean return**, peaking mid-window.
    - Under iid returns, corr(b, ROC_n) = √(5n(n + 1)/(6(n² + 1))). That is 0.953 (n = 10), 0.934 (20), 0.922 (50), and tends to 0.913 as n grows.
    - Monte Carlo over 20,000 windows gives 0.953 / 0.935 / 0.922 / 0.919 at n = 10 / 20 / 50 / 100 (`out_regr.txt`).
    - So regression slope, ROC and EMA slope are one measurement, not three confirmations (spec §8).
  - **O(1) rolling update** when the window slides one bar. y_old is dropped (index 0) and y_new enters at index n − 1:
    - S_y' = S_y − y_old + y_new;
    - S_ty' = S_ty − (S_y − y_old) + (n − 1)·y_new.
    - Recompute exactly every n bars to stop rounding drift.
  - **Normalise:** slope per bar in ATR, b_ATR = b/ATR14; or over the horizon, b·H/(ATR·√H).
  - **Drift use (M7 forecast):** never use b unshrunk as a forecast drift.
    - Positive-part James-Stein shrinkage: μ_eff = μ̂·max(0, 1 − (σ²/n)/μ̂²) = μ̂·max(0, 1 − 1/t²). It is zero unless |t| > 1 [study:quant_pot §1.10].
      - **R10 caveat:** the name is by analogy. James-Stein dominance over the raw mean needs three or more jointly estimated means. For a single drift this is a heuristic shrinkage rule with no dominance guarantee.
      - Its support here is empirical (removing the drift improves LL by +3.66%), and the default stays at zero drift.
    - With the engine's drift weight w = 0.5 (`driftW`) and n = 50, the standardised barrier noise is w·√(H/n)·Z = 0.39·Z at H = 30 [study:quant_pot; arithmetic re-checked by R10].
  - **Prediction intervals.** The textbook OLS interval ŷ ± t·s·√(1 + 1/n + (x₀ − x̄)²/S_xx) assumes iid residuals around a true line.
    - Price is closer to a random walk, so its residuals are strongly autocorrelated, and the interval is far too narrow beyond the window.
    - Use horizon-specific empirical error quantiles instead (§3.4, §3.5).
  - **Knowable at:** bar t close.
- **Required data:** close (or hlc3).
- **Pine v6 availability:** feasible.
  - `ta.linreg` (an `na` inside the window gives `na` [docs]), `math.sum`, `var` state.
  - `matrix.inv` and `matrix.pinv` give multivariate OLS on small designs [docs]. Because of the cost, use them only on `barstate.islast` or on confirmed scoring bars.
- **Proxy limitations:** not a proxy. The pitfalls:
  - **Spurious significance.** On a driftless Gaussian random walk, the iid-SE t-statistic of the price-on-time slope exceeds 2 in absolute value in a majority of windows. The median trend R² is 0.43-0.45 [R5, synthetic, 20,000 windows each].

    | Window n | Share of windows with \|t\| > 2 |
    |---|---|
    | 20 | 71.7% |
    | 50 | 82.8% |
    | 100 | 87.4% |
    | 200 | 91.5% |

  - So regression channels, "trend R²" and t-stat filters are noise detectors.
  - The correct test of drift is the t-statistic of the mean *return* with a HAC SE (§3.20).
- **Useful when:**
  - describing the local direction for the forecast path's shape, after shrinkage;
  - as the trend descriptor of the Bias module.

  Use one slope family, not three.
- **Fails when:**
  - treated as significance;
  - extrapolated as a drift path;
  - combined with ROC or EMA slope as independent votes.
- **Validation experiment:** (S2)
  - H: adding shrunk regression drift μ_eff to the forecast path does not improve direction or point accuracy over zero drift.
  - Outcome: sign(r_H) and the terminal error in ATR.
  - Sample: 6 CME futures × 5-minute and 1-hour, plus BTC 1-hour; walk-forward by month.
  - Horizon: H ∈ {20, 60, 120}.
  - Baseline: zero drift (random walk).
  - Metric: ΔLL of P(r_H > 0), and the MAE ratio.
  - Test: one-sided Diebold-Mariano with Newey-West lag H and the HLN correction (§3.20); Holm across horizons.
  - Pass criterion for INCLUDING drift: improvement with Holm p < 0.05 on ≥ 5 of 7 sets.
  - Expected result: fail. [E1-wip] already reports failure for unshrunk drift.
- **Existing evidence:**
  - [R5] the identity and the spurious-t results.
  - [study:quant_pot] drift removal improves LL by +3.66%.
  - [study:quant_regime] §2.5: drift hurts even in ER ≥ 0.4 trends (e.g. 1-hour: 0.6136 with drift vs 0.5902 without).
  - **[E1-wip]** rolling-OLS drift paths anchored at the close (L = 50, 100, 200) and at the line end (L = 100):
    - holdout MAE is 1.07-2.18× the random walk over 36 pool × horizon × method cells, with 0 of 36 below 1;
    - holdout origins: 42,459 (CME 5-minute), 10,751 (CME 1-hour), 37,969 (BTC 1-hour);
    - E1's shrinkage-weighted combination (method g) has an MAE ratio of 1.000-1.005, i.e. it collapses to the random walk.
- **APEX recommendation:** INCLUDE-CORE as a *descriptor* (M3 BIAS trend family; M7 FCST shape), in ATR units, with drift shrunk to 0 by default.
  - EXCLUDE the t-stat or R² display, and EXCLUDE unshrunk drift extrapolation.
  - Consolidate with ROC and EMA slope into one "trend" factor (§4).
- **Sources:** [docs] ta.md (`ta.linreg`), matrix.md; [R5] `out_regr.txt`; [study:quant_pot] §1.10; [E1-wip] tables.md "Point forecasts"; Granger & Newbold 1974 and Phillips 1986 (spurious regression; unverified).

### 3.11 Robust regression: Huber IRLS, Theil-Sen, repeated median
- **Classification:** A; moderate. They are robust to bad prints and spikes, but add little on clean futures data.
- **Definition:**
  - Huber M-estimation minimises Σρ_c(e_i/s), with ρ_c(u) = u²/2 for |u| ≤ c and c|u| − c²/2 otherwise.
  - Theil-Sen: b = median_{i<j} (y_j − y_i)/(j − i). Breakdown point 29.3%.
  - Siegel's repeated median: b = med_i med_{j≠i} slopes. Breakdown point 50%.
- **Market mechanism:** The same as §3.10. Robustness matters when single prints are unreliable:
  - thin sessions;
  - off-contract prints, such as the YM ±66 bp jump-and-back bars on 2-29 contracts [R5] (expiring-contract prints after the 2026-03-15 roll, R10 §3.2);
  - roll gaps.
- **Mathematical implementation:**
  - **Huber IRLS** (c = 1.345; about 95% Gaussian efficiency, unverified figure):
    - start from OLS;
    - repeat 3-5 times: e = y − Xb; s = 1.4826·MAD(e); w_i = min(1, c·s/|e_i|); solve the 2×2 weighted normal equations in closed form.
    - The closed form is b = (S_w·S_wty − S_wt·S_wy)/(S_w·S_wtt − S_wt²), with S_w = Σw, S_wt = Σwt, and so on.
    - Cost: O(k·n).
  - **Theil-Sen in Pine:** fill an array with the n(n−1)/2 pairwise slopes and take `array.median`. n = 20 gives 190 values, and n = 50 gives 1,225 per confirmed bar.
  - **Knowable at:** bar t close.
- **Required data:** close.
- **Pine v6 availability:**
  - Huber: feasible (loops of ≤ 250 operations for n = 50, k = 5).
  - Theil-Sen: partial. It needs O(n²) memory and time per bar, and its cost is unmeasured against the 500 ms per-loop limit and the total-time limit [docs: limitations.md].
- **Proxy limitations:** none specific.
- **Useful when:** the data contain spikes: crypto alt-coins, thin sessions, illiquid equities.
- **Fails when:**
  - the cost is unjustified on clean, liquid futures;
  - (Theil-Sen) the data are clean and Gaussian, where its efficiency is lower.
- **Validation experiment:**
  - H: on thin-session and illiquid series, Huber slopes produce fewer forecast-direction flips per 100 bars than OLS, at equal OOS directional log-loss.
  - Outcome: direction flips of the M7 path, and sign(r_H).
  - Sample: YM and RTY overnight sessions, BTC 1-hour, two illiquid equities if exported.
  - Horizon: H = 60.
  - Baseline: the OLS slope.
  - Metric: flips per 100 bars, and ΔLL.
  - Test: a paired block bootstrap on the flip rate; DM on LL.
  - Pass: ≥ 20% fewer flips, with |ΔLL| < 0.1%.
- **Existing evidence:** [R5] ES 5-minute, 50-bar windows:
  - Huber vs OLS slope: same sign in 98.2% of 3,348 windows, median relative difference 3%.
  - Theil-Sen vs OLS: same sign in 95.1-95.6% of windows (ES and CL, n = 20 and 50, about 5,500 windows each), median relative difference 8%.
- **APEX recommendation:**
  - Huber: INCLUDE-OPTIONAL (an M7 FCST "robust slope" toggle, off by default).
  - Theil-Sen and repeated median: RESEARCH-ONLY.
  - Redundancy: redundant with OLS (§3.10).
- **Sources:** [R5] `out_dep.txt` H, `out_regr.txt`; Huber 1964, Theil 1950, Sen 1968 and Siegel 1982 (unverified).

### 3.12 Conditional probability and base rates
- **Classification:** A; strong.
- **Definition:**
  - Bayes: P(Y | X) = P(X | Y)P(Y)/P(X).
  - Lift: L = P(Y | X, d)/p₀(d), where p₀(d) is the distance-matched base rate. That is the probability that a random level at the same distance, side, horizon and volatility state is reached.
  - Excess = P(Y | X, d) − p₀(d).
- **Market mechanism:** Most DOL claims reduce to geometry.
  - FVGs are reached 73.0% of the time vs 72.9% for random levels (38,114 FVG returns vs 380,599 random).
  - Order blocks: 73.7% vs 73.7% [study:skeptic, citing Nordman and Trader Markus, re-fetched by study B].
  - Equal highs/lows are the only pool feature that survives Holm: +0.29 logit on 1-hour, Holm p = 0.007 [study:calib_ml].
  - A conditional rate without its base rate is meaningless.
- **Mathematical implementation:**
  - **Base rate.** p₀(d, side, state) comes from the empirical excursion surface, blended with the driftless analytic prior 2Φ(−d/(σ√H)) (or vol-time √V_H) at weight m = 30 effective windows. Window overlap is handled with n_eff = n/(0.6H) [study:quant_pot §1.12-1.14].
  - **Cell estimate with shrinkage to the base rate:** P̂(Y | X) = (k + m·p₀)/(n + m) (§3.13).
  - **Traps to avoid** [study:skeptic]:
    - conditioning on hits only: "ETA|hit" shows 9 bars where the true median time is 19-25 bars at 2 ATR;
    - conditioning on decided races: the "EV" readout shows −0.62R where the true expectancy is 0;
    - conditioning on the eventual outcome ("eventually swept"): random levels at 2 ATR are touched within 300 bars 87% of the time.
  - **Knowable at:** the prediction at bar t close; the outcome at the resolution bar.
- **Required data:** OHLC; the engine's level set; the ledger.
- **Pine v6 availability:** feasible. The surfaces live in `var array<int>` (the engine already has them).
- **Proxy limitations:** the baseline is itself a model. Its miscalibration shifts every excess [study:skeptic]:
  - ±2-3 pp by clock window;
  - +3 to −8 pp by volatility state;
  - −4 pp with roll gaps.

  The mirror control removes the direction-free part (§3.29).
- **Useful when:** grading any target, setup or forecast, and labelling any rate on screen ("hit 56% / exp 51%").
- **Fails when:**
  - the baseline is broken (roll gaps);
  - the state key is wrong: a trend key carries no information [study:quant_regime M12].
- **Validation experiment:** (shadow-ledger test, CAL-3)
  - H: the selected DOL's touch rate within H exceeds p₀ by more than δ = 2 pp.
  - Outcome: strict trade-through within H.
  - Sample: all candidate probes, 6 CME futures + EURUSD + BTC, 5-minute and 1-hour.
  - Horizon: H = 30 (5-minute), 12 (1-hour).
  - Baseline: distance-matched p₀, plus the mirror.
  - Metric: excess, with a centred, open-keyed block variance.
  - Test: mirror-paired confidence sequence at α = 0.025.
  - Pass: lower bound > 0 ("beats baseline"). Report REFUTED if the upper bound is < δ.
- **Existing evidence:** [study:skeptic] claims ledger C1-C25; [study:calib_ml] §2.2.
- **APEX recommendation:** INCLUDE-CORE (M4 DOL, M8 CAL, every readout). Every probability or rate is displayed with its base rate.
- **Sources:** [study:skeptic] §1.13-1.19, §2.1; [study:calib_ml] §1.1-1.4; [study:quant_pot] §1.12-1.14.

### 3.13 Bayesian updating: Beta-Binomial hit rates with shrinkage, Poisson-Gamma lifts, partial pooling
- **Classification:** A; strong.
- **Definition:**
  - **Beta-Binomial.** Prior θ ~ Beta(m·p₀, m·(1 − p₀)). With k successes in n trials, the posterior is Beta(k + m·p₀, n − k + m(1 − p₀)).
    - Posterior mean: (k + m·p₀)/(n + m).
    - Posterior variance: θ̄(1 − θ̄)/(n + m + 1).
    - m is the prior's weight in pseudo-trials.
  - **Poisson-Gamma** (hits vs expected hits). k ~ Poisson(λ·e), with e = Σp₀.
    - Prior λ ~ Gamma(shape αλ₀, rate α): "α pseudo-expected hits at rate λ₀".
    - Posterior mean: λ̂ = (k + αλ₀)/(e + α).
    - Prior SD: √(λ₀/α).
    - **Correction in this pass.** The study writes the prior as Gamma(α, α/λ₀) with prior SD λ₀/√α but posterior mean (k + αλ₀)/(e + α) [study:calib_ml §1.12]. These agree only at λ₀ = 1, which is the engine's case (`(k+2)/(e+2)`). For λ₀ ≠ 1 use the parameterisation above.
  - **Partial pooling** of a cell toward its parent: p_cell = (n_E·p̂_c + m·p_parent)/(n_E + m), applied level by level (global → regime → cell).
- **Market mechanism:**
  - Small samples per cell (per family, per regime, per hour) are noisy.
  - Shrinkage trades a little bias for a large cut in variance. It is the empirical-Bayes cure for the winner's curse.
- **Mathematical implementation:**
  - **Overlap:** before updating, use k_eff = k/deff and n_eff = n/deff (Kish). deff comes from block variance or HAC (§3.19-3.20).
  - **Prior strength m:**
    - Fixed: m = 30 effective windows for surfaces [study:quant_pot]. α = 60 expected hits for family lifts, which gives a prior SD of ≈ 13% at λ₀ = 1 [study:calib_ml].
    - Or empirical Bayes: τ² = max(0, Var_between − mean s²_within) and m = p̄(1 − p̄)/τ² − 1. This is unstable with fewer than about 8 groups, so prefer a fixed m.
  - **Forgetting (optional, §3.17).** Discount the sufficient statistics: k ← λk + y, n ← λn + 1.
    - The memory is 1/(1 − λ) records in total weight.
    - The variance-equivalent sample size is (1 + λ)/(1 − λ).
  - **Posterior tail without an incomplete beta function:** P(θ > p₀ | data) ≈ Φ((logit θ̄ − logit p₀)/s), with s² ≈ 1/(θ̄(1 − θ̄)(n_eff + m)). This is a model posterior for internal gating. It is never displayed as a probability (spec §15).
  - **Gate:** apply a learned multiplier only when its residual passes the confidence-sequence boundary (§3.19). Clamp it to [0.85, 1.15].
  - **Knowable at:** posteriors update at resolution bars; readers use the last confirmed state.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible, O(1) per booking (`var array<float>` accumulators).
- **Proxy limitations:** shrinkage toward a miscalibrated parent inherits its bias.
- **Useful when:** any rate is displayed or used with n below a few hundred: per family, per regime cell, per hour.
- **Fails when:** the prior is too weak.
  - The engine's `f_calMult` uses α = 2 with a hard n ≥ 10 cliff.
  - Under the null it sits ≥ 10% away from 1 in 66% / 47% / 33% of families at n = 10 / 40 / 80.
  - An EB version with α = 60 and deff has lower RMSE everywhere [study:calib_ml, simulation re-run by B].
- **Validation experiment:** (prequential)
  - H: pooled cell estimates (m = 30) beat raw cell rates in log-loss.
  - Outcome: strict trade-through within H.
  - Sample: candidate probes split by NY 3-hour block × volatility tercile; 6 CME symbols.
  - Horizon: H = 30 (5-minute).
  - Baseline: raw cell rates (and the unsplit surface).
  - Metric: ΔLL.
  - Test: day-block bootstrap CI.
  - Pass: CI > 0 on ≥ 5 of 6 symbols.
  - This is already supported in a sibling design: a vol-state split gives +1.79% LL, CI +1.45 … +2.13% [study:quant_pot].
- **Existing evidence:**
  - [study:quant_pot] §1.13-1.14, §2.2.
  - [study:calib_ml] §1.11-1.14, §2.2(d).
  - Efron-Morris shrinkage cut total squared error about 3.5-fold in the baseball example (figures not re-verified by calib_ml B; the ratio is consistent).
- **APEX recommendation:** INCLUDE-CORE (M4 DOL surfaces; M8 CAL family and regime readouts; M2 REGIME conditioned rates).
  - Replace any cliff-gated multiplier with continuous weights n_eff/(n_eff + m).
  - Use the λ₀-general Poisson-Gamma form.
- **Sources:** [study:quant_pot] QPOT-03; [study:calib_ml] §1.12, CAL-1; Efron & Morris 1975 (via study; figures unverified); Kish 1965 (unverified).

### 3.14 Logistic models: offset logistic, online SGD, online Platt scaling, Bayesian probit
- **Classification:**
  - A; strong for the method, moderate for the benefit (gated only).
  - C for unregularised online SGD, which was measured as harmful.
- **Definition:**
  - **Offset logistic:** logit P(y = 1 | x) = logit(p₀) + βᵀx. β = 0 reproduces the baseline, so every coefficient is a lift beyond distance.
  - **Platt-on-logit:** p' = σ(a + b·logit p). It contains the identity map (a = 0, b = 1) [study:calib_ml B-fix].
  - **Bayesian online probit (adPredictor):** P = Φ((o + μᵀx)/Σ), with Σ² = 1 + Σx_j²v_j and o = Φ⁻¹(p₀) [study:calib_ml §1.17].
- **Market mechanism:**
  - It combines evidence additively on the log-odds scale, the natural scale for "evidence weighting" (spec §13.2).
  - It double-counts correlated features less than naive-Bayes multiplication does.
- **Mathematical implementation:**
  - **Online SGD with L2 toward a prior:** β ← β + η_t[(y − p)x − λ(β − β₀)].
    - AdaGrad step: η_{t,j} = η₀/√(ε + Σg_j²).
    - Temper updates with ω = 1/deff for overlapping samples.
    - Clamp p to [0.005, 0.995] before the log-loss, as `f_logit` (lines 484-486) does.
    - Standardise features (M1).
  - **Online Platt by Online Newton Step** (Gupta & Ramdas 2023, verified by study):
    - z = logit p; r = σ(a + bz) − y; g = r·(1, z);
    - A ← A + ggᵀ, with A₀ = 100·I;
    - θ ← θ − (1/γ)A⁻¹g, with γ = 0.1;
    - start at (a, b) = (0, 1), boxed to a ∈ [−1, 1], b ∈ [0.5, 1.5].
    - It needs only a closed-form 2×2 inverse: det = a₁₁a₂₂ − a₁₂².
  - **Gate:**
    - use the calibrated value only after 200 probes, and only while its prequential cumulative log-loss is below the raw one by a margin (1 nat);
    - or mix with exponential weights (η = 0.25, fixed share 0.005).
  - **Knowable at:** predictions are frozen at the open bar. Updates happen at the resolution bar inside `barstate.isconfirmed`. Realtime ticks only read the parameters.
- **Required data:** the shadow ledger, about 2,500-3,500 probes per 5,000 bars [study:calib_ml].
- **Pine v6 availability:** feasible.
  - `var array<float>` parameters and a closed-form 2×2 solve.
  - `matrix.*` for larger probit vectors.
  - adPredictor needs Φ⁻¹: the Acklam rational approximation in the A report has |rel err| < 1.2e-9 [study:calib_ml].
- **Proxy limitations:**
  - The features are proxies of the ICT concepts.
  - Lifts are mostly null after multiplicity: only EQ survives Holm [study:calib_ml].
- **Useful when:** protecting against a broken baseline, and measuring per-chart feature lifts.
- **Fails when:**
  - ungated, unregularised or not prequential;
  - it learns from selected targets only (bandit feedback: it learns only about what it already prefers);
  - copied from popular Pine "ML" scripts. The inspected "logistic regression" never feeds the gradient back, and the Lorentzian kNN labels the *past* 4-bar move [study:calib_ml, code read by study B].
- **Validation experiment:** (prequential ledger test, CAL-4 / S6)
  - H: gated OPS costs ≤ 0.3% LL on clean charts and gains ≥ 2% on charts with roll gaps.
  - Outcome: strict trade-through within H.
  - Sample: TradingView continuous futures with back-adjustment off and on; the 13 clean sets of the study plus GC 1-hour.
  - Horizon: H = 30 / 12.
  - Baseline: the uncalibrated surface.
  - Metric: ΔLL.
  - Test: day-block bootstrap CI.
  - Pass: both conditions hold.
- **Existing evidence:** prequential ΔLL against the distance-matched baseline [study:calib_ml, 13 clean sets plus GC 1-hour with a broken base, 76,181 probes]:

  | Learner | 13 clean sets | GC 1-hour (broken base) |
  |---|---|---|
  | Unregularised online SGD (η = 0.05) | −3.6 … −5.5% | +9.1% |
  | Naive-Bayes lifts | −0.6 … −2.1% | +2.2% |
  | Online Platt, default step | −0.6 … −1.8% | +5.6% |
  | Gated online Platt | 0.00 … −0.23% (mean −0.02%) | +5.6% |
  | Gated probit (12 features) | 0.00 … −0.26% | +8.8% |
  | Mixture base + probit | −0.32 … +0.01% | +10.5% |

  - A cross-market prior fitted leave-one-dataset-out *hurt* held-out log-loss by −1.17% (12 of 13 sets worse) [study:calib_ml].
- **APEX recommendation:**
  - Gated online Platt: INCLUDE-CORE (M8 CAL; applies to any displayed probability).
  - Offset probit lifts: RESEARCH-ONLY (a measure-only readout, with an optional "apply to PoT when proven").
  - Unregularised SGD and naive-Bayes multipliers: EXCLUDE.
- **Sources:** [study:calib_ml] §1.7-1.23, §2.2-2.3, CAL-4, CAL-9; Gupta & Ramdas 2023 (verified by study); Graepel et al. 2010 (method verified by study, figures not); Duchi et al. 2011 (unverified).

### 3.15 Feature interactions
- **Classification:** A for the method; weak for evidence of useful interactions in this domain.
- **Definition:** An effect of x₁ that depends on x₂: logit P = logit p₀ + β₁x₁ + β₂x₂ + β₁₂x₁x₂. Equivalently, stratified lifts that differ across cells.
- **Market mechanism:**
  - Practitioners claim conditional effects, for example "a sweep matters only in the killzone" or "proximity plus HTF alignment".
  - Spec §20 lists "target proximity combined with HTF alignment" as a hypothesis.
- **Mathematical implementation:**
  - Pre-register each interaction.
  - Estimate it as a difference of shrunk cell excesses: Δ = (e₁₁ − e₁₀) − (e₀₁ − e₀₀), where each e is a cell's excess over p₀.
  - Var(Δ) = Σ Var(e_cell), using block variance. Shrink Δ toward 0 with a prior SD of half the main-effect prior.
  - **Sample size:** to detect a cell excess Δ against a known baseline at p ≈ 0.5, with α = 0.05 (two-sided) and 80% power, n ≈ (1.96 + 0.84)²·p(1 − p)/Δ² × deff.
    - For Δ = 5 pp and deff = 2: n ≈ 1,568 per cell.
    - An interaction (a difference of differences) needs about 4× the per-cell n of a main effect.
  - **Knowable at:** features at open; outcome at resolution.
- **Required data:** the shadow ledger, with feature bits frozen at open.
- **Pine v6 availability:** feasible as stratified accumulators (CAL-7-style tertile readouts).
- **Proxy limitations:** the many possible pairs create a multiple-testing explosion (§3.22).
- **Useful when:** testing 1-3 pre-registered hypotheses.
- **Fails when:** all pairs are data-mined. On forking paths, each extra degree of freedom widens the range of t-statistics by at least 30% [study:skeptic, citing Coqueret 2023, abstract re-read by study B].
- **Validation experiment:** (S9; spec §20 "proximity × HTF alignment")
  - H: among candidate pools at 0.5-3 ATR, the touch excess of HTF-aligned pools exceeds that of non-aligned pools by ≥ 3 pp, beyond distance.
  - Outcome: strict trade-through within H.
  - Sample: shadow ledger, 6 CME futures + BTC, 5-minute and 1-hour.
  - Horizon: H = 30 / 12.
  - Baseline: the distance-matched p₀ within each cell.
  - Metric: the difference of shrunk excesses, Δ.
  - Test: block-variance z, with Holm across the pre-registered set.
  - Pass: Holm p < 0.05, and the same sign in both halves.
  - Prior expectation: fail. The HTF-trend key has no side skill [study:bias_dol REG-1, quant_regime M12].
- **Existing evidence:**
  - None positive in the study.
  - [study:quant_regime] trend-state × surface interactions: −0.02 … +0.41% LL (none help).
  - [study:x1_behavioral] T4: capital-gains-overhang quintiles lean ±3.5 pp on NQ 15-minute, but 92-95% of extreme-quintile samples sit in the matching trend stratum. That is an "interaction" that is really a relabelled main effect.
- **APEX recommendation:** RESEARCH-ONLY (MV and the CAL-7 measure-only readout). No interaction terms enter any score by default.
- **Sources:** [study:skeptic] §1.25; [study:quant_regime] §2.6; [study:x1_behavioral] §2.2 T4.

### 3.16 Regime-conditioned statistics (stratification, partial pooling, hysteresis)
- **Classification:** A; moderate.
- **Definition:** Estimate a statistic separately per regime cell s ∈ S, with partial pooling toward the parent, and assign the regime by a rule with hysteresis.
- **Market mechanism:**
  - Volatility states persist (corr 0.49-0.80); trend labels do not (≈ 0) [study:quant_regime].
  - The time of day carries strong variance structure.
  - So condition on the volatility state and the clock, not on trend labels.
- **Mathematical implementation:**
  - **State variable:** v_t = ln(ATR5/ATR100). z_v = (v − μ_v)/σ_v, with EWMA α = 2/2001.
  - **Hysteresis** (REG-2):
    - enter "compressed" at z ≤ −0.43 and leave at z > −0.30;
    - enter "expanded" at z ≥ +0.43 and leave at z < +0.30.
    - ±0.43 are the normal terciles.
    - E4 pre-registered a percentile version (Hys-A: enter at 20/80, leave at 30/70, minimum dwell 5 bars).
    - **R10 update:** E4 has since reported, with its own R10 verification (E4 report §5-§6).
      - It recommends the percentile rank of ATR14 over 500 bars, time-of-day-deseasonalised on intraday charts because the raw 5-minute ATR percentile largely follows the session clock.
      - Its display default is Hys-B: enter at 15/85, leave at 35/65, dwell 10.
      - The state carries only weak forecasting information: R² for the next-20-bar absolute range ≤ 0.07, and ≈ 0 at 60 bars on 1-hour and BTC. Hys-B's stability costs part of that information.
      - The REG-2 z-score rule above and E4's percentile rule are alternatives. The architect must pick one (residual concern).
  - **Clock key:** the NY 3-hour block, `hour(time, tz)/3` (QPOT-03, TIME-2).
  - **Pooling:** the three-level formula of §3.13 with m = 30. Read a cell only after its count reaches max(150, 20H).
  - **Ledger split:** report hit/expected per cell, with Wilson intervals and n ≥ 20 (REG-2).
  - **Base-rate disclosure** on a random walk: ER ≥ 0.40 on 15.7% and ADX ≥ 25 on 38% of bars [study:quant_regime].
  - **Knowable at:** bar t close. Learning uses the state at the window's start (`state[H]`).
- **Required data:** OHLC; the session time zone.
- **Pine v6 availability:** feasible (`var` arrays; the engine already has a regime-keyed surface).
- **Proxy limitations:** the US/UK DST mismatch shifts London-session cells for about 3-4 weeks a year. 3-hour blocks absorb most of it [study:quant_pot].
- **Useful when:** calibrating PoT and forecast bands, and reporting accuracy by regime.
- **Fails when:**
  - the key carries no information: the `htfBias` key, M12 trend rows −0.02 … +0.41% [study:quant_regime];
  - cells are too thin;
  - volatility rows are stacked on time-of-day rows. That **hurts** by diluting samples (15-minute −2.38% vs −4.06%) [study:quant_regime].
- **Validation experiment:** (with QPOT-03 / REG-1, §3.6, plus a regime-split audit)
  - H: after the unit fix, the PoT calibration gap in each volatility tercile is within ±2 pp.
  - Outcome: strict trade-through within H.
  - Sample: candidate ledger, 6 CME futures + BTC.
  - Horizon: H = 30 / 12.
  - Baseline: zero gap.
  - Metric: CITL per tercile.
  - Test: block-variance CI.
  - Pass: all three CIs include 0, and |CITL| ≤ 2 pp.
- **Existing evidence:** [study:quant_regime] §2.6 table (M8 best); [study:quant_pot] §2.2.
- **APEX recommendation:** INCLUDE-CORE.
  - M2 REGIME: the volatility state with hysteresis, for display and stratification only.
  - M4: surfaces keyed by time of day plus the blended unit.
    - **R10 conflict note:** quant_regime found time-of-day rows plus the blended unit the best of 13 surface designs. E4 §6.2, on its own design, found no consistent gain from a time-of-day clock over regime rows and recommends the blended unit alone (with an R10 caveat that the comparison is one-sided). This is unresolved; Phase 6 must test both on the same ledger.
  - EXCLUDE trend-state keys for probability surfaces.
- **Sources:** [study:quant_regime] REG-1, REG-2; [study:quant_pot] QPOT-03; `apex/research/experiments/E4_regime_calibration.md` (pre-registration §1, results §5-§6, R10 verification).

### 3.17 Non-stationarity: forgetting and drift monitoring
- **Classification:**
  - A; moderate for the methods.
  - Strong *negative* for a two-window test re-read after every record.
  - Moderate (null) for an SMC-crowd "era" shift.
- **Definition:** The outcome distribution's parameters (hit rate beyond baseline, calibration, volatility scale) change over time. Four tools:
  1. **Exponential forgetting.** Discounted sufficient statistics replace cumulative ones.
  2. **Two-window comparison** (x1_behavioral X1B-5). The recent n_R records are compared with all earlier records.
  3. **Sequential change detection.** CUSUM (Page 1954, unverified): S_t = max(0, S_{t−1} + x_t − μ₀ − k), with an alarm at S_t > h.
  4. **Anytime-valid comparison.** A confidence sequence on the difference (§3.19).
- **Market mechanism:**
  - Structural change happens: venue or tick-size changes, contract redesigns, a different retail share, and the decay of published anomalies.
  - McLean-Pontiff report a 32-58% loss of anomaly returns after publication [study:x1_behavioral, not re-verified].
  - The study's era test found **no** SMC-crowd era effect [study:x1_behavioral T1, three markets, about 140,000 bars, era-internal baselines, with a placebo]. Reach excess post − pre:
    - BTC +2.3 ± 1.6 and +1.3 ± 1.2 pp;
    - EURUSD −0.1 ± 2.3 pp;
    - SPX −2.9 ± 4.0 pp, against a pre-vs-pre placebo of −2.1 ± 3.6 pp.
- **Mathematical implementation:**
  - **Forgetting:** s_t = λs_{t−1} + x_t and w_t = λw_{t−1} + 1, with estimate s_t/w_t and λ = 0.5^{1/h}.
    - The total weight tends to 1/(1 − λ).
    - The variance of the discounted mean of iid data is σ²(1 − λ)/(1 + λ), so the variance-equivalent sample size is (1 + λ)/(1 − λ).
    - For h = 500 records, n_equiv ≈ 1,443: forgetting costs precision directly.
  - **Two-window statistic:**
    - e_R = Σ_R(y − p₀)/n_R and e_E = Σ_E(y − p₀)/n_E;
    - z_Δ = (e_R − e_E)/√(V_R/n_R² + V_E/n_E²), with V = Σp₀(1 − p₀) or the block variance.
  - **The calibration problem** [R5 `out_extra.txt` §3]. Monte Carlo of the X1B-5 rule: n_R = 150, both windows ≥ 60, re-read after every record; iid records with p ~ U(0.3, 0.8); 2,000 paths. The share of null paths ever flagged "changed":

    | Threshold | N = 1,000 records | N = 3,000 records |
    |---|---|---|
    | \|z_Δ\| ≥ 2.0 | 0.770 | 0.989 |
    | \|z_Δ\| ≥ 3.0 | 0.128 | 0.342 |
    | \|z_Δ\| ≥ 3.5 | 0.033 | 0.096 |

    - Power for a true −5 pp edge shift at record 1,500 of 3,000 (1,000 paths; the share includes any pre-shift false alarm): 0.68 at |z| ≥ 3.0 (median first flag at record 1,777) and 0.28 at |z| ≥ 3.5 (record 1,938).
    - So a per-chart drift verdict is both prone to false alarms and weak.
  - **Honest rule:**
    - Show the recent and earlier edges with intervals, with no verdict word, by default.
    - Print "changed" only if |z_Δ| exceeds a threshold calibrated by Monte Carlo on the APEX placebo ledgers to ≤ 5% false alarms over the full history. That is ≈ 3.5-4.0 for N ≤ 3,000 independent records, and higher under overlap unless block variances are used. (R10: 3.5 suffices at N = 1,000 (3.3%) but not at N = 3,000 (9.6%); the 4.0 end of the range was not simulated and is an extrapolation.)
    - Alternatively, look only at a fixed schedule (e.g. every 500 records) with a Bonferroni split over the looks.
  - **Knowable at:** at each booking; it reads only resolved records.
- **Required data:** the ledger residuals (y − p₀) and their variances.
- **Pine v6 availability:** feasible. A `var array<float>` ring buffer of the last n_R residuals and variances, plus cumulative sums; O(1) per booking.
- **Proxy limitations:**
  - Sequential dependence between records (overlap) inflates z unless block variances are used.
  - A change in the baseline's own calibration (a new roll, a feed change) looks like a change in edge. The mirror-paired residual cancels part of it (§3.29).
- **Useful when:** answering "is it decaying?" per chart, and choosing between cumulative and discounted surfaces offline.
- **Fails when:**
  - it is read continuously with a fixed-α threshold;
  - n_R is small: power at a 5 pp shift is 0.28-0.68 within 1,500 records, as above;
  - forgetting is applied by default where no change exists, which throws away precision.
- **Validation experiment:** (S15)
  - H: with a Monte-Carlo-calibrated threshold, the APEX drift row shows a false "changed" on ≤ 5% of placebo ledgers over the full history.
  - Outcome: any "changed" flag.
  - Sample: placebo pickers on 6 CME futures × 5-minute / 1-hour, 8 seeds each, plus synthetic shift injections.
  - Horizon: the full chart history, read after every booking.
  - Baseline: the uncalibrated |z| ≥ 2 rule.
  - Metric: false-alarm share and detection delay.
  - Test: Monte Carlo proportion with a Wilson CI.
  - Pass: upper Wilson bound ≤ 5%. Report the power at a 5 pp shift (expected 30-70%) as the MDE.
- **Existing evidence:** [R5] the simulation above; [study:x1_behavioral] T1 (null era effect) and X1B-5 (proposal).
- **APEX recommendation:**
  - Drift row: INCLUDE-OPTIONAL (M8 CAL debug panel, off by default), with the calibrated threshold.
  - Era-aware priors: EXCLUDE.
  - Automatic forgetting in probability surfaces: EXCLUDE by default. Discounted surfaces are RESEARCH-ONLY: log the prequential score of cumulative vs recent surfaces and switch nothing automatically (as X1B-5 proposes).
- **Sources:** [R5] `r5_extra.py`, `out_extra.txt` §3; [study:x1_behavioral] §0, §2.2, X1B-5; Page 1954 (CUSUM, unverified); McLean & Pontiff 2016 (via study, not re-verified).

### 3.18 Proper scoring rules, calibration curves and the calibration hierarchy
- **Classification:** A; strong.
- **Definition:**
  - Brier: B = mean(p − y)². Log-loss: LL = −mean[y ln p + (1 − y) ln(1 − p)]. Both are strictly proper.
  - Brier skill against a reference: BSS = 1 − B/B_ref, where the reference is the distance-matched p₀. Climatology is too easy a reference.
  - Murphy decomposition: B = REL − RES + UNC.
  - Calibration slope and intercept: logistic regression of y on logit p. A slope < 1 means over-confident.
  - Calibration-in-the-large: CITL = mean(y) − mean(p).
  - Spiegelhalter z = Σ(y − p)(1 − 2p)/√Σ(1 − 2p)²p(1 − p).
  - ECE = Σ_b (n_b/n)|ȳ_b − p̄_b|.
  - For continuous forecasts:
    - pinball loss for quantiles, ρ_τ(u) = u(τ − 1{u < 0});
    - CRPS for distributions. The CRPS of the survival ladder is the sum of Brier scores over thresholds [study:calib_ml].
- **Market mechanism:** none. This is the measurement standard that spec §15 requires before any "probability" label.
- **Mathematical implementation:** (online)
  - Accumulate [n, Σ(p − y)², Σ(p₀ − y)², ΣLL, Σp, Σy] in `var` arrays.
  - Reliability: 10 equal-width or, better, equal-mass bins of [n_b, Σp_b, Σy_b]. Show a bin only when its n_eff ≥ 30.
  - Calibration slope: 3 Newton steps on the binned sufficient statistics, or read b from online Platt.
  - **Calibration hierarchy** (Van Calster et al. 2016, verified by study). Show only the level the sample supports:
    - *mean* (CITL);
    - *weak* (intercept 0, slope 1);
    - *moderate* (the reliability curve);
    - *strong* ("unrealistic").
  - **Sample-size rule:** ≥ 100 events and ≥ 100 non-events (ideally 200), divided by deff, before showing a slope (Collins et al. 2016, verified by study).
  - Grade the **uncapped** forecast. A 95% display cap makes the score improper near d = 0 [study:calib_ml].
  - **Score the bar-close value only.** The live PoT moves a median 10.9 pp (p90 26.4 pp) inside one 1-hour bar, and crosses 70% inside 27% of bars [study:x1_behavioral T5, 16,481 NQ 1-hour bars walked on 1-minute paths]. Intrabar values are not forecasts in the ledger's sense.
  - **Knowable at:** at resolution. The display reads the last confirmed state.
- **Required data:** a forecast frozen at open, plus the outcome.
- **Pine v6 availability:** feasible, O(1) per booking.
- **Proxy limitations:**
  - The plug-in ECE is biased upward at small n (Roelofs 2020, Kumar 2019, verified by study).
  - Spiegelhalter z is weak against an intercept shift. GC 1-hour has CITL −4.25 pp but z only 2.45, and about 0.9 after deff 7.7 [study:calib_ml].
- **Useful when:**
  - grading PoT, the race, forecast direction, forecast bands and signal states (the spec §15 list);
  - building the Forecast Quality Score (M6), which should come from these scores, not from feature agreement.
- **Fails when:** computed on selected targets only (bandit feedback), on capped values, on intrabar values, or without the design effect.
- **Validation experiment:** (S1)
  - H: the engine's displayed PoT has calibration slope in [0.9, 1.1] and |CITL| ≤ 2 pp on clean charts.
  - Outcome: strict trade-through within H.
  - Sample: shadow ledger, 6 CME futures + EURUSD + BTC.
  - Horizon: H = 30 / 12.
  - Baseline: the distance-matched surface.
  - Metric: slope, CITL and LL.
  - Test: block-variance CIs.
  - Pass: as stated, with ≥ 100 events and ≥ 100 non-events after deff, on ≥ 6 of 8 sets.
  - The default surface already meets this in a replica: slope 0.99, ECE 0.004 on about 1.2 M rows [study:quant_pot]. The drift analytic does not: slope 0.66.
- **Existing evidence:** [study:quant_pot] §2.2; [study:calib_ml] §1.5-1.10, §2.3 B2; [study:x1_behavioral] T5.
- **APEX recommendation:** INCLUDE-CORE (M8 CAL; M6 FQ derives from it).
  - Labels follow the hierarchy: "score" → "relative rank" → "calibrated frequency (n, horizon)".
  - Any live intrabar value is labelled "live" and anchored to the bar-close value (X1B-2).
- **Sources:** [study:calib_ml] CAL-6; [study:quant_pot] QPOT-04; [study:x1_behavioral] T5, X1B-2; Gneiting & Raftery 2007 and Murphy 1973 (cited by study; unverified here).

### 3.19 Confidence intervals: Wilson, design effect, anytime-valid confidence sequences, power and MDE
- **Classification:** A; strong.
- **Definition:**
  - **Wilson score interval:** centre c = (p̂ + z²/(2n))/(1 + z²/n); half-width h = z·√(p̂(1 − p̂)/n + z²/(4n²))/(1 + z²/n). The engine's `f_wilson` (baseline lines 492-503) implements exactly this, with z = 1.96.
  - **Design effect:** deff = V_cluster/V_independent, where V_independent = Σp(1 − p).
  - **Normal-mixture confidence sequence** (two-sided): P(∀t: |S_t| < u(V_t)) ≥ 1 − α, with u(v) = √((v + ρ)·ln((v + ρ)/(ρα²))) (Howard et al. 2021 eq. 14, verified by study).
  - **Minimum detectable effect:** MDE ≈ (z_{1−α/2} + z_{1−β})·SE = 2.80·SE at α = 0.05 and 80% power with a fixed look. With an anytime boundary it is ≈ 3.9·SE [study:x1_tv_validation §2.3].
- **Market mechanism:** none.
  - Overlapping H-bar outcomes share one price path, so naive SEs are far too small.
  - Re-checking a fixed-α test after every booking inflates false positives (peeking).
- **Mathematical implementation:**
  - **Block variance:**
    - blocks are keyed by the record's *open* bar;
    - width W = max(2H, min(max(4H, bars per day), calcBars/25));
    - centred: V = G/(G − 1)·Σ_g(E_g − N_g·ē)², where E_g is a block's residual sum;
    - require G ≥ 20 blocks before any verdict [study:skeptic SKEP-3; calib_ml CAL-2].
  - **Wilson with deff:** apply it to (k/deff, n/deff).
  - **Confidence sequence:**
    - S = Σ(y − p₀), V = c_G·v_Block, ρ = 10;
    - ρ = 10 is tightest near V ≈ 82, about 370 trials at p ≈ 0.6. The boundary is 3.66 / 3.18 / 3.06 / 3.04 / 3.10 in z units at V = 10 / 25 / 50 / 100 / 250 [study:calib_ml];
    - **R10 note on α:** those values use α = 0.05 in the two-sided formula, which spends about 0.025 on each side. That is how the panel's one-sided 0.025 budget maps onto u(v). Plugging α = 0.025 into the two-sided formula instead gives 4.02 / 3.48 / 3.32 / 3.28 / 3.33, about 0.0125 per side [R10 `out_math_checks.txt` §3]. The code and the model card must state which convention they use;
    - three-way verdict with materiality δ: BEATS if S > u; NO MATERIAL EDGE if the upper bound < δ·n; INCONCLUSIVE otherwise [study:skeptic; Darmanin 2026 verified by study].
  - **Always print the MDE** next to INCONCLUSIVE. Without it, "not measurable" reads as "no edge" [study:skeptic].
  - **Knowable at:** after each closed block.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible. `f_wilson` exists, and `f_csBound` is a one-liner [study:calib_ml CAL-1 sketch].
- **Proxy limitations:**
  - With an estimated variance the confidence sequence is asymptotic.
  - For mirror-paired residuals, which are conditionally symmetric, the self-normalised version is non-asymptotic [study:skeptic §1.30].
- **Useful when:** every displayed rate and every verdict.
- **Fails when:**
  - there are few blocks: with G < 20 the cluster variance is biased down (Cameron, Gelbach & Miller 2008, cited by study);
  - the baseline is miscalibrated (use the mirror).
- **Validation experiment:** (S4, MV null-placebo test)
  - H: under random-side, random-distance placebo pickers on real data, the APEX verdict shows a false "BEATS" ≤ 2.5% (one-sided upper) over the full history, with peeking after every block.
  - Outcome: any false BEATS on a path.
  - Sample: 6 CME futures × 5-minute / 1-hour × 3 clock windows × 8 seeds.
  - Horizon: H = 30 / 12; full history.
  - Baseline: the engine's current `zEdge ≥ 2` rule.
  - Metric: false-verdict share.
  - Test: Wilson CI on the share.
  - Pass: ≤ 2.5% overall and ≤ 5% in the worst cell.
- **Existing evidence:**
  - **Wilson vs Wald, exact coverage** of nominal 95% intervals [R5, exact binomial sums, `out_verify.txt` §4]:
    - n = 20: p = 0.9, Wald 0.876 vs Wilson 0.957; p = 0.97, Wald 0.456 vs Wilson 0.979.
    - n = 50: p = 0.97, Wald 0.781 vs Wilson 0.937.
    - n = 300: both 0.94-0.96.
  - **Design effect** [R5]. Every-bar random levels 2 ATR away, strict trade-through within H:
    - ES 5-minute, H = 30 (n = 16,736): iid SE 0.38 pp vs batch means (W = 2H) 0.79 pp, **deff 4.2**; stationary bootstrap 0.77 pp, deff 4.0; Newey-West (lag H − 1) 0.75 pp, deff 3.8;
    - NQ 5-minute: deff 3.4-4.8. Two random-side seeds give 4.1 (`out_extra.txt`) and 4.7 (`out_dep.txt`) at W = 2H, so a single deff estimate carries about ±0.5 of seed noise;
    - ES and CL 1-hour, H = 12: deff 1.7-3.1.
    - Candidate probes (one per level per H bars): deff 1.4-2.8 [study:calib_ml].
    - On a non-overlapping grid (one record per H bars) with paired residuals: deff ≈ 1.06 [study:x1_tv_validation §2.3].
  - **Power** [study:x1_tv_validation §2.3, real CME data, null paired-residual SD 0.77]:

    | Grid pairs | SE | MDE, fixed look | MDE, anytime |
    |---|---|---|---|
    | 1,000 | 2.5 pp | 7.1 pp | 9.9 pp |
    | 10,000 | 0.80 pp | 2.2 pp | 3.1 pp |
    | 100,000 | 0.25 pp | 0.70 pp | 0.99 pp |

    - The per-chart active-ledger MDE is 5.5-9.5 pp per 5,000 bars (anytime), against effects worth detecting of 2-5 pp [study:skeptic §0.7].
  - **Peeking:**
    - re-checking z ≥ 2 after every trial gives a false "✓ EDGE" at some point on 10 / 15 / 20% of runs within 100 / 300 / 1,000 trials, vs ≤ 1.4% with the confidence sequence [study:calib_ml, simulation];
    - on 288 real null paths: 13.5% (z ≥ 2), 4.5% (one-sample CS), 0.7% (mirror CS), 0.3% (self-normalised mirror) [study:skeptic].
- **APEX recommendation:** INCLUDE-CORE (M8 CAL).
  - Wilson for fixed-time rates; confidence sequences for verdicts; deff everywhere; the MDE printed with every inconclusive verdict.
  - This replaces the engine's `zEdge ≥ 2` rule (baseline line 2390).
- **Sources:** [study:calib_ml] §1.28-1.30, CAL-2; [study:skeptic] §1.21-1.30, SKEP-2/3; [study:x1_tv_validation] §2.3; [R5] `out_verify.txt` §4, `out_dep.txt` E, `out_extra.txt` §1; Wilson 1927, Brown-Cai-DasGupta 2001 and Kish 1965 (unverified).

### 3.20 HAC variance (Newey-West), Diebold-Mariano paired forecast comparison, and clustered SEs across symbols
- **Classification:** A; strong.
- **Definition:**
  - **Long-run variance of a mean** of a dependent series e_t (demeaned):
    - Ω̂ = γ̂₀ + 2Σ_{j=1}^{L} w_j·γ̂_j, with γ̂_j = (1/n)Σ_{t>j} e_t e_{t−j}.
    - SE(ē) = √(Ω̂/n).
    - Newey-West uses Bartlett weights w_j = 1 − j/(L + 1), which keep Ω̂ ≥ 0.
    - Hansen-Hodrick uses uniform weights w_j = 1 up to L = H − 1. That is the exact MA(H − 1) structure of overlapping H-step errors, but Ω̂ can come out negative.
  - **Diebold-Mariano (DM)** for two forecasts of the same target:
    - loss differential d_t = ℓ(e_{1,t}) − ℓ(e_{2,t});
    - DM = d̄/√(Ω̂_d/n), approximately N(0, 1) under equal predictive accuracy.
    - Harvey-Leybourne-Newbold (HLN) small-sample correction: DM* = DM·√((n + 1 − 2h + h(h − 1)/n)/n), compared with t_{n−1}, for an h-step forecast.
  - **Cluster-robust variance across symbols:**
    - V = G/(G − 1)·Σ_g(Σ_{i∈g} e_i)²/n², with clusters g = calendar weeks spanning all symbols.
    - Two-way clustering (week and symbol): V = V_week + V_symbol − V_week∩symbol (Cameron, Gelbach & Miller 2011, cited by study). Use it only when both dimensions have about 20 or more clusters [study:x1_tv_validation §1.12].
- **Market mechanism:**
  - Overlapping forecast windows share one price path.
  - Same-day moves correlate across symbols. The equity-index futures share a factor, and cross-asset shocks (2026-03-23) hit everything at once.
  - Pairing two forecasts on the same origins cancels the shared path. That is why paired comparisons have far more power than two separate hit rates.
- **Mathematical implementation:**
  - **Lag choice:** L ≥ H − 1 for H-step overlapping outcomes; L = 1.5H-2H is a safe default (see the lag table under Proxy limitations).
  - **[R5 `out_extra.txt` §1]** Every-bar random levels 2 ATR away, strict trade-through within H. SEs in pp:

    | Set | iid | batch W = 2H | batch W = 4H | NW L = H−1 | NW L = 2H | HH L = H−1 |
    |---|---|---|---|---|---|---|
    | ES 5-min, H = 30 (n = 16,736) | 0.39 | 0.79 (deff 4.2) | 0.78 | 0.75 (3.8) | 0.79 (4.2) | 0.84 (4.8) |
    | NQ 5-min, H = 30 | 0.38 | 0.78 (4.1) | 0.82 | 0.77 (4.1) | 0.80 (4.4) | 0.87 (5.1) |
    | ES 1-hour, H = 12 (n = 1,369) | 1.30 | 1.93 (2.2) | 2.31 | 1.96 (2.3) | 1.98 (2.3) | 2.08 (2.5) |
    | CL 1-hour, H = 12 | 1.32 | 2.04 (2.4) | 1.98 | 1.99 (2.3) | 1.95 (2.2) | 2.09 (2.5) |

    - Newey-West at L = H − 1 … 2H, batch means at W = 2H … 4H and the stationary bootstrap (§3.21) agree within about 10-20%.
    - Hansen-Hodrick is about 10-20% larger.
    - Any of these is acceptable. The iid SE is 2× too small at H = 30.
  - **Paired grid for DM in Pine and in strategy twins** [study:x1_tv_validation §1.11]:
    - decide every G = H + 1 bars;
    - each role (DOL, MIRROR, NEAREST, GEO, TREND, RANDOM) trades the same timestamps;
    - the paired residual D = y − y_role then has deff ≈ 1.06 and SD ≈ 0.77.
  - **Nested models.** When the challenger nests the baseline (baseline + a feature), DM is conservative. A Clark-West-type adjustment exists (unverified). APEX reports DM and treats the result as conservative.
  - **Knowable at:** offline, over a closed evaluation set. Paired-grid records resolve at t + H.
- **Required data:** per-origin losses of both forecasts on identical origins (ledger exports, or E1-style arrays); calendar-week ids; symbol ids.
- **Pine v6 availability:**
  - NW is partial. It needs the ordered residual series (a ring buffer) and O(N·L) work per evaluation, so compute it on `barstate.islast` only.
  - The in-Pine default stays the block variance of §3.19, which is O(1) per booking.
  - The paired grid is feasible.
  - DM itself belongs in MV.
- **Proxy limitations:**
  - HAC is asymptotic. With few effective blocks (n/L < 20) it is biased down, like cluster variances.
  - A Bartlett kernel with too small an L under-states the variance [R5 `out_nw_lag.txt`, ES/NQ 5-minute, H = 30]. Measured deff by lag:

    | Lag L | deff |
    |---|---|
    | 5 | 1.9-2.0 |
    | 15 (= H/2) | 3.0-3.2 |
    | 29 (= H − 1) | 3.8-4.1 |
    | 45-120 | 4.1-4.4 |

    So L ≥ H − 1 is a minimum, and about 1.5H-2H reaches the plateau.
- **Useful when:** every forecast comparison (S2, S3, S8, E1), every pooled multi-symbol estimate, and any t-statistic of a mean return.
- **Fails when:**
  - L < H − 1;
  - the losses come from different origin sets (unpaired);
  - symbols are pooled with an iid or per-symbol SE.
- **Validation experiment:** (S16, MV self-test)
  - H: NW (L = H − 1 … 2H), block variance (W = 2H … 4H) and the stationary bootstrap all give 95% CIs that cover a known truth 93-97% of the time.
  - Outcome: CI coverage of the true mean touch rate.
  - Sample: 2,000 synthetic paths with GARCH-like volatility, intraday seasonality and random levels (truth known), plus real-data agreement checks on ES/NQ/CL/GC 5-minute and 1-hour.
  - Horizon: H ∈ {12, 30, 60}.
  - Baseline: the iid SE (expected coverage ≈ 67% at deff ≈ 4 and 83% at deff 2 [R10 arithmetic]).
  - Metric: coverage, and the ratio of SEs between methods.
  - Test: binomial CI on coverage.
  - Pass: coverage 93-97% for all three, and real-data SE ratios within [0.8, 1.25].
- **Existing evidence:**
  - [R5] the table above.
  - [E1-wip] E1's pre-registered point-forecast test is a one-sided DM with NW lag H and HLN, Holm across 33 tests per pool. Its holdout verdict: no method beats the random walk.
  - [study:x1_tv_validation] §2.3-2.4: the grid design effect is 1.06; 6 CME symbols are 3.1 effective symbols.
  - [study:calib_ml]: an asymptotic confidence sequence for dependent data with HAC exists as a 2026 preprint (Ge & Liu, abstract verified; graded moderate).
- **APEX recommendation:** INCLUDE-CORE in MV.
  - DM with NW (L ≥ H − 1) and HLN for every forecast comparison.
  - Week-clustered SEs whenever symbols are pooled; report effective symbols.
  - In Pine, use block variance (§3.19) and the paired grid for role comparisons.
  - Redundancy: NW, block variance and the block bootstrap estimate the same long-run variance. Use one per context (§4).
- **Sources:** [R5] `r5_extra.py`, `out_extra.txt` §1, `nw_lag_check.py` → `out_nw_lag.txt`; [study:x1_tv_validation] §1.11-1.12, §2.3-2.4, §2.7 (Diebold & Mariano 1995; Cameron, Gelbach & Miller 2008/2011, all graded there); [E1-wip]; Newey & West 1987, Hansen & Hodrick 1980, Harvey, Leybourne & Newbold 1997 and Clark & West 2007 (unverified).

### 3.21 Bootstrap (iid, block, stationary) and Monte Carlo
- **Classification:** A; strong.
- **Definition:**
  - The bootstrap resamples the observed data to approximate a statistic's sampling distribution.
  - **Moving-block bootstrap:** resample contiguous blocks of length ℓ.
  - **Stationary bootstrap** (Politis-Romano): blocks of geometric length with mean ℓ = 1/p, wrapping circularly. It keeps dependence within blocks and yields a stationary resample.
  - **Monte Carlo:** simulate from a specified null or model.
- **Market mechanism:** Outcomes overlap (H-bar windows), volatility clusters, and calendar days cluster across symbols. The iid bootstrap ignores all three.
- **Mathematical implementation:**
  - **Stationary bootstrap index generator:**
    - draw i₁ ~ U{1..n};
    - for each t > 1, with probability p jump to a new uniform index; otherwise i_t = i_{t−1} + 1 (mod n).
    - Choose ℓ ≈ 2H-4H for H-bar outcomes, or one trading day for day-clustered statistics.
    - Use B = 1,000-2,000 resamples.
  - **Day-block bootstrap:** resample symbol-days or calendar days. The calendar-day version is conservative because ES/NQ/RTY/YM move together [study:quant_pot].
  - **Synthetic nulls for Monte Carlo:**
    1. a driftless Gaussian random walk with intrabar steps;
    2. **sign-flip / mirror series:** each bar rebuilt from the previous synthetic close with its own range and body, mirrored with probability ½. This keeps ranges, timing and volatility clustering, and destroys direction [study:quant_regime, academic_sr];
    3. bar-mirroring in place.

    A *directional* claim must beat these nulls. A *volatility or clock* effect should survive them.
  - **Online (Poisson) bootstrap** (Oza-Russell style, unverified): each booked block gets weight w_b ~ Poisson(1) in each of B replicate accumulators. This is feasible in Pine at O(B) per block, but it is non-deterministic across loads (below). It is not recommended.
  - **Knowable at:** offline (MV).
- **Required data:** exported ledgers or bar data (Python harness).
- **Pine v6 availability:** partial.
  - `math.random(min, max, seed)` exists, and a seed makes the sequence repeatable [docs].
  - But the sequence starts at the script's first call. The first bar differs between date ranges and loads, so a "random candidate" depends on the start point [study:x1_tv_validation G18]. Use a time-keyed hash (e.g. a function of `time` and a constant) where repeatability matters.
  - B resamples × n per bar wastes CPU within the 500 ms per-loop limit [docs: limitations.md]. In Pine use batch means (§3.19), and keep the bootstrap and Monte Carlo in MV.
  - Do not draw Monte Carlo path fans on the chart. Spec §17 forbids "random extra forecast lines".
- **Proxy limitations:** the block bootstrap assumes stationarity within the sample. Regime breaks such as the 2020 crypto crash violate it, so report sub-period results.
- **Useful when:** computing a CI of any ledger metric offline, or validating every in-Pine test (placebo, mirror, sign-flip).
- **Fails when:**
  - the iid bootstrap is used on overlapping data;
  - ℓ is too short relative to H;
  - there are only a few independent days (short samples; say so).
- **Validation experiment:** (inside S16)
  - H: stationary-bootstrap 95% CIs of a touch-rate excess cover the true value in 93-97% of synthetic replications.
  - Outcome: coverage.
  - Sample: GARCH-like synthetic paths with seasonality.
  - Horizon: H = 30.
  - Baseline: the iid bootstrap (expected ≈ 67% at deff ≈ 4).
  - Metric: coverage.
  - Test: binomial CI.
  - Pass: coverage within [93%, 97%].
- **Existing evidence:**
  - [R5] ES 5-minute, H = 30: the iid SE understates the overlap-aware SE by a factor of 2.0 (deff 4.0). The stationary bootstrap (ℓ = 60) and batch means (W = 60-120) agree within 0.02 pp.
  - With W = 8H the batch estimate fell to deff 2.1. Too few blocks make batch means noisy too.
  - [study:quant_pot] 2,000 day-block resamples gave CIs for every log-loss comparison.
  - [study:skeptic] 288 + 96 real paths with placebo pickers validated the verdicts.
  - [study:x1_behavioral] era tests used time-block bootstrap (500 bars intraday, 120 daily; 400 resamples).
- **APEX recommendation:**
  - INCLUDE-CORE in MV (CIs in BACKTEST_REPORT and VALIDATION_REPORT).
  - Pine: EXCLUDE resampling and use batch means.
  - Monte Carlo nulls: INCLUDE-CORE in MV.
- **Sources:** [R5] `out_dep.txt` E; [study:quant_pot] §2.2; [study:skeptic] §2.4; [study:x1_tv_validation] G18; [docs] math.md (`math.random`), limitations.md; Efron 1979, Künsch 1989, Politis & Romano 1994 and Oza & Russell 2001 (unverified).

### 3.22 Significance and multiple testing (Bonferroni, Holm, Benjamini-Hochberg, α budgets)
- **Classification:** A; strong.
- **Definition:**
  - **Bonferroni:** reject H_i if p_i ≤ α/m. This controls the FWER.
  - **Holm:** sort p₍₁₎ ≤ … ≤ p₍m₎; reject while p₍i₎ ≤ α/(m − i + 1); stop at the first failure. It controls the FWER and is uniformly more powerful than Bonferroni.
  - **Benjamini-Hochberg (BH):** find the largest i with p₍i₎ ≤ q·i/m and reject 1..i. It controls the FDR under independence or positive dependence.
  - **Benjamini-Yekutieli (BY):** use q/(i·Σ_{k=1}^m 1/k) for arbitrary dependence.
  - **Anytime α budget:** give claim k a confidence sequence at level α·w_k with Σw_k ≤ 1. The weighted Ville bound keeps P(ever a false claim) ≤ α under any dependence and any peeking [study:skeptic citing Benhamou et al. 2026, abstract read by study B].
- **Market mechanism:**
  - Users scan many symbols, timeframes and settings; developers scan many features.
  - The best of k null configurations looks significant.
  - "Statistically significant" is not "profitable". Significance with gross returns, or a tiny effect on a huge n, says nothing about tradeability (spec §10; §3.28).
- **Mathematical implementation:**
  - Under the null, E[max z] over k configurations is 1.53 (k = 10, P(max ≥ 2) = 20%), 2.21 (k = 45, 64%) and 2.51 (k = 100, 90%).
  - Flipping through 10 symbols at one look gives a 21% chance of at least one false "✓ EDGE", and 80% with peeking [study:skeptic, simulation].
  - **In-panel budget:**
    - the primary verdicts (mirror edge, R-expectancy) get α = 0.025 each;
    - family and league rows are "exploratory", with bands at α/k and no verdict words (SKEP-9).
  - **Offline (MV):** Holm across the pre-registered hypotheses (§8). BH at q = 0.05 only for exploratory screens, labelled as such.
  - **t-hurdle** for new factors: t > 3 [study:skeptic citing Harvey-Liu 2020 and Chen-Zimmermann 2022, verified by study].
  - **Knowable at:** offline; in Pine, at each closed block.
- **Required data:** p-values or confidence sequences per hypothesis, and the *complete* list of tests run, including failures.
- **Pine v6 availability:** feasible. A fixed α split; Holm needs `array.sort`.
- **Proxy limitations:** Holm and BH assume the family is fixed in advance. They cannot correct for forking paths that were never recorded.
- **Useful when:** any report with more than one comparison; the in-chart accuracy panel.
- **Fails when:** the family of tests is defined after seeing the data (forking paths). Pre-register (§8).
- **Validation experiment:** (placebo panel test)
  - H: with the α budget, the APEX accuracy panel's total false-verdict rate under placebo pickers is ≤ 5% over a full history with peeking.
  - Outcome: any false verdict word on the panel.
  - Sample: placebo pickers on 6 CME futures × 2 timeframes × 8 seeds.
  - Horizon: full history.
  - Baseline: unadjusted per-row z ≥ 2.
  - Metric: false-verdict share.
  - Test: Wilson CI.
  - Pass: upper bound ≤ 5%.
- **Existing evidence:**
  - [R5, synthetic] m = 55 tests (50 null, 5 true at z = 3.5), 4,000 replications (`out_verify.txt` §6):

    | Method | FWER | mean true positives | FDR |
    |---|---|---|---|
    | raw p < 0.05 | 0.922 | 4.70/5 | 0.323 |
    | Bonferroni | 0.046 | 2.89/5 | 0.013 |
    | Holm | 0.048 | 2.91/5 | 0.014 |
    | BH | 0.201 | 3.64/5 | 0.046 |

  - [study:calib_ml] Holm over 22 feature tests: only EQ (1-hour, p = 0.007) and age (opposite signs by timeframe) survive. Confluence, tier and draw become "unsupported", not "harmful".
  - [E1-wip] Holm across 33 forecast tests per pool: no survivor.
- **APEX recommendation:** INCLUDE-CORE (M8 CAL α budget; MV: Holm for confirmatory tests, BH for exploratory screens).
- **Sources:** [R5] `out_verify.txt` §6; [study:skeptic] §1.25, §2.3 G, SKEP-9; [study:calib_ml] §2.2(b), `holm_lifts.py`; [E1-wip]; Holm 1979, Benjamini-Hochberg 1995 and Benjamini-Yekutieli 2001 (unverified).

### 3.23 Sharpe ratio, Probabilistic Sharpe Ratio and the Deflated Sharpe Ratio
- **Classification:** A; strong (theory); offline only.
- **Definition:** (per observation, not annualised)
  - SR̂ = mean(R)/sd(R) over T observations (per trade in R units, or per bar).
  - γ̂₃ = sample skewness; γ̂₄ = sample **raw** kurtosis (normal = 3).
  - **Standard error (non-normal):** SE(SR̂) ≈ √[(1 − γ̂₃·SR̂ + ((γ̂₄ − 1)/4)·SR̂²)/(T − 1)] (Mertens 2002, unverified; the PSR denominator).
  - **PSR(SR*)** = Φ[(SR̂ − SR*)·√(T − 1) / √(1 − γ̂₃·SR̂ + ((γ̂₄ − 1)/4)·SR̂²)].
  - **Expected maximum Sharpe of N trials under the null:** SR₀ = √(V[SR̂_n])·[(1 − γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e))].
    - γ = 0.5772156649 (Euler-Mascheroni).
    - V[SR̂_n] is the variance of the Sharpe estimates across the N trials.
  - **DSR** = PSR(SR₀): the confidence level (one minus a one-sided p-value) at which the observed Sharpe exceeds the expected best-of-N null Sharpe. Despite the name it is not a calibrated probability that the strategy has skill, so APEX reports it as "DSR = 0.xx", never as a % chance (spec §15).
  - Reference: Bailey & López de Prado (2014), J. Portfolio Management 40(5).
    - The primary text was **not opened** (host not reachable).
    - The structure (γ-blend, N, cross-trial SD of SR, non-normality term, T) was corroborated by a web-search summary of secondary sources in the earlier session, and every formula was checked by Monte Carlo below.
- **Market mechanism:**
  - Selection inflation: many configurations are tried and the best is reported.
  - Non-normal (negatively skewed, fat-tailed) returns make a given Sharpe less reliable.
- **Mathematical implementation:**
  - **Inputs to fix before computing:**
    - N = the number of *effective* independent configurations tried. Cluster correlated trials, and count the developer's and the user's searches.
    - T = n_eff if returns overlap (trades opened every bar on H-bar holds).
    - R net of costs (§3.28).
  - **Annualisation:** SR_ann = SR·√(periods per year) only for iid returns. With autocorrelated returns use a Lo-type correction (unverified), or compute DSR per trade.
  - **Do not feed the Strategy Tester's Sharpe into DSR.** It uses monthly returns with a 2% risk-free rate and depends on order sizing [study:x1_tv_validation §0.6]. Use exported per-trade R.
  - **MinBTL:** (E[max of N standard normals])² / SR² years, with E[max] taken from the γ-blend approximation above.
  - **Knowable at:** offline, at the end of a fixed sample.
- **Required data:** per-trade or per-period returns of the selected configuration, plus the Sharpe estimates of all trials.
- **Pine v6 availability:** infeasible in a meaningful way.
  - Pine cannot know how many configurations the user tried.
  - A PSR readout of the ledger's R series is possible, but it must say "N = 1 assumed".
- **Proxy limitations:**
  - A DSR cannot detect look-ahead. A leaky oracle with Sharpe 35 survives DSR and PBO [study:skeptic citing Gençay 2026].
  - The best SMC sweep results in Mahadzva (SSRN 7430998) fail DSR at every defensible trial count [study:skeptic, abstract re-fetched by study B].
- **Useful when:** reporting any strategy-like result in BACKTEST_REPORT.md (spec §24.8).
- **Fails when:** N is under-counted, T is not deflated for overlap, or returns are gross of costs.
- **Validation experiment:** (MV reporting rule; part of S11)
  - H: an APEX signal configuration's net per-trade Sharpe exceeds the best-of-N null.
  - Outcome: net R per trade.
  - Sample: walk-forward OOS trades, 6 CME futures + BTC.
  - Horizon: bracket with time-out H.
  - Baseline: the best-of-N null (SR₀).
  - Metric: DSR, plus SR̂, T, n_eff, γ₃, γ₄, N_eff (with its derivation) and PSR(0).
  - Test: DSR.
  - Pass: DSR ≥ 0.95 net of costs, plus a forward-only confirmation (§3.25).
- **Existing evidence:**
  - **Expected maximum** [R5, synthetic, `out_verify.txt` §1]. T = 500 iid N(0, 1) returns per strategy; Monte Carlo mean of max SR vs the SR₀ formula (V = 1/(T − 1)). The approximation holds within 0.0022 (relative error 6% at N = 2, ≤ 3% for N ≥ 10). R10's exact integration of E[max of N normals] agrees: the γ-blend overstates it by 2.3% at N = 10 and 1.3% at N = 45, and understates it by 7.9% at N = 2 [R10 `out_math_checks.txt` §2].

    | N | Monte Carlo | formula |
    |---|---|---|
    | 2 | 0.0248 | 0.0233 |
    | 10 | 0.0683 | 0.0705 |
    | 45 | 0.0989 | 0.1001 |
    | 100 | 0.1121 | 0.1133 |
    | 1,000 | 0.1467 | 0.1457 |

  - **PSR(0) under a true zero Sharpe** should be Uniform(0, 1). Shares below 0.05 / above 0.95 (T = 250, 20,000 replications):
    - normal returns: 0.051 / 0.051;
    - t(4): 0.057 / 0.053;
    - negatively skewed lognormal: 0.058 / 0.054 with the non-normal term, vs 0.032 / 0.079 when normality is assumed.
    - So the γ₃/γ₄ correction matters under skew.
  - **Worked example** [R5]: SR̂ = 0.10 per trade, T = 500, γ₃ = −0.5, γ₄ = 5. PSR(0) = 0.985.
    - N = 10 trials: SR₀ = 0.0705, DSR = 0.739.
    - N = 45: SR₀ = 0.1001, **DSR = 0.499** (a coin flip).
    - If the trials are correlated so that V[SR̂_n] is half the iid value: DSR = 0.737.
  - **MinBTL** [R5]: for N = 45 and an annual SR of 1 it gives 5.00 years (4.87 years with the exact E[max] = 2.208 [R10]). That matches "about 45 configurations exhaust 5 years" [study:skeptic citing Bailey et al. 2014].
  - **[E1-wip] economic check.** Across 99 forecast-method trials after costs, 3 had a net-ATR CI above 0, about the 2.5 expected by chance at a 2.5% one-sided tail (E1 report §7). The maximum DSR was 0.555: a live example of deflation.
- **APEX recommendation:** INCLUDE-CORE in MV and BACKTEST_REPORT. EXCLUDE from the indicator UI.
- **Sources:** [R5] `out_verify.txt` §1-3; [study:skeptic] §1.25, §2.2; [study:x1_tv_validation] §0.6; [E1-wip]; the quantstrat `deflated.Sharpe.R` listing and an encyclopedia entry via web-search summary (earlier session; secondary). Unverified: Bailey & López de Prado 2012 (PSR) and 2014 (DSR); Mertens 2002; Lo 2002.

### 3.24 Probability of Backtest Overfitting (PBO) by combinatorially symmetric cross-validation (CSCV)
- **Classification:** A; strong (theory); offline only.
- **Definition:** The probability that the configuration selected as best in sample ranks below the median out of sample. It is estimated as a frequency over the C train/test splits, so it describes the selection procedure on this sample; it is not a calibrated forecast for future data.
- **Market mechanism:** As §3.23: parameter searches overfit noise.
- **Mathematical implementation:** (Bailey, Borwein, López de Prado & Zhu)
  1. Build M (T × N): the per-period performance of N configurations on the same bars.
  2. Split the rows into S contiguous blocks of equal size, with S even. S = 16 gives C(16, 8) = 12,870 combinations.
  3. For each combination c of S/2 blocks:
     - train = the union of the blocks in c; test = the complement;
     - n* = the argmax of the train Sharpe;
     - ω̄_c = the ascending rank of n* in the test (1 = worst) divided by (N + 1);
     - λ_c = ln(ω̄_c/(1 − ω̄_c)).
  4. **PBO** = #{c : λ_c ≤ 0}/C.
  5. Also report the performance degradation (the slope of test SR on train SR across c) and the probability of an OOS loss.

  With H-bar labels, purge H bars at every block boundary (§3.26).
  - **Knowable at:** offline.
- **Required data:** M for all tried configurations (the parameter grid of APEX's free inputs).
- **Pine v6 availability:** infeasible (a full grid of configurations is needed).
- **Proxy limitations:**
  - Blocks must be long relative to H and to volatility regimes.
  - PBO is noisy for a single study.
- **Useful when:** choosing defaults for APEX inputs in Phase 6 (FAST vs BALANCED thresholds, horizon, minimum score).
- **Fails when:** the configurations are few and highly correlated (it overstates independence), or the series is short.
- **Validation experiment:** (S10)
  - H: the selected APEX default configuration is not overfit.
  - Outcome: the OOS rank of the in-sample-best configuration.
  - Sample: the parameter grid on 6 CME futures + BTC.
  - Horizon: per fold, with H-bar purges.
  - Baseline: the median configuration (λ = 0).
  - Metric: PBO, with a block-bootstrap spread.
  - Test: CSCV (S = 16).
  - Pass: PBO ≤ 0.2, with a 90% upper bound ≤ 0.35.
  - If it fails, choose the simpler default (spec §25, "prefer the simpler model").
- **Existing evidence:** [R5, synthetic, `out_verify.txt` §5]. T = 1,600, N = 50, S = 16, 5 replications each:
  - all-null: PBO = 0.52, 0.43, 0.64, 0.15, 0.72 (average ≈ 0.5, but very dispersed);
  - one skilled configuration (SR 0.1 per bar): 0.10, 0.15, 0.02, 0.00, 0.00;
  - one weakly skilled configuration (SR 0.03 per bar): 0.42, 0.48, 0.73, 0.43, 0.37, indistinguishable from the null.
  - So a single PBO number from one dataset is weak evidence. Report it with its bootstrap spread (resample blocks).
  - [study:skeptic] cites PBO via CSCV and MinBTL (strong theory).
- **APEX recommendation:** INCLUDE-CORE in MV for every tuned default. EXCLUDE from the indicator.
- **Sources:** [R5] `out_verify.txt` §5; [study:skeptic] §2.2; Bailey, Borwein, López de Prado & Zhu 2014/2017 (unverified here).

### 3.25 Walk-forward design and prequential evaluation
- **Classification:** A; strong.
- **Definition:**
  - **Walk-forward:** repeatedly fit (or select) on a training window, then evaluate on the next untouched window. It can be rolling or anchored (expanding).
  - **Prequential** (Dawid 1984, cited by study): forecast with the state before the outcome is known, score at resolution, and learn only from resolved outcomes. It is the online equivalent of walk-forward.
- **Market mechanism:** Non-stationarity. A model fitted on all the data cannot be evaluated on that data.
- **Mathematical implementation:**
  - **Offline (MV):** folds k = 1..K, each with:
    - train [t₀, t_k);
    - a purge gap of H bars;
    - test [t_k + H, t_k + H + L_test).
    - Add an embargo after each test block if that block is later reused for training (§3.26).
  - **Defaults:** training ≥ 6 months intraday (≥ 2,000 H-windows); test 1 month; K ≥ 6.
  - Aggregate OOS metrics over folds only.
  - Report per-fold results and a split-half stability check. "One strong period masking weak ones" is the commonest failure [study:skeptic citing Mesfin 2026].
  - **Concrete template (E1's frozen design, [E1-wip] pre-registration):**
    - expanding window, first fit at T₀ = 2,000 bars (5-minute) or 1,500 (CME 1-hour);
    - refit every R = 500 / 250 bars;
    - training origins s ≤ T − (H_max + 1), which is the purge;
    - the walk-forward range split chronologically at its midpoint into development and **holdout**;
    - verdicts on the holdout only.
  - **In Pine:** the ledger is prequential by construction (open at bar close, grade at resolution).
    - **Forward-only sub-ledger:** records opened on realtime bars (`not barstate.ishistory`) after the settings were fixed. These are the only true OOS records on a chart (SKEP-7).
    - Server-side alerts record realtime trial OPEN and RESOLVE messages as an immutable forward log, within the limit of 15 alerts per 3 minutes [study:x1_tv_validation §0.8, TVV-4].
    - The learning window depends on `last_bar_index`, which changes between loads [study:calib_ml §1.33]. Disclose it, and keep learners neutral until they are proven.
  - **Knowable at:** fold boundaries; resolution bars.
- **Required data:** bar data with timestamps; ledger exports; for forward tests, alert logs.
- **Pine v6 availability:** feasible for prequential grading, forward-only flags and alert logs. Offline walk-forward runs in MV.
- **Proxy limitations:** a chart's history is always in-sample to the developer's defaults and to the user's tuning.
- **Useful when:** for every number reported in VALIDATION_REPORT.
- **Fails when:**
  - folds leak (no purge);
  - folds or the holdout split are chosen after the results are seen;
  - the "holdout" was peeked at during development.
- **Validation experiment:** (the MV protocol itself)
  - H: the OOS result of each pre-registered hypothesis (§8) has the same sign in ≥ 5 of 6 folds and in both halves.
  - Outcome: the per-fold metric of each hypothesis.
  - Sample: as each hypothesis specifies.
  - Horizon: as each hypothesis specifies.
  - Baseline: as each hypothesis specifies.
  - Metric: sign agreement.
  - Test: binomial sign test across folds.
  - Pass: ≥ 5 of 6 folds and both halves.
- **Existing evidence:**
  - [study:skeptic] Zhang 2026: an LLM-found strategy with Sharpe ≈ 3 in discovery and validation fell to 0.26 on its holdout.
  - [study:calib_ml] prequential tests throughout.
  - [E1-wip] the frozen design above.
- **APEX recommendation:** INCLUDE-CORE (MV; M8 CAL forward-only sub-ledger; TVV-4 forward alerts).
- **Sources:** [study:skeptic] §1.29, SKEP-7; [study:calib_ml] §1.27, §1.33; [study:x1_tv_validation] §0.8, TVV-4; `apex/research/experiments/E1_forecast_paths.md` §1.2.

### 3.26 Purging and embargo for overlapping horizons
- **Classification:** A; strong.
- **Definition:**
  - Each label i spans [t_i⁰, t_i¹], from its open bar to its resolution bar (≤ t_i⁰ + H).
  - **Purging:** remove from the training set every sample whose span overlaps any test sample's span.
  - **Embargo:** also remove training samples that start within h_e bars after a test block ends, because features are serially dependent (López de Prado 2018 ch. 7, cited by study).
- **Market mechanism:** Overlapping labels share price paths. A training label that resolves inside the test period leaks the test outcome.
- **Mathematical implementation:**
  - Purge condition: t_i⁰ < t_test_end and t_i¹ > t_test_start.
  - Embargo: h_e = max(H, 0.01·T).
  - For the dependent-data variance use HAC with lag ≥ H − 1 (§3.20) or block variance (§3.19).
  - **Uniqueness weights:** u_i = the mean over t ∈ [t_i⁰, t_i¹] of 1/c_t, where c_t is the number of labels active at t. Use them as sample weights.
  - **Knowable at:** offline.
- **Required data:** label start and end times (ledger export).
- **Pine v6 availability:** n/a. In Pine the analogue is "learn only at resolution, predict with the state before open", which the ledger already does [study:calib_ml §3.1].
- **Proxy limitations:** none, provided label end times are stored.
- **Useful when:** any cross-validated or walk-forward fit in MV (PBO blocks, threshold tuning).
- **Fails when:** H is variable and not recorded. Store the resolution bar.
- **Validation experiment:** (MV leakage test)
  - H: without the purge, a deliberately leaky feature (a future-close proxy) shows an OOS lift; with the purge, the lift disappears.
  - Outcome: OOS ΔLL of the leaky feature.
  - Sample: ES 5-minute, BTC 1-hour.
  - Horizon: H = 30.
  - Baseline: the model without the leaky feature.
  - Metric: ΔLL.
  - Test: day-block bootstrap.
  - Pass: the lift is clearly positive without the purge and ≤ 0.2% LL with it.
- **Existing evidence:** [study:calib_ml] §1.28 (overlap remedies); [study:skeptic] §1.21; [E1-wip] purge of H_max + 1 origins in its frozen design.
- **APEX recommendation:** INCLUDE-CORE (MV).
- **Sources:** [study:calib_ml] §1.28; López de Prado 2018 chs. 4, 7 and Hansen & Hodrick 1980 (cited by study; unverified here).

### 3.27 Look-ahead, leakage and survivorship protections
- **Classification:** E/A; strong. These are enforced by construction and cannot be detected statistically [study:skeptic].
- **Definition:**
  - Look-ahead: using information not available at decision time.
  - Leakage: the outcome's information entering features or labels.
  - Survivorship: conditioning the sample on success. This covers delisted symbols, hits-only statistics and visual ghosts.
- **Market mechanism:** none. These are evaluation artefacts that make noise look like skill.
- **Mathematical implementation:** (rules for APEX)
  1. Structural state, scores, selection and learning run only when `barstate.isconfirmed`. `var` state rolls back on realtime ticks [docs].
  2. HTF data come from `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)`, never below the chart TF (CONTEXT.md).
  3. Pivots are confirmed at bar t + L and recorded with that knowable bar. Drawings anchored in the past must also record the selection bar (`activeSince`) [study:skeptic §1.20].
  4. Ledger records freeze their inputs and forecasts at open. Scores use uncapped values.
  5. Live intrabar values never enter the ledger or confirmed alerts. They are labelled "live" and anchored to the bar-close value. The live PoT swings a median 10.9 pp (p90 26.4 pp) within a 1-hour bar [study:x1_behavioral T5].
  6. No statistic is computed over hits only.
     - ETA uses time-to-event with censoring. With a fixed horizon, the KM median = the median of min(T, H + 1).
     - Adverse excursion uses all trials [study:skeptic §1.18].
  7. Ghosts are kept for every outcome, including targets replaced by a challenger [study:skeptic SKEP-10; study:x1_behavioral X1B-3].
  8. Offline symbol universes include expired contracts and the continuous-contract construction that TradingView actually provides (not back-adjusted by default [study:calib_ml]). Crypto universes include delisted coins where the data allow.
  9. The intrabar order of high and low is unknown.
     - On a 15-minute chart (10,799 trials, 6 CME futures, 1-minute truth), the deciding bar touched both barriers in 1.03% of trials.
     - Outcome disagreement with the truth: 0.19% for TradingView's emulator, 0.14% for the engine's colour rule, 0.02% for the Bar Magnifier [study:x1_tv_validation §2.2].
     - The effect on WIN|decided is ≤ 0.05 pp.
  - **Knowable at:** by definition.
- **Required data:** n/a.
- **Pine v6 availability:** feasible (these are coding rules).
- **Proxy limitations:** n/a.
- **Useful when:** always.
- **Fails when:** live-preview features leak into confirmed alerts (spec §19.1).
- **Validation experiment:** (S12, REPAINT_AUDIT)
  - H: every confirmed signal and ledger record is identical between a full historical load and a bar-replay (or PineTS prefix) run.
  - Outcome: diffs of exported records.
  - Sample: 6 CME futures + BTC at 3 timeframes.
  - Horizon: n/a.
  - Baseline: the historical load.
  - Metric: the count of differing records.
  - Test: exact comparison.
  - Pass: zero diffs.
  - Plus a leaky-oracle canary: inject a feature equal to the sign of the next close. The audit must catch it by construction review, not by statistics.
- **Existing evidence:** [study:skeptic] §1.18-1.20, SKEP-1, SKEP-10; [study:x1_tv_validation] §2.2; [study:x1_behavioral] T5.
- **APEX recommendation:** INCLUDE-CORE (all modules; REPAINT_AUDIT).
- **Sources:** [study:skeptic]; [study:x1_tv_validation]; [study:x1_behavioral]; [docs] execution_model.md.

### 3.28 Transaction-cost sensitivity
- **Classification:** E/A; strong.
- **Definition:**
  - Net R = gross R − c/risk, where c = spread + commission + slippage, in price units (ticks × τ), and risk = the stop distance.
  - The break-even cost c* is the value of c at which the net metric is 0.
- **Market mechanism:**
  - Liquidity providers earn the spread; takers pay the spread and the impact.
  - On short timeframes, the cost is a large fraction of a typical move.
- **Mathematical implementation:**
  - Evaluate every trade-like metric (R̄, profit factor, DSR) at c ∈ {0, 0.5, 1, 2, 4} ticks per side (instrument-specific). Report the curve plus c*.
  - **Filter diagnostic:** the share of trades with c/risk > 10%. Much of the apparent edge on short timeframes disappears when they are removed [study:skeptic citing an open-source sweep backtest].
  - **Tradeability gate (M9):** the expected move E|ΔP_H| (from forward variance: ≈ √(2/π)·√V_H for a Gaussian, or empirical) must exceed k·c, with k = 5 by default. Otherwise the label is "poor location / insufficient movement".
  - **Fill-contract effects** that act like costs [study:x1_tv_validation §0.3, §2.1, §2.3]:
    - hit rule: touch minus strict trade-through is +0.05 to +0.82 pp of hit rate (largest on ES 5-minute, where the tick is coarse relative to the range);
    - entry at the signal close vs the next open: mean |ΔR| 0.03-0.06 R (p95 0.09-0.12 R) on clean CME data, and 0.50 R on GC 1-hour (session and roll gaps).
  - **Knowable at:** at entry (cost input) and at resolution (R).
- **Required data:** a user cost input in ticks (Pine cannot observe spread or commission), `syminfo.mintick`, `syminfo.pointvalue`.
- **Pine v6 availability:** feasible (an input plus arithmetic). Standard charts have no bid/ask data (see the orderflow study). A strategy twin can use the platform's commission and slippage settings.
- **Proxy limitations:**
  - Real slippage depends on size, time and volatility, so a constant cost is optimistic in fast markets.
  - Stops on coarse bars are filled at the stop price even when 1-minute prints gapped through. That is optimistic by +0.002-0.02 R [study:skeptic].
- **Useful when:** any R, EV or signal-quality readout (spec §16).
- **Fails when:** costs are omitted, which is the default in most indicator backtests.
- **Validation experiment:** (S11)
  - H: APEX signal states (STRONG BUY … STRONG SELL) have a net R̄ lower confidence bound > 0 at a realistic cost (e.g. ES 1 tick per side + commission).
  - Outcome: net R of a fixed bracket (target, stop, time-out H).
  - Sample: walk-forward OOS, 6 CME futures + BTC perpetual, 5-minute and 1-hour.
  - Horizon: time-out H = 60.
  - Baselines: random entry; always-long with drift adjustment; a simple trend rule.
  - Metric: drift-adjusted net R̄ and c*.
  - Test: confidence sequence on net R̄; Holm across states; DSR with an honest N.
  - Pass: lower bound > 0 in ≥ 4 of 7 sets after Holm, and DSR ≥ 0.95.
  - Report NOT RUN if data are lacking.
- **Existing evidence:**
  - [study:skeptic] C21: 14 OHLCV signal families on MNQ 5-minute 2021-2025 carry 0.07-1.50 points of gross content against a 2-point friction; none passes walk-forward (Mesfin 2026, re-read by study B).
  - C6/C8: FVG and OB reaction edges are "in the red after costs" (Nordman, re-fetched by study B).
  - [E1-wip]: 3 of 99 forecast trials had a positive net CI; max DSR 0.555.
- **APEX recommendation:** INCLUDE-CORE (M9 RISK cost input and gate; MV cost curves). Readouts say "gross" or "net".
- **Sources:** [study:skeptic] §1.31, C6, C8, C21, SKEP-4; [study:x1_tv_validation] §0.3, §2.1, §2.3; [E1-wip].

### 3.29 Paired mirror/placebo controls and the model-free R-expectancy test
- **Classification:** A; moderate (measured on real nulls).
- **Definition:**
  - **Mirror residual:** D = (y − p₀) − (y_m − p₀,m), where y_m is the outcome of the level at the same distance on the opposite side, on the same bar, under the same rule.
  - **R-expectancy:** under any martingale, every bounded target/stop/time-out rule has E[R] = 0 (optional stopping). With drift μ, Wald's identity gives E[R] = side·μ·E[τ]/risk [study:skeptic §1.15].
- **Market mechanism:**
  - Baseline miscalibration by clock, volatility state or roll gaps is direction-free, so the mirror cancels it.
  - Side skill moves D twice as much: the DOL goes up and the mirror goes down.
- **Mathematical implementation:**
  - S = ΣD over closed blocks, and V = ΣD_g² (self-normalised). The verdict uses the confidence-sequence boundary at α = 0.025 (§3.19).
  - R_adj = R_out − side·μ̂·τ/risk − c/risk, where μ̂ is the prequential mean of ΔC up to the record's open. Then block-centred variance and a confidence sequence.
  - For strategy twins, use the paired grid with G = H + 1 (§3.20).
  - **Knowable at:** at resolution.
- **Required data:** the ledger, with stored mirror outcomes.
- **Pine v6 availability:** feasible (SKEP-2/SKEP-4 sketches in the study).
- **Proxy limitations:**
  - The sharp null (exchangeability of DOL and mirror) fails on gappy instruments with tight stops, where the null is E[R] ≤ 0: GC 5-minute with tight stops gives −0.149 ± 0.036 R [study:skeptic].
  - Synthetic exports (`x1_tvv_tools/make_synth.py`) were built only to test the analyzer. Their outputs are not evidence [study:x1_tv_validation §2.5].
- **Useful when:** any edge verdict, on a chart or offline.
- **Fails when:** the picker's side skill is tiny relative to the MDE. The best-supported ICT effects are 2-5 pp, against an active-ledger MDE of 5.5-9.5 pp (anytime) [study:skeptic]. INCONCLUSIVE, with its MDE, is then the honest output.
- **Validation experiment:** (S4 for size, S5 for power)
  - H: the mirror-paired anytime verdict has ≤ 2.5% false BEATS on placebo pickers, and ≥ 50% power for an informed picker with a +5 pp side excess.
  - Outcome: verdicts.
  - Sample: placebo and informed pickers on 6 CME futures × 2 timeframes, n ≈ 2,000 records per path.
  - Horizon: H = 30 / 12.
  - Baseline: the one-sample CS.
  - Metric: false-alarm share and power.
  - Test: Wilson CIs on both shares.
  - Pass: false alarms ≤ 2.5%; power ≥ 50%.
- **Existing evidence:**
  - On 288 real no-skill paths, false "✓" rates were: z ≥ 2, 13.5%; one-sample CS, 4.5% (23% in busy-hour 5-minute); mirror CS, 0.7%; self-normalised mirror, 0.3% [study:skeptic].
  - Power for an informed picker rose from 19% / 44% to 23% / 71% (1-hour / 5-minute) [study:skeptic].
  - The null paired-difference SD is about 0.77 per pair on a non-overlapping grid. The anytime MDE is 9.9 pp at 1,000 pairs and 3.1 pp at 10,000 pairs [study:x1_tv_validation §2.3, real CME data].
- **APEX recommendation:** INCLUDE-CORE (M8 CAL primary verdicts; MV).
- **Sources:** [study:skeptic] SKEP-2, SKEP-4, §2.4 A; [study:x1_tv_validation] §1.11, §2.3, §2.5.

---
## 4. Interactions and redundancy

Never count the same evidence twice. Each group below measures one underlying quantity. APEX keeps **one representative per role** and treats the rest as diagnostics.

| Group | Members | Why they are one measurement | Keep |
|---|---|---|---|
| Scale | SD, EWMA σ, ATR, Parkinson/GK/RS/YZ, MAD, `ta.dev` | All estimate volatility. ATR/σ = κ ≈ 1.39-1.54 on clean CME data [study:skeptic]. Range estimators alone add +0.28% LL (n.s.) [study:quant_pot] | ATR14 for display distances; the blended unit or forward variance for probability surfaces; MAD for robust feature scaling |
| Normalising transform | z, robust z, percentile rank, tanh(z/c) | Monotone transforms of the same rank information | One transform per feature: percentile rank for regime-type features; bounded robust z for spike-type features |
| Trend / momentum | OLS slope, ROC, EMA slope, EMA separation, EMA stack, MACD, signed ER, +DI − −DI | The OLS slope is a parabolic-weighted mean return, with corr 0.91-0.95 to ROC over the same window (exact) [R5]. EMA-based measures are exponentially weighted sums of the same returns. None adds side skill beyond geometry (≤ 0.25% LL) [study:quant_regime]. Extrapolated, they lose to the random walk [E1-wip] | One trend factor (ROC or OLS slope in ATR units), descriptive, with drift shrunk to 0 by default (spec §8) |
| Regime labels | ER, CHOP, ADX, Hurst, VR | All describe the last window. Persistence ≈ 0; noise floors of 16-38% on a random walk [study:quant_regime] | The volatility state (persistent), plus at most one efficiency label for display, with base-rate disclosure |
| Probability of the same event | analytic PoT, empirical surface, vol-clock PoT, calibrated PoT | Same target and horizon. Combine by a gated mixture, never by summing scores | Empirical surface (time-of-day rows, blended unit) → gated OPS calibration → display |
| Forecast uncertainty | Gaussian ±zσ√H band, OLS prediction interval, empirical-quantile band, Monte Carlo fan | All describe the same H-bar error distribution. Gaussian and OLS intervals miscover [R5, §3.5, §3.10] | One empirical-quantile band in volatility units, shown only after W ≥ max(1,000, 25·H) resolved origins (R10 correction, E1 §8.3) |
| Location-at-a-level features | confluence count, key-level tier, "self-confluence" of PDH/PDL with its own anchor | The engine double-counts a key level with its own anchor (+5.25 points) [study:calib_ml CAL-5] | One source-tier attribute; each distinct price counted once |
| Correlated instruments | ES, NQ, RTY, YM | Cross-symbol return correlation 0.90-0.97 [R5]. 6 CME symbols are worth 3.1 effective symbols for paired residuals [study:x1_tv_validation, 149 grid points: indicative] | Pool with n_eff = k/(1 + (k − 1)ρ̄), or calendar-week clusters |
| Overlapping outcomes / long-run variance | every-bar H-window records; block variance; NW HAC; stationary or day-block bootstrap; Kish deff; ACF-based n_eff | All estimate the same long-run variance. deff ≈ 4 at H = 30 on 5-minute bars by every method (3.8-4.4) [R5] | Pine: open-keyed block variance (O(1)); MV: NW (L ≥ H − 1) for DM tests, and the block bootstrap for CIs. One method per report |
| Adaptivity | rolling windows, EWMA moments, discounted Beta-Binomial, drift-triggered switching | All trade precision for responsiveness. Stacking them double-discounts the data | One adaptation mechanism per statistic. Surfaces stay cumulative with time-of-day rows; the drift row is display-only |
| Verdict machinery | Wilson, confidence sequence, Holm, BH, DSR, PBO | Different roles that share one error budget | One α budget across all verdict words (0.025 + 0.025 in panel); Holm offline; DSR/PBO for tuned configurations only |

**Consolidation rules for the decision engine (spec §13.2).**
1. **Combine additively on the log-odds scale, relative to the distance baseline.**
   - Each module contributes a lift ℓ_k with its own shrinkage. The combined evidence is logit p₀ + Σw_k·ℓ_k.
   - Correlated modules receive a joint weight estimated from their covariance, never independent weights.
   - If the covariance is unknown, use the maximum of a correlated group, not the sum.
2. **A module with missing or unreliable data contributes ℓ = 0 at weight 0**, never a neutral-looking normal score (spec §13.2). M0 DATA supplies the flags:
   - warm-up incomplete;
   - volume missing or synthetic;
   - a roll gap in the window;
   - close jumps of more than 4 ATR on more than about 1% of bars (κ cue [study:skeptic §2.4 D]);
   - intermarket symbol unavailable.
3. **Scores stay scores.**
   - The Draw Score ranks. Only a graded, gated map turns it into a "calibrated frequency" (§3.18).
   - Selection is a utility decision: rank by E[U] = P·u, for example expected reach d·P(d). That peaks at d ≈ 0.75σ√H, where P ≈ 0.45. The study measured 1.10-1.43 ATR delivered vs 0.86-1.09 for the hand score [study:calib_ml].
4. **One α budget.** Every on-chart verdict word draws from a fixed, pre-declared budget (§3.22). Exploratory rows carry bands but no verdict words.
5. **One dependence model per context.** A number and its CI must use the same variance estimator, and that estimator must be named in the readout or report.

---

## 5. Data requirements and assumptions

### 5.1 Data and assumptions
- **Inputs available in Pine:**
  - OHLC; volume (quality varies); `time`;
  - `syminfo.*` (mintick, pointvalue, type, timezone);
  - `request.security` for HTF and other symbols (≤ 40 unique requests, 64 on Ultimate);
  - expected future bar times up to 500 bars ahead (`time(..., bars_back = −i)`) [docs].
- **Not available:** bid/ask, depth, true aggressor volume, holiday calendars, news calendars, trial counts, other users' searches.
- **Sample sizes the platform allows** [study:x1_tv_validation]:
  - per-chart ledger: about 2,500-3,500 candidate probes per 5,000 bars [study:calib_ml];
  - Strategy Tester trade list: 9,000 trades outside Deep Backtesting (strong, docs);
  - Deep Backtesting: about 2 M bars per run on Premium and higher (moderate, help-centre summaries);
  - forward-test alerts: ≤ 15 per 3 minutes.

  So per-chart verdicts are power-limited (MDE 5.5-9.5 pp), and pooled MV runs are where 2-5 pp effects can be measured.
- **Assumptions behind the formulas:**
  - Local stationarity within windows. This is violated at rolls, regime breaks and 2020-style crises; the drift monitor (§3.17) is the check.
  - Conditional independence of non-overlapping blocks. This is approximately true at block width ≥ 2H with G ≥ 20; the NW lag plateau at about 1.5H (§3.20) supports it.
  - A driftless martingale as the null for direction. Supported: VR z* ≈ 0 for index futures [R5]; races within 0.4-1.2 pp of b/(a + b) [study:quant_pot]; no drift method beats the random walk [E1-wip].
  - Continuous-path reflection for touches (ratio 1.99-2.02 [study:quant_pot]).
  - **No** normality assumption anywhere a coverage or probability label is printed (§3.5).
- **Platform limits that shape the estimators** [docs: limitations.md, type_system.md]:
  - 500 ms per loop per bar;
  - a total execution-time limit (documented in the mirror; its dependence on the plan is not stated there and is unverified);
  - collections ≤ 100,000 elements;
  - a historical buffer of 5,000 bars for most series (10,000 for OHLC and time);
  - float precision 1e-16, with comparisons rounded to 9 decimals;
  - compilation ≤ 2 minutes.

### 5.2 Model-card template (mandatory for every APEX model, spec §10)

Every scoring, probability or forecast component ships with a completed card in MATHEMATICAL_SPECIFICATION.md. If a field cannot be filled, the component may not carry a probability label and defaults to "score".

| Field | Content required |
|---|---|
| ID / module / owner role | e.g. M4-PoT / M4 DOL / R2 + R8 |
| Question | The plain-language question answered |
| Output type | heuristic score / relative rank / model confidence / calibrated frequency (spec §15). Only the last may print "%" as a probability |
| Target (event) | Exact definition: the level price; strict trade-through vs touch (the two differ by +0.05 to +0.82 pp of hit rate [study:x1_tv_validation]); side; the tie rule for a same-bar double touch |
| Horizon | H bars of the chart TF and its clock-time equivalent, plus the resolution rule (first touch, or t + H) |
| Unit of analysis and sampling | What spawns a record (every candidate level once per H bars; every signal; every bar; a paired grid every H + 1 bars) and the de-duplication rule |
| Knowable-at bar | When the prediction is frozen (the confirmed close of bar t) and when the outcome is known |
| Live vs confirmed | What the realtime bar shows, how it is labelled ("live"), and confirmation that it never enters the ledger or confirmed alerts |
| Inputs and normalisation | Feature list with the M1 transform for each, all frozen at open |
| Missing-data behaviour | Which M0 flags set the module's weight to 0; warm-up length; the `na` path |
| Baseline(s) | Distance-matched random level; mirror; nearest pool; zero-drift random walk; simple trend rule (spec §20 "simple trend baseline") |
| Model and learning rule | Formula; prequential update; prior and shrinkage strength m; gate rule; forgetting (default none) |
| Metrics | Primary proper score (LL or Brier; pinball or CRPS for bands; net R̄ for trade rules); calibration slope and CITL; hit/expected; ATR delivered |
| Dependence handling | Block width W; minimum blocks G ≥ 20; deff reporting; NW lag (MV); cross-symbol n_eff or week clusters |
| Inference | Confidence sequence at the allocated α (budget line); three-way verdict with materiality δ; the MDE printed with INCONCLUSIVE |
| Multiple-testing family | The pre-registered family this test belongs to (Holm set) and its position in the α budget |
| Sample | Symbols, timeframes, dates, n records, n_eff, events and non-events (≥ 100 each for slopes), walk-forward folds, holdout split, forward-only n |
| Pass / fail | The pre-registered criterion (§8), including the cost assumption |
| Status | NOT RUN / RUNNING / PASS / FAIL / INCONCLUSIVE, with the date and the report that holds it |
| Failure modes | Known ones: roll gaps, DST, missing volume, thin sessions, jump days |
| Display wording | The exact label and tooltip, including the base rate and n |
| Version | Change log of definition changes. A definition change resets the evidence |

**Compact stub for code comments** (one per module, mirrored in MATHEMATICAL_SPECIFICATION.md):
```
// MODEL M4-PoT | out: calibrated-frequency (gated) else "model PoT (uncalibrated)"
// target: strict trade-through of level within H=30 bars | knowable: close[t] -> resolves first touch or t+H
// baseline: distance-matched surface (tod rows, blended unit) | metric: LL, slope, CITL | dep: open-keyed blocks W>=2H, G>=20
// infer: CS alpha=0.025 (budget line 1), delta=2pp, print MDE | sample: shadow ledger, n/n_eff shown | status: NOT RUN
```

**Example cards (abridged).**
- **M4-PoT.**
  - Target: the level is traded through (strict) within H = 30 bars.
  - Output: calibrated frequency, only after gated OPS passes; otherwise "model PoT (uncalibrated)".
  - Baseline: the distance-matched surface. Metric: LL, slope and CITL on the candidate ledger.
  - Pass: slope in [0.9, 1.1], |CITL| ≤ 2 pp, ≥ 100 events and non-events after deff.
- **M4-Draw Score.**
  - Output: relative rank. Grading target: the selected target's touch within H vs p₀, plus ATR delivered.
  - Baselines: nearest, random candidate, runner-up, mirror.
  - Pass to claim "beats nearest": mirror-paired CS lower bound > 0 at α = 0.025.
- **M7-Forecast path.**
  - Output: a scenario plus an empirical band.
  - Targets: sign(r_H) (Brier vs 0.5 and vs the drift-free baseline); the terminal error in ATR (pinball loss at the 10/50/90% quantiles); band coverage (Kupiec).
  - Baselines: zero drift (random walk); EMA extension.
  - Pass to show the band as an "x% band": coverage within ±2 pp OOS, worst tercile ≤ 5 pp, W ≥ max(1,000, 25·H) resolved origins. Otherwise label it "band (calibrating)".
- **M5/M3-Signal states.**
  - Output: a categorical signal.
  - Target: net R̄ of a fixed bracket (target, stop, time-out H) after costs, and the hit rate vs the gambler's-ruin base rate 1/(1 + RR).
  - Baselines: always-long with drift adjustment; random entry; a simple trend rule.
  - Pass: drift-adjusted net R̄ lower bound > 0; Holm across states; DSR ≥ 0.95 with an honest N.
- **M2-Regime state.**
  - Output: a categorical label for display and stratification (not a probability).
  - Target for grading: next-window volatility tercile (persistence) and stratified calibration gaps.
  - Baseline: the unconditional tercile (1/3).
  - Pass: next-window state agreement above the 1/3 baseline with a block CI, and a hysteresis flip rate ≤ 1 per 20 bars.

---

## 6. Limitations and failure modes (asset classes, sessions, DST)

- **Futures (continuous contracts):**
  - Roll gaps appear unless back-adjustment is enabled, and it is off by default on TradingView [study:calib_ml].
  - Roll gaps corrupt surfaces (GC 1-hour CITL −4.25 pp, deff 7.7), κ (0.86 vs 1.39-1.54) and kurtosis. E1 found 747 jumps over 1.5% in the GC 1-hour file and excluded it [E1-wip; E1 report §2]. Of these, 289 are jump-and-back on the rerun's counting rule (290 in the pre-registration; academic_sr counted 692 / 281 with another rule).
  - **The local CME files have further defects** (E1's R10 audit, confirmed here by R10 for GC, YM and RTY):
    - interleaved prints in GC 1-minute on 2026-01-20..23, and a thin, sparse GC tail from 2026-03-30;
    - off-contract prints in YM and RTY 1-minute on 2026-03-15..18;
    - unadjusted index roll steps at 2026-03-15 22:00 UTC: +0.40 to +0.67% on 1-hour bars (E1), and +0.52 to +0.71% on the 1-minute Sunday-open bar including the weekend move (R10: ES +71, YM +59, RTY +52 bp).

    The raw GC 1-minute ACF, VR and Hill values in §3.5-§3.8 are artefacts of the first defect. Repair or exclude these before Phase 6.
  - Detect them with the M0 κ cue and the >4-ATR jump count, and exclude windows containing gaps from learning (CAL-10). Off-contract prints near a roll are smaller (about one calendar spread, 0.4-1.3%), so the cue needs a jump-and-back test at that scale too.
  - The daily maintenance halt (17:00-18:00 New York: 22:00-23:00 UTC in US winter, 21:00-22:00 UTC in US summer) inserts gap returns. Compute intra-session returns, or include the gap² term in variance.
- **FX:**
  - No centralised volume: tick volume is not traded volume.
  - Weekend gaps.
  - Liquidity follows the London/NY clock.
  - The DST mismatch between London and New York for about 3-4 weeks a year shifts session cells.
  - Vendor files differ: the study's EURUSD "era" difference in the sweep-reject share (−13.2 pp, z −5.8) is partly attributed to different feeds [study:x1_behavioral].
- **Equities and ETFs:**
  - Overnight gaps dominate the variance of daily bars.
  - RTH and extended hours must be distinguished, because session settings change the series.
  - Splits and dividends need adjusted data.
  - Low-priced stocks have a higher intraday zero-return share and more tick discreteness, so MAD can be 0 (floors, §3.2).
- **Crypto spot and perpetuals:**
  - Trading is 24/7, so there is no session open. Seasonality peaks around 16 UTC and bottoms near 5 UTC, with spikes at the 00/08/16 UTC funding times [study:quant_pot, Hansen-Kim-Kimbrough 2024, verified by study].
  - Exchange-specific feeds differ.
  - Jumps arrive from calm states: vol-standardised excess kurtosis rises to 204 on BTC 1-hour, and |z| > 6 occurs on 0.29% of hours [R5].
  - There is significant 1-hour mean reversion (VR(4) 0.920, z* −4.09, 2017-2025) [R5].
  - Gaussian bands under-cover at 90-99% from H = 30; at 80% they are within sampling error of nominal [R5; CIs by R10].
  - Moments are unstable by year (excess kurtosis 7.5-115) [R5].
  - Sub-micro-priced tokens hit Pine's 9-decimal comparison rounding, and possibly the `ta.stdev` ε-snapping (unverified, §3.1), so work in log returns.
- **DST and time keys:**
  - Key time-of-day statistics to the exchange time zone, not UTC. TIME-3 measured a Brier gain of +3.9% NY-keyed vs +3.5% UTC-keyed [study:quant_pot].
  - Use 3-hour blocks to absorb residual DST effects.
- **Thin sessions and off-contract prints:** jump-and-back prints on tiny volume (YM 2026-03-18, 2-29 contracts, ±66 bp) [R5]. R10 traced these to expiring-contract prints after the 2026-03-15 roll (§3.2), so they are data defects; thin overnight sessions make such prints more frequent. Use robust scale, and treat them as data events, not signals.
- **Event jumps:** a single cross-asset event (2026-03-23 11:05 UTC) dominates three-month moments [R5]. Stress tests must include such days (spec §21).
- **Small samples and long horizons:**
  - The block count G = (calcBars − warm-up)/(2H) is 78 at H = 30 and 5 at H = 450 [study:calib_ml], so verdicts must say "H too long for the window".
  - Per-chart MDE is 5.5-9.5 pp, against effects of 2-5 pp [study:skeptic]. INCONCLUSIVE is the usual honest answer on one chart.
- **Learning-window path dependence:** results differ between loads because the start depends on `last_bar_index` [study:calib_ml §1.33]. `math.random` sequences depend on the first bar too [study:x1_tv_validation G18].
- **Live values:** the intrabar PoT swings a median 10.9 pp per 1-hour bar [study:x1_behavioral]. Any statistic computed on live values is invalid.
- **What statistics cannot do:** detect look-ahead or code bugs. An order-block detector bug passed every statistical gate and was caught by eye [study:skeptic citing Mahadzva]. Only construction review and the repaint audit can catch these.

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Module | Decision |
|---|---|---|---|
| 1 | Every probability label requires a model card (§5.2), a proper-score grade, a calibration slope and CITL on the candidate (shadow) ledger, and a gate. Otherwise call it a score | M8 CAL, M4 DOL, M6 FQ | INCLUDE-CORE |
| 2 | Zero drift by default in every probability, race and forecast path. Any drift must pass a prequential gate (James-Stein shrinkage at most). Never extrapolate regression drift as the path | M4, M7 | INCLUDE-CORE |
| 3 | Volatility normalisation layer: ATR14 (display); ticks (costs); the blended unit √(ATR14·ATR100) or the forward-variance clock (probabilities, intraday); exchange-time keys | M1 NORM | INCLUDE-CORE |
| 4 | Distance-matched base rate shown next to every rate; mirror-paired, anytime-valid three-way verdicts with an α budget (0.025 + 0.025), a G ≥ 20 guard and a printed MDE | M8 CAL | INCLUDE-CORE |
| 5 | Overlap-aware inference everywhere: open-keyed centred blocks (W ≥ 2H, prefer 4H), deff, n_eff; Wilson for fixed-time rates | M8 CAL, MV | INCLUDE-CORE |
| 6 | Beta-Binomial / Poisson-Gamma shrinkage and partial pooling for every cell rate (m = 30 for surfaces; α = 60 for lifts, λ₀-general form); no cliff gates | M4, M8, M2 | INCLUDE-CORE |
| 7 | Gated online Platt scaling (2-parameter ONS) as the only default learner. Unregularised SGD and naive-Bayes multipliers are excluded | M8 CAL | INCLUDE-CORE |
| 8 | Empirical-quantile forecast bands in volatility units, from ≥ max(1,000, 25·H) resolved origins (R10 correction). Gaussian bands are never labelled with a coverage percentage | M7 FCST, M6 | INCLUDE-CORE |
| 9 | Robust statistics: MAD-based scale with floors (never `ta.dev`); exact percentile ranks; bounded transforms; Pébay updates for any higher moment | M1 NORM | INCLUDE-CORE |
| 10 | Volatility state with hysteresis for display and stratification; no trend-label keys in probability surfaces; time-of-day rows | M2 REGIME | INCLUDE-CORE |
| 11 | Consolidate trend descriptors into one factor (the OLS slope/ROC identity); never display regression t or R² | M3 BIAS, M7 | INCLUDE-CORE |
| 12 | Cost input and tradeability gate; all R readouts labelled gross or net; break-even cost in reports; ledger-faithful fill contract (strict trade-through, entry at close) in any strategy twin | M9 RISK, MV | INCLUDE-CORE |
| 13 | Offline validation harness: walk-forward with purge and embargo and a holdout; DM with NW (L ≥ H − 1) and HLN for forecast comparisons; week-clustered SEs when pooling; stationary/day-block bootstrap CIs; Holm (confirmatory) and BH (exploratory); DSR with an honest N; PBO for every tuned default; forward-only results | MV | INCLUDE-CORE |
| 14 | Data-quality module: roll-gap and jump count, κ cue, zero-return share, missing-volume flag → weights set to 0 | M0 DATA | INCLUDE-CORE |
| 15 | Scores and calibration use bar-close values only. Live values are labelled and anchored to the bar-close value | M8, M4, display | INCLUDE-CORE |
| 16 | Drift row (recent vs earlier edge with intervals), with a Monte-Carlo-calibrated "changed" threshold (≈ 3.5-4.0, not 2) and no automatic switching | M8 CAL (debug) | INCLUDE-OPTIONAL |
| 17 | Intermarket correlation with a stability gate (Spearman, Fisher-z dispersion judged against a time-shuffled null, sign-flip share), display-only until S8 passes | M10 INTER | INCLUDE-OPTIONAL |
| 18 | Huber robust-slope toggle; SA quantile tracker for long windows; τ₄ / tail diagnostics in the debug dashboard | M7, M1, debug | INCLUDE-OPTIONAL |
| 19 | Offset probit pillar lifts and stratified interaction readouts (measure-only); discounted (forgetting) surfaces compared prequentially | M8 CAL | RESEARCH-ONLY |
| 20 | Variance ratio, ACF, Theil-Sen, P², moments as features; online Poisson bootstrap | MV | RESEARCH-ONLY |
| 21 | Rolling Hurst/VR/ADX/CHOP regime switches; regression t-stat or R² as significance; z → Φ(z) probability labels; Gaussian "x% bands"; era-aware priors; Monte Carlo path fans on chart; PSR/DSR in the UI; Strategy Tester Sharpe as a DSR input | — | EXCLUDE |

---

## 8. Open questions and Phase 6 experiments (pre-registered)

**General protocol for all experiments:**
- Data: 6 CME futures (ES, NQ, RTY, YM, CL, GC; 1-minute source aggregated to 5-minute, 15-minute and 1-hour), the NQ 1-minute 2022-2025 file, BTC 1-hour, EURUSD 1-hour and the S&P 500 daily where relevant. GC 1-hour is excluded unless repaired (contract interleaving). GC 1-minute and its aggregates must be repaired first (interleaved prints 2026-01-20..23; thin tail from 2026-03-30), as must the YM/RTY off-contract prints of 2026-03-15..18; index roll steps are unadjusted (E1's R10 audit; repair code `e1_r10_clean.py`).
- Walk-forward by month with an H-bar purge, and a chronological holdout (the second half) on which verdicts are read.
- Block variance (W = 2H-4H, G ≥ 20), or NW with L ≥ H − 1 for DM tests. Day-block bootstrap CIs (2,000 resamples). Week-clustered SEs when pooling symbols.
- Holm across this list for confirmatory claims. Costs as in §3.28.
- Report NOT RUN where the data are missing.

| ID | Hypothesis | Outcome | Sample | Horizon | Baseline | Metric | Test | Pass criterion |
|---|---|---|---|---|---|---|---|---|
| S1 | The drift-free empirical PoT (time-of-day rows, blended unit, gated OPS) is calibrated | strict trade-through | shadow ledger, 6 CME + EURUSD + BTC, 5-min and 1-hour | H = 30 (5-min), 12 (1-hour) | distance-matched surface | calibration slope, CITL, LL | block-variance CIs | slope in [0.9, 1.1], \|CITL\| ≤ 2 pp, ≥ 100 events and non-events after deff, on ≥ 6 of 8 sets |
| S2 | Shrunk regression drift does not improve direction or point accuracy | sign(r_H); terminal error (ATR) | 6 CME × 5-min/1-hour + BTC 1-hour, walk-forward | H = 20, 60, 120 | zero drift (random walk) | ΔLL; MAE ratio | one-sided DM (NW lag H, HLN), Holm | include drift only if Holm p < 0.05 on ≥ 5 of 7 sets |
| S3 | Empirical-quantile bands in vol units cover nominal 80/90/99% | r_H inside the band | 6 CME × 5-min/1-hour (repaired) + BTC 1-hour; band from the last W ≥ max(1,000, 25·H) resolved origins | H = 20, 60, 120 (and 1) | Gaussian ±zσ√H with the same causal σ | coverage, worst-tercile deviation | Kupiec LR on a non-overlapping grid + block-bootstrap CI | within ±2 pp (80/90%) and ±1 pp (99%), Kupiec p > 0.05 on ≥ 5 of 7 series, worst tercile ≤ 5 pp |
| S4 | The mirror-paired anytime verdict is correctly sized | any false BEATS | placebo pickers, 6 CME × 2 TF × 3 clock windows × 8 seeds | full history, peeking each block | current `zEdge ≥ 2` rule | false-verdict share | Wilson CI | ≤ 2.5% overall, ≤ 5% worst cell |
| S5 | The mirror verdict has power | detection | informed picker (+5 pp side excess), n ≈ 2,000 records | H = 30 / 12 | one-sample CS | power | Wilson CI | power ≥ 50% |
| S6 | Gated OPS protects broken bases at negligible cost | LL per probe | 13 clean sets + roll-gap charts (back-adjustment off/on) | H = 30 / 12 | uncalibrated surface | ΔLL | day-block bootstrap | ≥ −0.3% clean, ≥ +2% roll-gap |
| S7 | Robust-z thresholds have a more stable exceedance rate across vol terciles than SD-z | \|z\| > 3 share | 6 CME (5-min, 1-hour) + BTC 1-hour | per bar | SD-z | max/min tercile ratio | day-block bootstrap | robust ratio lower, CI excludes 0 |
| S8 | A stability-gated intermarket feature improves direction OOS | sign(r_H) | 6 CME + DXY/yields where available | H = 12 (1-hour) | geometry (zero drift) | ΔLL | DM (NW lag H − 1) + block bootstrap | CI > 0 and stable sign in both halves (expected to fail) |
| S9 | Pre-registered interaction: proximity × HTF alignment | touch excess | shadow ledger, 6 CME + BTC | H = 30 / 12 | distance baseline within cells | difference of shrunk excesses | block z, Holm | Holm p < 0.05, same sign in both halves (expected to fail) |
| S10 | Tuned APEX defaults are not overfit | OOS rank of the selected default | parameter grid, 6 CME + BTC | per fold (purged) | median configuration | PBO | CSCV (S = 16) + block bootstrap | PBO ≤ 0.2, 90% upper bound ≤ 0.35 |
| S11 | Signal states pay after costs | net R̄ (drift-adjusted) | walk-forward OOS, 6 CME + BTC perp, 5-min and 1-hour | bracket, time-out H = 60 | random entry; always-long; simple trend rule | net R̄, c*, DSR | CS on net R̄; Holm; DSR with honest N | lower bound > 0 in ≥ 4 of 7 sets; DSR ≥ 0.95 |
| S12 | Repaint and leakage audit | record diffs | 6 CME + BTC × 3 TF | n/a | historical load | count of differing records | exact comparison (bar replay / PineTS prefix); leaky-oracle canary | zero diffs; canary caught by review |
| S13 | Pine ports equal the Python references | numeric equality | 10 symbols × 3 TF incl. a sub-micro-priced token and a near-constant series | every bar | float64 two-pass / numpy | max relative error | deterministic tolerance | ≤ 1e-9; no negative variance; EWMA lag ±1 bar; Pébay moments ≤ 1e-9 |
| S14 | BTC 1-hour mean reversion (VR(4) 0.92) is already absorbed by the empirical surface | touch | BTC 1-hour 2017-2025 | H = 30 | surface without a reversion term | ΔLL | DM + block bootstrap | reversion term adds < 0.5% LL (keep it out) |
| S15 | A Monte-Carlo-calibrated drift threshold keeps false "changed" ≤ 5% | any "changed" flag | placebo ledgers, 6 CME × 2 TF × 8 seeds + synthetic shift injections | full history, read every booking | uncalibrated \|z\| ≥ 2 rule | false-alarm share; detection delay; power at 5 pp | Monte Carlo proportion, Wilson CI | upper bound ≤ 5%; report power as the MDE |
| S16 | NW, block variance and the stationary bootstrap give correctly sized CIs for overlapping outcomes | CI coverage of the true touch rate | 2,000 synthetic GARCH + seasonality paths; real ES/NQ/CL/GC agreement | H = 12, 30, 60 | iid SE (≈ 67-83% expected at deff 4-2) | coverage; SE ratio between methods | binomial CI | 93-97% coverage for all three; real-data SE ratios within [0.8, 1.25] |

**Open questions.**
1. What do `ta.percentile_*`, `array.sort` and the NW loop cost per bar on TradingView at L = 250-4,000? Measure with the Profiler. This decides whether exact MAD, percentiles and 1,000-origin error quantiles fit the time budget at 20k bars.
2. Which wins per chart, the forward-variance clock or the blended unit? This needs TIME-4's per-chart scorecard inside APEX.
3. Is the GC 1-minute January autocorrelation a data artefact or market behaviour? **Answered by R10:** a data artefact. It sits in the interleaved prints of 2026-01-20..23 flagged by E1's R10 audit (January lag-1 ACF −0.33; those four days −0.48; the rest of January +0.005). With those days and the thin tail removed, the file's lag-1 ACF is −0.001 and VR(4) 0.974 (`out_gc_check.txt`). Use the repaired file in Phase 6.
4. What is the honest trial count N for the DSR of APEX defaults?
   - It must include the study's, the empirical tracks' and the architecture's design iterations. E1 alone ran 99 economic trials.
   - Propose N_eff from clustering the configuration grid's return correlations.
5. How should the drift-monitor threshold be calibrated under overlap? The R5 simulation used independent records. Repeat it on real placebo ledgers with block variances (S15).
6. Should the confidence-sequence ρ be 5 (tightest near 190 trials) or 10 (near 370 trials) for APEX's typical ledger sizes [study:calib_ml]? Decide from the expected records per 5,000 bars at default settings.
7. E1's results are cited as [E1-wip]. **R10 update:** the E1 report is now complete and red-teamed, and R10 re-checked §3.4, §3.5, §3.10 and §3.23 against it (band ranges and the band-window rule corrected; the economic-check DSR confirmed). Still open: E1's band-window rule W ≥ 25·H and its U3 recommendation rest on post-hoc analysis of a seen holdout and must be confirmed in Phase 6 and by the live coverage self-check.

---

## 9. Sources

**Opened in this session (resume pass) or in the interrupted draft session, and re-checked**
- Pine v6 reference mirror (`docsrc/jabez4jc_pinescriptv6/`):
  - `reference/ta.md`: `ta.stdev` (biased default, ε-snapping Pine equivalent), `ta.variance`, `ta.dev` (mean absolute deviation from the SMA, re-opened), `ta.median`, `ta.linreg` (formula re-opened), `ta.correlation`, `ta.percentrank` (`na` behaviour re-opened), `ta.percentile_linear_interpolation`, `ta.percentile_nearest_rank`.
  - `reference/array.md`: `array.median`, `percentrank`, `percentile_*`, `stdev`, `covariance`, `standardize`.
  - `reference/matrix.md`: `matrix.inv` (LU), `matrix.pinv` (SVD).
  - `reference/math.md`: `math.random` (seeded repeatability, re-opened), `math.sum`.
  - `reference/time.md`: `time(..., bars_back, timeframe_bars_back)`, with −1 … −500 giving expected future timestamps (re-opened).
  - `language/type_system.md`: float precision 1e-16; comparisons round to nine fractional digits (re-opened).
  - `language/execution_model.md`: rollback, `varip`.
  - `writing_scripts/limitations.md`: 500 ms per loop (re-opened); collections ≤ 100,000; history buffer 5,000/10,000; 2-minute compile limit; request caps.
- Study reports (combined A + B), read in full or in the relevant sections; every number used was re-located in the text this session:
  - `quant_pot.final.md`, `calib_ml.final.md`, `quant_regime.final.md`, `academic_sr.final.md`, `skeptic.final.md`, `smt_inter.final.md`;
  - `x1_tv_validation.md` (final): §0, §1.11-1.13, §2.1-2.7, §3;
  - `x1_behavioral.md` (final): §0, §2.2 T1-T5, §3, X1B-5.
  - Sibling references to `ict_time`, `bias_dol`, `trade_mgmt` and `x1_implied_vol` are as cited by those reports.
- APEX experiment outputs: `apex/research/experiments/E1_forecast_paths.md` (pre-registration), `E4_regime_calibration.md` (pre-registration), and `apex/validation/python/experiments/E1_forecast_paths/out/summary.md` and `tables.md` ([E1-wip]).
  - R10 (2026-11-29): both reports now hold results and an R10 verification (E1 §2-§12; E4 §5-§6 and "Red-team verification (R10)"). R10 re-read E1 §2-§10 and E4 §6 for this review.
- Engine code (`brief/baseline_v2.pine`): `f_erfc` 411, `f_pot` 434, `f_race` 447, `f_raceH` 466, `f_logit` 484, `f_sigm` 488, `f_wilson` 492-503, `potSig` 916, `potMu` 917, `cluSt` 1077 and 1463-1469, `f_calMult` 1376, the EDGE z-test 2383-2391.
- Legacy code: `apex/legacy/DOL_Engine_early.pine` (line 1022, the `ta.percentrank` volatility filter); `apex/legacy/liquidity-flow-pro.pine` (the "model confidence, NOT a probability" label, line 1081).
- R5 computations, with scripts and outputs in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r5_stats_tools/`:
  - from the draft session: `dist_stats.py`, `dep_stats.py`, `regr_check.py`, `verify_formulas.py`, `quantile_check.py`, `outliers.py`;
  - from this pass: `btc_jump_check.py`, `r5_extra.py`, `gauss_cover.py`, `nw_lag_check.py`.
  - Every draft number was re-checked against its `out_*.txt` file.
- Web search (draft session, secondary summary only): a query on the deflated Sharpe ratio returned an encyclopedia entry, a quantstrat `deflated.Sharpe.R` listing and several documentation pages. Only the search summary was read; the pages themselves were blocked.

**Verified by the study reports (cited through them)**
- Methods:
  - Howard, Ramdas, McAuliffe & Sekhon 2021 (confidence sequences); Johari, Pekelis & Walsh 2017 (peeking).
  - Gupta & Ramdas 2023 (online Platt scaling).
  - Van Calster et al. 2016 (calibration hierarchy); Collins, Ogundimu & Altman 2016 (≥ 100 events); Roelofs et al. 2020 and Kumar et al. 2019 (ECE bias).
  - Efron 2011 (Tweedie).
  - Diebold & Mariano 1995; Cameron, Gelbach & Miller 2008 and 2011 (via x1_tv_validation).
  - Ge & Liu 2026 (dependent-data CS, abstract).
- Market evidence:
  - Perelló, Gutiérrez-Roig & Masoliver 2011; Broadie, Glasserman & Kou 1997; Chang & Peres 1997.
  - Hansen, Kim & Kimbrough 2024; Engle & Sokalska 2012; Gao, Han, Li & Zhou 2018.
  - Kurth, Eisler, Rej & Bouchaud 2026; Safari & Schmidhuber 2025; Le 2026; Portnaya 2026.
  - Osler 2003/2005 (graded strong for FX by study A; study B could not re-fetch Osler's papers, and the Osler 2000 numbers are as A read them); Garzarelli et al. 2014; Chung & Bellotti 2021.
- Overfitting, multiple testing and validation:
  - Mesfin 2026; Tangirala (SSRN 7483658); Darmanin 2026; Benhamou et al. 2026.
  - Coqueret 2023; Chen & Zimmermann 2022; Harvey & Liu 2020; Gençay 2026; Zhang 2026.
- Platform: the TradingView help centre on back-adjustment (via search summary).
- Behavioural literature numbers from x1_behavioral, including McLean & Pontiff, are marked there as from search summaries. They are **not re-verified**.

**Standard references cited from knowledge: unverified in this session (primary texts not opened)**
- Running moments, quantiles and robust statistics:
  - Welford 1962 (running variance); West 1979 (weighted incremental variance); Pébay 2008 (online higher moments; formula checked numerically).
  - Jain & Chlamtac 1985 (P² quantiles); Robbins & Monro 1951 (stochastic approximation).
  - Hampel 1974 and Rousseeuw & Croux 1993 (robust scale, Qn/Sn).
  - Hosking 1990 (L-moments); Moors 1988 (octile kurtosis); Hill 1975 (tail index).
- Return distributions and dependence:
  - Cont 2001 (stylised facts); Gopikrishnan et al. 1999 (cubic law).
  - Lo & MacKinlay 1988 (variance ratio; also cited by the study).
  - Fisher 1921 (z-transform); Epps 1979 (asynchronous correlation).
- Regression: Granger & Newbold 1974 and Phillips 1986 (spurious regression); Huber 1964; Theil 1950; Sen 1968; Siegel 1982.
- Intervals, variance and resampling:
  - Wilson 1927; Brown, Cai & DasGupta 2001; Kish 1965 (design effect).
  - Newey & West 1987; Hansen & Hodrick 1980 (overlapping-horizon HAC; cited by the study).
  - Harvey, Leybourne & Newbold 1997 (DM correction); Clark & West 2007 (nested models).
  - Efron 1979; Künsch 1989; Politis & Romano 1994; Oza & Russell 2001 (online bootstrap).
- Multiple testing: Holm 1979; Benjamini & Hochberg 1995; Benjamini & Yekutieli 2001.
- Sharpe ratio and overfitting:
  - Bailey & López de Prado 2012 (PSR) and 2014 (DSR, J. Portfolio Management 40(5)).
  - Bailey, Borwein, López de Prado & Zhu 2014/2017 (PBO, MinBTL).
  - Mertens 2002 and Lo 2002 (Sharpe-ratio standard errors).
  - López de Prado 2018 (purging, embargo, uniqueness; also cited by the study).
- Evaluation and change detection:
  - Dawid 1984 (prequential; cited by the study).
  - Gneiting & Raftery 2007 and Murphy 1973 (proper scores; cited by the study).
  - Kupiec 1995 (coverage test); Page 1954 (CUSUM).
- Learning methods: Duchi, Hazan & Singer 2011 (AdaGrad); Graepel et al. 2010 (adPredictor; method verified by the study, figures not).

**Access note.**
- In this environment, publisher, author and encyclopedia hosts are not on the network allowlist, and the Firecrawl allowance was exhausted in earlier sessions.
- No web searches were run in this pass.
- Formulas from those sources were therefore checked numerically (`verify_formulas.py`, `r5_extra.py`) instead of against the primary texts.

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and quality assurance. R10 did not write this document. Review date: 2026-11-29.

**Verdict: PASS WITH FIXES.**
- The structure is complete, and the mathematics is sound.
- No fabricated source or number was found. One draft number could not be reproduced and was corrected (GC January ACF).
- About two dozen corrections were applied in place. Most concern statistical significance, data defects in the local CME files, and E1 results that have since been finalised and red-teamed.
- None of the corrections reverses a recommendation. Two tighten one: the band window becomes W ≥ max(1,000, 25·H), and the correlation gate must be judged against a time-shuffled null.

### R10.1 What was checked, and how

1. **Completeness.**
   - A script checked every feature in §3: all 29 carry the 13 field labels used here (the 12 required fields plus "Existing evidence").
   - Every validation experiment states the eight design elements. §3.10 writes "Pass criterion" and §3.28 writes "Baselines"; both are present.
   - Spec §10 coverage: linear and rolling regression (§3.10), robust regression (§3.11), SD (§3.1), MAD (§3.2), z-scores (§3.3), percentile ranks (§3.4), autocorrelation (§3.7), return distributions, fat tails, skewness and kurtosis (§3.5), correlation (§3.9), volatility normalisation (§3.6), Bayesian updating (§3.13), conditional probability (§3.12), logistic models (§3.14), feature interactions (§3.15), regime-conditioned statistics (§3.16), bootstrap and Monte Carlo (§3.21), confidence intervals (§3.19), calibration curves (§3.18), significance (§3.22). The "target, sample, horizon, validation method" rule is the model card (§5.2).
   - Spec §20.2 coverage: look-ahead, leakage and survivorship (§3.27); multiple testing (§3.22); overfitting and PBO (§3.24); walk-forward (§3.25); bootstrap and Monte Carlo (§3.21); calibration (§3.18); DSR (§3.23); costs (§3.28).
   - Nothing required is missing.
2. **Fact-check.**
   - [R5] numbers: every one was traced to its raw `out_*.txt` file. R5's resume-pass scripts were also read: `gauss_cover.py` is causal (σ at origin t uses returns up to close t only), and the drift-monitor simulation matches the X1B-5 specification (n_R = 150, both windows ≥ 60, |z| ≥ 2).
   - Study numbers re-located in the reports: quant_regime, skeptic, calib_ml, quant_pot, x1_tv_validation, x1_behavioral, academic_sr and smt_inter. Their study grades were checked as well.
   - E1: every [E1-wip] number was checked against `out/summary.md` and the now-final E1 report.
   - Engine line numbers were checked in the frozen `baseline_v2.pine`: `f_logit` 484-486, `f_wilson` 492-503, `potLen` 184 and 916, `f_calMult` 1376, `cluSt` 1077 and 1463-1469, verdict 2390. The legacy lines were checked too: `DOL_Engine_early.pine` 1022 and `liquidity-flow-pro.pine` 1081.
3. **Pine feasibility.** Each claim was checked in the `jabez4jc_pinescriptv6` mirror, and the `ta.stdev` listing also in `mmmy_pine-script-doc-v6`:
   - `ta.dev` is the mean absolute deviation from the SMA;
   - `na` handling of `ta.percentrank`, the two percentile functions, `ta.median`, `ta.correlation`, `ta.linreg` and `ta.stdev`;
   - the `ta.linreg` formula;
   - comparisons round to nine fractional digits;
   - `math.random` seeds give repeatable sequences;
   - `time(…, bars_back = −1 … −500)` returns expected future times;
   - 500 ms per loop, 100,000 collection elements, a 5,000 / 10,000-bar history buffer, 40 / 64 unique `request.*()` calls, a two-minute compile limit;
   - `array.percentrank`, `array.standardize`, `matrix.inv` and `matrix.pinv` exist.

   All hold, except the two caveats added in §3.1 and §5.1.
4. **Mathematics.**
   - Re-derived or numerically verified: Welford; the Pébay update (term order and normalisation); the Beta-Binomial posterior variance; the Poisson-Gamma conjugacy (the author's correction of the study's parameterisation is right); forgetting n_equiv; Wilson; the normal-mixture boundary; Lo-MacKinlay m and θ̂; the OLS weight identity and the O(1) rolling update; positive-part shrinkage; PSR, SR₀, DSR and MinBTL; the HLN factor; NW and Hansen-Hodrick weights; the cluster variance; the two-window z; the interaction sample size; the expected-reach optimum; Kupiec LR; Spiegelhalter z; Wald's identity; the purge condition.
   - Units: every threshold is unit-free (ATR, σ, percentile, ticks, or a probability scale), so the formulas are instrument-agnostic.
   - Edge cases: MAD = 0 floors, warm-up `na` paths and weight-0 rules are specified. Remaining gaps are listed under R10.3.
   - Real-time knowability: every feature has a "Knowable at" field, and learning happens only at resolution bars. No look-ahead was found.
   - Statistical validity: no normality assumption sits behind any printed coverage or probability label. DSR and PBO wording was softened so that neither reads as a probability of skill.
5. **Independent recomputations** (R10 scripts in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_stats11_tools/`):

   | Item | Document | R10 result |
   |---|---|---|
   | DSR worked example (SR 0.10, T 500, γ₃ −0.5, γ₄ 5) | PSR 0.985; DSR 0.739 (N 10), 0.499 (N 45), 0.737 (half V) | identical (0.500 with V = 0.002 unrounded) |
   | Wilson vs Wald exact coverage | n 20, p 0.97: 0.979 vs 0.456 | identical; n 50: 0.937 vs 0.781 |
   | corr(OLS slope, ROC) | √(5n(n+1)/(6(n²+1))) | weights match 6j(n−j)/(n(n²−1)) to 1e-17; corr 0.9527 / 0.9342 / 0.9218 / 0.9174 |
   | Forgetting, h = 500 | n_equiv ≈ 1,443 | 1,443 (total weight 722) |
   | E[max z], P(max ≥ 2) | 1.53 (20%), 2.21 (64%), 2.51 (90%) | 1.539 (0.206), 2.208 (0.645), 2.507 (0.900) |
   | Expected-reach optimum | d ≈ 0.75σ√H, P ≈ 0.45 | 0.752, 0.452 |
   | CS boundary, ρ = 10 | 3.66 / 3.18 / 3.06 / 3.04 / 3.10 | reproduced **at α = 0.05 two-sided** (4.02 / 3.48 / 3.32 / 3.28 / 3.33 at α = 0.025); optimum V = 82 |
   | Gaussian coverage table | point values | identical; batch-means SEs added (R10.2, item 2) |
   | GC 1-minute January lag-1 ACF | −0.247 (n 11,479) | **−0.329** (n 11,479) with R5's own functions |
   | Rolling-correlation IR vs a shuffled null | "2.1-8.5× iid noise" | the shuffled null alone gives IR 2.0-3.3; observed / null = 1.18-1.62 |

### R10.2 Changes made in this pass

1. **Header and conventions.** Added the R10 note. Updated the [E1-wip] convention: E1 is now appended to its report and red-teamed (E1 §2-§12), and R10 re-checked every E1 number used.
2. **Gaussian band significance** (§1 fact 5, §2 table, §3.5 table notes, reading 6, §6 crypto).
   - Added batch-means SEs.
   - The CME 80% excess is significant at H ≤ 30 but only 1.1-2.6 SE at H = 60.
   - "BTC under-covers at every level from H = 30" was wrong at 80% (0.792 ± 0.022, −1.4 SE). It now reads "90-99%".
   - The 99% shortfall is significant everywhere.
3. **E1 band numbers** (§2 table, §3.4, §3.5).
   - The W = 2,000-4,000 coverage is 0.77-0.80, not 0.79-0.80 (H = 120 had been left out).
   - The Gaussian σ-clock band U4 covered 0.79-0.88, not 0.81-0.88 (BTC 0.79-0.83).
   - "Passed … in most pools" is replaced by the actual pass pattern: U3 on CME only, U2 on CME 5-minute and BTC, U4 on BTC only, none on all three pools.
4. **Band window rule** (§3.4, §3.5 S3, §4, §5.2 M7 card, §7 rec 8, §8 S3). "W ≥ 1,000 realised origins" becomes W ≥ max(1,000, 25·H). E1 §8.3 shows that coverage depends on W/H, not W: at W = 1,000 and H = 120 an "80%" band covers about 0.74-0.76. The rule is flagged as post-hoc, and the note says that H > 200 stays "calibrating" on one chart.
5. **GC 1-minute artefact** (§3.5 reading 2, §3.7, §3.8, §3.2 evidence, §8 open question 3, §6).
   - The January lag-1 ACF is −0.33, not −0.247 (irreproducible).
   - It is explained by the 166 interleaved prints of 2026-01-20..23 found by E1's R10 audit. With those days and the thin tail removed: lag-1 ACF −0.001, VR(4) 0.974 (z* −1.05), Hill 2.81, SD/σ̂_MAD 1.85.
   - "Unexplained" became "data artefact". Open question 3 is marked answered.
6. **YM ±66 bp prints** (§3.2, §3.11, §6). They were described as thin-session market behaviour. R10 traced them to expiring-contract prints after the unadjusted 2026-03-15 roll: the YM roll step was +59 bp, and the same pattern appears in 3 YM and 12 RTY jump-and-back pairs on 2026-03-15..18. They are now labelled data defects.
7. **CME data-defect list** (§6 futures, §8 protocol): GC interleaving and thin tail, YM/RTY off-contract prints, unadjusted roll steps (E1's numbers plus R10's 1-minute values), and the repair code. The κ cue also needs a jump-and-back test at calendar-spread scale.
8. **Correlation instability** (§2 table, §3.9 classification, IR definition and evidence, §7 rec 17).
   - IR = 1 holds only under bivariate normality. A time-shuffled null gives 2.0-3.3, and observed IR is 1.18-1.62× that null.
   - "Even ES-NQ is not stable" is not supported (ES-NQ is borderline).
   - Instability as a fact was downgraded from strong to moderate. The correlation stability gate was downgraded from moderate to weak (an untested rule).
9. **CS boundary convention** (§3.19). The quoted z-values use α = 0.05 in the two-sided formula, about 0.025 per side. Values for α = 0.025 were added, and the code must state its convention.
10. **DSR wording** (§2 table, §3.23). The DSR is a confidence level, not "the probability that the true Sharpe exceeds the null". The expected-maximum approximation holds within 0.0022, not 0.002. MinBTL is labelled as using the γ-blend (4.87 years with the exact E[max]).
11. **PBO wording** (§3.24): it is a frequency over CSCV splits, not a forecast.
12. **James-Stein caveat** (§3.10): a single-mean rule has no James-Stein dominance guarantee. The drift weight w = 0.5 is now stated.
13. **`ta.stdev` listing** (§3.1, §6). The reference's "Pine equivalent" also returns the constant 15 for 1e-10 < |x − mean| ≤ 1e-4, in both mirrors. The listing is therefore not a specification, and the ε-snapping claim is marked unverified.
14. **Execution-time limit** (§5.1): its dependence on the plan is not in the mirror, so it is marked unverified.
15. **Osler cascades** (§3.5, §9): "a mechanism for jumps exactly at liquidity" was softened. The documented effect is +0.27 to +2.35 hundredths of a percent in FX, and B could not re-fetch Osler's papers.
16. **calib_ml sample** (§1 fact 3): 76,181 probes cover 14 datasets; the slope range applies to the 13 clean ones.
17. **Pébay wording** (§2): "lose about 4 digits" became "keep only about 4 significant digits".
18. **Huber note** (§2): "a small gain" became "little difference on clean data; benefit on spiky data untested".
19. **Wilson range** (§2): 0.935-0.979 over n = 20-300 was added.
20. **Cross-symbol n_eff** (§2, §4): flagged as indicative (149 grid points).
21. **Design-effect seed noise** (§3.19): NQ batch deff 4.1 vs 4.7 between two seeds.
22. **iid coverage expectation** (§3.20, §3.21, §8 S16): "≈ 75%" became ≈ 67% at deff 4 (83% at deff 2).
23. **Drift-monitor threshold** (§3.17): 3.5 suffices at N = 1,000 but not at 3,000. The 4.0 end of the range is an extrapolation.
24. **E4 integration** (§3.16).
    - E4's R10-verified recommendation was added: an ATR14 percentile (deseasonalised intraday) with Hys-B, carrying weak forecasting information.
    - The conflict between E4 and quant_regime over time-of-day rows is flagged.
    - The DST span was harmonised to 3-4 weeks.
25. **Smaller fixes:** the daily halt is 21:00-22:00 UTC in US summer, not only 22:00/23:00 (§6). `potLen` is declared at line 184 (§3.1). The posterior-tail approximation is labelled internal only (§3.13). The E1 economic check now notes the ≈ 2.5 chance expectation (§3.23). Sources and open question 7 were updated. The P² median-error note in §2 now gives the measured 0.11-0.51% instead of "≤ 0.5%".

### R10.3 Residual concerns (not fixed here)

1. **Unrepaired data behind R5's CME statistics.**
   - The §3.5 table, the kurtosis decomposition, the Gaussian coverage, the design effects and the correlation table were computed on the raw files.
   - The GC rows and the YM / RTY tails are affected. R10 recomputed only GC.
   - The conclusions are unlikely to change, but Phase 6 must rerun these on the repaired files (`e1_r10_clean.py`).
2. **The band-window rule is post-hoc.** W ≥ 25·H comes from an exploratory analysis of a seen holdout (E1 §8.3), with a residual 1-2 pp under-coverage at k = 120 even at c = 50.
3. **Unresolved design conflicts.**
   - Volatility-state rule: REG-2's z-score with ±0.43 / ±0.30, or E4's percentile with Hys-B.
   - Probability surface: time-of-day rows (quant_regime M8) or the blended unit alone (E4 §6.2).
   - The architect must decide, ideally from one Phase-6 comparison on the same ledger.
4. **The correlation null is imperfect.** R10's shuffle destroys volatility clustering as well as time variation in correlation, so the remaining 1.2-1.6× is an upper bound on genuine instability. The gate thresholds (|tanh z̄| ≥ 0.3, |z̄|/s_z ≥ 2, flips ≤ 10%) are untested.
5. **Drift-monitor calibration.** R5's Monte Carlo uses independent records with known p. Real ledgers overlap and estimate p₀, so the threshold must come from real placebo ledgers (S15).
6. **Single-seed point estimates.** The design effects and coverage values come from one random-side draw each; seed noise is about ±0.5 in deff. The batch-means SEs are themselves noisy at H = 60 (blocks of 4H origins: about 55-67 blocks per CME series and 290 for BTC).
7. **Unverified items.**
   - 48 standard references remain unverified: their primary texts were not opened, but their formulas were checked numerically.
   - The `ta.stdev` ε-snapping and the plan dependence of the total execution-time limit are unverified.
   - Osler's figures are as study A read them.
   - Pine CPU cost of exact MAD, percentiles, 3,000-origin sorts and NW loops is unmeasured (open question 1).
8. **Missing-data edge cases** not fully specified:
   - behaviour when `syminfo.mintick` is coarse relative to ATR (MAD floor k_τ fixed at 0.5, untested);
   - percentile ranks on series with long runs of ties beyond the mid-rank fix;
   - the forward-variance clock across holidays (labelled "≈" but not corrected).
9. **The DSR example uses V[SR] = 1/(T − 1)**, the iid-null value. Real trial sets are correlated, so N_eff must come from clustering (open question 4).
10. **Length.** At about 210 KB (after this review) the document is long. MATHEMATICAL_SPECIFICATION.md should extract only the formulas, the defaults and the model cards.
