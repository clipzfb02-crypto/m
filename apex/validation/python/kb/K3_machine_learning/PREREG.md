# K3 machine learning: pre-registration (frozen)

Role R7 (ML theorist), key `K3_machine_learning`. Written 2026-11-30 ~10:06 UTC, before any K3 test was coded or run.
Its SHA-256 is stored in `out/prereg.sha256` with a UTC timestamp before the first outcome run. Deviations go in the
report (`apex/APEX_KNOWLEDGE_BASE/19_MACHINE_LEARNING/MACHINE_LEARNING.md`), with both versions.

Disclosure: before writing this file I had read E15's pre-registration and its *interim* output `out/tables.md`
(9 of 12 datasets, target (a) H = 20 / 60). That informs prediction P2.1 (a reproduction check). No K3 outcome had
been computed. E15 is not duplicated: K3 adds (i) leakage-trap magnitudes, (ii) the Pine-deployable *online* forms
on E15's own rows, (iii) numeric fidelity of the Pine inference forms, (iv) Pine prototypes run offline.

Python: `$SP/venv_K3_machine_learning` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, lightgbm 4.7.0,
hmmlearn 0.3.3). All runs under `nice -n 10`, OMP_NUM_THREADS = 2.

---

## T0. Mathematical and numerical fidelity checks (no market outcome involved)

Pass = every listed tolerance met.

1. Logistic regression: analytic gradient and Hessian of the mean log loss vs central finite differences (rel. err ≤ 1e-6);
   a Pine-style scalar evaluation of exported coefficients (sequential float64 sums, the same order as a Pine loop)
   vs `predict_proba` (max abs diff ≤ 1e-12).
2. Tree export: a generator turns a fitted sklearn `DecisionTreeClassifier` (depth 3 and depth 6) into nested `if`
   code (Python and Pine v6 text). The Python form must reproduce `predict_proba` on every row (0 mismatches).
3. HMM forward filter (K = 2, 3; Gaussian emissions): the scaled forward recursion equals brute-force enumeration over
   all K^T paths for T = 8 (max abs diff ≤ 1e-12); its log-likelihood equals `hmmlearn.score` (≤ 1e-8 relative);
   the unscaled recursion underflows (report the first T at which α_t = 0 in float64); filtered ≠ smoothed (report
   the max abs difference on real data).
4. GMM posterior (responsibilities) by Bayes' rule = `GaussianMixture.predict_proba` (≤ 1e-10); PCA projection by an
   exported loading matrix = `PCA.transform` (≤ 1e-10).
5. Naive Bayes double counting: Gaussian NB on [x] vs on [x, x] (exact duplicate) on simulated data with a known
   logistic truth. Prediction: the duplicate doubles the log-odds slope (ratio 2.00 ± 0.05) and the calibration slope
   of the duplicated model falls to about 0.5.
6. Online SGD logistic, Pine form (delayed labels through a FIFO queue) = a vectorised numpy reference (≤ 1e-12).

## T1. Leakage-trap magnitudes on real bars

**Data** (apexdata, `clean=True`; `adjust='panama'` where the catalog has confirmed rolls):
NQL 1h (2022-12-26 → 2025-12-12), ES 1h (2025-03-21 → 2026-04-15), CL 1h (2025-06-01 → 2026-04-15),
BTC 1h (2017-01-01 → end of file), NQL 5m (2024-06-01 → end). Five datasets. Bars are taken in sequence after
dropping flagged bars (a known approximation: windows can span a dropped bar).

**Rows:** every bar t ≥ 600 with t + 20 inside the data (stride 1). Session day: CME = ET date of (bar open + 6 h),
BTC = UTC date.

**Base features** (close of bar t, bars ≤ t only; A = Wilder ATR14; E_k = EMA(close, k)):
ret1 = (C_t − C_{t−1})/A; ret5, ret20 likewise; ema20d = (C − E20)/A; ema100d = (C − E100)/A; rsi = RSI14 − 50;
lvr = ln(ATR14/ATR100); rng = (H − L)/A; hi50d = (max H_{t−49..t} − C)/A; lo50d = (C − min L_{t−49..t})/A;
ser20 = (C_t − C_{t−20})/Σ_{j=t−19..t}|C_j − C_{j−1}|; rvol = ln((V+1)/(SMA(V,100)+1)); hs, hc = sin/cos(2π·UTC hour/24).

