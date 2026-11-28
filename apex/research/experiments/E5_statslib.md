# E5_statslib: the APEX validation statistics library (`apexstats.py`)

Role: R5 quant / validation library engineer. Key: `E5_statslib`.

Deliverables:
- `apex/validation/python/apexstats.py`: the library.
- `apex/validation/python/test_apexstats.py`: the unit tests.
- `apex/validation/python/experiments/E5_statslib/`: the real-data smoke test and the test runner. Outputs go to `out/`, which is git-ignored.

Status of this document: **PRE-REGISTRATION WRITTEN BEFORE ANY CODE WAS RUN.** The results sections below were added after the runs. No definition, tolerance or pass criterion in section 1 was changed after seeing results. Any later change is listed in section 6 with both versions.

Resume note: the earlier, interrupted attempt left no `apexstats.py`, no test file and no report, so this is a fresh build. I checked `apex/validation/python/`, `apex/research/experiments/` and the scratchpad on 2026-11-28 06:12 UTC.

---

## 1. Pre-registration (written 2026-11-28, before any test was run)

### 1.1 What is being tested
The object under test is the library itself. Each hypothesis has the form "function F reproduces a known value, closed form or reference implementation within tolerance τ" or "procedure P has nominal frequency properties on synthetic data with a known truth". Pass and fail are decided only by the criteria below.

### 1.2 Reference sources (verified this session)
- **Deflated Sharpe Ratio:** Bailey & López de Prado (2014), primary PDF read this session from davidhbailey.com/dhbpapers/deflated-sharpe.pdf.
  - Eq. (1): E[max SR̂_n] ≈ E[SR̂_n] + √V[SR̂_n]·((1−γ)Z⁻¹[1−1/N] + γZ⁻¹[1−1/(N·e)]).
  - Eq. (2): DSR = Z[(SR̂ − SR̂₀)√(T−1) / √(1 − γ̂₃SR̂ + (γ̂₄−1)/4·SR̂²)].
  - Numerical example: N = 100, V[SR̂_n] = 1/2 (annualised; 250 obs/yr), T = 1250, γ̂₃ = −3, γ̂₄ = 10, annualised SR̂ = 2.5. The paper gives SR̂₀ ≈ 0.1132 (non-annualised) and DSR = 0.9004. With N = 46, DSR = 0.9505. With normal returns (γ̂₃ = 0, γ̂₄ = 3), DSR = 0.9505 after N = 88.
  - Appendix 3, eq. (9): implied independent trials N̂ = ρ̂ + (1 − ρ̂)M.
- **PBO via CSCV:** Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", primary PDF read this session from davidhbailey.com/dhbpapers/backtest-prob.pdf.
  - Algorithm 2.3: S even disjoint row blocks; all C(S, S/2) train/test combinations; n* = IS argmax; ω̄_c = r̄_{n*}/(N+1); λ_c = ln(ω̄_c/(1−ω̄_c)).
  - PBO φ = ∫_{−∞}^{0} f(λ)dλ, i.e. the share of λ_c ≤ 0.
  - Also defined: performance degradation (regression of OOS on IS performance of n*) and probability of OOS loss.
  - The paper's "12,780 combinations for S = 16" is a typo: C(16,8) = 12,870.
- **Reference implementations (installed only for testing):**
  - `statsmodels` 0.15.0: Wilson CI, Holm, BH, BY, OLS-HAC (Newey-West), Logit;
  - `arch` 9.0.0: Politis-White / Patton-Politis-White optimal block length.
  - The library itself depends only on numpy, pandas and scipy.
- **Not opened this session (cited from memory, so marked unverified):** Politis & Romano (1994), Politis & White (2004), Patton-Politis-White (2009), Diebold & Mariano (1995), Harvey-Leybourne-Newbold (1997), Newey & West (1987, 1994), Andrews (1991), Murphy (1973), Stephenson-Coelho-Jolliffe (2008), Wilson (1927), Holm (1979), Benjamini & Hochberg (1995), Benjamini & Yekutieli (2001), López de Prado (2018, purging/embargo), Siegmund (1979, random-walk boundary correction).

