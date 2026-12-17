# 18 · Information theory for APEX: entropy, mutual information, cross-entropy, surprise, complexity and signal-to-noise

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

**Key:** K2_information_theory. **Role:** R5b information-theory researcher. **Spec scope:** APEX ∞ Part V §8.8 (Shannon entropy, conditional entropy, mutual information, information gain, cross-entropy, surprise, complexity, signal-to-noise ratio).

**Status:** complete, 2026-11-30. The study ran on 2026-11-28; its MI runs (T3) were interrupted before three datasets/horizons were finished. This version:
- finishes them with `t3b_parallel.py`, a parallel driver shown to reproduce the sequential `t3_mi.py` output bit for bit (max |diff| = 0 over all 342 ES_1h rows, `out/t3b_check_ES_1h.log`);
- re-runs every aggregation (`t4_summary.py`, `t4b`-`t4d`, `t4f`, and the new `t4g`) **after** the last T3 run finished, so §7.2-7.3 cover all 11 datasets at both horizons. An intermediate draft had built those tables with only 9 datasets at H = 5; §9.2 lists what changed;
- re-checks the numbers of §2-6, §7.1 and §7.4 against `out/` (all matched) and re-opens the key literature (§10).

**Red-team review (R10), 2026-12-10:** corrections applied in place; each is listed in the final section, "Red-team review (R10)".

**Code and outputs:** `apex/validation/python/kb/K2_information_theory/`
- `PREREG.md`: frozen pre-registration. SHA-256 `5f788880…2ace`, 2026-11-28T06:22:50Z, stored in `out/prereg.sha256`. It was written before any market outcome was computed. The hash still matches the file.
- `itlib.py`: estimators and causal features.
- Test scripts:
  - maths: `t1_estimator_checks.py`, `t1b_ordinal_theory.py`, `t1c_recheck.py` (Ross fix, null sizes), `t1d_bruteforce_causality.py` (brute force, no-lookahead), `t1e_shift_null_size.py` (null size at real persistence);
  - pre-registered: `t2_incremental.py` (Q1), `t3_mi.py` (Q1-MI, Q2) and its identical-output parallel driver `t3b_parallel.py`, `t4_summary.py` (verdicts);
  - aggregation and tables only: `t4b_markdown.py`, `t4c_q2_extra.py`, `t4f_doc_tables.py`, `t4g_q2_completion_checks.py` (the pre-registered "informative" rule with per-feature IS/OOS ranks, sign patterns, binned-MI bias by n);
  - post-hoc, labelled as such: `t5_posthoc_sampen.py`, `t5b_posthoc_shape.py`, and `t6_posthoc_robust.py`. T6's decision rule was hashed before its run (`out/t6_prereg.sha256`);
  - post-hoc, explaining Q2: `t1f_power_mi_vs_rank.py` (power simulation), `t4d_rank_shiftnull.py` (rank test on the T3 rows), `t4e_oracle.py` (information ceiling of |R_H|);
  - confirmatory, on a holdout: `t7_confirm_holdout.py`, hashed before its run (`out/t7_prereg.sha256`).
- Every number in this document comes from a file in `out/`.

**Builds on (not repeated here):**
- `quant_regime.final.md` (study): the ER20 noise floor; rolling Hurst and variance-ratio estimates are noise at chartable windows.
- `apex/research/experiments/E9_momentum_factors.md`: momentum feature definitions and loader conventions.
- `apex/MARKET_KNOWLEDGE_BASE/09_volatility.md`: volatility estimators and the robust z-score of true range.
- `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md`: proper scores, block bootstrap, multiple testing.
- `apex/APEX_KNOWLEDGE_BASE/17_TIME_SERIES/TIME_SERIES.md` (K1): lag-1 return ACF within ±0.042 on all 12 intraday series (max |ρ₁| 0.042, RTY 1h; an earlier K1 draft said ±0.045); volatility clustering everywhere.

---

## 0. Bottom line

1. **Complexity of returns does not forecast the next move.** This covers permutation entropy (PE3, PE4), Lempel-Ziv complexity, and ordinal persistence.
   - None adds out-of-sample (OOS) information about the next 5 or 20 bars beyond realised volatility (RV) and the efficiency ratio (ER), for either the size of the move or its direction.
   - Of 528 pre-registered OOS tests, every comparison fails for the big-move target (M1) and for direction (D1) (§7.1).
   - The reason is derived in §5: PE3 is a quadratically attenuated, direction-blind measure of lag-1 autocorrelation.
     - A 2-SD PE3 signal inside a 120-bar window needs φ ≈ 0.62 (exact arcsin formula; the quadratic approximation gives 0.57). Real lag-1 autocorrelations are within ±0.042 (K1).
     - Rolling PE3 on the 11 datasets has a mean and SD close to those of PE3 of iid noise (moments compared; no formal distribution test, §5 E).
2. **Sample entropy (SampEn) is the only entropy feature with a replicated OOS increment, and only for the *level* of future volatility (target M2).**
   - The pre-registered criteria pass for M2 at H = 5 (entropy block, 3 of 4 families, median −0.62% squared error).
   - SampEn alone passes at H = 5 and at H = 20 (medians −0.94% and −2.43%).
