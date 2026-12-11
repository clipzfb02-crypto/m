# E5_statslib: the APEX validation statistics library (`apexstats.py`)

Role: R5 quant / validation library engineer. Key: `E5_statslib`.

Deliverables:
- `apex/validation/python/apexstats.py`: the library.
- `apex/validation/python/test_apexstats.py`: the unit tests.
- `apex/validation/python/experiments/E5_statslib/`: the real-data smoke test (`smoke_real_data.py`) and one exploratory script (`explore_block_size.py`). Outputs go to `out/`, which is git-ignored.

Status of this document: **COMPLETE, then red-teamed by R10** (section "Red-team verification (R10)" at the end; R10's corrections to the text below are marked **[R10: …]** and the original wording is kept).
- Sections 1.1-1.5 were written before any code was run.
- Section 1.6 was written before any of its tests were run.
- Sections 2-8 report the results.
- No definition, tolerance or pass criterion was changed after seeing results. Every change is listed in section 6, with both versions.

**Bottom line.**
- 54 of 54 unit tests pass (run 4, section 2), and so do the real-data smoke checks S1 and S2 (section 3).
- The DSR and PBO references were re-checked against the primary PDFs this session (section 5).
- The code review found three edge-case defects (F1-F3). They are fixed and covered by regression tests. No experiment imports `apexstats` yet, so no published number is affected. **[R10: no longer true. `experiments/E15_ml_models/e15analyze.py` imports it (first committed 20:37 UTC, after E5's grep). It uses functions F1-F3 do not change, except F3's constant-forecast case, which used to crash, so E15's numbers are unaffected. R10 fixed four more defects, D1-D4; see R10.3.]**
- Two statistical caveats matter for every user (section 7):
  - The block bootstrap is anti-conservative at n ≈ 500 with strong autocorrelation (95% CI coverage 0.92; test size 0.10 at nominal 0.05).
  - First-passage hit rates over overlapping windows have design effects of 4-28 on real NQ/ES 1h data, so iid Wilson CIs on them are far too narrow.

Resume history:
1. The first attempt was interrupted before writing anything (checked 2026-11-28 06:12 UTC).
2. The second attempt (06:12-06:37 UTC) wrote sections 1.1-1.5, the library, T1-T26, and the smoke script, and ran them (runs 1 and 2). It was interrupted before writing any results.
3. This session (third attempt, from ~20:15 UTC) did the following:
   - re-ran the unchanged suite (run 3, byte-identical values);
   - reviewed every function and fixed F1-F3;
   - added 12 tests (pre-registered in 1.6), then ran run 4 and smoke run 2;
   - ran one exploratory study (section 2.4) and wrote sections 2-8.

---

## 1. Pre-registration (written 2026-11-28, before any test was run)

### 1.1 What is being tested
The object under test is the library itself. Each hypothesis has the form "function F reproduces a known value, closed form or reference implementation within tolerance τ" or "procedure P has nominal frequency properties on synthetic data with a known truth". Pass and fail are decided only by the criteria below.

### 1.2 Reference sources (verified in the second attempt's session; DSR and PBO re-checked in this session, section 5)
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
- Roll bars come from E2/E10: 2025-06-08 22:00, 2025-09-01 00:00, 2025-12-14 23:00, 2026-03-15 22:00 UTC. **[R10: wrong for ES. ES switches contract at 2025-05-22 00:00 UTC (+57.25 pts on a 1-hour step, volume 36), and 2025-06-08 22:00 is an ordinary weekend gap for ES (+5.25). Both instruments also sit on a thin back-month contract for weeks after the early switches (R10.2).]**
- No position may span a roll. Force-exit at the close of the bar before each roll bar and block entries on those bars.
- Labels and windows that span a roll are excluded.
- GC is not used (the study found its 1H file corrupted).

Costs: E12 BASE round trip. NQ 3.65 ticks = $18.25 (0.9125 pt); ES 2.46 ticks = $30.75 (0.615 pt). Both are market orders on both sides.

- **S1, null engine check:**
  - random entries: each bar has a signal with probability 0.10, side ±1 with equal probability, seed 20261128;
  - fixed horizon H = 10 bars, one position at a time.
  - Outcome: gross points per trade.
  - Pass: the 95% stationary-bootstrap CI of the mean gross points per trade contains 0, for NQ and for ES separately.
  - Rationale: random entries carry no edge, so a CI that excludes 0 would point to an engine bug such as lookahead. The 5% false-alarm chance per instrument is accepted. **[R10: overclaim. With random sides independent of prices, E[side·(exit − entry)] = 0 for ANY entry or exit timing, so S1 has no power against lookahead or fill-timing bugs (shown numerically in R10.4). The real lookahead checks are T22_no_lookahead, R1 and R2.]**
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

### 1.6 Post-resume additions (pre-registered 2026-11-28 ~20:20 UTC, BEFORE any of them was run)
The second resume of this assignment (this session) started from the draft above. Runs 1 and 2 of T1-T26 and the smoke run had happened, but the results were never written up.

What I did before adding anything:
- Re-read every function of `apexstats.py`.
- Re-ran the unchanged suite (run 3, section 2.1).
- Re-checked the two primary sources (section 5).

The code review found three defects that no pre-registered test exercised. It also found 13 public functions with no direct test, against the brief's "test every function". The fixes and the new tests are pre-registered here. **T1-T26 are not changed in any way.**

Code-review defects (found by reading the code, not by a test):
- **F1 `backtest`:** an ABSOLUTE target already reached at the entry open (long `target <= open[e]`, short `target >= open[e]`) was filled at the target price. That books a gross LOSS labelled "target". A resting limit order fills at the open, so the fix is an immediate exit at `open[e]`: gross 0, reason "target", limit exit cost. This mirrors the existing rule for an absolute stop already breached at the entry open.
- **F2 `backtest`:** a trade that exits at its own entry open (F1, or the absolute-stop rule) took MFE/MAE from the whole range of bar e, although the position was closed at the open. The fix sets both to 0.
- **F3 `_assign_bins` (`strategy="quantile"`):** with constant forecasts there is one unique quantile edge, so every bin id became -1 and `brier_decomposition`/`reliability_table` crashed in `bincount`. The fix puts everything in one bin.

New tests (pass criteria fixed now; seeds in the test file):

| ID | Function(s) | Test | Pass criterion |
|---|---|---|---|
| T22h | `backtest` (F1, F2) | long: open[e] = 100, absolute target 99.5. Short mirror: absolute target 100.5 | exit_bar = e, exit_price = 100, reason "target", gross 0, cost = market + limit side, MFE = MAE = 0; exact |
| T10b | `reliability_table`, `brier_decomposition` (F3) | constant p with `strategy="quantile"` | runs; one bin; identity residual ≤ 1e-12 |
| T27 | `binomial_test` | k = 7, n = 10, p0 = 0.5 | two-sided 352/1024 = 0.34375, greater 176/1024 = 0.171875, less 968/1024 = 0.9453125; abs diff ≤ 1e-12 |
| T28 | `moving_block_bootstrap_indices` | n = 1000, b = 7 | every block contiguous with no wrap; all starts in [0, n−b]; exact |
| T29 | `bootstrap_mean_test` | (a) mu0 = sample mean; (b) size at 5% on AR(1) φ = 0.5, n = 500, 400 replications, B = 499 | (a) p = 1 exactly; (b) stationary (auto block) rejection in [0.02, 0.11]; iid rejection ≥ 0.15 (theory ≈ 0.26 from the variance ratio 3) |
| T30 | `hac_mean_test` | identity with `newey_west_lrv`; vs statsmodels OLS on a constant (HAC, maxlags 5, `use_correction=False`) of x − mu0 | identity ≤ 1e-12; rel diff of t ≤ 1e-10 |
| T31 | `andrews_lags` | (a) equals floor(1.1447 (α n)^{1/3}) with α from the hand-computed lag-1 autocorrelation; (b) AR(1) φ = 0.5, n = 10,000 vs the population value floor(1.1447 (α(0.5) n)^{1/3}) = 29 | (a) exact; (b) within ±2 lags (the sampling SD is ≈ 0.6 lags) |
| T32 | `brier_skill_score` | BSS(p, y, ref = p) = 0; BSS(y, y, ref) = 1; vs climatology (scalar in-sample base rate) on rounded forecasts, BSS = (RES − REL)/UNC from `brier_decomposition(strategy="unique")` | abs diff ≤ 1e-12 |
| T33 | `sharpe_se` | MC SD of SR̂ over 20,000 replications at T = 1000: (a) normal returns, SR 0.1; (b) Exp(1) − 1 + 0.1 (skew 2, raw kurtosis 9, SR 0.1) | rel error < 3% for each |
| T34 | `psr_from_returns`, `sample_skew_kurt` | identity with `probabilistic_sharpe_ratio` and scipy moments; normal sample n = 10^6 | identity ≤ 1e-12; skew within 0.02 of 0 and raw kurtosis within 0.03 of 3 |
| T35 | `max_drawdown`, `trade_summary` | equity [1,3,2,5,1,4] gives 4; [−2, 1] gives 2 (the curve starts at 0); empty gives 0. Hand trade log net [2, −1, 3, −2]: win rate 0.5, profit factor 5/3, mean 0.5, Wilson CI = `wilson_ci(2, 4)` | exact |
| T36 | `backtest_df` | the same trades as `backtest` on arrays; entry_time = ts[entry_bar] | exact |

Variants: T22h and T10b are the regression tests for F1-F3, and the other ten are the new direct tests (T27-T36). Each is run once with the criteria above. Any failure is reported, as in section 1.3.

---

## 2. Unit-test results

### 2.1 Run history
All runs used `nice -n 10` and the venv `$SP/venv_E5_statslib`: Python 3.13, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, pytest 9.2.0.

| Run | When (UTC) | Code | Result | Notes |
|---|---|---|---|---|
| 1 | 2026-11-28 ~06:32 | T1-T26 as first written | **40 passed, 2 FAILED (T8, T9)** | The pytest log was not kept. The count comes from `out/test_values_run1.json`, which lacks exactly T8 and T9 (each test records its values after its asserts), and from the comments in the test file. Both failures were bugs in the test code, not the library (section 6.2). |
| 2 | ~06:33-06:37 | T8/T9 test code fixed; library unchanged for every other test (all 40 other recorded values identical to run 1) | **42/42 passed** | `out/pytest_run2.txt`, `out/pytest_final.txt`; sha256 apexstats.py `af60056a…`, test file `bcbfd9c0…` |
| 3 | ~20:17 (this session) | unchanged (same hashes) | **42/42 passed** | `out/pytest_run3_verify_unchanged.txt`. `test_values.json` is byte-identical to run 2. |
| 4 | ~20:35 | F1-F3 fixed; 12 tests added (section 1.6) | **54/54 passed** | `out/pytest_run4.txt`; sha256 apexstats.py `bf02d891…`, test file `0f3495b0…`. All 39 T1-T26 value records are byte-identical to run 2. The new tests passed on their first run. |

Reproduce:
```
cd apex/validation/python && nice -n 10 $SP/venv_E5_statslib/bin/python -m pytest -q test_apexstats.py
```
It takes about 30-90 s, depending on load. Measured values go to `experiments/E5_statslib/out/test_values.json`.

### 2.2 Pre-registered tests T1-T26 (values from run 4, identical to runs 2 and 3)
For Monte Carlo rates the Wilson 95% CI over replications is shown in brackets. It states the MC noise of the check itself.

| ID | Criterion | Measured | Verdict |
|---|---|---|---|
| T1 | max abs diff vs statsmodels ≤ 1e-12 | 2.2e-16 over 3,588 (k, n, α) cases | PASS |
| T1b | exact coverage at n = 20, p = 0.97 within 0.001 of 0.979 | 0.978992. Other cells: (20, 0.9) 0.9568; (50, 0.97) 0.9372; (100, 0.5) 0.9431; (30, 0.1) 0.9742 | PASS |
| T1c | deff interval = Wilson on (k/deff, n/deff) | identical; n = 0 gives NaN | PASS |
| T2 | stationary mean block within 3% of 10; circular contiguous; block 1 iid | mean block 9.923 (−0.8%); contiguous; continuation fraction 0.00105 (iid expectation 0.00100) | PASS |
| T3 | AR(1) φ = 0.5, n = 500: stationary and circular coverage in [0.88, 0.97]; iid ≤ 0.85 | stationary 0.9175 [0.886, 0.941]; circular 0.9225 [0.892, 0.945]; iid 0.7375 [0.692, 0.778] (theory ≈ 0.74). Median automatic block 8.40 | PASS (block coverage is ≈ 3 pp below nominal: section 7) |
| T4 | Sharpe CI coverage in [0.85, 0.97] | 0.930 [0.886, 0.958] (200 replications) | PASS |
| T5 | optimal block length vs `arch`, rel diff ≤ 1e-6 | 4.8e-16 over 12 cases (φ 0-0.9, n 200-5000); e.g. φ = 0.9, n = 5000: SB 101.92, CB 116.67 in both | PASS |
| T6 | NW LRV vs statsmodels HAC, rel ≤ 1e-10 | 1.5e-15 (lags 0-10) | PASS |
| T7a | DM closed form ≤ 1e-12 | −1.661892004791959 vs −1.6618920047919588 | PASS |
| T7b | DM size h = 1, T = 250, in [0.035, 0.065] | 0.0505 [0.042, 0.061] (default lags = 4) | PASS |
| T7c | DM power > 0.80 | 0.984 [0.969, 0.992] | PASS |
| T7d | h = 5, MA(4) d: uniform + HLN size in [0.03, 0.09]; Bartlett reported only | uniform + HLN 0.0525 [0.044, 0.063], 0 fallbacks. Bartlett default lags (5): **0.102** [0.090, 0.116]. Bartlett lags 4h = 20: 0.070 [0.060, 0.082] | PASS (the Bartlett over-size is documented in the docstring and section 7) |
| T8 | identity residual ≤ 1e-12; special cases exact to 1e-12 | residual 2.8e-17 (uniform and quantile bins); unique-bin Murphy residual 0; perfect and climatology cases exact | PASS (run 2; run 1 failed on a test bug, section 6.2) |
| T8b | calibrated n = 1e5: REL ≤ 0.001, ECE ≤ 0.01 | REL 1.39e-5, ECE 0.00282; calibration slope 1.005, intercept −0.0022 | PASS |
| T9 | log loss: ln 2; direct formula; clipping | exact (1e-12) | PASS (run 2; run 1 failed on a test bug) |
| T10 | bin counts sum to n; per-bin Wilson = `wilson_ci` | 10 bins, 2000 rows; exact | PASS |
| T11 | hand 2-bin ECE | ECE 0.2, MCE 0.2 | PASS |
| T12 | hand confusion matrix; NaN precision with no positives | exact | PASS |
| T13 | calibration slope vs statsmodels Logit ≤ 1e-6 | coef diff 1.1e-16, SE diff 3.5e-18 | PASS |
| T14 | PSR closed form ≤ 1e-12; P(PSR(0) > 0.95) under the null in [0.04, 0.06] | diff 0; 0.0519 [0.049, 0.055] (lower tail 0.0487) | PASS |
| T15 | paper example: SR̂₀ within 5e-5 of 0.1132; DSR within 5e-4 of 0.9004, 0.9505, 0.9505 | SR̂₀ 0.113172 (annualised 1.7894); DSR 0.900397 (N = 100), 0.950502 (N = 46), 0.950491 (N = 88, normal). Plugging the paper's rounded 0.1132 gives 0.900257 | PASS |
| T16 | E[max SR] formula vs MC, rel < 5% | N = 10: 1.47%; N = 100: 0.97%; N = 1000: 0.70% | PASS |
| T16b | vs the exact order statistic: < 3% (N = 10), < 1% (N = 100, 1000) | 2.33%, 0.92%, 0.42%. The formula overstates E[max] at small N, which makes the DSR conservative | PASS (N = 100 is close to its 1% bound) |
| T17 | N̂ for ρ̄ = 0, 1, 0.5 | 10, 1, 5.5 | PASS |
| T18 | PSR(MinTRL) = 1 − α ≤ 1e-9 | MinTRL 287.79 for SR 0.1, skew −0.5, kurtosis 5; PSR = 0.95 | PASS |
| T18b | (not in the pre-registered table: an unregistered "it runs" sanity check added with run 1) | DSR of the best of 20 pure-noise strategies 0.366, N̂ 19.99 | runs |
| T19a | CSCV vs brute force, logits ≤ 1e-9, same PBO (purge 0 and 2) | max logit diff 0; PBO identical; callable metric identical | PASS |
| T19b | pure noise N = 50, T = 1600, S = 16 (12,870 splits), 20 seeds: mean PBO in [0.35, 0.65] | mean 0.540 (sd 0.137, min 0.364, max 0.810) | PASS |
| T19c | one skilled strategy: PBO ≤ 0.05 | PBO 0.000, P(OOS loss) 0.000; degradation slope −0.9995 (see section 7) | PASS |
| T20 | Holm/BH/BY vs statsmodels: adj p ≤ 1e-12, same reject sets | 2.2e-16; 0 mismatches over 150 comparisons | PASS |
| T20b | global null m = 20: Holm FWER and BH FDR in [0.03, 0.065] | Holm 0.0455 [0.040, 0.052]; BH 0.0473 [0.041, 0.054] | PASS |
| T21 | splitters: no train/test label overlap; embargo; k-fold coverage | 7 walk-forward folds, train 290 = 300 − H after purge; k-fold exact cover; random t1 purge exact | PASS |
| T22 | backtest hand cases: fills, costs, stop-first, gaps, horizon, forced, busy/last bar, equity, no lookahead | all exact. NQ BASE round trip 3.652 ticks = $18.26; ES 2.4608 ticks = $30.76. 19 trades unchanged by perturbing bars ≥ 250 | PASS (5 test functions) |
| T23 | first passage: hand cases, and brute force n = 3000, H = 20 | 0 mismatches over 6,000 labels | PASS |
| T24 | excursion = first passage; random walk vs Siegmund within 0.02 (n = 1e6, H = 50) | equality exact. abs diff at b/(σ√H) = 0.5, 1, 1.5, 2: 0.0015, 0.0003, 0.0011, 0.0001 | PASS |
| T25 (amended, 1.5) | distances exact; labels = first passage; MAD ≤ 0.01 at 4000 draws; abs bias ≤ 0.005 at 400 draws | exact; exact; MAD 0.0063; bias −0.0026 | PASS. **The original wording (MAD ≤ 0.01 at 400 draws) would have FAILED: measured 0.0187** (section 6.1) |
| T26 | Wilder ATR vs a loop ≤ 1e-9 | 0 | PASS |

### 2.3 Post-resume tests (section 1.6), run 4, first and only run

| ID | Criterion | Measured | Verdict |
|---|---|---|---|
| T22h | F1/F2 regression: exit at the entry open, gross 0, market + limit cost, MFE = MAE = 0 | long and short both exit at 100.0, cost 0.6005 pt (= 0.4565 + 0.144); excursions 0; the absolute-stop case also has zero excursions | PASS |
| T10b | F3 regression: constant p, quantile bins | 1 bin; residual −5.6e-17 | PASS |
| T27 | exact binomial p-values | 0.34375, 0.171875, 0.9453125 (exact) | PASS |
| T28 | moving-block indices contiguous, no wrap | contiguous; max index 999 | PASS |
| T29 | (a) p = 1 at mu0 = mean; (b) size in [0.02, 0.11], iid ≥ 0.15 | (a) 1.0. (b) stationary **0.100** [0.074, 0.133]; iid 0.2825 [0.241, 0.329] (theory ≈ 0.26) | PASS, but stationary sits near its upper bound: the test is anti-conservative here (sections 2.4 and 7) |
| T30 | HAC t identity; vs statsmodels | identity exact; rel diff 6.0e-16 | PASS |
| T31 | Andrews identity; within ±2 of the population lag 29 | 30 = manual 30 (sample ρ 0.5104) | PASS |
| T32 | BSS = 0 vs itself; 1 if perfect; = (RES − REL)/UNC vs climatology | 0.21043611569250 vs 0.21043611569250 (diff 3.6e-16) | PASS |
| T33 | `sharpe_se` vs MC SD of SR̂ (20,000 replications, T = 1000), rel < 3% | normal: 0.031718 vs 0.031709 (0.03%); Exp(1) skew 2 / kurtosis 9: 0.028650 vs 0.028866 (0.75%) | PASS |
| T34 | PSR identity; normal sample moments | identity exact; skew −0.0032, raw kurtosis 2.9933 | PASS |
| T35 | max drawdown and trade summary by hand | 4, 2, 0; win 0.5, profit factor 5/3, MDD $40 | PASS |
| T36 | `backtest_df` = `backtest` | 22 identical trades; timestamps correct | PASS |

### 2.4 EXPLORATORY (not pre-registered): block length vs bootstrap size and coverage
Script: `experiments/E5_statslib/explore_block_size.py`, output in `out/explore_block_size.json`.
- Design: AR(1) mean-zero series, 400 replications per cell, B = 499, seed 5150.
- Variants: 7 cells, all reported.
- "size" is the rejection rate of the centred bootstrap mean test at 5%. "coverage" is for the 95% percentile CI.

| n | φ | block = automatic × | median block | size [Wilson] | coverage [Wilson] |
|---|---|---|---|---|---|
| 500 | 0 (control) | 1 | 1.2 | 0.0675 [0.047, 0.096] | 0.9325 [0.904, 0.953] |
| 500 | 0.5 | 1 | 8.3 | 0.0875 [0.064, 0.119] | 0.8975 [0.864, 0.924] |
| 500 | 0.5 | 2 | 16.4 | 0.0850 [0.061, 0.116] | 0.9150 [0.884, 0.939] |
| 500 | 0.5 | 3 | 25.3 | 0.0725 [0.051, 0.102] | 0.9150 [0.884, 0.939] |
| 2000 | 0.5 | 1 | 14.3 | 0.0700 [0.049, 0.099] | 0.9325 [0.904, 0.953] |
| 2000 | 0.5 | 2 | 28.6 | 0.0475 [0.031, 0.073] | 0.9450 [0.918, 0.963] |
| 2000 | 0.5 | 3 | 43.0 | 0.0600 [0.041, 0.088] | 0.9375 [0.909, 0.957] |

Reading:
- At n = 500 the dependent bootstrap rejects 7-10% of the time at nominal 5%. T29 (0.100) and this table's 0.0875 agree within MC noise.
- The error shrinks at n = 2000.
- Longer blocks look slightly better, but every pairwise difference lies inside the overlapping Wilson intervals. This is guidance, not a validated rule (section 7).

## 3. Real-data smoke test (pre-registered S1-S3)
Script: `experiments/E5_statslib/smoke_real_data.py`. Smoke run 1 was ~06:35 UTC (previous session). Run 2 used the post-F1-F3 code (this session), and its `out/smoke_results.json` is **byte-identical** to run 1.

Data:
- `NQ_1h_20250321_20260415.csv` (6,271 bars) and `ES_1h_20250321_20260415.csv` (6,270 bars), 2025-03-21 17:00 to 2026-04-15 22:00. The columns are `datetime, open, high, low, close, volume`.
- I re-checked the timestamps this session:
  - they are naive UTC and bar-open labelled;
  - the CME maintenance hour is missing at 21:00 UTC in summer (Mon-Thu, Jun-Aug) and at 22:00 UTC in winter (Dec-Feb), which is consistent with 17:00-18:00 ET.
- The four roll bars were each found exactly once, at indices 1242, 2613, 4309 and 5747. **[R10: found once, but for ES the first one is not a roll; see section 1.4 and R10.2.]**
- Roll-bar open minus previous close: NQ +236.0, +247.25, +260.75, +164.75 pts; ES +5.25, +57.25, +56.5, +34.5 pts. These include the weekend gap, because every roll bar is a Sunday session open.
- GC is not used.

**S1, null engine check (PASS for both):**
- 10% random entries, ±1, H = 10, one position at a time.
- Force-exit at the close before each roll; entries are blocked on those bars.

| | trades | skipped (busy / last bar) | exits (horizon / forced / end) | mean gross pts [95% stationary bootstrap] | mean net pts [95%] | win rate [Wilson] |
|---|---|---|---|---|---|---|
| NQ | 329 | 285 / 0 | 324 / 4 / 1 | +0.901 [−21.49, +25.19] (auto block 1.6) | −0.012 [−22.87, +22.79] | 0.505 [0.451, 0.558] |
| ES | 329 | 284 / 1 | 324 / 4 / 1 | −0.230 [−5.62, +5.47] (auto block 11.7) | −0.845 [−6.10, +4.97] | 0.508 [0.454, 0.561] |

Both gross CIs contain 0, as they must for random entries. Mean net = mean gross − round-trip cost exactly (NQ 0.913 pt, ES 0.6152 pt), because every exit here is a market exit.

**S2, accounting invariants (PASS for both):**
- every entry equals open[signal + 1];
- every trade's cost equals the BASE round trip (NQ 3.652 ticks = $18.26; ES 2.4608 ticks = $30.76) to 1e-12;
- Σ net USD = final equity to 1e-6;
- 0 trades span a roll bar. **[R10: checked against the wrong ES roll bar. Re-counted against the data roll (2025-05-22 00:00), it is still 0 trades, but only because no random S1 position happened to be open across that bar (R10.4).]**

**S3, descriptive distance-matched base rates (no hypothesis).**
- p₀(d) = P(a level at close ± d·ATR14(t) is reached within H bars).
- Eligible bars exclude any window containing a roll bar, and the 42 bars after each roll (ATR contamination).
- The bootstrap is stationary with mean block 2H, B = 1000.
- deff = (bootstrap SE / iid SE)².

| sym | side | H | d (ATR) | n | p₀ | Wilson (iid) | bootstrap 95% | deff |
|---|---|---|---|---|---|---|---|---|
| NQ | buy | 20 | 0.5 | 5990 | 0.8826 | [0.8742, 0.8905] | [0.8644, 0.8985] | 4.4 |
| NQ | buy | 20 | 1 | 5990 | 0.7629 | [0.7520, 0.7735] | [0.7337, 0.7958] | 8.0 |
| NQ | buy | 20 | 2 | 5990 | 0.5294 | [0.5167, 0.5420] | [0.4902, 0.5696] | 10.8 |
| NQ | buy | 20 | 3 | 5990 | 0.3549 | [0.3429, 0.3671] | [0.3169, 0.3953] | 10.2 |
| NQ | sell | 20 | 0.5 | 5990 | 0.8561 | [0.8470, 0.8648] | [0.8320, 0.8786] | 6.3 |
| NQ | sell | 20 | 1 | 5990 | 0.7331 | [0.7217, 0.7441] | [0.6982, 0.7638] | 8.8 |
| NQ | sell | 20 | 2 | 5990 | 0.5366 | [0.5239, 0.5492] | [0.4950, 0.5763] | 10.3 |
| NQ | sell | 20 | 3 | 5990 | 0.3793 | [0.3671, 0.3917] | [0.3384, 0.4154] | 9.9 |
| NQ | buy | 60 | 0.5 | 5790 | 0.9516 | [0.9458, 0.9569] | [0.9361, 0.9663] | 8.1 |
| NQ | buy | 60 | 1 | 5790 | 0.8886 | [0.8802, 0.8964] | [0.8597, 0.9161] | 12.8 |
| NQ | buy | 60 | 2 | 5790 | 0.7575 | [0.7463, 0.7684] | [0.7019, 0.8102] | 25.1 |
| NQ | buy | 60 | 3 | 5790 | 0.6390 | [0.6266, 0.6513] | [0.5734, 0.7047] | 27.9 |
| NQ | sell | 60 | 0.5 | 5790 | 0.9164 | [0.9090, 0.9233] | [0.8971, 0.9333] | 6.6 |
| NQ | sell | 60 | 1 | 5790 | 0.8454 | [0.8359, 0.8545] | [0.8173, 0.8734] | 9.7 |
| NQ | sell | 60 | 2 | 5790 | 0.7152 | [0.7034, 0.7267] | [0.6756, 0.7620] | 14.3 |
| NQ | sell | 60 | 3 | 5790 | 0.6026 | [0.5899, 0.6151] | [0.5471, 0.6556] | 18.7 |
| ES | buy | 20 | 0.5 | 5989 | 0.8870 | [0.8787, 0.8947] | [0.8703, 0.9037] | 4.5 |
| ES | buy | 20 | 1 | 5989 | 0.7656 | [0.7547, 0.7761] | [0.7338, 0.7935] | 8.1 |
| ES | buy | 20 | 2 | 5989 | 0.5291 | [0.5165, 0.5418] | [0.4891, 0.5670] | 9.8 |
| ES | buy | 20 | 3 | 5989 | 0.3390 | [0.3271, 0.3510] | [0.3047, 0.3732] | 8.2 |
| ES | sell | 20 | 0.5 | 5989 | 0.8542 | [0.8451, 0.8629] | [0.8334, 0.8738] | 5.4 |
| ES | sell | 20 | 1 | 5989 | 0.7273 | [0.7159, 0.7385] | [0.6919, 0.7597] | 9.0 |
| ES | sell | 20 | 2 | 5989 | 0.5218 | [0.5091, 0.5344] | [0.4817, 0.5625] | 10.4 |
| ES | sell | 20 | 3 | 5989 | 0.3693 | [0.3572, 0.3816] | [0.3299, 0.4089] | 10.7 |
| ES | buy | 60 | 0.5 | 5789 | 0.9482 | [0.9422, 0.9536] | [0.9323, 0.9637] | 7.9 |
| ES | buy | 60 | 1 | 5789 | 0.8865 | [0.8781, 0.8944] | [0.8575, 0.9143] | 12.1 |
| ES | buy | 60 | 2 | 5789 | 0.7630 | [0.7519, 0.7738] | [0.7134, 0.8103] | 20.0 |
| ES | buy | 60 | 3 | 5789 | 0.6357 | [0.6232, 0.6480] | [0.5695, 0.6955] | 26.8 |
| ES | sell | 60 | 0.5 | 5789 | 0.9174 | [0.9101, 0.9242] | [0.9003, 0.9328] | 5.6 |
| ES | sell | 60 | 1 | 5789 | 0.8414 | [0.8318, 0.8506] | [0.8126, 0.8722] | 9.3 |
| ES | sell | 60 | 2 | 5789 | 0.7072 | [0.6953, 0.7188] | [0.6604, 0.7558] | 16.3 |
| ES | sell | 60 | 3 | 5789 | 0.5830 | [0.5702, 0.5956] | [0.5210, 0.6449] | 23.0 |

What S3 means for other experiments:
- **(i) Baselines are large.** Any level 1 ATR away on 1h NQ/ES is reached within 20 bars about 73-77% of the time, and within 60 bars about 84-89% of the time **[R10: 73-76% and 84-88% once the ES roll is corrected and the thin back-month stretches are excluded; every cell moves by ≤ 0.014, inside its bootstrap CI (R10.4)]**. A raw "DOL level hit rate" means nothing until it is compared with the distance-matched p₀(d) (`distance_matched_random_levels`, `hit_rate_by_distance`).
- **(ii) Overlapping windows inflate the variance a lot.** deff is 4-28, so iid Wilson intervals are 2-5× too narrow. Use `wilson_ci(deff=...)` or the bootstrap columns.
- **(iii) Buy-side rates exceed sell-side rates at H = 60 for d ≥ 1.** This reflects the sample's upward drift (one year, one regime). The baseline must therefore be side-specific and fitted on the training window only.

## 4. API documentation (`apex/validation/python/apexstats.py`)
The library depends only on numpy, pandas and scipy. It has about 1,710 lines and 57 public names (`__all__`). Every function has a docstring with its formula. Import it with:
```python
import sys; sys.path.insert(0, "apex/validation/python"); import apexstats as ax
```

### 4.1 Conventions (they apply to every function)
- **Arrays:** time-ordered, oldest first; index t is a bar.
- **Decisions and fills:** a decision at bar t uses data ≤ t (bar t's close is known). Fills are at `open[t+1]` or later.
- **Sharpe ratios** are per observation unless `periods_per_year` is given. Pass `T` in the same units.
- **Moments:** kurtosis is RAW (normal = 3), as in Bailey & López de Prado. Skewness and kurtosis use the biased moment estimators.
- **Randomness:** every random function takes `rng` (a seed or a `numpy.random.Generator`), so runs are reproducible.
- **NaN handling:** non-finite rows are dropped in the scoring and bootstrap helpers. `bootstrap_mean_ci` drops NaNs before resampling, which breaks contiguity where they sit, so prefer arrays without NaNs.

### 4.2 Functions

**1. Proportions**
- `wilson_ci(k, n, alpha=0.05, deff=1.0) -> (lo, hi)`: the Wilson score interval. It is vectorised and returns NaN where n = 0. `deff` > 1 applies the Kish effective-n correction (k/deff, n/deff) for overlapping or clustered samples.
- `binomial_test(k, n, p0, alternative)`: the exact binomial p-value (scipy).

**2. Bootstrap**
- Index generators, each returning an (n_boot × n) matrix:
  - `stationary_bootstrap_indices(n, mean_block, n_boot, rng)`: Politis-Romano, geometric blocks, circular;
  - `circular_block_bootstrap_indices(n, block, n_boot, rng)`;
  - `moving_block_bootstrap_indices(n, block, n_boot, rng)`: no wrap;
  - `bootstrap_indices(n, n_boot, method, block, rng)`: dispatches on method 'stationary' | 'circular' | 'moving' | 'iid'.
- `optimal_block_length(x) -> {'stationary', 'circular', 'M', 'm_hat'}`: Politis-White (2004) with the Patton-Politis-White (2009) correction. It is identical to `arch` to 5e-16 (T5).
- `block_bootstrap(data, statistic='mean'|'sharpe'|callable, n_boot=2000, method='stationary', block=None, alpha=0.05, ci='percentile'|'basic'|'normal', rng=None, vectorized=False) -> BootstrapResult`:
  - It works for any statistic.
  - 2-D data resamples rows jointly, which keeps forecast/outcome pairs aligned.
  - `block=None` chooses the block automatically from column 0.
  - The result has fields `estimate, se, ci_low, ci_high, distribution, block, method, …` and `.as_dict()`.
  - The work is chunked to cap memory.
- `bootstrap_mean_ci`, `bootstrap_sharpe_ci`: convenience wrappers.
- `bootstrap_mean_test(x, mu0, n_boot, method, block, alternative) -> {mean, p_value, se, block, n}`: the centred-distribution bootstrap test. The p-value is (1 + count)/(B + 1).

**3. HAC and forecast comparison**
- `autocovariances(x, max_lag)`: the biased, full-sample autocovariances.
- Lag rules: `nw_lags(n)` is ⌊4(n/100)^{2/9}⌋; `andrews_lags(x)` is the AR(1) plug-in for the Bartlett kernel.
- `newey_west_lrv(x, lags=None|'nw94'|'andrews'|int, kernel='bartlett'|'uniform')`: the long-run variance Ω; Var(mean) ≈ Ω/n. It matches statsmodels HAC to 1.5e-15 (T6).
- `hac_mean_test(x, mu0, lags, kernel) -> {mean, se, t, p_value, n, lrv}`.
- `diebold_mariano(e1, e2, h=1, loss='squared'|'absolute'|'none'|callable, lags=None, kernel='bartlett', hln=True, alternative) -> {stat, p_value, mean_d, lrv, lags, n, kernel_used, fallback, hln}`:
  - `loss='none'` takes per-row losses directly (e.g. Brier or log-loss contributions of two forecasters).
  - The HLN small-sample correction comes with t(T−1) p-values.
  - **For h > 1 use `kernel='uniform'`** (section 7). A negative uniform variance falls back to Bartlett and is flagged.

**4. Probability scoring**
- `brier_score(p, y)`, `log_loss(p, y, eps=1e-15)`.
- `brier_skill_score(p, y, p_ref)`: `p_ref` is a scalar (climatology) or per row (e.g. a distance-matched p₀).
- `brier_decomposition(p, y, bins=10, strategy='uniform'|'quantile'|'unique') -> {brier, reliability, resolution, uncertainty, wbv, wbc, identity_residual, base_rate, n, n_bins_used}`:
  - It is the Murphy decomposition with the Stephenson-Coelho-Jolliffe within-bin terms, so the identity BS = REL − RES + UNC + WBV − 2·WBC is exact.
  - With `'unique'`, the classic three-term form is exact.
- `reliability_table(p, y, bins, strategy, alpha) -> DataFrame[bin, p_lo, p_hi, n, mean_p, obs_rate, ci_lo, ci_hi, gap]`: the reliability curve with per-bin Wilson CIs. These are iid, so widen them for overlapping labels.
- `expected_calibration_error(p, y, bins, strategy) -> {ece, mce, …}`: always report the binning with it.
- `calibration_slope(p, y) -> {intercept, slope, se_*, converged}` **[R10 D4: NaN with converged = False under perfect separation instead of raising]**: logistic recalibration on logit(p). Perfect calibration has intercept 0 and slope 1; slope < 1 means over-confident.

**5. Classification**
- `confusion_metrics(y_true, y_pred, alpha) -> {tp, fp, tn, fn, precision, recall, fpr, specificity, npv, f1, accuracy, prevalence, precision_ci, recall_ci, fpr_ci}`. Zero denominators give NaN.

**6. Sharpe family**
- Basics: `sample_skew_kurt(r) -> (skew, raw kurt)`; `sharpe_ratio(r, periods_per_year=None)`.
- `sharpe_se(sr, T, skew, kurt)`: the non-normal iid asymptotic SE (Mertens; Bailey-LdP). It matches MC to 0.03% for normal returns and 0.75% for skew 2 / kurtosis 9 (T33).
- PSR: `probabilistic_sharpe_ratio(sr, T, skew, kurt, sr_benchmark)` and `psr_from_returns(r, sr_benchmark)`.
- `expected_max_sharpe(n_trials, var_sr, mean_sr=0)`: Bailey-LdP 2014 eq. (1).
- `deflated_sharpe_ratio(sr, T, n_trials, var_sr, skew, kurt, mean_sr=0) -> {dsr, sr0, z, …}`: eq. (2). It reproduces the paper's 0.9004 / 0.9505 / 0.9505 (T15).
- `deflated_sharpe_from_trials(R, n_trials=None)`:
  - It takes a T × N matrix of trial returns and computes the DSR of the best column.
  - V[SR] is the cross-sectional variance of the column SRs.
  - N defaults to N̂ = ρ̄ + (1 − ρ̄)M.
- `effective_number_of_trials(corr=None, returns=None) -> {n_eff, rho_bar, M}`.
- `min_track_record_length(sr, sr_benchmark, skew, kurt, alpha)`.

**7. Backtest overfitting**
- `pbo_cscv(M, n_blocks=16, metric='sharpe'|'mean'|'sum'|callable, purge=0) -> {pbo, logits, is_best, oos_of_best, slope, intercept, prob_oos_loss, n_combinations, …}`:
  - It runs CSCV (Bailey et al. 2017) on a T × N matrix of per-period P&L of N configurations.
  - `purge` trims training rows next to test blocks; use ≥ H for H-bar labels.
  - The vectorised path equals a brute-force implementation exactly (T19a).

**8. Multiple testing**
- `holm(pvals, alpha) -> (reject, p_adj)`.
- `benjamini_hochberg(pvals, q, method='bh'|'by') -> (reject, p_adj)`.
- Both ignore NaNs and match statsmodels exactly (T20).

**9. Splitting**
- `walk_forward_splits(n, train_size, test_size, step=None, horizon=0, embargo=0, anchored=False, start=0, t1=None, drop_incomplete=True) -> [Fold(fold, train, test)]`.
- `purged_kfold_splits(n, n_splits, horizon, embargo, t1)`.
- `purge_embargo(train_idx, test_idx, t1, embargo)`.
- Each label window is [i, t1_i] with t1 = i + horizon by default. Any train sample whose window intersects the test label span is purged. The embargo drops train samples just after a test segment. **[R10 D1: since 2026-11-28 the embargo starts at the test's last LABEL end max(t1[test]), as in López de Prado's Snippet 7.3. Before, it started at max(test), so any embargo ≤ horizon had no effect.]**

**10. Backtest engine**
- `InstrumentSpec(symbol, tick_size, tick_value, commission_per_side, spread_ticks_rt, slippage_ticks_per_side, fee_pct_per_side, spread_pct_rt, slip_pct_per_side)`:
  - Methods: `.point_value`, `.side_cost(price, 'market'|'limit')`, `.round_trip_cost()`.
  - Market fill cost = half the spread + slippage + commission + fee. Limit fill cost = commission + fee.
- `SPECS`: the E12 BASE scenario for ES, MES, NQ, MNQ, YM, RTY, GC, CL and BTC (spot, % model). NQ is 3.652 ticks round trip ($18.26) and ES is 2.4608 ticks ($30.76).
- `cost_scenario(spec, 'low'|'base'|'stress')`.
- `backtest(open_, high, low, close, signal, spec, horizon=None, stop_price=None, target_price=None, stop_dist=None, target_dist=None, same_bar='stop_first', entry_blocked=None, force_exit=None, contracts=1.0, index=None) -> BacktestResult(trades, equity, position, skipped, spec)`:
  - Timing and positions:
    - `signal[t]` ∈ {−1, 0, +1} is decided at t's close. Entry is a market order at `open[t+1]`.
    - One position at a time. Busy and last-bar signals are counted, not executed.
  - Stops and targets:
    - Levels are absolute or given as distances from the actual fill.
    - Same-bar ambiguity is resolved stop-first by default.
    - A gap through the stop fills at the open (worse). A gap through the target fills at the open (better).
    - An absolute stop or target already crossed at the entry open exits at that open (F1).
  - Horizon and forced exits:
    - The horizon exit is at `open[e+H]`.
    - `force_exit[j]` exits at close[j] (rolls, session ends); entries are blocked on those bars.
  - Costs and outputs:
    - Market cost applies on entry and on stop, horizon, forced and end exits; limit cost applies on target exits.
    - The trade log has entry/exit bars and prices, reason, stop, target, bars held, gross/cost/net pts, net currency, risk, R multiple, MFE and MAE.
    - Equity is net currency marked to market at every close.
- `backtest_df(df, signal, spec, time_col='ts', **kw)`, `trade_summary(trades, equity) -> dict`, `max_drawdown(equity)`.

**11. Labelling**
- `atr(high, low, close, length=14, method='wilder'|'sma')`: the same as Pine's `ta.atr` (SMA seed, then RMA).
- `first_passage(high, low, level, side, horizon, ref=None, censor=True) -> (hit, bars_to_hit)` and `first_passage_at(high, low, bars, levels, side, horizon, ref, censor)`:
  - Buy-side: hit when high[t+k] ≥ level. Sell-side: hit when low[t+k] ≤ level. k runs from 1 to H, so bar t itself never counts.
  - A level on the wrong side of `ref[t]` gives NaN.
  - A censored (truncated, no-hit) window gives NaN. Drop these rows; never count them as 0.
- `forward_excursion(high, low, close, horizon, scale=None) -> (up, down)`: the maximum forward excursions, optionally in scale units (e.g. ATR). A level at close + d·scale is reached iff up ≥ d.
- `hit_rate_by_distance(high, low, close, scale, horizon, dists, side, eligible=None, alpha, n_boot=0, block=None, rng)`: the base-rate table p₀(d), with Wilson, optional bootstrap CIs and deff.
- `distance_matched_random_levels(high, low, close, scale, event_bars, event_dists, side, horizon, n_draws=20, eligible=None, rng=None, exclude_radius=0)`:
  - For each real event at normalised distance d_e, it draws random eligible bars and places a level at the same d_e·scale.
  - It labels these levels with the same first-passage rule and returns long format. Average `hit` per event to get the per-event baseline probability.
  - Restrict `eligible` to the same split, and to windows free of rolls.

### 4.3 Minimal example
```python
a = ax.atr(h, l, c, 14)
res = ax.backtest(o, h, l, c, sig, ax.SPECS["NQ"], horizon=20, stop_dist=2*a, target_dist=3*a, force_exit=roll_eve)
print(res.summary())                                   # n, win rate [Wilson], mean net, PF, MDD, ...
print(ax.bootstrap_mean_ci(res.trades.net_pts.values, rng=1).as_dict())
hit, k = ax.first_passage(h, l, level, "buy", 60)      # real DOL levels
base = ax.distance_matched_random_levels(h, l, c, a, ev_bars, ev_dists, "buy", 60, n_draws=200, eligible=train_mask, rng=2)
dm = ax.diebold_mariano(loss_model, loss_base, h=60, loss="none", kernel="uniform")
```

## 5. Validated references

| Reference | What the library uses | How it was checked | Status |
|---|---|---|---|
| Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", davidhbailey.com/dhbpapers/deflated-sharpe.pdf | eq. (1) E[max SR̂], eq. (2) DSR, the numerical example, App. 3 N̂ | **Re-checked this session** by retrieving the PDF in direct-quote mode through the Firecrawl service (this session's own network blocks davidhbailey.com). The quoted text gives N = 100, V = 1/2, T = 1250, γ̂₃ = −3, γ̂₄ = 10, SR̂₀ ≈ 0.1132 "non-annualized", DSR = 0.9004, "N=46 … 0.9505" and "Normal returns … 0.9505 after N=88", plus eqs. (1)-(2) as implemented. T15 reproduces all four numbers, so it is **not circular**: the targets come from the paper, not from the code. | VERIFIED |
| Bailey, Borwein, López de Prado & Zhu (2017), "The Probability of Backtest Overfitting", davidhbailey.com/dhbpapers/backtest-prob.pdf | CSCV Alg. 2.3: S even, equal blocks, C(S, S/2) splits, ω̄_c = r̄/(N+1), λ_c = ln(ω̄/(1−ω̄)), f(λ) eq. (2.4) | **Re-checked this session** (same method). The quotes confirm each item, and also the misprint "if S = 16, we will form 12,780 combinations" (C(16, 8) = 12,870). PBO = ∫_{−∞}^{0} f(λ)dλ (counted as the share of λ_c ≤ 0) follows the previous session's reading and was not re-quoted this session. | VERIFIED (PBO integral: previous session) |
| statsmodels 0.15.0 | Wilson CI, Holm/BH/BY, HAC OLS, Logit | reference implementation (T1, T6, T13, T20, T30) | max diff ≤ 2.2e-16 |
| arch 9.0.0 | Politis-White / Patton-Politis-White block length | reference implementation (T5) | max rel diff 4.8e-16 |
| Closed forms derived here | Wilson formula; exact binomial (T27); exact Wilson coverage (T1b); E[max of N iid N(0,1)] = ∫x·Nφ(x)Φ(x)^{N−1}dx (T16b); MinTRL as the inverse of PSR (T18); BSS = (RES − REL)/UNC (T32) | analytic | VERIFIED |
| Murphy (1973) / Stephenson, Coelho & Jolliffe (2008) | BS = REL − RES + UNC + WBV − 2·WBC | Derived for this report: write p − y = (p − p̄_k) + (p̄_k − ō_k) + (ō_k − y), square and sum within bins. Two cross terms vanish, the third gives −2·WBC, and Σ_k Σ_{i∈k}(y_i − ō_k)² = UNC − RES for binary y. The identity residual is ≤ 3e-17 (T8). | VERIFIED |
| Siegmund (1979) random-walk boundary correction | P(max_{k≤H} S_k ≥ b) ≈ 2(1 − Φ((b + 0.5826σ)/(σ√H))), with 0.5826 = −ζ(1/2)/√(2π) | checked numerically: −ζ(1/2)/√(2π) = 0.58260; Monte Carlo agreement ≤ 0.0015 (T24) | constant VERIFIED; the citation is from memory |
| Mertens (2002) / Bailey & LdP (2012) SR standard error | (1 − γ₃SR + (γ₄−1)/4·SR²)/(T−1) | Monte Carlo (T33): 0.03% and 0.75% | formula VERIFIED by MC; the citation is from memory |
| Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997) | DM statistic; HLN factor √((T+1−2h+h(h−1)/T)/T) with t(T−1) | closed form (T7a); size and power by MC (T7b-d) | behaviour VERIFIED by MC; citations from memory |
| Not opened in either session (cited from memory) | Politis & Romano (1992, 1994), Politis & White (2004), PPW (2009), Newey & West (1987, 1994), Andrews (1991), Wilson (1927), Holm (1979), Benjamini & Hochberg (1995), Benjamini & Yekutieli (2001), López de Prado (2018, purging and embargo), Künsch (1989) | Each is backed by a reference implementation (statsmodels, arch), a closed form or Monte Carlo. The bibliographic details are unverified. | implementation VERIFIED; citations UNVERIFIED |

## 6. Deviations, amendments and failures (all versions reported)

### 6.1 Pre-run amendments (section 1.5, made before any run). The original versions are evaluated where the data allows.
- **T25:**
  - Original: MAD ≤ 0.01 with 400 draws. Measured **0.0187: it would have FAILED.**
  - This is the expected binomial noise: SD ≈ 0.025 per event rate at 400 draws, so E|dev| ≈ 0.02. It is not a library error.
  - Amended: MAD ≤ 0.01 with 4000 draws (0.0063) plus the bias check at 400 draws (−0.0026). Both PASS.
- **T16** (1000 → 4000 replications), **T24** (n 200k → 1M) and the **S2 cost reference** (rounded → exact E12 model): the original versions were never run, so there is no original-version result to report.
- **T16b** was added at the same time, before running.

### 6.2 Run-1 failures (both in the test code; the library was unchanged)
- **T8:** run 1 asserted WBV == 0.0 exactly with `strategy='unique'`. It failed on a 1e-29 float-summation residual. The pre-registered criterion is "exact to 1e-12", and the assertion now follows it. Measured: |WBV|, |WBC| ≤ 1e-12; Murphy residual 0.
- **T9:** run 1 expected −ln(1e-15) for both clipped rows. In float64, 1 − (1 − 1e-15) = 9.992e-16, so the direct formula on the clipped values (the pre-registered criterion) differs from that. The expected value was corrected to the direct formula. Measured: exact.

### 6.3 Post-resume code fixes (found by code review in this session, pre-registered in 1.6)
- **F1:** an absolute target already reached at the entry open used to fill at the target price, booking a gross loss as a "target". It now exits at the open.
- **F2:** an exit at the entry open now has MFE = MAE = 0.
- **F3:** quantile bins with constant forecasts used to crash; they now form one bin.

Impact of the fixes:
- T1-T26 values and both smoke runs are byte-identical before and after.
- `grep` over `apex/validation/python/experiments/` finds **no experiment that imports `apexstats`**, so no published number changes. **[R10: E15 now imports it; see the note in the bottom line.]**

### 6.4 Additions beyond the pre-registration
- **T18b** (run 1): an unregistered "it runs" sanity check.
- **Section 2.4:** an exploratory block-length study, labelled as such. Its 7 cells are all reported.

### 6.5 Variant count
- Pre-registered unit checks:
  - T1-T26: 42 test functions, each run once with fixed tolerances. Runs 2-4 repeat identical seeds, not new variants.
  - T22h, T10b, T27-T36: 12 tests, first run only.
- Smoke: S1 and S2 on 2 instruments each; S3 has 32 descriptive cells (no test).
- Exploratory: 7 cells.
- Nothing was selected among variants, so no multiplicity correction applies.
- Stochastic checks with interval criteria can still fail by chance. Across T3, T4, T7b-d, T14, T19b, T20b and T29, the chance of at least one spurious failure is a few percent at most. None failed.

## 7. Usage guidance and known limitations (read this before using the library)
1. **The block bootstrap is anti-conservative at moderate n.**
   - Evidence: on AR(1) φ = 0.5 with n = 500, 95% intervals covered 0.90-0.92 (T3, section 2.4), and the bootstrap mean test rejected 0.0875-0.100 at nominal 0.05 (T29, section 2.4). At n = 2000 the results are close to nominal. A 2× block helped there (size 0.0475), but the difference is inside the MC noise.
   - Guidance:
     - Treat bootstrap p-values in roughly [0.02, 0.10] as borderline.
     - Use B ≥ 1999 for any reported p-value.
     - For overlapping H-bar labels, use a block ≥ max(automatic, 2H), as `hit_rate_by_distance` does. **[R10: `hit_rate_by_distance` defaults to block = 2H, not max(automatic, 2H). Pass `block=` explicitly if the automatic block is larger.]**
     - Never quote a single bootstrap CI as exact.
2. **Diebold-Mariano with h > 1:** use `kernel='uniform'` (size 0.0525 at h = 5). The Bartlett default over-rejects at 0.102. Alternatively, block-bootstrap the loss differential with `bootstrap_mean_test`.
3. **Overlapping first-passage windows:** on real NQ/ES 1h data, deff is 4-28 (S3). iid Wilson CIs on such hit rates are 2-5× too narrow. Use `wilson_ci(deff=…)` with a bootstrap-estimated deff, or the bootstrap CI.
4. **Base rates are high and side-specific.** A 1-ATR level is reached within 20 1h bars about 73-77% of the time anyway (S3). Every DOL hit-rate claim must beat `distance_matched_random_levels` fitted on the training window only.
5. **A single PBO value is noisy.** Pure noise gave PBO from 0.36 to 0.81 across 20 seeds (sd 0.137, T19b). Report PBO with the CSCV logit distribution, the degradation slope and P(OOS loss), and alongside DSR.
6. **The CSCV degradation slope is mechanically negative.** With one dominant strategy it was −0.9995 (T19c): the IS and OOS halves are complements, so a higher IS mean implies a lower OOS mean for the same strategy. Do not read a negative slope alone as overfitting.
7. **DSR inputs:**
   - Use the number of INDEPENDENT trials (`effective_number_of_trials`) and the cross-trial V[SR̂] at the same frequency as T.
   - With overlapping returns, use the effective T.
   - `expected_max_sharpe` overstates the exact E[max] by 2.3% at N = 10 (T16b), which makes the DSR slightly conservative at small N.
8. **Backtest engine limitations (by design):**
   - It works on bars only. Intrabar order is unknown and is resolved stop-first by default.
   - A limit target fills when the bar's range touches it, with no trade-through requirement and no queue position. This is optimistic for targets. Use `cost_scenario(..., 'stress')`, or move the target 1 tick beyond the level, to test sensitivity.
   - No partial fills, no financing or margin, one position at a time.
   - Rolls and session boundaries are the caller's job (`force_exit`, `entry_blocked`, `eligible`).
9. **Labels:** censored first-passage labels are NaN. Drop them; never count them as misses. A level is only valid if it is known at bar t's close; for pivots that means from the confirmation bar, which the caller must enforce.
10. **Not covered by this library (gaps for later work):**
    - prediction-interval scoring (pinball loss, CRPS, Kupiec/Christoffersen coverage tests) for E1 forecast paths;
    - the White Reality Check / Hansen SPA test;
    - a multi-position or portfolio backtest.
    - These are not needed for the assigned functions, but spec section 14.3 (forecast uncertainty) will need the first.
11. **Data:**
    - GC 1H is not used (the study found it corrupted).
    - The data-lab loader `apexdata.py` and `data_catalog.json` did not exist at any check in this session (a filesystem-wide search at ~20:20 UTC), so the smoke test loads the raw CME CSVs. **[R10: still absent at ~21:00 UTC. Rolls must be taken from the data, not the calendar: ES switches 2025-05-22 00:00 UTC, NQ 2025-06-08 22:00 UTC, both 2025-09-01 00:00 UTC. ES sits on a thin back-month contract for 16 weekdays (05-22 to 06-12), NQ for 4 (06-09 to 06-12), both for 10 (09-01 to 09-12). ES 2025-09-03 04:00 UTC is a single interleaved front-month bar (R10.2).]**

## 8. Files
- `apex/validation/python/apexstats.py`: the library.
- `apex/validation/python/test_apexstats.py`: 54 tests, T1-T36.
- `apex/validation/python/experiments/E5_statslib/`:
  - `smoke_real_data.py`: S1-S3;
  - `explore_block_size.py`: exploratory;
  - `.gitignore` (`out/`).
- `apex/validation/python/experiments/E5_statslib/out/` (git-ignored):
  - test values: `test_values.json` (current = run 4), `test_values_run1.json`, `test_values_run2.json`, `test_values_run4.json`;
  - pytest logs: `pytest_run2.txt`, `pytest_final.txt`, `pytest_run3_verify_unchanged.txt`, `pytest_run4.txt`;
  - smoke outputs: `smoke_results.json`, `smoke_results_run1.json`, `smoke_stdout*.txt`;
  - exploratory outputs: `explore_block_size.json`, `explore_block_size_stdout.txt`.

---

## Red-team verification (R10)

Verifier: R10 red team, 2026-11-28 from ~20:45 UTC. I did not trust the E5 output; everything below was re-run or re-derived in this session. Code: `apex/validation/python/test_apexstats_r10.py` (adversarial tests) and `apex/validation/python/experiments/E5_statslib/r10/` (real-data re-checks); outputs in `experiments/E5_statslib/out/r10_*`.

### R10.0 Pre-registration (written before any R10 test or re-check below was run)

What had already been run when this was written:
- the unchanged E5 suite (run 5, below);
- a scan of the raw NQ/ES/YM/RTY 1h files for bar-to-bar gaps and thin-volume stretches (it found the ES roll problem in R10.2, so R10-S2b and R10-S3b are motivated by data I had already seen; they are re-computations with corrected inputs, not new hypotheses);
- a scripted edge-case probe of the library (it found D1-D4 in R10.3; their regression tests are therefore written to the fixed behaviour, like E5's F1-F3).

Adversarial unit tests (`test_apexstats_r10.py`), each run once with these criteria:

| ID | Function(s) | Test | Pass criterion |
|---|---|---|---|
| R1 | `backtest` | vs an independent loop-based re-implementation written from the docstring only, on 400 random scenarios: tick-rounded prices (exact ties with levels), random gaps, horizon in {None, 1, 2, 5, 10}, absolute and distance stops/targets with NaNs (including levels already crossed at the entry open), random `force_exit`, `entry_blocked`, `same_bar`, contracts | every trade field, the equity curve and the position array equal to 1e-9 in every scenario |
| R2 | `backtest` | prefix invariance: the backtest on bars [0, m) vs on all bars, 200 random scenarios | every trade with exit_bar < m−1 identical; equity identical on bars < min(m−1, first entry bar of a trade still open at m−1) |
| R3 | `purge_embargo`, `purged_kfold_splits` | López de Prado's embargo (AFML Snippet 7.3): train samples starting in (max t1[test], max t1[test] + embargo] are dropped | no such sample in any fold, for embargo < H, = H and > H |
| R4 | `block_bootstrap`, `optimal_block_length` | constant series with `block=None` | runs, CI = [c, c], block = 1 |
| R5 | `first_passage(_at)` | a window with a missing (NaN) bar and no observed hit | label NaN (censored), not 0; a hit observed before or after the gap still counts |
| R6 | `calibration_slope` | perfectly separated outcomes | no exception; NaN slope and `converged = False` |
| R7 | `pbo_cscv` | column permutation and positive scaling leave PBO and the logit multiset unchanged; identical columns give PBO = 1 (pinned, documented degenerate case) | exact |
| R8 | `stationary_bootstrap_indices` | marginal uniformity: positions 0 and 37 of n = 50, mean block 5, B = 20,000 | chi-square p > 0.001 for both |
| R9 | `hit_rate_by_distance` deff | iid steps, H = 1 (non-overlapping windows), n = 20,000, B = 1000: deff in [0.8, 1.25]; H = 20: deff > 4 | as stated |
| R10 | `diebold_mariano` | antisymmetry DM(e1, e2) = −DM(e2, e1); loss='none' on precomputed squared errors equals loss='squared' | ≤ 1e-12 |
| R11 | `deflated_sharpe_ratio` | DSR decreasing in N; DSR(N = 1) = PSR(SR, 0) | exact / ≤ 1e-12 |
| R12 | `wilson_ci` | bounds in [0, 1]; lower bound non-decreasing in k; deff > 1 widens | exact |

Real-data re-checks (`r10/r10_realdata.py`, NQ and ES 1h, same files as E5):
- **R10-S1/S2/S3 reproduction:** re-run E5's smoke code unchanged; the numbers must match `smoke_results.json`.
- **R10-S2b:** S2 "no trade spans a roll" re-counted against the roll bars found in the data (R10.2).
- **R10-S1b (new null check that exercises side-dependent exit logic):** random entries as in S1 (p = 0.10, ±1, seed 20261128), stop_dist = 1·ATR14(t), target_dist = 1.5·ATR14(t), H = 10, corrected rolls force-exited. Pass: the 95% stationary-bootstrap CI (B = 2000) of the mean gross points per trade contains 0, per instrument. (Under a martingale, touch fills at the level have zero expected gross; stop-first same-bar ties and gap fills add a small negative bias, so a CI excluding 0 on the positive side would point to an engine error.)
- **R10-S3b:** S3 re-computed (a) with the corrected ES roll and (b) additionally excluding the thin back-month stretches and the flip-flop bar of R10.2. Reported side by side with E5's version; descriptive only.
- **R10-deff:** S3's bootstrap deff cross-checked with a Bartlett HAC estimate, deff_HAC = LRV(y, lags 2H)/var(y).
- **R10-DSR:** T15's four numbers recomputed with an independent 10-line implementation (no `apexstats` import).

### R10.1 Reproduction of E5's own numbers
- **Run 5 (R10, unchanged code, sha256 `bf02d891…` / `0f3495b0…`, the same as E5's run 4):** 54/54 passed in 78.9 s under `nice -n 15` on a shared, overloaded machine (load average ≈ 32). `out/test_values.json` is **byte-identical** to E5's run 4.
- **Smoke S1-S3, unchanged script:** `out/smoke_results.json` is **byte-identical** to E5's (also after the D1-D4 fixes, which S1-S3 do not touch).
- **DSR (T15) recomputed without `apexstats`** (`r10/r10_realdata.py::dsr_independent`, written from eqs. 1-2): SR̂₀ = 0.113172; DSR = 0.900397 (N = 100), 0.950502 (N = 46), 0.950491 (normal, N = 88). These agree with E5's values to all printed digits, and with the paper's 0.1132 / 0.9004 / 0.9505 / 0.9505 as E5 quotes them. I could not re-fetch the PDFs: the Firecrawl service returned HTTP 402 this session. So the targets' provenance rests on E5's quotes plus my own recollection of the paper's example (DSR ≈ 0.9004), which agrees.
- **PBO noise level:** mean 0.540 over 20 seeds with sd 0.137 gives SE ≈ 0.031, so it is 1.3 SE from 0.5. That is consistent with E5's reading.
- **Timestamps:** confirmed naive UTC, bar-open labelled. On Mon-Thu the 21:00 UTC bar is missing in Jun-Aug and the 22:00 UTC bar in Dec-Feb. Sunday sessions start at 22:00 (summer) or 23:00 UTC (winter), which is 18:00 ET.
- **Costs:** every SPECS row reproduces E12 table A3: NQ 3.652, ES 2.4608, MES 3.456, MNQ 6.14, YM 3.152, RTY 3.402, GC 3.13 and CL 2.60 ticks, and BTC 12.5 bp. NQ market fills cost 1.25 ticks per side plus $2.88 commission, inside the brief's "1-2 ticks per side". Limit-target fills cost commission only and fill on touch, which E5 already flags as optimistic.

### R10.2 Data errors found (they affect S1-S3 and every experiment that uses the calendar roll list)
Scan: bar-to-bar |open − previous close| above 20-40× its median, and weekday (UTC date) volume below 10% of the median weekday volume, NQ/ES/YM/RTY 1h.
- **ES rolls 3 weeks earlier than NQ.**
  - ES: 2025-05-21 23:00 close 5860.50, then 2025-05-22 00:00 open 5917.75 (+57.25) on volume 36.
  - From then until 2025-06-12, ES weekday volume is 0.6k-85k against a median of 1.25M. The series is on the September contract while it was still the back month. Volume normalises on 2025-06-13/16.
  - At E5's ES "roll" (2025-06-08 22:00) the gap is +5.25, an ordinary weekend gap.
  - NQ matches E5's list: it switches 2025-06-08 22:00 (+236.00, volume 36) and is thin until 06-12.
- **Thin back-month stretches after the September switch:**
  - Both instruments switch 2025-09-01 00:00 UTC (Labor Day, volumes 12 and 6) and stay thin for 10 weekdays, until 2025-09-12.
  - Thin bars in total: ES 580, NQ 314 (16 + 10 and 4 + 10 weekdays).
  - The December and March switches (2025-12-14 23:00, 2026-03-15 22:00) come after the volume roll, so there is no thin stretch.
- **ES 2025-09-03 04:00 UTC is a single interleaved front-month bar.** O 6430.00 on volume 2,773, between back-month bars near 6486 on volumes 10-50. The jumps are −56.00 into the bar and +53.50 out of it. This is the same defect as the GC file, on one bar.
- YM has several such interleaved bars (2025-06-09, 2025-09-04, 2025-09-10); YM is not used by E5.
- E2 had already found the ES roll and the 2025-09-03 bar with its own detector (`E2_signals/e2data.py::guard_v2_extra`), so this is an independent replication of E2's finding.
- Still hard-coding the calendar list for ES (owners should check): `E9_momentum_factors/e9lib.py`, `E10_volume_vwap/e10lib.py`, `E16_setups/e16data.py`, `kb/K2_information_theory/itlib.py`. E1's own R10 (`E1_forecast_paths/e1_r10_clean.py`) also flagged "ES 1h (Jun 2025)" and the thin NQ stretch.

### R10.3 Library defects found by R10 and fixed (all with regression tests)
The R10 test file was first run against the unfixed library (`out/pytest_r10_before_fixes.txt`): **7 failed, 7 passed**.
- Passed: R1, R2, R7, R8, R9, R10, R11.
- Failed: R3 (×3), R4, R5, R6 and R12.
- After the fixes (run 6, `out/pytest_run6_r10.txt`): **68/68 pass** (54 E5 + 14 R10).
  - sha256: `apexstats.py` `07e46e4a…`, `test_apexstats.py` unchanged `0f3495b0…`, `test_apexstats_r10.py` `e7ac44d8…`.
  - All 51 E5 value records are unchanged.

| ID | Function | Defect | Fix |
|---|---|---|---|
| **D1** | `purge_embargo` (`purged_kfold_splits`, `walk_forward_splits`) | The embargo started at the last test SAMPLE, max(test). López de Prado's Snippet 7.3 starts the right-hand train set at maxT1Idx + embargo, i.e. after the test's last LABEL end. The purge already removes everything up to max(t1[test]) = max(test) + H, so **any embargo ≤ H did nothing**. An embargo > H was H bars too short. Example: n = 1000, H = 10, embargo = 5, fold 1: train kept bars 410-414 although the label span ends at 409. I confirmed the snippet's logic against a public reproduction of AFML ch. 7 (`indices[maxT1Idx+mbrg:]`). E5's T21 did not catch this, because its assertion used the same max(test) convention. | embargo window (max t1[test], max t1[test] + embargo]. This is strictly more conservative; T21 still passes. Walk-forward folds (train strictly before test) are unaffected. |
| **D2** | `optimal_block_length` → `block_bootstrap(block=None)`, `bootstrap_mean_ci`, `bootstrap_mean_test` | A constant series (e.g. a trade log whose net P&L values are all equal, or an all-hit indicator) raised `ZeroDivisionError`. | returns block 1 when the variance or the flat-top g0 is 0 |
| **D3** | `first_passage(_at)`, and through it `distance_matched_random_levels` | A window containing a missing (NaN) bar and no observed hit was labelled **0, a silent miss**; the docstring promises censoring for unknown outcomes. `forward_excursion` already gives NaN there, so the two labellers disagreed. | such windows are NaN when censor = True; an observed hit still counts; censor = False keeps the old behaviour |
| **D4** | `calibration_slope` | Perfect separation raised `LinAlgError` (the MLE does not exist). | NaN coefficients and `converged = False`; the normal path also returns `converged = True` (T13 values unchanged) |
| doc | `pbo_cscv` | Identical (or fully tied) configurations give PBO = 1 (every logit is 0, and 0 counts as overfit). | documented; R7 pins it |
| doc | `backtest` | A NaN entry open makes the trade and the whole equity curve NaN from that bar on. | documented in the docstring, with the roll warning |

Test bug (mine, reported):
- R12 as first written also asserted lo ≤ k/n ≤ hi with no tolerance. That assertion is not in the R12 criterion of R10.0.
- It failed by float rounding only (hi = 0.9999999999999998 at k = n = 57; lo = 2.2e-19 at k = 0, n = 1000), and statsmodels gives identical values.
- It now has a 1e-12 tolerance. The pre-registered R12 criterion passed in both runs.

Adversarial tests that found nothing wrong (the library is right here):
- **R1, the most important one:** `backtest` equals an independent loop simulator written from the docstring alone, on 400 random scenarios with 5,030 trades. Exits: stop 1,568, target 1,407, horizon 1,690, forced 265, end of data 100.
  - Every field, the equity and the position match to 1e-9.
  - The scenarios include tick-rounded exact ties with levels, gaps through levels, levels already crossed at the entry open, NaN levels, blocked bars and both same-bar rules.
- **R2:** prefix invariance over 200 scenarios (1,250 trades): truncating the data never changes a closed trade or the earlier equity. This is a direct no-lookahead check of the engine.
- **R7:** PBO is invariant to column order and to positive scaling.
- **R8:** stationary-bootstrap marginals are uniform (chi-square p = 0.50 and 0.70).
- **R9:** the deff estimator gives 0.945 on non-overlapping iid windows (H = 1) and 8.5 on H = 20 overlapping windows of a random walk.
- **R10:** DM is antisymmetric, and loss = 'none' matches the computed squared losses.
- **R11:** DSR decreases in N, and DSR(N = 1) = PSR.

### R10.4 Real-data re-checks (`r10/r10_realdata.py`, `out/r10_realdata.json`, `out/r10_s3_compare.csv`)
- **R10-S2b:** against the data roll bars, 0 of E5's S1 trades span a roll for NQ and for ES. So S2 holds, but for ES it holds by luck: no random position happened to be open across 2025-05-22 00:00.
- **S1 re-run with the corrected ES roll (same signals):** ES 329 trades, mean gross −0.106 pts [−5.63, +5.72] (E5: −0.230 [−5.62, +5.47]). NQ unchanged. PASS.
- **R10-S1b (pre-registered null with side-dependent exits: stop 1 ATR, target 1.5 ATR, H = 10, corrected rolls):**

| | trades | exits stop / target / horizon / forced / end | mean gross pts [95% stationary bootstrap] | mean gross in ATR | verdict |
|---|---|---|---|---|---|
| NQ | 444 | 222 / 149 / 70 / 2 / 1 | +3.30 [−6.58, +13.06] | +0.045 | PASS |
| ES | 453 | 244 / 136 / 70 / 2 / 1 | −0.64 [−2.73, +1.50] | −0.028 | PASS |

- **S1 cannot detect lookahead (illustration, not a test):** NQ, 610 random-side signals, 10-bar hold.
  - Correct fill at open[t+1]: −0.53 [−15.7, +14.3].
  - Forbidden fill at the signal bar's close: −1.10 [−17.1, +14.4].
  - Fill at the signal bar's open: −0.92 [−17.2, +15.0].
  - All three CIs contain 0.
  - A bug that leaks information into the side (side = sign of the future move) gives +140.2 [+115.6, +171.4] and is caught at once.
  - The same pattern holds on ES.
  - S1 therefore only tests that side × return has no bias. It says nothing about fill timing. The engine's timing is established by T22_no_lookahead, R1 and R2.
- **R10-S3b, distance-matched base rates.**
  - E5's version is reproduced to 5e-5 (rounding).
  - (a) With the corrected ES roll, ES p₀ moves by at most 0.010; NQ is unchanged.
  - (b) Also excluding the thin back-month stretches, the ES flip-flop bar, windows touching them and 42 bars of ATR contamination after them (n falls to 5,203-5,674): every cell moves by at most 0.014 (NQ buy H = 20, d = 2: 0.5294 → 0.5153). Every shift is inside E5's bootstrap CI.
  - Headline after (b): a 1-ATR level is reached within 20 bars 0.728-0.756 of the time and within 60 bars 0.844-0.885, against E5's 0.727-0.766 and 0.841-0.889.
  - Side asymmetry after (b): buy-side rates fall slightly and sell-side rates rise. E5's reading (iii), that the side asymmetry is regime drift, stands.
- **R10-deff:** the Bartlett-HAC deff, LRV(y, lags 2H)/var(y), agrees with E5's bootstrap deff: the HAC/bootstrap ratio is 0.86-1.34 (median 1.04) across the 32 cells.
  - E5 data: bootstrap 4.4-27.9, HAC 4.4-26.9.
  - Cleaned data (b): bootstrap 4.5-23.3, HAC 4.4-25.3.
  - E5's "deff 4-28, iid Wilson CIs 2-5× too narrow" is confirmed.

### R10.5 Claims checked against the evidence
| E5 claim | R10 finding |
|---|---|
| 54/54 tests pass; values reproducible | **Confirmed** (run 5 byte-identical; run 6 with fixes 68/68) |
| DSR targets are from the paper, not circular | **Confirmed numerically** by an independent implementation. The PDF could not be re-fetched (Firecrawl 402). |
| PBO ≈ 0.5 on noise, ≈ 0 with one skilled strategy | **Confirmed**. Caveat: identical columns give PBO = 1. |
| Bootstrap anti-conservative at n ≈ 500 (size 0.10, coverage 0.92) | **Confirmed** as measured (AR(1) φ = 0.5 only). It is not a general rate for other dependence structures. |
| DM: use the uniform kernel for h > 1 | **Confirmed** (T7d values reproduced) |
| Design effect 4-28 on overlapping first-passage windows | **Confirmed**, by an independent HAC estimate as well |
| S1: random entries show no edge | **True but uninformative.** It cannot detect timing or lookahead bugs. The rationale text was an overclaim (corrected inline). |
| S2: accounting exact, 0 trades span a roll | Accounting **confirmed**. The roll check used a **wrong ES roll bar**; it still holds by chance against the data roll. |
| S3 base rates 73-77% / 84-89% | **Confirmed within noise.** Cleaned-data values are 73-76% / 84-88%. |
| "No experiment imports apexstats" | **No longer true** (E15). E15's numbers are unaffected by F1-F3 and D1-D4. |
| Roll bars from E2/E10 | **Wrong for ES** (R10.2) |
| `hit_rate_by_distance` uses block ≥ max(automatic, 2H) | **Inaccurate**: the default is 2H (corrected inline) |
| Splitters implement López de Prado purging and embargo | Purging **confirmed**. Embargo **was wrong** (D1, fixed). |

### R10.6 Verdict
**CONFIRMED WITH CORRECTIONS.**
- The library's core numerics are right and reproducible. E5's caveats about the bootstrap, Diebold-Mariano and the design effect stand.
- The backtest engine passed an independent re-implementation (R1) and a prefix-invariance test (R2), which are stronger evidence than E5's own checks.
- R10 found and fixed four real defects:
  - D1, a no-op embargo in the purged splitters;
  - D2, a crash on constant series in the automatic block length;
  - D3, NaN bars labelled as misses in first passage;
  - D4, a crash under separation in the calibration slope.
- R10 found one data error that E5 inherited: the ES roll is on 2025-05-22 00:00, not 2025-06-08 22:00, and there are thin back-month stretches and an interleaved ES bar.
- R10 also found two overclaims: what S1 can detect, and "no experiment imports the library".
- None of this changes a published APEX number. The ES roll error moves E5's descriptive S3 rates by at most 0.014.
- Experiments that still use the calendar roll list for ES should check the roll and thin-stretch handling.

### R10.7 Files added by R10
- `apex/validation/python/test_apexstats_r10.py`: R1-R12, 14 test functions.
- `apex/validation/python/experiments/E5_statslib/r10/r10_realdata.py`: S2b, S1b, S1-power illustration, S3b, HAC deff, independent DSR.
- `apex/validation/python/experiments/E5_statslib/out/` (git-ignored):
  - `pytest_r10_before_fixes.txt`, `pytest_run6_r10.txt`, `r10_test_values.json`;
  - `r10_realdata.json`, `r10_realdata_stdout.txt`, `r10_s3_compare.csv`, `r10_smoke_rerun_stdout.txt`.