### 1.3 Pre-registered unit tests and pass criteria
"MC" means Monte Carlo with a fixed seed. The seeds are written in the test file.

| ID | Function(s) | Test | Pass criterion |
|---|---|---|---|
| T1 | `wilson_ci` | vs `statsmodels.proportion_confint(method="wilson")` for n ∈ {1,2,5,10,20,50,100,1000}, every k in 0..n, α ∈ {0.01, 0.05, 0.10} | max abs diff ≤ 1e-12 |
| T1b | `wilson_ci` | exact binomial coverage of the nominal 95% interval at n = 20, p = 0.97 (the knowledge base reports 0.979) | equals the exact sum; reported value within 0.001 of 0.979 |
| T1c | `wilson_ci(deff=)` | the design effect equals Wilson on (k/deff, n/deff) | exact equality |
| T2 | bootstrap index generators | stationary: empirical mean block length vs nominal; circular: blocks contiguous mod n; block = 1 gives iid | mean block within 3% of nominal; structural checks exact |
| T3 | `block_bootstrap` (mean) | coverage of the 95% percentile CI of the mean on AR(1), φ = 0.5, n = 500, 400 replications, B = 499 | stationary and circular coverage in [0.88, 0.97]; iid bootstrap (block = 1) coverage ≤ 0.85 (expected ≈ 0.74 from the variance ratio (1+φ)/(1−φ) = 3) |
| T4 | `block_bootstrap` (Sharpe) | coverage of the 95% CI of the Sharpe ratio, AR(1) φ = 0.3, true SR = 0.1, n = 1000, 200 replications, B = 399 | coverage in [0.85, 0.97] |
| T5 | `optimal_block_length` | vs `arch.bootstrap.optimal_block_length` on AR(1) series (φ ∈ {0, 0.3, 0.6, 0.9}, n ∈ {200, 1000, 5000}) | max relative diff ≤ 1e-6. If it fails, report the discrepancy and its cause and do not tune it away silently |
| T6 | `newey_west_lrv` | vs statsmodels OLS on a constant, `cov_type="HAC"`, `use_correction=False`, lags 0..10 | relative diff of LRV/n vs bse² ≤ 1e-10 |
| T7a | `diebold_mariano` | lags = 0, h = 1, no HLN: DM = d̄/√(var_pop(d)/n) | abs diff ≤ 1e-12 |
| T7b | `diebold_mariano` | size under H0, iid equal-variance errors, h = 1, T = 250, 2000 MC, default (Bartlett, NW94 lags, HLN) | rejection rate at 5% in [0.035, 0.065] |
| T7c | `diebold_mariano` | power: e₂ has 1.2× the sd of e₁, T = 500, 500 MC | rejection > 0.80 |
| T7d | `diebold_mariano` | size with h = 5 and MA(4) loss differentials, T = 500, 2000 MC | uniform kernel (h−1 lags) + HLN: rejection in [0.03, 0.09]. Bartlett default: reported only (no criterion; expected over-size) |
| T8 | `brier_decomposition` | identity BS = REL − RES + UNC + WBV − 2·WBC on continuous forecasts (uniform and quantile bins); exact Murphy (WBV = WBC = 0) with `strategy="unique"`; perfect forecaster (BS = 0, REL = 0, RES = UNC); climatology (BS = UNC, RES = REL = 0) | identity residual ≤ 1e-12; special cases exact to 1e-12 |
| T8b | `brier_decomposition`, `expected_calibration_error` | calibrated synthetic forecasts (y ~ Bernoulli(p)), n = 100,000 | REL ≤ 0.001 and ECE ≤ 0.01 |
| T9 | `log_loss` | p = 0.5 gives ln 2; matches the direct formula; clipping at eps | abs diff ≤ 1e-12 |
| T10 | `reliability_table` | bin counts sum to n; per-bin Wilson CI equals `wilson_ci` | exact |
| T11 | `expected_calibration_error` | hand-computed 2-bin example | abs diff ≤ 1e-12 |
| T12 | `confusion_metrics` | hand-computed confusion matrix (TP 30, FP 10, TN 50, FN 10); edge case with no predicted positives gives precision NaN | exact |
| T13 | `calibration_slope` | vs statsmodels Logit of y on logit(p) | coefficients abs diff ≤ 1e-6 |
| T14 | `probabilistic_sharpe_ratio` | closed form for normal moments; under a true SR of 0 (normal returns, T = 250, 20,000 MC), share of PSR(0) > 0.95 | closed form ≤ 1e-12; share in [0.04, 0.06] |
| T15 | `expected_max_sharpe`, `deflated_sharpe_ratio` | the paper's example (section 1.2) | SR̂₀ within 5e-5 of 0.1132; DSR within 5e-4 of 0.9004; N = 46 within 5e-4 of 0.9505; normal moments with N = 88 within 5e-4 of 0.9505 |
| T16 | `expected_max_sharpe` | vs MC mean of max SR̂ over N iid-normal strategies: N ∈ {10, 100}, T = 250, 1000 MC from raw returns; N = 1000 from normal SR draws | relative error < 5% |
| T17 | `effective_number_of_trials` | ρ̄ = 0 gives M; ρ̄ = 1 gives 1; ρ̄ = 0.5 with M = 10 gives 5.5 | exact |
| T18 | `min_track_record_length` | PSR evaluated at T = MinTRL equals 1 − α | abs diff ≤ 1e-9 |
| T19a | `pbo_cscv` | vs a brute-force row-slicing CSCV (S = 6, N = 7, T = 120), purge 0 and purge 2 | logits identical (≤ 1e-9); PBO identical |
| T19b | `pbo_cscv` | pure noise: N = 50, T = 1600, S = 16, 20 seeds | mean PBO in [0.35, 0.65] |
| T19c | `pbo_cscv` | one skilled strategy (per-period SR 0.2) among 50 | PBO ≤ 0.05 |
| T20 | `holm`, `benjamini_hochberg` | vs statsmodels `multipletests` (holm, fdr_bh, fdr_by) on 50 random p-vectors incl. ties, m ∈ {1, 5, 20, 100} | adjusted p abs diff ≤ 1e-12; identical reject sets |
| T20b | `holm`, `benjamini_hochberg` | global null, m = 20, 4000 MC | Holm FWER in [0.03, 0.065]; BH FDR (= FWER under the global null) in [0.03, 0.065] |
| T21 | `walk_forward_splits`, `purged_kfold_splits` | no train label window [i, t1_i] overlaps the test label span; walk-forward train strictly before test; embargo honoured; k-fold covers every index exactly once | all exact |
| T22 | `backtest` | hand-built OHLC with known answers: next-open fills; NQ cost arithmetic (E12 BASE); stop-first same-bar rule; gap-through stop filled at open; horizon exit at open[e+H]; limit-target cost; forced exit; busy and last-bar signals skipped; equity end = Σ trade P&L; changing bars after the decision bar leaves the entry unchanged | exact (≤ 1e-9) |
| T23 | `first_passage` | hand example; equals a brute-force loop on random data (n = 3000, H = 20); bar t itself never counts; wrong-side levels give NaN; censoring at the end of data | exact |
| T24 | `forward_excursion`, `hit_rate_by_distance` | equals `first_passage` on levels close ± d·scale; Gaussian random walk vs Siegmund-corrected reflection P(max_{k≤H} S_k ≥ b) ≈ 2(1 − Φ((b + 0.5826σ)/(σ√H))), H = 50, n = 200,000 | equality exact; abs diff ≤ 0.02 at b/(σ√H) ∈ {0.5, 1, 1.5, 2} |
| T25 | `distance_matched_random_levels` | baseline distances equal event distances exactly (in scale units); labels equal `first_passage`; per-event baseline rate → empirical survival p₀(d) | exact; mean abs diff ≤ 0.01 with 400 draws |
| T26 | `atr` | Wilder ATR vs an explicit loop | ≤ 1e-9 |

