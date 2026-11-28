# K2_information_theory: pre-registration (frozen before any outcome was computed)

Written 2026-11-28, after reading data formats only (columns, row counts, date ranges). No feature or
outcome of this study had been computed on market data when this file was hashed. The SHA-256 and a UTC
timestamp are stored in `out/prereg.sha256`. Any later change is listed under "Deviations" in the
knowledge-base document (`apex/APEX_KNOWLEDGE_BASE/18_INFORMATION_THEORY/INFORMATION_THEORY.md`, section I).

Prior expectation (written down before testing; a null result is acceptable):
- Rolling entropy and complexity features of returns are close to their iid values almost everywhere.
- What variation they have is mostly explained by realised volatility, intraday seasonality, price
  discreteness (ties) and short-lag autocorrelation (bid-ask bounce). Calcagnile, Corsi & Marmi (2016)
  attribute about 62% of the regularity in symbolised high-frequency returns to volatility.
- Expected result: no robust out-of-sample increment over realised volatility and the efficiency ratio,
  for either magnitude or direction.

## Q1. Do rolling permutation entropy, sample entropy or Lempel-Ziv complexity add out-of-sample information about the next-H move, beyond realised volatility and the efficiency ratio?

### Data (11 datasets, 4 families)

| Family | Datasets | Notes |
|---|---|---|
| F1_btc | BTC_1h; BTC_4h (resampled, UTC) | spot, 2016-01 → 2025-01 |
| F2_nqlong | NQ_L5m, NQ_L15m, NQ_L1h | resampled from the 2022-12 → 2025-12 NQ 1-min file. Shifted −1 min to the bar-open time, as in E2/E9 |
| F3_cme26_5m | ES_5m, YM_5m, RTY_5m | from the 2026-01-20 → 2026-04-15 1-min files. Panama-adjusted at the 2026-03-15 roll |
| F4_cme_1h | ES_1h, YM_1h, RTY_1h | 2025-03 → 2026-04. Panama-adjusted at the four E2/E9 roll bars |

Excluded:
- GC: two contract months interleaved, per the E4/E3 data checks.
- CL: 7-23-day holes in the 1h file.
- The NQ 2026 CME files: duplicate the F2 instrument.

Warm-up: the first 600 bars of every dataset are dropped.

### Features (at the close of bar t, from bars ≤ t only)

r_t = ln C_t − ln C_{t−1}. W = 120.

Entropy block (the tested additions):
- **pe3**: normalised permutation entropy (Bandt-Pompe) of r over the last W returns.
  - Embedding m = 3, delay τ = 1. Only patterns lying fully inside the window are used (118 patterns).
  - Ties are ordered by occurrence.
- **sampen**: sample entropy of r over the last W returns, with m = 2 and r = 0.2 × SD(window).
  - It is NaN if A = 0 or B = 0. Those rows are dropped from the models that use it.
- **lz**: Lempel-Ziv 1976 complexity of the window's returns, binarised as 1{r_i > window median}.
  - Normalised as c·log2(W)/W.
- Secondary single additions:
  - **pe4**: m = 4 over 2W = 240 returns;
  - **ordpers**: share of monotone m = 3 patterns minus 1/3 (exploratory).

Baseline B1 (realised volatility and efficiency ratio):
- Magnitude models: lrv5, lrv20, lrv120, er20, er120.
  - lrv_w = ln √(mean r² over w bars).
  - er_w = |C_t − C_{t−w}| / Σ|ΔC| over the same w bars.
- Direction models: ser20, ser120 (signed efficiency ratio), mom20 = ln(C_t/C_{t−20}) / (RV20·√20), plus lrv20.

Baseline B2 (stronger, secondary): B1 plus
- **tod**: train-sample mean of ln|r| by time-of-day bucket. Buckets are 30 min for 5m/15m, 60 min for 1h and 240 min for 4h.
- **lpark20**: log Parkinson volatility over 20 bars.
- **lrvol**: ln((V + 1) / (mean V over 120 + 1)).

### Outcomes

Horizons: H = 20 bars (primary) and H = 5 (secondary). R_H = ln C_{t+H} − ln C_t.
- **M1 big move** (binary, primary magnitude target): 1{|R_H| > median of |R_H| over the training rows}.
- **M2 forward realised volatility** (continuous, secondary magnitude target): ln √(Σ_{j=1..H} r²_{t+j}).
- **D1 direction** (binary, primary direction target): 1{R_H > 0}. Rows with R_H = 0 are dropped.

### Split and models

Split:
- Chronological. Train = [600, cut − H), test = [cut, n − H), with cut = 600 + ⌊0.6·(n − 600)⌋.
- Only rows with all features defined are used.

Model:
- Logistic regression on train-standardised features, L2 with C = 10⁴ (effectively unpenalised), lbfgs.
- M2 uses OLS.