3. **The increment is not temporal regularity. It is the shape of the window's return distribution.** This is post-hoc work (T5, T5b, T6) plus a confirmatory holdout (T7).
   - At H = 20 a time-order-free version of SampEn absorbs it completely.
   - A jump-robust scale, ln median|r| over 20 and 120 bars, subsumes SampEn at both horizons (T6's decision rule, fixed before the run) and is better than it at H = 5:
     - medians −1.59% (H = 5) and −2.72% (H = 20), against SampEn's −0.91% and −1.52%;
     - SampEn adds −0.13% and +0.04% on top of it;
     - at H = 20 the advantage is in the median only: robust scale has significant gains in 2 families against SampEn's 3, and the direct non-nested comparison is significant in 2 of 11 datasets.
   - On a disjoint 2026 NQ holdout the pre-registered verdict was **PARTIAL**:
     - confirmed at H = 5 (−1.72%, CI excluding 0; SampEn adds +0.03%);
     - same sign but not significant at H = 20 (−1.85%, CI includes 0). There SampEn alone *was* significant (−1.47%, CI excluding 0) and the direct comparison did not separate the two (robust scale vs SampEn −0.38%, CI includes 0). SampEn added nothing significant beyond robust scale at either H.
4. **Model-free MI ranking (Q2)** (§7.2-7.3).
   - **Only volatility-type features carry replicated information about the next 5-20 bars, and only about the size of the move.** These are Parkinson and realised volatility, the surprise score, and at H = 5 the ATR ratio, relative volume and time of day. The rank test adds the volatility asymmetry: moves are larger after declines (§7.3).
   - Under the pre-registered definition (excess-MI p < 0.01 in ≥ 6 of 11 datasets, with IS/OOS ranks reported) **five features are "informative" for |R_H| at H = 5**: lpark20 and log RV over 20 and 5 bars (7 of 11 each), the ATR ratio and relative volume (6 of 11). Their IS and OOS MI ranks agree (lpark20: median rank 2 of 28 in both). **None qualifies at H = 20**, where the thinned samples are four times smaller and the KSG test is underpowered.
   - No feature, entropy included, has replicated MI with direction (D1) at either horizon.
   - The MI ranking agrees moderately with the |Spearman| ranking for size (Kendall τ +0.51 at H = 20, +0.69 at H = 5) and not at all for direction.
   - Post-hoc checks (simulation T1f; the same market rows, T4d):
     - **for monotone dependence a rank test needs about ten times less data than KSG MI**;
     - MI's own strength is scale dependence. Volatility features carry MI with the *signed* return, which the rank test mostly cannot see (54 MI detections vs 20 rank detections at H = 5; 26 vs 4 at H = 20), because they predict its spread, not its sign.
   - So **MI with a signed return is never directional evidence**, and MI complements rank correlation rather than replacing it.
   - **|R_H| is a poor target for scale features.** Even an oracle that knew the next H bars' realised volatility has only 0.26 nats about |R_H| at H = 20 (T4e). That ceiling assumes features reach |R_H| only through forward volatility, which holds approximately (§7.3). Forward realised volatility is the right target.
5. **What APEX should use** (§8):
   - **INCLUDE-CORE:**
     - log-loss / cross-entropy as the primary skill score (Modules 21, 26);
     - copula-KSG mutual information and conditional MI, with serial-dependence-aware nulls, as the research tool for the feature registry and redundancy audit (Module 15; offline only). It is always paired with a rank-correlation screen, because MI alone is underpowered for monotone effects;
     - forward realised volatility as the evaluation target for every scale feature (Modules 20, 21);
     - the conversion I = ½ ln(1 + SNR), which turns every reported IC or R² into nats and a Kelly ceiling.
   - **INCLUDE-OPTIONAL:** the jump-robust scale ln median|r| as a companion to RV in Module 09. It needs a confirmatory replication at H = 20.
   - **EXCLUDE from the indicator:** PE, LZ, ordinal persistence, SampEn (no significant gain beyond the robust scale in T6 or T7, and O(W²); kept as an offline comparator for the H ≥ 20 replication), Shannon entropy of the binned return distribution (a volatility proxy), and any "surprise" or "shock" feature (|r|/σ re-labelled).
6. **High entropy is not bullish, bearish or "random".**
   - High PE only says that ordinal patterns of order 3 look iid, which is the default state of returns at every frequency tested here.
   - Low SampEn says the window's volatility came from a few large moves. It says nothing about direction (§7.4).

---

## 1. How to read this document

**Evidence levels (spec Part I §1.3).** Every concept below carries a tag:
- **L1** observed data (OHLCV);
- **L2** a mathematical transform of L1, such as an entropy estimate or an MI estimate;
- **L3** an objectively defined event, such as "PE3 below its 5th percentile";
- **L4** a model interpretation, such as a forecast of forward volatility;
- **L5** a discretionary hypothesis, such as "low entropy reveals informed or manipulative trading". L5 is never presented as fact.

**Source types:**
- **[PR]** peer-reviewed;
- **[OD]** official documentation;
- **[ED]** educational or tutorial;
- **[PH]** practitioner hypothesis or unreviewed preprint.

**Access tags (what was actually seen):** "this study" means the 2026-11-28 run and its 2026-11-30 completion. On 2026-11-30 the following were re-opened and re-checked against the text here: S7, S9, S11, S13, S17, S32 (abstract); S12, S15, S26 (passage).
- **passage**: full-text passages read through the research index in this study;
- **abstract**: the abstract or metadata was read in this study;
- **bib**: only a bibliographic record or a reference in another opened paper was seen;
- **not opened**: cited because it is standard. Each such claim is verified numerically here or marked "unverified".

**Claim tags:**
- **[T-here]**: tested on the project's market data in this study, with the result reported;
- **[D+N]**: derived analytically here and checked by simulation;
- **[lit]**: taken from a source as stated;
- **[not tested here]**.

**Units.** Natural logarithms throughout, so information is in **nats**: 1 nat = 1/ln 2 ≈ 1.443 bits.
- Normalised entropies (PE, LZ) are dimensionless in [0, 1]. LZ can exceed 1 at finite n (§5).
- For a regression target with Gaussian errors, a relative squared-error reduction δ equals an information gain of −½ ln(1 − δ) nats per observation. So 1% ≈ 0.005 nats.

---

## 2. Topic A: Shannon entropy, joint entropy and conditional entropy

### A. Concept
- **Entropy:** H(X) = −Σ p(x) ln p(x). It is the expected surprise of a discrete random variable, and the minimum mean code length (in nats) needed to describe draws of X.
- **Joint entropy:** H(X,Y).
- **Conditional entropy:** H(Y|X) = H(X,Y) − H(X) = Σ_x p(x) H(Y|X=x), the remaining uncertainty about Y once X is known.
- Evidence level:
  - an entropy *estimate* from bars is **L2**;
  - calling a market "random", "efficient" or "orderly" because of it is **L4**;
  - calling it "manipulated" or "accumulating" is **L5**.

### B. Foundation
- Shannon 1948 [S1]. The axioms, the chain rule and H(Y|X) ≤ H(Y) are textbook identities [S2]. Each identity used here is checked numerically in T1.
- Finance adopted entropy for "informational efficiency" studies:
  - Calcagnile, Corsi & Marmi 2016 [S9];
  - Shternshis, Mazzarisi & Marmi 2022 [S10];
  - Shternshis & Marmi 2023 [S11]. They build a test of predictability from the entropy estimator's sampling distribution and find that predictable days are high-activity days [lit, abstract].

### C. Mechanism (why it might matter)
- If returns symbolised into a few states (up/flat/down) had entropy well below the maximum, past symbols would constrain future ones. Then H(next | past) < H(next), and some predictability would exist.
- That is the only route by which entropy can carry forecasting value: through **conditional** entropy (the entropy rate), not through the marginal entropy of the return distribution.
- Two traps follow.
  1. **Differential entropy measures scale.**
     - For a Gaussian return density, h = ½ ln(2πeσ²). Doubling σ adds ln 2 = 0.693 nats whatever the predictability [D+N, T1 §10].
     - So a "rolling entropy of returns" computed with fixed-width bins is mostly a **volatility estimator in disguise**. With quantile bins it is constant by construction.
  2. **Apparent regularity has mundane causes.** In symbolised high-frequency returns, regularity comes mostly from volatility clustering, the intraday pattern and microstructure (tick size, bid-ask bounce).
     - Calcagnile et al. (2016) [S9, abstract] attribute, for 55 NYSE ETFs at 1 and 5 minutes, on average and as shares of the total regularity (with their symbolic discretisations, not with returns as such):
       - **62%** of the regularity to volatility;
       - **18%** to the intraday pattern;
       - **20%** to microstructure (modelled as ARMA noise).
     - They also report "a strong relationship between low entropy and high relative tick size" [lit].

### D. Mathematics

| Quantity | Formula | Range and dimensions | Edge cases |
|---|---|---|---|
| Entropy | H(X) = −Σ_k p_k ln p_k | [0, ln K] nats; maximal for the uniform distribution | 0·ln 0 := 0. K is the number of *possible* states, not the observed ones |
| Normalised entropy | H/ln K | [0, 1] | undefined for K = 1 |
| Joint / conditional | H(X,Y), H(Y\|X) = H(X,Y) − H(X) | 0 ≤ H(Y\|X) ≤ H(Y) | equality on the right iff X ⊥ Y |
| Chain rule | H(X₁..X_n) = Σ H(X_i\|X₁..X_{i−1}) | | |
| Entropy rate | h = lim H(X_n\|X_{n−1},…) | ≤ H(X) | iid ⇒ h = H(X) |
| Differential entropy | h(X) = −∫ f ln f | can be negative. **Not invariant** to rescaling: h(aX) = h(X) + ln\|a\| | Gaussian: ½ ln(2πeσ²) |

**Estimating H from n counts over K bins (the crux).** All figures below are from T1 §1 [D+N].
- **Plug-in (maximum likelihood):** Ĥ = −Σ (n_k/n) ln(n_k/n). It is **biased low**: E Ĥ − H = −(K−1)/(2n) + O(n⁻²).
  - K = 6, n = 118 (one PE3 window): simulated bias −0.0215 vs theory −0.0212.
  - K = 24, n = 30: −0.450 vs the first-order −0.383. Higher-order terms matter when n is not ≫ K.
- **Miller-Madow (MM):** Ĥ_MM = Ĥ + (K_obs − 1)/(2n), with K_obs the number of non-empty bins.
  - Bias −0.0005 at K = 6, n = 118. At K = 24, n = 30 it is still −0.180, because K_obs < K.
  - The correction "reduces the bias without changing variance" [S4, passage].
- **Grassberger (2003) digamma estimator** [S5; implemented from the formula]:
  - bias +0.0040 (K = 6, n = 118) and −0.0026 (K = 24, n = 30);
  - the best of the four estimators tested when n ≈ K.
- **James-Stein shrinkage toward uniform** [S6, abstract]:
  - bias −0.0025 (K = 6, n = 118);
  - on a non-uniform p it has a *positive* bias (+0.012 at n = 118), because it shrinks toward the maximum;
  - RMSE similar to MM (0.063 vs 0.060).
- **Limits.**
  - No estimator is consistent unless n grows faster than about K/ln K [S7, abstract].
  - For MI, "universally good estimators provably do not exist" [S17, abstract].
  - Practical rule for APEX: never compare raw plug-in entropies computed on different n or different K.

### E. Data
- L1 closes, and highs, lows and volumes for derived variants.
- Symbolisation choices dominate the result:
  - sign (2 symbols);
  - tertiles (3 symbols);
  - ordinal patterns (m! symbols, §5);
  - fixed-width bins (do not use: the result is a volatility proxy).
- Ties and zero returns are a data property, not a market property. Zero-return shares in the project data range from **0.1% (BTC_4h) to 4.2% (ES_5m)** [T-here, `out/data_qc.json`].

### F. Implementation
- **Pine v6:**
  - Counts over a rolling window can live in an `array.new_int()` and be updated in O(1) per bar: add the newest symbol, remove the one leaving the window.
  - Entropy is then a loop over K ≤ 24 cells with `math.log`. Both functions are in the v6 reference index (local mirror `reference/INDEX.md`, checked this session) [OD].
  - No repaint issue on confirmed bars.
- **Offline:** `itlib.h_plugin`, `h_mm`, `h_grassberger`, `h_shrink`.

### G. Reliability
- Sampling SD at n = 118, K = 6, uniform: 0.0135 nats, i.e. 0.0075 in normalised units [D+N].
- That is the same size as the entire spread of rolling PE3 in the market data (SD 0.0056-0.0095, §5) [T-here].

### H. Failure
- Mixing n or K across windows or instruments.
- Fixed-width bins (the result is volatility).
- Unadjusted tick discreteness (§5 H).
- Reading "high entropy" as bullish, bearish or random. High entropy only says the chosen symbolisation shows no regularity at the chosen order. Spec §8.8 forbids the automatic interpretation, and this document never makes it.

### I. Validation
- Entropy enters the market tests through PE, SampEn and LZ (§5, §7).
- An entropy-rate test on sign or tertile symbols is **not tested here**: Calcagnile et al. show it mostly re-measures volatility unless returns are first standardised [S9].
- Pre-registered design, if APEX ever wants it:
  - symbols = tertiles of r_t/σ̂_{t−1} with deseasonalised σ̂;
  - statistic = MM-corrected H(s_t | s_{t−1}, s_{t−2}) over rolling 500 bars;
  - target = D1 and M1 at H = 5, 20;
  - same split and bootstrap as §7.1.

### J. APEX integration
- No standalone "entropy" feature. Rolling entropy of the binned return distribution is **EXCLUDE**: it duplicates Module 09 Volatility Engine (derived in §2 C; not tested on project data).
- The estimator rules (MM correction, fixed K, fixed n) apply to any count-based score, e.g. regime histograms in Modules 16 and 21.

### K. Sources
§10: S1, S2, S4-S7, S9-S11, S17.

---

## 3. Topic B: mutual information, information gain and conditional mutual information

### A. Concept
- **Mutual information:** I(X;Y) = H(Y) − H(Y|X) = KL(p_XY ‖ p_X p_Y) ≥ 0. It is the reduction in uncertainty about Y from knowing X, and it is zero **iff** X and Y are independent.
- **Information gain** (decision trees) is the same quantity, I(Y; split).
- **Conditional MI:** I(X;Y|Z), the information X adds about Y *beyond* Z. This is exactly the question "does a feature add anything beyond realised volatility and the efficiency ratio?".
- Evidence level: an MI estimate is **L2**. A ranking of features by MI is **L4**.

### B. Foundation
- Shannon 1948 [S1].
- Kraskov, Stögbauer & Grassberger 2004 [S12, passage]: the k-nearest-neighbour (KSG) estimators. The first is I⁽¹⁾ = ψ(k) − ⟨ψ(n_x+1) + ψ(n_y+1)⟩ + ψ(N) (their eq. 8), with the maximum norm in the joint space and *strict* "<ε/2" marginal counts.
- Ross 2014 [S13, abstract and passage]: the k-NN estimator for one discrete and one continuous variable.
- Frenzel & Pompe 2007 [S14, not opened]: the k-NN CMI form used by Runge.
- Runge 2018 [S15, passage]: a conditional-independence test built on k-NN CMI with a **local permutation** null.
  - Each x_i is mapped to one of its k_perm nearest neighbours in Z-space, the point itself included.
  - Draws are "approximately without replacement" (their Algorithm 1).
- Zan et al. 2022 [S16, passage]: "in practice, the permutations are drawn with replacement".
- scikit-learn 1.9.1 `_mutual_info.py` [S18, OD, source read locally this session]:
  - KSG with `n_neighbors=3`;
  - the Ross estimator for the discrete case;
  - 1e-10 noise added to continuous features;
  - **negative estimates clipped: `return max(0, mi)`**.

### C. Mechanism
- Correlation sees only linear (Pearson) or monotone (Spearman) dependence. MI sees any dependence.
- That matters in markets because the strongest dependence is in **scale**, not sign:
  - realised volatility predicts the *size* of the next move but not its sign;
  - so MI(RV; signed return) > 0 while corr(RV; signed return) ≈ 0.
- T1 §7: y = x² + noise has Spearman −0.012 but KSG MI 1.14 nats [D+N].
- Corollary: **MI between a feature and the signed forward return is not directional information.** Direction needs MI with sign(R), which is the binary D1 used here. §7.3 shows this on market data.

### D. Mathematics

**Identities** (all [D+N] in T1/T1b):
- I(X;Y) = H(X) + H(Y) − H(X,Y).
- Invariance: I(f(X); g(Y)) = I(X;Y) for strictly monotone f, g.
  - Checked: MI(x,y) = MI(e^{3x},y) = MI(x³,y) = 0.04089 on the same sample.
  - Consequence: a monotone transform of a feature is never a new feature.
- Data-processing inequality: I(X; g(Y)) ≤ I(X;Y). A derived score can only lose information relative to its inputs.
- Chain rule: I(X,Z; Y) = I(Z;Y) + I(X;Y|Z). The incremental information of a feature X over a baseline Z is I(X;Y|Z), not I(X;Y).
- Gaussian: I = −½ ln(1 − ρ²).
  - An IC of 0.03 is 0.00045 nats; 0.05 is 0.00125 nats; 0.10 is 0.0050 nats.
  - Inverted, the MI-implied correlation is ρ_I = √(1 − e^{−2I}). An excess MI of 0.001 nats corresponds to ρ_I = 0.045 (T1b).
- Signal-processing form: I = ½ ln(1 + SNR), with SNR = R²/(1 − R²). This is Shannon's Gaussian-channel formula, so forecasting R² and MI are the same thing for linear-Gaussian signals.

**Estimators and their biases** [D+N, T1 §6-9, T1c]:

| Estimator | Bias at independence | Notes |
|---|---|---|
| Binned plug-in, K×K equal-frequency bins | **+(K−1)²/(2n)**, positive. Theory 0.0405 vs simulated 0.0412 (K = 10, n = 1000); K = 30, n = 1000: theory 0.42, simulated 0.49 | For fixed-edge bins it follows from the three Miller biases: −(K−1)/2n − (K−1)/2n + (K²−1)/2n. With equal-frequency bins the marginal counts are fixed, so the marginal entropies carry no bias; the same (K−1)²/(2n) then follows from the G-test, 2n·Î → χ²((K−1)²) (R10 check: 0.0416 vs 0.0405 at K = 10, n = 1000). **With 30 bins and 1,000 bars, pure noise looks like 0.49 nats of "information"** |
| Binned + Miller-Madow | ≈ 0: +0.0012 (K = 10, n = 1000) | biased *down* at strong dependence (ρ = 0.9: 0.733 vs 0.830) |
| KSG I(1), k = 5, rank-transformed with jitter | +0.0005 (n = 300), +0.0018 (n = 1000), −0.0009 (n = 5000); SD 0.032 / 0.017 / 0.007 | small positive bias at strong dependence (ρ = 0.9, n = 300: +0.014) |
| KSG on the **exact rank lattice** (no jitter) | **+0.0185 (n = 300), +0.0094 (n = 1000), +0.0073 (n = 5000)** | **A pitfall found here.** On ranks (i+0.5)/n, k-NN distances tie exactly, which distorts the strict "<ε" counts. Fix: add jitter of about 10⁻⁹ after ranking |
| Ross (binary Y, continuous X), k = 5, n = 3000 | **+0.0004** on copula ranks (SD 0.0067); +0.0010 on raw values. Unbalanced labels (p = 0.3, n = 1500): +0.0008 | tracks the truth: 0.0188 vs 0.0196 (δ = 0.2) and 0.1111 vs 0.1114 (δ = 0.5). See the bug note below |
| KSG-CMI (Frenzel-Pompe form), k = 5, n = 3000 | +0.0001 (true 0) | 0.0195 vs true 0.0196; 0.0423 vs 0.0431. A conditioning variable Z strongly related to both X and Y (a = 0.5) does not inflate the estimate |

**Implementation bug found and fixed (documented so nobody repeats it).**
- The first version counted 1-D neighbours by comparing x_j with x_i ± ε. Floating-point rounding of x_i + ε can **re-include the neighbour that defines ε**.
- For the Ross estimator this produced a constant bias of **−0.11 nats** (T1 §8, first run, kept in `out/t1_estimator_checks.txt`).
- Fix: shrink the radius by 8 ulps before the comparison (`itlib._count_1d_strict`). T1c re-ran the check after the fix (table row above). All market MI in §7 was computed after the fix.

**Clipping.** scikit-learn returns max(0, MI). Clipping at zero biases a null distribution upward and makes "excess MI over the null" meaningless. Here estimates are never clipped.

**Significance under serial dependence.**
- An iid permutation null destroys the autocorrelation of both series. With persistent features (rolling windows) and overlapping outcomes it is far too narrow.
- Used here instead:
  1. thin to every H-th bar (non-overlapping outcomes);
  2. a **circular-shift null**: shift the outcome by a random lag of at least 10% of n. This keeps both autocorrelations and breaks the alignment;
  3. for CMI, a **local permutation**: replace x_i by the x of a random one of its 5 nearest neighbours in Z-space. This breaks the X-Y dependence while keeping the X-Z dependence.
- **Measured size of these nulls** (T1c, T1e):
  - Real persistence after thinning (T1e part 1):
    - lag-1 ACF of the entropy features 0.53-0.95 (median 0.82-0.83);
    - lrv120 0.89-0.99;
    - outcome |R_H| −0.00 to +0.38 (median 0.18);
    - D1 about 0.
  - Shift null, KSG k = 5 on copula ranks, independent AR(1) pairs, 200 reps × 100 shifts (T1e part 2, `out/t1e_shift_null_size.txt`):

    | φ_x | φ_y | n | rejection at nominal 5% [95% CI] | at nominal 1% |
    |---|---|---|---|---|
    | 0.80 | 0.0 | 1500 | 0.050 [0.020, 0.080] | 0.000 |
    | 0.80 | 0.3 | 1500 | 0.030 [0.006, 0.054] | 0.000 |
    | 0.95 | 0.3 | 1500 | 0.070 [0.035, 0.105] | 0.010 |
    | 0.95 | 0.6 | 1500 | 0.070 [0.035, 0.105] | 0.015 |
    | 0.90 | 0.9 | 1500 | 0.055 [0.023, 0.087] | 0.005 |
    | 0.80 | 0.3 | 400 | 0.030 [0.006, 0.054] | 0.005 |
    | 0.95 | 0.6 | 400 | 0.035 [0.010, 0.060] | 0.005 |

  - Both series at φ = 0.9, a smaller earlier run (60 reps × 100 shifts, T1c a): the shift null rejected 0.12 at nominal 5% and 0.03 at 1% for n = 1500, and 0.02 / 0.02 for n = 4000. The 200-rep run above (0.055) supersedes the n = 1500 figure; with 60 reps the binomial SE is about 0.03.
  - **The iid permutation null rejects 0.23 (n = 1500) and 0.18 (n = 4000) at nominal 5% in the same φ = 0.9 setting.** That is the size distortion the shift null removes.
  - Local-permutation CMI null (the with-replacement variant used in T3) under X ⊥ Y | Z, with X and Y both strongly driven by Z (T1c b, 40 reps × 100 permutations):
    - mean CMI estimate +0.00017 (n = 1000) and −0.00119 (n = 2000) against a true 0;
    - rejections at nominal 5%: 2/40 and 0/40; at 1%: 1/40 and 0/40. Size is at or below nominal.
    - **Power is low.** With a true partial dependence (y += 0.15·x, partial ρ = 0.148, true CMI 0.0111 nats), it rejected 6/20 (n = 1000) and 8/20 (n = 2000) at 5%. A CMI of 0.011 nats is a *partial* correlation of about 0.15 given the baseline. That is above every increment measured here for |R_H| or the big-move binary (M1 changes of at most about 0.3%, about 0.002 nats; §7.1, §7.4) and similar only to the largest increments on forward RV (about 0.012-0.014 nats). Unconditional correlations are larger: lpark20 reaches Spearman +0.31 with |R_H| (T4e). So a non-significant CMI on the thinned market sets (113 to 4,183 points) does **not** establish absence of incremental information. The unthinned log-loss tests (§7.1, 2,250-83,000 test rows) are the powerful test; the CMI is a model-free cross-check.
  - Reading: p-values are approximately calibrated at the persistence actually present. Nothing below rests on one nominal p-value; the decision rules count datasets and families.

### E. Data
- Any L1/L2 pair.
- n matters more than anything. Under independence, KSG SD ≈ 0.017 at n = 1000 and 0.007 at n = 5000. Effects below about twice those values are undetectable.
- In this project the thinned OOS sets are:
  - **113** points for each CME 1h dataset at H = 20 (453 at H = 5);
  - 323 / 1,294 for the CME 5m sets;
  - up to **4,183 / 16,732** for NQ_L5m (T1e part 1).

### F. Implementation
- **Pine v6:**
  - Rolling MI between two series needs either a k-NN search over a window (O(W²) per bar) or a binned 2-D histogram (O(1) update, but biased: see the table).
  - Neither belongs in the indicator. MI is a **research-time tool** for feature selection, the redundancy audit and the ranking in §7.3.
  - An on-chart "MI meter" would be noise.
- **Offline:** `itlib.mi_ksg`, `mi_ross`, `cmi_ksg`, `shift_null`, and `local_perm_null_fast` in `t3_mi.py`. Always copula-transform first, with jitter.

### G. Reliability
- MI estimates are reliable only relative to a null computed in exactly the same way (same n, same k, same thinning).
- IS-vs-OOS rank stability of feature MI is reported in §7.3.

### H. Failure
- Binned MI with many bins on short samples: the bias exceeds any real effect.
- Clipping at 0.
- Exact rank lattices (ties in k-NN distances).
- iid permutation nulls on autocorrelated data.
- MI with the signed return mistaken for direction.
- MI ranking mistaken for incremental value: two volatility features share their MI and do not add.
- Selecting features by MI on the full sample, then testing on the same sample: the selection leaks.
- **Using KSG MI as the only screen.** For monotone dependence it needs about ten times more data than a rank test for the same power (T1f). On the project's thinned samples it missed 58-71% of the dependences with |R_H| that a rank test found on the same rows (T4d).
- **Scoring a scale feature against |R_H|.** The unpredictable factor |Σr|/RV_H caps the attainable MI at 0.26-0.46 nats even for an oracle (T4e).

### I. Validation
- Q1-MI and Q2 in §7: pre-registered, OOS, thinned, with circular-shift and local-permutation nulls.

### J. APEX integration
- **INCLUDE-CORE as a research tool:**
  - Module 15 Feature Registry, which the spec requires to record "Correlation with other features" and "Validation status";
  - Module 21 Calibration Engine.
- MI and CMI **complement** rank correlation; they do not replace it.
  - They are needed where dependence is non-monotone, above all volatility-type dependence on a signed outcome, which correlation cannot see.
  - For monotone relations a rank test is about ten times more data-efficient (T1f, T4d, §7.3).
- **EXCLUDE as an on-chart indicator.**

### K. Sources
§10: S1, S12-S18.

---

## 4. Topic C: cross-entropy, KL divergence, log-loss, surprise, and the Kelly link

### A. Concept
- **Cross-entropy:** H(p,q) = −Σ p ln q, the expected code length when the truth is p but q is used.
- **KL divergence:** KL(p‖q) = H(p,q) − H(p) ≥ 0.
- **Log-loss** of a probabilistic forecast q for an outcome y is −ln q(y). Its expectation is the cross-entropy.
- **Surprise (surprisal)** of an observation is −ln p(x) under a model. Expected surprise is entropy.
- Evidence level: a model's log-loss is an **L2** measurement of an **L4** object (the forecast).

### B. Foundation
- Kullback & Leibler 1951 [S21, not opened].
- Proper scoring rules: Gneiting & Raftery 2007 [S20, not opened here; cited by `11_statistical_mathematics.md`].
- Kelly 1956 [S19, bib].
  - Only the bibliographic record was seen.
  - Its headline result (the growth rate of capital equals the rate of information transmission) is re-derived and checked numerically below [D+N].

### C. Mechanism
- **Log-loss is strictly proper and local.** For more than two outcomes it is the only strictly proper local score (a classical result usually credited to Bernardo 1979; not opened here, so unverified in this document). For a binary outcome every score is trivially local, so the uniqueness claim has no force there. It rewards honest probabilities and punishes over-confidence without bound.
- E[log-loss of q] = H(Y|X) + E_X KL(p(·|X) ‖ q(·|X)). So a model's OOS log-loss gain over the base rate estimates the information it captures, minus the price of misspecification.
  - T1 §10: with a logistic truth, I(X;Y) = 0.01091 nats and the realised gain of the true model = 0.01095 nats/obs [D+N].
  - **That is why the incremental tests in §7 use log-loss differences.** They are **not** a lower bound on the conditional MI (corrected by R10). The OOS gain of an augmented model over a base model estimates I(X;Y|Z) + (KL_base − KL_aug). When the base model is misspecified, a feature with no information beyond Z can still improve it: adding X = Z² to a linear-logistic base in Z gains +0.039 nats/obs OOS while I(X;Y|Z) = 0 (`r10/r10_math_checks.py` §7). Only the gain over a constant forecast at the true base rate bounds an information quantity from below, and that quantity is I(X;Y), not the conditional MI.
  - So part of an increment can be repair of the baseline's functional form. T6 (§7.4), where a robust scale absorbs SampEn's gain over the RMS-based baseline, is consistent with that reading.
- **Kelly link.** For even-money bets on a fair-coin outcome (P(up) = ½) with a binary signal of symmetric accuracy p (the same in both states), the optimal log-growth per bet is
  - G* = p ln 2p + (1−p) ln 2(1−p) = ln 2 − H_b(p) = I(signal; outcome).

| Accuracy | MI = Kelly growth (nats/bet) | Per 1,000 bets |
|---|---|---|
| 0.51 | 0.00020 | 0.20 |
| 0.52 | 0.00080 | 0.80 |
| 0.55 | 0.00501 | 5.0 |
| 0.60 | 0.02014 | 20.1 |

- So **information is an upper bound on frictionless log-growth.**
  - 0.0005 nats of directional information corresponds to an accuracy of about 51.6%. That cannot finance a one-tick round trip on most intraday horizons.
  - This is the information-theoretic form of spec §10.2 (statistical significance ≠ economic value). Costs are not modelled here; this is a ceiling, not an estimate [D+N].
- **Surprise of a bar.**
  - Under a Gaussian with scale σ̂_{t−1}: −ln p(r_t) = ½ z_t² + ln(σ̂_{t−1}√(2π)).
  - The first term is a monotone function of |z|, the standardised displacement. The second is lagged log volatility.
  - So **a "surprise" feature is |r|/σ plus lagged volatility, re-labelled**. Under Student-t it is a log(1 + z²/ν) transform, still monotone in |z|.
  - §7.3 shows the consequence on market data.

### D. Mathematics
- H(p,q) = H(p) + KL(p‖q).
- Binary log-loss ℓ = −[y ln q + (1−y) ln(1−q)].
- Information gain of a model over the base rate: ΔLL = LL_const − LL_model, an estimate of I(X;Y) − E KL.
- Incremental: ΔLL(aug vs base), an estimate of I(X;Y|Z) minus the differential misspecification (KL_aug − KL_base). That difference is negative when the augmented model repairs the base model's misspecification, so ΔLL can exceed I(X;Y|Z) (§4 C).
- Surprisal is additive over independent events.
- Units: nats per observation. Relative ΔLL% = 100·Δ/LL_base is dimensionless.
- For the median-split target M1, LL_const ≈ ln 2 = 0.693 nats. The B1 baseline's 5.9-6.6% gain (§7.1) is therefore 0.041-0.045 nats per bar.

### E. Data
- Forecast probabilities and realised binary outcomes.
- For continuous outcomes, use the Gaussian log-likelihood or squared error. Squared error is used here for forward realised volatility; QLIKE is the volatility-robust alternative (K1).

### F. Implementation
- **Pine v6:** a running mean of −ln q(y) over resolved forecasts is O(1) per bar. It is the recommended **reliability readout for Module 21**, alongside the Brier score.
- **Offline:** `t2_incremental.py`.

### G. Reliability
- Log-loss differences are noisy and autocorrelated. Use a block bootstrap with block ≥ max(2H, one session). Here B = max(2H, bars per session).

### H. Failure
- Log-loss is unbounded. A single q ≈ 0 on a realised event dominates the mean, so probabilities must be clipped (here [10⁻¹², 1 − 10⁻¹²]) and floored in production (e.g. [0.02, 0.98]).
- Comparing log-losses across different target base rates is meaningless. Compare each model with its own base rate.

### I. Validation
- §7.1 uses exactly this design.

### J. APEX integration
- **Log-loss / cross-entropy as the primary skill score:** INCLUDE-CORE in Module 21 Calibration Engine and Module 26 Debug and Diagnostics.
- **Kelly-information ceiling:** INCLUDE-OPTIONAL in Module 22 Risk Assessment Engine, as a sanity check that a claimed edge is not larger than its information allows.
- **A "surprise" or "shock" feature:** EXCLUDE as a separate feature. It is the Module 09 standardised displacement |r|/σ plus lagged volatility, and counting it again would violate spec XXVII-15.

### K. Sources
§10: S19-S21.

---

## 5. Topic D: complexity measures (permutation entropy, sample entropy, Lempel-Ziv)

### A. Concept
- **Permutation entropy (PE)** [S22]: the normalised Shannon entropy of the distribution of **ordinal patterns** (rank orders) of m consecutive values.
  - Definition as given in S25 and S26 [passage]: H = −Σ p(π) ln p(π) / ln(m!).
- **Sample entropy (SampEn)** [S23]: −ln of the conditional probability that two segments matching for m points (within tolerance r, Chebyshev distance) also match at point m+1, self-matches excluded.
  - Implemented from the definition. The fast code equals a brute-force implementation exactly (T1d).
- **Lempel-Ziv complexity (LZ76)** [S24]: the number of new phrases in a left-to-right parsing of a symbol string, normalised as c·log₂n/n. It is a finite-sample surrogate of the entropy rate.
  - Typical random finite strings fall short of the maximal complexity [S31, abstract].
- Evidence level: **L2**. "Market in an orderly or chaotic state" is **L4**. "Informed traders active" is **L5**.

### B. Foundation
- Physics and physiology, adopted for market-efficiency studies:
  - Zunino et al. 2010 [S27, bib]: complexity-entropy causality plane for stock-market inefficiency;
  - Sigaki, Perc & Ribeiro 2019 [S25, passage]: rolling PE and statistical complexity with embedding d = 4 over 500-day windows of daily crypto log returns. A day is "efficient" when both measures lie inside a 95% shuffled-surrogate band;
  - Garland, James & Bradley 2014 [S30, abstract]: weighted PE as a model-free predictability heuristic across 120 series;
  - Singha 2025 [S32, PH, abstract]: order-flow entropy (a 15-state Markov matrix at second resolution) predicted the **size** but not the **direction** of 5-minute SPY moves. Entropy below its 5th percentile gave 2.89× larger absolute returns, with 45.0% directional accuracy. The author flags the limit: one instrument, 36 days.
- Entropy as a volatility or risk predictor:
  - Pele & Mazurencu-Marinescu-Pele 2019 [S33, abstract]: entropy of intraday Bitcoin returns explains daily VaR quantiles;
  - Datta 2023 [S35, PH, abstract]: SampEn predicts traditional volatility measures for oil;
  - Olbryś & Majewska 2022 [S34, abstract]: SampEn of index returns falls in turbulent periods. They read this as rising regularity and predictability. §5 C shows a mechanical reason SampEn falls when volatility is uneven inside the window, so that reading is not supported by the evidence here.
- The common thread: entropy features work in finance as **scale and shape** variables, consistent with every result in §7.

### C. Mechanism, derived here
**PE3 of returns is a direction-blind, quadratically attenuated measure of short-lag linear autocorrelation.** [D+N, T1b]
- For a Gaussian stationary series with lag correlations ρ₁, ρ₂, the increments D₁ = r₂ − r₁ and D₂ = r₃ − r₂ have correlation c = (2ρ₁ − 1 − ρ₂)/(2(1 − ρ₁)).
- By Sheppard's orthant formula, P(r₁<r₂<r₃) = ¼ + arcsin(c)/(2π), and P(monotone) = 2 × that.
- The four non-monotone patterns are equiprobable, by time reversal and sign flip. Checked: 0.1450/0.1450/0.1453/0.1453 at φ = 0.3.
- **AR(1):** c = −(1−φ)/2, so
  - **P_mono(φ) = ½ − arcsin((1−φ)/2)/π**, with slope 1/(π√3) = 0.184 at φ = 0;
  - **1 − PE3 ≈ (2.25/ln 6)(P_mono − ⅓)² ≈ 0.0424 φ²**.
- Simulation matches (n = 600k):
  - φ = +0.1: P_mono 0.3517 (theory 0.3514); 1 − PE3 = 0.00042 (theory 0.00041);
  - φ = −0.1: P_mono 0.3145 (theory 0.3146); 1 − PE3 = 0.00046 (theory 0.00044).
- Consequences:
  1. PE3 falls for momentum (φ > 0) **and** for bid-ask bounce (φ < 0), and cannot tell them apart. Any directional use needs the **sign** information that PE discards.
  2. The share of monotone patterns ("ordinal persistence", `ordpers` = P_mono − ⅓) keeps the sign. For Gaussian AR(1) it is a rank-based estimate of ρ₁ (≈ 0.184 φ).
  3. Volatility clustering alone barely moves PE3: GARCH(1,1) with a = 0.10, b = 0.88 gives mean PE3 0.99176 vs iid 0.99179. Ordinal patterns are scale-free, so unlike the 3-symbol entropies of Calcagnile et al., PE3 is **not** a volatility proxy.

**Sample entropy mechanism.**
- For iid data SampEn = −ln P(|X − Y| ≤ r). With r = 0.2 SD and Gaussian data that is **2.1851**.
- r is set by the window SD. So a window whose variance comes from a few large returns has a narrow core of small returns, and those core points match each other far more often.
  - Within-window heteroskedasticity or fat tails **lower** SampEn: GARCH returns give 2.174 vs 2.277 for iid at W = 120 [D+N].
- SampEn therefore mixes temporal regularity with the **shape** of the window's distribution. In the market data it correlates −0.25 to −0.60 with the window's excess kurtosis [T-here, T5b].
- §7.4 shows the shape part is what carries the forecasting information.

**LZ mechanism.**
- A median-binarised return string has normalised LZ ≈ 1.17 for iid data at n = 120 (a finite-size overshoot of the asymptotic normalisation), and 0.17 for a period-2 string [D+N].
- It responds to any sequential regularity of above/below-median returns.

### D. Mathematics and estimator properties (all [D+N] unless noted)

| Measure | Definition used | iid value | Sampling SD (one window) | Bias notes |
|---|---|---|---|---|
| PE3, W = 120 | −Σ p_π ln p_π / ln 6 over the 118 patterns in the window; ties ordered by occurrence | 0.99179 | **0.00682** | Overlapping patterns are not independent. The multinomial-MM formula predicts a mean of 0.98818, but the true mean is 0.99179: overlap pushes counts toward uniform. SD is 0.92× the independent-pattern SD |
| PE4, W = 240 | m = 4, 24 patterns | 0.98633 | 0.00519 | SD is 1.12× the independent-pattern SD |
| SampEn, m = 2, r = 0.2 SD, W = 120 | ln(B/A), N − m templates, Chebyshev distance | analytic 2.1851; simulated mean 2.2774 | **0.359** | Bias +0.09 at W = 120, +0.005 at W = 1000 (SD 0.050). Undefined if A = 0: 0 of the windows here. W = 120 sits between the guidance of at least 10^m = 100 and preferably 30^m = 900 points [lit, S37, passage] |
| LZ76, W = 120 | median-binarised; c·log₂W/W | 1.1736 | 0.063 | the normalisation is asymptotic [S31] |

**Detectability limit (the key number).**
- At W = 120, the PE3 deficit from AR(1) persistence is 0.0424φ², against an iid SD of 0.0068.
  - φ = 0.05 gives 0.016 SD; φ = 0.10 gives 0.062 SD.
  - A 2-SD deficit needs **φ ≈ 0.62** with the exact formula (P_mono = ½ − arcsin((1−φ)/2)/π); the quadratic approximation gives 0.57 (R10, `out/r10_math_checks.txt` §1). The approximation overstates the deficit at large φ, so the conclusion gets stronger, not weaker.
- Ordinal persistence is linear in φ: φ = 0.10 shifts it by 0.42 SD.
- K1 measures lag-1 return ACF within ±0.042 on all 12 intraday series. At φ = 0.042 the PE3 deficit is about 0.011 SD. **Rolling PE3 cannot see realistic autocorrelation inside one window** [D+N, with K1's measurement].

**Ties.**
- With the occurrence-order convention, a tie (r_i = r_j) is ranked as increasing. Discreteness therefore inflates the monotone pattern and depresses PE.
- Simulated with returns rounded to tick/σ:
  - tick/σ = 0.5: 14% zero steps, PE3 0.975, P_mono 0.349;
  - tick/σ = 1: 27%, 0.929, 0.391;
  - tick/σ = 2: 52%, 0.765, 0.551.
- The problem is named in the title of Zunino, Olivares, Scholkmann & Rosso 2017, "Equalities in the input signal can lead to false conclusions" [S28, bib]. Traversaro et al. [S29, abstract] review the tie-handling methods and propose Bayesian imputation.
- In the project data, consecutive-return ties are under 0.3% of steps, so the effect is small *here* [T-here]. It would dominate on 1-minute data of large-tick contracts.

### E. Data
- Close-to-close log returns, causal window W.
- The real-data PE3 distribution is **close to the iid simulation** [T-here, `out/data_qc.json`]:
  - means 0.9891-0.9919 and SDs 0.0056-0.0095 across the 11 datasets;
  - iid simulation: 0.99179 ± 0.0068.
  - Only these moments were compared; no formal distribution test was run. The SDs range from 0.83× (YM_1h) to 1.39× (RTY_1h) the iid SD, and the short 1h CME samples make them noisy.

### F. Implementation
- **Pine v6:**
  - **PE3: feasible and cheap.** Compute each bar's pattern code from three returns and keep a 6-cell `array.new_int` of counts. Add the new code, subtract the code leaving the window (via the history operator on a series variable), then evaluate 6 log terms. O(1) per bar; no repaint on confirmed bars.
  - **SampEn: O(W²) per bar** (about 7,000 pair comparisons at W = 120). The loop limit is 500 ms per bar, and total script time is limited too (local mirror `writing_scripts/limitations.md` [OD], checked this session). Feasible on a few thousand bars, but unmeasured.
  - **LZ76: O(W²)** worst case per bar, with a `while` loop. Same caveat.
- **Offline:** `itlib.rolling_pe`, `rolling_sampen`, `rolling_lz` (numba). Against brute-force implementations written separately from the definitions (T1d), on data with 15% ties:
  - max differences 2.2e-16 (PE3), 3.3e-16 (PE4), 0 (SampEn), 2.2e-16 (LZ);
  - the textbook LZ string 0001101001000101 has c = 6 under both.

### G. Reliability
- PE3, PE4 and LZ: the window-to-window variation in market data is about the size of pure sampling noise. A rolling PE line on a chart is mostly a random walk around 0.991.
- SampEn: a coefficient of variation of about 16% per window. Its thinned lag-1 ACF is 0.53-0.79 at H = 20 (T1e).

### H. Failure
- Interpreting the level as "efficiency": the shuffle band answers a different question from forecasting value.
- Ties on coarse ticks.
- Window too short relative to m!. Rule of thumb m! ≪ W; a less common rule is 5·m! ≤ W [lit, S26, passage].
- Comparing PE across different W (the bias depends on W).
- Reading low PE as trend: it is equally consistent with mean reversion.
- Reading low SampEn as predictability: in returns it mostly means a spiky window.

### I. Validation
- §7.1-7.4: pre-registered Q1 and MI tests, post-hoc mechanism, confirmatory holdout.

### J. APEX integration
- PE3, PE4, LZ and ordinal persistence: **EXCLUDE**.
- SampEn: **EXCLUDE** from the indicator. Its M2 increment is subsumed by a cheaper robust-scale feature, which is better at H = 5; at H = 20 the holdout does not separate the two (§7.4, §8).
- Ordinal persistence stays available as an offline diagnostic of lag-1 sign structure (RESEARCH-ONLY).

### K. Sources
§10: S9, S22-S37.

---

## 6. Topic E: signal-to-noise ratio

### A. Concept
- Signal-to-noise ratio (SNR) is the ratio of the predictable component's variance to the unpredictable component's.
- Three market versions:
  1. **Per-bar drift SNR** s = μ/σ (a Sharpe ratio per bar);
  2. **Path SNR**, the Kaufman efficiency ratio ER = |net move| / path length;
  3. **Forecast SNR** = R²/(1 − R²), linked to information by I = ½ ln(1 + SNR).
- Evidence level: **L2**. "Trend quality" is **L4**.

### B. Foundation
- Shannon's Gaussian-channel capacity [S1, not opened; the identity is checked in T1b].
- Kaufman's efficiency ratio [S38, ED; via `quant_regime.final.md`].

### C. Mechanism
- A drift is detectable only when s·√n is large compared with the noise of the estimator.
- For a driftless Gaussian walk, E[ER_n] ≈ 1/√n [D+N]:
  - simulated 0.2250 for n = 20 (approximation 0.2236) and 0.0909 for n = 120;
  - P(ER20 ≥ 0.4) = 0.158.
  - This matches the study's random-walk noise floor (Gaussian walk, 200k bars: mean ER20 0.225, 15.7% ≥ 0.40; 15.1% with volatility clustering). On real 5m/15m/1H/D data, P(ER20 ≥ 0.40) is 0.170/0.198/0.215/0.187, against 0.183/0.188/0.219/0.137 for the study's sign-flip null (`quant_regime.final.md` §2.2, re-read 2026-11-30) [lit, internal].
- With drift, ER ≈ √(π/2)·|s√n + Z|/√n [D+N].
  - So ER is a noisy estimate of √(π/2)|s|, with noise SD of order √(π/2)/√n ≈ 0.28 at n = 20.
  - Per-bar SNRs of real markets are around 0.01-0.03 (unverified as a general figure; consistent with the K1 near-zero return ACF). ER20's signal component is then about 0.01-0.04 against noise of 0.28.

### D. Mathematics
- s = μ/σ.
- ER_n = |Σr|/Σ|r|.
- R² = SNR/(1 + SNR).
- I = ½ ln(1 + SNR) = −½ ln(1 − R²).
- Conversion (T1b): IC 0.02 → MI 0.00020 nats; IC 0.05 → 0.00125; IC 0.10 → 0.0050.

### E. Data
- Closes, or highs and lows for range-based versions.

### F. Implementation
- **Pine v6:** `math.abs(ta.change(close, n)) / math.sum(math.abs(ta.change(close)), n)`. O(1). `math.sum` and `ta.change` are in the v6 reference index [OD].
- **Offline:** `itlib.features` (`er20`, `ser20`, `er120`).

### G. Reliability
- ER20 has no persistence from one window to the next: corr ER20(t), ER20(t+20) between −0.044 and +0.025 (`quant_regime.final.md`) [lit, internal].
- Thinned at H = 20 here, its lag-1 ACF is −0.10 to +0.09 (T1e) [T-here].

### H. Failure
- Treating ER ≥ 0.4 as "trend": it fires on about 16% of random-walk bars.
- Confusing a high in-sample R² with SNR.
- Forgetting that information = ½ ln(1 + SNR) is tiny at market SNRs.

### I. Validation
- In this study ER is a **baseline** (B1), not a candidate. Its MI ranking is in §7.3. Its incremental value was tested by E9 and the study, not repeated here.

### J. APEX integration
- ER: INCLUDE-OPTIONAL as a Module 08 Trend Engine descriptor.
  - It is a volatility-normalised displacement, not a regime switch (`quant_regime.final.md`).
  - It must not count as an independent vote alongside momentum (spec XXVII-15).
- The I = ½ ln(1 + SNR) conversion: INCLUDE-CORE in Module 21/26 documentation, to translate any reported IC or R² into nats and Kelly ceilings.

### K. Sources
§10: S1, S38.

---

## 7. Results on the project data

### 7.0 Design recap (from `PREREG.md`, frozen before any outcome was computed)
- **Data:** 11 datasets in 4 families.
  - F1 BTC 1h/4h, 2016-2025;
  - F2 NQ 5m/15m/1h, 2022-12 → 2025-12;
  - F3 ES/YM/RTY 5m, 2026-01 → 2026-04;
  - F4 ES/YM/RTY 1h, 2025-03 → 2026-04.
  - GC (interleaved contracts) and CL (holes) were excluded; so were the NQ 2026 CME files, as a duplicate instrument. That last file later became the T7 holdout.
- **Features:** at the close of bar t, from bars ≤ t only. W = 120. The no-lookahead property was verified (T1d).
  - Perturbing all bars after t changes no feature at t, except through one full-sample constant: the log floor (10⁻³ × median |r|). Its effect is of order 10⁻⁴ of a feature's SD (R10 re-run: at most 1.8×10⁻⁴ SD, in lrv5 and vratio; exactly 0 with the floor frozen; §9.1).
- **Targets**, H = 20 (primary) and 5:
  - **M1:** |R_H| above its training median (binary, the primary magnitude target);
  - **M2:** forward log realised volatility (continuous);
  - **D1:** sign of R_H.
- **Split:** chronological 60/40 with an H-bar embargo.
- **Models:** logistic regression (effectively unpenalised) and OLS for M2; plus a fixed-hyperparameter gradient-boosting check.
- **Statistic:** the per-row OOS loss difference, with a circular block bootstrap (block = max(2H, bars per session), 2,000 reps).
- **Baselines:**
  - **B1:** log RV at 5, 20 and 120 bars, plus ER20 and ER120. For direction: signed ER20/120, mom20 and lrv20.
  - **B2:** B1 plus time-of-day seasonality, Parkinson volatility and relative volume.

### 7.1 Q1: do PE3, SampEn and LZ add OOS information beyond RV and ER? [T-here]

**Baseline skill first.** B1 vs a constant forecast, % OOS loss reduction, median over 11 datasets [min, max]:

| Target | H = 5 | H = 20 |
|---|---|---|
| M1 big move (log-loss) | **+6.55%** [+3.38, +11.25] | **+5.86%** [−1.18, +9.56] |
| M2 forward log RV (squared error) | **+37.1%** [+17.3, +54.8] | **+40.0%** [+26.0, +56.7] |
| D1 direction (log-loss) | −0.04% [−0.42, +0.25] | −0.29% [−1.69, +0.65] |

- Volatility is forecastable. Direction is not: the direction baseline is *worse* than the base rate OOS.
- Every result below is an increment on top of these baselines.

**Pre-registered verdicts.**
- Pass criteria (a)-(d):
  - (a) a significant improvement (CI upper < 0, BH-confirmed) in ≥ 3 of 4 families;
  - (b) ≤ 1 significant deterioration;
  - (c) median relative change ≤ −0.25%;
  - (d) Benjamini-Hochberg q = 0.10 over all 528 tests.
- BH over all 528 tests: 45 passes, 32 improvements and 13 deteriorations (`out/summary.txt`).
- "rel" = 100·(mean loss difference)/(baseline loss); negative is better. "fam" = families with a BH-significant improvement (raw count in brackets). "worse" = datasets significantly worse.

| Comparison | M1 H=20 | M1 H=5 | M2 H=20 | M2 H=5 | D1 H=20 | D1 H=5 |
|---|---|---|---|---|---|---|
| **Primary: B1 + {PE3, SampEn, LZ}** (D1 also gets the entropy × sER20 interactions) | +0.025%, fam 0 (1), worse 0: fail | −0.066%, 0 (2), 2: fail | −1.577%, 1 (2), 0: fail | **−0.619%, 3 (3), 0: PASS** | +0.517%, 0 (0), 2: fail | +0.203%, 0 (1), 1: fail |
| B1 + PE3 | +0.007%, 0, 0: fail | +0.020%, 0, 1: fail | +0.112%, 0, 1: fail | +0.003%, 0, 1: fail | +0.047%, 0, 0: fail | +0.040%, 0, 0: fail |
| B1 + PE4 | +0.027%: fail | +0.000%: fail | −0.007%: fail | +0.006%: fail | +0.044%: fail | +0.035%: fail |
| B1 + LZ | +0.070%: fail | +0.002%, worse 2: fail | −0.000%: fail | −0.004%: fail | +0.187%, worse 3: fail | +0.017%, worse 2: fail |
| B1 + ordinal persistence | +0.049%: fail | +0.004%: fail | +0.009%, worse 2: fail | +0.005%: fail | +0.135%, worse 2: fail | +0.023%, worse 2: fail |
| **B1 + SampEn** | −0.100%, 0 (2), 0: fail | −0.159%, 1 (3), 1: fail | **−2.433%, 3 (3), 0: PASS** | **−0.937%, 3 (3), 0: PASS** | +0.169%: fail | +0.000%: fail |
| B2 vs B2 + block | +0.082%, 1 (1), 1: fail | −0.071%, 1 (1), 2: fail | −2.070%, 1 (2), 0: fail | −0.996%, 2 (**3**), 0: see note | +0.616%, worse 2: fail | +0.170%: fail |
| GBM B1 vs GBM B1 + block | +0.774%, worse 2: fail | +0.024%: fail | +0.113%: fail | −0.233%: fail | +0.733%, worse 2: fail | +0.427%, worse 3: fail |

- **Note on "useful for APEX".** The pre-registration requires criteria (a)-(c) to hold against B2 as well, and (a)-(c) use the raw CI count.
  - For M2 at H = 5 they hold: 3 families raw, 0 worse, median −0.996%.
  - `t4_summary.py` additionally applied BH to the B2 count (2 families), which is stricter than the text. Both readings are reported.
  - So, literally: **the entropy block is "useful for APEX" for forward realised volatility at H = 5, and for nothing else.**
- **Primary per-dataset detail, M2 H = 5** (rel %, BH flag): ES_1h −2.52; YM_1h −2.07 BH; NQ_L1h −1.32; NQ_L15m −1.24 BH; YM_5m −1.01 BH; RTY_5m −0.62 BH; NQ_L5m −0.45 BH; RTY_1h −0.44; ES_5m −0.39; BTC_1h −0.11; BTC_4h +0.44.
  - The fitted coefficient of SampEn is positive in all 22 M2 fits and all 22 M1 fits of the primary block (`coefs` column of `out/t2_tests.csv`): higher SampEn at a given RV means *higher* future volatility. PE3 and LZ coefficients are near zero with mixed signs.
- **Direction.**
  - Not one entropy comparison improves D1 in ≥ 2 families.
  - Adding the block *hurts* D1 on BTC_4h (both H) and RTY_1h (H = 20), with CIs excluding 0, which is consistent with the interaction terms overfitting.
  - **Entropy carries no directional information here.**

**Q1 conclusion (pre-registered):**
- **No** for the primary magnitude target (M1) and for direction (D1), at both horizons, against both baselines, with linear and boosted models.
- **Yes, small,** for forward realised volatility (M2), carried entirely by SampEn: the block passes at H = 5; SampEn alone passes at H = 5 and 20. Magnitude: −0.6% to −2.4% squared error, i.e. 0.003-0.012 nats per bar.
- The expectation written into the pre-registration ("no robust increment for either magnitude or direction") was therefore wrong for M2. §7.4 explains why.

### 7.2 Q1-MI: model-free MI of the entropy features with the forward outcome (OOS, thinned) [T-here]

- "OOS" here means measured on the later 40% test segment. MI is model-free, so nothing fitted on the training segment is carried over, except the time-of-day profile `tod`, which is estimated on training rows.
- Excess MI = MI − mean of the circular-shift null, in nats. p = (1 + #null ≥ obs)/(1 + n_null); 200 shifts for the entropy features.
- KSG on copula ranks for |R_H|; Ross for D1. 11 datasets at both horizons.
- Thinned OOS sizes: 113 (CME 1h) to 4,183 (NQ_L5m) points at H = 20; 453 to 16,732 at H = 5.
- "rank-test" column: the post-hoc T4d test (|Spearman| on the same rows with an exact circular-shift null, §7.3), shown for comparison.

<!-- t4f:Q1MI:start -->
| Feature | Outcome | H | datasets | median excess MI, nats [min, max] | MI p<.01 | MI p<.05 | rank-test p<.01 | median Spearman |
|---|---|---|---|---|---|---|---|---|
| pe3 | \|R_H\| | 20 | 11 | -0.0016 [-0.0183, +0.0523] | 0 | 0 | 0 | +0.001 |
| pe3 | \|R_H\| | 5 | 11 | +0.0036 [-0.0146, +0.0431] | 0 | 0 | 0 | +0.003 |
| pe3 | D1 | 20 | 11 | +0.0010 [-0.0772, +0.0610] | 0 | 1 | 1 | -0.042 |
| pe3 | D1 | 5 | 11 | -0.0053 [-0.0153, +0.0072] | 0 | 0 | 0 | -0.010 |
| pe4 | \|R_H\| | 20 | 11 | +0.0026 [-0.0577, +0.0561] | 0 | 2 | 0 | +0.017 |
| pe4 | \|R_H\| | 5 | 11 | -0.0091 [-0.0293, +0.0139] | 0 | 0 | 0 | +0.001 |
| pe4 | D1 | 20 | 11 | +0.0028 [-0.0495, +0.0347] | 0 | 0 | 0 | -0.011 |
| pe4 | D1 | 5 | 11 | -0.0011 [-0.0135, +0.0069] | 0 | 0 | 0 | -0.004 |
| sampen | \|R_H\| | 20 | 11 | -0.0008 [-0.0713, +0.0319] | 0 | 0 | 0 | +0.067 |
| sampen | \|R_H\| | 5 | 11 | +0.0034 [-0.0102, +0.0281] | 0 | 0 | 2 | +0.078 |
| sampen | D1 | 20 | 11 | -0.0050 [-0.0398, +0.0372] | 0 | 0 | 0 | -0.044 |
| sampen | D1 | 5 | 11 | -0.0075 [-0.0488, +0.0045] | 0 | 0 | 0 | -0.015 |
| lz | \|R_H\| | 20 | 11 | +0.0027 [-0.0414, +0.0504] | 0 | 1 | 0 | +0.019 |
| lz | \|R_H\| | 5 | 11 | -0.0053 [-0.0334, +0.0306] | 0 | 1 | 0 | +0.003 |
| lz | D1 | 20 | 11 | +0.0072 [-0.0218, +0.0344] | 0 | 0 | 0 | -0.010 |
| lz | D1 | 5 | 11 | +0.0007 [-0.0178, +0.0125] | 0 | 0 | 1 | +0.005 |
| ordpers | \|R_H\| | 20 | 11 | -0.0106 [-0.0546, +0.0179] | 0 | 0 | 0 | +0.003 |
| ordpers | \|R_H\| | 5 | 11 | +0.0005 [-0.0242, +0.0339] | 0 | 1 | 1 | +0.017 |
| ordpers | D1 | 20 | 11 | -0.0023 [-0.0142, +0.0439] | 0 | 1 | 0 | +0.006 |
| ordpers | D1 | 5 | 11 | +0.0032 [-0.0269, +0.0135] | 0 | 0 | 0 | -0.016 |

Totals over the 220 entropy tests: MI p<.05 in 7 (null expectation 11.0), MI p<.01 in 0 (2.2); rank-test p<.01 in 5 (2.2).
<!-- t4f:Q1MI:end -->

**Conditional MI given lrv20, lrv120 and ER20** (|R_H|, local-permutation null, 200 permutations):

<!-- t4f:CMI:start -->
| Feature | H | datasets | median excess CMI, nats [min, max] | p<.01 | p<.05 | datasets with excess > 0 |
|---|---|---|---|---|---|---|
| pe3 | 20 | 11 | +0.0025 [-0.0158, +0.0198] | 0 | 0 | 6 |
| pe3 | 5 | 11 | +0.0023 [-0.0285, +0.0091] | 0 | 0 | 10 |
| sampen | 20 | 11 | -0.0131 [-0.0237, +0.0203] | 0 | 0 | 3 |
| sampen | 5 | 11 | +0.0025 [-0.0146, +0.0318] | 0 | 1 | 7 |
| lz | 20 | 11 | -0.0175 [-0.0482, +0.0097] | 0 | 0 | 3 |
| lz | 5 | 11 | -0.0073 [-0.0247, +0.0208] | 0 | 0 | 3 |

Per-dataset values: `out/t3cmi_<dataset>.csv`.
Totals: 0 of 66 CMI tests at p<.01, 1 at p<.05 (null expectation 3.3).
<!-- t4f:CMI:end -->

**Reading.**
- **No entropy feature carries detectable model-free information about the size or the direction of the next move.**
  - Significant MI occurs no more often than the null predicts: 7 of 220 tests at p < .05 against 11 expected, none at p < .01.
  - Median excess MI per feature × outcome × horizon lies within about one null SD of zero (null SD 0.029 nats at H = 20, 0.015 at H = 5).
  - The conditional MI given realised volatility and ER is null as well: 1 of 66 tests at p < .05 against 3.3 expected. SampEn's and LZ's excess CMI at H = 20 is *below* its null mean in 8 of 11 datasets, the pattern §8 reads as "redundant with the baseline" for |R_H|.
  - The rank test on the same rows is close to its null rate: 5 detections against 2.2 expected (binomial tail ≈ 0.07, treating the tests as independent; the entropy features are correlated within a dataset, so the tail is only indicative). Two of the five are SampEn with |R_H| at H = 5. SampEn's median Spearman with |R_H| is positive (+0.07 / +0.08, the same sign as its §7.1 coefficient) but rarely significant in a single dataset.
- **This does not contradict the small SampEn increment of §7.1.** There are two reasons.
  1. **Size.** That increment is 0.003-0.012 nats per bar. The thinned CMI test detects 0.011 nats only 30-40% of the time, even at n = 1,000-2,000 (§3 D), and most thinned sets here are smaller. The unthinned log-loss test (2,250-83,000 test rows) is the sharper instrument.
  2. **Target.** MI here is measured against |R_H|, which is a very noisy measure of scale. Even an oracle that knew the next H bars' realised volatility has only 0.26 nats of MI with |R_H| at H = 20 (T4e, §7.3). Information about forward volatility is heavily diluted when |R_H| is the target.
- **PE3, PE4, LZ and ordinal persistence are null on every measure**, as §5 C predicts: they cannot see realistic autocorrelation.

### 7.3 Q2: model-free ranking of candidate APEX features by MI with the forward outcome, vs correlation [T-here]

- Same thinned OOS rows. 28 candidate features (definitions in `PREREG.md` Q2).
- Excess MI is the median over datasets. "(MI / rank)" = number of datasets with p < 0.01 for the KSG shift-null test / for the post-hoc rank test (T4d, below).
- ρ_S = median Spearman (signed). ρ_I = median MI-implied correlation √(1 − e^{−2·max(excess, 0)}).
- Kendall τ compares the MI ranking with the |Spearman| ranking (agreement) and with the in-sample MI ranking (stability).
- Rows are ordered by excess MI with |R_H| at H = 20.

<!-- t4f:Q2:start -->
| # | Feature | \|R\| H=20: excess MI (MI / rank p<.01) | median ρ_S | ρ_I | \|R\| H=5: excess (MI / rank) | D1 H=20: excess (MI / rank) | D1 H=5: excess (MI / rank) | signed R H=20: excess (MI / rank) |
|---|---|---|---|---|---|---|---|---|
| 1 | lpark20 | +0.0695 (5 / 7) | +0.308 | 0.360 | +0.0876 (7 / 10) | -0.0015 (0 / 0) | +0.0033 (0 / 1) | +0.0602 (4 / 1) |
| 2 | lrv20 | +0.0603 (2 / 7) | +0.309 | 0.337 | +0.0467 (7 / 9) | -0.0087 (0 / 0) | +0.0070 (3 / 1) | +0.0684 (5 / 1) |
| 3 | lrv120 | +0.0449 (3 / 4) | +0.208 | 0.293 | +0.0154 (3 / 5) | +0.0079 (1 / 0) | -0.0064 (0 / 0) | +0.0343 (3 / 0) |
| 4 | lrv5 | +0.0363 (3 / 7) | +0.226 | 0.265 | +0.0541 (7 / 8) | +0.0095 (0 / 0) | -0.0001 (0 / 0) | +0.0244 (3 / 0) |
| 5 | surprise | +0.0205 (1 / 7) | +0.221 | 0.201 | +0.0515 (5 / 10) | -0.0044 (0 / 0) | -0.0044 (0 / 1) | +0.0278 (3 / 0) |
| 6 | ser120 | +0.0165 (1 / 3) | -0.140 | 0.180 | +0.0112 (2 / 5) | -0.0019 (0 / 0) | +0.0013 (0 / 0) | +0.0190 (0 / 0) |
| 7 | dol | +0.0145 (0 / 0) | +0.001 | 0.169 | -0.0030 (0 / 0) | -0.0026 (0 / 0) | -0.0017 (0 / 0) | +0.0098 (0 / 0) |
| 8 | rsi14c | +0.0105 (1 / 3) | -0.046 | 0.144 | +0.0032 (0 / 4) | -0.0038 (0 / 0) | +0.0004 (0 / 3) | +0.0003 (0 / 0) |
| 9 | latr_ratio | +0.0091 (1 / 6) | +0.240 | 0.134 | +0.0341 (6 / 7) | -0.0064 (0 / 0) | -0.0032 (0 / 0) | +0.0375 (1 / 1) |
| 10 | vratio | +0.0070 (1 / 4) | +0.148 | 0.118 | +0.0271 (2 / 7) | +0.0055 (0 / 0) | -0.0009 (0 / 0) | +0.0265 (1 / 0) |
| 11 | rangepos | +0.0065 (0 / 3) | -0.010 | 0.113 | -0.0084 (0 / 4) | -0.0103 (1 / 0) | -0.0011 (1 / 3) | +0.0126 (0 / 0) |
| 12 | dist20 | +0.0057 (0 / 3) | -0.012 | 0.106 | +0.0046 (1 / 3) | -0.0000 (0 / 0) | -0.0053 (0 / 3) | -0.0033 (0 / 0) |
| 13 | zabs | +0.0055 (0 / 1) | +0.021 | 0.105 | +0.0078 (0 / 5) | +0.0046 (0 / 0) | -0.0020 (0 / 0) | -0.0044 (1 / 0) |
| 14 | lz | +0.0027 (0 / 0) | +0.019 | 0.074 | -0.0053 (0 / 0) | +0.0072 (0 / 0) | +0.0007 (0 / 1) | +0.0094 (0 / 0) |
| 15 | er120 | +0.0027 (0 / 0) | -0.055 | 0.073 | +0.0018 (0 / 1) | -0.0010 (0 / 0) | -0.0017 (0 / 0) | +0.0105 (0 / 0) |
| 16 | pe4 | +0.0026 (0 / 0) | +0.017 | 0.072 | -0.0091 (0 / 0) | +0.0028 (0 / 0) | -0.0011 (0 / 0) | -0.0067 (0 / 0) |
| 17 | dup | +0.0010 (0 / 0) | +0.022 | 0.045 | +0.0036 (0 / 3) | -0.0072 (0 / 0) | +0.0050 (0 / 0) | +0.0057 (0 / 0) |
| 18 | sampen | -0.0008 (0 / 0) | +0.067 | 0.000 | +0.0034 (0 / 2) | -0.0050 (0 / 0) | -0.0075 (0 / 0) | +0.0043 (0 / 0) |
| 19 | pe3 | -0.0016 (0 / 0) | +0.001 | 0.000 | +0.0036 (0 / 0) | +0.0010 (0 / 1) | -0.0053 (0 / 0) | -0.0093 (0 / 0) |
| 20 | disp | -0.0060 (0 / 1) | +0.025 | 0.000 | -0.0018 (1 / 5) | -0.0030 (0 / 0) | +0.0003 (0 / 0) | -0.0054 (0 / 0) |
| 21 | ser20 | -0.0063 (0 / 3) | -0.029 | 0.000 | +0.0050 (0 / 4) | +0.0043 (0 / 0) | -0.0007 (0 / 2) | -0.0064 (0 / 0) |
| 22 | ddn | -0.0093 (0 / 0) | +0.026 | 0.000 | +0.0019 (0 / 4) | -0.0119 (0 / 0) | -0.0008 (0 / 0) | -0.0049 (0 / 0) |
| 23 | er20 | -0.0101 (0 / 1) | -0.015 | 0.000 | +0.0044 (0 / 2) | -0.0006 (0 / 1) | -0.0002 (0 / 0) | -0.0186 (0 / 0) |
| 24 | lrvol | -0.0105 (2 / 5) | +0.088 | 0.000 | +0.0442 (6 / 7) | -0.0054 (0 / 0) | +0.0009 (0 / 0) | +0.0274 (3 / 0) |
| 25 | ordpers | -0.0106 (0 / 0) | +0.003 | 0.000 | +0.0005 (0 / 1) | -0.0023 (0 / 0) | +0.0032 (0 / 0) | +0.0016 (0 / 0) |
| 26 | body | -0.0122 (0 / 0) | -0.025 | 0.000 | -0.0008 (0 / 1) | -0.0004 (1 / 0) | +0.0001 (0 / 0) | +0.0059 (0 / 1) |
| 27 | tod | -0.0133 (2 / 4) | +0.045 | 0.000 | +0.0315 (4 / 7) | +0.0042 (0 / 0) | +0.0041 (0 / 0) | +0.0425 (2 / 0) |
| 28 | mom20 | -0.0138 (0 / 3) | -0.024 | 0.000 | +0.0035 (0 / 4) | +0.0001 (0 / 0) | -0.0021 (0 / 2) | -0.0062 (0 / 0) |

Datasets per column: absR H=20: 11, absR H=5: 11, D1 H=20: 11, D1 H=5: 11, R H=20: 11.
<!-- t4f:Q2:end -->

**Rank agreement, stability and detection counts:**

<!-- t4f:AGREE:start -->
| Outcome | H | τ(median MI, median \|ρ_S\|) over 28 features | per-dataset τ(MI, \|ρ_S\|): median [min, max] | IS-vs-OOS MI rank τ: median [min, max] | detections p<.01, MI / rank / both (null exp.) | 'informative' (MI p<.01 in ≥ 6 datasets) |
|---|---|---|---|---|---|---|
| \|R_H\| | 20 | +0.51 | +0.25 [-0.08, +0.53] | +0.19 [-0.30, +0.48] | 22 / 72 / 21 (3.1) | none |
| \|R_H\| | 5 | +0.69 | +0.41 [+0.12, +0.76] | +0.34 [-0.11, +0.64] | 51 / 118 / 49 (3.1) | latr_ratio, lpark20, lrv20, lrv5, lrvol |
| signed R_H | 20 | -0.01 | +0.09 [-0.21, +0.51] | +0.26 [-0.22, +0.58] | 26 / 4 / 3 (3.1) | none |
| signed R_H | 5 | +0.34 | +0.11 [-0.23, +0.50] | +0.42 [+0.05, +0.60] | 54 / 20 / 15 (3.1) | latr_ratio, lpark20, lrv20, lrv5, surprise, tod |
| D1 | 20 | -0.34 | +0.04 [-0.25, +0.33] | -0.04 [-0.33, +0.09] | 3 / 2 / 0 (3.1) | none |
| D1 | 5 | -0.01 | -0.01 [-0.07, +0.10] | -0.01 [-0.22, +0.19] | 4 / 17 / 1 (3.1) | none |

- surprise − zabs excess MI: median +0.0135 nats, max |diff| 0.109.
- Binned vs KSG on the same rows (|R_H|, all features): median MI_bin10 − MI_KSG +0.0516; MI_bin10,MM − MI_KSG +0.0058; MI_bin30 − MI_KSG +0.4003 nats.
- Median shift-null SD of KSG MI (|R_H|): H=20: 0.0290, H=5: 0.0154 nats.
<!-- t4f:AGREE:end -->

**Reading (the pre-registered, descriptive part).**
1. **Only volatility-type features carry replicated information about the size of the next move.**
   - The top five by median excess MI with |R_H| at H = 20 are Parkinson volatility (lpark20), log RV over 20, 120 and 5 bars, and the Gaussian surprise score. At H = 5 the ATR ratio, relative volume and time of day join them.
   - Their MI-implied correlations roughly match their Spearman correlations (ρ_I 0.20-0.36 vs ρ_S 0.21-0.31 for the top five): **the dependence is essentially monotone, so MI finds nothing that correlation misses.**
2. **The pre-registered "informative" rule** (excess-MI p < 0.01 in ≥ 6 of 11 datasets, with the IS/OOS ranking reported; `out/t4g_q2_completion.txt`):
   - **|R_H|, H = 5: five features qualify**, all volatility-type. The table gives each one's MI rank among the 28 features, as the median over the 11 datasets.

     | Feature | datasets with p < .01 | MI rank, IS median [range] | MI rank, OOS median [range] | top 8 in both IS and OOS |
     |---|---|---|---|---|
     | lpark20 | 7 / 11 | 2 [1, 16] | 2 [1, 11] | 9 / 11 |
     | lrv20 | 7 / 11 | 4 [2, 14] | 3 [2, 24] | 7 / 11 |
     | lrv5 | 7 / 11 | 5 [2, 24] | 3 [1, 9] | 10 / 11 |
     | latr_ratio | 6 / 11 | 6 [4, 25] | 6 [2, 25] | 6 / 11 |
     | lrvol | 6 / 11 | 6 [2, 21] | 8 [3, 20] | 6 / 11 |

     - The detections come from the larger thinned sets: BTC_1h, the NQ sets and the CME 5m sets. Of the 33, only one comes from a 1h CME set with 453 points (YM_1h, lpark20).
   - **|R_H|, H = 20: none.** The best, lpark20, reaches 5 of 11. With four times fewer thinned points, this says more about the test than about the features (power, below).
   - **Signed R_H, H = 5:** six features qualify: lpark20, lrv20, lrv5, latr_ratio, surprise and tod. All are scale features. As pre-registered, this outcome exists to show that MI with a signed return is not directional information: these features predict the spread of R_H, not its sign (item 3, T4d below).
   - **D1: none at either horizon.**
3. **No feature carries replicated MI with direction (D1).**
   - MI detections at p < 0.01 are at the null rate (3 and 4 against 3.1 expected).
   - The D1 MI ranking neither agrees with the correlation ranking nor survives from IS to OOS (τ ≈ 0). It is noise.
4. **MI ranking vs correlation ranking.**
   - For |R_H| they agree moderately: Kendall τ between the 28 feature medians is +0.51 at H = 20 and +0.69 at H = 5. Within a dataset it is +0.25 and +0.41 (medians).
   - The IS-vs-OOS stability of the whole MI ranking is low to moderate (τ +0.19 at H = 20, +0.34 at H = 5). Most of the 28 features have MI indistinguishable from zero, so their order is random. Only the volatility block keeps its place.
5. **Specific features.**
   - **Signed trend predicts size (asymmetric volatility).**
     - ser120 has *negative* Spearman with |R_H| in every dataset × horizon cell (22 of 22): −0.06 to −0.33 on the equity-index futures, −0.02 to −0.05 on BTC. ser20 and mom20 are negative in 11 of 11 datasets at H = 5 and 8 of 11 at H = 20. Moves are larger after declines.
     - For ser120 the rank test confirms it in all three NQ datasets at both horizons, and also in ES_1h and YM_1h at H = 5. MI detects it three times (NQ_L15m at both H, NQ_L5m at H = 5).
     - This is the volatility asymmetry that K1 models with GJR-GARCH / EGARCH (`17_TIME_SERIES/TIME_SERIES.md` §5). It is information about *size*, carried by a signed feature. It is not information about direction.
   - **surprise vs zabs.** surprise has more MI than zabs (median +0.014 nats, up to 0.11). Its extra term ln RV20 is lagged volatility, as §4 C derives. The standardised one-bar displacement zabs itself has median excess MI ≈ +0.006 at H = 20 and is rarely significant. **A one-bar shock carries little information about the next 5-20 bars beyond the volatility level.**
   - **The three simple DOL-geometry features** (distance to the nearest swing high and low, and their balance `dol`; E9 A2 definitions) carry no detectable MI with size or direction.
     - `dol`'s ρ_I (≈ 0.17) is far above its |ρ_S| (≈ 0.00), which looks like non-monotone dependence. But it is significant in 0 of 11 datasets, so it is noise at the null SD.
     - This concerns only these three features. The DOL hypotheses themselves are tested in the study and in E3.
   - **Binned MI on real data: the bias formula holds.** Per dataset × horizon, the median over the 28 features of (binned plug-in MI − KSG MI) on the same rows tracks the first-order bias (K − 1)²/(2n) (`out/t4g_q2_completion.txt` §4):

     | n (thinned rows) | 10 × 10: excess over KSG / theory 81/(2n) | 10 × 10 + Miller-Madow | 30 × 30: excess / theory 841/(2n) |
     |---|---|---|---|
     | 16,732 (NQ_L5m, H = 5) | +0.0005 / 0.0024 | −0.0019 | +0.025 / 0.025 |
     | 1,569 (BTC_1h, H = 20) | +0.033 / 0.026 | +0.008 | +0.31 / 0.27 |
     | 323 (CME 5m, H = 20) | +0.13 / 0.13 | +0.010 to +0.017 | +1.20 / 1.30 |
     | 113 (CME 1h, H = 20) | +0.45 / 0.36 | +0.22 | +2.1 / 3.7 (formula invalid: n ≪ K²) |

     - So with 30 × 30 bins on 113-1,569 rows, pure estimator bias (0.3-2 nats) is about 3 to 30 times the largest real effect in the table (lpark20: +0.07 at H = 20, +0.09 at H = 5).
     - Miller-Madow (10 × 10) removes about 90% of the bias at n ≈ 320-380, about 32 points per marginal bin, leaving +0.010 to +0.017 nats. At n ≥ 1,290 it removes all of it (|residual| ≤ 0.008). At n = 113 it fails (+0.22).
     - The pooled medians over all rows (+0.052, +0.006 and +0.40 nats) depend on the mix of n and are not a useful summary.

**Post-hoc (designed after T3 had been seen; descriptive): power of the MI test vs a rank test.**

The motivating case: on BTC_1h at H = 20, lrv20 has Spearman +0.249 with |R_H| at n = 1,569 (about 10 standard errors), yet KSG excess MI is +0.003 (p = 0.39).

*T1f: simulation* (`t1f_power_mi_vs_rank.py`, `out/t1f_power.txt`).
- iid draws, 200 reps per cell, level 1%. Each test uses its own null quantile from 600 independent pairs.
- "monotone": Gaussian with correlation ρ.
- "scale": y = e^{bx}·ε, which depends on x only through its spread, with b set so that Spearman(x, |y|) = 0.1, 0.2 or 0.3. Spearman(x, y) = 0 by symmetry. This is the case of a volatility feature against the signed return.

| Design | Effect | n = 113 | n = 323 | n = 1,000 | n = 4,000 |
|---|---|---|---|---|---|
| monotone | ρ = 0.1 (true MI 0.005) | 0.01 / 0.08 | 0.04 / 0.22 | 0.03 / 0.65 | 0.04 / **1.00** |
| monotone | ρ = 0.2 (0.020) | 0.02 / 0.23 | 0.07 / **0.81** | 0.15 / 1.00 | 0.40 / 1.00 |
| monotone | ρ = 0.3 (0.047) | 0.08 / 0.69 | 0.22 / 1.00 | 0.56 / 1.00 | 0.97 / 1.00 |
| scale | ρ_S(x, \|y\|) = 0.1 | 0.00 / 0.01 | 0.03 / 0.01 | 0.05 / 0.02 | 0.05 / 0.02 |
| scale | ρ_S(x, \|y\|) = 0.2 | 0.05 / 0.02 | 0.17 / 0.02 | 0.44 / 0.01 | **0.85** / 0.02 |
| scale | ρ_S(x, \|y\|) = 0.3 | 0.14 / 0.03 | 0.47 / 0.01 | **0.92** / 0.01 | 1.00 / 0.01 |

Cells are power, KSG MI / Spearman.
- The KSG estimates are unbiased; they are just noisy. Mean MI is 0.0213 vs true 0.0204 at ρ = 0.2, n = 1,000; the null SD at n = 1,000 is 0.019.
- **For monotone dependence, the KSG test needs roughly ten times more data than a rank test** for the same power. At ρ = 0.2, Spearman reaches 0.81 at n = 323; KSG reaches 0.40 at n = 4,000.
- **For dependence through scale alone, the rank test has no power at all, while MI detects it.**

*T4d: the same comparison on the market rows* (`t4d_rank_shiftnull.py`, `out/t4d_rank_shiftnull.txt`).
- |Spearman| with an exact circular-shift null over all admissible shifts, on exactly the T3 rows. The recomputed Spearman equals T3's stored value to 3×10⁻¹⁶ for |R_H| and R_H.
- The pattern matches the simulation (detection counts in the table above):
  - **|R_H|:** the rank test detects 2.3-3.3 times as many feature-dataset dependences as MI (72 vs 22 at H = 20, 118 vs 51 at H = 5). MI finds almost none that the rank test misses (1 and 2).
    - At H = 20 the comparison is tilted *against* the rank test (R10). On the three CME 1h sets (n = 113) the exact shift null has only 91 admissible shifts, so its smallest attainable p is 1/92 = 0.011: it cannot reach p < 0.01 there, while the MI test (200 random shifts) can. The rank test's advantage at H = 20 is therefore understated (`out/r10_math_checks.txt` §8).
  - **Signed R_H:** MI detects the volatility block in many datasets (26 and 54 detections), while the rank test finds 4 and 20. Volatility features predict the *spread* of the signed return, not its sign.
    - 15 of the 20 rank detections at H = 5 are scale features on NQ_L5m and NQ_L15m with tiny positive Spearman (+0.02 to +0.05): after high volatility, up-moves were slightly larger than down-moves in that 2023-2025 sample.
    - The same features show no D1 detection there. That is post-hoc, one instrument and one bull-market period, and is not promoted.
- **Direction, rank test, H = 5: 17 detections against 3.1 expected** (the 308 tests are not independent: many features are transforms of the same price path).
  - 13 are a weak 5-bar reversal of stretched prices, all with negative Spearman (−0.02 to −0.07). They sit in BTC_1h, BTC_4h and NQ_L5m, on range position, RSI, distance from EMA20, 20-bar momentum and signed ER. These features are one underlying signal, and MI missed it.
  - Of the other 4, three are on ES_1h (453 points): volatility features with positive Spearman (+0.10 to +0.12) with the up/down outcome. The fourth is BTC_1h LZ (+0.05).
  - None of this is an entropy result. The reversal is E9's pre-registered STRETCH hypothesis (results pending there) and must be judged there, with costs. K2 does not promote it.

*T4e: the information ceiling of |R_H|* (`t4e_oracle.py`, `out/t4e_oracle.txt`; medians over the 11 datasets, same rows):

| H | Spearman(oracle RV_H, \|R_H\|) | MI(oracle, \|R_H\|) | Spearman(lpark20, \|R_H\|) | MI(lpark20, \|R_H\|) | Spearman(lpark20, RV_H) | MI(lpark20, RV_H) | var ln(\|R_H\|/RV_H) |
|---|---|---|---|---|---|---|---|
| 20 | +0.52 | 0.26 nats | +0.31 | 0.070 | +0.65 | 0.27 | 1.09 |
| 5 | +0.67 | 0.46 | +0.31 | 0.096 | +0.50 | 0.19 | 0.94 |

- RV_H = √(Σ of the next H squared returns) is the M2 target, used here as an oracle.
- |R_H| = RV_H × (|Σr| / RV_H). The second factor is self-normalised noise. The variance of its log is 0.94 (H = 5) and 1.09 (H = 20) on these data, against the exact iid-Gaussian values 1.11 and 1.21, ¼[ψ₁(½) − ψ₁(H/2)] (π²/8 = 1.23 is only the H → ∞ limit; R10, `out/r10_math_checks.txt` §2).
- The oracle MI is a ceiling for bar features only if they reach |R_H| through RV_H alone (a Markov chain feature → RV_H → |R_H|, so that the data-processing inequality applies). R10 tested this on the same rows: Spearman of each of the 28 features with ln(|R_H|/RV_H), with the exact shift null, gives 7 detections in 308 at H = 5 (3.1 expected; BTC_4h volatility features at ρ ≈ −0.07, and disp/zabs on NQ_L5m and BTC_1h at +0.02 to +0.04) and 1 in 308 at H = 20 (`r10/r10_ceiling_markov.py`, `out/r10_ceiling_markov.txt`). The assumption holds approximately, so the ceiling is approximate.
- So even perfect knowledge of the coming volatility gives only 0.26-0.46 nats about |R_H|.
- lpark20 carries 0.27 nats about forward RV at H = 20, but only 0.07 about |R_H|.
- **Consequence: scale features must be scored against forward realised volatility or range, not against |R_H| or a big-move binary.** This is why B1 cuts M2 squared error by 37-40% but M1 log-loss by only about 6% (§7.1).

**Q2 conclusion.**
- A model-free MI ranking of 28 candidate features recovers one thing: **the only replicated information in these bar features about the next 5-20 bars concerns the size of the move, not its direction.** It comes from volatility: its level, range-based estimates, and at short horizons the ATR ratio, relative volume and time of day. At H = 5 five of these meet the pre-registered "informative" rule. Their median MI ranks are 2-8 of 28 both IS and OOS; the ranks are tightest for lpark20 and lrv5. The rank test adds the volatility asymmetry after declines.
- The one directional lead, a weak 5-bar reversal, is post-hoc and is left to E9.
- Correlation-based rankings tell the same story with far more power.
- MI's distinct contributions are two:
  1. it detects scale dependence that correlation cannot (MI with a signed return);
  2. CMI gives a model-free redundancy check given a baseline.
- Both are research-time uses (§8).

### 7.4 Why SampEn helps: shape, not regularity (post-hoc T5, T5b, T6; confirmatory T7)

These tests were designed after T2 had been seen. They are labelled post-hoc and are **not** counted as pre-registered evidence. T6's decision rule and T7's hypotheses were hashed before their runs.

**T5: what SampEn correlates with, and what does not explain it.** IS Spearman correlations (`out/t5_posthoc.txt`):
- SampEn vs volvol (dispersion of ln|r| in the window): −0.14 to −0.48.
- SampEn vs lrv20: −0.25 to +0.14. SampEn vs ER20: −0.06 to +0.05.
- SampEn vs SampEn computed on RV-standardised returns: +0.34 to +0.83.

| M2 comparison (median rel; sig. better / families / sig. worse) | H = 5 | H = 20 |
|---|---|---|
| B1 + SampEn vs B1 | −0.91%; 8/11, 3 fam, 0 | −1.52%; 6/11, 3 fam, 1 |
| B1 + volvol vs B1 | +0.03%; 2/11, 1 fam, 2 | +0.16%; 2/11, 1 fam, 2 |
| B1 + quadratic RV terms + SampEn vs B1 + quadratic | −0.53%; 7/11, 3 fam, 1 | −1.08%; 5/11, 3 fam, 2 |
| B2 + quad + volvol + SampEn vs B2 + quad + volvol | −0.94%; 8/11, 3 fam, 1 | −1.30%; 6/11, 3 fam, 2 |
| B1 + SampEn(RV-standardised returns) vs B1 | −0.40%; 5/11, 2 fam, 0 | −1.54%; 4/11, 2 fam, 1 |

- Not explained by nonlinearity in RV, by volvol, by seasonality or by relative volume.

**T5b: time-order-free shape statistics.**
- `ment` = −ln C₁, where C₁ is the share of all pairs in the window with |r_i − r_j| ≤ 0.2 SD.
  - For iid data, SampEn equals ment in expectation, but ment ignores time order completely.
  - SampEn vs ment: IS Spearman +0.68 to +0.74. SampEn vs excess kurtosis: −0.25 to −0.60.

| M2 comparison | H = 5 | H = 20 |
|---|---|---|
| B1 + ment vs B1 | −0.63%; 7/11, 3 fam, 0 | −1.84%; 5/11, 2 fam, 0 |
| **B1 + ment + SampEn vs B1 + ment** | −0.14%; 4/11, 2 fam, 1 | **+0.02%; 1/11, 1 fam, 3** |
| B1 + kurt120 + SampEn vs B1 + kurt120 | −0.46%; 8/11, 4 fam, 1 | −1.65%; 7/11, 3 fam, 1 |

- At H = 20, the time-order-free version absorbs all of SampEn's value. At H = 5 a small residual (−0.14%, 2 families) remains.
- Kurtosis is a poor substitute: it is too noisy at W = 120.

**T6: a jump-robust scale subsumes SampEn** (`out/t6_posthoc.txt`; decision rule hashed `a9502168…`, 2026-11-28T20:42:10Z).
- Hypothesis: at a fixed RMS volatility, SampEn measures how much of the RMS comes from a few large returns. Then a robust scale should carry the same information.
- Features:
  - `lmad20`, `lmad120` = ln(median |r| over 20 / 120 bars);
  - `lbpv20/120` = bipower variation, (π/2)·mean|r_t||r_{t−1}| [S39, not opened; standard definition].

| Comparison (median rel; sig. better / families / sig. worse) | M2 H = 5 | M2 H = 20 | M1 H = 5 | M1 H = 20 |
|---|---|---|---|---|
| A: B1 + SampEn vs B1 | −0.91%; 8/11, 3, 0 | −1.52%; 6/11, 3, 1 | −0.15%; 5/11, 3, 1 | −0.10%; 2/11, 2, 0 |
| **B: B1 + mad vs B1** | **−1.59%; 9/11, 4, 0** | **−2.72%; 6/11, 2, 0** | −0.17%; 4/11, 3, 0 | −0.31%; 3/11, 3, 1 |
| **C: B1 + mad + SampEn vs B1 + mad** | **−0.13%; 3/11, 2, 1** | **+0.04%; 2/11, 2, 2** | −0.02%; 2/11, 2, 1 | −0.02%; 1/11, 1, 0 |
| D: B1 + bipower vs B1 | −0.05%; 2/11, 2, 1 | −0.24%; 1/11, 1, 0 | −0.05%; 1/11, 1, 1 | +0.12%; 1/11, 1, 2 |
| E: B1 + bipower + SampEn vs B1 + bipower | −0.63%; 8/11, 3, 0 | −1.49%; 6/11, 3, 1 | −0.12%; 6/11, 3, 0 | −0.16%; 2/11, 2, 0 |
| F: B1 + mad vs B1 + SampEn (non-nested) | −0.85%; 5/11, 4, 0 | −1.89%; 2/11, 2, 0 | −0.08%; 2/11, 2, 1 | −0.03%; 1/11, 1, 0 |

- **Decision (rule fixed before the run):** "robust scale subsumes SampEn" = **true** at both H for M2. "SampEn carries something beyond robust scale" = **false** at both H.
- Bipower variation does *not* reproduce the effect. It is robust to an isolated jump but still a mean of products. The median is what matters.
- On the binary M1 target, robust scale alone meets the shape of criteria (a)-(c) at H = 20 (3 families, 1 worse, −0.31%). That is a post-hoc observation, not a pass.
- IS Spearman of SampEn with shape120 = lmad120 − lrv120: +0.57 to +0.74.
  - The mean of shape120 is −0.65 to −0.95 in the market data, against −0.394 for a Gaussian: market windows are spikier than Gaussian.

**T7: confirmatory test on a holdout never used in K2** (`out/t7_confirm.txt`; hypotheses hashed `25beda6f…`, 2026-11-28T20:49:36Z).
- Data: CME NQ 2026-01-20 → 2026-04-15 at 5 minutes, disjoint from F2. 6,455-6,470 OOS rows.

| Comparison | M2 H = 5 | M2 H = 20 | M1 H = 5 | M1 H = 20 |
|---|---|---|---|---|
| A: B1 + SampEn vs B1 | −0.25% [CI excl. 0] | −1.47% [excl. 0] | −0.13% [excl. 0] | −0.33% [incl. 0] |
| **B: B1 + mad vs B1** | **−1.72% [excl. 0]** | **−1.85% [incl. 0]** | **−0.34% [excl. 0]** | **−0.27% [excl. 0]** |
| C: B1 + mad + SampEn vs B1 + mad | +0.03% [incl. 0] | −0.32% [incl. 0] | −0.00% [incl. 0] | −0.18% [incl. 0] |
| D: B1 + bipower vs B1 | −0.57% [incl. 0] | +0.53% [incl. 0] | +0.04% [incl. 0] | +0.04% [incl. 0] |
| F: B1 + mad vs B1 + SampEn (non-nested; added to this table by R10 from the same output) | −1.47% [excl. 0] | −0.38% [incl. 0] | −0.22% [incl. 0] | +0.06% [incl. 0] |

- Pre-registered results:
  - R1 (mad improves M2, CI excluding 0): true at H = 5, false at H = 20;
  - R2 (no significant SampEn gain beyond mad): true at both H;
  - R3 (M1 sign): true at both H.
- **Verdict: PARTIAL.**
- Outside the pre-registered rules but in the same output (R10): at H = 20, SampEn alone is significant (A: −1.47%, CI excluding 0) while robust scale alone is not (B), and the direct comparison F does not separate them. The holdout therefore supports "no SampEn gain beyond robust scale" (R2) at both H, but "robust scale is better than SampEn" only at H = 5 (F: −1.47%, CI excluding 0).

**Interpretation (L4, flagged as such).**
- RMS volatility over a window over-weights its few largest returns. When a window's variance comes from one or two spikes, the next H bars tend to be calmer than the RMS implies. The median-based scale corrects that; SampEn was a noisy, O(W²) proxy for the same correction (at H = 20 the holdout does not distinguish the two).
- This agrees with the realised-volatility literature, where jump-robust median and minimum estimators improve HAR forecasts [S40, abstract] and separating jump variation matters for forecasting [S41, abstract].
- It says nothing about direction. Entropy, in the end, is a volatility *shape* variable here.

---

## 8. What APEX should use

| Concept | Decision | Module (Part XIII) | Evidence level | Basis |
|---|---|---|---|---|
| Log-loss / cross-entropy as skill score | **INCLUDE-CORE** | 21 Calibration, 26 Diagnostics | L2 measure of L4 forecasts | strictly proper; for a correctly specified model the gain over the base rate equals captured information (T1 §10); incremental gains can include misspecification repair (§4 C) |
| MI / CMI (copula-KSG, Ross; shift and local-permutation nulls) as the feature-registry and redundancy tool, offline | **INCLUDE-CORE** (research) | 15 Feature Registry, 21 | L2 | catches scale (non-monotone) dependence that correlation cannot (T1f; T4d: MI with the signed return); estimator and null sizes verified (T1, T1c, T1e). Low power for monotone effects, so it is a complement, never the only screen |
| Rank correlation with a circular-shift null as the first screen for monotone feature-outcome relations, offline | **INCLUDE-CORE** (research) | 15, 21 | L2 | about ten times more data-efficient than KSG MI for monotone dependence (T1f); found 2.3-3.3 times as many dependences with \|R_H\| on the same rows (T4d) |
| Forward realised volatility (or range) as the evaluation target for scale features; \|R_H\| and big-move binaries only as secondary targets | **INCLUDE-CORE** | 20 Forecast, 21 Calibration | L2 target, L4 forecast | an oracle of forward RV has only 0.26-0.46 nats about \|R_H\|; lpark20 has 0.27 nats about forward RV vs 0.07 about \|R_H\| (T4e) |
| I = ½ ln(1 + SNR) and the accuracy → Kelly-growth conversions | **INCLUDE-CORE** (documentation) | 21, 26 | L2 | exact identities (T1b) |
| Kelly-information ceiling as a sanity check on claimed edges | INCLUDE-OPTIONAL | 22 Risk Assessment | L2 | ceiling, not an estimate |
| **Jump-robust scale ln median\|r\| (20, 120 bars) beside RV** | **INCLUDE-OPTIONAL** | 09 Volatility Engine (feeds 20 Forecast, 21) | L2 | post-hoc T6 on 11 datasets; holdout T7 confirmed at H = 5, not significant at H = 20. Promote to CORE if a second pre-registered holdout confirms H ≥ 20; on the T7 holdout at H = 20 SampEn alone was significant and robust scale was not (T7 A, B, F), so that replication should keep SampEn as a comparator |
| Efficiency ratio | INCLUDE-OPTIONAL | 08 Trend Engine | L2 | baseline descriptor; never an extra vote alongside momentum |
| Signed-trend (asymmetry) term in the forward-volatility forecast | RESEARCH-ONLY here; decision deferred to K1 (GJR / EGARCH) | 09 → 20 | L2 | ser120 vs \|R_H\|: negative Spearman in 22 of 22 cells (§7.3, post-hoc, descriptive); not tested incrementally in K2 |
| Sample entropy | EXCLUDE (indicator); offline comparator only | none | L2 | no significant gain beyond robust scale in T6 or T7 (C rows); not separated from robust scale at H = 20 on the holdout (T7 F); O(W²) in Pine |
| Permutation entropy (m = 3, 4), LZ76 | EXCLUDE | none | L2 | no OOS increment for any target (§7.1); cannot detect realistic autocorrelation (§5 D) |
| Ordinal persistence | RESEARCH-ONLY | offline diagnostic | L2 | sign-preserving lag-1 statistic; no OOS value here |
| Shannon entropy of the binned return distribution | EXCLUDE | none | L2 | a volatility proxy (§2 C; derived, not tested on project data) |
| "Surprise" / shock feature | EXCLUDE | none (use Module 09 displacement) | L2 | \|r\|/σ plus lagged volatility; double counting (XXVII-15) |
| Conditional entropy rate of standardised symbols | RESEARCH-ONLY | offline | L2 | not tested here; design in §2 I |
| Order-flow entropy [S32] | RESEARCH-ONLY | offline (needs trade data) | L2, interpretations L5 | single-instrument preprint; not tested here |

**Pine v6 form of the one candidate feature (Module 09).**
```
// causal; confirmed bars only; floor is a fixed constant (no full-sample statistic)
float r       = math.log(close / close[1])
float fl      = 1e-10
float lmad20  = math.log(ta.median(math.abs(r), 20)  + fl)
float lmad120 = math.log(ta.median(math.abs(r), 120) + fl)
float lrv120  = 0.5 * math.log(math.sum(r * r, 120) / 120 + fl * fl)
float shape   = lmad120 - lrv120   // ≈ -0.39 for Gaussian; more negative = variance from a few spikes
```
- `ta.median`, `math.sum`, `math.log` and `math.abs` are in the v6 reference index. `ta.median` also appears in the official examples [OD, local mirror, checked this session].
- Cost: two rolling medians per bar. The volatility atlas already uses `ta.median` over 100 bars for its robust z-score.
- **Parity with the offline feature (R10).** Offline (`t6_posthoc_robust.py`, `t7_confirm_holdout.py`), lmad uses a floor of 10⁻³ × the full-sample median non-zero |r|, and pandas' rolling median, which averages the two middle values for the even windows 20 and 120. The Pine form uses a fixed 10⁻¹⁰, and the v6 reference does not state `ta.median`'s even-length convention (unverified). Where the window median is well above the floor the floors differ by about 10⁻³ in log units, but a different even-length convention can shift lmad20 by the log-gap between the two middle order statistics. Check parity on exported bars before use.
- **Guard:** on contracts or timeframes where more than half the returns in 20 bars are zero (large ticks, 1-minute data), median|r| collapses to the floor. Use a higher quantile instead (`ta.percentile_nearest_rank(math.abs(r), 20, 75)`), or disable the feature when the zero-return share is above 40%. In the project data the zero-return share is ≤ 4.2%.
- **Use:** as an extra input to the forward-volatility and big-move models (Modules 20/21), next to log RV.
  - It is **not** a direction input.
  - It is **not** a separate confluence vote. It refines the volatility estimate, so it shares Module 09's single vote.

**Research protocol APEX should reuse for any new feature (from this study):**
1. **Pick the right target.** Score scale features against forward realised volatility or range, direction features against sign(R_H). Never read MI with a signed return as directional evidence (T4d, T4e).
2. Copula-transform with jitter, and thin to non-overlapping outcomes.
3. **Screen in two ways:**
   - a rank correlation with a circular-shift null, for monotone relations;
   - KSG / Ross MI with a circular-shift null, for non-monotone and scale relations.
   Then compute CMI given the current baseline with a local-permutation null, as a redundancy check.
4. Run the incremental OOS test on unthinned rows (log-loss for binary targets; squared error or QLIKE for volatility) with a block bootstrap, and apply the family-count criteria with BH.
5. **Promotion rule.** A feature must clear the incremental test in ≥ 3 families before it enters Module 15 with "Validation status: validated".
   - A non-significant CMI is not disqualifying: the test is underpowered at market effect sizes (T1c, T1f).
   - A CMI estimate *below* its null mean in most datasets is a warning that the feature is redundant with the baseline.

---

## 9. Pre-registration deviations, corrections, limitations, reproducibility

### 9.1 Deviations from `PREREG.md` (declared, none chosen for its result)
1. **Ross estimator fixed after the first T1 run.**
   - The 1-D neighbour count re-included the defining neighbour (−0.11 nat bias).
   - The fix was made before any market MI that is reported here. T1c re-verifies it.
   - `out/t1_estimator_checks.txt` §8 still shows the pre-fix numbers, and is superseded by `out/t1c_recheck.txt`.
2. **CMI null variant.**
   - The pre-registration named Runge's scheme: approximately without replacement, the point itself among the 5 neighbours.
   - `t3_mi.py` draws with replacement among the 5 nearest neighbours *excluding* the point (Zan et al. report with-replacement draws as common practice).
   - Its size was measured in T1c(b): 2/40 and 0/40 rejections at nominal 5% for n = 1,000 and 2,000, i.e. at or below nominal (§3 D). The deviation makes the test, if anything, conservative.
3. **`surprise` is not a monotone function of `zabs`**, contrary to the pre-registration's wording: it adds the lagged scale term ln RV20. Both are reported (§7.3).
4. **Rows dropped.** Rows with any undefined secondary entropy feature were dropped from all models, not only from those using it. The undefined share was 0, so this has no effect.
5. **Log floor.** The log floor in lrv*, lpark20, vratio, mom20, zabs and surprise (and lmad20/120 in T6 and T7) is 10⁻³ × the *full-sample* median |r|. Perturbing future bars changes these features by at most 1.2×10⁻⁴ in absolute value (T1d). In SD units that is of order 10⁻⁴, not ≤ 4×10⁻⁵ as an earlier version said: R10's per-feature re-run found at most 1.8×10⁻⁴ SD (lrv5, vratio) and exactly 0 with the floor frozen (`r10/r10_lookahead_attribution.py`, `out/r10_lookahead_attribution.txt`). Negligible, but a full-sample constant. The Pine form above uses a fixed constant.
   - Not declared before R10: `itlib.tod_feature` puts 10⁻² × the full-sample median non-zero |r| inside ln|r| before averaging by time of day on training rows. It moves ln|r| appreciably only for zero and very small returns (zero returns are ≤ 4.2% of bars), so the effect is negligible, but it is a second full-sample constant.
6. **BH applied to the B2 check by `t4_summary.py`.** The pre-registration applies BH only to criterion (d); both readings are given in §7.1.
7. **`t3_mi.py` writes its CSV after each horizon.** This avoids losing work to an interruption and does not change results. The re-run reproduced the interrupted run's numbers exactly (e.g. BTC_1h CMI for PE3 −0.00631).
8. **Post-hoc tests T5, T5b, T6 and confirmatory T7 were added.** They are labelled throughout and kept out of the pre-registered verdicts.
9. **T3 was completed with a parallel driver** (`t3b_parallel.py`, 2026-11-30) for NQ_L1h (both H) and for H = 5 of NQ_L5m and NQ_L15m.
   - It makes the same draws from the same generator in the same order and sends each null to a worker with the seed the sequential run would have used. It is not a change of method.
   - Identity was checked on ES_1h (finished by `t3_mi.py`): max |diff| = 0 over all numeric columns (`out/t3b_check_ES_1h.log`).
   - For NQ_L5m and NQ_L15m, the H = 20 rows written by `t3_mi.py` were kept; the driver replayed their draws and asserted that the replayed point estimates equal the stored ones (|diff| < 10⁻¹²) before writing H = 5.
10. **`t4c_q2_extra.py`, `t4f_doc_tables.py` and `t4g_q2_completion_checks.py` were written after T3 had been seen.** They only aggregate T3's outputs (counts, medians, a binomial tail, rank differences, table formatting). T4g applies the "informative" rule exactly as registered and adds the per-feature IS/OOS ranks that the registration asks to be reported. Q2 has no pass/fail, so this changes no verdict.
11. **Three post-hoc checks were added after T3 had been seen**, all descriptive and labelled in §7.3:
    - T1f, a power simulation of KSG MI vs Spearman;
    - T4d, a Spearman test with an exact circular-shift null on the T3 rows;
    - T4e, an oracle information ceiling for |R_H|.
    They explain the Q2 result. They do not alter any pre-registered verdict.

### 9.2 Corrections to the interrupted draft
- **Source access.** Several sources had been tagged "opened" without that being verifiable in this session. Every source tag in §10 now reflects what was actually seen in this session.
- **Tie attribution.** The phrase about equal values leading to false conclusions is the title of Zunino et al. 2017 [S28], not of Traversaro et al.
- **Runge 2018** was upgraded from abstract to passage. Its scheme includes the point itself, which the draft did not state.
- **PE brute-force check.** The draft claimed one without a script. T1d now supplies it.
- **Thinned OOS sizes** are corrected (§3 E).
- **Module reference:** "Module 18 displacement" was corrected to Module 09.
- **SampEn decision** changed from RESEARCH-ONLY to EXCLUDE after T6/T7.
- **§7.2-7.3 rebuilt on complete data (this session).** The previous version of this file was written while the NQ_L5m and NQ_L15m H = 5 runs were still going. Its H = 5 columns used 9 datasets, and `out/summary.txt` and `out/t3_all.csv` predated even the NQ_L1h run. All aggregates were re-run after the last T3 output was written. What changed:
  - **Q2 "informative" rule:** "none" became **five volatility features at H = 5 for |R_H|** (and six scale features for signed R_H). The H = 20 result ("none") and the direction result are unchanged.
  - Totals and medians: 220 entropy MI tests (was 200), 66 CMI tests (was 60), H = 5 null SD 0.015 (was 0.016), Kendall τ for |R_H| at H = 5 +0.69 (was +0.59). D1 rank detections at H = 5: 17 (was 12), and the concentration statement is corrected (three ES_1h detections are volatility features, not reversal features). Signed-R rank detections at H = 5: 20 (the earlier text said "null rate").
  - Binned-MI bias: the pooled medians (+0.075 / +0.9 nats) depended on which datasets were present. They are replaced by the per-n comparison with the (K − 1)²/(2n) formula.
  - ser120: MI detects the asymmetry three times (was "once").
  - No entropy conclusion changed: entropy MI and CMI remain at the null rate.
- **Unverified sources dropped.** Claims that rested on sources not re-verifiable here were removed or marked: the SampEn undefined-rate figure, an LZ tutorial, and two PE reviews.

### 9.3 Limitations
- **Bars only.** No tick or order-flow entropy was tested. The one positive order-flow result [S32] remains untested on project data.
- **Short CME samples.** The F3/F4 test segments are 2-5 months. The 1h CME thinned MI sets have 113 points (power is low there).
- **Overlapping families.** NQ appears in F2 (2022-2025) and in the T7 holdout (2026, disjoint). ES, YM and RTY share periods. The "4 families" are not 4 independent markets.
- **Linear and one boosted model only.** A nonlinear model could extract more from entropy features. The fixed GBM check found nothing (§7.1).
- **No costs.** Every improvement is statistical. Economic value would need the forward-volatility forecast to change a decision (stop width, target reachability) in a cost-aware backtest.
- **Robust-scale feature evidence.** It is post-hoc on 11 datasets plus one holdout dataset (PARTIAL). It is not yet confirmed at H = 20.
- **The pre-registered Q2 threshold is power-limited at H = 20.**
  - "p < 0.01 in ≥ 6 of 11 datasets" with KSG on thinned samples of 113-4,183 points is out of reach even for features with Spearman ≈ 0.3 (§7.3), so H = 20 reports "none".
  - At H = 5 (453-16,732 points) five volatility features reach it. Their detections come almost entirely from the larger sets.
  - The threshold is reported as registered. The rank-test counts are given beside it, labelled post-hoc.
- **MI and CMI are on |R_H|, not on forward RV.** Model-free MI with the M2 target (forward RV) was not pre-registered and is computed only for lpark20 and the oracle (T4e). A full CMI audit against forward RV is the natural next study.

### 9.4 Reproducibility
- Python venv: `scratchpad/venv_K2_information_theory` (numpy, scipy, pandas, scikit-learn 1.9.1, numba).
- Order of runs:
  1. `build_features.py`;
  2. `t1*.py`;
  3. `t2_incremental.py <ds>`;
  4. `t3_mi.py <ds>`, or the identical-output parallel form `t3b_parallel.py <ds> [--workers N]`;
  5. after **all** T3 outputs exist: `t4_summary.py` (verdicts, `out/summary.txt`), `t4b_markdown.py` (`out/t4b_tables.md`), `t4c_q2_extra.py` (`out/t4c_q2_extra.txt`), `t4d_rank_shiftnull.py`, `t4e_oracle.py`, `t4f_doc_tables.py` (`out/t4f_doc_tables.md`, the §7.2-7.3 tables, pasted between the `t4f` markers) and `t4g_q2_completion_checks.py` (`out/t4g_q2_completion.txt`);
  6. `t5*.py`, `t6*.py`, `t7*.py`;
  7. R10 red-team checks (independent; they do not change any result above): `r10/r10_lookahead_attribution.py`, `r10/r10_math_checks.py`, `r10/r10_ceiling_markov.py` (outputs `out/r10_*.txt`, `out/r10_ceiling_markov.csv`).
- Seeds are fixed by dataset and label (crc32). Results are deterministic, as shown by the re-run match in 9.1(7).
- Runtimes on a shared 4-core machine, from the logs in `out/`:
  - `t3_mi.py` takes about 1-1.5 min per 1h CME dataset (both H), 8 min for BTC_4h, and 20 min for NQ_L5m at H = 20 alone.
  - The parallel driver (3 workers) took 39 min for NQ_L5m at H = 5 and 27 min for NQ_L15m at H = 5.
  - Everything else takes seconds to minutes.

---

## 10. Sources

Access tags refer to this session (§1). Internal sources are project files read this session.

| # | Source | Type | Access | Used for |
|---|---|---|---|---|
| S1 | Shannon, C. E. (1948). A mathematical theory of communication. Bell Syst. Tech. J. 27:379-423, 623-656 | PR | not opened | entropy, MI, Gaussian channel; identities verified numerically (T1, T1b) |
| S2 | Cover, T. M. & Thomas, J. A. Elements of Information Theory (Wiley) | ED (textbook) | not opened | standard identities; verified numerically |
| S3 | Miller, G. (1955). Note on the bias of information estimates | PR | not opened | Miller-Madow correction; bias verified numerically (T1 §1) |
| S4 | Meyer, P. E., Lafitte, F. & Bontempi, G. (2008). minet: an R/Bioconductor package for inferring large transcriptional networks using mutual information. BMC Bioinformatics 9:461 | PR | passage | MM formula; "reduces the bias without changing variance" |
| S5 | Grassberger, P. (2003). Entropy estimates from insufficient samplings. arXiv physics/0307138 | PH (preprint) | abstract | digamma estimator; bias checked numerically (T1 §1) |
| S6 | Hausser, J. & Strimmer, K. (2009). Entropy inference and the James-Stein estimator. JMLR 10 (arXiv 0811.3579) | PR | abstract | shrinkage estimator |
| S7 | Wu, Y. & Yang, P. (2016). Minimax rates of entropy estimation on large alphabets via best polynomial approximation. IEEE Trans. IT (arXiv 1407.0381) | PR | abstract | no consistent estimator below n ≈ K/ln K |
| S9 | Calcagnile, L. M., Corsi, F. & Marmi, S. (2016). Entropy and efficiency of the ETF market. arXiv 1609.04199 | PH (preprint; later publication not checked) | abstract (re-opened by R10) | 62/18/20% decomposition (averages, shares of total regularity of the symbolised series); low entropy ↔ high relative tick size |
| S10 | Shternshis, A., Mazzarisi, P. & Marmi, S. (2022). Efficiency of the Moscow Stock Exchange before 2022. Entropy 24:1184 | PR | abstract (opened by R10) | context only: Shannon entropy of returns filtered for volatility and price staleness, as an efficiency measure |
| S11 | Shternshis, A. & Marmi, S. (2023). Price predictability at ultra-high frequency: entropy-based randomness test. arXiv 2312.16637 | PH (preprint) | abstract | entropy-based predictability test; predictable days = high activity |
| S12 | Kraskov, A., Stögbauer, H. & Grassberger, P. (2004). Estimating mutual information. Phys. Rev. E 69:066138 (arXiv cond-mat/0305641) | PR | passage | KSG I⁽¹⁾ (eq. 8), maximum norm, strict counts |
| S13 | Ross, B. C. (2014). Mutual information between discrete and continuous data sets. PLoS ONE 9:e87357 | PR | abstract and passage | discrete-continuous MI |
| S14 | Frenzel, S. & Pompe, B. (2007). Partial mutual information for coupling analysis of multivariate time series. Phys. Rev. Lett. 99:204101 | PR | not opened | CMI form; verified numerically (T1 §9) |
| S15 | Runge, J. (2018). Conditional independence testing based on a nearest-neighbor estimator of conditional mutual information. AISTATS (arXiv 1709.01447) | PR | passage | local permutation (Algorithm 1) |
| S16 | Zan, L., Meynaoui, A., Assaad, C. K., Devijver, E. & Gaussier, E. (2022). A conditional mutual information estimator for mixed data and an associated conditional independence test. Entropy 24:1234 | PR | passage | "permutations are drawn with replacement" |
| S17 | Holmes, C. M. & Nemenman, I. (2019). Estimation of mutual information for real-valued data with error bars and controlled bias. Phys. Rev. E (arXiv 1903.09280) | PR | abstract | no universally good MI estimator |
| S18 | scikit-learn 1.9.1, `sklearn/feature_selection/_mutual_info.py` | OD (source) | read locally | `n_neighbors=3`, 1e-10 noise, `max(0, mi)` clipping |
| S19 | Kelly, J. L. (1956). A new interpretation of information rate. Bell Syst. Tech. J. 35:917-926 | PR | bib | growth = information; re-derived (T1 §10) |
| S20 | Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. JASA 102:359-378 | PR | not opened (cited by the internal atlas) | proper scores |
| S21 | Kullback, S. & Leibler, R. A. (1951). On information and sufficiency. Ann. Math. Stat. 22:79-86 | PR | not opened | KL divergence |
| S22 | Bandt, C. & Pompe, B. (2002). Permutation entropy: a natural complexity measure for time series. Phys. Rev. Lett. 88:174102 | PR | bib (cited in S25, S26) | PE definition |
| S23 | Richman, J. S. & Moorman, J. R. (2000). Physiological time-series analysis using approximate entropy and sample entropy. Am. J. Physiol. 278:H2039 | PR | not opened | SampEn definition; implementation checked by brute force (T1d) |
| S24 | Lempel, A. & Ziv, J. (1976). On the complexity of finite sequences. IEEE Trans. IT 22:75-81; Kaspar, F. & Schuster, H. G. (1987). Phys. Rev. A 36:842 | PR | not opened | LZ76; checked by brute force (T1d) |
| S25 | Sigaki, H. Y. D., Perc, M. & Ribeiro, H. V. (2019). Clustering patterns in efficiency and the coming-of-age of the cryptocurrency market. Sci. Rep. (arXiv 1901.04967) | PR | passage | d = 4, 500-day windows, 95% shuffled band; d! ≪ n |
| S26 | Pessa, A. A. B. & Ribeiro, H. V. (2021). ordpy: a Python package for data analysis with permutation entropy and ordinal network methods. Chaos 31:063110 (arXiv 2102.06786) | PR | passage | m! ≪ N, 5·m! ≤ N; reference list (S27, S28) |
| S27 | Zunino, L., Zanin, M., Tabak, B. M., Pérez, D. G. & Rosso, O. A. (2010). Complexity-entropy causality plane: a useful approach to quantify the stock market inefficiency. Physica A 389:1891-1901 | PR | bib (in S26) | market-efficiency use of PE |
| S28 | Zunino, L., Olivares, F., Scholkmann, F. & Rosso, O. A. (2017). Permutation entropy based time series analysis: equalities in the input signal can lead to false conclusions. Phys. Lett. A 381:1883-1892 | PR | bib (in S26) | ties |
| S29 | Traversaro, F., Risk, M., Rosso, O. & Redelico, F. (2017). An empirical evaluation of alternative methods of estimation for permutation entropy in time series with tied values. arXiv 1707.01517 | PH (preprint) | abstract | tie-handling review |
| S30 | Garland, J., James, R. & Bradley, E. (2014). Model-free quantification of time-series predictability. Phys. Rev. E (arXiv 1404.6823) | PR | abstract | weighted PE as predictability heuristic |
| S31 | Estevez-Rams, E. et al. (2013). On the non-randomness of maximum Lempel-Ziv complexity sequences of finite size. arXiv 1311.0546 | PH (preprint) | abstract | finite-size LZ normalisation |
| S32 | Singha, M. (2025). Hidden order in trades predicts the size of price moves. arXiv 2512.15720 | PH (preprint) | abstract | order-flow entropy → size, not direction; 36 days, 1 instrument |
| S33 | Pele, D. T. & Mazurencu-Marinescu-Pele, M. (2019). Using high-frequency entropy to forecast Bitcoin's daily value at risk. Entropy 21:102 | PR | abstract | entropy as a risk / scale variable |
| S34 | Olbryś, J. & Majewska, E. (2022). Regularity in stock market indices within turbulence periods: the sample entropy approach. Entropy 24:921 | PR | abstract | SampEn falls in turbulence (mechanism in §5 C) |
| S35 | Datta, R. P. (2023). Leveraging sample entropy for enhanced volatility measurement and prediction in international oil price returns. arXiv 2312.12788 | PH (preprint) | abstract | SampEn as volatility predictor |
| S36 | Pincus, S. & Kalman, R. E. (2004). Irregularity, volatility, risk, and financial market time series. PNAS 101:13709 | PR | abstract (truncated) | ApEn in finance (context) |
| S37 | Azami, H., Fernández, A. & Escudero, J. (2017). Refined multiscale fuzzy entropy based on standard deviation for biomedical signal analysis. Med. Biol. Eng. Comput. 55 | PR | passage | SampEn length guidance (≥ 10^m, preferably 30^m) |
| S38 | Kaufman, P. J. efficiency ratio (trading-systems literature) | ED | via internal study | ER definition |
| S39 | Barndorff-Nielsen, O. E. & Shephard, N. (2004). Power and bipower variation with stochastic volatility and jumps. J. Financial Econometrics 2:1-37 | PR | not opened | bipower definition (standard) |
| S40 | Chin, W. C., Lee, M. C. & Yap, G. L. C. (2016). Heterogeneous autoregressive model with structural break using nearest neighbor truncation volatility estimators for DAX. SpringerPlus 5 | PR | abstract | MinRV/MedRV improve HAR forecasts |
| S41 | Barunik, J., Krehlik, T. & Vacha, L. (2012). Modeling and forecasting exchange rate volatility in time-frequency domain. arXiv 1204.1452 | PH (preprint; later published) | abstract | separating jump variation matters for forecasting |

(S8 from the draft, Chen et al. 2018 on second-order MM terms, was dropped as not re-verified.)

**Internal sources** (project files, read this session):
- `dev-notes/brief/APEX_INFINITY_SPEC.md`: Part I 1.3, Part V 8.8, 10.2, Part XIII, Part XXIII 31.1, Part XXVII.
- `scratchpad/brief/study/quant_regime.final.md`: ER noise floor and ER persistence.
- `apex/MARKET_KNOWLEDGE_BASE/09_volatility.md`: robust z of true range with `ta.median`.
- `apex/APEX_KNOWLEDGE_BASE/17_TIME_SERIES/TIME_SERIES.md` (K1): lag-1 return ACF within ±0.042 (re-read by R10; the earlier draft said ±0.045).
- Local Pine v6 mirror `docsrc/jabez4jc_pinescriptv6/`: `reference/INDEX.md` and `writing_scripts/limitations.md`.

---

## Red-team review (R10)

**Reviewer:** R10, independent red team, 2026-12-10. **Verdict: pass with fixes.**
- The pre-registered results reproduce bit for bit, and there is no lookahead beyond a negligible full-sample constant.
- The main conclusions stand:
  - complexity measures carry no OOS information;
  - SampEn's small M2 increment is a distribution-shape effect;
  - MI with a signed return is not directional evidence;
  - rank tests are the more powerful screen for monotone effects.
- The fixes below correct one false statement (log-loss increments as a lower bound on conditional MI), a few overclaims, and several numbers.

**New red-team code** (in `apex/validation/python/kb/K2_information_theory/r10/`; it writes to `out/r10_*`; nothing in the author's `out/` files was changed):
- `r10_lookahead_attribution.py`: the T1d perturbation test, broken down by feature, then repeated with the log floor frozen.
- `r10_math_checks.py`: independent re-derivations of the PE3 deficit, the log-ratio variance, the Kelly and IC conversions, the SampEn constant, ER, the binned-MI bias, the log-loss counter-example, and the minimum p of the exact shift test.
- `r10_ceiling_markov.py`: tests the Markov assumption behind the T4e ceiling.

### Changes made in this file
1. **§4 C, §4 D, §8: log-loss increments are not a lower bound on conditional MI.**
   - The earlier text said "−Δ(log-loss) out of sample is a lower bound on the conditional MI". That is false.
   - The incremental gain estimates I(X;Y|Z) + (KL_base − KL_aug).
   - Counter-example: X = Z² added to a linear-logistic base gains +0.039 nats/obs OOS (SD 0.0017 over 50 reps) with I(X;Y|Z) = 0.
   - Reworded. Added that part of an increment can be repair of the baseline's functional form, which is consistent with T6.
2. **§4 C: "Log-loss is the only strictly proper local score" is now qualified.**
   - Uniqueness holds for more than two outcomes. The classical theorem (Bernardo 1979) was not opened, so it is marked unverified.
   - For binary outcomes every score is trivially local.
3. **§0, §5 D: the φ needed for a 2-SD PE3 deficit is ≈ 0.62, not 0.57.**
   - 0.62 comes from the exact formula P_mono = ½ − arcsin((1−φ)/2)/π. The quadratic approximation, which gives 0.57, overstates the deficit at large φ.
   - The conclusion is strengthened.
4. **§0, §5 D, header, §10: the K1 bound is ±0.042, not ±0.045.** K1 now reports max |ρ₁| 0.042 (RTY 1h). At φ = 0.042 the PE3 deficit is 0.011 SD (was 0.013 at 0.045).
5. **§0, §5 E: "distributed exactly like" and "indistinguishable from" iid PE3 are softened to "close to".**
   - Only means and SDs were compared, with no distribution test.
   - Per-dataset SDs range from 0.83× (YM_1h) to 1.39× (RTY_1h) the iid SD.
6. **§7.3 T4e, §0: the variance of ln(|R_H|/RV_H) is now compared with the exact finite-H Gaussian values, 1.11 (H = 5) and 1.21 (H = 20).**
   - The exact values are ¼[ψ₁(½) − ψ₁(H/2)]. The earlier comparison used π²/8 = 1.23, which is only the H → ∞ limit. R10 simulated 1.118 and 1.199.
   - The Markov assumption behind the "ceiling" is now stated and tested. Features vs ln(|R_H|/RV_H):
     - H = 5: 7 of 308 detections against 3.1 expected (max |ρ| 0.10, BTC_4h);
     - H = 20: 1 of 308.
   - The ceiling is approximately valid.
7. **§7.3 T4d: the H = 20 rank-test advantage is understated.**
   - At n = 113 the exact shift null has 91 admissible shifts, so its smallest p is 1/92 = 0.011. On the three CME 1h sets the rank test cannot reach p < 0.01.
   - Independence caveats were added to the two "detections vs expected" statements: the binomial tail of 0.07, and the 17 vs 3.1 count.
8. **§3 D, binned-MI bias derivation.**
   - With equal-frequency bins the marginal entropies carry no bias (fixed counts; R10 check: Ĥ(X) − ln K = 0.0000).
   - The (K−1)²/(2n) result then follows from the G-test. R10 simulated 0.0416 against the theoretical 0.0405 (K = 10, n = 1000).
9. **§7.0, §9.1(5): the log-floor effect is of order 10⁻⁴ SD, not "≤ 4×10⁻⁵ SD".**
   - R10's per-feature re-run found at most 1.8×10⁻⁴ SD (lrv5, vratio). T1d itself reports only an absolute 1.18×10⁻⁴.
   - With the floor frozen the effect is exactly 0, so the floor is the only route of future data into past features.
   - Also declared: the same floor in lmad20/120 (T6, T7), and a second full-sample constant in `itlib.tod_feature` (10⁻² × median non-zero |r| inside ln|r|). Both are negligible.
10. **§0 items 3 and 5, §5 J, §7.4, §8: robust scale vs SampEn.**
    - "Better than SampEn" is now limited to H = 5.
    - At H = 20, T6 gives robust scale 2 significant families against SampEn's 3, and the non-nested comparison F is significant in 2 of 11 datasets.
    - On the T7 holdout at H = 20:
      - SampEn alone was significant (−1.47%, CI excluding 0);
      - robust scale alone was not;
      - F (mad vs SampEn) was −0.38% with a CI including 0.
    - The T7 F row, present in `out/t7_confirm.txt` but omitted from the table, has been added: M2 −1.47% [excl. 0] / −0.38% [incl. 0]; M1 −0.22% / +0.06% [both incl. 0]. Missing CI labels on row D were also added.
    - SampEn stays EXCLUDE from the indicator, because nothing significant remains beyond robust scale (C rows, R2 true) and it is O(W²). It is kept as an offline comparator for the H ≥ 20 replication.
11. **§2 C: Calcagnile et al.'s 62/18/20% are now described as averages, as shares of the total regularity of the symbolised series.**
12. **§3 D: "a CMI of 0.011 nats is an IC of about 0.15, far above anything a bar feature achieves" is corrected.**
    - It is a *partial* correlation given the baseline.
    - Unconditional Spearman reaches +0.31 (lpark20 with |R_H|).
    - 0.011 nats is above every |R_H| / M1 increment measured here, and similar to the largest forward-RV increments (0.012-0.014 nats).
13. **§7.2: "OOS" for model-free MI is defined** as "measured on the later 40% test segment"; only `tod` is estimated on training rows.
14. **§4 C: the Kelly = MI identity now states its assumptions** (fair-coin outcome, symmetric accuracy).
15. **§8 Pine snippet: a parity note was added.**
    - Offline, lmad uses a 10⁻³ × full-sample floor and pandas' even-length median (the mean of the two middle values).
    - Pine uses 10⁻¹⁰. The even-length convention of `ta.median` is not documented in the v6 mirror (unverified).
16. **§2 J, §8: the binned-return-entropy exclusion is labelled "derived, not tested on project data".**
17. **§10, sources:**
    - S10's title was added: "Efficiency of the Moscow Stock Exchange before 2022", abstract opened by R10.
    - S9's description was qualified, and its later publication status is marked "not checked".
18. **§9.4: the R10 scripts were added to the run list.**

### What R10 reproduced
- **Pre-registration hashes:** `PREREG.md` (5f7888…2ace), the T6 rule (a9502168…) and the T7 hypotheses (25beda6f…) all match the current files.
- **Full re-runs from scratch on a copy of the folder, all bit-identical to the author's outputs** (max |diff| 0, including bootstrap CIs and fitted coefficients):
  - `build_features.py` (ES_1h, YM_5m);
  - `t2_incremental.py` (ES_1h, YM_5m, BTC_4h, RTY_1h);
  - `t3_mi.py` (ES_1h, YM_1h: MI and CMI CSVs);
  - `t4_summary.py`, `t4d`, `t4e`, `t4f`, `t4g`;
  - `t6_posthoc_robust.py`, `t7_confirm_holdout.py`.
- The tables between the `t4f` markers equal `out/t4f_doc_tables.md`.
- **Every cell of the §7.1 verdict table** matches `out/summary.txt`. Also matching:
  - the per-dataset M2 H = 5 numbers;
  - the SampEn coefficient, positive in 44 of 44 fits;
  - the D1 deteriorations (BTC_4h both H, RTY_1h H = 20).
- **Narrative numbers matched their `out/` files:**
  - T1-T1f, T5, T5b, T4d, T4e and T4g. Examples: detections 72/22, 118/51, 26/54, 4/20; 17 D1 rank detections (13 reversal, 3 ES_1h volatility, 1 BTC_1h LZ); ser120 negative in 22 of 22; the binned-bias table; the informative-rule table; the Kendall τ values;
  - data QC: zero-return share 0.1-4.2%; PE3 means 0.9891-0.9919 and SDs 0.0056-0.0095; ties < 0.3%.
- **Independent re-derivations** (`out/r10_math_checks.txt`):
  - the Kelly table (0.000200, 0.000800, 0.005008, 0.020136);
  - IC → MI (0.00045, 0.00125, 0.00503) and ρ_I(0.001 nats) = 0.0447;
  - 0.0005 nats ↔ 51.58% accuracy;
  - squared-error → nats (0.6% → 0.0030, 2.4% → 0.0121);
  - SampEn iid constant 2.1851;
  - E[ER20] 0.2244. P(ER20 ≥ 0.4) came out at 0.155, against the 0.158 here and the study's 0.157: immaterial;
  - PE3 deficit 0.0424φ² for small φ;
  - the binned-MI bias.
- **Lookahead:** perturbing all bars after t moves no feature at t once the full-sample floor is frozen.
  - Targets use only bars after t. Splits are chronological with an H-bar embargo. `tod` and the M1 median threshold are estimated on training rows.
  - No leakage found.
- **Sources opened by R10 (abstract or passage):**
  - S7, S9, S10, S11, S17, S29, S30, S31, S32, S34, S35, S41;
  - S15 (passage: the neighbourhood includes the point itself; drawn approximately without replacement);
  - S25 (passage: d = 4, 500-day windows, 95% shuffled band, d! ≪ n);
  - S26 (passage: d! ≪ N; the less common 5·d! ≤ N).
  - Each supports the use made of it here.
- **Pine v6 mirror:**
  - `ta.median` (ignores na), `ta.percentile_nearest_rank`, `math.sum`, `ta.change` and `array.new_int` exist;
  - the 500 ms per-bar loop limit is in `limitations.md`.
- **Internal sources:**
  - `09_volatility.md` uses `ta.median` over 100 bars;
  - the ER figures match `quant_regime.final.md`.

### Residual concerns (not fixed here)
1. **Model-free MI and CMI are measured on |R_H|, not on forward RV.** The T4e ceiling is approximate (see 6 above). A CMI audit against forward RV, the target where the only positive result lives, was not run.
2. **The robust-scale feature rests on post-hoc evidence plus one PARTIAL holdout.**
   - At H = 20 the holdout favours SampEn alone over robust scale alone, although the two are not separated.
   - The next replication should be pre-registered, use forward RV with both squared error and QLIKE, and include a richer volatility baseline (e.g. log-HAR).
   - Part of the M2 increment may be repair of the RMS-only baseline rather than new information.
3. **Conditional entropy rate and binned return entropy were not tested.**
   - The conditional entropy rate of standardised symbols is designed (§2 I) but not run.
   - The "volatility proxy" exclusion of binned return entropy is derived, not tested.
   - Spec §8.8 asks for incremental tests of conditional entropy, and only complexity measures were tested on data.
4. **Pine parity of lmad is unverified:**
   - the floor constant;
   - the even-length median convention;
   - the zero-median guard.
   The SampEn and LZ Pine runtimes are unmeasured, which is moot since both are excluded.
5. **Families overlap:** NQ appears in F2 and in the T7 holdout, and ES, YM and RTY share periods. BH over 528 dependent tests is approximate, and the binomial tails assume independence.
6. **Several sources remain unopened and are carried as such:**
   - S1-S3, S14, S20, S21, S23, S24, S39;
   - Bernardo 1979, cited by R10 for the locality theorem.
   S9's publication status was not checked.
7. **Full-sample floors should not be carried into production replications.** The log floor and the `tod` floor are negligible here, but any production replication should use causal or fixed constants.