Variants: each test above is one pre-registered check. No test is re-run with new tolerances. If a test fails, it is reported as FAILED with its value, then the code is fixed (if it is a code bug) and the test is re-run unchanged. Both runs are reported.

### 1.4 Pre-registered real-data smoke test (S1-S3)
Data:
- NQ and ES 1h from `amt_data/cme`: UTC, bar-open labelled, unadjusted continuous contract, 2025-03-21 to 2026-04-15.
- The data-lab loader `apexdata.py` was not present at 2026-11-28 06:12 UTC, so the raw files are loaded with E10's conventions.
- Roll bars come from E2/E10: 2025-06-08 22:00, 2025-09-01 00:00, 2025-12-14 23:00, 2026-03-15 22:00 UTC.
- No position may span a roll. Force-exit at the close of the bar before each roll bar and block entries on those bars.
- Labels and windows that span a roll are excluded.
- GC is not used (the study found its 1H file corrupted).

Costs: E12 BASE round trip. NQ 3.65 ticks = $18.25 (0.9125 pt); ES 2.46 ticks = $30.75 (0.615 pt). Both are market orders on both sides.

- **S1, null engine check:**
  - random entries: each bar has a signal with probability 0.10, side ±1 with equal probability, seed 20261128;
  - fixed horizon H = 10 bars, one position at a time.
  - Outcome: gross points per trade.
  - Pass: the 95% stationary-bootstrap CI of the mean gross points per trade contains 0, for NQ and for ES separately.
  - Rationale: random entries carry no edge, so a CI that excludes 0 would point to an engine bug such as lookahead. The 5% false-alarm chance per instrument is accepted.