**Targets (H = 20):** D = 1{C_{t+20} > C_t} (ties dropped). V = 1{Σ_{j=t+1..t+20} r_j² > median over bars t−499..t of
the trailing sum Σ_{j=s−19..s} r_j²} (r = log return; the threshold uses only data ≤ t).

**Models (fixed, nothing tuned):** GBM = HistGradientBoostingClassifier(max_iter 200, learning_rate 0.05,
max_leaf_nodes 15, min_samples_leaf 200, l2_regularization 1.0, early_stopping False, random_state 0);
LR = training-fold standardisation + LogisticRegression(C = 1.0, L2).

**CLEAN protocol:** T0 = floor(0.7·n) on bar index. Train = rows with t + 20 < T0; Test = rows with t ≥ T0 + 20.
Metrics on Test: AUC; ΔLL% vs CLIM (training base rate) = 100·(LL_clim − LL)/LL_clim.

**Traps** (each compared with its clean counterpart on the same Test rows; inflation = AUC_leaky − AUC_clean,
paired day-block bootstrap 95% CI, 1,000 reps, block = ceil(20 / bars-per-day) + 1 days):

- **L1 cross-validation protocol** (rows of target D, all rows): SHUF = 5-fold KFold(shuffle, seed 0);
  BLK = 5 contiguous folds, no purge; PBLK = 5 contiguous folds, training rows with t within 20 bars of the test
  fold (either side) removed. Reported: mean AUC over folds. Inflation = SHUF − PBLK (and BLK − PBLK).
- **L2 centred pivot:** leaky piv(t) = +1 if L_t = min L_{t−5..t+5}, −1 if H_t = max H_{t−5..t+5} (0 if both or
  neither). Clean: the same flag for bar t−5, known at t. Model = base + flag.
- **L3 HTF look-ahead** (the `request.security(…, lookahead_on)` without `[1]` trap): leaky = the *current* session
  day's final high, low, close, open: dpos = (C_t − dayL)/(dayH − dayL), dret = (dayC − dayO)/A. Clean = the previous
  completed day's dpos (C_t vs its range) and dret. Model = base + 2 features.
- **L4 HMM smoothing:** 2-state GaussianHMM (diag covariance, n_iter 100, seed 0) on [r_t, ln((H−L)/C)] standardised
  with training statistics, fitted on bars < T0. Features: filtered P(high-variance state) (forward pass only) =
  clean; smoothed (forward-backward over the whole series, `predict_proba`) = leaky; filtered from an HMM fitted on
  all bars = parameter leak. Model = base + the probability. Targets D and V.
- **L5 full-sample normalisation:** leaky = percentile rank of C_t among all closes of the dataset; clean = rank
  among C_{t−499..t}. Model = base + rank. L5b (LR only): standardisation fitted on train + test vs train only.
- **L6 selection leak:** 200 iid N(0,1) noise columns (seed 0). Select the 10 with the largest |corr(x, y_D)| on ALL
  rows (leaky) or on training rows only (clean). Model = those 10 columns only.
- **L7 test-set reuse:** chronological 60/20/20 split (train / test1 / test2, 20-bar purge at each boundary). 50 GBM
  variants (seed 0): a random subset of 3-8 base features, max_leaf_nodes ∈ {7, 15, 31}, learning_rate ∈ {0.03,
  0.05, 0.1}, min_samples_leaf ∈ {50, 200, 500}. Pick the best test1 AUC. Inflation = its test1 AUC − its test2 AUC.
  Also reported: the median test2 AUC of all 50.
- **L8 no purge / embargo:** train = rows with t < T0 (labels run into the test period), test = t ≥ T0. vs CLEAN.
- **L9 decision-time misalignment:** label measured from the open of bar t, y = 1{C_{t+20} > O_t}, with the same
  close-of-t features. Clean: y = 1{C_{t+20} > O_{t+1}}.

**Predictions:**
- P1.0 CLEAN target D: AUC ∈ [0.47, 0.53] and ΔLL% ≤ +0.5 for both models on 5/5 datasets.
- P1.1 SHUF − PBLK ≥ 0.02 AUC for GBM on ≥ 4/5; for LR < 0.01 on ≥ 4/5.
- P1.2 L2 inflation ≥ 0.03 (both models) on 5/5.
- P1.3 L3 inflation ≥ 0.10 on 5/5.
- P1.4 L4 target D: smoothed − filtered < 0.01 on ≥ 4/5. Target V: clean AUC ≥ 0.60 on ≥ 4/5 and smoothed − filtered
  ≥ 0.01 on ≥ 3/5. Parameter leak |Δ| < 0.005 on ≥ 4/5.
