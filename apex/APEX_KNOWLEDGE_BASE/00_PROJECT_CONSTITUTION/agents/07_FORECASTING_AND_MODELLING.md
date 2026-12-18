# 07 Forecasting and modelling: feature engineering, model selection, forecasting, calibration, machine learning and validation, agent synthesis

- **Role:** Agent 7, Quantitative Modelling Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-16.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine, with
  `apex/APEX_MATHEMATICS.md` ("MATH") for formulas, `apex/APEX_FORECASTING_SPECIFICATION.md` ("FS") for M20,
  `apex/APEX_FEATURE_REGISTRY.md` ("REG") for features and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` ("LEDGER") for
  the decision per concept; ARCH §20 supersedes the ledger where they differ. Where a source reads a definition
  differently, §14 "Disagreements" states both readings and which one governs.
- **Scope:** spec ∞ §16 (forecasting), §17 (the four kinds of number, calibration, uncertainty, ensembles), §18
  (machine learning, feature engineering, training versus deployment), §22 (feature registry) and §28 (validation),
  read as one modelling problem: what to predict, from which inputs, with which model, how to calibrate it, how to
  validate it, and what may run on the chart. Modules: M15 (feature registry), M17 (priors, ranking, Draw Score, race,
  ETA), M18 (structure state, "not a forecast"), M20 (forecast cone), M21 (calibration), M23 (records; **REMOVED by
  R-106**) and M26 (diagnostics); M02, M09 and M16 where they supply the unit, the volatility state and the regime label.
- **R-106 (ARCH §20.2, user decision 2026-12-16):** BUY/SELL is removed completely. M19 Setup, M22 Risk Assessment
  and M23 Signal Engine are not built: no markers, scenario, setup score, O7 marker/mirror/placebo ledgers, R records
  of markers, verdict (F-65 to F-67), stop, CRR, R:R or break-even. M20's path and cone are OFF by default and always
  grey; the cone coverage readout is the only R number left. This document was written before R-106 was recorded
  (verification note, 2026-12-17): its M19/M22/M23 mentions are kept for the record and marked **REMOVED by R-106**.
  The modelling content (targets, priors, OE50, the gate, learners, validation, MD1) stands. ARCH governs.

**How this relates to the topic documents.** The detail lives elsewhere; this document cites it and does not repeat it:
- KB19 `19_MACHINE_LEARNING/MACHINE_LEARNING.md` **[KB19 §n]** owns the learner catalogue, the leakage traps measured
  on real bars (its T1), the Pine-runnable online learners (T2), the five Pine prototypes (T3) and the deployment
  protocol (§7). Its code is in `apex/validation/python/kb/K3_machine_learning/`.
- KB20 `20_FORECASTING/FORECASTING.md` **[KB20 §n]** owns the six targets, the flat path, the U3 cone, its coverage,
  the magnitude target, invalidation and the self-check. Its check is cited as **[KB20-chk Part n]**.
- KB15 `15_PROBABILITY/PROBABILITY.md` **[KB15 §n]** owns typed numbers, first passage, OE50 (§7) and the gate (§9).
  KB31 `31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md` **[KB31 §n]**, KB32 `32_BACKTESTING/BACKTESTING.md`
  **[KB32 §n]** and `33_VALIDATION/VALIDATION_PLAN.md` **[VP §n]** own the signal machine, the backtest protocol and the
  Phase 6 plan. KB14 (statistics) and KB18 (information theory) are cited for single facts.
- Sibling deliverables: agent 05 (`05_QUANTITATIVE_MATHEMATICS.md`, **[AG05 §n]**, checks **[QM1]**-**[QM4]**) owns the
  arithmetic of OE50, the gate, dependence, cone coverage and scoring rules; agent 06
  (`06_VOLATILITY_REGIME_RESEARCH.md`, **[AG06]**) owns the volatility unit and the regime label. Neither is repeated.
- The atlas in `apex/MARKET_KNOWLEDGE_BASE/` is frozen and cited by section: `12_forecasting.md` **[atlas 12 §n]** and
  `13_probability_calibration.md` **[atlas 13 §n]**, including atlas 13's real-probe gate and calibrator test
  **[R8-G]** (§0.3).
- Experiments in `apex/research/experiments/`: E1 (forward paths), E3 (DOL priors), E4 (regime and calibration), E9
  (momentum redundancy), E15 (learners), E16 (setups) and E17 (horizons and targets), with their R10 red-team sections.

This document adds five things that only the modelling role can give:
1. **One model-selection ledger across experiments** (§1, §3): every target, the benchmark it had to beat, the best
   model tested, its number of fitted parameters and the result, in one table.
2. **The parameter budget of the shipped engine** (§8): what is fitted to outcomes offline (five numbers), what was
   selected or designed in experiments (about fifty constants), and what is estimated on the chart (bounded, typed estimators),
   with a rule for which on-chart estimators are admissible.
3. **Check MD1, the log-loss break-even of on-chart learning** (§7, §12): one piece of arithmetic and one simulation
   that put E4 (OE50's cost where the prior is right), E15 (LR15's 1 % margin), KB19 T2 (continued learning hurts) and
   atlas 13 [R8-G] (gated Platt versus OE50 on a broken base) on one scale.
4. **The life of a number from a research model to the chart** (§10) and **a map from each kind of uncertainty to its
   display** (§11).
5. Decisions tied to modules (§13), definition conflicts (§14) and open questions (§15).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. A mathematical identity is tagged "math": exact under its assumptions, with the market's fit to those assumptions a separate claim |
| Number types **K1-K4, R** | ARCH §7.1: K1 heuristic score; K2 rank; K3 uncalibrated or research-calibrated model estimate; K4 calibrated probability on this chart after the gate; R realised rate. "Measurement" = an L1/L2 number without a K type |
| Source class | [PR] peer-reviewed; [PRE] preprint or working paper; [DOC] official documentation; [EDU] educational or book; [PH] practitioner hypothesis |
| Verification | *search-verified*, *study-verified*, *verified by KB19* (KB19's author opened the paper or abstract), *atlas-verified*, *not opened*, *unverified*, as recorded by the internal document named. **No web search was run for this document**; every external source carries the status recorded by the internal document that cites it |
| Tags | [ARCH §8.2], [ARCH A-16] (ARCH §20 erratum), [ARCH R-41] (ARCH §20.2 ruling), [LEDGER C-06]; [MATH F-50]; [FS §1.2, FI-8]; [REG §10 RG-2, RI-10]; [VP §5 item 4]; [atlas 13 §3.1]; [E15 D2]; [E17 T2]; [KB19 §6A]; [KB20 §5]; [AG05 §n], [QM1]; **[MD1 Part n]** this role's check (§12) |
| ΔLL % | 100·(LL_benchmark − LL_model)/LL_benchmark, so **positive = the model is better** (E15, KB19). In [MD1] tables the sign is stated per column; in words, "costs" and "gains" are used |
| H | horizon in chart bars; every H-dependent object is keyed by H (ARCH §9.4) |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | **Direction over H bars is not forecastable with any tested method on these data.** 0 of 160 pre-registered tests at 8 horizons (AUC 0.49-0.53) [E17 T1]; 0 of 99 drift tests for the path [E1]; 0 of 12 datasets for every learner in E15; 0 of 36 learner × dataset cells in KB19 T2, where kNN, the frozen logistic and the online learner were significantly *worse* than climatology on 10, 7 and 4 of 12 [KB19 §0 item 2] | L2 | No direction probability, no sloped path, every directional weight 0 [ARCH §7.5]; M18 outputs a structure state labelled "not a forecast" (C-14) |
| 2 | **What carries skill is scale and distance geometry.** Touch within H: BSS 0.256 at H = 5 falling to 0.083 at H = 120; first passage: BSS 0.17-0.26; magnitude: pinball skill ≥ 0.02 only at H ≥ 40 on 1h/15m [E17; KB20 §2] | L2 | M17/M21 model the touch of a liquidity level from distance and volatility; M20 draws an empirical quantile cone; nothing else is modelled |
| 3 | **The signal budget is smaller than the cost of estimating a flexible model.** A feature with rank IC 0.05 is worth at most 0.18 % of log loss to an oracle; 15 free parameters on 500 independent labels cost ≈ 2.2 % [KB19 §2 D2, D6]; overlapping H-bar labels carry about n/H independent outcomes (design effect ≈ H for sums, ≈ 14.6 for 20-bar signs) [KB19 §2 D3] | math + L2 | Few-parameter models only; every learned number prints its n; probes are never counted as independent [ARCH §10.6] |
| 4 | **The strong benchmark decides model selection.** On the touch target no learner beat the 6-slope heuristic HEUR2; the best (LR15, 16 coefficients) gained +4.85 % over the 2-parameter HEUR1 but only +1.26 % over HEUR2 on Test and −0.32 % over 47 walk-forward folds, and failed coefficient sign stability (7/12, ≥ 8 required), so no deployment file was written [E15 D2] | L2 | No machine-learning model in v1. The prior is a 1-constant formula (p₀) or a 4-coefficient logit (RESEARCH cell) [ARCH §8.2] |
| 5 | **Leakage produces more apparent skill than any honest model.** An HTF look-ahead lifts direction AUC from 0.49-0.58 to 0.66-0.88; shuffled k-fold adds 0.05-0.19 AUC over purged blocked CV; a label measured from the decision bar's open adds 0.04-0.09; reusing one test block to pick among 50 variants adds 0.02-0.04 [KB19 §0 item 4, §6] | L2 | `[1]`-shifted HTF reads only (lint L-REQ), events stamped at their confirmation bar, causality class and earliest valid bar per registry row [REG §0.2], chronological validation only [VP §5 item 3] |
| 6 | **Most candidate features are redundant or uninformative.** 22 momentum features span ≈ 2.6 dimensions [E9]; no feature group contributes on ≥ 7 of 12 datasets [E15 B.5]; distance dominates permutation importance (≈ 198 milli-nats against < 15 for every other feature) [KB19 §6A] | L2 | Of 115 registry rows (86 CORE / 21 CTX / 8 OFF), only **d (with ATR), lvr, H, the volatility tercile and the session bucket** enter any K3/K4 number or cone quantile (§2 synthesis); the rest are measurements, permissions, displays or bookkeeping |
| 7 | **Calibration: a frozen prior plus a bounded level learner plus a gate.** OE50 is never worse than its prior by more than 0.85 %, repairs a wrong prior (−0.93 % / −1.39 % on BTC), costs +0.33 % to +1.32 % where the prior is right; online isotonic and binned recalibration lose 48/48 [E4 R4]. On real probes the gate false-labelled 0.3 % of checks and was available on 58.8 % of the last 1,000 bars [R8-G] | L2 (gate: exploratory) | M21: OE50 ON for every cell; K4 only through the gate; gated online Platt is the Phase 6 challenger (C-06, RT-5) |
| 8 | **MD1: when does on-chart learning pay?** A constant logit error δ costs ½δ²p(1−p) nats (0.18 % of log loss at δ = 0.1, p = 0.5; 2.9 % at δ = 0.4). A learner with k free parameters pays only above δ* ≈ √(k/(n_eff·p(1−p))). Simulated: OE50's cost where the prior is right is 0.16-0.33 % with independent outcomes and 1.7-3.2 % with clusters of 10 identical labels; a 2-parameter recalibration repairs a slope-0.7 prior best; learning from zero costs 0.4-37 % [MD1 Parts 1-3] | math + simulation | Supports OE50's bounded, shrunk form and the frozen-only deployment; adds a Phase 6 proposal (prior weight counted in independent outcomes) and a reason to run RT-5 first (§7, §13) |
| 9 | **On-chart training does not beat a frozen offline fit.** A pure on-chart AdaGrad logistic from zero reached +3.84 % against HEUR1, the frozen offline fit +4.85 %; continuing to learn on top of the frozen fit was worse than freezing it on 9 of 12; kNN with a 250-bar buffer lost 33 % and needs ≈ 16,000 bars to stop losing [KB19 §0, §8.3] | L2 | Only frozen lightweight inference ships; the only on-chart estimators are bounded, start from a prior or fallback, and print n (§8) |
| 10 | **Pine can run five inference forms** (fixed logistic, nested-`if` tree, bounded kNN, online AdaGrad logistic, 2-state HMM filter); they pass a static validator and match Python bar by bar in an emulator with a 6-cut prefix test; **the TradingView compiler was not run** [KB19 §4] | L2 (emulator) | None ships. The export protocol (generator, parity 1e-9, prefix test, SHA-256 in the changelog) is ready for any future frozen cell [ARCH §8.2; KB19 §7] |
| 11 | **The spec's four kinds of number become five types plus measurements**: K1 score, K2 rank, K3 model estimate, K4 calibrated probability, R realised rate; "%" only for K4 (with ±) or R (with n and an interval) [ARCH §7.1] | design; the lint is L2 | `f_fmtProb` (K4 only), `f_fmtR` (R only), lint L-PCT [ARCH §7.3, R-41]; K1/K2 never become K4 directly |
| 12 | **Validation is chronological, benchmarked, scored with proper rules and corrected for selection**: purge and embargo from the label end; one untouched test; strong and geometry-matched baselines; log loss primary; DM with HAC; RC/SPA, deflated Sharpe and PBO for re-tuned values; the larger of bootstrap and HAC SE; MDE beside every null; anytime-valid sequences on the chart [VP §5; KB32 §2, §6] | design + L2 | Offline harness decides what ships; M21's gate and M23's verdict use the anytime confidence sequence on the chart |
| 13 | **No ensemble is justified**: no two independently useful models exist. The shrinkage blend of drift components shrank to the random walk (holdout MAE 1.000 [0.999, 1.001] on CME 5m) [atlas 12 §3.9; E1 method g]; ten momentum votes carry N_eff ≈ 1.9-2.0 [REG §10 RG-4] | L2 | No ensemble in v1; redundant forms of one input are never counted as independent evidence [REG §0.2 rule 5] |
| 14 | **Uncertainty is shown by kind**: outcome randomness by the cone and by K4 itself; estimation error by the K4 interval and n; insufficient data by cone status and warm-up states; model error by the gate and the CME cap; regime by tercile conditioning; direction by the absence of any number (§11) | design | M20, M21, M25 |

**Cross-cutting reading.**
- **One inequality explains most of the design.** A model can lower expected log loss by at most the information its
  inputs carry about the outcome, and it pays roughly k/(2·n_eff) nats for k free parameters estimated from n_eff
  independent outcomes (more when it learns sequentially on the chart, [MD1 Part 3]). For direction, the information
  is below the estimation cost of any learner tested (rows 1, 3, 4). For touch, almost all the information is in one
  input, distance in ATR, with volatility a distant second (row 6), so a model with 1-7 fitted numbers already reaches
  what 16 coefficients reach (row 4). This is why the engine has no learner of features and only one learner of
  levels, and why that learner is shrunk toward a prior.
- **The engine's predictive content is five numbers.** Of the 58 rows of MATH Part C, only the four RESEARCH
  coefficients are fitted to outcome labels and enter a displayed estimate, and σ₁ = 0.625 is the Brownian range
  constant confirmed on data (E4 R4). Three more fitted numbers (d_app and the optional "imminent" flag, E6) only set
  a fallback threshold for a permission. Everything else is either a selected or designed constant (a window, a
  threshold, a bucket edge; about 54 rows) or an estimator that runs on the chart in a bounded window (§8). The overfitting risk of APEX
  is therefore mostly **selection risk** in those constants, not fitting risk, and it is controlled by
  pre-registration and fresh data, not by regularisation.
- **Typing is part of the model.** The same p₀ value is a K3 estimate, feeds a K2 rank (the Draw Score) through its
  logit, and becomes K4 only after the chart's own outcomes pass the gate. The type records how much evidence stands
  behind a number; the model alone cannot decide it (§10).

---

## 1. Forecast targets and the signal budget: what can be modelled at all (spec §16.2, §18)

### A. Concept
A model is defined by its target. "Forecast" covers six different targets: direction at H, touch of a level within H,
first passage (target before invalidation), magnitude, path, and trade outcome after costs. Each needs its own
model, benchmark and test, and the result of one is never evidence for another (spec §16.2; FS §1.2). [L2 for the
definitions]

### B. Foundation
- For a binary outcome Y and inputs X, the best achievable expected log loss is the conditional entropy H(Y|X); the
  most any model can gain over climatology is the mutual information I(X;Y) (math; KB18; KB19 §2 D2).
- Strictly proper scoring rules (log loss, Brier) are minimised in expectation only by the true conditional
  probability (Gneiting & Raftery 2007 [PR, study-verified per KB19; not opened per KB18]).
- Probabilistic forecasting maximises sharpness subject to calibration (Gneiting, Balabdaoui & Raftery 2007; Gneiting
  & Katzfuss 2014 [PR, search-verified per KB20]).

### C. Mechanism
Bar returns of liquid futures and BTC show no exploitable drift at these horizons in the tested samples, while scale
(volatility clusters and mean-reverts) and distance geometry (a near level is reached more often than a far one)
are predictable. So touch, first passage and magnitude carry skill, and direction, path and trade outcome do not
[KB20 §2 C]. [L4]

### D. Mathematics and the model-selection ledger
- **Signal budget (KB19 §2 D2):** rank IC 0.02 / 0.05 / 0.10 ↔ 0.0002 / 0.00125 / 0.005 nats; against H(Y) ≈ 0.693
  that is 0.03 % / 0.18 % / 0.72 % of log loss for an oracle.
- **Estimation cost (KB19 §2 D6):** an unpenalised logistic with df parameters has an expected out-of-sample excess of
  ≈ df/(2·n_eff) nats (half of AIC's optimism) [EDU, from knowledge per KB19].
- **Independent labels (KB19 §2 D3):** DE = 1 + 2Σρ_i ≈ H for overlapping H-bar sums (exactly 20 at H = 20), ≈ 14.6
  for 20-bar sign labels; NQL_1h Test 5,205 rows ≈ 260-356 independent labels.
- **Power (KB19 §2 D4):** minimum detectable AUC at 80 % power is 0.602 with 250 independent labels, 0.551 with 1,000,
  0.526 with 4,000.
- **The learning inequality** (this document's combination of D2 and D6): a model with df parameters can beat
  climatology in expectation only if I(X;Y) > df/(2·n_eff). With IC 0.05 (0.00125 nats) and n_eff ≈ 300, even df = 1
  costs 0.0017 nats: a single fitted direction coefficient is expected to lose. [math]

**Model-selection ledger (every target × what was tried × result).**

| Target | Benchmark | Best model tested (fitted numbers) | Result | Source | Shipped |
|---|---|---|---|---|---|
| T1 direction, H = 5-120 | climatology | logistic D6 and four others | 0/160 tests with skill; AUC 0.49-0.53; PBO of picking the best at H = 60: 0.58-0.72 | E17 T1 | nothing |
| T1 direction, H = 20 | climatology | LR, TREE, GBM, kNN, HMM, LR15 (16); SGD-0, SGD-W | 0/12 (E15 b); 0/36 cells (K3 T2); significantly worse: kNN 10/12, LR15F 7/12, SGD-0 4/12 | E15; KB19 §0 | nothing |
| T2 touch, H = 20 | HEUR1 (2: Platt on driftless PoT) | LR15 (16) | +4.85 % median; 7/12 significant (marginal) | E15; KB19 T2 | — |
| T2 touch, H = 20 | HEUR2 (7 coefficients + 5 spline knots) | LR15 (16) | +1.26 % Test (3/12 significant), −0.32 % over 47 WF folds | E15 D2 | — |
| T2 touch, H = 20 | HEUR1 | HEUR2 | +3.76 % median, 9/12; pooled surface 12/12 with slope in range on 12/12 | E15 D3.1, R10 | not shipped (§14 D5) |
| T2 touch, per H | climatology | per-H isotonic or logistic in ln d, lvr | BSS 0.256 (H = 5) → 0.083 (H = 120); per dataset fails the bounds in 29 of 136 cells | E17 T2, R10.5 | p₀ / RESEARCH cell + OE50 |
| T2 touch, driftless analytic | — | HEUR0 (σ50, μ = 0) | calibration slope 0.51-0.73, in range on 0/12 | E15 D3.1 | removed (ARCH §18) |
| T3 first passage | climatology | per-H logistic F3 | BSS 0.17-0.26; fails per dataset in 24 of 136 cells; as a *win* probability BSS −0.30 to −0.39 at H = 5 | E17 T3, B1 T6, Part D | zero-drift race, K3 only |
| T4 magnitude | unconditional quantiles | per-H × tercile empirical quantiles (G2) | pinball skill ≥ 0.02 only at H ≥ 40 on 1h/15m | E17 T4 | U3 cone |
| T4 magnitude (τ = 0.9) | unconditional quantile | quantile regression on the volatility state | OOS pinball −5.6 to −15.3 %, 6/6 series | KB16 Q3 via MATH §A5 | implemented as tercile-conditional empirical quantiles |
| T5 path | zero-drift random walk | 99 drift components; shrinkage blend | none beats the RW; blend MAE 1.000 | E1 §4-§5, method g | flat path |
| T6 trade | zero | every geometry rule | net R < 0 in 32/32 cells, CI below 0 in 22 | E17 T6 | R ledgers only (**REMOVED by R-106**: no ledgers are built; T6 is not shown) |
| Setup filter | no filter | E15 (c); 59 setup tests | 0/12; 0/59 | E15; E16 | tags only (M19; **REMOVED by R-106**: no setup tags are built) |
| Regime as predictor | no regime term | HMM states; regime rows | +0.01 % (HMM); ≤ 0.3 % (E4 §6.2) | E15; E4 | descriptive label only (M16) |

### E. Data
E17: 17 datasets (CME index and energy futures, NQ long history, BTC), four timeframe families, WF-dev and an
untouched TEST, 8 horizons. E15: 12 datasets (NQ/ES/YM/RTY/CL 1h, BTC 1h, NQL 15m/5m, NQ/ES/YM/RTY 5m), Test = final
25 %, 47 walk-forward folds. E1: CME 5m, CME 1h and BTC 1h pools with a holdout.

### F. Implementation
FS §1.2's firewall: no target's result may be cited for another in any string, tooltip or rule. Every H-dependent
object is keyed by H; a change of H recomputes the chart (ARCH §9.4).

### G. Reliability
L2 for each row of the ledger. Caveats: E15's CME 5m Test windows are ≈ 16 session days and 1h ≈ 68, so most CME
rejections are low-power; the day-block bootstrap rejects a true null in ≈ 9-15 % of simulated nulls at nominal 5 %
(E15 D4, R10.7). The direction null is a result **for these learners, features and data**, not a proof that direction
is unlearnable (KB19 §0 item 2).

### H. Failure
A touch probability read as "chance the price goes up"; a first-passage probability read as a win rate (BSS −0.30 to
−0.39 as such); a 5-bar fit used at 60 bars (under-predicts by 42-45 pp, E17 B2).

### I. Validation
Any future drift component must pass E1 §11.9 (Holm-corrected pooled DM on the holdout, a majority of symbols better,
the same sign in WF-dev, ≥ 2 % MAE gain). Any learned model must pass E15 A9 (§3 D).

### J. APEX integration
M20 shows T4 and T5; M17/M21 handle T2 (K3 → K4) and M17 the T3 race (K3, Detailed/Debug only); M23 records T6 as R
(**REMOVED by R-106**: no T6 record is built);
M18 direction is **not used as a forecast, because no tested method has skill** (C-14). INCLUDE-CORE for the firewall.

### K. Sources
[E17 T1-T6, R10.5]; [E15 D1-D4, B.5]; [E1 §4-§5, §11.9]; [KB19 §0, §2]; [KB20 §2]; [FS §1.1-§1.2]; Gneiting &
Raftery (2007); Gneiting, Balabdaoui & Raftery (2007); Gneiting & Katzfuss (2014).

---

## 2. Feature engineering: causality, leakage, normalisation and redundancy (spec §18.1, §22)

### A. Concept
A feature is a function of bars up to and including t, in a stated unit, with a known first bar on which a decision
may use it. Feature engineering here is mostly **subtraction**: proving which candidates are causal, which are
redundant, and which carry information about which target. [L2]

### B. Foundation
- Leakage taxonomy for financial labels: overlapping labels, purging and embargo, test-set reuse (López de Prado 2018
  book [EDU, study-verified at chapter level per KB19]; López de Prado 2018 JPM "10 Reasons" [PR, verified by KB19]).
- Standard K-fold CV is valid for purely autoregressive models only with uncorrelated errors (Bergmeir, Hyndman & Koo
  2018 [PR, verified by KB19]); overlapping H-bar labels have correlated errors by construction.
- Normalisation rules (spec §22.1): ATR, tick, percentage, rolling percentile, robust z, bounded and rank transforms;
  never mix raw units in one weighted equation.

### C. Mechanism
- **Causality classes** (KB19 §6A): close-of-bar values; confirmed events, valid only from their confirmation bar
  (a swing at bar p with R right-side bars is usable from p + R); completed-HTF values (`expr[1]` with
  `lookahead_on`); calendar values (known in advance); filtered model states (filter only, never smoothed).
- **Redundancy:** several features that are monotone transforms of one input are one information source (REG §0.2
  rule 5). Distance in ATR, its log, the prior p₀(d), the rank and the Draw Score are all RG-2.
- **Dimensional consistency:** every model input is dimensionless (ATR units, log ratios, bounded ratios) (KB19 §2 D8).

### D. Mathematics: measured leakage, redundancy and the inputs that reach a number

**Measured leakage (KB19 T1 on five real datasets; direction AUC unless stated):**

| Trap | Mechanism | Measured effect |
|---|---|---|
| L3 HTF look-ahead | `request.security` with `lookahead_on` and no `[1]` | AUC 0.49-0.58 → 0.66-0.88 (0.83-0.88 on four 1h sets) |
| L1 shuffled k-fold | overlapping labels across folds | GBM AUC +0.05 to +0.19 over purged blocked CV |
| L9 label from the open | label measured from the decision bar's open | +0.04 to +0.09 |
| L7 test reuse | best of 50 GBM variants on one test block | +0.02 to +0.04 on 5/5 (0.008-0.049 after netting the median variant's change) |
| L2 centred pivot | pivot flag at the pivot bar, not its confirmation | +0.00 to +0.05 |
| L4 smoothing / full-sample fit | HMM smoothed states; full-sample parameters | −0.003 to +0.011; −0.004 to +0.006 |
| L5b full-sample scaling | normalisers computed on all data | ≤ 0.0003 |
| L10 roll adjustment; FVG/sweep stamping | mechanism only | **not measured** |

**Redundancy and information (L2):** 22 momentum features ≈ 2.6 effective dimensions, dist20 ~ RSI 0.98, slope50 ~
MACD 0.98 (E9; REG RG-4); no E15 feature group contributes on ≥ 7/12 datasets, and importance ranks do not repeat
(E15 B.5, D3.4); permutation importance ≈ 198 milli-nats for log distance against < 15 for every other feature
(KB19 §6A row 7).

**Synthesis: the inputs that reach a displayed number.** Reading ARCH §8.2, §9.2 and §10.5 together, only six inputs
enter any K3/K4 number or cone quantile:

| Input | Registry group | Enters |
|---|---|---|
| d = abs(P − C_t)/A_t (with A = ATR14) | RG-2, RG-1 | p₀ and the RESEARCH logit; OE50 bucket; DS ring; race; ETA50 |
| lvr = ln(ATR14/ATR100) | RG-1 | RESEARCH logit only (EQIDX/ENERGY ≤ 15m, H = 60) |
| H | — | every prior, ring, probe and gate (horizon identity) |
| volatility tercile g | RG-1 | cone rings; gate clause (e) |
| session bucket s | RG-7 | gate clause (e′) only (the clock term is OFF) |
| z = (C_{s+k} − C_s)/A_s, past values | RG-8 | cone quantiles (empirical, not a fitted model) |

The other ≈ 109 registry rows feed permissions, displays, reason codes or bookkeeping, each with directional weight
0. So the registry is an **audit trail**, not a feature store for a model. [L2 for the reading; design]

### E. Data
KB19 T1: five datasets (NQL 1h and 5m, ES 1h, CL 1h, BTC 1h), L7 complete on 5/5 after R10. E15: 12 datasets. E9:
CME and BTC momentum panel.

### F. Implementation
- REG: 115 rows (86 CORE / 21 CTX / 8 OFF); per row the formula, input series, lookback, first valid bar (F-07), unit, normalisation,
  missing-data state, directional role (all 0), reliability, correlation and redundancy group (REG §0.1).
- "Knowable-at" rule: every value is final at the close of the bar named in its warm-up, read inside the confirmed
  engine block; HTF values only from `[1]`-shifted `lookahead_on` requests; live values carry `…Live` and never enter
  state (REG §0.2 rule 3; ARCH §15; lint L-REQ).
- Missing data is never evidence (spec §22.3; REG §0.2 rule 2): a gate with a non-VALID input is NOT-PASSED with
  that reason; a display shows "n/a: <reason>".
- M15 keeps an on-chart typed snapshot of ≈ 30 `Feat` rows (value, group, L, dq, directional weight 0) for M25 and M26.

### G. Reliability
L2 for the five measured traps and the redundancy figures. L4 for the unmeasured traps (roll adjustment, FVG and
sweep stamping): mechanisms, **not tested** (KB19 §6A).

### H. Failure
- **Train/serve skew** in feature definitions is the most likely real-world failure of any exported model (KB19 §7 H).
- Research data are back-adjusted; TradingView continuous futures are not (L10), so a feature trained on adjusted
  returns can differ on the chart at rolls.
- Partial realtime volume against complete historical bars (L16); intraday use of the session's final high, low or
  VWAP (L18).

### I. Validation
Per feature: a Pine-versus-Python parity test and a prefix (no-repaint) test (KB19 §7 gate 5); start-point parity
for the whole engine (P6-S1); the registry's validation column names each row's R10 status and Phase 6 test.

### J. APEX integration
M02 (units: ATR14 fixed, lvr), M13 (`[1]` HTF reads), M15 (typed snapshot), M09/M12 (tercile, session bucket). **Not
used: learned feature weights or feature selection on the chart, because no feature group beyond distance and
volatility carries tested information about any modelled target** (E15 B.5; E3; ARCH §7.5).

### K. Sources
[KB19 §2 D8, §6, §6A]; [REG §0, §10]; [ARCH §7.5, §15]; [E9]; [E15 B.5, D3.4]; López de Prado (2018 book; 2018 JPM);
Bergmeir, Hyndman & Koo (2018).

---

## 3. Model selection: benchmarks, the complexity ladder and the deployment rule (spec §18)

### A. Concept
Choose the least complex model that beats a **strong** benchmark out of sample, on most datasets and instruments,
with stable coefficients and acceptable calibration, and keep it only if its margin is worth its cost in Pine. [L2]

### B. Foundation
- Bias-variance trade-off (Hastie, Tibshirani & Friedman 2009 [EDU, from knowledge per KB19]).
- Forecast comparison: Diebold & Mariano (1995) with HAC variance; data-snooping control by White's reality check
  (2000) and Hansen's SPA (2005); the probability of backtest overfitting (Bailey et al. 2017) and the deflated Sharpe
  ratio (Bailey & López de Prado 2014) [PR; statuses in §16].
- Sample size for validating a risk model: a minimum of 100 events, ideally 200 or more, before its calibration is
  assessed (Collins et al. 2016 [PR, verified by study calib_ml per atlas 13 and KB19; wording re-checked against the
  abstract in the verification pass]). Atlas 13 §3.9 and §3.18 and KB19 apply it to both outcome classes (≥ 100
  effective events and ≥ 100 effective non-events), which is the stricter, design reading the gate uses.

### C. Mechanism
- On **direction**, estimation variance exceeds the signal for every learner (§1 D), so more flexible learners lose
  more: E15's direction ΔLL runs from about −0.1 % to −30 % for GBM (KB19 §2 D2).
- On **touch**, the information is concentrated in ln d and lvr; every learner that sees them converges to roughly the
  same surface, so the complexity ladder is flat once distance is modelled well (E15: LR15 vs HEUR2 ≈ +1 %).
- A **weak benchmark** makes a complex model look good: LR15 vs HEUR1 +4.85 %, vs HEUR2 +1.26 %.

### D. Mathematics: the ladder and the rule

**E15 complexity ladder, touch target a20, Test median (S1 table; log loss, AUC, calibration slope, CITL in logit):**

| Model | Fitted numbers (order) | Log loss | AUC | Slope | CITL | Slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|
| HEUR0 driftless PoT | 0 (σ50 plug-in) | 0.6116 | 0.732 | 0.71 | +0.009 | 0/12 |
| HEUR1 Platt on HEUR0 | 2 | 0.6049 | 0.732 | 0.93 | +0.086 | 10/12 |
| HEUR2 spline(ln d) + lvr + side | 7 + 5 knots | 0.5743 | 0.760 | 0.95 | +0.057 | 10/12 |
| LR (15 features) | 16 | 0.5811 | 0.754 | 0.82 | +0.055 | 7/12 |
| TREE | tens of leaves | 0.5817 | 0.745 | 0.88 | +0.061 | 8/12 |
| GBM | hundreds of leaves | 0.5902 | 0.753 | 0.73 | +0.075 | 4/12 |
| KNN | buffer | 0.5913 | 0.742 | 1.12 | +0.001 | 9/12 |
| HMM + logistic | few | 0.6031 | 0.734 | 0.95 | +0.085 | 10/12 |
| LR15 | 16 | **0.5672** | **0.764** | 0.92 | +0.073 | 11/12 |

Pass counts against HEUR2 (ΔLL > 0 and Holm p < 0.05): LR 2/12 (median −1.30 %), TREE 0/12 (−1.22 %), GBM 2/12
(−2.67 %), KNN 1/12 (−2.55 %), HMM 0/12 (−3.80 %), LR15 3/12 (+1.26 %) (E15 a20 table).

**The deployment rule** (E15 A9, adopted unchanged by KB19 §7 D): beat a *strong* benchmark with Holm-adjusted p <
0.05 on ≥ 7/12 datasets and ≥ 4 instruments; every standardised |coefficient| ≥ 0.05 keeps its sign in ≥ 4/5 fits on
≥ 2/3 of datasets; Test calibration slope in [0.8, 1.25] on ≥ 2/3; and pass with a pooled asset-class fit. LR15
passed three of four and failed sign stability (7/12), and E15 D2 adds that even a pass would have bought +1.26 % on
Test and −0.32 % in walk-forward for 15 Pine features, 500-bar normalisers and per-clock-time volume history.

**What the intercept errors are worth (this document, [MD1 Part 2]):** the Test CITL medians above (+0.057 to +0.086
logit) cost only 0.06-0.13 % of log loss (½δ²·E[p(1−p)], Brier as a proxy for E[p(1−p)]). So the ≈ 1 % margin of LR15
over HEUR2, and HEUR2's 3.8 % over HEUR1, are **shape** gains (the spline in ln d and the lvr term), not level gains;
a level learner such as OE50 cannot produce them, and a richer model adds little to them. [math + L2]

### E. Data
E15: 12 datasets, three targets (touch within 20 bars; direction at 20; setup filter), H = 20 primary and 60
secondary, 47 WF folds; untouched Test scored once with day-block bootstrap CIs.

### F. Implementation
- E15's `e15deploy.py` writes `deploy_candidate.json` only if A9 passes (it did not).
- For the engine's own prior cells the stricter **export protocol** of ARCH §8.2 applies: logistic MLE with
  date-clustered SEs; leave-one-instrument-out **and** a fresh period; abs(CITL) ≤ 0.03, slope ∈ [0.8, 1.2],
  ECE ≤ 0.05, per-instrument abs(CITL) ≤ 0.05, block-CI BSS > 0, turning point d* < 0.25; SHA-256 of data and code in
  `APEX_CHANGELOG.md`.

### G. Reliability
L2. The HEUR2 recommendation (E15 D3.1) rests on 11/12 point estimates, 87 % of WF folds and a pooled surface better
than HEUR1 on 12/12; but its functional form came from E3 results whose OOS period contains E15's Test, so its
coefficients need a fresh-data test before being frozen (E15 R10.2, R10.7).

### H. Failure
Benchmark too weak (HEUR1 instead of HEUR2); selection on the test set (L7); a post-TEST judgement presented as
pre-registered (MATH Part C marks Auto H = 60 on 1h as "a post-TEST judgement"); coefficients fitted at H = 20 used
at another H (E15 R10.7: a frozen surface must be fitted and checked at each H it is shown for).

### I. Validation
A9 for any learned model; ARCH §8.2 export protocol for any new prior cell; VP §5 item 7 (number of configurations,
PBO > 0.5 rejects, deflated Sharpe) for any re-tuned value.

### J. APEX integration
M17 and M21 hold the prior cell table (NONE: p₀; RESEARCH: F-29) and accept new cells only through the export
protocol. **Not used: any multi-feature learned model, because none passed A9 and none beat HEUR2 by a margin worth
its Pine cost** (E15 D2).

### K. Sources
[E15 A9, S1, D2-D4, R10]; [KB19 §7 D]; [ARCH §8.2]; [MD1 Part 2]; Hastie, Tibshirani & Friedman (2009); Diebold &
Mariano (1995); White (2000); Hansen (2005); Bailey & López de Prado (2014); Bailey et al. (2017); Collins et al.
(2016).

---

## 4. Forecasting models: the flat path, the empirical cone and magnitude (spec §16, §16.1-16.4)

### A. Concept
APEX forecasts the **distribution of the H-bar move**, not its sign: a flat point path at the last close and an
empirical 80 % quantile cone of past H-bar moves in ATR, conditioned on one state variable (the volatility tercile)
and re-anchored every bar. [L2 for the cone; L4 for the path as a scenario statement]

### B. Foundation
Quantile forecasting and the pinball loss (Koenker & Bassett 1978 [PR, search-verified per KB16]); sample quantile
definitions (Hyndman & Fan 1996 [PR, search-verified per KB14]); interval evaluation (Kupiec 1995; Christoffersen 1998
[PR, search-verified per KB14]).

### C. Mechanism
The best tested point forecast of a near-martingale is the last close; what varies predictably is the width. The
cone conditions width on the volatility tercile because that is the state variable with tested information (T4 skill
at H ≥ 40 on 1h/15m; quantile regression on the volatility state −5.6 to −15.3 % pinball at τ = 0.9).

### D. Mathematics (owned by KB20 and MATH §B11; summarised)
- Path P^E_t(k) = C_t (F-36). Cone: per-tercile rings of z at 8 anchors, Hazen [q10, q90], √k interpolation between
  anchors, window W_g = 33·H; status NORMAL n_eff ≥ 25, PROVISIONAL 10-25, U0 fallback, NONE (F-37 to F-40).
- A Hazen interval from n independent past values covers a new value with probability 0.8n/(n+1): 0.769 at n = 25,
  0.784 at n = 50. With overlapping origins n ≈ W/k, which alone reproduces E1's 1-2 pp under-coverage
  [KB20-chk Parts 1-2].
- Magnitude EM_H = A·M_{H,g}; fallback 0.42156·√H labelled "model" (F-41; error +4-19 % at H = 5, −4-14 % at H = 120,
  KB20 §6 D).
- Live self-check F-42: at n_eff 25 its Wilson interval excludes 0.80 only if ĉ ≤ 0.643 or ≥ 0.957 [KB20-chk Part 4].

**Modelling reading (this document).** In modelling terms the cone is a **non-parametric conditional quantile model
with one categorical regressor (tercile), re-estimated on the chart in a bounded window**, and the flat path is the
**random-walk point forecast**. Both have zero offline-fitted parameters; their only choices are hyperparameters
(W_g = 33·H, a post-hoc rule; tercile cuts; anchor set; status thresholds). This is why the cone is an admissible
on-chart estimator under §8's rule, while a sloped path would require a fitted drift model that failed 99 of 99 tests.

### E. Data
E1 (CME 5m/1h, BTC 1h, holdout); E17 T4-T5, B1-B4 (17 datasets, 8 horizons, R10.5 per-dataset coverage).

### F. Implementation
M20: rings of 8 anchors × 3 terciles with sorted mirrors at k = H; coverage ring; FQS (K1); CME cap PROVISIONAL at
H ≥ 40 on EQIDX/ENERGY 5m-1h (A-44); boundary-touch invalidation only (C-09).

### G. Reliability
Pooled coverage at H = 60 is 0.777-0.825 by family; per instrument, 49 of 136 dataset × H cells fail ±5/±8 pp out of
sample, CME 5m at 0.69-0.75 at H = 120 (E17 R10.5). L2.

### H. Failure
Reading the cone's asymmetry as a directional tilt (the cone is not de-meaned, FS FI-11); reading the flat path as
"no forecast" when it is the best tested point forecast (FS FI-8; §14 D10); a self-check that cannot see moderate
under-coverage; FQS read as validated (it is a K1 heuristic with no test that it ranks future coverage error, FI-15).

### I. Validation
P6-F1 (√k interpolation), VP-D4 / AC-13 (live coverage ≥ 0.74 at n_eff ≥ 25, else relabel "≈ x % observed"). Not
implemented anywhere: CRPS, Kupiec and Christoffersen tests, clustering of cone misses (KB20 §0 row 10).

### J. APEX integration
M20 (INCLUDE-CORE). **Not used: drift models, regime-switched scenarios, Kalman and BMA paths, because none beats the
random walk and the shrinkage blend shrinks to it** (E1; atlas 12 §3.9).

### K. Sources
[KB20 §2-§11, §13]; [FS §2-§4, FI-8, FI-11, FI-15]; [E1 §8, §11]; [E17 T4-T5, B1-B4, R10.5]; [atlas 12 §3.9-§3.10];
Koenker & Bassett (1978); Hyndman & Fan (1996); Kupiec (1995); Christoffersen (1998).

---

## 5. Probability modelling and calibration: frozen prior, OE50 and the gate (spec §17.1)

### A. Concept
A displayed probability needs three things: a model of a **registered outcome** at a stated H (the prior), a way to
correct its **level** on this chart (OE50), and a test that decides whether the corrected number may be called a
probability here (the K3 → K4 gate). [L4 for the prior; L2 for the gate statistics]

### B. Foundation
- Beta-Binomial posterior mean (math; MATH §A4; [AG05 §5]).
- Platt scaling, a logistic map σ(a + b·logit p) (Platt 1999 [book chapter, via study calib_ml; not re-verified]);
  online Platt scaling with regret guarantees (Gupta & Ramdas 2023 [PR, study-verified]).
- The calibration hierarchy: mean (CITL), weak (intercept 0, slope 1), moderate (the reliability curve), strong
  (Van Calster et al. 2016 [PR, verified by study calib_ml per atlas 13]).
- Isotonic versus Platt crossover near 1,000 points (Niculescu-Mizil & Caruana 2005 [PR, via study; figure not
  re-verified]).
- Time-uniform confidence sequences (Howard et al. 2021 [PR, study-verified]).

### C. Mechanism
- **Prior (frozen, offline):** NONE cell p₀(d̃, H) = 2Φ(−d̃/(0.625·√H)); RESEARCH cell (EQIDX/ENERGY, TF ≤ 15m, H = 60,
  valid lvr) η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr (ARCH §8.2).
- **Level learner (on chart):** OE50 adds the bucket's shrunk observed-minus-expected rate, m = 50, seven distance
  buckets, cohort-delayed (MATH F-50).
- **Gate:** equivalence tests on CITL overall, per tercile and per session, a slope band, sample clauses, with an
  anytime confidence sequence (ARCH §10.5; [AG05 §5]).

### D. Mathematics and the model-choice reading
The formulas are in ARCH §8.2, §10.3, §10.5 and MATH F-28, F-29, F-50, B12.3; their arithmetic is AG05's. The
modelling facts this role adds:
- **The prior hierarchy is a choice between 1 and 4 fitted numbers.** p₀ has one constant, σ₁ = 0.625 ATR per √bar,
  the Brownian range constant confirmed by E4 R4; the RESEARCH logit has four coefficients from E3 B.7 (leave-one-
  instrument-out level within ±4.3 pp on 6/6 held-out instruments, ECE 0.02-0.05).
- **p₀'s error has an intercept and a slope.** Its calibration slope is 0.58-0.80 at H = 5 and 0.83-0.99 at H ≥ 20
  on seven datasets [QM1]; models of the touch target generally show positive Test CITL of +0.06 to +0.09 logit
  (E15 S1). The family of errors is therefore close to the 2-parameter family σ(a + b·logit p) that Platt scaling
  spans.
- **OE50 is the only shipped repair of the slope**, through its seven bucket levels. [MD1 Part 3]: against a
  slope-0.7 prior with independent outcomes OE50 gains 0.8 % / 1.3 % / 1.7 % at n = 500 / 2,000 / 8,000, a
  2-parameter recalibration gains 1.2 % / 1.6 % / 1.9 %, an intercept-only learner cannot repair it; with clusters of
  10 identical labels OE50 costs 3.2 % / 2.2 % and only breaks even at n = 8,000.
- **How much a level error can be worth** [MD1 Part 4]: a forecast with calibration-in-the-large error c has a
  log-loss excess of at least ½c²/E[p(1−p)] (a uniform logit shift is the cheapest error with a given CITL). A CITL of
  6 pp is worth at least 1.1-2.2 % of a log loss of 0.55-0.65.

### E. Data
E4 R4 (CME 1h/5m and BTC streams; random and grid probe designs); atlas 13 [R8-G] (gate: 25 clean probe streams
with six forecast variants each; calibrators: 13 clean sets and the broken GC 1h base, scored after the first 300
probes); E15 S1; [QM1] (seven datasets and a Gaussian control).

### F. Implementation
M21: probes (stride S_p = max(1, round(H/12)), ≤ 14 per issue bar), a block ring of ≈ 142 additive statistics per
block, window W_cal = max(10,000, 1,300·S_p) bars, OE50 with a weighted PAV projection of the shifts, the drift audit
(Debug), the gate, the K4 interval max(5 pp, 1.96·√(deff·p(1−p)/n_b)) (ARCH §10.2-§10.5).

### G. Reliability
- OE50: L2 (E4 R4; on 13 clean real-probe sets it cost 0.02-0.59 % against the raw backbone, [R8-G]).
- Gate: exploratory. On real probes GC5 (APEX-style) false-labelled 0.3 % of checks and 2.0 % of streams; available on
  58.8 % of the last 1,000 bars (1h 6/6 streams, 100 %; 5m 11/18, 43 %) [R8-G]. The block-window approximation of the
  anytime guarantee and the hysteresis are untested (P6-P1).

### H. Failure
- **A broken base:** on the roll-gapped GC 1h chart (CITL −6.0 pp on all probes; −4.25 pp after the first 300,
  which is the scored part) OE50 cost 1.00 % while gated online Platt gained 5.59 % [R8-G]. To second order, the log-loss
  excess of a miscalibrated forecast splits into a uniform-shift part, ½c²/E[p(1−p)] for its CITL c, plus a
  non-uniform part [MD1 Part 4]. With c = 4.25 pp the uniform part is 0.56-1.09 % (1.1-2.2 % even with the full-stream
  6.0 pp), for a log loss of 0.55-0.65 and E[p(1−p)] of 0.15-0.25. A gain of 5.59 % needs an excess of at least 5.59 %,
  so at least ≈ 4.5 points of it (≥ 3.4 with 6.0 pp) are not a uniform level error: slope, shape or time variation,
  which a per-bucket level learner with m = 50 repairs slowly. This is an interpretation (L4) under those ranges, not
  a test; it offers a mechanism for the gap between E4's BTC repair and [R8-G]'s GC 1h failure, which atlas 13 left
  open (§14 D12); whether E4's BTC error was mostly a level error is not measured.
- A bias confined to one tercile or session stays ≈ ±0.067 after OE50 while overall CITL is ≈ 0 (RT_math; MATH
  B12.3); that is why gate clauses (e)/(e′) are equivalences.
- Counting probes as independent (ARCH §10.6 forbids it).

### I. Validation
P6-P1 (availability and false-label rate of this gate), P6-P1b (a debiased ECE veto), RT-5 (gated online Platt
against OE50, replaces OE50 only if it wins on DEV, TEST and fresh data), RT-7 (HEUR2 + session clock on fresh data).

### J. APEX integration
M21 (INCLUDE-CORE) with M17 as consumer (DS from the frozen prior only: no learned state enters selection, ARCH
principle 10). **Not used: isotonic, binned, Beta, temperature, SGD, naive-Bayes lifts, `f_calMult`, `f_raceAdj`,
because each lost to the prior or had no basis** (E4 R4: 48/48; ARCH §10.3, §18).

### K. Sources
[ARCH §8.2, §10]; [MATH F-28, F-29, F-50, B12]; [E4 R4, §5.4, §6.3-§6.4]; [atlas 13 §0.3, §3.1, §3.9]; [E15 S1, D3];
[QM1]; [MD1 Parts 3-4]; Platt (1999); Gupta & Ramdas (2023); Van Calster et al. (2016); Niculescu-Mizil & Caruana
(2005); Howard et al. (2021).

---

## 6. Machine learning: what was tested, what Pine can run, and why none ships (spec §18)

### A. Concept
Spec §18 asks for the theory, data needs, complexity, interpretability, overfitting risk, temporal validation,
inference requirements and deployment limits of 23 method families before deciding whether to use any. KB19 §3
documents all eight attributes per family; this section states the decision logic. [L2 for tested families; L4 for
untested ones]

### B. Foundation
- The landmark cross-sectional result is small: monthly stock-level OOS R² 0.33-0.40 % (Gu, Kelly & Xiu 2020, RFS
  [PR, verified by KB19]); its profits concentrate in microcaps, distressed stocks and high-volatility episodes and
  shrink after costs (Avramov, Cheng & Metzker 2023, Management Science [PR, verified by KB19]).
- Common reasons ML funds fail, including backtest overfitting and wrong CV (López de Prado 2018, JPM [PR, verified
  by KB19]).
- Simple linear models beat transformers on generic long-horizon forecasting benchmarks (Zeng et al. 2023 [PR,
  verified by KB19]).

### C. Mechanism: why cross-sectional ML does not transfer
The fundamental law IR ≈ IC·√breadth (Grinold & Kahn [EDU, from knowledge per KB19]): one futures contract at H = 20
on 1h bars offers ≈ 290 independent bets a year (IR ≈ 0.34 at IC 0.02), a 3,000-stock monthly cross-section ≈ 36,000
(IR ≈ 3.8). Single-instrument intraday futures also lack the feature economics and limits to arbitrage that make the
cross-sectional result work (KB19 §5 F). The transfer argument is reasoned (L4), not tested; its arithmetic was
recomputed by KB19's red team.

### D. The decision table (condensed from KB19 §0)

| Family | Tested here | Result | Pine inference | Decision |
|---|---|---|---|---|
| Linear / logistic | yes (E15, K3) | LR15 > HEUR1 marginally (7/12), not > HEUR2; SGD-0 ≈ LR15 | O(F) | RESEARCH-ONLY; a frozen logit as a calibration map only |
| Trees, GBM | yes (E15) | TREE 3/12, GBM 3/12 vs HEUR1; GBM worst on direction | nested `if`; small ensembles | RESEARCH-ONLY |
| Random forest, XGBoost, LightGBM, CatBoost | partly (GBM) | **not tested** beyond GBM | tiny only (token limit) | RESEARCH-ONLY |
| kNN | yes (E15, K3) | KNN-250 −33 %, KNN-16000 +1 % | O(B·F) per bar | EXCLUDE |
| SVM, naive Bayes, GMM, k-means, autoencoder, MLP, RNN/LSTM/GRU, TCN, transformer, RL | **no** | no evidence; theory: moderate to extreme overfit risk on bars | small to impractical | EXCLUDE or RESEARCH-ONLY (KB19 §0) |
| HMM | yes (E15, K3 T3) | +0.01 %; states are "quiet versus one big bar" | forward filter | RESEARCH-ONLY; not the regime source |
| PCA | offline (E9) | 22 momentum features ≈ 2.6 dimensions | fixed loadings | offline redundancy audit only |
| Prequential monitor (not a learner) | design | — | yes | KB19: INCLUDE-CORE; ARCH: CITL parts only (§14 D7) |

### E. Data
E15 (12 datasets); KB19 T0 (numerical fidelity), T1 (leakage, 5 datasets), T2 (online learners on E15's rows, 12
datasets), T3 (five Pine prototypes on 6,271 bars).

### F. Implementation (what Pine can run)
Five prototypes pass the static `pinescript-v6-validator` (a linter, not TradingView's compiler), run in the PineTS
emulator, match Python references bar by bar and pass a 6-cut prefix test. Costs per bar: the logistic and AdaGrad
forms about 2 × 5 multiply-adds; kNN grows linearly in the buffer (PineTS wall time 16 s → 53 s → 175 s for
B = 250 → 1,000 → 4,000 on a loaded machine; only the growth is meaningful) (KB19 §4).

### G. Reliability
L2 for tested families. For untested families there is **no evidence either way**; the exclusion rests on the signal
budget (§1 D) and their degrees of freedom (L4).

### H. Failure
Leakage (§2); label switching (HMM); vote noise (kNN: with k neighbours the excess log loss is ≈ k/(2(k+2)²) nats even
with perfect neighbours; exactly 0.0268 nats, 3.9 % of the entropy, at k = 16, KB19 §2 D7); an emulator pass mistaken
for a compile pass.

### I. Validation
KB19 §7 protocol (pre-registration → purged walk-forward → A9 → freeze → generator export → parity and prefix →
on-chart monitor → retirement rule).

### J. APEX integration
**Not used in v1, because no learner beat the strong heuristic and the deployment rule stopped the best one** (E15 D2).
M16 is not an HMM (E15 D3.7). Product wording: "no machine-learning model" (§14 D6 for the on-chart estimator).

### K. Sources
[KB19 §0, §2 D5-D7, §3, §4, §5, §8]; [E15 B, D2, D3.7]; Gu, Kelly & Xiu (2020); Avramov, Cheng & Metzker (2023);
López de Prado (2018, JPM); Zeng et al. (2023); Grinold & Kahn.

---

## 7. On-chart learning versus a frozen model: the break-even arithmetic [MD1] (spec §17.1, §18.2)

### A. Concept
An on-chart learner removes some error of the frozen model (bias) and adds estimation noise (variance). It pays only
when the first exceeds the second. The break-even depends on three things: the size and **shape** of the frozen
model's error, the learner's number of free parameters, and the **independent** sample size, which on a chart is the
raw count divided by the design effect. [math + simulation]

### B. Foundation
Second-order expansion of the Bernoulli Kullback-Leibler divergence (math); the out-of-sample excess of a k-parameter
fit, ≈ k/(2·n_eff) nats (KB19 §2 D6); Beta-Binomial shrinkage (MATH §A4); the design effect of overlapping outcomes
(KB19 §2 D3; KB15 §7 C "count bars, not probes").

### C. Mechanism
- A constant logit error δ costs ½δ²p(1−p) nats: small errors are cheap, because the loss is quadratic.
- A learner's noise cost falls only with the **independent** sample: identical or overlapping labels add rows but not
  information.
- Shrinkage toward the prior (OE50's m = 50) caps the early noise; but m is counted in **probes**, so in independent
  outcomes the prior is worth 50/deff, and its protection shrinks as the chart's deff grows.
- A learner's dimension should match the error's dimension: an intercept learner cannot fix a slope; a 7-bucket learner
  can, but pays for 7 levels; a 2-parameter Platt map fixes both intercept and slope for 2 levels' price.

### D. Mathematics and results ([MD1], §12 for the full tables)
- **Part 1 (exact KL vs ½δ²p(1−p)):** ratio 0.93-1.11 for δ ≤ 0.4 and p ∈ {0.10, 0.25, 0.50, 0.75}. At p = 0.5 the
  cost is 0.045 % / 0.18 % / 0.72 % / 2.87 % of the oracle's log loss for δ = 0.05 / 0.1 / 0.2 / 0.4.
- **Part 2 (break-even δ*):** δ* = √(k/(n_eff·p(1−p))). At n_eff = 1,000: 0.063 logit (1.6 pp at p = 0.5) for k = 1,
  0.089 (2.2 pp) for k = 2, 0.167 (4.2 pp) for k = 7, 0.253 (6.3 pp) for k = 16. At n_eff = 300 the k = 7 break-even
  is 0.31 logit (7.6 pp).
- **Part 3 (prequential simulation, 200 replications; learner minus frozen prior, % of the prior's log loss; positive
  = costs):**

| Prior error | n | deff | OE50 | intercept-only | 2-param Platt | from zero | OE50, m in independent units |
|---|---|---|---|---|---|---|---|
| none | 2,000 | 1 | +0.29 | +0.12 | +0.22 | +1.26 | +0.29 |
| none | 2,000 | 10 | +3.18 | +1.24 | +2.06 | +14.79 | +0.25 |
| none | 8,000 | 1 | +0.16 | +0.04 | +0.08 | +0.42 | +0.16 |
| none | 8,000 | 10 | +1.70 | +0.48 | +0.84 | +4.78 | +0.37 |
| logit +0.2 | 2,000 | 1 | −0.29 | −0.52 | −0.45 | +0.57 | −0.29 |
| logit +0.2 | 2,000 | 10 | +2.78 | +0.63 | +1.50 | +14.13 | +0.06 |
| logit +0.4 | 2,000 | 1 | −1.88 | −2.26 | −2.27 | −1.33 | −1.88 |
| logit +0.4 | 2,000 | 10 | +1.14 | −0.99 | −0.28 | +11.89 | −0.65 |
| slope 0.7 | 2,000 | 1 | −1.32 | +0.09 | −1.64 | −0.67 | −1.32 |
| slope 0.7 | 2,000 | 10 | +2.19 | +2.15 | +0.96 | +12.88 | −0.32 |
| slope 0.7 | 8,000 | 10 | −0.02 | +0.62 | −0.95 | +2.78 | −0.94 |

  Standard errors over replications are 0.001-0.20 points in these rows (§12).

**Reading against the experiments (L4 interpretations, each with its evidence):**
1. **E4 R4, "OE50 costs 0.33-1.32 % where the prior is right":** the simulated cost is 0.16-0.33 % with independent
   outcomes and 1.7-3.2 % with deff 10; E4's range lies between, consistent with the per-bucket design effects E4
   measured (1.3-2.1 with sparse probing, 3.8-12.5 in the grid design; KB15 §7 G).
2. **KB19 T2, "continuing to learn after a good frozen fit hurts" (SGD-W worse than frozen on 9/12):** this is the
   "no error" rows; every learner costs when the frozen model is already right, and the cost grows with its dimension
   and with deff.
3. **KB19 T2 and K3, "learning from zero is costly" (KNN-250 −33 %; SGD-0 needs a cold start):** the "from zero"
   column (0.4-37 %) shows the same order of magnitude for a learner with no prior.
4. **Atlas 13 [R8-G], "gated Platt costs 0.00-0.04 % on clean sets":** the gate shows the raw backbone until ≥ 200
   updates exist and the learner's cumulative log loss beats the raw by 1 nat. That acts as k = 0 until the error is
   large enough to show itself, which removes the "no error" cost (12 of 13 clean sets: the gate never opened);
   ungated online Platt cost 0.57-1.79 % on the same sets (0.62-1.79 % with immediate updates, 0.57-1.66 % with
   cohort-delayed updates; atlas 13 §0.3).
5. **E15, "LR15's ≈ 1 % over HEUR2 is not worth 15 features":** with a few hundred to about a thousand independent
   training labels (KB19 §2 D3 puts two of E15's Test sets, ES_1h and NQL_1h, at ≈ 90-360; the training periods are
   longer), a 16-parameter model must remove a logit error of ≈ 0.25-0.8 before it pays in expectation (Part 2); its
   measured intercept error (+0.073) is worth 0.09 % (§3 D), so its margin is shape, not level.

**Two consequences that the experiments did not state:**
- **OE50's prior weight is counted in probes, not in independent outcomes.** With the weight scaled by the design
  effect (m = 50·deff), the simulated cost where the prior is right falls from 1.7-3.2 % to 0.08-0.37 % at deff 10,
  and it beats OE50 at deff 10 in all 12 wrong-prior configurations (logit +0.4 at n = 2,000: −0.65 % against OE50's
  +1.14 %; slope 0.7 at n = 2,000: −0.32 % against +2.19 %). For small errors (logit +0.1, +0.2) it stays within
  0.3 % of the frozen prior, i.e. it mostly declines to learn them. This is a **proposal for Phase 6, untested on real
  probes**: the simulated variant knows the true design effect, which a chart must estimate; E4 chose m = 50 on its
  own probing design; and M21 already estimates deff from block variance (ARCH §10.5).
- **The cheapest repair is the one whose dimension matches the error's.** Against these intercept and slope errors,
  the 2-parameter recalibration beat OE50 in all 12 wrong-prior configurations with independent outcomes and in 8 of
  12 at deff 10; it lost to OE50 only at n = 500 (every scenario at deff 10, and the right prior with independent
  outcomes), and from n = 2,000 it cost less than OE50 even where the prior was right. If real prior
  errors are mostly an intercept and a slope (§5 D), this strengthens the case for running RT-5 early; it does not
  change v1, where C-06 keeps gated Platt as a challenger.

### E. Data
Synthetic only: seven distance buckets with true touch probabilities 0.85 … 0.25, uniform bucket frequencies, n ∈
{500, 2,000, 8,000}, dependence as clusters of 10 identical labels all predicted before any resolves. No market data.

### F. Implementation
`agents/checks/md1_learning_breakeven.py` (numpy only), run as recorded in §12.

### G. Reliability
Math (Parts 1, 2, 4) and simulation (Part 3). The dependence model (identical copies) is an idealisation: real
overlapping outcomes are partially correlated, and their deff varies by bucket and over time. The simulation omits
OE50's PAV projection (which can only help against a monotone truth) and the window W_cal. Conclusions are about
orders of magnitude and orderings, not about real-probe values.

### H. Failure
Reading [MD1] as "OE50 is wrong": OE50 is never far worse than its prior on real data (≤ 0.85 %, E4) and repairs
wrong priors; [MD1] explains where its cost comes from. Reading the deff-scaled variant as validated: it is not.

### I. Validation
RT-5 on real probes (D1-D4), with the deff-scaled OE50 as an added pre-registered arm if Phase 6 accepts it (§13
decision 14).

### J. APEX integration
M21: OE50 stays as shipped (ARCH §10.3). The rule of §8 F follows from this section.

### K. Sources
[MD1 Parts 1-4]; [E4 R4, §5.4]; [KB15 §7]; [KB19 §2 D3, D6, §8.3]; [atlas 13 §0.3]; [E15 D2, S1].

---

## 8. Training versus deployment: why the engine ships only frozen lightweight inference (spec §18.2)

### A. Concept
Spec §18.2: Pine is not a machine-learning research environment; heavy training happens outside, with reproducible
experiments; only fixed parameters, formulas or lightweight inference move into Pine; no claim of on-chart training
unless it genuinely exists; the research model and the deployed model are documented separately. APEX goes one step
further: it ships no trained multi-feature model at all, and its on-chart estimators are restricted to a class that
can be audited. [design, on L2 evidence]

### B. Foundation
Spec §18.2; the deployment protocol (KB19 §7; E15 A9); Pine v6's execution limits (atlas 18; KB19 §3.0 cost model).

### C. Mechanism: the argument, step by step
1. **The signal budget is small** (§1 D): the best achievable gain on direction is below 1 % even for an oracle.
2. **A chart's independent sample is small.** W_cal = 10,000 bars at H = 60 holds ≈ 14,000 probe records, ≈ 4,700 per
   tercile; per-tercile K4 is supported only while deff ≲ 4.6 (ARCH §10.4). A multi-feature learner would face the
   same n_eff.
3. **On-chart learners lose to frozen fits** in the measured cases (KB19 T2: SGD-0 +3.84 % vs frozen +4.85 %; SGD-W
   worse than frozen on 9/12; KNN-250 −33 %), and [MD1] shows why: noise cost grows with dimension and deff.
4. **Pine's limits make training costly and fragile:** no matrix training library, the kNN cost grows with the
   buffer, and the real cost is feature parity (500-bar normalisers, per-clock-time volume history, level-path scans;
   E15 D2).
5. **History depends on the user's plan and start point.** TradingView loads at least 5,000 / 10,000 / 20,000 /
   25,000 / 40,000 bars by plan (ARCH §10.4). A learner whose state depends on all loaded history gives different
   numbers on different plans and start points; P6-S1 requires start-point parity, which needs bounded state.
6. **Auditability:** a frozen number has a SHA-256, a generator and a parity test; a self-training chart has none.
7. **Honesty:** a "self-learning" claim must be literally true (spec §18.2). APEX's only on-chart estimators are
   bounded and described as what they are.

### D. Mathematics: the parameter budget of the shipped engine
(Classified from MATH Part C, ARCH §8-§10 and the registry; counts are this document's.)

| Class | Items | How many numbers | Fitted to outcome labels? | Overfitting route | Control |
|---|---|---|---|---|---|
| **Offline-fitted predictive weights** | RESEARCH β (1.548, −1.053, −0.174, −0.573) | 4 | yes (E3 B.7, pooled MLE, date-clustered SEs) | in-sample fit; transfer | LOIO ±4.3 pp; RESEARCH only, K3 (C-05) |
| | σ₁ = 0.625 | 1 | no: Brownian range constant, confirmed (E4 R4) | scale mis-specification at short H | [QM1] slopes; OE50; gate |
| | d_app = 0.33·H^0.57; imminent 0.18 ATR | 3 | yes (E6 T7, fitted on H ≤ 20): a fallback used only while pPrior is na; "imminent" is an optional flag | — | MATH AI-7 |
| **Selected hyperparameters** | windows (500, 33·H, W_cal, W_blk), status thresholds (25/10), tercile cuts, Hys-B, buckets (7 edges), m = 50, gate constants, horizon grid, Auto H, cooldown 6, CRR bands, placebo geometry, … | ≈ 54 of the 58 rows of MATH Part C (some are resource rules or design values) | chosen on experiment results | **selection**: post-hoc W_g = 33·H; Auto H 60 on 1h a post-TEST judgement; gate constants exploratory | pre-registration; "no parameter fitted in Phase 6" except P6-M2/M3/P1 (VP §2.3); PBO and DSR for re-tuning (VP §5 item 7) |
| **On-chart estimators (bounded, causal)** | cone rings (8 anchors × 3 terciles, quantiles at each); OE50 (7 shifts); gate block statistics (≈ 142 per block); DS ring (≤ 1,000 logits); volatility slot tables and percentile ranks; coverage ring; ledgers (R) | data-dependent, bounded by window | estimated on this chart's resolved data | noise at small n; start-point dependence | n printed; status and gate; W_cal, ring caps; P6-S1 |

So the shipped model is: **five numbers that encode offline knowledge** (plus a three-number permission fallback), **about fifty
choices**, and **a handful of
bounded estimators**. No component has free-form weights learned on the chart.

### E. Data
E15 D2; KB19 T2, T3; ARCH §10.4 (window arithmetic, plan limits); MATH Part C.

### F. Implementation: the rule for an admissible on-chart estimator
Synthesised from §7 and the shipped design; every shipped estimator satisfies all six clauses, and each rejected
learner fails at least one:
1. **Bounded state of additive sufficient statistics or an order-statistic ring** over a stated window (fails: kNN
   buffer growing with history).
2. **Fixed meaning per dimension** (a bucket, an anchor, a tercile, a session); no free-form feature weights (fails:
   SGD/AdaGrad logistic on features).
3. **Starts from a frozen prior or a labelled fallback, never from zero** (fails: SGD-0, EMP in [MD1]).
4. **Causal and cohort-delayed:** an outcome enters only when resolved (fails: any learner updated on unresolved
   labels).
5. **Typed output with n:** a status or gate decides the type of what it displays; every learned number prints its n
   (fails: the removed `f_calMult`, a noise multiplier that sits ≥ 10 % off 1 for 66 % / 47 % / 33 % of families at n = 10 / 40 / 80 under a true null, LEDGER row 167).
6. **Pine-versus-Python parity and start-point parity tested.**

**Deployment path for any future frozen model** (KB19 §7; ARCH §8.2): pre-register → purged walk-forward → A9 or the
export protocol → freeze to JSON (coefficients, scaler statistics, feature definitions, clip range, version) → a
generator writes the Pine constants (hand transcription forbidden) → parity at 1e-9 relative plus a ≥ 6-cut prefix
test → on-chart prequential monitor → retirement rule → SHA-256 in `APEX_CHANGELOG.md`.

### G. Reliability
L2 for steps 1, 3 and 5 of the argument; math for step 2; L4 for the general conclusion that no future learner of this
kind would do better on these markets (it rests on the tested families only).

### H. Failure
Hand-transcribed coefficients; train/serve skew; adjusted research data against unadjusted chart data (L10); a
learner's n changing with the plan; a frozen cell used at an H it was not fitted for.

### I. Validation
Parity and prefix tests (KB19 §7 gate 5); P6-S1 (start-point parity); P6-R1 (Profiler, run by the user).

### J. APEX integration
M17 (prior constants), M20 (rings), M21 (OE50, gate), M26 (readouts). **Not used: on-chart training of any
multi-feature model, because it lost to frozen fits where tested and violates the admissibility rule.**

### K. Sources
Spec ∞ §18.2; [KB19 §3.0, §4, §7, §8.3]; [E15 D2]; [ARCH §8.2, §10.4]; [MATH Part C, AI-7]; [VP §2.3, §5];
[MD1 Part 3].

---

## 9. Model validation: offline acceptance and on-chart monitoring (spec §28)

### A. Concept
Two layers. Offline validation decides **what ships** (a component, a constant, a cell). On-chart validation decides
**what type a displayed number has** on this chart (K3 or K4) and whether a record may carry verdict words. [design]

### B. Foundation
Diebold & Mariano (1995) with HAC (Newey & West 1987); White (2000); Hansen (2005); Bailey & López de Prado (2014);
Bailey et al. (2017); Howard et al. (2021); Bergmeir, Hyndman & Koo (2018) on when CV is valid (statuses in §16).

### C. Mechanism
- **Chronology:** no shuffled bars; DEV/TEST by time; purge overlapping labels and embargo H + 513 bars; the test is
  read once (VP §5 item 3; KB32 §2).
- **Strong baselines:** placebo, mirror, no trade, the E2/E16 rules, geometry-matched random entries (VP §5 item 9).
- **Proper scores:** log loss primary, Brier secondary; AUC is ranking only and can exceed 0.5 while log loss is worse
  than climatology (CL_1h GBM: AUC 0.569, ΔLL −10.6 %, KB19 §2 D1).
- **Dependence:** n_eff = n/H for overlapping outcomes, deff = V/Σp(1−p); the larger of stationary-bootstrap and HAC
  standard errors, because the bootstrap was anti-conservative at n ≈ 500 (coverage 0.92, E5 R10) (VP §5 item 4).
- **Selection:** Holm within research families, BH q = 0.10 for descriptive flags, PBO and DSR for any re-tuned value,
  MDE printed beside every null (VP §5 items 6-8).
- **Anytime validity** for any statistic watched over time (the gate, the verdict): u(v) = √((v+ρ)·ln((v+ρ)/(ρα²))),
  ρ = 10, α = 0.05; on sliding windows the guarantee is approximate (VP §5 item 5).

### D. Mathematics
Covered by AG05 §6-§7, §10 and §12 and by KB14/KB32; the facts used here: power (§1 D); DE (§1 D); the CS formula above; ΔLL %.

### E. Data
VP §2.1 datasets (CME NQ/ES/YM/RTY/GC/CL 5m/15m/1h, BTC 1h), DEV = first 70 %, TEST = last 30 %, fresh windows after
the design period.

### F. Implementation
Offline: `apexstats` (purge_embargo, walk_forward_splits, optimal_block_length, pbo_cscv, deflated_sharpe_from_trials),
the harness, `check_apex.py`. On chart: M21's gate and drift audit (F-51), M23's three-way verdict (F-67; **REMOVED by
R-106**), M26's readouts (ECE with its noise floor, Debug only). **No prequential ΔLL monitor is built**, because no fitted
multi-feature model ships (§14 D7).

### G. Reliability
The protections are design; their weak points are measured: E15's day-block bootstrap rejects a true null in 9-15 %
of nulls at nominal 5 % on 16-day windows (E15 D4); the confidence-sequence monitor had ≤ 1.4 % false alarms under
peeking against 10-20 % for a naive z ≥ 2 (calib_ml via KB19 §7 G). L2.

### H. Failure
Test reuse (+0.02-0.04 AUC, L7); shuffled CV (+0.05-0.19); peeking at a running statistic without an anytime bound;
reporting a significant null without its MDE; a weak benchmark.

### I. Validation (of the validation)
Simulation hygiene (VP §5 item 15: fixed seeds, disjoint tuning and confirmation seeds); script and data SHA-256 per
result (item 14); every dataset reported, including failures (item 11).

### J. APEX integration
The offline harness is not a module; M21 (gate), M23 (verdict; **REMOVED by R-106**), M26 (readouts) carry the
on-chart layer. Phase 6 tests that bear on modelling: P6-P1, P6-P1b, P6-F1, P6-S1, VP-D4/AC-13, RT-5, RT-7, P6-M1
(kill rule; OUT OF SCOPE by R-106, ARCH §19.2, with P6-S1's marker-event, state, stop and CRR′ clauses).

### K. Sources
[VP §2-§6]; [KB32 §2, §5, §6]; [KB19 §2 D1, §7]; [E5 R10]; [E15 D4]; Diebold & Mariano (1995); Newey & West (1987);
White (2000); Hansen (2005); Bailey & López de Prado (2014); Bailey et al. (2017); Howard et al. (2021); Bergmeir,
Hyndman & Koo (2018).

---

## 10. The four kinds of number: types, transitions and display (spec §17)

### A. Concept
Spec §17 requires at least four kinds of number, never presented as interchangeable: feature score, relative
ranking, uncalibrated model confidence, calibrated empirical probability. ARCH §7.1 implements them as K1-K4, adds R
(a realised rate) and separates plain measurements. The type is a property of **the evidence behind a number**, not
of the number. [design]

### B. Foundation
Automation-bias research: decision aids without reliability information lead users to follow wrong advice (Goddard et
al. 2012, a review of 74 studies; McGuirl & Sarter 2006 on updated confidence information) [cited by atlas 13 §3.1 via
study x1_behavioral; not opened here]. The calibration hierarchy (Van Calster et al. 2016) fixes what "calibrated"
must mean before the word is used.

### C. Mechanism
A % sign invites a frequency reading. The engine therefore allows "%" only where a frequency claim is backed: a K4
probability (calibrated on this chart's own resolved outcomes, shown with ±) or an R rate (a past record, shown with
n and an interval). Everything else is a score, a rank, a model estimate written as a decimal, or a measurement in a
unit.

### D. Mathematics: the map and the transitions

| Spec §17 kind | ARCH type | APEX example | Format | "%" | Evidence behind it |
|---|---|---|---|---|---|
| Feature score | **K1** | FQS; setup checks "a/6" | integer + "score" or "a/b" | never | a heuristic combination; no frequency meaning |
| Relative ranking | **K2** | Draw Score "DS 74"; "rank r of N" | integer 0-100 or rank | never | an order statistic over a stated reference set |
| Uncalibrated model confidence | **K3** | "reach ≈0.62 est."; race triple; ETA50 | decimal with ≈ and "est." plus source | never | a model; uncalibrated, or calibrated in research only |
| Calibrated empirical probability | **K4** | "PoT 60b 64% ±6" | % with ± and H | yes | this chart's outcomes for this outcome and H passed the gate |
| (not in §17) | **R** | "51% [40-62] · n 80" | % with interval and n | yes | a past record of a defined class |
| (not in §17) | measurement | "1.8 ATR", "CRR 0.03", "break-even 0.55" | number + unit | never | observation or arithmetic |

**Transitions (the life of a number):**
1. A research model (offline) produces an estimate of a registered outcome at H (O1/O5) → it ships only as a frozen
   cell through the export protocol → on the chart it is **K3** ("research-calibrated" if the cell is RESEARCH, plain
   model otherwise).
2. OE50 shifts its level → still **K3**.
3. The gate's clauses all hold → **K4** for that outcome and H on this chart; any OFF condition → back to **K3**.
4. **K1 and K2 never become K4 directly.** A score or rank becomes a probability only through an explicit
   score-to-probability model, which must then pass the same gate (atlas 13 §3.1). The Draw Score is a K2 rank of the
   **frozen** prior's logit, so it never inherits K4 when the reach estimate earns it.
5. **R never becomes K3 or K4:** a past rate describes the past; the scenario's record does not certify the next case.
6. A number of one target is never a number of another (FS §1.2): a K4 touch probability is not a direction or win
   probability.

**Output → type (ARCH §7.4, condensed):** marker = categorical L4 with R records; flat path = L4 scenario statement;
cone bounds = L2; range coverage = R; target distance = L2; Draw Score = K2; reach = K3 → K4; first-touch geometry = K3
(never on markers or alerts); structure state = categorical L4 "not a forecast"; regime = categorical L4 with an L2
percentile; setup score = K1; forecast score FQS = K1; CRR, R:R, break-even = L2. *(R-106: the marker, setup-score,
CRR/R:R/break-even and marker-record rows are REMOVED (ARCH §7.4); the cone coverage readout is the only R number
left.)*

### E. Data
None needed for the definitions; [R8-G] and P6-P1 measure how often K4 is earned and how often it is wrong.

### F. Implementation
`f_fmtProb` returns a string only for K4 with a half-width; `f_fmtR` only with an interval and n; `f_tag` writes
`[K·L]` tags; lints L-PCT (no "%" in any string literal except the two formatters and the whitelisted "80% range"),
L-WORDS (no "accuracy", "win rate", "high probability", L5 words), L-TAG (every label, tooltip, alert and plot title
carries a tag) (ARCH §7.3; R-41).

### G. Reliability
The lints are mechanical (L2 once run at every build step). Whether K4 is *deserved* depends on the gate's
operating characteristics: exploratory [R8-G], to be measured by P6-P1.

### H. Failure
A K2 rank written with "%" (atlas 13's own example "top 12 %" would do it, §14 D1); a K3 estimate written as "≈62%";
the "80%" cone band read as a probability (it is a quantile definition, hence the single whitelisted string); an R
record read as a forecast.

### I. Validation
VP §3.3 honesty and typing tests; atlas 13's static audit (0 untyped percentages).

### J. APEX integration
M25 formats every number through the two formatters; M21 sets K3/K4; M17 emits K2 and K3; M20 emits L2 and R; M23
emits R (**REMOVED by R-106**). INCLUDE-CORE.

### K. Sources
Spec ∞ §17; [ARCH §7.1-§7.4, R-41, A-16]; [atlas 13 §3.1]; [KB15 §2]; [KB31 §1]; Goddard et al. (2012); McGuirl &
Sarter (2006); Van Calster et al. (2016).

---

## 11. Uncertainty and ensembles (spec §17.2-§17.3)

### A. Concept
Spec §17.2 lists model, data, parameter, regime, aleatoric and epistemic uncertainty and prediction intervals, and
asks that uncertainty be shown honestly, without decorative percentages. Spec §17.3 lists ensemble methods and allows
only the combination of **independently useful** models. [design]

### B. Foundation
The aleatoric/epistemic distinction (outcome randomness versus lack of knowledge) [EDU, from knowledge]; prediction
intervals (§4 B); shrinkage ensembles, Kalman filters and Bayesian model averaging as catalogued by atlas 12 §3.9.

### C. Mechanism
Each kind of uncertainty has a different cure, so each needs its own display: more data cures estimation error but
not outcome randomness; a gate cures nothing but tells the user which numbers to trust; conditioning on a regime
moves regime uncertainty into the forecast itself.

### D. The map from uncertainty to display

| Kind | Where it lives in APEX | Quantity | Display | Module |
|---|---|---|---|---|
| Aleatoric (outcome randomness) | the H-bar move; the touch outcome | cone [q10, q90] of z by tercile; a K4 probability is itself an aleatoric statement | cone; K4 value | M20, M21 |
| Parameter / estimation | OE50 shifts; cone quantiles; ledgers | K4 half-width max(5 pp, 1.96·√(deff·p(1−p)/n_b)); n with every learned number; Wilson-type R intervals | "±6", "n 80", "[40-62]" | M21, M23 (**REMOVED by R-106**), M25 |
| Data (insufficient history) | cone ring, DS ring, slot tables, gate sample | n_eff; warm-up counters | cone status NORMAL / PROVISIONAL / U0 / NONE; "DS —, ranking warms up"; "n/a: <reason>" | M20, M17, M01 |
| Model (wrong form) | prior cell; cone on some CME sets | gate clauses (c)-(g); per-dataset coverage failures | K3 instead of K4; CME cone capped PROVISIONAL at H ≥ 40 (A-44); EM_H fallback labelled "model" | M21, M20 |
| Regime | volatility state | tercile g; session bucket | conditioning of the cone; gate clauses (e)/(e′); descriptive regime label | M09, M16, M20, M21 |
| Epistemic about direction | none can be quantified with skill | — | **no number**: "no-drift scenario · not a forecast"; structure state "not a forecast" | M20, M18 |

**Ensembles.** None is justified, because no two independently useful models exist for any target:
- **Direction / path:** every component failed alone (0/99, 0/160); the out-of-sample shrinkage blend fitted weights
  of 0 in many blocks and made exactly zero forecasts on 4,738 and 4,272 holdout origins on YM and GC 5m; its only
  nominal wins were not significant after Holm (atlas 12 §3.9; E1 method g).
- **Touch:** every learner that beats the heuristics uses distance; their errors are highly correlated, so stacking them
  would count one information source several times (REG §0.2 rule 5).
- **Votes:** ten momentum votes carry N_eff ≈ 1.9-2.0; three HTF rows ≈ 2.0-2.1 effective (E9; E11; REG RG-3,
  RG-4).
- **Regime-aware ensembles:** regime rows add ≤ 0.3 % log loss (E4 §6.2); trend labels persist as long on
  direction-randomised data (E4 R5).

### E. Data
E1 method g; E4 R5, §6.2; E9; E11; E15.

### F. Implementation
No ensemble code. Group scores in the registry are descriptive and have directional weight 0 (REG §10).

### G. Reliability
L2 for the null results; the absence of untested ensemble types (stacking of untested learners) is not evidence of
their failure.

### H. Failure
A false ensemble: several transforms of distance, or several momentum indicators, counted as agreeing evidence
(spec §17.3's own example).

### I. Validation
Atlas 12's F5 harness promotion rule for any future component; any ensemble would also need A9.

### J. APEX integration
M20, M21, M25 carry the uncertainty displays. **Ensembles: not used, because no independently useful models exist.**

### K. Sources
Spec ∞ §17.2-§17.3; [atlas 12 §3.9]; [E1 method g]; [E4 R5, §6.2]; [E9]; [E11]; [REG §0.2, §10]; [ARCH §9-§10,
A-44].

---

## 12. Check MD1: learning break-even (what was run)

- **File:** `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/md1_learning_breakeven.py`; output
  `md1_learning_breakeven.out.txt` in the same folder.
- **Command** (repository root; numpy 2.5.3, Python 3.13.18; ≈ 10 s):
  `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/md1_learning_breakeven.py > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/md1_learning_breakeven.out.txt`
- **Data:** synthetic only. Seed 20261216; 200 replications per configuration.

**Part 1. Exact cost of a constant logit error** (nats; % of the entropy H(p)):

| p | δ = 0.05 | δ = 0.10 | δ = 0.20 | δ = 0.40 | exact / ½δ²p(1−p) |
|---|---|---|---|---|---|
| 0.10 | 0.035 % | 0.142 % | 0.584 % | 2.464 % | 1.013-1.113 |
| 0.25 | 0.042 % | 0.169 % | 0.689 % | 2.839 % | 1.008-1.064 |
| 0.50 | 0.045 % | 0.180 % | 0.720 % | 2.866 % | 0.993-1.000 |
| 0.75 | 0.041 % | 0.164 % | 0.644 % | 2.487 % | 0.932-0.992 |

**Part 2. Break-even logit error δ* = √(k/(n_eff·p(1−p))) at p = 0.5** (pp in brackets):

| k | n_eff 100 | 300 | 1,000 | 5,000 |
|---|---|---|---|---|
| 1 | 0.200 (5.0) | 0.115 (2.9) | 0.063 (1.6) | 0.028 (0.7) |
| 2 | 0.283 (7.1) | 0.163 (4.1) | 0.089 (2.2) | 0.040 (1.0) |
| 7 | 0.529 (13.2) | 0.306 (7.6) | 0.167 (4.2) | 0.075 (1.9) |
| 16 | 0.800 (20.0) | 0.462 (11.5) | 0.253 (6.3) | 0.113 (2.8) |

Cost of E15's median Test CITL (a20; Brier as the E[p(1−p)] proxy): HEUR1 +0.086 → 0.13 %; HEUR2 +0.057 → 0.055 %;
LR15 +0.073 → 0.090 % of their log loss.

**Part 3. Prequential simulation.** Seven buckets, true p = 0.85, 0.75, … , 0.25. Learners: FROZEN (prior), OE50
(MATH F-50 without PAV), GLOBAL50 (one shrunk shift), PLATT2 (2-parameter logistic recalibration, ridge λ = 10 toward
the identity, refitted every 50 resolved outcomes; **not** atlas 13's gated version), EMP (per-bucket Laplace rate,
no prior), OE50D (OE50 with m = 50·c). Dependence c = 10 means clusters of 10 identical labels, all predicted before
any resolves. Learner minus FROZEN, % of FROZEN's log loss, mean (SE), share of replications where the learner wins:

| Prior | n | c | OE50 | GLOBAL50 | PLATT2 | EMP | OE50D |
|---|---|---|---|---|---|---|---|
| right | 500 | 1 | +0.33 (0.03) 0.21 | +0.27 (0.02) 0.10 | +0.43 (0.03) 0.11 | +3.53 (0.05) 0.00 | = OE50 |
| right | 500 | 10 | +3.15 (0.25) 0.19 | +3.16 (0.19) 0.07 | +4.16 (0.28) 0.12 | +36.96 (0.62) 0.00 | +0.08 (0.05) 0.38 |
| right | 2,000 | 1 | +0.29 (0.01) 0.05 | +0.12 (0.00) 0.06 | +0.22 (0.01) 0.04 | +1.26 (0.01) 0.00 | = OE50 |
| right | 2,000 | 10 | +3.18 (0.10) 0.04 | +1.24 (0.06) 0.04 | +2.06 (0.08) 0.04 | +14.79 (0.12) 0.00 | +0.25 (0.04) 0.27 |
| right | 8,000 | 1 | +0.16 (0.00) 0.01 | +0.04 (0.00) 0.04 | +0.08 (0.00) 0.01 | +0.42 (0.00) 0.00 | = OE50 |
| right | 8,000 | 10 | +1.70 (0.03) 0.00 | +0.48 (0.02) 0.04 | +0.84 (0.02) 0.01 | +4.78 (0.03) 0.00 | +0.37 (0.02) 0.10 |
| logit +0.1 | 8,000 | 1 | −0.00 (0.01) 0.47 | −0.12 (0.01) 0.94 | −0.09 (0.01) 0.88 | +0.25 (0.01) 0.01 | = OE50 |
| logit +0.2 | 500 | 1 | −0.06 (0.04) 0.50 | −0.36 (0.05) 0.67 | −0.17 (0.05) 0.52 | +2.82 (0.07) 0.01 | = OE50 |
| logit +0.2 | 2,000 | 1 | −0.29 (0.02) 0.83 | −0.52 (0.02) 0.97 | −0.45 (0.02) 0.95 | +0.57 (0.02) 0.04 | = OE50 |
| logit +0.2 | 8,000 | 10 | +1.06 (0.04) 0.05 | −0.17 (0.04) 0.56 | +0.17 (0.04) 0.34 | +4.07 (0.05) 0.00 | −0.10 (0.03) 0.56 |
| logit +0.4 | 500 | 1 | −1.13 (0.07) 0.93 | −2.00 (0.09) 0.98 | −1.78 (0.09) 0.97 | +0.92 (0.11) 0.28 | = OE50 |
| logit +0.4 | 2,000 | 10 | +1.14 (0.15) 0.30 | −0.99 (0.13) 0.68 | −0.28 (0.14) 0.49 | +11.89 (0.20) 0.00 | −0.65 (0.06) 0.71 |
| logit +0.4 | 8,000 | 10 | −0.80 (0.08) 0.77 | −2.02 (0.07) 0.98 | −1.80 (0.08) 0.96 | +2.04 (0.08) 0.03 | −1.44 (0.05) 0.99 |
| slope 0.7 | 500 | 1 | −0.77 (0.05) 0.85 | +0.29 (0.04) 0.27 | −1.15 (0.07) 0.89 | +1.54 (0.10) 0.12 | = OE50 |
| slope 0.7 | 2,000 | 1 | −1.32 (0.03) 1.00 | +0.09 (0.02) 0.34 | −1.64 (0.04) 1.00 | −0.67 (0.04) 0.88 | = OE50 |
| slope 0.7 | 8,000 | 1 | −1.74 (0.02) 1.00 | −0.07 (0.01) 0.80 | −1.88 (0.02) 1.00 | −1.57 (0.02) 1.00 | = OE50 |
| slope 0.7 | 2,000 | 10 | +2.19 (0.13) 0.12 | +2.15 (0.10) 0.03 | +0.96 (0.14) 0.32 | +12.88 (0.19) 0.00 | −0.32 (0.06) 0.60 |
| slope 0.7 | 8,000 | 10 | −0.02 (0.07) 0.50 | +0.62 (0.04) 0.09 | −0.95 (0.07) 0.85 | +2.78 (0.08) 0.01 | −0.94 (0.05) 0.93 |

(The output file holds all 30 configurations.) Ratios of the c = 10 to the c = 1 cost where the prior is right: 9.7
(OE50, n = 500), 10.8 (2,000), 10.6 (8,000); the cost scales with the design effect.

**Part 4. Minimum log-loss excess of a calibration-in-the-large error c:** ½c²/E[p(1−p)] nats, with equality for a
uniform logit shift (Cauchy-Schwarz). For c = 6 pp: 0.0072-0.0120 nats, 1.1-2.2 % of a log loss of 0.55-0.65; for
c = 4.25 pp: 0.56-1.09 %; for c = 2 pp: 0.12-0.24 %. A simulation check (p ~ U(0.1, 0.9), 200,000 draws) reproduces
the bound for a uniform shift (KL 0.00913 against the bound 0.00915 at 6 pp) and shows that a non-uniform error with a
similar CITL costs eight times more (KL 0.0723 at a CITL of 5.4 pp).

**What MD1 does not show:** anything about real probes. Its dependence model is idealised, it has no window, no PAV
and no gate, and the deff-scaled OE50D knows the true design effect, which a chart must estimate.

---

## 13. Decisions for APEX

| # | Decision | Module | Evidence |
|---|---|---|---|
| 1 | No direction model, no direction probability, every directional weight 0; the structure state is labelled "not a forecast" | M18, M15, M25 | E17 T1 (0/160); E15 (0/12); KB19 T2 (0/36); E1 (0/99); C-14 |
| 2 | The firewall between the six targets is enforced in strings, tooltips and rules | M20, M21, M23 (**REMOVED by R-106**), M25 | FS §1.2; E17 B1 T6 and Part D (first passage as a win probability BSS −0.30 to −0.39) |
| 3 | No machine-learning model in v1; product wording "no machine-learning model; one on-chart calibration estimator (OE50)" | all | E15 D2 (A9 not passed; +1.26 % / −0.32 % over HEUR2); KB19 §0; §14 D6 |
| 4 | The touch prior stays a 1-constant formula (p₀) or a 4-coefficient logit (RESEARCH cell); new cells only through the ARCH §8.2 export protocol, fitted per H and checked per instrument | M17, M21 | E3 B.7; E4 R4; E17 R10.5 (29/136 per-dataset failures); E15 R10.7 (per-H fitting) |
| 5 | Only d (with ATR), lvr, H, tercile and session bucket may enter a K3/K4 number or cone quantile; any new input needs a fresh-data test (RT-7 for the clock term) | M15, M17, M20, M21 | E15 B.5, D3.3-D3.4; KB19 §6A row 7; ARCH §7.5 |
| 6 | Every feature carries its causality class and first valid bar; events stamped at confirmation; HTF reads `[1]`-shifted only | M01-M15 | KB19 T1 (L3: AUC to 0.66-0.88; L2: up to +0.045) |
| 7 | Validation is chronological with purge and embargo; strong and geometry-matched baselines; log loss primary; PBO/DSR for any re-tuned value; MDE beside every null | offline harness | VP §5; KB32 §2, §6; KB19 T1 (shuffled CV +0.05-0.19) |
| 8 | OE50 stays ON for every cell, bounded and cohort-delayed, with PAV; probes never counted as independent | M21 | E4 R4; ARCH §10.3, §10.6; [MD1 Part 3] |
| 9 | K4 only through the gate, per outcome and per H; no ECE veto; K4 interval never narrower than the gate's tolerance | M21, M25 | ARCH §10.5, A-6; [R8-G]; [QM3] via AG05 |
| 10 | Only frozen lightweight inference ships; on-chart estimators must satisfy the six-clause admissibility rule (§8 F) | M17, M20, M21 | KB19 T2 (SGD-W worse than frozen 9/12; KNN-250 −33 %); [MD1]; spec §18.2 |
| 11 | Any future frozen model follows the KB19 §7 / ARCH §8.2 path: generator export, parity 1e-9, prefix test, SHA-256 in the changelog, prequential monitor and retirement rule | M17, M21, M26 | KB19 §7; E15 A9 |
| 12 | Four kinds of number implemented as K1-K4 + R + measurement; "%" only through `f_fmtProb` and `f_fmtR`; DS is K2 | M25 (all producers) | ARCH §7.1-§7.3, R-41, A-16 |
| 13 | No ensembles; redundant forms of one input never counted as independent evidence | M15, M20 | atlas 12 §3.9; E1 method g; E9; REG §0.2 rule 5 |
| 14 | **Proposed for Phase 6 (not v1):** add two arms to RT-5: gated online Platt (as registered) and OE50 with its prior weight scaled by the window's estimated deff (m = 50·deff); report cost where the prior is right and repair where it is wrong, per timeframe | M21 (research) | [MD1 Part 3]: OE50D cost 0.08-0.37 % vs 1.7-3.2 % at deff 10; KB15 §7 G (deff 1.3-12.5) |
| 15 | **Proposed for Phase 6 (not v1):** report, for every probe stream in P6-P1, the minimum log-loss value of its CITL [MD1 Part 4] beside the realised gain of each calibrator, to separate level errors from shape errors | M21 (research) | [MD1 Part 4]; [R8-G] GC 1h |
| 16 | The cone remains a non-parametric conditional quantile model with tercile conditioning; CRPS, Kupiec and Christoffersen tests are added to the offline evaluation (they need no engine change) | M20; offline | KB20 §0 row 10; Kupiec (1995); Christoffersen (1998) |

---

## 14. Disagreements (stated openly, with the reading that governs)

| # | Topic | One reading | The other reading | Governs |
|---|---|---|---|---|
| D1 | Type of the Draw Score and format of K2/K3 | Atlas 13 §3.1: the Draw Score is a **K1** score; K2 example "top 12 % of this chart's last 500 Draw Scores" (with "%"); K3 written "≈62% model" for validated asset classes. E15 D2 and KB19 §7 D item 8: an uncalibrated touch probability is labelled "Draw Score" | ARCH §7.1, §8.4, A-16: DS is a **K2** temporal percentile of the frozen prior's logit; K2 and K3 never carry "%"; the K3 reach estimate is a separate decimal "≈0.62 est." | **ARCH** (it is the engine contract; the "%" on K2/K3 is exactly what spec §17 forbids) |
| D2 | What "calibrated" requires | Spec §17 "calibrated empirical probability"; atlas 13 "validated asset classes" for K3 "≈x% model" | ARCH: K4 only when **this chart's** outcomes for this outcome and H pass the gate; research calibration stays K3 ("research-calibrated") | **ARCH** (stricter; consistent with the spec's "over adequate independent validation data") |
| D3 | Number of types | Spec §17: "at least four" | ARCH: five types (adds R) plus measurements | **ARCH** (a superset; no conflict with "at least") |
| D4 | Where research calibration holds | Atlas 13 §3.1: CME index and energy futures 5m-1h, GC 5m, EURUSD 1h, S&P daily | ARCH §8.2: RESEARCH cell only for EQIDX/ENERGY at TF ≤ 15m and H = 60; 1h uses p₀ (the 1h-like curve is ≈ 78 % BTC rows and under-predicts CME 1h by 6.6-10.5 pp; the CME 1h lvr weight is "not established") | **ARCH** (E3 R10.2 #2) |
| D5 | The shipped probability map | E15 D3.1 and KB19 §0 item 6, §9: at least a frozen Platt map per asset class and TF (HEUR1), better a HEUR2-type surface, plus at most a gated 2-parameter online Platt map for protection | ARCH §8.2, §10.3: p₀ or the RESEARCH logit, OE50 ON everywhere, gated Platt only as the Phase 6 challenger (C-06); p₀ is never shown with "%" before the gate | **ARCH**. The open point: p₀'s slope is 0.58-0.80 at H = 5 [QM1], E15's HEUR0 concern; the gate's slope clause blocks K4 there, and OE50's buckets are the only on-chart slope repair, slow under dependence [MD1]. RT-5 decides |
| D6 | Is there an on-chart learner? | E15 D2: "APEX contains no machine-learning model **and no on-chart learner**" | MATH F-50 and AG05: OE50 is "the on-chart level learner" (a Beta-Binomial posterior mean per bucket) | **ARCH/MATH** (OE50 exists). The honest wording is "no machine-learning model; one on-chart calibration estimator", which satisfies spec §18.2 because the estimator genuinely runs |
| D7 | Prequential monitor | KB19 §7 D item 6, §9: a ΔLL-versus-benchmark monitor with CITL and a confidence sequence, INCLUDE-CORE in M21/M26 | ARCH: the drift audit F-51 (CITL of the prior with the confidence sequence) and the gate; no ΔLL monitor | **ARCH**. A ΔLL monitor needs a fitted model and a benchmark to compare; v1 ships neither, so the CITL parts are what applies. It becomes required when a fitted multi-feature model ships (decision 11) |
| D8 | Retirement threshold | KB19 §7 D item 7 (proposed, untested): flag when the CS for mean ΔLL excludes 0 negatively, or abs(CITL) > 0.10 with n ≥ 200 | ARCH §10.5: K4 OFF when the CITL equivalence fails at 0.06 or the slope leaves [0.75, 1.33] | **ARCH** (the only implemented rule; KB19's is for a future model) |
| D9 | Forward path and cone colour | Atlas 12 §0, §3.10: a Scenario Path linear in k, ending at the conditional median move, coloured by bias state; E1 §11.2: colour the cone by bias state | ARCH §9.1: flat path at the last close; colour = live qualified state (C-31) | **ARCH** (E1 R10 fourth pass: bias colour pointed the wrong way on CME 1h, MZ slope −0.90; KB20 D1) |
| D10 | Is the flat line a forecast? | ARCH §9.1: "the zero-drift forecast and the only path that is scored"; FS FI-8: it is the best tested point forecast | Its on-chart label: "no-drift scenario · not a forecast" | **ARCH wording governs the chart.** Modelling reading: it is the random-walk point forecast, whose content is "no direction"; the label protects against reading it as a directional call. FI-8 stays open |
| D11 | Time of day in the probability level | E15 D3.3: the clock is the only extra term with a recurring signal and "belongs in the probability level", not deployable on current evidence | ARCH §10.5 (e′), §7.5: clock term OFF; session handled only by the gate's equivalence clause | **ARCH**; RT-7 on fresh data decides whether the term enters the level (never ranking) |
| D12 | Does OE50 repair a broken base? | E4 R4: OE50 repaired a wrong cross-asset prior on BTC (−0.93 % / −1.39 %) | [R8-G]: OE50 cost 1.00 % on the roll-gapped GC 1h base where gated Platt gained 5.59 %; atlas 13 calls the conflict open | **Neither governs a rule** (OE50 is ON by ARCH). This document's reading (L4): the GC 1h gain exceeds what a uniform level error with that chart's CITL can explain by ≥ 4.5 points (≥ 3.4 with the full-stream CITL) [MD1 Part 4], so most of that error is slope, shape or time variation, which a per-bucket level learner with m = 50 repairs slowly. Whether E4's BTC error was mostly a level error is not measured. Decision 15 tests both |
| D13 | Group scores before the decision | Spec §22.2: "calculate group-level scores before the final decision" | ARCH §7.5 and REG §10: every directional weight is 0, the composite is identically zero and not computed; group scores are descriptive | **ARCH** (E15 ablation: no group on ≥ 7/12; E9; the spec's own aim, not letting redundant indicators dominate, is met by weight 0) |
| D14 | Regime-adaptive weights | Spec §22.4: research whether weights should depend on regime; any learned weights evaluated out of sample and frozen | ARCH: no regime-dependent weights | **ARCH** (researched and rejected: regime rows ≤ 0.3 % (E4 §6.2), trend labels persist as on randomised data (E4 R5)); the spec asks for research, not adoption |
| D15 | Is OE50's m = 50 "50 outcomes"? | MATH §A4: "the prior is worth 50 resolved outcomes" | This document: in **independent** outcomes the prior is worth 50/deff, which varies by chart with the probing design (deff 1.3-12.5, KB15 §7 G) [MD1 Part 3] | **MATH** governs the constant (m = 50, VC); the reading is a clarification, and decision 14 proposes a test |

---

## 15. What remains unknown

1. **The gate's real operating characteristics** for this exact block-window implementation: K4 availability, the
   false-label rate and the hysteresis (P6-P1); whether a debiased ECE veto helps (P6-P1b).
2. **Gated online Platt against OE50 on real probes** (RT-5), and whether a deff-scaled OE50 closes the gap
   (decision 14). [MD1] predicts that the answer depends on deff and on the shape of the prior's error; nothing on
   real data shows it yet.
3. **Whether real prior errors are mostly intercept and slope.** The evidence is indirect: E15's positive CITL, [QM1]'s
   short-H slopes, [R8-G]'s GC 1h gain. Decision 15 would measure it.
4. **The session clock term** on fresh data (RT-7).
5. **√k cone interpolation** (P6-F1) and live cone coverage on fresh data (VP-D4/AC-13), including whether the CME cap
   (A-44) can be lifted per root and timeframe.
6. **Whether FQS means anything** (FI-15, atlas 12 F10): no test shows it ranks future coverage error.
7. **Untested learner families:** random forests, XGBoost/CatBoost beyond the tested GBM, SVM, MLPs, recurrent and
   convolutional networks, transformers, reinforcement learning. There is no evidence either way on these data.
8. **Unmeasured leakage traps:** roll adjustment (L10) and FVG/sweep stamping; the size of train/serve skew between
   back-adjusted research data and TradingView continuous futures.
9. **TradingView itself:** compile, Profiler (P6-R1), Bar Replay and realtime behaviour of the engine and of the five
   prototypes; everything so far ran in PineTS.
10. **Per-instrument calibration of new prior cells:** E17's pooled calibration hides 29 (touch) and 24 (first
    passage) per-dataset failures in 136 cells; whether per-H, per-instrument cells pass the export protocol is a
    Phase 6 data task.
11. **Missing forecast metrics:** CRPS, Kupiec and Christoffersen interval tests and clustering of cone misses are not
    implemented (decision 16).
12. **E15's imputation** of missing features by Dev medians before the online learners saw them (up to ≈ 5 % of rows on
    four 5m sets): its effect on K3 T2 is not tested (KB19 §4 F).
13. **The design effect of the shipped probing on real charts** (ARCH assumes ≈ 7 occupied buckets per issue bar;
    P6-P1 measures it), which governs W_cal, the gate's availability and, by [MD1], OE50's cost.

---

## 16. Sources

No web search was run when this document was written. Every external source is cited by an internal document, and
its verification status is the one recorded there. The verification pass (2026-12-17) spot-checked six external
sources with generic web searches (Avramov, Cheng & Metzker 2023; Gupta & Ramdas 2023; Goddard et al. 2012; Howard
et al. 2021; Gu, Kelly & Xiu 2020; Collins et al. 2016): all exist as cited; the Collins wording was corrected.
Where that document records no volume or page numbers, they are given here from knowledge (bibliographic detail only;
no claim rests on them).

**Project sources (primary for every number in this document):**
- Spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` §1.3, §16-§18, §22, §28, §30-§31.
- Engine documents: `apex/APEX_ARCHITECTURE.md` (§3.1, §7-§10, §15, §18-§20); `apex/APEX_MATHEMATICS.md` (§A4, §A5,
  B11, B12, Part C, AI-7); `apex/APEX_FORECASTING_SPECIFICATION.md` (§1-§4, FI-1 … FI-16);
  `apex/APEX_FEATURE_REGISTRY.md` (§0, §10, §11); `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (C-06, row 165).
- Knowledge base: KB14, KB15, KB16 (via MATH §A5), KB18, KB19, KB20, KB31, KB32, VP (`33_VALIDATION/VALIDATION_PLAN.md`).
- Atlas (frozen): `apex/MARKET_KNOWLEDGE_BASE/12_forecasting.md` (§0, §3.9-§3.10); `13_probability_calibration.md`
  (§0.3 [R8-G], §3.1, §3.9); `18_pine_v6_implementation.md` (via KB19).
- Experiments: E1, E3, E4, E5, E9, E11, E15 (with `apex/validation/python/experiments/E15_ml_models/e15analyze.py` for
  the CITL definition: a logit intercept with slope fixed at 1), E16, E17.
- Sibling deliverables: `05_QUANTITATIVE_MATHEMATICS.md` ([QM1], [QM3]); `06_VOLATILITY_REGIME_RESEARCH.md`.
- This document's check: `agents/checks/md1_learning_breakeven.py` and its output.

**Peer-reviewed [PR]:**
- Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *JASA* 102.
  [study-verified per KB19; not opened per KB18]
- Gneiting, T., Balabdaoui, F. & Raftery, A. E. (2007). Probabilistic forecasts, calibration and sharpness. *JRSS-B*.
  [search-verified per KB20]
- Gneiting, T. & Katzfuss, M. (2014). Probabilistic forecasting. *Annual Review of Statistics and Its Application*.
  [search-verified per KB20]
- Koenker, R. & Bassett, G. (1978). Regression quantiles. *Econometrica* 46(1), 33-50. [search-verified by KB16]
- Hyndman, R. J. & Fan, Y. (1996). Sample quantiles in statistical packages. *The American Statistician* 50(4),
  361-365. [search-verified by KB14]
- Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. *The Journal of Derivatives*
  3(2), 73-84; doi:10.3905/jod.1995.407942. [search-verified by KB14; publisher page opened 2026-12-17 (CR-6)]
- Christoffersen, P. F. (1998). Evaluating interval forecasts. *International Economic Review* 39, 841-862.
  [search-verified by KB14]
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*
  13(3), 253-263; doi:10.1080/07350015.1995.10524599. [search-verified by KB16; publisher page opened 2026-12-17
  (CR-6)]
- Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation
  consistent covariance matrix. *Econometrica* 55(3), 703-708. [search-verified by KB16; listed as unverified in KB14
  and KB21]
- White, H. (2000). A reality check for data snooping. *Econometrica* 68(5), 1097-1126. [search-verified by KB16's red
  team]
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business & Economic Statistics* 23(4),
  365-380. [search-verified by KB16's red team]
- Bailey, D. H. & López de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
  [PDF re-read by E5]
- Bailey, D. H., Borwein, J., López de Prado, M. & Zhu, Q. J. (2017). The probability of backtest overfitting.
  [PDF re-read by E5]
- López de Prado, M. (2018). The 10 reasons most machine learning funds fail. *Journal of Portfolio Management*
  44(6), 120-133. [verified by KB19; abstract re-opened by KB19's red team]
- Bergmeir, C., Hyndman, R. J. & Koo, B. (2018). A note on the validity of cross-validation for evaluating
  autoregressive time series prediction. *Computational Statistics & Data Analysis* 120, 70-83. [verified by KB19]
- Gu, S., Kelly, B. & Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies*
  33(5), 2223-2273; doi:10.1093/rfs/hhaa009. [verified by KB19; author PDF re-opened by KB19's red team; record
  publisher-verified and the 0.33-0.40 % range re-read in Table 1 of NBER w25398 by the CR-6 pass, 2026-12-17]
- Avramov, D., Cheng, S. & Metzker, L. (2023). Machine learning vs. economic restrictions: evidence from stock return
  predictability. *Management Science* 69(5), 2587-2619. [verified by KB19, abstract]
- Zeng, A. et al. (2023). Are transformers effective for time series forecasting? AAAI; arXiv 2205.13504. [verified
  by KB19, abstract]
- Collins, G. S., Ogundimu, E. O. & Altman, D. G. (2016). *Statistics in Medicine* 35(2), 214-226: a minimum of 100
  events, ideally 200 or more, for external validation including calibration (the "and ≥ 100 non-events" form is the
  atlas 13 / KB19 design reading). [verified by study calib_ml (abstract), per atlas 13 and KB19; re-checked in the
  verification pass]
- Van Calster, B. et al. (2016). *Journal of Clinical Epidemiology* 74: the calibration hierarchy. [verified by study
  calib_ml (abstract), per atlas 13]
- Gupta, C. & Ramdas, A. (2023). Online Platt scaling with calibeating. ICML; arXiv 2305.00070. [study-verified per
  atlas 13 and KB15]
- Howard, S. R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2021). Time-uniform, nonparametric, nonasymptotic confidence
  sequences. *Annals of Statistics* 49(2). [study-verified per KB14 and MATH §A8]
- Niculescu-Mizil, A. & Caruana, R. (2005). Predicting good probabilities with supervised learning. [via study
  calib_ml; the crossover figure not re-verified]
- Duchi, J., Hazan, E. & Singer, Y. (2011). Adaptive subgradient methods (AdaGrad). [study-verified per KB19]
- Goddard, K. et al. (2012), a review of automation bias; McGuirl, J. M. & Sarter, N. B. (2006), on updated confidence
  information. [cited by atlas 13 §3.1 via study x1_behavioral; not opened]

**Books and educational sources [EDU]:**
- Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning*. [from knowledge per KB19]
- López de Prado, M. (2018). *Advances in Financial Machine Learning*. [study-verified at chapter level per KB19]
- Grinold, R. & Kahn, R., *Active Portfolio Management* (the fundamental law). [from knowledge per KB19]
- Platt, J. (1999). Probabilistic outputs for support vector machines, a chapter in an edited volume. [via study
  calib_ml; not re-verified]

**Official documentation [DOC]:**
- TradingView Pine Script v6 reference and user manual, as cited by atlas 18 and KB19 §3.0 (execution limits,
  `request.security` look-ahead semantics). Not re-opened here.

**Preprints [PRE] and practitioner hypotheses [PH]:** none cited as evidence. The deff-scaled OE50 (decision 14) and
the level-versus-shape reading of [R8-G] (§14 D12) are this document's proposals, labelled L4 and untested on real
data.