- **S2, accounting invariants on real data:**
  - every entry price equals open[signal bar + 1];
  - every all-market trade's cost equals the BASE round trip exactly;
  - Σ trade net USD equals final equity (≤ 1e-6);
  - no trade spans a roll bar.
- **S3, descriptive only, no hypothesis:**
  - Distance-matched base rates p₀(d) = P(level at close ± d·ATR14 is reached within H bars) for NQ and ES 1h, buy and sell side, d ∈ {0.5, 1, 2, 3} ATR, H ∈ {20, 60}.
  - Each rate is reported with its iid Wilson CI and a stationary-bootstrap CI (mean block = 2H, because windows overlap). These are reference baselines for other experiments, not findings.

### 1.5 Pre-run amendments (made after writing the code, BEFORE any test or smoke run was executed)
Before running anything, I checked each criterion against its expected sampling noise. Three were mis-specified, and one reference value needed a clarification. The original wording stays in the table above; the amended criteria are the ones applied.

- **T25 (as written, impossible to pass):** "per-event baseline rate vs p₀(d): mean abs diff ≤ 0.01 with 400 draws".
  - With 400 draws, a per-event rate has binomial SD ≈ 0.025 at p ≈ 0.5, so its expected absolute deviation is ≈ 0.016-0.02.
  - **Amended:** the mean abs diff ≤ 0.01 criterion uses 4,000 draws per event (expected ≈ 0.006). An added bias check uses 400 draws: |mean over events of (rate − p₀)| ≤ 0.005.
- **T16:** 1000 MC replications give an MC SE ≈ 1.7% of the target at N = 10, on top of the formula's own ≈ 2.3% approximation error at N = 10.
  - **Amended:** 4000 replications for N ∈ {10, 100}. The < 5% criterion is unchanged.
  - **Added T16b:** the formula vs the exact E[max of N iid N(0,1)] by numerical integration of ∫x·Nφ(x)Φ(x)^{N−1}dx. Pass: relative error < 3% at N = 10, and < 1% at N ∈ {100, 1000}.
- **T24:** at n = 200,000 the overlapping-window sampling SE (design effect ≈ H) is ≈ 0.006, which is the same order as the tolerance.
  - **Amended:** n = 1,000,000. Tolerance unchanged (0.02).
- **S2 cost reference:** section 1.4 quoted E12's rounded table values: NQ 3.65 ticks / $18.25 and ES 2.46 ticks / $30.75.
  - The exact E12 BASE model gives NQ 1.5 + 2·0.5 + 2·2.88/5 = 3.652 ticks = 0.913 pt = $18.26, and ES 1.0 + 2·0.5 + 2·2.88/12.5 = 2.4608 ticks = 0.6152 pt = $30.76.
  - S2 checks equality with the exact model value, not the rounded one.

---