- P1.5 L5 inflation ≥ 0.02 on ≥ 3/5.
- P1.6 L6 leaky AUC ≥ 0.52 (LR) on ≥ 4/5; clean |AUC − 0.5| < 0.015 on ≥ 4/5.
- P1.7 L7 inflation ≥ 0.01 on ≥ 4/5.
- P1.8 L8 |inflation| < 0.005 on 5/5.
- P1.9 L9 inflation ≥ 0.02 on 5/5.

## T2. Pine-deployable online learners on E15's rows (target (a) touch within 20 bars; secondary (b))

**Data:** E15 `out/rows15_<ds>.pkl` (read only), every dataset present when T2 runs (list reported). Rows ordered by
decision bar t. A row's label becomes usable at bar t + 20 (no early release on touch, which would bias updates
toward positives). Test rows = E15's `test` flag (untouched final 25%).

**Models, target a20** (15 features = E15's LR15 set, including hz):
- HEUR1: logistic on hz fitted on the Dev rows (near-unpenalised, C = 1e6). Benchmark.
- LR15F: Dev standardisation + logistic L2 C = 1, fitted on Dev rows, frozen (the deployment protocol).
- SGD-W: starts at LR15F; AdaGrad online updates (η0 = 0.02, accumulator start 1.0, L2 λ = 1e-4 toward the start
  weights) on every non-Dev row once its label is usable.
- SGD-0 (pure Pine, nothing trained offline): w = 0 at the first row of the dataset; causal running (Welford)
  standardisation; AdaGrad η0 = 0.05, accumulator start 1.0, L2 λ = 1e-4 toward 0; all 15 features.
- SGD-0H: as SGD-0 but with offset hz: logit p = hz + wᵀ[1, x] (starts at HEUR0, the engine's driftless PoT).
- KNN-B, B ∈ {250, 1000, 4000, 16000}, k = round(√B): Euclidean distance on running-standardised features over the
  last B usable rows; p = (Σ y_nn + 1)/(k + 2).

**Target b20** (E15 (b) features, no hz): CLIM (Dev base rate) benchmark; SGD-0; KNN-1000.

**Metrics:** Test LL, ΔLL% vs the benchmark, paired day-block bootstrap CI (1,000 reps, block = ceil(20/bpd) + 1
days), AUC, calibration slope. Probabilities clipped to [0.005, 0.995]. Per-row operation counts are reported for the
Pine cost model.

**Predictions:**
- P2.1 Reproduction: my HEUR1 Test LL matches E15's within 0.001 and my LR15F ΔLL% vs HEUR1 matches E15's LR15 within
  0.3 pp on every dataset that E15 reports.
- P2.2 SGD-W vs LR15F: |ΔLL| ≤ 0.5% of LL on ≥ 80% of datasets (continuing to learn online adds nothing material).
- P2.3 SGD-0 is below LR15F (ΔLL vs HEUR1) on ≥ 70% of datasets.
- P2.4 SGD-0H ≥ SGD-0 on ≥ 60% of datasets.
- P2.5 KNN: ΔLL vs HEUR1 increases with B (KNN-16000 > KNN-250) on ≥ 70% of datasets; every KNN-B is below LR15F on
  ≥ 80%; KNN-250 is negative on ≥ 80%.
- P2.6 Target b20: no online learner beats CLIM with bootstrap p < 0.05 on more than 1 dataset.

## T3. Pine v6 prototypes, run offline (not production code)

Five scripts in `pine/`: fixed-coefficient logistic, a depth-3 tree as nested `if`s, kNN over a ring buffer with
delayed labels, online SGD logistic with a delayed-label FIFO, and a 2-state HMM forward filter with fixed
parameters. Parameters are fitted in Python on the first 70% of NQ 1h (`amt_data/cme/NQ`, 6,271 bars) and pasted as
constants. Pass:
- `validate.cjs`: 0 errors;
- PineTS 0.13.1 run on the full file without runtime error;
- parity with an independent Python reference on every bar: floats rel. err ≤ 1e-9 (abs ≤ 1e-12 near 0), na
  coincide;
- prefix (no-repaint) test identical at the default 6 cuts.
PineTS wall time for the kNN at B ∈ {250, 1000, 4000} is reported as a relative cost proxy only (PineTS is not
TradingView; TradingView's limits cannot be measured here).