Model pairs:
- Primary: B1 vs B1 + {pe3, sampen, lz}.
- For direction, the augmented model also gets the products pe3·ser20, sampen·ser20 and lz·ser20, because an unsigned feature can only matter for direction through an interaction with a signed one.
- Secondary:
  - B1 + each single feature (pe3, pe4, sampen, lz, ordpers);
  - B2 vs B2 + block;
  - a fixed-hyperparameter gradient-boosting check for the primary pair:
    - `HistGradientBoostingClassifier`, max_iter 200, learning_rate 0.05, max_leaf_nodes 15, min_samples_leaf 200, l2 1.0, no early stopping, random_state 0.

### Statistics

Per test observation, d_t = loss(augmented) − loss(baseline). This is the log-loss for M1/D1 and the squared error for M2.

Reported per dataset:
- mean d;
- the relative change 100·mean(d)/mean(loss_base);
- a 95% CI from a circular moving-block bootstrap of d_t, with block = max(2H, bars per session) and 2,000 reps;
- p = 2·min(share of bootstrap means ≥ 0, share ≤ 0), floored at 1/2000.

The OOS information gain in nats per observation is −mean(d).

### Pass criteria (Q1, per target and horizon)

"Entropy adds OOS information" requires all of:
- (a) mean d < 0 with CI upper bound < 0 in at least one dataset in each of at least 3 of the 4 families;
- (b) no more than one dataset with a CI lower bound > 0 (a significant deterioration);
- (c) median relative improvement across the 11 datasets ≥ 0.25%;
- (d) Benjamini-Hochberg at q = 0.10 over all Q1 tests (primary and secondary) is passed by the datasets counted in (a).

"Useful for APEX" additionally requires (a)-(c) to hold against B2.

### MI part of Q1

On the test segment, thinned to every H-th row (non-overlapping outcomes):
- MI(entropy feature; |R_H|) and MI(entropy feature; D1). Estimators:
  - KSG I(1) with k = 5 on copula (rank) transformed variables for continuous outcomes;
  - Ross (2014) with k = 5 for binary outcomes.
- Null: 200 circular shifts of the outcome, each at least 10% of n. Reported as excess MI = MI − mean(null) and p = (1 + #null ≥ obs)/(201).
- Conditional MI I(entropy; |R_H| | lrv20, lrv120, er20):
  - KSG-CMI (Frenzel-Pompe form) with k = 5 on copula variables;
  - null by Runge (2018) local permutation (k_perm = 5, 200 permutations).
  - Caveat: serial dependence is reduced, not removed, by the thinning.

## Q2. Model-free ranking of candidate APEX features by MI with the forward outcome, compared with correlation rankings

Candidates (the same causal definitions as above):
- volatility: lrv5, lrv20, lrv120, vratio = lrv5 − lrv120, latr_ratio = ln(ATR14/ATR200), lpark20;
- efficiency and momentum: er20, er120, ser20, ser120, mom20, rsi14c = RSI14 − 50, dist20 = (C − EMA20)/ATR14;
- range and bar shape: rangepos (position in the 20-bar range), lrvol, body = |C − O|/(H − L), disp = |C − O|/ATR14;
- one-bar surprise: zabs = |r_t|/RV20_{t−1}, and surprise = Gaussian surprisal of r_t at the scale RV20_{t−1} (a monotone function of zabs);
- DOL geometry (E9 A2 swing levels, pivot 3): dup, ddn and dol = (ddn − dup)/(ddn + dup);
- entropy: pe3, pe4, sampen, lz, ordpers;
- tod (train-estimated).

Outcomes: |R_H| (magnitude), D1 (direction) and R_H (signed, to show that MI with the signed return is not directional information). H = 20 primary, H = 5 secondary.

Method:
- Data: the test segment, thinned every H rows.
- Estimators as in the MI part of Q1. Null: 100 circular shifts for every feature × outcome.
- Comparison measures on the same rows:
  - Spearman ρ and Pearson r;
  - the MI-implied correlation ρ_I = √(1 − exp(−2·max(excess MI, 0))).
- Ranking stability: Kendall τ between the IS (train-segment, thinned) and OOS MI vectors over features.
- Agreement with correlation: Kendall τ between the OOS MI ranking and the |Spearman| ranking.
- Reported by dataset and as the median across datasets.

No pass/fail on Q2. It is a descriptive ranking. A feature is called "informative" when its excess MI has p < 0.01 in ≥ 6 of 11 datasets and its sign-free ranking is stable (IS/OOS τ reported).

## Number of variants (declared)

- Q1: 3 targets × 2 H × 11 datasets × (1 primary + 5 single + 1 B2 + 1 GBM) = 528 tests.
- Q1-MI: 5 entropy features × 2 outcomes × 2 H × 11 datasets, plus the CMI for 3 features.
- Q2: about 26 features × 3 outcomes × 2 H × 11 datasets (descriptive).

Everything is reported; nothing is dropped for its result.
