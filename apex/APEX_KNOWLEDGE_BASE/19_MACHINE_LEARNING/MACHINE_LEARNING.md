# 19 · Machine learning: theory, evidence and what Pine v6 can honestly run (K3)

Role: R7 machine-learning theorist. Key: `K3_machine_learning`. Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md`,
Part X (18, 18.1, 18.2), Part I 1.3, Part XIII, Part XXIII 31.1, Part XXVII.
Code and outputs: `apex/validation/python/kb/K3_machine_learning/` (`PREREG.md`, `k3lib.py`, `t0*.py`-`t3*.py`,
`t_summary.py`, `pine/*.pine`, `out/`). Python: `$SP/venv_K3_machine_learning` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1,
scikit-learn 1.9.1, lightgbm 4.7.0, hmmlearn 0.3.3). `$SP` = the session scratchpad.

Status (2026-11-30): **complete**, except two T1 L7 cells (BTC_1h, NQL_5m) that were still running when this was
written (§8.2, §10). *(R10, 2026-12-10: those two cells were completed by the red team with unchanged code; every
value the logs had printed was reproduced exactly. The T1 tables below are regenerated from five JSON files. All R10
changes are listed in "Red-team review (R10)" at the end.)*
- The pre-registration (`PREREG.md`) was frozen at 2026-11-30T10:06:46Z (SHA-256 `b295ff35…aaf3`, re-checked unchanged)
  before any K3 outcome was computed.
- The first attempt stopped at the usage limit after T0, T2 and three of the five T1 datasets. The resume re-ran the two
  interrupted T1 datasets with unchanged code and ran T3. The deterministic re-run reproduced the logged values of the
  interrupted run to the last printed digit (for example BTC_1h L2: GBM 0.5094 → 0.5459, LR 0.5031 → 0.5457, both runs).
- Deviations are listed in §8.4.

Relationship to other work (nothing here duplicates it):
- **E15** (`apex/research/experiments/E15_ml_models.md`) is the empirical ML-versus-heuristics experiment: 12 datasets,
  three targets, walk-forward folds and a deployment rule. K3 cites its results and adds four things:
  - (i) leakage-trap magnitudes on real bars (T1);
  - (ii) the Pine-deployable *online* learners, scored on E15's own decision rows (T2);
  - (iii) numerical fidelity of every Pine inference form (T0);
  - (iv) five Pine v6 prototypes, run offline bar by bar against Python references (T3).
- The calibration and online-learning study (`calib_ml.final.md`) and the knowledge atlas (`MARKET_KNOWLEDGE_BASE/13`
  and `/18`) are cited where used.
- Related experiments: E3 (DOL factors), E4 (regime and calibration), E9 (momentum redundancy), E16 (setups).

Tags used throughout:
- **Evidence level** (spec 1.3): **L1** observed, **L2** derived measurement, **L3** objectively defined event,
  **L4** model interpretation, **L5** discretionary hypothesis (never presented as fact).
- **Source type:** [PR] peer-reviewed, [OD] official documentation, [ED] educational/textbook, [PH] practitioner
  hypothesis or practitioner write-up, [WP] working paper/preprint.
- **Verification:** "verified here" = I opened the paper page, abstract or text in this session; "study-verified" = a
  project study report records having read it; "from knowledge" = standard reference not re-opened (its numbers are
  not quoted); "unverified" = could not be checked.

---

## 0. Answer first

**Every output of a machine-learning model is L4 (a model interpretation).** Nothing a model emits is an observation.

1. **No ML model is justified for deployment in APEX on current evidence.** This is E15's verdict, and K3 extends it to
   the online learners that Pine could actually run:
   - A pure on-chart learner, starting from zero with no offline training (AdaGrad logistic with a 20-bar delayed
     label), reaches a median ΔLL of **+3.84 %** against the recalibrated driftless touch heuristic HEUR1 on 12 datasets.
     The frozen offline logistic LR15F reaches **+4.85 %**. (E15's own significance count for LR15 vs HEUR1 is 7/12,
     exactly its threshold: a marginal pass, E15 R10.7.)
   - Neither beats E15's non-ML heuristic HEUR2 (6 slopes; with the intercept, 7 fitted coefficients plus 5 spline
     knots, E15 R10.7): LR15 3/12 datasets on Test, −0.32 % median over the 47 walk-forward folds.
   - Continuing to learn on-chart after a good offline fit (SGD-W) made the forecast **worse** than freezing it on 9
     of 12 datasets (median +2.68 % vs +4.85 %).
2. **No learner tested here learned direction from bars at H = 20.** Of 36 model × dataset cells (frozen logistic,
   on-chart SGD, kNN), 0 beat climatology with p < 0.05. Significantly *worse* than climatology (p < 0.05): kNN on 10 of
   12 datasets, the frozen logistic LR15F on 7 of 12, SGD-0 on 4 of 12 (R10 count from `out/t2_*.json`). This is a
   result for these learners, features and datasets (L2 measurement), not a proof that direction is unlearnable.
3. **What Pine can genuinely run.** Five prototypes pass the static `pinescript-v6-validator` (an npm linter, **not**
   TradingView's compiler, which could not be run here), run in the PineTS emulator,
   match independent Python references bar by bar and pass a 6-cut no-repaint prefix test (T3):
   - a fixed-coefficient logistic;
   - a tree exported as nested `if`s;
   - kNN over a bounded, label-delayed buffer;
   - an online AdaGrad logistic;
   - a 2-state HMM forward filter with fixed parameters.

   "Can run" is not "should run". The kNN cost grows roughly linearly in the buffer size (PineTS wall time 16 s → 53 s →
   175 s for B = 250 → 1,000 → 4,000 on 6,271 bars on a heavily loaded machine; 5.6 s → 13.6 s → 38.6 s in the R10
   re-run under lighter load, so only the growth with B is meaningful). A kNN needs **B ≈ 16,000** before it stops
   losing to the heuristic.
4. **In these tests, leakage produced far more apparent skill than any honest model.** Measured on real data (T1);
   that this is the *dominant* way ML "works" on bars in general is an inference (L4), not something measured here:
   - an HTF look-ahead (`lookahead_on` without `[1]`) lifts direction AUC from about 0.49-0.58 to **0.66-0.88**
     (0.83-0.88 on the four 1 h sets);
   - shuffled k-fold CV lifts the GBM's AUC by 0.05-0.19 over purged blocked CV;
   - measuring the label from the decision bar's *open* instead of the next open adds 0.04-0.09 AUC;
   - a centred pivot flag adds 0.00-0.05 AUC;
   - choosing the best of 50 GBM variants on one test block inflates it by 0.02-0.04 on 5/5 datasets (registered
     statistic). Netting out the change in the *median* variant between the two periods gives 0.008-0.049 (R10
     diagnostic, §6 F).

   An honest clean model scores AUC ≈ 0.49-0.57 for 20-bar direction, and its log loss is usually *worse* than
   climatology.
5. **The literature agrees once you read the effect sizes.**
   - The landmark cross-sectional result: Gu, Kelly & Xiu, monthly stock-level out-of-sample R² **0.33-0.40 %** [PR,
     verified here]. Its profits concentrate in microcaps, distressed stocks and high-volatility episodes, and shrink
     after costs [PR, Avramov, Cheng & Metzker 2023, verified here].
   - It should not be expected to transfer to single-instrument intraday futures (§5 F). The breadth, sample size,
     feature economics and limits-to-arbitrage that make it work are all absent. This is a reasoned argument (L4),
     **not tested here**; the arithmetic parts (breadth, independent labels) were recomputed by R10.
6. **What to use instead:**
   - frozen, offline-fitted, few-parameter calibration maps (E15 HEUR2, E4 surfaces), labelled as heuristics
     (Prohibition 5);
   - at most a gated, 2-parameter online Platt map for protection (`calib_ml` CAL-4);
   - a prequential on-chart *monitor* (§7) rather than an on-chart *learner*.

| Method (spec 18) | Pine inference | Pine training | Overfit risk on bars | Our evidence | Decision | Module |
|---|---|---|---|---|---|---|
| Linear / logistic | yes, O(F) | online SGD yes (T2/T3) | low-moderate | LR15 > HEUR1 (marginal: 7/12 significant, E15 R10.7), not > HEUR2 (E15); SGD-0 ≈ LR15 (T2) | RESEARCH-ONLY (frozen-logit form INCLUDE-OPTIONAL as a calibration map only, §9) | 21 |
| Decision tree | yes, nested `if` (T3) | no | high (unpruned) | TREE 3/12 vs HEUR1 (E15) | RESEARCH-ONLY | — |
| Random forest | tiny only (token limit) | no | moderate | not tested here | RESEARCH-ONLY | — |
| GBM / XGBoost / LightGBM / CatBoost | small ensembles only | no | high | GBM 3/12 vs HEUR1, worst on direction (E15); CatBoost/XGBoost not tested | RESEARCH-ONLY | — |
| SVM | linear yes; RBF = kNN cost | no | moderate | not tested | EXCLUDE | — |
| kNN | yes, O(B·F) per bar | buffer = "training" | high at small k | KNN-250 −33 %, KNN-16000 +1 % (T2) | EXCLUDE | — |
| Naive Bayes | yes | counts yes | double counting (T0) | not tested on markets here | EXCLUDE (as a combiner) | — |
| HMM | forward filter yes (T3) | EM no | moderate (label switching) | regimes = "quiet vs one big bar" (E15); +0.01 % | RESEARCH-ONLY | 16 (no) |
| GMM | yes | no | moderate | not tested | RESEARCH-ONLY | — |
| Clustering (k-means) | yes (fixed centroids) | no | moderate | not tested | RESEARCH-ONLY | — |
| PCA | yes (fixed loadings) | `matrix.eigenvectors` exists | low | E9: 22 momentum features ≈ 2.6 dims | INCLUDE-OPTIONAL (offline diagnostic; redundancy audit) | 15 (offline) |
| Autoencoder | small forward pass | no | high | not tested | EXCLUDE | — |
| MLP | small forward pass | no | high | not tested here | EXCLUDE | — |
| RNN / LSTM / GRU | tiny cells | no | very high | not tested; literature edge decays | EXCLUDE | — |
| TCN | small | no | very high | not tested | EXCLUDE | — |
| Transformer | impractical | no | very high | not tested; linear beats it on generic TS (Zeng et al.) | EXCLUDE | — |
| Reinforcement learning | tabular only | tabular only | extreme | not tested | EXCLUDE | — |
| On-chart prequential monitor (not a learner) | yes | n/a | none (it measures) | §7 | INCLUDE-CORE | 21, 26 |

---

## 1. Scope and method of this document

- **Spec Part X 18** asks for the eight attributes of each of 23 methods:
  - mathematical basis;
  - data requirements;
  - complexity;
  - interpretability;
  - overfitting risk;
  - temporal-validation needs;
  - inference requirements;
  - deployment limits.

  They are in §3, grouped into seven families, each written with the A-K template, with an eight-attribute table per
  family. §0 gives the decision for every method in one table.
- **Spec 18.1** (feature engineering, "prevent leakage"): §6A maps each of the 16 candidate features the spec lists
  to its causal definition, earliest valid bar, leak trap and evidence (added by R10; the first version had no such map).
- **Spec 18.2** separates training from deployment. §4 covers what Pine v6 can execute, with five prototypes tested
  offline (T3). §7 is the deployment protocol.
- **Literature effect sizes and the replication crisis:** §5. **Leakage traps:** §6, with measured magnitudes.
- **Every claim that the data could test was tested,** under the frozen pre-registration (§8). Claims that could not
  be tested say "not tested here".
- **What this document is not:**
  - It does not re-run E15. Its numbers are quoted with section references.
  - It does not touch production code.
  - It does not recommend a model because it is sophisticated. Prohibition 25: never let the desire for a complicated
    indicator override the evidence.

---

## 2. Foundations common to every method: statistical learning on market bars

### A. Concept
Supervised ML estimates a function f(x) ≈ E[y | x] or P(y = 1 | x) from labelled examples. Each example pairs features
x_t, computed at decision time t, with a label y_t that resolves later, at t + H. Unsupervised ML (clustering, PCA,
GMM, autoencoders) estimates the structure of p(x) alone. Reinforcement learning estimates a policy that maximises
expected cumulative reward.

On bars:
- the features are L2 (derived measurements) or L3 (event flags);
- the labels are L2/L3 (a future return sign, a first-passage touch);
- the model output is always **L4**.

### B. Foundation
- Statistical learning theory: the bias-variance decomposition, regularisation and empirical risk minimisation
  (Hastie, Tibshirani & Friedman, *Elements of Statistical Learning*, 2nd ed. 2009 [ED, from knowledge]).
- Proper scoring rules (Gneiting & Raftery 2007, JASA [PR, study-verified in `calib_ml` §6]).
- Financial ML practice (López de Prado 2018, *Advances in Financial Machine Learning* [ED, study-verified at the
  chapter level]; López de Prado 2018, "The 10 Reasons Most Machine Learning Funds Fail", JPM 44(6) [PR, abstract and
  text verified here]):
  > "the low signal-to-noise ratio that characterizes finance, all but ensures that careless users will produce false
  > discoveries at an ever-greater speed."

### C. Mechanism: why ML might matter, and why it usually does not here
ML helps when three conditions hold together:
- (a) the conditional distribution p(y | x) has learnable structure;
- (b) that structure is stable between training and use;
- (c) there are enough *independent* labels to separate structure from noise.

On liquid futures bars:
- (a) is weak for direction (E1, E9, E15: no feature set beats a coin flip at 20-60 bars);
- (a) is moderate for touch and volatility targets. Distance-to-level and volatility clustering are real, but a
  formula with 2 to 7 fitted coefficients already captures them (E3, E4, E15; HEUR2 also fixes 5 spline knots);
- (b) is threatened by regime change and contract rolls;
- (c) is far smaller than the row count suggests (D3 below).

### D. Mathematics

**D1. Risk and proper scoring.**
- The model minimises the empirical log loss
  LL = −(1/n) Σ [y_t ln p̂_t + (1 − y_t) ln(1 − p̂_t)].
- Log loss is strictly proper: its expectation is minimised only by the true conditional probability. It is therefore
  the primary metric for every probability claim, as in E15 and T2.
- Skill against a benchmark is ΔLL% = 100·(LL_bench − LL_model)/LL_bench.
- AUC measures ranking only. It is invariant to any monotone recalibration and can exceed 0.5 while the log loss is
  worse than climatology. T1 shows exactly this: CL_1h GBM, direction AUC 0.569, ΔLL **−10.6 %**.

**D2. Signal budget.**
- For a binary label with base rate π, the best achievable log loss is the conditional entropy H(Y | X), and the gain
  over climatology is the mutual information I(X; Y) = H(Y) − H(Y | X).
- K2 (`18_INFORMATION_THEORY` §T1b) converts a rank IC into MI: IC 0.02 ↔ 0.0002 nats, IC 0.05 ↔ 0.00125 nats,
  IC 0.10 ↔ 0.005 nats. It also finds that the excess MI of bar features against forward outcomes stays within about
  one null SD of zero.
- Since H(Y) ≈ 0.693 nats for π ≈ 0.5, an *oracle* that knew the true conditional probability given a feature with
  IC 0.05 would gain only 0.00125/0.693 ≈ **0.18 %** in log loss. Even IC 0.10 gives just 0.7 %.
- A flexible learner's estimation error (D6) easily exceeds that. This is why the E15 GBM direction ΔLL runs from
  about −0.1 % to −30 % (E15 B.3a).

**D3. Effective sample size with overlapping labels.**
- Labels at horizon H computed every bar overlap. For returns, consecutive 20-bar labels share 19 of 20 increments.
- Under a random walk, the correlation between labels i bars apart is ρ_i = max(0, 1 − i/H) for return sums. Sign
  labels are smaller: with Gaussian increments, ρ_i^sign = (2/π)·arcsin(1 − i/H).
- The variance of a mean over n rows is inflated by the design effect DE = 1 + 2 Σ_{i=1}^{H−1} ρ_i ≈ H. For H = 20,
  DE = 20 exactly for return sums, and DE ≈ 14.6 for sign labels (R10: 14.61 from the formula, 14.32 by simulation;
  `redteam_R10/out/r10_math.json`).
- So n rows carry roughly n/H (sums) to n/14.6 (signs) independent labels:

  | Dataset | Test rows | ≈ independent labels (DE = 20) | ≈ independent sign labels (DE ≈ 14.6) |
  |---|---|---|---|
  | NQL_1h (T1) | 5,205 | ≈ 260 | ≈ 356 |
  | ES_1h (T1) | 1,837 | ≈ 92 | ≈ 126 |

  Real returns are not Gaussian random walks (volatility clustering, intraday seasonality), so these are
  approximations; the conclusion below (a 0.55 AUC is undetectable) holds for either value.

- This is why the T1/T2/E15 CIs use day-block bootstraps with blocks ≥ H bars. It is also why shuffled k-fold CV is
  invalid here (§6).

**D4. Power.** These numbers are from T0 §7 (`out/t0_math.json`), using the Hanley-McNeil SE under H0: AUC = 0.5 with
balanced classes, checked against a simulation (SD 0.0186 vs 0.0183 at n = 1,000).

| Independent labels | SE(AUC) | Minimum detectable AUC (80 % power, two-sided 5 %) |
|---|---|---|
| 250 | 0.037 | 0.602 |
| 1,000 | 0.018 | 0.551 |
| 4,000 | 0.009 | 0.526 |
| 16,000 | 0.0046 | 0.513 |

With ≈ 260-360 independent labels, a real directional AUC of 0.55 is undetectable (R10 recomputed this table:
SE = √((n + 1)/(12·n₁·n₀)) with n₁ = n₀ = n/2 gives 0.0366/0.0183/0.0091/0.0046, and MDE = 0.5 + 2.80·SE). This is the arithmetic behind
"low-power rejection" for the short CME windows (E15 D4).

**D5. AUC, rank correlation and the fundamental law.**
- Somers' D = 2·AUC − 1 is the rank correlation between the score and a binary label. AUC 0.52 gives D = 0.04.
- The fundamental law of active management (Grinold & Kahn [ED, from knowledge]): IR ≈ IC·√breadth, where breadth is
  the number of *independent* bets per year.
- A single futures contract at H = 20 on 1 h bars (≈ 23 bars/day, ≈ 250 days) has a breadth of about 290 independent
  bets a year. An IC of 0.02 then gives IR ≈ 0.34 before costs.
- A cross-section of 3,000 stocks rebalanced monthly has a breadth of about 36,000. The same IC gives IR ≈ 3.8.
- This √breadth asymmetry is the first reason cross-sectional ML results do not transfer (§5 F).

**D6. Bias-variance and the learner's degrees of freedom.**
- Expected excess loss ≈ approximation bias + estimation variance. Estimation variance grows with the effective degrees
  of freedom df and falls with the independent sample size n_eff.
- For log loss, an unpenalised logistic regression has an expected out-of-sample excess over the oracle of
  ≈ df/(2·n_eff) nats. That is half of AIC's optimism correction df/n_eff per observation [ED, from knowledge].
- Example: 15 features on n_eff = 500 cost about 15/1000 = 0.015 nats, about 2.2 % of 0.69. That is already larger than
  the D2 budget for direction.
- A GBM with 200 trees × 15 leaves has far higher effective df.
- So on direction, the *expected* sign of a flexible learner's out-of-sample ΔLL is negative, which is what E15 found:
  GBM −11.3 % median, LR −6.2 %.

**D7. kNN's irreducible vote noise** (T0c, `out/t0c_knn_variance.json`, exact binomial computation).
- With k neighbours and the Laplace estimate p̂ = (S + 1)/(k + 2), the expected excess log loss is
  ≈ k/(2(k + 2)²) nats, even when every neighbour has exactly the query's true p.

  | k | Exact excess (nats), p = 0.5 | % of entropy | Approximation |
  |---|---|---|---|
  | 16 | 0.0268 | 3.9 | 0.0247 |
  | 63 | 0.0076 | 1.1 | 0.0075 |
  | 126 | 0.0039 | 0.6 | 0.0038 |

- The observed kNN losses (T2: KNN-250 −33 %) are an order of magnitude larger. Most of the loss is therefore *bias*:
  - in 15 equally weighted dimensions, neighbours are not similar in the one feature that matters (distance in ATR);
  - small windows are non-stationary.

**D8. Dimensional checks.** Every T1 feature is dimensionless (E15 builds the T2 features in ATR, ratio or flag units):
- returns and distances in ATR units (price/price);
- log ratios of ATRs;
- the bounded efficiency ratio ser20 ∈ [−1, 1];
- RSI − 50 (a percentage);
- the log of a volume ratio;
- sin/cos of the hour.

Weights are therefore dimensionless, and the logit is dimensionless as it must be. Raw price levels are never used as
features, except deliberately in the L5 leakage trap (§6).

### E. Data
The data needed for any of the methods:
- OHLCV bars, timestamps and the session calendar (L1);
- causal feature pipelines (L2/L3);
- labels with an explicit resolution time;
- chronological splits with purge and embargo of at least H bars;
- for futures, a roll-adjustment policy that does not leak (§6, L10).

Available here (`apexdata.py`, E15 rows):
- NQ 2022-25 at 1 h, 15 m and 5 m;
- ES, YM, RTY and CL 1 h for about 13 months (2025-26);
- the CME 5 m sets for about 3 months;
- BTC 1 h for 2016-25;
- GC is excluded (corrupt 1 h; E15 A1).

No order-book, trade-sign or exchange queue data are available, so the deep-LOB literature (§5) cannot be tested here.

### F. Implementation
The offline research form is Python with scikit-learn, LightGBM and hmmlearn, using frozen hyperparameters and
walk-forward splits (E15, K3). The Pine form is in §4.

### G. Reliability
The direction of every conclusion in §0 replicates across 12 datasets and 6 instruments (E15, T2). The magnitudes do
not replicate tightly. CL_1h and the 16-day CME 5 m Test windows are noisy (§D4).

### H. Failure modes common to all learners
- **Non-stationarity:** the coefficient sign flips across folds (E15 B.12: LR15's hz coefficient goes +0.43 → −0.06 →
  +0.15 on NQL_1h).
- **Leakage** (§6).
- **Selection over many variants:** E15 scored 1,536 predictors across its datasets. Without Holm-adjusted rules,
  "winners" are expected by chance alone.
- **Calibration drift:** E15 finds Test calibration-in-the-large positive for almost every model on almost every
  dataset, with a *median* of about +0.06 to +0.09 logit (individual cells vary).

### I. Validation (pre-registered pattern)
Every method is judged the same way:
- frozen hyperparameters;
- purged chronological splits;
- log loss as primary metric and AUC as secondary;
- a paired day-block bootstrap against a *strong* non-ML benchmark;
- a Holm correction across datasets;
- a shuffled-label null;
- a sign-stability check across walk-forward folds.

This is E15's A8-A9, and K3 uses the same metrics in T1/T2.

### J. APEX integration
Module 21 (Calibration Engine) is the only module that consumes fitted parameters. Module 15 (Feature Registry) must tag
every feature with its causality status and evidence level. Module 26 (Debug and Diagnostics) hosts the prequential
monitor (§7).

### K. Sources
- Hastie, Tibshirani & Friedman 2009 [ED, from knowledge].
- Gneiting & Raftery 2007 [PR, study-verified].
- López de Prado 2018 book [ED, study-verified, chapter level].
- López de Prado 2018, "The 10 Reasons Most Machine Learning Funds Fail", JPM 44(6):120-133, SSRN 3104816 [PR, abstract
  and text verified here].
- Grinold & Kahn (fundamental law) [ED, from knowledge].
- K2 `18_INFORMATION_THEORY/INFORMATION_THEORY.md` [project].
- E1, E3, E4, E9, E15 [project experiments].

---
## 3. Method catalogue (spec 18): the eight attributes for each method

### 3.0 The Pine v6 cost model used in every "inference" and "deployment" entry

All limits come from the Pine v6 documentation mirror (`$SP/docsrc/jabez4jc_pinescriptv6/writing_scripts/limitations.md`
[OD]), also tabulated in `MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` F5, F8 and F20.
- **Loops:** "The execution time for any loop on any single bar is limited to 500 milliseconds" (limitations.md:29).
  Total script time "varies with account types" and has no documented number.
- **Collections:** arrays, matrices and maps hold at most 100,000 elements (limitations.md:367).
- **Compiled size:** at most 100,256 IL tokens (limitations.md:314). Unused code is discarded.
- **History:** at most 5,000 bars for most series buffers (`max_bars_back`); the built-in `open`, `high`, `low`,
  `close` and `time` series can reference up to 10,000 bars (limitations.md:373).
- **Loaded chart bars depend on the plan:** at least 5,000 (basic plans), 10,000, 20,000, 25,000 or 40,000 bars when
  the data exist (limitations.md:413-420). An on-chart learner's history therefore depends on the viewer's plan (§4 H).
- **Persistent state:** `var` variables and collections persist across bars. That is the only way a model can carry
  state (weights, a buffer, HMM forward probabilities).
- **Matrix algebra exists:** for example `matrix.eigenvalues()` and `matrix.eigenvectors()` (reference/matrix.md:449-500
  [OD]). Small linear algebra is therefore possible.

Cost accounting:
- Let F be the number of features and B the buffer size. The per-bar arithmetic is:

  | Form | Operations per bar |
  |---|---|
  | Linear/logistic | F multiply-adds + 1 exp |
  | Depth-d tree | d comparisons |
  | Ensemble of T depth-d trees | T·d comparisons |
  | kNN | B·F (distances) + B log B (sort) |
  | K-state HMM | K² + K·F (Gaussian log-densities) |
  | MLP layer | in × out multiply-adds |

- What cannot be measured here is TradingView's absolute speed. PineTS (an open-source emulator) gives only *relative*
  costs (§4).
- **Token budget for embedded ensembles.** Each exported tree node becomes an `if`, a comparison and a literal.
  Token counts are not observable unless the limit is exceeded (limitations.md:314). As an estimate, assume 5-10 tokens
  per node. Then 100,256 tokens hold at most about 10,000-20,000 nodes in total. That fits a few hundred depth-4 trees,
  not a production forest (500 trees × about 1,000 nodes). This is an estimate, **not measured here**.

### 3.1 Linear regression and logistic regression

**A. Concept.**
- Linear regression models E[y | x] = β₀ + βᵀx.
- Logistic regression models P(y = 1 | x) = σ(β₀ + βᵀx), with σ(z) = 1/(1 + e^{−z}).
- Both are generalised linear models. Their output is L4.

**B. Foundation.**
- Least squares (Gauss/Legendre).
- Logistic regression (Cox 1958 [PR, from knowledge]).
- L2 shrinkage (ridge, Hoerl & Kennard 1970 [PR, from knowledge]).
- L1 (lasso, Tibshirani 1996 [PR, from knowledge]).
- Platt scaling, a 1-feature logistic on a score (Platt 1999, a chapter in the edited volume *Advances in Large
  Margin Classifiers*, MIT Press [book chapter, not a journal article; cited in `calib_ml` §6; the venue is from
  knowledge]).

**C. Mechanism.** If the log-odds of the event are close to additive in a few well-scaled features, a logistic model is
the minimum-variance way to learn them. That holds for touch probability versus ln(distance/ATR) and the volatility
state (E3, E4). It does not hold for direction.

**D. Mathematics.**
- **Linear regression:** β̂ = (XᵀX)⁻¹Xᵀy, Var(β̂) = σ²(XᵀX)⁻¹. With overlapping labels, use HAC/Newey-West SEs or block
  bootstraps (Hansen & Hodrick 1980 [PR, study-verified]).
- **Logistic loss:** L(w) = −(1/n) Σ [y ln σ(z) + (1 − y) ln(1 − σ(z))], z = Xw.
  - Gradient: ∇L = Xᵀ(p − y)/n.
  - Hessian: H = XᵀWX/n, W = diag(p(1 − p)).
  - H is positive semi-definite, so L is convex.
  - Newton/IRLS update: w ← w − H⁻¹∇L.
  - L2: add (λ/2)‖w‖²; the Hessian gains λI.
- **Verified numerically (T0 §1):**
  - analytic gradient vs central differences: relative error 4.7 × 10⁻¹¹;
  - analytic Hessian vs second differences: 5.1 × 10⁻⁶ at h = 10⁻⁵, which **fails** the pre-registered 10⁻⁶;
    5.5 × 10⁻⁸ at h = 10⁻⁴ (T0b). The cause is the finite-difference reference, whose roundoff ≈ ε_mach·L/h² ≈
    1.5 × 10⁻⁶ at h = 10⁻⁵, not the analytic Hessian (§8.4, deviation K3-D1);
  - minimum Hessian eigenvalue 0.142 > 0 (convex).
  - A Pine-style sequential scalar evaluation of exported coefficients equals `predict_proba` to 2.2 × 10⁻¹⁶.
- **Online forms:** SGD w ← w − η_t g_t. AdaGrad uses η_t,j = η₀/√(G₀ + Σ g²_j) (Duchi, Hazan & Singer 2011 [PR,
  study-verified]). The delayed-label variant updates a row only when its label resolves at t + H. A FIFO queue of
  (x_t, t) does this.
  - T0 §6: the Pine-form recursion equals a vectorised numpy reference to 2.2 × 10⁻¹⁶.
- **Calibration diagnostics:** the slope b and intercept a in logit P(y) = a + b·logit p̂. b < 1 means over-confidence
  (E15: the raw driftless PoT has b = 0.51-0.73).

**E. Data.**
- Tens of independent events per parameter, as a rule of thumb (Collins et al. 2016 [PR, study-verified]: ≥ 100
  events and ≥ 100 non-events just to *assess* calibration).
- Features standardised with *training* statistics only (L5b, §6).

**F. Implementation.**
- **Offline:** scikit-learn `LogisticRegression` (lbfgs, L2) or statsmodels for inference.
- **Pine, fixed coefficients:** `z = b0 + Σ wj*(fj − μj)/σj; p = 1/(1+math.exp(−z))` (prototype `pine/k3_logit.pine`).
- **Pine, online:** arrays `w` and `G` with a delayed-label update (`pine/k3_sgd.pine`).

**G. Reliability.**
- E15's LR15 is sign-stable on 7/12 datasets (needed 8) and calibrated on 11/12 (slope in [0.8, 1.25]).
- Its median gain over HEUR1 is +4.85 %, but over HEUR2 it is +1.26 % on Test and −0.32 % in walk-forward.
- T2 adds that pure online learning from zero (SGD-0) gets **+3.84 %** median with no offline fit (8/12 with CI > 0),
  calibration slope 0.95. Online re-learning on top of a frozen fit (SGD-W) **hurts**: +2.68 %, worse than frozen on
  9/12 datasets.

**H. Failure.**
- Collinear features make coefficients unstable. E15: hz vs log_d has r ≈ −0.9, and the hz coefficient changes sign
  across folds.
- Unmodelled nonlinearity: the distance shape, which HEUR2's spline fixes.
- Regime shifts in the intercept: calibration-in-the-large drifts upward, by a median of about +0.06 to +0.09 logit
  in E15's Test windows.
- An offset that imposes a wrong slope. SGD-0H (fixing hz's coefficient at 1) was worse than SGD-0 on **12/12** datasets
  (T2, P2.4 failed). The heuristic it offsets is over-confident (slope 0.51-0.73), so a fixed unit coefficient is a
  misspecification the learner must undo.

**I. Validation.** E15 A9 (target rule + sign stability + calibration + pooled UNI fit). Online variants: T2 (§4).

**J. APEX integration.**
- The 2-parameter logistic on a heuristic score (Platt map, frozen per asset class/TF) is the *calibration map* that
  Module 21 should own. It is a fitted heuristic map, labelled as such.
- Multi-feature logistic models: RESEARCH-ONLY. Not justified by E15 A9.

**K. Sources.** Cox 1958; Hoerl & Kennard 1970; Tibshirani 1996 [PR, from knowledge]. Duchi et al. 2011;
Collins et al. 2016; Hansen & Hodrick 1980 [PR, study-verified in `calib_ml` §6]. Platt 1999 [book chapter in an edited
volume; cited in `calib_ml` §6, venue from knowledge]. E15 §B.2, B.7, B.12 [project]. K3
T0, T2 [this study].

**The eight attributes:**

| Attribute | Linear regression | Logistic regression |
|---|---|---|
| Mathematical basis | OLS / ridge / lasso; Gauss-Markov under exogeneity | Bernoulli GLM, convex log loss, IRLS |
| Data requirements | n_eff ≫ F; stationary residual variance (or HAC) | ≥ 10-20 independent events per parameter; scaled features |
| Complexity | fit O(nF² + F³); inference O(F) | fit O(n·F·iterations); inference O(F) + exp |
| Interpretability | high (coefficients, with collinearity caveats) | high (log-odds per unit); unstable under collinearity |
| Overfitting risk | low for small F; rises with F/n_eff | low-moderate; E15 LR with 50 features is worse than LR15 |
| Temporal validation | purged walk-forward; HAC SEs | the same + calibration slope/intercept per fold; sign stability |
| Inference requirements | F features + coefficients | F features + μ, σ + coefficients |
| Pine v6 limits | trivial | trivial; online AdaGrad feasible (T3: 5 weights, 6,271 bars, no error); feature parity is the real cost (E15 D2: 500-bar normalisers, per-clock-time volume history) |

### 3.2 Decision trees and tree ensembles (CART, random forest, GBM, XGBoost, LightGBM, CatBoost)

**A. Concept.**
- A tree recursively splits feature space with axis-aligned thresholds and predicts a constant per leaf.
- A random forest (RF) averages many decorrelated trees.
- Gradient boosting (GBM) adds trees sequentially, each fitting the current loss gradient.
- XGBoost, LightGBM and CatBoost are engineered GBMs.

**B. Foundation.**
- CART (Breiman, Friedman, Olshen & Stone 1984 [ED, from knowledge]).
- Random forests (Breiman 2001, *Machine Learning* 45 [PR, from knowledge]).
- Gradient boosting (Friedman 2001, *Ann. Stat.* 29 [PR, from knowledge]).
- XGBoost (Chen & Guestrin 2016, KDD [PR, citation verified here via the Grinsztajn et al. reference list]).
- LightGBM (Ke et al. 2017, NeurIPS [PR, from knowledge]).
- CatBoost (Prokhorenkova et al. 2018, NeurIPS, arXiv 1706.09516 [PR, abstract and §4 verified here]).
- Tabular benchmark: Grinsztajn, Oyallon & Varoquaux 2022, NeurIPS Datasets & Benchmarks, arXiv 2207.08815 [PR, abstract
  verified here]. "Tree-based models remain state-of-the-art on medium-sized data (∼10K samples)." Neural networks
  struggle with irregular target functions and uninformative features.

**C. Mechanism.**
- Trees capture interactions and thresholds without specification. Examples: "distance matters only when volatility is
  low"; "session × side".
- Ensembles trade the variance of one deep tree for many averaged or boosted ones.
- On noisy financial labels, that flexibility mostly fits noise (§2 D6).

**D. Mathematics.**
- **Split choice:** minimise the impurity of the children. Gini: 1 − Σ p_k². Entropy: −Σ p_k ln p_k. Log-loss gain for
  probabilities.
- **Depth and leaves:** depth d gives at most 2^d leaves and needs d comparisons at inference.
- **RF variance:** for B trees with per-tree variance σ² and pairwise correlation ρ,
  Var(average) = ρσ² + (1 − ρ)σ²/B. Feature subsampling lowers ρ.
- **Gradient boosting with log loss:** F_m(x) = F_{m−1}(x) + ν·h_m(x), where h_m fits the pseudo-residuals
  r = y − σ(F_{m−1}(x)).
- **XGBoost's second-order step:** with g_i, h_i the gradient and Hessian of the loss at F_{m−1}, a leaf's optimal
  weight is w* = −G/(H + λ), and a split's gain is
  ½[G_L²/(H_L+λ) + G_R²/(H_R+λ) − (G_L+G_R)²/(H_L+H_R+λ)] − γ.
- **LightGBM:** histogram binning of features; leaf-wise growth; gradient-based one-side sampling (GOSS); exclusive
  feature bundling (EFB).
- **CatBoost:**
  - Ordered target statistics for categorical features.
  - *Ordered boosting.* The paper's §4.1: "gradients used at each step are estimated using the target values of the
    same data points the current model F^{t−1} was built on … We call this a prediction shift." CatBoost estimates each
    example's residual from a model that has not seen that example, under a random permutation.
  - Oblivious (symmetric) trees: the same split at every node of a level.
  - On time series the permutation should be the time order. Otherwise ordered statistics use the future (§6).
- **Float precision.** Exported thresholds must reproduce the library's comparison. scikit-learn trees compare features
  in float32 against float64 midpoint thresholds [ED, from knowledge of the implementation]. A float64 Pine comparison
  can in principle disagree when a feature lies within float32 rounding of a threshold.
  - Observed: 0 mismatches on 5,000 simulated rows at depth 3 and depth 6 (T0 §2), and 0 on 6,222 NQ bars (T3).
    Rare, but test parity rather than assume it.

**E. Data.**
- Trees need many rows per leaf (E15 used min_samples_leaf 100-200).
- Boosting needs a validation stream for the number of trees. That stream must be *purged*, or early stopping leaks.

**F. Implementation.**
- **Offline:** scikit-learn `DecisionTreeClassifier`/`HistGradientBoostingClassifier`, LightGBM.
- **Pine:** generated nested `if`s.
  - The T0 generator: depth 3 → 22 lines, 8 leaves; depth 6 → 139 lines, 47 leaves; 0 mismatches.
  - Prototype `pine/k3_tree.pine` (7 leaves).
- **Oblivious trees** have a Pine-friendly form: d comparisons build a d-bit index; one `array.get` returns the leaf
  value. That is d comparisons and one lookup per tree, with leaf values in an `array.from(...)`. Not built here.

**G. Reliability.**
- E15 (a), H = 20: TREE beats HEUR1 on 3/12 datasets, GBM on 3/12; against HEUR2 0/12 and 2/12.
- E15 (b), direction: GBM is **the worst model** (median ΔLL vs ZERO −11.3 % at H = 20). Its Test calibration slope is
  about 0. It scores below its own shuffled-label null on several datasets (E15 B.8).
- T1: the GBM's AUC under shuffled 5-fold CV (0.58-0.70) versus purged blocked CV (0.48-0.52) is the largest
  protocol inflation of any learner (§6).

**H. Failure.**
- Leaf values fitted on a few hundred correlated rows.
- Extrapolation beyond the training range: trees are flat outside it.
- Early stopping on an unpurged fold.
- RF out-of-bag error on time series. OOB rows are neighbours of in-bag rows with overlapping labels, so the OOB
  estimate is optimistic. The same mechanism as L1 in §6; **not tested here** for RF specifically.

**I. Validation.** E15 protocol. For boosting, also report the walk-forward distribution of the chosen number of trees.
If it is unstable, the model is fitting noise.

**J. APEX integration.**
- RESEARCH-ONLY. No tree model passes E15. A depth ≤ 3 tree could be shipped as an explainable map if a future
  experiment passed A9. That would be a 7-8-leaf lookup, which the generator already produces.

**K. Sources.** Breiman et al. 1984; Breiman 2001; Friedman 2001; Ke et al. 2017 [from knowledge]. Chen & Guestrin 2016
[citation seen]. Prokhorenkova et al. 2018 [verified here]. Grinsztajn et al. 2022 [verified here]. E15 §B.2-B.3, B.8
[project]. K3 T0 §2, T1 L1/L7, T3 [this study].

**The eight attributes:**

| Attribute | Decision tree | Random forest | GBM (generic) | XGBoost | LightGBM | CatBoost |
|---|---|---|---|---|---|---|
| Mathematical basis | greedy impurity minimisation | bagging + feature subsampling; variance ρσ² + (1−ρ)σ²/B | functional gradient descent on the loss | second-order (Newton) boosting, regularised leaf weights, gain formula above | histogram splits, leaf-wise growth, GOSS, EFB | ordered boosting against prediction shift; ordered target statistics; oblivious trees |
| Data requirements | hundreds of rows per leaf | thousands of rows | thousands+ rows; a purged validation stream | same | same; leaf-wise growth needs min-data limits | same; categorical features benefit most |
| Complexity (fit) | O(F·n log n) per level | B × tree | M × tree (sequential) | same, parallel split search | faster (histograms) | slower (several permutations) |
| Complexity (inference) | d comparisons | B·d | M·d | M·d | M·d (unbalanced d) | M·d + index lookups |
| Interpretability | high at d ≤ 3 | low (permutation importance, SHAP) | low | low | low | low-moderate (symmetric trees) |
| Overfitting risk | high unless pruned | moderate | high (E15 GBM worst on direction) | high | high (leaf-wise growth) | moderate-high (ordered boosting fixes one leak, not non-stationarity) |
| Temporal validation | purged WF | purged WF; **OOB invalid** | purged WF; purged early stopping | same | same | permutation = time order; purged WF |
| Inference requirements | thresholds + leaf values | B trees | M trees + learning rate | same | same | same |
| Pine v6 limits | trivial at d ≤ 6 (T0: 139 lines) | token budget caps it at about 10⁴ nodes (estimate) | small ensembles only | same | same | most Pine-friendly (bit index + array lookup) |

### 3.3 Kernel and instance-based methods (SVM, kNN)

**A. Concept.**
- A support vector machine finds the maximum-margin separating hyperplane, possibly in a kernel-induced feature space.
- k-nearest neighbours predicts from the labels of the k most similar stored examples.

**B. Foundation.**
- Cortes & Vapnik 1995, *Machine Learning* 20 [PR, from knowledge].
- Cover & Hart 1967, *IEEE Trans. Inf. Theory* 13: the asymptotic 1-NN error is at most twice the Bayes error
  [PR, from knowledge].
- Platt 1999 for SVM probabilities [book chapter; cited in `calib_ml` §6].

**C. Mechanism.**
- Analogue forecasting: "find past bars that looked like now". This is the most intuitive ML idea for traders, and the
  most popular Pine "ML" genre.
- It works when the feature metric makes nearby points share the outcome, and when the past contains enough comparable
  states.

**D. Mathematics.**
- **SVM primal:** min ½‖w‖² + C Σ ξ_i subject to y_i(wᵀφ(x_i) + b) ≥ 1 − ξ_i.
  - Dual: max Σα_i − ½ ΣΣ α_i α_j y_i y_j K(x_i, x_j), 0 ≤ α_i ≤ C.
  - Prediction: f(x) = Σ_{i∈SV} α_i y_i K(x_i, x) + b.
  - The hinge loss is not a proper scoring rule. Probabilities need Platt scaling fitted on a separate fold.
  - An RBF kernel K = exp(−γ‖x − x'‖²) costs O(n_SV·F) per prediction, the same order as kNN.
- **kNN:** p̂(x) = (Σ_{j∈N_k(x)} y_j + 1)/(k + 2) (Laplace).
  - The distance needs feature scaling. Euclidean distance on running-standardised features is used in T2/T3.
  - Bias: for roughly uniform data the radius holding k of n points scales like (k/n)^{1/F}. In 15 dimensions it is
    barely smaller than a typical distance: in an R10 simulation (F = 15, n = 250, uniform), the 16th neighbour sits at
    77 % of the median pairwise distance, and even the nearest at 57 % (`redteam_R10/out/r10_math.json`).
  - Variance: §2 D7 (≈ 1/(2k) nats).
  - Rule of thumb k ≈ √n, as used in T2.

**E. Data.**
- kNN needs a buffer of *resolved* examples. A row enters only at t + H (delayed labels), or the buffer leaks the future.
- An SVM needs a separate calibration fold.

**F. Implementation.**
- **kNN in Pine:** `pine/k3_knn.pine`. Five parallel `var array<float>` (four features + label), with push/shift at a
  cap B. A distance array is filled in a loop, `array.sort_indices` sorts it, and the first k labels are summed.
  - Parity with a Python reference is exact up to the emulator's output rounding (max abs 4.7 × 10⁻¹¹; §4).
  - An identifier named `by` failed to transpile in PineTS: `by` is the step keyword of `for … to … by`. The static
    validator did not flag it (§8.4, K3-D3). Whether TradingView rejects it is **unverified**. Avoid it.
- **SVM in Pine:**
  - a linear SVM is a linear score, which is trivial;
  - an RBF SVM is a kNN-like sum over stored support vectors with fixed α, which is feasible only for a few hundred
    support vectors. Not built.

**G. Reliability** (T2 on E15's 12 datasets, target (a), H = 20, Test ΔLL vs HEUR1). ΔLL rises monotonically with B on
11/12 datasets (ES_1h peaks at B = 4,000), and KNN-16000 beats KNN-250 on 12/12.

| B (k) | Median ΔLL % | CI < 0 | Median calibration slope |
|---|---|---|---|
| 250 (16) | −33.1 | 12/12 | 0.26 |
| 1,000 (32) | −13.4 | 9/12 | 0.44 |
| 4,000 (63) | −3.7 | 5/12 | 0.74 |
| 16,000 (126) | +1.0 | 0/12 | 1.03 |

- KNN-16000 is positive only on long histories (NQL_15m +9.1 %, NQL_5m +2.8 %), and never above LR15F (11/12; P2.5).
- E15's KNN (k = 200, 40,000 rows): 2/12 vs HEUR1, 1/12 vs HEUR2.
- Direction (T2 b20): KNN-1000 is significantly worse than climatology on 10/12 datasets (−3.3 % to −12.7 %).

**H. Failure.**
- Small buffers: noisy votes (D7) plus dilution of the one informative dimension. With equal weights, the informative
  feature contributes 1/F of the squared distance.
- Regime change inside the buffer.
- Unresolved labels entering the buffer: popular Pine kNN scripts label with the *past* move (calib_ml §0.11).
- Duplicate-ish neighbours from overlapping windows. Consecutive bars are near-identical points with overlapping labels.

**I. Validation.** T2 (pre-registered P2.5: passed on all three parts).

**J. APEX integration.** EXCLUDE (both). The best kNN needs B = 16,000 and k = 126. With F = 15 that is 240,000
multiply-adds plus a 16,000-element sort per bar, to gain 1 % over a 2-parameter heuristic and lose to HEUR2
(7 fitted coefficients plus 5 knots).

**K. Sources.** Cortes & Vapnik 1995; Cover & Hart 1967 [from knowledge]. Platt 1999 [book chapter; cited in `calib_ml` §6]. `calib_ml.final.md`
§0.11 on the public Pine kNN script's label and FIFO mechanics [study-verified by code reading]. K3 T0c, T2, T3
[this study].

**The eight attributes:**

| Attribute | SVM | kNN |
|---|---|---|
| Mathematical basis | max-margin convex QP; kernels; hinge loss (not proper) | non-parametric local averaging; Cover-Hart bound |
| Data requirements | thousands of rows; a calibration fold | a large buffer of *resolved* rows; scaled features |
| Complexity | fit O(n²)-O(n³) (kernel); inference O(n_SV·F) | no fit; inference O(B·F + B log B) |
| Interpretability | low (kernel), moderate (linear) | moderate (the neighbours can be shown) |
| Overfitting risk | moderate (C, γ) | high at small k; curse of dimensionality |
| Temporal validation | purged WF; calibration on a later fold | causal buffer; delayed labels; prequential scoring |
| Inference requirements | support vectors + α (or w for linear) | the buffer itself |
| Pine v6 limits | linear trivial; RBF ≈ kNN cost | ≤ 100,000 elements per array; per-bar loop ≤ 500 ms; PineTS wall time linear in B (§4) |

### 3.4 Probabilistic generative models (naive Bayes, HMM, GMM)

**A. Concept.**
- Naive Bayes (NB) models p(x | y) as a product of per-feature densities and inverts it with Bayes' rule.
- A Gaussian mixture model (GMM) models p(x) as a weighted sum of K Gaussians. Its "regimes" are i.i.d. per bar.
- A hidden Markov model (HMM) adds a K-state Markov chain s_t, so regimes persist. Observations x_t | s_t are drawn
  from state-specific emissions.
- The latent states of a GMM or HMM are L4 constructs. Calling them "accumulation" or "distribution" would be L5.

**B. Foundation.**
- NB and its competitiveness (Domingos & Pazzani 1997; Ng & Jordan 2002 [PR, study-verified]).
- EM (Dempster, Laird & Rubin 1977 [PR, from knowledge]).
- HMM tutorial (Rabiner 1989, *Proc. IEEE* 77 [PR, from knowledge]).
- Regime switching in economics (Hamilton 1989, *Econometrica* 57 [PR, from knowledge]).
- K1 (`16_ECONOMETRICS`) covers Markov-switching models. This section covers the ML/deployment view only.

**C. Mechanism.**
- Volatility clusters, so a latent "calm/volatile" state is real at the level of variance (L2).
- Whether such a state adds anything over a lagged volatility ratio is the empirical question.

**D. Mathematics.**
- **NB:** log P(y=1|x)/P(y=0|x) = log π₁/π₀ + Σ_j log p(x_j|y=1)/p(x_j|y=0).
  - With Gaussian classes of equal variance, each term is linear in x_j.
  - With correlated features, NB counts shared evidence more than once.
  - **T0 §5 (pre-registered P5, passed):** duplicating a feature exactly doubles the fitted log-odds slope (ratio
    **2.000**). The calibration slope of the duplicated model falls from 1.02 to **0.51**, and log loss rises from 0.599
    to 0.650. This is Prohibition 15 (counting the same information several times as independent confluence),
    expressed as a model.
- **GMM:** p(x) = Σ_k π_k N(x; μ_k, Σ_k).
  - Responsibilities: r_k(x) = π_k N(x; μ_k, Σ_k)/Σ_j π_j N(x; μ_j, Σ_j). T0 §4: a Bayes-rule computation from
    exported parameters equals `predict_proba` to 1.8 × 10⁻¹⁵.
  - Fitted by EM. The log-likelihood is non-convex: use multiple starts. Choose K by BIC.
- **HMM:** parameters π (initial), A (K × K transitions), and emission densities b_k(x).
  - **Scaled forward (filter):** α̃_t(k) = b_k(x_t) Σ_j α_{t−1}(j) A_{jk}; c_t = Σ_k α̃_t(k); α_t = α̃_t/c_t.
    Then P(s_t = k | x_{1..t}) = α_t(k), and log L = Σ_t ln c_t.
  - **Smoother:** P(s_t | x_{1..T}) ∝ α_t(k) β_t(k), with a backward pass over the **future**. Smoothed probabilities
    are look-ahead by construction.
  - **T0 §3 (passed):**
    - the scaled forward recursion equals brute-force enumeration over all K^T paths (T = 8, K = 2 and 3) to 5.6 × 10⁻¹⁶;
    - its log-likelihood equals `hmmlearn.score` to 2.5 × 10⁻¹⁶ relative (1.2 × 10⁻¹⁴ on real NQL_1h);
    - the **unscaled** recursion underflows to exactly 0 in float64 at T = 262 on NQL_1h, so scaling or log-space is
      mandatory, in Pine as well;
    - filtered and smoothed probabilities differ on real NQL_1h bars: max |Δ| 0.454, mean 0.058, |Δ| > 0.2 on 12 % of
      bars, hard-label disagreement on 5.7 %.
  - **Label switching:** state indices are arbitrary. Sort the states by a parameter (variance) before exporting.
  - Complexity: O(TK²) per pass. Baum-Welch EM fits the parameters.

**E. Data.**
- An HMM needs long histories: E15 fitted on all Dev bars.
- Emission features must be causal and standardised with training statistics.
- NB needs only class-conditional histograms, which are cheap, but it assumes independence.

**F. Implementation.**
- **Offline:** hmmlearn `GaussianHMM` and scikit-learn `GaussianMixture`.
- **Pine:** `pine/k3_hmm.pine`. Fixed π, A, means and variances as constants. A per-bar Gaussian log-density for each
  state, max-subtraction, the forward update, and normalisation. Two `var float` hold the filter state. Prefix test:
  0 mismatches (§4).

**G. Reliability.**
- E15 B.11: on every one of 12 datasets the 3-state HMM splits bars into one "quiet" state (dwell 5-27 bars) and two
  "single large bar" states (up or down, dwell about 1.6-2.2 bars).
- The HMM per-regime recalibration adds +0.01 % median ΔLL for touch (0/12). It stays at the base rate for direction
  (+0.17 %).
- K3 T1 L4: adding the filtered P(high-variance state) to 14 base features leaves direction AUC essentially unchanged.
  For the volatility target V, the clean model already reaches AUC 0.61-0.90; that comes from the volatility features,
  not the HMM.

**H. Failure.**
- Short-dwell states ("one big bar") are not regimes.
- EM can converge to different optima across folds.
- Using smoothed probabilities (`predict_proba` in hmmlearn is forward-backward) is a look-ahead trap. Measured in §6 L4.
- NB's double counting: see D.

**I. Validation.** E15 (HMM per-regime logistic, A9 HMM route: failed). T0 (numerics). T1 L4 (leakage).

**J. APEX integration.**
- HMM: RESEARCH-ONLY. Not the Module 16 regime source. E15 D3.7: the E4 ATR-percentile regime with hysteresis stays.
- GMM: RESEARCH-ONLY.
- NB: EXCLUDE as an evidence combiner. Its independence assumption is exactly the vote-inflation failure that E9 measured
  (22 momentum features ≈ 2.6 dimensions; 10 votes ≈ 2).

**K. Sources.** Domingos & Pazzani 1997; Ng & Jordan 2002 [study-verified]. Dempster et al. 1977; Rabiner 1989;
Hamilton 1989 [from knowledge]. E15 §B.11, D3.7; E9 §1 [project]. K3 T0 §3-5, T1 L4, T3 [this study].

**The eight attributes:**

| Attribute | Naive Bayes | HMM | GMM |
|---|---|---|---|
| Mathematical basis | Bayes' rule + conditional independence | latent Markov chain; forward-backward; EM | mixture density; EM; responsibilities |
| Data requirements | small (per-class marginals) | long series; K² + K·(2F) parameters | moderate; K·(F + F(F+1)/2) parameters with full covariance |
| Complexity | fit O(nF); inference O(F) | fit O(T·K²·iterations); filter O(K² + KF) per bar | fit O(nKF²·iterations); inference O(KF²) |
| Interpretability | high but misleading under correlation | moderate (state means and dwell) | moderate |
| Overfitting risk | low variance, high bias; miscalibrated when features are correlated (T0: slope 0.51) | moderate; label switching; local optima | moderate; K selection |
| Temporal validation | purged WF; calibration check | **filtered only** at decision time; refit only on past data; sorted labels | causal features; i.i.d. assumption ignores persistence |
| Inference requirements | per-class parameters | π, A, emission parameters, previous α | weights, means, covariances |
| Pine v6 limits | trivial | feasible; scaling mandatory (underflow at T = 262) | trivial for diagonal covariance; full covariance needs a small matrix inverse (`matrix.*`) |

### 3.5 Unsupervised representation learning (clustering, PCA, autoencoders)

**A. Concept.**
- Clustering partitions feature space into groups (k-means: K centroids).
- PCA finds orthogonal directions of maximal variance.
- Autoencoders learn a nonlinear low-dimensional code by reconstructing their input.
- All three describe the *features*, not the outcome. Their output is an L2 transform (PCA) or an L4 label (clusters).

**B. Foundation.**
- PCA (Pearson 1901; Hotelling 1933 [PR, from knowledge]).
- k-means (Lloyd 1982 [PR, from knowledge]).
- Autoencoders for dimensionality reduction (Hinton & Salakhutdinov 2006, *Science* 313 [PR, from knowledge]).

**C. Mechanism.** These methods are useful for redundancy audits: "how many independent things do my 22 indicators
measure?" (E9). They also compress features before a supervised model, and flag anomalies (a reconstruction error spike
marks a bar unlike training data, which may warn of data errors such as roll gaps). Clusters relabelled as "market
regimes" inherit no predictive meaning.

**D. Mathematics.**
- **PCA:** Σ = VΛVᵀ. Scores z = Vᵀ(x − μ). Explained variance λ_k/Σλ.
  - Effective dimension (participation ratio): (Σλ)²/Σλ². This is E9's measure: 2.51-2.75 for 22 features on all 15
    datasets.
  - T0 §4: projecting with an exported loading matrix equals `PCA.transform` to 8.9 × 10⁻¹⁶.
- **k-means:** minimise Σ_i ‖x_i − μ_{c(i)}‖². Lloyd's iterations converge to a local optimum. Cluster indices are
  arbitrary.
- **Autoencoder:** min ‖x − g(f(x))‖², with f an encoder and g a decoder.
  - A linear autoencoder with squared loss spans the PCA subspace [ED, from knowledge]. The nonlinear version needs
    far more data.

**E. Data.** PCA needs a covariance estimate. Use a rolling or training-only window: a full-sample PCA leaks future
covariance into past scores (§6, the same mechanism as L5). Clustering and autoencoders need large n.

**F. Implementation.**
- **Offline:** scikit-learn `PCA` and `KMeans`.
- **Pine:**
  - fixed loadings as a matrix multiply (`matrix.mult`), or F multiply-adds per component;
  - `matrix.eigenvectors()` makes a rolling PCA *possible* in Pine (an F × F covariance from a window, then the
    eigenvectors each bar). Cost O(F³) per bar. Eigenvector sign flips must be fixed. **Not tested here.**
  - k-means with fixed centroids: K distances per bar.

**G. Reliability.** PCA loadings of correlated indicator families are stable. E9 found the same 2.5-2.75 effective
dimensions everywhere. Clustering labels are not stable under refitting (label switching, local optima). **Not tested
here** on bars.

**H. Failure.**
- Non-stationary covariance rotates the components.
- Cluster drift.
- An autoencoder's anomaly threshold calibrated on the full sample leaks.
- Any "regime" defined by clusters and then used as a confluence vote double counts the features it was built from.

**I. Validation.** For PCA: compare the stability of loadings across folds (cosine similarity of the first component).
For clusters: adjusted Rand index between fold-wise fits. Either should be pre-registered before PCA scores enter a
model.

**J. APEX integration.**
- PCA: INCLUDE-OPTIONAL as an **offline** audit tool for Module 15 (Feature Registry). It counts effective dimensions so
  that confluence weights do not double count (Prohibition 15). It is not a chart feature.
- k-means: RESEARCH-ONLY.
- Autoencoders: EXCLUDE.

**K. Sources.** Pearson 1901; Hotelling 1933; Lloyd 1982; Hinton & Salakhutdinov 2006 [from knowledge]. E9 §1
[project]. Pine `matrix.eigenvectors` (reference/matrix.md:495-500 [OD]). K3 T0 §4 [this study].

**The eight attributes:**

| Attribute | Clustering (k-means) | PCA | Autoencoder |
|---|---|---|---|
| Mathematical basis | within-cluster squared-error minimisation | eigendecomposition of covariance | nonlinear reconstruction; linear case = PCA subspace |
| Data requirements | n ≫ K·F | a covariance estimate (n ≫ F) | large n (thousands+ per parameter group) |
| Complexity | fit O(nKF·iterations); inference O(KF) | fit O(nF² + F³); inference O(FK) | fit by SGD; inference O(network size) |
| Interpretability | low-moderate (centroids) | high (loadings) | low |
| Overfitting risk | moderate (K, initialisation) | low | high |
| Temporal validation | fit on the past only; label alignment across refits | rolling or training-only covariance; sign alignment | training-only threshold; purged WF |
| Inference requirements | centroids + scaler | loadings + μ, σ | all weights |
| Pine v6 limits | trivial (fixed centroids) | trivial (fixed); rolling feasible with `matrix.eigenvectors` (cost O(F³)/bar, untested) | small forward pass feasible; training not |

### 3.6 Neural networks and sequence models (MLP, RNN, LSTM, GRU, TCN, transformers)

**A. Concept.**
- A multilayer perceptron (MLP) composes affine maps and nonlinearities.
- Recurrent networks (RNN, and the gated LSTM/GRU) carry a hidden state through time.
- Temporal convolutional networks (TCNs) apply causal, dilated convolutions to a history window.
- Transformers weight the history by learned attention.
- All their outputs are L4.

**B. Foundation.**
- Backpropagation (Rumelhart, Hinton & Williams 1986 [PR, from knowledge]).
- Universal approximation (Cybenko 1989; Hornik 1991 [PR, from knowledge]).
- LSTM (Hochreiter & Schmidhuber 1997 [PR, from knowledge]).
- GRU (Cho et al. 2014 [PR, from knowledge]).
- TCN (Bai, Kolter & Koltun 2018, arXiv 1803.01271 [WP, from knowledge]).
- Transformer (Vaswani et al. 2017 [PR, from knowledge]).
- Linear models versus transformers for long-horizon forecasting: Zeng et al. 2023, AAAI, arXiv 2205.13504 [PR, abstract
  verified here]. "LTSF-Linear surprisingly outperforms existing sophisticated Transformer-based LTSF models in all
  cases, and often by a large margin," on nine real-life datasets.

**C. Mechanism.**
- Deep nets help when signal is plentiful and structured: images, language, and possibly limit-order-book (LOB) states
  at the tick level (§5).
- On bar features with an information budget of about 10⁻³ nats (§2 D2), their capacity mostly memorises noise.

**D. Mathematics.**
- **MLP layer:** h = φ(Wx + b). Parameters: in·out + out.
- **LSTM cell:**
  - gates: f_t = σ(W_f[h_{t−1}, x_t] + b_f), i_t = σ(W_i[·] + b_i), o_t = σ(W_o[·] + b_o);
  - candidate: c̃_t = tanh(W_c[·] + b_c);
  - state: c_t = f_t ⊙ c_{t−1} + i_t ⊙ c̃_t; output: h_t = o_t ⊙ tanh(c_t);
  - parameters 4·(H(H + F) + H).
- **GRU:** two gates; 3·(H(H + F) + H) parameters.
- **RNN training:** backpropagation through time. Vanishing and exploding gradients motivate the gates.
- **TCN:** a causal convolution y_t = Σ_{i=0}^{k−1} w_i x_{t − d·i}. The receptive field is 1 + (k − 1)Σ_l d_l with
  dilations d_l = 2^l.
- **Attention:** softmax(QKᵀ/√d_k)V. Cost O(L²d) per sequence of length L. Causal masking is mandatory for forecasting.
- **Sample-size arithmetic.** A 1-layer LSTM with H = 32 and F = 15 has 4·(32·47 + 32) = 6,144 parameters. The longest
  dataset here (NQL 5 m Dev, about 50,000 rows) holds about 50,000/20 = 2,500 independent 20-bar labels. That is
  roughly 0.4 independent labels per parameter.

**E. Data.** Large n (hundreds of thousands of independent labels for deep models). Careful normalisation without
look-ahead. Purged walk-forward with an embargo at least as long as the receptive field plus H.

**F. Implementation.**
- **Offline:** PyTorch/JAX (not installed here; none of these models was trained).
- **Pine forward passes are feasible in principle** for tiny networks:
  - weights as constants;
  - `matrix.mult` or explicit loops;
  - recurrent state in `var` arrays (h, c);
  - TCN history through `x[i]` references (≤ 5,000 bars back).
  - The cost per bar of an LSTM with H = 16 and F = 15 is about 4·16·31 ≈ 2,000 multiply-adds plus 80 sigmoid/tanh
    calls. That is cheap.
  - Token cost: 2,000+ literal weights for even a tiny LSTM. At roughly one or two tokens per literal (an estimate),
    it fits under 100,256 tokens, but every weight is a hand-off risk. Generated code is mandatory (§7).
- **Training in Pine is not realistic.** Backpropagation through time over a window per bar exceeds what the 500 ms loop
  budget and the persistent-state model make maintainable. Spec 18.2 forbids claiming it unless it is genuinely
  implemented.

**G. Reliability** (from the literature; **not tested here**).
- Daily cross-sectional US equity LSTM: returns of 0.46 % per day and a Sharpe ratio of 5.8 *before transaction costs*
  (Fischer & Krauss 2018, EJOR 270(2) [PR]; figures verified here in a search abstract snippet).
- The related ensemble study reports that returns were "consistently high … prior to the year" 2001, with weaker
  results afterwards (Krauss, Do & Huck 2017 [PR, verified here as a text fragment]). The exact post-2001 figures are
  **not re-verified**.
- Nothing comparable exists for single-instrument intraday futures bars in any peer-reviewed source opened here.

**H. Failure.**
- Data starvation (D).
- Look-ahead through normalisation over the full series, or through non-causal convolutions or attention.
- Training-set "survivorship" of one regime.
- Silent train/serve skew when the Pine features differ from the Python features by a definition detail.
- Unrecoverable opacity: the user cannot inspect *why* a signal appears.

**I. Validation.** The same as for every method, plus multiple random seeds. Report the seed variance of out-of-sample
ΔLL. If it exceeds the mean gain, the "gain" is noise.

**J. APEX integration.** EXCLUDE (all six). There is no on-data evidence, the sample-size arithmetic is adverse, the
literature edges are pre-cost and decaying, and simpler models already fail to beat HEUR2, a heuristic with 7 fitted coefficients plus 5 knots (E15, R10.7).

**K. Sources.** Rumelhart et al. 1986; Cybenko 1989; Hornik 1991; Hochreiter & Schmidhuber 1997; Cho et al. 2014;
Vaswani et al. 2017; Bai et al. 2018 [from knowledge]. Zeng et al. 2023 [verified here]. Fischer & Krauss 2018;
Krauss et al. 2017 [verified here, abstract/fragments].

**The eight attributes:**

| Attribute | MLP | RNN | LSTM | GRU | TCN | Transformer |
|---|---|---|---|---|---|---|
| Mathematical basis | composed affine + nonlinear maps; universal approximation | recurrence h_t = φ(Wh_{t−1} + Ux_t) | gated recurrence (forget/input/output) | 2-gate recurrence | causal dilated convolutions | self-attention + positional encoding |
| Data requirements | large | large | very large | very large | very large | largest |
| Complexity (inference/bar) | Σ in·out | H² + HF | 4(H² + HF) | 3(H² + HF) | k·channels²·layers | L²d per window (or cached) |
| Interpretability | low | low | low | low | low-moderate (receptive field) | low (attention weights are not explanations) |
| Overfitting risk | high | very high | very high | very high | very high | very high |
| Temporal validation | purged WF; seed variance | + BPTT window inside the training fold | same | same | embargo ≥ receptive field + H | causal mask; embargo ≥ context + H |
| Inference requirements | weights | weights + state | weights + (h, c) | weights + h | weights + history window | weights + context window |
| Pine v6 limits | small forward pass feasible | feasible (tiny) | feasible (tiny) | feasible (tiny) | feasible (≤ 5,000-bar history) | feasible only for small L; no practical benefit |

### 3.7 Reinforcement learning

**A. Concept.** An agent observes a state, takes an action (long, flat or short; a size), receives a reward (P&L net of
costs) and learns a policy that maximises expected discounted return.

**B. Foundation.**
- Sutton & Barto, *Reinforcement Learning: An Introduction* (2nd ed. 2018) [ED, from knowledge].
- Q-learning (Watkins & Dayan 1992 [PR, from knowledge]).
- Direct reinforcement for trading (Moody & Saffell 2001, IEEE TNN 12(4) [PR, from knowledge; its results are not
  quoted]).

**C. Mechanism.** RL merges forecasting, sizing and execution into one objective. That is attractive in principle. It
also merges all their noise into one high-variance gradient.

**D. Mathematics.**
- Bellman optimality: Q*(s, a) = E[r + γ max_{a'} Q*(s', a')].
- Tabular Q-learning: Q ← Q + α(r + γ max Q(s', ·) − Q(s, a)).
- Policy gradient: ∇J = E[∇ log π(a|s)·Â].
- The reward is a P&L whose per-step signal-to-noise ratio is the Sharpe per step. That is about 0.01-0.05 for a good
  intraday strategy.
- Gradient-variance arithmetic: the number of steps needed to tell a policy with per-step Sharpe s from zero at
  z = 2 is about (2/s)². For s = 0.02 that is 10,000 independent steps, *for one comparison*. RL compares thousands of
  policy updates.

**E. Data.**
- An execution simulator (fills, slippage, costs) is required.
- Without one, the agent learns to exploit the simulator: fills at the bar's best price, zero queue.
- Offline RL on historical bars suffers distribution shift: the policy's actions would have changed the data it is
  evaluated on, which matters for large size.

**F. Implementation.** Offline only (gym-style environment over bars). Tabular Q-learning over a handful of discrete
states could run in Pine: a `var` array Q[s·A + a] with an update at each resolved reward. **Not built.**

**G. Reliability.** **Not tested here.** No peer-reviewed single-instrument intraday futures RL result was opened in this
study, so none is claimed.

**H. Failure.**
- Reward hacking of simulator flaws.
- Extreme backtest overfitting: every hyperparameter is a trial (§5, DSR/PBO).
- Non-stationarity.
- Reward delay through H-bar trades.

**I. Validation.**
- A strategy-level deflated Sharpe ratio (DSR) with the true trial count.
- Combinatorially purged CV with the probability of backtest overfitting (CPCV/PBO; Bailey, Borwein, López de Prado &
  Zhu 2014 [PR, study-verified]).
- The cost model of E12.

**J. APEX integration.** EXCLUDE. APEX is an indicator, not an execution agent. E2, E12 and E16 found no setup that
beats random after costs, so there is no positive-expectancy action space for RL to refine.

**K. Sources.** Sutton & Barto 2018; Watkins & Dayan 1992; Moody & Saffell 2001 [from knowledge]. Bailey et al. 2014
[study-verified, `skeptic.final.md` §6]. E2, E12, E16 [project].

**The eight attributes:**

| Attribute | Reinforcement learning |
|---|---|
| Mathematical basis | MDP; Bellman equations; TD learning; policy gradients |
| Data requirements | an execution simulator + very long histories; (2/s)² steps per policy comparison |
| Complexity | fit: millions of environment steps; inference: one policy evaluation per bar |
| Interpretability | very low |
| Overfitting risk | extreme (simulator exploitation, hyperparameter search) |
| Temporal validation | WF over the environment + DSR/PBO + cost stress (E13) |
| Inference requirements | policy weights or a Q table |
| Pine v6 limits | tabular Q feasible; deep RL forward pass feasible only tiny; training impractical |

## 4. What genuinely runs in Pine v6 (tested offline)

### A. Concept
Spec 18.2 asks what can honestly execute inside a Pine indicator. K3 answers with five prototypes, written as Pine v6
text by code (`t3_build.py`; no hand transcription) and checked four ways:
- static v6 validation;
- execution in PineTS 0.13.1, an open-source Pine runtime;
- bar-by-bar parity with an independent Python reference;
- a prefix (no-repaint) test.

The prototypes are research artefacts in `apex/validation/python/kb/K3_machine_learning/pine/`, not production code.
- **Their predictive content is irrelevant.** They forecast 10-bar direction on NQ 1 h, which is a null target.
- **Their parameters were fitted on the first 70 %** (4,389 of 6,271 bars) of `amt_data/cme/NQ/NQ_1h_20250321_20260415.csv`.

### B. Foundation
- Pine v6 documentation: loops, collections, `var`, `matrix` [OD, mirror].
- PineTS (npm `pinets` 0.13.1) [open-source emulator; **not** TradingView]. TradingView's own limits and exact float
  semantics cannot be measured here.

### C. Mechanism
A model is deployable in Pine only if four things all hold:
- its inference fits the per-bar budget;
- its state can live in `var` variables and collections;
- its features can be computed identically in Pine;
- its learning, if any, uses only resolved labels.

### D. Mathematics: the five forms and their per-bar cost (F = 4 here)

| Prototype | Per-bar work | State carried | Learning on chart |
|---|---|---|---|
| `k3_logit.pine` (frozen logistic) | 4 multiply-adds, 1 exp | none | no |
| `k3_tree.pine` (depth-3 tree, 7 leaves) | ≤ 3 comparisons | none | no |
| `k3_knn.pine` (B-buffer kNN, k = round(√B)) | B·4 multiply-adds + sort of B | 5 arrays of B | buffer only (rows enter at t + H) |
| `k3_sgd.pine` (AdaGrad logistic) | about 2 × 5 multiply-adds + 5 sqrt | w, G (5 each) | yes, delayed by H = 10 bars |
| `k3_hmm.pine` (2-state forward filter) | 2 Gaussian log-densities, 4 multiply-adds, normalisation | α (2 floats) | no |

### E. Data
NQ 1 h, 6,271 bars, MNQ contract metadata (mintick 0.25) in the harness. The reference series are in
`out/t3_reference.csv`.

### F. Implementation and results (`t3_verify.py` → `out/t3_verify.json`; `t3_diag.py` → `out/t3_diag.json`)

**Static validation:** `pinescript-v6-validator` reported 0 errors, 0 warnings on all five files. It is a static
linter from npm, not TradingView's compiler; it missed the `by` identifier problem (K3-D3), so it is a necessary check,
not a sufficient one.

**PineTS execution and parity** (pre-registered: relative error ≤ 10⁻⁹, or absolute ≤ 10⁻¹² near 0; na positions
identical):

| Prototype | Run | na mismatches | Bars compared | Max abs diff | Max rel diff | Pre-registered tolerance |
|---|---|---|---|---|---|---|
| logit | ok (2.4 s) | 0 | 6,222 | 8.4 × 10⁻¹¹ | 1.6 × 10⁻¹⁰ | **pass** |
| tree | ok (2.3 s) | 0 | 6,222 | 4.7 × 10⁻¹¹ | 1.1 × 10⁻¹⁰ | **pass** (no leaf disagreements) |
| kNN B = 250 | ok (16.4 s) | 0 | 6,197 | 4.4 × 10⁻¹¹ | 8.0 × 10⁻¹⁰ | **pass** |
| kNN B = 1,000 | ok (52.9 s) | 0 | 6,181 | 4.7 × 10⁻¹¹ | 2.0 × 10⁻¹⁰ | **pass** |
| kNN B = 4,000 | ok (174.8 s) | 0 | 6,150 | 4.6 × 10⁻¹¹ | 3.0 × 10⁻¹⁰ | **pass** |
| online SGD | ok (4.5 s) | 0 | 6,222 | 3.2 × 10⁻⁹ | 6.9 × 10⁻⁹ | **fail** (attributed below) |
| HMM filter | ok (3.0 s) | 0 | 6,270 | 1.6 × 10⁻¹⁰ | 1.0 (on values ≈ 10⁻¹³) | **fail** (attributed below) |

- **Prefix test** (5 scripts × 6 cuts at 15-90 % of the data; values before each cut must equal the full-history run):
  **0 mismatches**. None of the five forms repaints in the emulator.
- **Attribution of the two failures** (a diagnostic added after verification run 1; §8.4, K3-D4). PineTS 0.13.1
  rounds floats to **10 decimals** whenever they are written by `:=`, `+=`, `array.set()` or a user function's return.
  A declaration keeps full precision. A probe proves it (`out/t3_work/probe_round.pine`): `float b = na; b := 1.0/3.0`
  plots 0.3333333333, while `float a = 1.0/3.0` plots 0.3333333333333333; `tiny := 1e-13` plots 0.
  - An exhaustive on/off search over the candidate write sites (`t3_emul_search_sgd.py`, `t3_emul_search_hmm.py`) finds
    the combination that reproduces PineTS **exactly** (max abs difference **0.0** for both the SGD learner and the HMM
    filter). For SGD the rounding is at `+=`, `G.set` and `w.set`; for the HMM, at the `f_ll()` return and `a0 :=` /
    `a1 :=`.
  - The features themselves match numpy exactly (max abs 0.0). The HMM inputs match to 1.3 × 10⁻¹⁵.
  - So the learner and filter logic are exact. The residual is the emulator's arithmetic, accumulated through 6,000
    sequential updates (3.2 × 10⁻⁹ on a probability).
  - Whether TradingView itself rounds this way is **not tested here**. Nothing in the documentation mirror suggests it
    does.
  - Lesson for any recursive Pine model: verify against the exact runtime semantics. A long recursion amplifies any
    per-step rounding.
- **kNN cost.** The PineTS wall time grows roughly linearly with B: ×3.2 for 4 × B, from 250 to 1,000, and ×3.3 from
  1,000 to 4,000. The machine was heavily loaded (load average about 40 on 4 cores) during these runs. Treat them as
  relative costs only.
  - *R10 re-run (load average about 7):* 5.6 s, 13.6 s and 38.6 s for B = 250, 1,000 and 4,000 (×2.4, ×2.8), logit
    0.75 s. Parity and prefix results were identical. Absolute times move by about ×3-4.5 with machine load; the
    ordering and the growth with B do not.
  - T2 says B ≈ 16,000 with F = 15 is needed to break even. Extrapolating linearly, that is about 4 × the B = 4,000 cost
    with about 4 × the features: about 10 minutes (from the R10 timing) to about 45 minutes (from the loaded timing) per
    full-history load in PineTS. This is an extrapolation, **not run**. TradingView's speed is unknown.

**The online learners on E15's real decision rows (T2; `t2_online.py` → `out/t2_*.json`, `out/tables.md`).**
- Rows, features and labels are E15's own: target (a) is a touch of the selected level within 20 bars; target (b) is
  20-bar direction.
- A label becomes usable only at t + 20. All scoring is on E15's untouched Test (final 25 %), with day-block bootstrap
  CIs.
- *Caveat found by R10:* missing feature values are imputed with E15's Dev-period medians before the online learners
  see them. That touches 0 % of rows on 7 datasets, 0.3 % on NQL_5m and about 4.5-5.1 % of rows (one feature,
  `rvol_tod`, during its warm-up) on NQ/ES/YM/RTY 5 m (`redteam_R10/out/r10_t2_nan.json`). So "nothing trained
  offline" holds for the weights, but SGD-0 and the kNN use a handful of offline medians. The effect on the results is
  **not tested here**; it is likely small given the shares.

| Model, target (a) H = 20 | Median ΔLL % vs HEUR1 | ΔLL > 0 | 95 % CI > 0 | 95 % CI < 0 | Median AUC | Median calibration slope |
|---|---|---|---|---|---|---|
| HEUR0: raw driftless PoT | −1.64 | 0/12 | 0/12 | 7/12 | 0.732 | 0.71 |
| LR15F: frozen offline logistic (= E15 LR15) | **+4.85** | 11/12 | 10/12 | 0/12 | 0.764 | 0.92 |
| SGD-W: LR15F + online AdaGrad | +2.68 | 11/12 | 4/12 | 0/12 | 0.749 | 0.86 |
| SGD-0: pure on-chart AdaGrad from w = 0 | **+3.84** | 11/12 | 8/12 | 0/12 | 0.755 | 0.95 |
| SGD-0H: SGD-0 with HEUR0's logit as offset | +2.20 | 11/12 | 4/12 | 0/12 | 0.749 | 0.90 |
| KNN-250 | −33.14 | 0/12 | 0/12 | 12/12 | 0.617 | 0.26 |
| KNN-1000 | −13.39 | 1/12 | 0/12 | 9/12 | 0.664 | 0.44 |
| KNN-4000 | −3.69 | 3/12 | 1/12 | 5/12 | 0.704 | 0.74 |
| KNN-16000 | +1.02 | 8/12 | 2/12 | 0/12 | 0.736 | 1.03 |

- The reference benchmark is still the weaker heuristic. E15 shows that HEUR2 (frozen; 6 slopes, i.e. 7 fitted
  coefficients plus 5 spline knots, E15 R10.7) beats HEUR1 by a median **+3.76 %** (9/12). LR15 beats HEUR2 only on 3/12, and loses −0.32 % median in walk-forward.
- So the pure on-chart learner SGD-0 (+3.84 % vs HEUR1) lands at about HEUR2's level, **without** demonstrated
  superiority. It needs 15 Pine features, a 20-bar label queue and the cold-start period.
- **Direction (T2, b20, Test ΔLL vs climatology):**
  - LR15F lies between −0.03 % and −6.49 % on 11/12 datasets (+0.27 % on NQL_15m, p 0.12), and is significantly
    *worse* than climatology (p < 0.05) on 7/12 (R10 count).
  - SGD-0 is positive only on BTC (+0.18 %, p 0.62), and significantly worse on 4/12 (R10 count).
  - KNN-1000 runs from −3.3 % to −12.7 % (significantly worse on 10/12).
  - Number of online-learner × dataset cells that beat climatology with p < 0.05: **0 of 24** (SGD-0, KNN-1000).

### G. Reliability
- The parity, prefix and cost conclusions are mechanical and replicate.
- The T2 ranking is stable in direction across datasets: KNN monotone in B on 11/12; SGD-0 below LR15F on 9/12;
  SGD-0H below SGD-0 on 12/12.
- The CME 5 m Test windows are only 16 days.

### H. Failure
- An on-chart learner's history depends on the chart's loaded bar count, which depends on the plan (at least 5,000 to
  40,000 bars, limitations.md:413-420 [OD]). The same symbol with 5,000 versus 20,000 bars gives different weights at
  the last bar. The forecast is then a function of the user's subscription plan, and reproducibility suffers.
- Realtime bars re-execute on every tick. *(Corrected by R10.)* The first version said the prototypes "update only from
  H-bar-old rows, which are confirmed by construction". That is true of the stored *features* of row t − H, but not of
  its *label*: `k3_sgd.pine` and `k3_knn.pine` compute it as `close > close[H]` on the current bar, and on an open
  realtime bar `close` is the still-forming price. So the weights (SGD) and the newest buffer label (kNN) are
  provisional on every tick, and the plotted forecast can change intrabar. Pine's rollback reverts `var` variables and
  `var` collections to their last committed state before each realtime execution (execution_model.md:137, 389, 407;
  variable_declarations.md:1017, 1173 [OD]), so the *committed* state at bar close equals the historical computation
  and no drift accumulates. A production learner should still gate the update with `barstate.isconfirmed` (or use
  `close[1] > close[H + 1]` for the row t − H − 1) so that intrabar outputs do not flicker. Realtime behaviour is
  **not tested** in PineTS.
- kNN cost explodes with B. Cold starts give an unlearned output for the first several hundred rows.

### I. Validation
T3 as above. A TradingView-side check (Profiler time per bar, same parity on the same CSV through a manual export) is
**not possible here** and is listed in §10.

### J. APEX integration
- The *forms* that APEX may use are the frozen logistic and the frozen small lookup (tree or table): the calibration
  map in Module 21.
- The online learner and kNN: EXCLUDE from production.
- The HMM filter: RESEARCH-ONLY.
- The prequential monitor (§7) re-uses the delayed-label queue machinery of `k3_sgd.pine` without learning: INCLUDE-CORE
  in Modules 21 and 26.

### K. Sources
Pine v6 documentation mirror (`limitations.md:29, :314, :367, :373, :413-420`; `reference/matrix.md:449-500`;
`language/execution_model.md:137, :389, :407`; `language/variable_declarations.md:1017, :1173`) [OD; the R10 line
references were re-opened in the mirror]. PineTS 0.13.1 and
`pinescript-v6-validator` 0.4.3 (npm) [tools]. K3 T2, T3 [this study]. E15 §B.2a [project].

---

## 5. Literature evidence: effect sizes, the replication crisis, and why cross-sectional ML does not transfer

### A. Concept
What does the peer-reviewed evidence say ML achieves in return prediction? How large are the effects, and do they
survive costs, replication and out-of-sample time?

### B. Foundation
The sources and their verification status are listed in the table under D and in K.

### C. Mechanism
- Published ML-in-finance results are a selected sample: many researchers, many variants, positive results published.
- In financial data the true signals are small, and backtest degrees of freedom are large. So published effect sizes are
  upper bounds, and the decay after publication is expected.

### D. Evidence table (effect sizes as reported; "pre-cost" where the source says so)

| Source | Setting | Reported effect | Verification | What it implies for APEX |
|---|---|---|---|---|
| Gu, Kelly & Xiu 2020, RFS 33(5):2223-2273 (May 2020), doi:10.1093/rfs/hhaa009, "Empirical Asset Pricing via Machine Learning" [PR; record publisher-verified 2026-12-17 on Oxford Academic] | US stocks, monthly, about 30,000 stocks, 94 characteristics, 30-year test | stock-level monthly OOS R² 0.33-0.40 % (trees and NNs); elastic net 0.11 %; OLS with all predictors "deeply into negative territory"; S&P 500 monthly R² 1.08-1.80 % for trees/NNs vs −0.22 % for the benchmark | verified here (author PDF fragments) | Even the best-known ML result is < 0.5 % R² per month, on a cross-section |
| Avramov, Cheng & Metzker 2023, Mgmt Sci 69(5):2587-2619 [PR] | the same deep-learning signals | "excluding microcaps, distressed stocks, or episodes of high market volatility considerably attenuates profitability"; "further deteriorates in the presence of reasonable trading costs" | verified here (abstract) | The profits come from limits to arbitrage, which liquid index futures lack |
| Hou, Xue & Zhang 2020, RFS 33(5) "Replicating Anomalies" [PR] | 452 anomalies | 65 % fail \|t\| ≥ 1.96 with microcaps mitigated; 82.1 % fail at t ≥ 2.78; 96 % of trading-frictions anomalies fail; replicated magnitudes "much smaller than originally reported" | verified here (SSRN abstract + paper text) | The replication crisis is the base rate for any published "edge" |
| Harvey, Liu & Zhu (RFS 2016 [PR]; venue from knowledge); Harvey & Liu 2020 (arXiv 2006.04269 [WP as cited]) | factor zoo | t-hurdles above 3 | study-verified (`skeptic.final.md` lines 370 and 466; the study also attributes the hurdle to Chen & Zimmermann, which R10 found to be a misreading, next row) | Use multiple-testing hurdles (E15 used Holm) |
| Chen & Zimmermann (arXiv 2209.13623) [WP] | the same cross-sectional anomaly literature | a **counterpoint**: t-hurdles above 3 are "easily misinterpreted as evidence of publication bias"; their estimates give shrinkage of about 10-15 % and a false discovery rate below 10 % for published anomalies | verified by R10 (arXiv abstract). *Corrected by R10:* the first version cited them for "t-hurdles above 3", the opposite of their point | Multiple-testing hurdles remain good practice for *our own* searches (we know our trial count); they do not by themselves prove the published literature is mostly false |
| Bailey, Borwein, López de Prado & Zhu 2014/15 [PR] | backtest overfitting | PBO via CSCV; about 45 trials can fake a Sharpe-1 backtest on 5 years | study-verified | Count every variant (E15 S5 counted 1,536) |
| López de Prado 2018, JPM 44(6) [PR] | practitioner-academic | ten pitfalls; "careless users will produce false discoveries at an ever-greater speed" | verified here (abstract + text) | Motivation for purging, embargo, meta-labelling and DSR |
| Krauss, Do & Huck 2017, EJOR 259(2) [PR] | S&P 500 constituents, daily, 1992-2015 | ensemble 0.45 %/day pre-cost (DNN 0.33 %, GBT 0.37 %, RF 0.43 %); 0.25 %/day after costs; high returns "prior to the year" 2001, weaker after | verified here (abstract + fragments); R10 re-verified the 0.45 %/day pre-cost figure for k = 10 (EconStor PDF); the 0.25 %/day after costs and the post-2001 numbers are **not re-verified** | Daily cross-sectional; decay over time |
| Fischer & Krauss 2018, EJOR 270(2) [PR] | the same universe, LSTM | 0.46 %/day, Sharpe 5.8 *prior to transaction costs* | verified here (abstract snippet); the later decay is **not re-verified** | Same |
| Sirignano & Cont 2019, Quant. Finance (arXiv 1803.06917) [PR] | billions of LOB quotes and trades, US equities, next price-move direction | "remarkably stable out-of-sample prediction accuracy"; a universal model trained on all stocks beats asset-specific models; path dependence | verified here (abstract); accuracy figures not stated in the abstract, so **not quoted** | The only robust deep-learning wins are at tick/LOB level, with data APEX does not have |
| Zeng, Chen, Zhang & Xu 2023, AAAI (arXiv 2205.13504) [PR] | 9 generic long-horizon time-series datasets | a one-layer linear model beats Transformer forecasters "in all cases" | verified here (abstract) | Architecture complexity is not a free lunch |
| Grinsztajn, Oyallon & Varoquaux 2022, NeurIPS D&B [PR] | 45 tabular datasets | trees beat deep nets on medium data (about 10K samples) | verified here (abstract) | If ML at all, trees or linear models, not deep nets |
| Kelly, Malamud & Zhou 2024, JF 79:459-503 [PR] vs Nagel 2025 (BFI WP 2025-104) [WP] | market-timing with over-parameterised random features | KMZ: "virtue of complexity". Nagel: the virtue "cannot overcome the limitations of small training sample size"; the apparent predictability comes from weighting recent returns | verified here (citation + conclusion fragments of Nagel) | Contested; single-instrument time-series samples are small |
| Bergmeir, Hyndman & Koo 2018, CSDA 120:70-83 [PR] | CV for time series | standard K-fold CV is valid for purely autoregressive models *with uncorrelated errors* | verified here (paper text) | Fails with overlapping H-bar labels (correlated errors by construction), so purge (§6 L1) |
| `calib_ml.final.md` §0.2, §0.11 [project study] | engine-like touch probes, 14 datasets; public Pine "ML" scripts | no online learner beats the distance-matched baseline on clean data (best −0.06 … +0.15 %); popular Pine kNN/logistic scripts are not statistical learners (future-free but self-referential labels; a gradient that never feeds back) | study-verified (code read) | Consistent with T2 |

### E. Data
The table's studies use cross-sections of thousands of stocks (GKX, Krauss), LOB message data (Sirignano-Cont) or
generic series (Zeng, Grinsztajn). None uses single-instrument intraday futures bars.

### F. Why Gu-Kelly-Xiu does not transfer to single-instrument intraday (derivation)

*Status (R10):* points 1 and 2 are arithmetic (recomputed by R10: √(36,000/287.5) ≈ 11.2; 17,250 rows ≈ 862
independent 20-bar labels); points 3-6 are a reasoned argument (L4). The transfer failure itself is **not tested
here**, although the K3 and E15 nulls are consistent with it.

1. **Breadth.** IR ≈ IC·√breadth (§2 D5). A monthly cross-section of N stocks gives about 12N bets a year. A single
   futures contract gives about 290 a year at H = 20 on 1 h bars. With equal IC, the cross-section's IR is
   √(12N/290) larger: about 11 × for N = 3,000.
2. **Sample size for learning.** GKX train on millions of stock-months that are nearly independent across stocks
   *within* a month. A single contract over 3 years of 1 h bars has about 17,000 rows but only about 870 independent
   20-bar labels.
3. **Feature economics.** GKX's characteristics (value, size, momentum, liquidity, accounting) measure slow, economically
   motivated risk premia and mispricing across firms. Intraday bar features are transforms of one price path. E9 finds
   that 22 of them span about 2.6 dimensions, and K2 finds about zero excess MI with forward outcomes.
4. **Where the profit lives.** In stocks, ML profits concentrate in microcaps, distressed and hard-to-arbitrage names
   (Avramov et al.; Hou-Xue-Zhang). Index futures are among the most liquid, most arbitraged instruments.
5. **Target type.** GKX predict *relative* returns; the market factor is differenced out, and the long-short portfolio
   diversifies idiosyncratic noise. A single-instrument directional forecast must predict the *absolute* move, the
   component GKX's own S&P 500 timing results show to be much harder.
6. **Costs and turnover.** Intraday horizons multiply turnover. Avramov et al. find ML profits deteriorate with
   realistic costs even at monthly frequency.

### G. Reliability
- The cross-sectional effect sizes are well replicated, but they are small.
- The daily pre-cost effects (Krauss, Fischer) are large but decayed.
- The LOB effects are robust but need data outside this project.

### H. Failure (of the literature as guidance)
- Publication bias.
- Pre-cost reporting.
- Survivorship in stock universes.
- Look-ahead in features: point-in-time accounting data.
- Benchmark weakness: comparing ML with OLS-on-everything, a strawman (GKX's own "deeply negative" OLS).

### I. Validation
APEX's own pre-registered tests (E15, K3 T1-T3) are the validation. Their nulls agree with points 1-6.

### J. APEX integration
- No module adopts an ML forecaster on literature grounds.
- The literature's robust lessons are adopted in Modules 21, 26 and the validation stack: purging, multiple-testing
  hurdles, cost-aware evaluation and strong simple baselines.

### K. Sources
See the table. Verified here: Gu, Kelly & Xiu (author PDF, chicagobooth.edu; the CR-6 pass, 2026-12-17, re-read Table 1
of the NBER working-paper version w25398 (revised September 2019): monthly stock-level R²_oos RF 0.33, GBRT+H 0.34,
NN1-NN5 0.33-0.40, ENet+H 0.11, OLS-3+H 0.16, and the text's "between 0.33% and 0.40%" and "deeply into negative
territory"; the S&P 500 figures were not re-read in that pass); Avramov, Cheng & Metzker (SSRN/HUJI
abstract); Hou, Xue & Zhang (SSRN abstract, author PDF); López de Prado JPM (SSRN, GARP PDF); Krauss, Do & Huck (EconStor
PDF fragments); Fischer & Krauss (abstract snippet); Sirignano & Cont (arXiv abstract); Zeng et al. (arXiv abstract);
Grinsztajn et al. (arXiv abstract); Prokhorenkova et al. (arXiv abstract, NeurIPS PDF §4); Nagel 2025 (BFI working-paper
fragments); Bergmeir, Hyndman & Koo (author PDF). Study-verified: Bailey et al.; Harvey & Liu (`skeptic.final.md`);
`calib_ml.final.md` sources.

*R10 re-opened (2026-12-10, generic searches):* the GKX author PDF ("R2oos 0.33% for NN1", "peaks at 0.40% for NN3");
the López de Prado JPM abstract (GARP PDF; quote confirmed); Krauss, Do & Huck (EconStor; 0.45 %/day pre-cost for
k = 10; EJOR 259(2):689-702); Fischer & Krauss (abstract: 0.46 %/day, Sharpe 5.8 prior to costs); Nagel (BFI WP
2025-104, also NBER w34104; conclusion confirmed); Chen & Zimmermann (arXiv 2209.13623 abstract; the row was
corrected). The other "verified here" entries rest on R7's reading and were not re-opened by R10.

---

## 6. Feature-leakage traps specific to trading, with measured magnitudes (T1)

### A. Concept
Leakage means information unavailable at decision time enters the features, the labels, the preprocessing or the model
selection. On bars it is the main way ML appears to "work".

### B. Foundation
- Kaufman, Rosset, Perlich & Stitelman 2012, "Leakage in data mining", ACM TKDD [PR, from knowledge].
- Purging and embargo (López de Prado 2018, ch. 7 [ED, study-verified]).
- Bergmeir, Hyndman & Koo 2018 [verified here], who state the condition under which K-fold CV *is* valid: uncorrelated
  errors. Overlapping labels violate it.
- CatBoost's "prediction shift", a target leakage inside boosting itself (Prokhorenkova et al. [verified here]).
- Statistics cannot detect look-ahead. A leaky oracle with Sharpe 35 survives DSR and PBO (Gençay 2026 [WP,
  study-verified in `skeptic.final.md`]).

### C. Mechanism
Every trap has the same structure. Some quantity at time t is computed with data from (t, t + H], or with a choice
informed by the Test set. Bar data make this easy:
- centred indicators;
- higher-timeframe values that finalise later;
- labels that overlap features in time;
- normalisers and models fitted on the full history.

### D. Measurement design (frozen in `PREREG.md` T1)
- **Datasets:** NQL_1h (2022-12 → 2025-12), ES_1h, CL_1h (≈ 2025-26, Panama-adjusted), BTC_1h (2017 →), NQL_5m (2024-06 →).
- **Rows:** every bar from 600 on. Fourteen causal base features (`k3lib.features`).
- **Targets:**
  - D = 1{C_{t+20} > C_t};
  - V = 1{forward 20-bar Σr² > the trailing 500-bar median of the 20-bar Σr²}.
- **Models:** a fixed GBM and an L2 logistic regression.
- **Clean protocol:** train on t + 20 < T0 (the 70 % point), test on t ≥ T0 + 20.
- **Inflation** = AUC(leaky) − AUC(clean) on the *same* Test rows, with a paired day-block bootstrap CI.

### E. Data and run status
- All five datasets now have a JSON file with CIs (`out/t1_<ds>.json`).
  - NQL_1h, ES_1h and CL_1h completed in run 1.
  - BTC_1h and NQL_5m were interrupted in run 1 before L7, and R7's re-run had not finished when the first version
    was written. *R10 (2026-12-10)* ran `t1_leakage.py` to completion for both with unchanged code, in an isolated copy
    of the directory. Every value printed by run 1 and by R7's re-run (L2-L9, clean D/V, L6, L1) was reproduced
    exactly; the logs are `out/log_t1_b_r10.txt` and `out/log_t1_c_r10.txt`. The current data loader changed after K3
    ran, but an R10 re-run of ES_1h with it matched the original JSON to about 10⁻¹⁶.
  - `t1_points.py` and `t_summary.py` were then re-run. The tables before R10 are kept as `out/t1_points_preR10.md`
    and `out/tables_preR10.md`; the T2 part of `tables.md` is byte-identical.

### F. Results: point estimates over five datasets (`t1_points.py` → `out/t1_points.md`)

| Trap (AUC leaky − clean) | model | NQL_1h (json) | ES_1h (json) | CL_1h (json) | BTC_1h (json) | NQL_5m (json) |
|---|---|---|---|---|---|---|
| L2_pivot | GBM | +0.028 | +0.010 | +0.000 | +0.037 | +0.043 |
| L2_pivot | LR | +0.021 | +0.029 | +0.021 | +0.043 | +0.045 |
| L3_htf | GBM | +0.361 | +0.275 | +0.288 | +0.338 | +0.217 |
| L3_htf | LR | +0.299 | +0.314 | +0.306 | +0.342 | +0.150 |
| L4_hmm_smooth_D | GBM | -0.000 | -0.002 | +0.011 | +0.002 | +0.002 |
| L4_hmm_smooth_D | LR | +0.002 | +0.000 | -0.001 | -0.001 | +0.001 |
| L4_hmm_fullfit_D | GBM | +0.001 | -0.002 | -0.003 | -0.001 | -0.003 |
| L4_hmm_fullfit_D | LR | -0.001 | -0.000 | -0.000 | +0.000 | -0.000 |
| L4_hmm_smooth_V | GBM | -0.003 | +0.003 | +0.010 | +0.004 | +0.001 |
| L4_hmm_smooth_V | LR | -0.000 | -0.001 | +0.007 | +0.003 | +0.001 |
| L4_hmm_fullfit_V | GBM | -0.004 | +0.006 | +0.003 | +0.000 | +0.001 |
| L4_hmm_fullfit_V | LR | -0.001 | +0.000 | +0.003 | +0.000 | +0.000 |
| L5_prank | GBM | -0.026 | +0.082 | +0.010 | +0.012 | +0.003 |
| L5_prank | LR | +0.008 | +0.013 | +0.024 | +0.012 | -0.002 |
| L8_nopurge | GBM | -0.002 | -0.001 | +0.013 | +0.002 | -0.002 |
| L8_nopurge | LR | -0.001 | -0.000 | +0.003 | -0.000 | +0.000 |
| L9_timing | GBM | +0.052 | +0.041 | +0.050 | +0.081 | +0.091 |
| L9_timing | LR | +0.051 | +0.069 | +0.051 | +0.093 | +0.083 |
| L1 SHUF − PBLK | GBM | +0.118 | +0.171 | +0.192 | +0.051 | +0.083 |
| L1 SHUF − PBLK | LR | +0.011 | +0.040 | +0.049 | +0.012 | +0.012 |
| L6 AUC leak / clean | GBM | 0.513 / 0.497 | 0.522 / 0.516 | 0.529 / 0.494 | 0.501 / 0.500 | 0.501 / 0.499 |
| L6 AUC leak / clean | LR | 0.529 / 0.501 | 0.541 / 0.511 | 0.526 / 0.479 | 0.509 / 0.496 | 0.508 / 0.502 |
| L7 best-of-50 test1 − test2 | GBM | +0.033 | +0.018 | +0.021 | +0.038 | +0.023 |
| L7 drift-adjusted (R10 diagnostic, not registered): (best1 − med1) − (best2 − med2) | GBM | +0.038 | +0.049 | +0.009 | +0.019 | +0.008 |
| clean D: AUC / ΔLL% vs CLIM | GBM | 0.519 / -2.32 | 0.517 / -8.41 | 0.569 / -10.65 | 0.509 / -1.05 | 0.488 / -1.00 |
| clean D: AUC / ΔLL% vs CLIM | LR | 0.565 / +0.81 | 0.509 / -1.60 | 0.525 / -5.34 | 0.503 / -0.21 | 0.511 / +0.04 |
| clean V: AUC / ΔLL% vs CLIM | GBM | 0.754 / +15.94 | 0.728 / +5.83 | 0.611 / +0.24 | 0.684 / +8.41 | 0.895 / +41.58 |
| clean V: AUC / ΔLL% vs CLIM | LR | 0.762 / +15.91 | 0.749 / +17.30 | 0.643 / +4.46 | 0.672 / +6.41 | 0.880 / +37.14 |

**With 95 % day-block bootstrap CIs (all five datasets; `out/tables.md`).** The cell format is
inflation [CI] (clean AUC → leaky AUC).

| Trap | model | NQL_1h | ES_1h | CL_1h | BTC_1h | NQL_5m |
|---|---|---|---|---|---|---|
| L2_pivot | GBM | +0.028 [+0.017, +0.040] (0.516→0.544) | +0.010 [-0.002, +0.021] (0.518→0.528) | +0.000 [+0.000, +0.000] (0.569→0.569) | +0.037 [+0.030, +0.043] (0.509→0.546) | +0.043 [+0.036, +0.050] (0.488→0.531) |
| L2_pivot | LR | +0.021 [+0.004, +0.039] (0.565→0.586) | +0.029 [+0.015, +0.042] (0.508→0.536) | +0.021 [+0.001, +0.037] (0.523→0.544) | +0.043 [+0.033, +0.052] (0.503→0.546) | +0.045 [+0.030, +0.060] (0.510→0.556) |
| L3_htf | GBM | +0.361 [+0.314, +0.411] (0.508→0.869) | +0.275 [+0.205, +0.349] (0.576→0.851) | +0.288 [+0.196, +0.382] (0.545→0.834) | +0.338 [+0.321, +0.356] (0.517→0.855) | +0.217 [+0.194, +0.241] (0.494→0.711) |
| L3_htf | LR | +0.299 [+0.249, +0.352] (0.564→0.863) | +0.314 [+0.239, +0.382] (0.562→0.876) | +0.306 [+0.196, +0.404] (0.534→0.840) | +0.342 [+0.322, +0.362] (0.504→0.846) | +0.150 [+0.121, +0.178] (0.508→0.658) |
| L5_prank | GBM | -0.026 [-0.086, +0.031] (0.517→0.490) | +0.082 [+0.013, +0.161] (0.493→0.576) | +0.010 [-0.068, +0.097] (0.487→0.496) | +0.012 [-0.012, +0.038] (0.506→0.519) | +0.003 [-0.017, +0.022] (0.495→0.498) |
| L5_prank | LR | +0.008 [-0.003, +0.019] (0.555→0.563) | +0.013 [-0.030, +0.056] (0.531→0.544) | +0.024 [-0.019, +0.077] (0.526→0.549) | +0.012 [+0.002, +0.021] (0.501→0.512) | -0.002 [-0.010, +0.006] (0.512→0.510) |
| L8_nopurge | GBM | -0.002 [-0.011, +0.005] (0.519→0.516) | -0.001 [-0.014, +0.013] (0.517→0.516) | +0.013 [+0.000, +0.026] (0.569→0.582) | +0.002 [-0.000, +0.005] (0.509→0.512) | -0.002 [-0.006, +0.002] (0.488→0.486) |
| L8_nopurge | LR | -0.001 [-0.002, +0.001] (0.565→0.564) | -0.000 [-0.005, +0.004] (0.509→0.509) | +0.003 [-0.001, +0.007] (0.525→0.527) | -0.000 [-0.000, +0.000] (0.503→0.503) | +0.000 [+0.000, +0.001] (0.511→0.511) |
| L9_timing | GBM | +0.052 [+0.036, +0.067] (0.515→0.566) | +0.041 [+0.018, +0.064] (0.520→0.560) | +0.050 [+0.021, +0.074] (0.554→0.604) | +0.081 [+0.071, +0.089] (0.510→0.590) | +0.091 [+0.079, +0.101] (0.488→0.579) |
| L9_timing | LR | +0.051 [+0.024, +0.079] (0.564→0.615) | +0.069 [+0.037, +0.101] (0.510→0.579) | +0.051 [+0.017, +0.083] (0.522→0.574) | +0.093 [+0.080, +0.108] (0.503→0.597) | +0.083 [+0.061, +0.102] (0.510→0.593) |
| L5b scaler on train+test | LR | +0.0002 | +0.0001 | -0.0003 | -0.0000 | +0.0001 |

**L7 (test-set reuse) in detail** (`out/tables.md`; the medians are of the 50 variants; R10 diagnostic in the last
two columns from `redteam_R10/out/r10_l8_l7.json`):

| Dataset | best variant: test1 → test2 (registered inflation) | median variant test2 | median test2 − median test1 (period drift) | drift-adjusted inflation |
|---|---|---|---|---|
| NQL_1h | 0.527 → 0.494 (+0.033) | 0.485 | +0.005 | +0.038 |
| ES_1h | 0.542 → 0.524 (+0.018) | 0.525 | +0.032 | +0.049 |
| CL_1h | 0.605 → 0.584 (+0.021) | 0.500 | -0.012 | +0.009 |
| BTC_1h | 0.548 → 0.510 (+0.038) | 0.503 | -0.020 | +0.019 |
| NQL_5m | 0.519 → 0.496 (+0.023) | 0.489 | -0.015 | +0.008 |

- The registered statistic, best1 − best2, mixes two things: the selection effect and the change in difficulty
  between the test1 and test2 periods. When test2 is harder for *every* variant (the median falls), the registered
  value overstates the selection effect, and vice versa. Netting out the median's change gives 0.008-0.049.
  On CL_1h and NQL_5m the drift-adjusted value is below 0.01. Each is a single draw (§6 H).
- On NQL_1h and ES_1h the *median* variant scores below 0.5 on test1 (0.479, 0.494): the 50 variants are noise
  around 0.5, as expected for direction.

**L8 as implemented cannot leak (R10 finding; `redteam_R10/r10_l8_l7.py` → `redteam_R10/out/r10_l8_l7.json`).**
- `PREREG.md` registers L8 as "train = rows with t < T0 (labels run into the test period), test = t ≥ T0, vs CLEAN".
  The code instead scores both models on the clean protocol's Test rows, t ≥ T0 + H.
- The "leaky" training set adds only the H = 20 rows t ∈ [T0 − H, T0). Their labels end at bar T0 + H − 1, one bar
  *before* the first scored decision at T0 + H. So in the implemented comparison no training label overlaps any test
  row's label window: the trap is structurally null, and the numbers above measure only how much a model changes
  when it gets 20 more recent, legitimately resolved rows.
- R10 re-ran L8 three ways on all five datasets (the first reproduces the implemented values exactly):

  | Dataset | GBM implemented (t ≥ T0 + H) | GBM as registered (t ≥ T0) [95 % CI] | LR as registered | GBM on the 20 boundary rows only |
  |---|---|---|---|---|
  | NQL_1h | −0.002 | −0.002 | −0.001 | +0.133 |
  | ES_1h | −0.001 | +0.001 | +0.000 | +0.157 |
  | CL_1h | +0.013 | +0.013 [+0.001, +0.026] (p 0.044) | +0.003 | +0.031 |
  | BTC_1h | +0.002 | +0.002 | −0.000 | −0.156 |
  | NQL_5m | −0.002 | −0.002 | +0.000 | −0.033 |

- As registered, P1.8 still fails on CL_1h GBM (+0.013), but the cause is the GBM's sensitivity to 20 extra recent
  training rows on a short dataset, not label overlap: the implemented version has no overlap and gives the same
  number. The 20 boundary rows, where the leak would live, are far too few for an AUC (values of ±0.16 with both signs).
  **L8's magnitude is therefore not measured by T1.** Its mechanism is real and is measured in bulk by L1 (K-fold has
  a boundary at every fold).

**The trap catalogue: what each is, how big it was here, and how to prevent it.**

| # | Trap | Typical form on charts | Measured inflation (AUC) | Prevention |
|---|---|---|---|---|
| L1 | Shuffled / unpurged K-fold CV | `KFold(shuffle=True)` on overlapping-label rows | GBM **+0.05 to +0.19**; LR +0.011 to +0.049. Purging adds almost nothing over blocked folds (BLK ≈ PBLK) because 5 blocks have few boundaries | Blocked, purged (≥ H) and embargoed walk-forward or CPCV; never shuffle |
| L2 | Centred (repainting) pivot | a swing flag placed at the pivot bar, using the 5 bars after it (`ta.pivothigh` drawn with an offset) | +0.000 to +0.045 | Use the flag only from the confirmation bar (t + right length) |
| L3 | HTF look-ahead | the current day's final high/low/close: `request.security(..., lookahead_on)` without `[1]` | **+0.15 to +0.36** (clean ≈ 0.49-0.58 → leaky 0.66-0.88) | `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)`, or completed-period values only |
| L4a | HMM smoothing | `predict_proba` (forward-backward) used as a feature | −0.003 to +0.011 | Forward filter only (T0: smoothed differs from filtered by up to 0.45) |
| L4b | HMM fitted on all bars | parameters estimated with Test data | −0.004 to +0.006 | Fit on the training window only |
| L5 | Full-sample normalisation of a level | percentile rank of price over the whole dataset | −0.026 to +0.082 (wide CIs) | Rolling or training-only statistics |
| L5b | Scaler fitted on train + test | `StandardScaler().fit(X_all)` | ≤ 0.0003 (LR) | Fit scalers on training rows only. Negligible here, but it compounds with other leaks |
| L6 | Feature selection on all rows | pick the 10 of 200 *noise* columns most correlated with y over all data | pure noise reaches AUC **0.508-0.541** (LR) and 0.501-0.529 (GBM), clean 0.479-0.516; larger on short datasets | Select inside the training fold only. Count the selection as trials |
| L7 | Test-set reuse | pick the best of 50 GBM variants on test1 | test1 − test2 = **+0.018 to +0.038** (5/5 datasets); +0.008 to +0.049 after netting out period drift (R10) | One untouched final Test, scored once (E15 discipline); DSR / Holm for the rest |
| L8 | No purge at the train/test boundary | training labels that run into the test period | −0.002 to +0.013 (single split), but **not a valid measurement**: as implemented, no training label overlaps a scored test row (R10, above) | Purge ≥ H; embargo. The effect scales with (boundary rows)/(test rows), hence small in one split and large in K-fold (L1) |
| L9 | Decision-time misalignment | label measured from the open of bar t while the features use its close | **+0.04 to +0.09** | Label from the first tradable price after the decision (the next open) |

**Traps not measured here** (each is a known mechanism; magnitudes **not tested here**):
- **L10, roll adjustment.** Back-adjusted continuous futures shift every past price by later roll gaps.
  - Features using price *levels*, or log returns under additive (Panama) adjustment, then depend on future rolls.
  - Price differences and ATR ratios are invariant to an additive shift. A rolling-window rank is invariant unless a
    roll falls inside the window.
  - TradingView continuous futures are not back-adjusted by default (`calib_ml` §0.2, TradingView help centre via
    search [OD, study-verified]). The research data (adjusted) and the chart data (unadjusted) therefore differ, which is
    a train/serve skew.
- **L11, centred data cleaning.** Outlier filters with centred windows, or interpolation of bad prints using later bars.
- **L12, non-temporal permutation in boosting** (CatBoost ordered statistics with a random permutation, target encoding
  over all rows).
- **L13, early stopping on Test** or on an unpurged validation fold.
- **L14, instrument and period selection after seeing results.** E15 counts this as a variant.
- **L15, timestamp convention.** Bar-open versus bar-close stamps, and session-date mapping. E15 shifts ET bar-close
  stamps by −1 minute.
- **L16, realtime versus history in Pine.** Intrabar updates of a learner when it is not gated by `barstate.isconfirmed`.
- **L17, events confirmed later but stamped earlier** (swing points, "valid" order blocks, completed patterns): the L2
  family.
- **L18, session-final quantities** (the day's VWAP, the session's range) used intraday: the L3 family.

### G. Reliability
- The big three replicate on 5/5 datasets and both learners: L3 (≥ 0.15), L9 (≥ 0.04) and L1 for the GBM (≥ 0.05).
- The small traps (L2, L4, L5, L8) vary in sign and have CIs that often include 0. They are small *in these
  configurations*, not harmless in general. (L8 is not measured at all, see the R10 finding in F.) Their size grows
  with:
  - the share of leaked rows (L8);
  - the informativeness of the leaked future (L4: the HMM's high-variance states last about 2 bars, so smoothing leaks
    little);
  - dataset brevity (L6).

### H. Failure (of the measurement)
- One split per dataset.
- AUC is the only inflation metric; log-loss inflation was not pre-registered.
- The CME 1 h sets cover about 13 months.
- The L7 inflation is a single draw of the "best-of-50" statistic, and the registered statistic mixes selection with
  the test1 → test2 change in period difficulty (R10, F).
- L8 as implemented compares two training sets whose labels all resolve before the first scored test row, so it cannot
  show leakage (R10, F).

### I. Validation
Pre-registered predictions P1.0-P1.9 are scored in §8.2. Several failed, which means the prior magnitudes were wrong.
They are reported, not hidden.

### J. APEX integration
- Module 01 (Data Integrity) and Module 13 (HTF Engine): enforce L3 (`[1]` + `lookahead_on`) and L15.
- Module 03 (Market Structure): L2/L17 (confirmation-bar stamping).
- Module 15 (Feature Registry): each feature carries its causality class and its earliest valid bar (§6A).
- The validation stack (`apex/validation/`): L1, L5-L8 and L13 as mandatory protocol checks; the prefix test as a
  universal no-look-ahead check, which E9, E15 and T3 already use.

### K. Sources
Kaufman et al. 2012 [from knowledge]. López de Prado 2018 ch. 7 [study-verified]. Bergmeir, Hyndman & Koo 2018 [verified
here]. Prokhorenkova et al. 2018 [verified here]. Gençay 2026 [study-verified]. Pine `request.security` look-ahead idiom
[OD, `MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md`]. K3 T1 [this study].

---

## 6A. Feature engineering (spec 18.1): the candidate features, their causality and their leak traps

*Added by R10.* Spec 18.1 lists sixteen candidate features and says "Prevent leakage. Do not calculate features using
future bars or future-confirmed events." The first version covered the traps (§6) but did not map the features. The
table below does that.
- The definitions are E15's (A5, "computed at the close of t from bars ≤ t") and T1's (`k3lib.features`). R10 read the
  T1 code (causal) but did **not** audit E15's feature code; E15's own prefix tests are its evidence.
- "Earliest valid bar" is the first bar whose close may use the value in a decision.
- Usefulness evidence is for E15's target (a), a touch within 20 bars, unless stated. E15's ablation found that no group
  contributes on ≥ 7/12 datasets (E15 B.5).

| # | Spec 18.1 feature | Causal definition here | Causality class; earliest valid bar | Leak traps (§6) | Evidence in this project | Level |
|---|---|---|---|---|---|---|
| 1 | Returns | (C_t − C_{t−k})/ATR14, k = 1, 5, 20 (T1); roc10 (E15) | close of bar t | L9 (label from the open of t: +0.04 to +0.09 AUC); L10 (log returns under additive roll adjustment, not measured) | direction AUC ≈ 0.49-0.57 (T1 clean D); E15 (b) 0/12 | L2 |
| 2 | ATR | Wilder RMA of the true range, 14 (and 100 for ratios) | close of t, after a warm-up of a few × 14 bars | L5b (full-sample scaling: ≤ 0.0003); invariant to additive roll shifts | the unit of every distance (§2 D8) | L2 |
| 3 | Realized volatility | rvr = ln(rv20/rv100) (E15); lvr = ln(ATR14/ATR100) | close of t | the V *label* uses the forward 20-bar Σr²; a feature must never include it | clean V AUC 0.61-0.90 (T1); VOLATILITY group helps on 2/12 (LR) and 4/12 (GBM) (E15) | L2 |
| 4 | Momentum | momchg, stretch (incl. RSI − 50), roc10 (E15); rsi, ema20d (T1) | close of t | centred or zero-lag smoothers that use later bars (the L2 family) | MOMENTUM 0-1/12 (E15); 22 momentum features span about 2.6 dimensions (E9) | L2 |
| 5 | Trend efficiency | ser20 = (C_t − C_{t−20})/Σ\|ΔC\| over the last 20 bars | close of t | none specific | TREND 0-1/12 (E15) | L2 |
| 6 | Distance to VWAP | (C − VWAP)/ATR, VWAP anchored at the session start, bars ≤ t | close of t (provisional intrabar) | L18 (the session's final VWAP used intraday); L15 (session-date mapping) | in VOLUME, 0-1/12 | L2 |
| 7 | Distance to liquidity | ln(d/ATR) to the nearest level *untaken as of t* (log_d, ld_opp, ld_up/ld_dn) | close of t, using only levels already confirmed (a swing level from its confirmation bar p + R) | L2/L17 (a level used from its pivot bar: L2 measured +0.000 to +0.045); L3 (the current day's high/low) | log_d dominates permutation importance (about 198 milli-nats vs < 15 for every other feature); LIQUIDITY 4/12 (E15) | L2 on L3 levels |
| 8 | FVG size | signed size in ATR of the most recent FVG formed in the last 20 bars (fvg_last) | the close of the third bar of the pattern | stamping the gap at its middle bar, one bar early (L17 family; **not measured here**) | inside LIQUIDITY; no separate test | L3 event, L2 size |
| 9 | Sweep magnitude | largest penetration (ATR) of an active untaken level over t−2..t with the close back across it (sweep) | close of t; the level must have been untaken before the sweep | using levels created after the sweep, or a "reclaim" confirmed later (L17; **not measured here**) | inside LIQUIDITY; no separate test | L3 event, L2 size |
| 10 | Structural state | struct ∈ {−1, 0, +1} from L = R = 5 pivots; struct_age; choch | a pivot at bar p is valid only from p + 5 | L2 (centred pivot): +0.000 to +0.045 AUC | STRUCTURE 0-1/12 (E15) | L3 |
| 11 | Relative volume | rvol_tod (same clock time over 20 sessions), rvol5 (E15); ln(V/SMA100(V)) (T1) | close of t (the open bar's volume is partial) | L16 (partial realtime volume vs complete history); vendor differences | VOLUME 0-1/12; rvol_tod needed Dev-median imputation on about 5 % of 5 m rows in T2 (§4 F) | L2 |
| 12 | Session | session dummies; sin/cos of the ET hour | known in advance (calendar) | L15 (bar-open vs bar-close stamps; DST) | CONTEXT 3/12 (LR), 2/12 (GBM) (E15) | L1 |
| 13 | Regime | forward-filtered HMM state probabilities, parameters fitted on training bars only (E15) | close of t, filter only | L4a smoothing (−0.003 to +0.011), L4b full-sample fit (−0.004 to +0.006) | HMM +0.01 % (0/12); states are "quiet vs one big bar" (E15) | L4 |
| 14 | Range position | pd_pos (prior *completed* day); day_pos (session high/low *so far*); swing_pos (confirmed swings); hi50d/lo50d (T1) | close of t; pd_pos from the completed prior day | L18 / L3 (the session's final high/low used intraday) | inside LIQUIDITY/STRUCTURE; no separate test | L2 |
| 15 | HTF alignment | htf_ema = sign(HTF close − HTF EMA20), htf_struct, from the last *completed* HTF bar (`expr[1]` + `lookahead_on`) | close of t; HTF value fixed at the last completed HTF bar | **L3: +0.15 to +0.36 AUC** when `[1]` is omitted | TREND/STRUCTURE 0-1/12 (E15) | L2 |
| 16 | Target path resistance | path_stack (untaken levels between C and the target), path_fvg (opposing untouched FVGs on the path), nlev_up3/dn3 | close of t, confirmed levels only | as for 7 and 8 | inside LIQUIDITY (4/12) | L2 on L3 inputs |

Rules this implies for Module 15 (Feature Registry):
- Every feature carries its causality class (close-of-bar, confirmed-event at p + R, completed-HTF, calendar, model
  state) and its earliest valid bar, and has a Pine-versus-Python parity test (§7 H).
- Event features (FVG, sweep, swing, structure) are stamped at their **confirmation** bar, never at the bar they describe.
- Only the five traps L2, L3, L4, L5 and L9 have measured magnitudes here. The FVG/sweep stamping and roll-adjustment
  traps are mechanisms, **not tested here**.

---

## 7. Deployment protocol: train externally → walk-forward → freeze → export → verify → monitor → retire

### A. Concept
This is the only route by which a fitted model may enter APEX (spec 18.2). Every step leaves an artefact, so that a
reviewer can reproduce the deployed numbers from raw data.

### B. Foundation
- E15 A9 (the deployment rule).
- `calib_ml` CAL-2 (peeking-safe verdicts with confidence sequences: Howard, Ramdas, McAuliffe & Sekhon 2021 [PR,
  study-verified]) and CAL-4 (gated online Platt: Gupta & Ramdas 2023 [PR, study-verified]).
- Collins et al. 2016 (calibration sample sizes) [study-verified].
- K3 T2/T3.

### C. Mechanism
Separating fitting (offline, reproducible, auditable) from inference (Pine, frozen, monitored) removes the on-chart
failure modes:
- plan-dependent histories;
- intrabar weight drift;
- unverifiable claims of "adaptive AI".

Monitoring keeps the frozen model honest after deployment.

### D. Mathematics of the gates
1. **Pre-registration.** A frozen document with a hash and timestamp, written before any outcome (E15 and K3 practice).
2. **Walk-forward with purge and embargo.** Folds k = 1..K with training {t : t + H < start_k − embargo} and validation
   {start_k ≤ t < end_k}. One untouched final Test, scored once.
3. **The deployment rule (E15 A9, adopted unchanged).** The model must:
   - beat a *strong* heuristic benchmark (not just a weak one) with Holm-adjusted p < 0.05 on ≥ 7/12 datasets and
     ≥ 4 instruments;
   - have every standardised |coefficient| ≥ 0.05 keep its sign in ≥ 4/5 fits on ≥ 2/3 of datasets;
   - have a Test calibration slope in [0.8, 1.25] on ≥ 2/3 of datasets;
   - pass with a pooled, asset-class fit as well.
4. **Freeze and export.**
   - Coefficients, scaler statistics, feature definitions, the clip range and the version go into a JSON file such as
     `deploy_candidate.json` (E15's name).
   - A **generator** writes the Pine constants from the JSON, as `t3_build.py` does. Hand transcription is forbidden.
5. **Parity.** A Pine-runtime run (PineTS here; TradingView when available) is compared bar by bar with the Python
   reference.
   - Tolerance 10⁻⁹ relative, *after* accounting for known runtime semantics (§4: PineTS rounds reassigned floats to
     10 decimals).
   - Plus a prefix test with ≥ 6 cuts: 0 mismatches.
6. **On-chart monitor** (prequential, not learning). For each resolved decision, accumulate:
   - ΔLL_t = ℓ(benchmark) − ℓ(model) per resolved row;
   - calibration-in-the-large CITL = Σ(y − p)/n, with a shrunk display (m = 50 pseudo-rows, as in E4).
   Report a running mean with a time-uniform confidence sequence, `calib_ml` CAL-2:
   u(v) = √((v + ρ) ln((v + ρ)/(α²ρ))), which allows continuous monitoring without peeking inflation. Use block-sums
   of ≥ H bars to respect overlap.
7. **Retirement rule (proposed; not tested here).** Flag "model not supported on this chart" when the confidence
   sequence for the mean ΔLL excludes 0 on the negative side, or |CITL| exceeds 0.10 with n ≥ 200 resolved rows
   (Collins et al.: ≥ 100 events and ≥ 100 non-events). Then fall back to the benchmark.
8. **Labelling.**
   - The output is "Calibrated touch probability (model v·, fitted offline on …)" only when gates 3-5 passed.
   - Otherwise a heuristic score is labelled "Draw Score" (E15 D2).
   - Never "AI" or "machine learning" for a heuristic (Prohibition 5). Never "probability" for an uncalibrated score
     (Prohibition 6).

### E. Data
- Gates 2-3: the E15-type multi-dataset panel.
- Gate 6: the chart's own resolved decisions, which need the delayed-label queue. That is the same machinery as
  `k3_sgd.pine` without the update step.

### F. Implementation (offline and Pine)
- **Offline:** E15's `e15deploy.py` (it decides and writes, or does not write, the candidate), K3's `t3_build.py`
  (generator) and `t3_verify.py` (parity + prefix).
- **Pine:** constants generated into a clearly delimited block; a `var` FIFO of (p_t, t, target level) for resolution;
  running sums for ΔLL and CITL; a table row in Module 26.

### G. Reliability
- Gates 1-5 are mechanical and were exercised end to end in K3 T3, with a null model.
- Gate 6's statistics come from `calib_ml` (null simulations: peeking-safe ≤ 1.4 % false alarms under the confidence
  sequence, against 10-20 % for naive z ≥ 2).

### H. Failure
- Train/serve skew in feature definitions: the most likely real-world failure. Every feature needs a Pine-versus-Python
  parity test.
- TradingView's unadjusted continuous futures versus adjusted research data (L10).
- Plan-dependent history length changes the monitor's n. The display must show n.
- Monitor drift caused by the chart's own regime is a legitimate signal, not a bug.

### I. Validation
- This protocol was applied to E15 LR15, and it **stopped deployment** at gate 3 (sign stability 7/12).
- It was applied to K3's prototypes for gates 4-5. Parity and prefix passed, with the attributed emulator rounding.

### J. APEX integration
- Modules 21 (Calibration Engine: holds only gate-passed parameters), 26 (monitor display) and 01 (data integrity:
  adjustment mode check).
- Protocol: INCLUDE-CORE. The on-chart monitor is the one ML-adjacent component that every probability output needs.

### K. Sources
E15 §A9, §D2 [project]. `calib_ml.final.md` CAL-2, CAL-4 (Howard et al. 2021; Gupta & Ramdas 2023; Collins et al. 2016)
[study-verified]. K3 T2, T3 [this study].

---

## 8. Pre-registered tests in this study: outcomes against predictions

### 8.1 T0: mathematical and numerical fidelity (`t0_math.py`, `t0b_hessian_step.py`, `t0c_knn_variance.py`)

| Check | Tolerance | Result | Verdict |
|---|---|---|---|
| Logistic gradient vs central finite differences | ≤ 10⁻⁶ rel | 4.7 × 10⁻¹¹ | pass |
| Logistic Hessian vs second differences | ≤ 10⁻⁶ rel | 5.1 × 10⁻⁶ at h = 10⁻⁵; 5.5 × 10⁻⁸ at h = 10⁻⁴ | **fail as registered**; cause: FD roundoff (K3-D1) |
| Pine-style coefficient evaluation vs `predict_proba` | ≤ 10⁻¹² | 2.2 × 10⁻¹⁶ | pass |
| Tree → nested-if export (depth 3, depth 6) | 0 mismatches | 0, 0 (8 and 47 leaves) | pass |
| HMM scaled forward vs brute force (T = 8; K = 2, 3) | ≤ 10⁻¹² | 5.0 × 10⁻¹⁶, 5.6 × 10⁻¹⁶ | pass |
| HMM log-likelihood vs hmmlearn | ≤ 10⁻⁸ rel | 2.5 × 10⁻¹⁶ (sim), 1.2 × 10⁻¹⁴ (NQL_1h) | pass |
| Unscaled forward underflow (NQL_1h) | report | α = 0 at T = 262 | reported |
| Filtered vs smoothed (NQL_1h) | report | max 0.454, mean 0.058, 12.0 % > 0.2, 5.7 % label flips | reported |
| GMM responsibilities; PCA projection | ≤ 10⁻¹⁰ | 1.8 × 10⁻¹⁵; 8.9 × 10⁻¹⁶ | pass |
| NB duplicate feature: slope ratio 2.00 ± 0.05; calibration slope ≈ 0.5 | as stated | 2.000; 0.511 | pass (R10: the ratio is 2 by construction, since naive Bayes adds the same log-likelihood ratio twice; it checks the code, not a property of data. The 0.511 calibration slope is the informative part) |
| SGD delayed-label Pine form vs numpy | ≤ 10⁻¹² | 2.2 × 10⁻¹⁶ | pass |
| kNN vote noise (T0c, added) | descriptive | excess 0.0268 nats at k = 16 … 0.0025 at k = 200 | reported |

### 8.2 T1: leakage-trap magnitudes (five datasets; L7 on 5/5 after the R10 completion run)

| Prediction | Result | Verdict |
|---|---|---|
| P1.0 clean D: AUC ∈ [0.47, 0.53] and ΔLL ≤ +0.5 % for both models on 5/5 | NQL_1h LR AUC 0.565, ΔLL +0.81 %; CL_1h GBM AUC 0.569 (ΔLL −10.65 %). 3/5 datasets inside | **fail** (no significance test of the NQL_1h LR value was registered; E15's day-block test of the same instrument's direction found no skill) |
| P1.1 SHUF − PBLK ≥ 0.02 (GBM) on ≥ 4/5; < 0.01 (LR) on ≥ 4/5 | GBM 5/5 (+0.05 to +0.19); LR 0/5 (+0.011 to +0.049) | GBM pass; **LR fail** (shuffling leaks even into a linear model, through regime-specific intercepts) |
| P1.2 L2 ≥ 0.03, both models, 5/5 | 2/5 (BTC, NQL_5m) | **fail** |
| P1.3 L3 ≥ 0.10 on 5/5 | 5/5 (min +0.150) | pass |
| P1.4 D: smoothed − filtered < 0.01 on ≥ 4/5 | GBM 4/5, LR 5/5 | pass |
| P1.4 V: clean AUC ≥ 0.60 on ≥ 4/5 | 5/5 (0.61-0.90) | pass |
| P1.4 V: smoothed − filtered ≥ 0.01 on ≥ 3/5 | GBM 1/5 (CL +0.010), LR 0/5 | **fail** |
| P1.4 parameter leak \|Δ\| < 0.005 on ≥ 4/5 | D 5/5 both; V GBM 4/5, LR 5/5 | pass |
| P1.5 L5 ≥ 0.02 on ≥ 3/5 | GBM 1/5, LR 1/5 | **fail** |
| P1.6 L6 leaky LR AUC ≥ 0.52 on ≥ 4/5; clean \|AUC − 0.5\| < 0.015 on ≥ 4/5 | leaky 3/5 (short sets only); clean 4/5 (both models) | **leaky part fail**; clean part pass |
| P1.7 L7 ≥ 0.01 on ≥ 4/5 | 5/5 (+0.018 to +0.038; BTC_1h +0.038 and NQL_5m +0.023 completed by R10) | pass. *R10 caveat:* netting out the period drift of the median variant gives 3/5 ≥ 0.01 (CL_1h +0.009, NQL_5m +0.008); this diagnostic was not registered |
| P1.8 L8 \|Δ\| < 0.005 on 5/5 | 4/5 (CL GBM +0.013); the same 4/5 when re-run as registered (test t ≥ T0, R10) | **fail** as registered. *R10:* the implemented comparison has no label overlap, so neither version measures leakage; the CL value is GBM sensitivity to 20 extra recent rows (§6 F) |
| P1.9 L9 ≥ 0.02 on 5/5 | 5/5 (min +0.041) | pass |

### 8.3 T2: online learners on E15's rows (12 datasets)

| Prediction | Result | Verdict |
|---|---|---|
| P2.1 HEUR1 Test LL within 0.001 of E15; LR15F ΔLL within 0.3 pp | max \|ΔLL_HEUR1\| 0.0001; LR15F identical to 2 decimals on 12/12 | pass (exact reproduction) |
| P2.2 \|SGD-W − LR15F\| ≤ 0.5 pp on ≥ 80 % of datasets | 3/12; SGD-W *worse* on 9/12 (by 0.6-3.7 pp) | **fail**: online updating after a good fit hurts |
| P2.3 SGD-0 below LR15F on ≥ 70 % | 9/12 (75 %) | pass |
| P2.4 SGD-0H ≥ SGD-0 on ≥ 60 % | 0/12 | **fail**: the offset imposes slope 1 on an over-confident heuristic |
| P2.5 KNN-16000 > KNN-250 on ≥ 70 %; every KNN < LR15F on ≥ 80 %; KNN-250 < 0 on ≥ 80 % | 12/12; 11/12; 12/12 | pass |
| P2.6 online b20 beats CLIM with p < 0.05 on ≤ 1 dataset | 0/12 | pass |

### 8.4 T3 and deviations from the pre-registration

T3 verdicts: validator 0 errors on 5/5; PineTS runs without runtime error on 7/7 configurations (after K3-D3);
parity passes on 5/7 and fails on 2/7, both attributed exactly to PineTS rounding (K3-D4); prefix test 0 mismatches on
5/5.

| ID | Deviation | Both versions | Effect |
|---|---|---|---|
| K3-D1 | Hessian FD tolerance failed; a step-size sweep was added (`t0b_hessian_step.py`) | registered: one check at h = 10⁻⁵; added: h ∈ {10⁻⁵, 10⁻⁴, 10⁻³, 10⁻²} | Reported as a fail of the registered check, with its cause |
| K3-D2 | Run 1 stopped (usage limit) during the BTC_1h and NQL_5m T1 runs; both re-ran unchanged (`out/code_sha256_rerun_t1.txt`); the logs of run 1 are kept as `out/log_t1_*_interrupted.txt` | no change to code or definitions | BTC_1h and NQL_5m L2-L9, L1 and L6 values were taken from the deterministic run logs. Every value the re-run has printed so far is identical to run 1. Their L7 and the CIs were still running when this report was written (machine load average about 40 on 4 cores). *Resolved by R10:* both runs completed with unchanged code (identical values, JSON written; §6 E) |
| K3-D3 | The kNN prototype used the identifier `by`; PineTS refused to transpile it (`"by" cannot be used as a variable or function name`). It was renamed `bl` in the generator; the static validator had passed it | first build: `by`; final: `bl` | No numeric effect; documents a validator blind spot |
| K3-D4 | Diagnostic added after verification run 1: `t3_diag.py`, the rounding probe and the exhaustive emulation searches | not registered | Attributes the SGD and HMM parity residuals exactly (max abs 0.0 under emulated semantics) |
| K3-D5 | The T3 tree has 7 leaves (min_samples_leaf 200 pruned one split), not 8 | registered "depth-3 tree" | None |
| K3-D6 | `t1_points.py` and `t_summary.py` (descriptive tables) added | not registered | None (reporting only) |
| K3-D7 (R10) | L8 implemented on test rows t ≥ T0 + H, registered as t ≥ T0 | registered: test = t ≥ T0; implemented: the clean Test rows | Found by R10. The implemented comparison cannot show label overlap; re-run as registered, the verdict (P1.8 fail on CL GBM) is unchanged (§6 F) |
| K3-D8 (R10) | Red-team diagnostics added: `redteam_R10/` (`r10_math.py`, `r10_l8_l7.py`, `r10_t2_nan.py`, `r10_t2_table.py`) | not registered | Descriptive checks only; no registered verdict changed except that P1.7 is now complete (pass) |

---

## 9. APEX integration: decisions by module (Part XIII)

| Module | What it takes from ML research | Decision |
|---|---|---|
| 01 Data Integrity | adjustment-mode check (L10); timestamp convention (L15) | INCLUDE-CORE (protocol) |
| 03 Market Structure | confirmation-bar stamping of swings (L2/L17) | INCLUDE-CORE (protocol) |
| 13 HTF Engine | `expr[1]` + `lookahead_on` only (L3) | INCLUDE-CORE (protocol) |
| 15 Feature Registry | causality class + earliest valid bar per feature (the spec 18.1 map, §6A); confirmation-bar stamping of event features; offline PCA redundancy audit (effective dimensions) | INCLUDE-CORE (tags); INCLUDE-OPTIONAL (PCA audit, offline) |
| 16 Regime Engine | not an HMM/GMM/cluster regime (E15 B.11, D3.7) | EXCLUDE ML regimes |
| 18 Directional Engine | no learned direction model (E15 (b); T2 b20; T1 clean D) | EXCLUDE |
| 19 Setup Engine | no ML filter (E15 (c); E16) | EXCLUDE |
| 21 Calibration Engine | frozen few-parameter maps (Platt or HEUR2-type spline + vol), fitted offline per asset class/TF; gated online Platt (`calib_ml` CAL-4) as protection; any multi-feature model only via §7 | INCLUDE-OPTIONAL (frozen logistic *form* as a calibration map); RESEARCH-ONLY (multi-feature) |
| 26 Debug and Diagnostics | prequential monitor (ΔLL vs benchmark, CITL, confidence sequence, n) | INCLUDE-CORE |
| — | on-chart learners (SGD, kNN), trees, forests, boosting, SVM, NB, deep nets, RL | RESEARCH-ONLY or EXCLUDE per §0 |

Wording for the product (spec 18.2, Prohibitions 5-6): "APEX contains no machine-learning model and no on-chart
learner. Its probabilities come from fixed, offline-fitted heuristic maps, monitored on the chart." This is unchanged
from E15 D2. K3 adds the evidence that the Pine-feasible learners do not change this conclusion.

---

## 10. Open issues

1. **TradingView-side verification** of the five prototypes (Profiler ms per bar, especially the kNN; float semantics of
   reassignment) is not possible here. PineTS's 10-decimal rounding on reassignment must not be assumed for TradingView.
2. ~~**T1 BTC_1h and NQL_5m L7** (test-set reuse): still running at the time of writing.~~ *Resolved by R10:* both
   completed (+0.038, +0.023); P1.7 passes 5/5 (§8.2). Still open: L8 has no valid measurement (§6 F), and the L7
   statistic should be registered in a drift-adjusted form, with several splits, in any follow-up.
3. **The HEUR2 + session follow-up** (E15 D3.3) with fresh data (CME after 2026-04-15) is the only pre-registerable
   model test with a plausible gain. It is a heuristic map, not ML.
4. **Not tested on data here:** RF, XGBoost, LightGBM, CatBoost, SVM, GMM, clustering, autoencoders, all neural and
   sequence models, and RL. Their exclusion rests on theory (§2 D3-D7), the E15 results for simpler learners, and the
   literature (§5), not on a K3 test.
5. **Roll-adjustment leakage (L10)** and **train/serve skew** between adjusted research data and unadjusted TradingView
   continuous contracts are not quantified.
6. **An NQL_1h logistic shows a clean direction AUC of 0.565** (ΔLL +0.81 %) in one 70/30 split. That is unregistered
   for significance and contradicted by E15's day-block tests. Record it as an unexplained single-split observation,
   not evidence.

## 11. Reproduction

```
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY=$SP/venv_K3_machine_learning/bin/python
cd apex/validation/python/kb/K3_machine_learning
sha256sum PREREG.md                      # b295ff35…aaf3 (== out/prereg.sha256)
OMP_NUM_THREADS=2 nice -n 10 $PY -I t0_math.py && $PY -I t0b_hessian_step.py && $PY -I t0c_knn_variance.py
OMP_NUM_THREADS=2 nice -n 10 $PY -I t1_leakage.py NQL_1h ES_1h CL_1h BTC_1h NQL_5m
OMP_NUM_THREADS=2 nice -n 10 $PY -I t2_online.py NQL_1h ES_1h YM_1h RTY_1h CL_1h BTC_1h NQL_15m NQL_5m NQ_5m ES_5m YM_5m RTY_5m
$PY -I t3_build.py && $PY -I t3_verify.py && $PY -I t3_diag.py   # needs $SP/pine_harness (pinets 0.13.1, validator 0.4.3)
$PY -I t_summary.py && $PY -I t1_points.py                       # tables
cd redteam_R10                                                   # R10 checks (descriptive)
$PY -I r10_math.py && $PY -I r10_t2_nan.py && $PY -I r10_t2_table.py
OMP_NUM_THREADS=3 nice -n 10 $PY -I r10_l8_l7.py NQL_1h ES_1h CL_1h BTC_1h NQL_5m   # about 5 min
```

T2 needs E15's `out/rows15_<ds>.pkl` (git-ignored; regenerate with E15's `e15run.py`). T1 and T3 read `apexdata` and
`amt_data/cme/NQ` respectively.

---

## Red-team review (R10)

Reviewer: R10, independent red team, 2026-12-10. Scope: completeness against the A-K template and spec Part X (18, 18.1,
18.2); fact-checking against the sources; re-derivation of the mathematics; re-running the author's tests; evidence
levels and source labels; Pine-feasibility claims against the documentation mirror. Method: the whole document, all of
`apex/validation/python/kb/K3_machine_learning/` and `PREREG.md` were read. The tests were re-run in an isolated scratch
copy of the directory with the K3 venv (`nice -n 10`). New checks are in `redteam_R10/` (descriptive, not registered).
Web searches used generic concept queries only.

**Verdict: pass with fixes.** The document's conclusions hold: no ML model is justified for APEX on this evidence; the
Pine-feasible learners do not change E15's verdict; the large leakage traps (L1, L3, L9) are real and large. The fixes
below correct one invalid test (L8), one wrong source attribution, one wrong claim about realtime behaviour, a formula
typo, several overstatements, and a missing spec item (18.1).

### Changes made to this document
1. **T1 completed (§0, §6 E-F, §8.2, §8.4, §10).** BTC_1h and NQL_5m were run to completion with unchanged code. L7 =
   +0.038 and +0.023, so **P1.7 passes 5/5** (+0.018 to +0.038). The point-estimate and CI tables are regenerated from
   five JSON files (`out/t1_points.md`, `out/tables.md`; the pre-R10 versions are kept as `*_preR10.md`).
2. **L8 is not a valid measurement (§6 F-H, §8.2, K3-D7).** As implemented, the scored test rows start at T0 + H and the
   extra "leaky" training rows' labels end at T0 + H − 1, so there is no overlap to leak. Re-run as registered (test
   t ≥ T0), the values barely move and P1.8 still fails on CL_1h GBM (+0.013 [+0.001, +0.026]); the cause is GBM
   sensitivity to 20 extra recent rows, not leakage.
3. **L7 drift diagnostic (§0, §6 F).** The registered statistic best1 − best2 mixes selection with the change in
   period difficulty. Netting out the median variant's change gives +0.008 to +0.049 (3/5 ≥ 0.01). Added as a
   diagnostic, not as a verdict.
4. **Realtime claim corrected (§4 H).** The prototypes' label `close > close[H]` uses the forming close on a realtime
   bar, so the SGD weights and the newest kNN label are provisional intrabar. Rollback (execution_model.md:137, 389,
   407; variable_declarations.md:1017, 1173) keeps the committed state equal to the historical one. The text now says
   so and recommends a `barstate.isconfirmed` gate or a one-bar-delayed label.
5. **Chen & Zimmermann (§5 D, K).** Their arXiv abstract argues that t-hurdles above 3 are "easily misinterpreted as
   evidence of publication bias" (shrinkage about 10-15 %, FDR below 10 %). The document had cited them *for* the
   hurdle. The row is split: the hurdle is attributed to Harvey-Liu(-Zhu), and C&Z are a counterpoint.
6. **HEUR2 parameter count (§0, §3.3 J, §3.6 J, §4 F).** "6 parameters" → 6 slopes, i.e. 7 fitted coefficients plus 5
   spline knots (E15 R10.7). LR15 vs HEUR1 noted as a marginal 7/12 (E15 R10.7).
7. **CITL (§2 H, §3.1 H).** E15 reports a *median* of about +0.06 to +0.09 logit, not a range for every model.
8. **Overstatements scoped (§0, §5 F).** "Compile against the v6 validator" → passes a static npm linter, not
   TradingView's compiler. "Direction cannot be learned" → no learner tested here learned it. "Leakage is the dominant
   way ML works" → true in these tests; the general claim is an inference. The GKX non-transfer argument is labelled
   L4 reasoning, not tested here.
9. **Formulas and numbers (§2 D3-D4, §3.3 D).** Sign-label design effect DE ≈ 14.6 for H = 20 (≈ 356 independent
   labels on NQL_1h, not only 260) added; the D4 SE formula stated. The kNN radius `k/n^{1/F}` was wrong; it is
   `(k/n)^{1/F}`, with a simulation (the 16th of 250 neighbours in 15 dimensions lies at 77 % of the median pairwise
   distance).
10. **Pine limits (§3.0, §4 H, §4 K).** Added: 10,000-bar buffers for OHLC and `time` (limitations.md:373); loaded
    chart bars by plan, 5,000-40,000 (limitations.md:413-420).
11. **T2 additions (§0, §4 F).** LR15F is significantly *worse* than climatology on 7/12 direction datasets and SGD-0 on
    4/12 (the first version gave only the kNN count). Caveat: Dev-median imputation of missing features (0-5 % of
    rows) means "nothing trained offline" is not strictly true for SGD-0 and the kNN.
12. **kNN timings (§0, §4 F).** R10's lighter-load PineTS timings (5.6 / 13.6 / 38.6 s) added; the B = 16,000, F = 15
    extrapolation is now about 10-45 minutes instead of "about 40 minutes".
13. **Source labels (§3.1 B/K, §3.3 B/K, §5 K).** Platt 1999 is a book chapter in an edited volume, not [PR]. §5 K
    lists exactly which sources R10 re-opened.
14. **§8.1.** The naive-Bayes slope ratio of 2.000 is an algebraic identity (a code check), not an empirical result.
15. **Spec 18.1 (new §6A; §1, §6 J, §9).** The sixteen candidate features of spec 18.1 are mapped to their causal
    definitions, earliest valid bar, leak traps, project evidence and evidence level.
16. **Reproduction (§11) and deviations (§8.4: K3-D7, K3-D8).**

### What R10 reproduced
- **Pre-registration:** `PREREG.md` SHA-256 `b295ff35…aaf3` equals `out/prereg.sha256` and `prereg_frozen.md`.
- **T0, T0b, T0c:** every value matches the author's JSON. The HMM log-likelihood relative error was 4.9 × 10⁻¹⁴ in
  the R10 run (author 1.2 × 10⁻¹⁴); both are far inside 10⁻⁸. The Hessian step sweep and the kNN vote-noise table are
  identical.
- **T1:** ES_1h re-run in full matches its JSON to about 10⁻¹⁶ with the current data loader. BTC_1h and NQL_5m: every
  value printed by both earlier runs reproduced exactly, then L7 and the CIs were added. The implemented L8 values
  reproduce exactly on all five datasets. P1.0-P1.9 verdicts were re-derived from the JSON files.
- **T2 (12 datasets):** all 2,748 numeric values in `out/t2_*.json` reproduced (max difference 2.2 × 10⁻¹⁶). The §4 F
  table (medians, counts, AUCs, slopes) and P2.1-P2.6 were recomputed independently (`redteam_R10/r10_t2_table.py`).
- **T3:** `t3_build.py` regenerates the five Pine files and `t3_reference.csv` byte-identically; the validator reports
  0 errors on 5/5; parity is identical (logit, tree and kNN pass; SGD 3.15 × 10⁻⁹ and HMM fail exactly as reported);
  the prefix test gives 0 mismatches on 5/5; the emulation searches give max abs 0.0 for the reported write-site
  combinations. An R10 PineTS probe confirms the 10-decimal rounding on reassignment (`:=`, `+=`, a reassigned `var`)
  and full precision on declaration.
- **Mathematics** (`redteam_R10/out/r10_math.json`): D2 mutual information and shares (0.029 %, 0.18 %, 0.72 %); D3
  design effects; D4 SE and MDE (0.6025, 0.5512, 0.5256, 0.5128); D5 breadth 287.5, IR 0.34 vs 3.79 (ratio 11.2); D6
  0.015 nats = 2.2 %; D7 exact excess at k = 16/63/126/200 (0.0268, 0.0076, 0.0039, 0.0025); the LSTM's 6,144
  parameters; MinBTL of about 5.0 years for 45 trials; 17,250 rows ≈ 862 independent labels; the 10,026-20,051 node
  token estimate.
- **Cross-references:** the E15, E9, K2, `calib_ml` and `skeptic` numbers quoted here match their sources, apart from
  the CITL wording and the HEUR2 count (fixed).
- **Web-verified by R10:** GKX (R²oos 0.33 % NN1, 0.40 % NN3), the López de Prado JPM quote, Krauss-Do-Huck 0.45 %/day
  pre-cost, Fischer-Krauss 0.46 %/day and Sharpe 5.8 pre-cost, Nagel's conclusion, Chen-Zimmermann's abstract.
- **Pine documentation lines:** limitations.md:25, 29, 314, 367, 373, 413-420; matrix.md:449, 495; array.md:1451
  (`array.sort_indices`); matrix.md:1043 (`matrix.mult`); loops.md:247 (`for … to … by`);
  other_timeframes_and_data.md:212-233 (the `[1]` + `lookahead_on` idiom).
- **Look-ahead audit of the code:** T1 features and targets are causal; the clean pivot is shifted by the right length
  (5); the L3 leak correctly uses the same day's final values; L9 is built correctly. T2 releases a label only at
  t + H, standardises causally (Welford) and lets only released rows into the kNN buffer. No leakage bug was found
  apart from the L8 design issue.

### Residual concerns (not fixed; for the reader)
- **One chronological split per dataset** in T1, and L7 is a single draw of a best-of-50 statistic. A follow-up should
  register L7 in drift-adjusted form over several splits, and redesign L8 (several boundaries, or purged vs unpurged
  K-fold) before quoting a magnitude.
- **TradingView itself was not testable:** its compiler, float semantics, realtime/rollback behaviour and Profiler
  times. All Pine evidence is from a static linter and an emulator.
- **Sources from knowledge:** several foundational references (Cox; Hoerl & Kennard; Tibshirani; Cortes & Vapnik;
  Cover & Hart; the neural-network papers; Kaufman et al.; Grinold & Kahn; Hastie et al.) were not re-opened by R7 or
  R10; their numbers are not quoted. Krauss-Do-Huck's 0.25 %/day after costs and the post-2001 decay, and Platt's
  venue, were not verified by R10.
- **The upstream study is wrong on Chen & Zimmermann:** `dev-notes/study/skeptic.final.md` (lines 370, 466) cites them
  for "t-hurdles above 3". This document is corrected; the study is outside R10's scope and is flagged here.
- **Data loader drift:** the loader and catalogue changed after K3 ran. Reproduction succeeded for every value R10
  re-ran (ES_1h in full; BTC_1h and NQL_5m in full; L8 on all five); NQL_1h and CL_1h T1 JSON files are from run 1.
- **E15's feature code was not audited by R10;** §6A relies on E15's definitions and its own prefix tests.
- **T2's Dev-median imputation** (up to about 5 % of rows on four 5 m datasets) is untested in its effect.
- **Timings are load-dependent** by a factor of about 3-4.5; only relative costs are meaningful.
- **Size:** the document is about 140 KB after R10, above the usual range for a knowledge-base entry; §0 remains the summary.
