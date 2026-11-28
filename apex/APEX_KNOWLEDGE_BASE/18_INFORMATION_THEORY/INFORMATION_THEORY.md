# 18 · Information theory for APEX: entropy, mutual information, cross-entropy, surprise, complexity and signal-to-noise

**Key:** K2_information_theory. **Role:** R5b information-theory researcher. **Spec scope:** APEX ∞ Part V §8.8 (Shannon entropy, conditional entropy, mutual information, information gain, cross-entropy, surprise, complexity, signal-to-noise ratio).

**Status:** complete, 2026-11-28.

**Code and outputs:** `apex/validation/python/kb/K2_information_theory/`
- `PREREG.md`: frozen pre-registration. Its SHA-256 and UTC timestamp are in `out/prereg.sha256`: `5f788880…2ace`, 2026-11-28T06:22:50Z. They were written before any market outcome was computed.
- `itlib.py`: estimators and causal features.
- Test scripts:
  - `t1_estimator_checks.py`, `t1b_ordinal_theory.py`: the maths;
  - `t2_incremental.py`: Q1, incremental out-of-sample loss;
  - `t3_mi.py`: Q1-MI and Q2;
  - `t4_summary.py`: verdicts;
  - `t5_posthoc_sampen.py`, `t5b_posthoc_shape.py`: post-hoc, labelled as such.
- Every number in this document comes from a file in `out/`.

**Builds on (not repeated here):**
- `quant_regime.final.md` (study): the ER20 noise floor; rolling Hurst and variance-ratio estimates are noise at chartable windows.
- `apex/research/experiments/E9_momentum_factors.md`: the momentum feature definitions and the loader conventions reused here.
- `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md`: proper scores, block bootstrap, multiple testing.

---

## 0. Bottom line

{{BOTTOM_LINE}}

---

## 1. How to read this document

**Evidence levels (spec Part I §1.3).** Every concept below carries a tag:
- **L1** observed data (OHLCV);
- **L2** a mathematical transform of L1, such as an entropy estimate or an MI estimate;
- **L3** an objectively defined event, such as "PE3 below its 5th percentile";
- **L4** a model interpretation, such as "the forecast of forward volatility";
- **L5** a discretionary hypothesis, such as "low entropy reveals informed or manipulative trading". L5 is never presented as fact.

**Source types:**
- **[PR]** peer-reviewed;
- **[OD]** official documentation;
- **[ED]** educational or tutorial;
- **[PH]** practitioner hypothesis or unreviewed preprint.

**Access tags:**
- **opened**: I read the full text or passages through the research index in this session;
- **abstract**: only the abstract or metadata was seen;
- **not opened**: cited because it is standard. Its content is either verified numerically here or marked unverified.

**Claim tags:**
- **[T-here]**: tested on the project's market data in this study, with the result reported;
- **[D+N]**: derived analytically here and checked by simulation;
- **[lit]**: taken from a source as stated;
- **[not tested here]**.

**Units.** Natural logarithms throughout, so information is in **nats**: 1 nat = 1/ln 2 ≈ 1.443 bits. Normalised entropies (PE, LZ) are dimensionless in [0, 1] (LZ can exceed 1 at finite n, see §5).

---

## 2. Topic A: Shannon entropy, joint entropy and conditional entropy

### A. Concept
- **Entropy:** H(X) = −Σ p(x) ln p(x). It is the expected surprise of a discrete random variable, and the minimum mean code length (in nats) needed to describe draws of X.
- **Joint entropy:** H(X,Y). **Conditional entropy:** H(Y|X) = H(X,Y) − H(X) = Σ_x p(x) H(Y|X=x), the remaining uncertainty about Y once X is known.
- Evidence level: an entropy *estimate* from bars is **L2**. Calling a market "random", "efficient" or "orderly" because of that estimate is **L4**. Calling it "manipulated" or "accumulating" is **L5**.

### B. Foundation
- Shannon 1948 (Bell System Technical Journal 27:379) [PR, not opened; the DOI was seen in a reference list]. The axioms, the chain rule and H(Y|X) ≤ H(Y) are textbook identities [not opened, e.g. Cover & Thomas]. Each identity used here is checked numerically in T1.
- Finance adopted it for "informational efficiency" studies:
  - Calcagnile, Corsi & Marmi 2016 [PH preprint, opened];
  - Shternshis, Mazzarisi & Marmi 2022, Entropy 24:1184 [PR, abstract];
  - Shternshis & Marmi 2023, arXiv 2312.16637 [PH, abstract].

### C. Mechanism (why it might matter)
- If returns symbolised into a few states (up/flat/down) had entropy well below the maximum, then past symbols would constrain future ones. That is, H(next | past) < H(next), and some predictability would exist.
- That is the only route by which entropy can carry forecasting value: through **conditional** entropy (entropy rate), not through the marginal entropy of the return distribution.
- Two traps follow.
  1. **Differential entropy measures scale.** For a continuous return density, h = ½ ln(2πeσ²) for a Gaussian. Doubling σ adds ln 2 = 0.693 nats whatever the predictability [D+N, T1 §10]. A "rolling entropy of returns" computed with fixed-width bins is therefore mostly a **volatility estimator in disguise**. With quantile bins it is constant by construction.
  2. **Apparent regularity has mundane causes.** In symbolised high-frequency returns, regularity comes mostly from volatility clustering, the intraday pattern and microstructure (tick size, bid-ask bounce). Calcagnile et al. (2016) [opened] attribute, for 55 NYSE ETFs:
     - about **62%** of the entropy gain from whitening to volatility standardisation;
     - **18%** to the intraday pattern;
     - **20%** to ARMA microstructure.
     They also find "a strong relationship between low entropy and high relative tick size" [lit].

### D. Mathematics

| Quantity | Formula | Range and dimensions | Edge cases |
|---|---|---|---|
| Entropy | H(X) = −Σ_k p_k ln p_k | [0, ln K] nats; maximal for the uniform distribution | 0·ln 0 := 0; K is the number of *possible* states, not the observed ones |
| Normalised entropy | H/ln K | [0, 1] | undefined for K = 1 |
| Joint / conditional | H(X,Y), H(Y\|X) = H(X,Y) − H(X) | 0 ≤ H(Y\|X) ≤ H(Y) | equality on the right iff X ⊥ Y |
| Chain rule | H(X₁..X_n) = Σ H(X_i\|X₁..X_{i−1}) | | |
| Entropy rate | h = lim H(X_n\|X_{n−1},…) | ≤ H(X) | iid ⇒ h = H(X) |
| Differential entropy | h(X) = −∫ f ln f | can be negative; **not invariant** to rescaling: h(aX) = h(X) + ln\|a\| | Gaussian: ½ ln(2πeσ²) |

**Estimating H from n counts over K bins (the crux).** All formulas below were checked by simulation in T1 §1 [D+N].
- **Plug-in (maximum likelihood):** Ĥ = −Σ (n_k/n) ln(n_k/n). It is **biased low**: E Ĥ − H = −(K−1)/(2n) + O(n⁻²).
  - Simulated, K = 6, n = 118 (one PE3 window): bias −0.0215 vs the theory −0.0212.
  - K = 24, n = 30: −0.450 vs the first-order −0.383. The higher-order terms matter when n is not ≫ K.
- **Miller-Madow (MM):** Ĥ_MM = Ĥ + (K_obs − 1)/(2n), with K_obs the number of non-empty bins.
  - Bias at K = 6, n = 118: −0.0005. At K = 24, n = 30 it is still −0.180, because K_obs < K.
  - The correction "reduces the bias without changing the variance" (Meyer, Lafitte & Bontempi 2008, BMC Bioinformatics 9:461 [PR, passage opened]).
  - A second-order MM bias term is given by Chen et al. 2018, Entropy 20:371 [PR, passage].
- **Grassberger (2003) digamma estimator** [not opened; implemented from the formula]: bias +0.0040 (K = 6, n = 118), −0.0026 (K = 24, n = 30). This is the best of the four estimators when n ≈ K.
- **James-Stein shrinkage toward uniform** (Hausser & Strimmer 2009, arXiv 0811.3579 [PR (JMLR), abstract]):
  - bias −0.0025 (K = 6, n = 118);
  - on a non-uniform p it has a *positive* bias (+0.012 at n = 118), because it shrinks toward the maximum.
  - Its RMSE is similar to MM (0.063 vs 0.060).
- **Limits.**
  - No estimator is consistent if n grows more slowly than about K/ln K (Wu & Yang, arXiv 1407.0381 [PR (IEEE TIT), abstract]).
  - "Universally good estimators provably do not exist" for MI (Holmes & Nemenman 2019, arXiv 1903.09280 [PR, abstract]).
  - Practical rule for APEX: never compare raw plug-in entropies computed on different n or different K.

### E. Data
- L1 closes (and highs, lows, volumes for derived variants).
- Symbolisation choices dominate the result:
  - sign (2 symbols);
  - tertiles (3 symbols);
  - ordinal patterns (m! symbols, §5);
  - fixed-width bins (do not use: this is a volatility proxy).
- Ties and zero returns are a data property, not a market property. Zero-return shares in the project data range from **0.1% (BTC_4h) to 4.2% (ES_5m)** [T-here, `out/data_qc.json`].

### F. Implementation
- **Pine v6:**
  - Counts over a rolling window can be kept in an `array.new_int()` and updated in O(1) per bar: add the newest symbol, remove the one leaving the window.
  - Entropy is then a loop over K ≤ 24 cells with `math.log`. Both functions exist in the v6 reference (checked in the local reference mirror).
  - Cost is trivial (K ≤ 24 operations per bar). No repaint issue if it is computed on confirmed bars only.
- **Offline:** `itlib.h_plugin`, `h_mm`, `h_grassberger`, `h_shrink`.

### G. Reliability
- Sampling SD at n = 118, K = 6, uniform: 0.0135 nats, i.e. 0.0075 in normalised units.
- That is the same size as the entire cross-sectional spread of rolling PE3 values observed in the market data (SD 0.0056-0.0095, §5). See §5 G.

### H. Failure
- Mixing n or K across windows or instruments.
- Fixed-width bins (the result is volatility).
- Unadjusted tick discreteness (§5 H).
- Reading "high entropy" as bullish, bearish or random. High entropy only says the chosen symbolisation shows no regularity at the chosen order. Spec §8.8 forbids the automatic interpretation; this document never makes it.

### I. Validation
- Entropy enters the tests only through PE, SampEn and LZ (§5, §7).
- An entropy-rate test on sign or tertile symbols is **not tested here**. Calcagnile et al. (2016) show it mostly re-measures volatility unless returns are first standardised.

### J. APEX integration
- No standalone "entropy" feature. Raw rolling entropy of the return distribution is **EXCLUDE**: it duplicates Module 09 volatility.
- The estimator rules (MM correction, fixed K, fixed n) apply to any count-based score, e.g. regime histograms in Modules 15/21.

### K. Sources
See §10: S1-S6, S20-S23.

---

## 3. Topic B: mutual information, information gain and conditional mutual information

### A. Concept
- **Mutual information:** I(X;Y) = H(Y) − H(Y|X) = KL(p_XY ‖ p_X p_Y) ≥ 0. It is the reduction in uncertainty about Y from knowing X, and it is zero **iff** X and Y are independent.
- **Information gain** (decision trees) is the same quantity, I(Y; split).
- **Conditional MI:** I(X;Y|Z), the information X adds about Y *beyond* Z. This is exactly the question "does a feature add anything beyond realised volatility and the efficiency ratio?".
- Evidence level: an MI estimate is **L2**. A ranking of features by MI is **L4**.

### B. Foundation
- Shannon 1948 [not opened].
- Kraskov, Stögbauer & Grassberger 2004, Phys. Rev. E 69:066138, arXiv cond-mat/0305641 [PR, opened]: the k-nearest-neighbour (KSG) estimators.
- Ross 2014, PLoS ONE 9:e87357 [PR, opened]: the estimator for one discrete and one continuous variable.
- Runge 2018, AISTATS, arXiv 1709.01447 [PR, abstract]: a conditional-independence test built on k-NN CMI with a local-permutation null.
- Zan et al. 2022, Entropy 24:1234 [PR, passage]: "in practice, the permutations are drawn with replacement".
- scikit-learn 1.9.1 `_mutual_info.py` [OD, source read locally]:
  - KSG with `n_neighbors=3`;
  - the Ross estimator for the discrete case;
  - 1e-10 noise added to continuous features;
  - **negative estimates clipped to 0**.

### C. Mechanism
- Correlation sees only linear (Pearson) or monotone (Spearman) dependence. MI sees any dependence.
- That matters in markets because the strongest dependence is in **scale**, not sign:
  - realised volatility predicts the *size* of the next move but not its sign;
  - so MI(RV; signed return) > 0 while corr(RV; signed return) ≈ 0.
- T1 §7: y = x² + noise has Spearman −0.012 but KSG MI 1.14 nats [D+N].
- Corollary: **MI between a feature and the signed forward return is not directional information.** Direction needs MI with sign(R), or the binary D1 used here.

### D. Mathematics

**Identities** (all [D+N] in T1/T1b):
- I(X;Y) = H(X) + H(Y) − H(X,Y).
- Invariance: I(f(X); g(Y)) = I(X;Y) for strictly monotone f, g.
  - Checked: MI(x,y) = MI(e^{3x},y) = MI(x³,y) = 0.04089 on the same sample.
  - Consequence: Gaussian *standardised* surprisal ½z² carries exactly the same information as |z|.
- Data-processing inequality: I(X; g(Y)) ≤ I(X;Y). Any derived score can only lose information relative to its inputs.
- Chain rule: I(X,Z; Y) = I(Z;Y) + I(X;Y|Z). The incremental information of a feature X over a baseline Z is I(X;Y|Z), not I(X;Y).
- Gaussian: I = −½ ln(1 − ρ²).
  - So an IC of 0.03 is 0.00045 nats, an IC of 0.05 is 0.00125 nats, and an IC of 0.10 is 0.0050 nats.
  - Inverted: the MI-implied correlation ρ_I = √(1 − e^{−2I}). An excess MI of 0.001 nats corresponds to ρ_I = 0.045 (T1b table).
- Signal-processing form: I = ½ ln(1 + SNR), with SNR = R²/(1 − R²). This is Shannon's Gaussian-channel formula: forecasting R² and MI are the same thing for linear-Gaussian signals.

**Estimators and their biases** [D+N, T1 §6-9]:

| Estimator | Bias at independence | Notes |
|---|---|---|
| Binned plug-in, K×K equal-frequency bins | **+(K−1)²/(2n)**, positive. Theory 0.0405 vs simulated 0.0412 (K = 10, n = 1000). At K = 30, n = 1000: theory 0.42, simulated 0.49 | Derived from the three entropy biases: −(K−1)/2n − (K−1)/2n + (K²−1)/2n. **With 30 bins and 1,000 bars, pure noise looks like 0.49 nats of "information"** |
| Binned + Miller-Madow | ≈ 0: +0.0012 (K = 10, n = 1000) | still biased *down* at strong dependence (ρ = 0.9: 0.733 vs 0.830) |
| KSG I(1), k = 5 | rank-transformed with jitter: +0.0005 (n = 300), +0.0018 (n = 1000), −0.0009 (n = 5000); SD 0.032 / 0.017 / 0.007 | small positive bias at strong dependence (ρ = 0.9, n = 300: +0.014). Consistent with KSG's "errors scale as functions of k/N" [lit] |
| KSG on the **exact rank lattice** (no jitter) | **+0.0185 (n = 300), +0.0094 (n = 1000), +0.0073 (n = 5000)** | **New pitfall found here.** On ranks (i+0.5)/n, k-NN distances tie exactly, so the strict "<ε" counts are distorted. Fix: add jitter of about 10⁻⁹ after ranking |
| Ross (discrete Y, continuous X), k = 5 | {{ROSS_ROW}} | see the bug note below |
| KSG-CMI (Frenzel-Pompe form), k = 5, n = 3000 | +0.0001 (true 0); 0.0195 vs 0.0196; 0.0423 vs 0.0431 | the conditioning variable Z can be strongly related to both X and Y (a = 0.5) without inflating the estimate |

**Implementation bug found and fixed (documented so nobody repeats it).**
- The first version counted 1-D neighbours by comparing x_j with x_i ± ε. Floating-point rounding of x_i + ε can **re-include the neighbour that defines ε**.
- For the Ross estimator this produced a constant bias of **−0.11 nats** (T1 §8, first run).
- Fix: shrink the radius by 8 ulps, or count with |x_j − x_i| as computed (`itlib._count_1d_strict`). After the fix the T1 checks pass.

**Clipping.** scikit-learn returns max(0, MI). Clipping at zero biases any null distribution upward and makes the "excess MI over null" incomparable. Here estimates are never clipped.

**Significance under serial dependence.**
- An iid permutation null destroys the autocorrelation of both series. With persistent features (rolling windows) and overlapping outcomes, that null is far too narrow.
- Used here instead:
  1. thin to every H-th bar (non-overlapping outcomes);
  2. a **circular-shift null**: shift the outcome by a random lag of at least 10% of n. This keeps both autocorrelations and breaks the alignment;
  3. for CMI, the Runge (2018) **local permutation**: permute X only among the 5 nearest neighbours in Z-space. This breaks X-Y dependence while keeping X-Z dependence.

### E. Data
- Any L1/L2 pair.
- n matters more than anything: KSG SD ≈ 0.017 at n = 1000 and 0.007 at n = 5000 under independence. Effects below about 2× those values are undetectable.
- In this project:
  - thinned out-of-sample (OOS) sets are 85-275 points for the CME 1h datasets at H = 20;
  - 4,200-16,700 points for NQ_L5m.

### F. Implementation
- **Pine v6:**
  - Rolling MI between two series needs either a k-NN search over a window (O(W²) per bar) or a binned 2-D histogram (O(1) update, but biased: see the table).
  - Neither is worth implementing in the indicator, because MI is a **research-time tool**: feature selection, the redundancy audit and the ranking (§7).
  - An "MI meter" plotted on a chart would be noise.
- **Offline:** `itlib.mi_ksg`, `mi_ross`, `cmi_ksg`, `shift_null`, plus `local_perm_null_fast` in `t3_mi.py`. Always copula-transform first.

### G. Reliability
- MI estimates are reliable only relative to a null computed in exactly the same way (same n, same k, same thinning).
- The IS-vs-OOS rank stability of feature MI is reported in §7.3.

### H. Failure
- Binned MI with many bins on short samples (the bias exceeds any real effect).
- Clipping at 0.
- iid permutation nulls on autocorrelated data.
- MI with the signed return mistaken for direction.
- MI ranking mistaken for incremental value: two volatility features share their MI and do not add.
- Selecting features by MI on the full sample, then testing on the same sample: the selection leaks.

### I. Validation
- Q1-MI and Q2 in §7: pre-registered, OOS, thinned, with circular-shift and local-permutation nulls.

### J. APEX integration
- **INCLUDE-CORE as a research tool:** Module 15, Feature Registry ("Correlation with other features" and "Validation status" fields) and Module 21, Calibration.
- **EXCLUDE as an on-chart indicator.**

### K. Sources
See §10: S7-S13.

---

## 4. Topic C: cross-entropy, KL divergence, log-loss, surprise, and the Kelly link

### A. Concept
- **Cross-entropy:** H(p,q) = −Σ p ln q, the expected code length when the truth is p but q is used.
- **KL divergence:** KL(p‖q) = H(p,q) − H(p) ≥ 0.
- **Log-loss** of a probabilistic forecast q for an outcome y is −ln q(y). Its expectation is the cross-entropy.
- **Surprise (surprisal)** of an observation is −ln p(x) under a model. Expected surprise is entropy.
- Evidence level: a model's log-loss is an **L2** measurement of an **L4** object (the forecast).

### B. Foundation
- Kullback & Leibler 1951 [not opened].
- Proper scoring rules: Gneiting & Raftery 2007 [PR; cited by the study and by `11_statistical_mathematics.md`, not opened here].
- Kelly 1956, "A new interpretation of information rate", Bell System Technical Journal 35:917; IRE Trans. IT-2:185, DOI 10.1109/TIT.1956.1056803 [PR].
  - Only the bibliographic record was seen; the full text host was unreachable from this session.
  - Its headline result (growth rate of capital = rate of information transmission) is re-derived and checked numerically below [D+N].

### C. Mechanism
- **Log-loss is the only strictly proper local score.** It rewards honest probabilities and punishes over-confidence without bound.
- E[log-loss of q] = H(Y|X) + E_X KL(p(·|X) ‖ q(·|X)). So a model's OOS log-loss gain over the base rate is an estimate of the information it captures, minus the price of misspecification.
  - T1 §10: with a logistic truth, I(X;Y) = 0.01091 nats and the realised gain of the true model = 0.01095 nats/obs [D+N].
  - **This is why the incremental tests in §7 use log-loss differences:** −Δ(log-loss) out of sample is a lower bound on the conditional MI that the model class can extract.
- **Kelly link.** For even-money bets with a binary signal of accuracy p:
  - the optimal log-growth per bet is G* = p ln 2p + (1−p) ln 2(1−p) = ln 2 − H_b(p) = I(signal; outcome).

| Accuracy | MI = Kelly growth (nats/bet) | Per 1,000 bets |
|---|---|---|
| 0.51 | 0.00020 | 0.20 |
| 0.52 | 0.00080 | 0.80 |
| 0.55 | 0.00501 | 5.0 |
| 0.60 | 0.02014 | 20.1 |

  - So **information is an upper bound on frictionless log-growth**: a feature with 0.0005 nats of directional information cannot finance a 1-tick round-trip cost on most intraday horizons.
  - This is the information-theoretic form of spec §10.2: statistical significance ≠ economic value. Costs are not modelled here; this is a ceiling, not an estimate [D+N].
- **Surprise of a bar.**
  - Under a Gaussian with scale σ̂_{t−1}: −ln p(r_t) = ½ z_t² + ln(σ̂_{t−1}√(2π)).
  - The first term is a monotone function of |z| (standardised displacement). So **"surprise" adds nothing beyond |r|/σ** except the log-scale term, which is lagged volatility.
  - Under Student-t it is a log(1 + z²/ν) transform: still monotone in |z|. By MI invariance (Topic B), a surprise indicator is never a new feature [D+N].

### D. Mathematics
- H(p,q) = H(p) + KL(p‖q).
- Binary log-loss ℓ = −[y ln q + (1−y) ln(1−q)].
- Information gain of a model over the base rate: ΔLL = LL_const − LL_model, an estimate of I(X;Y) − E KL.
- Incremental: ΔLL(aug vs base), an estimate of I(X;Y|Z) minus the differential misspecification.
- Surprisal is additive over independent events.
- Units: nats per observation. Relative ΔLL% = 100·Δ/LL_base is dimensionless.

### E. Data
- Forecast probabilities and realised binary outcomes. For continuous outcomes, use the Gaussian log-likelihood or squared error. Squared error is used here for forward realised volatility.

### F. Implementation
- **Pine v6:** a running mean of −ln q(y) over resolved forecasts is O(1) per bar. It is the recommended **reliability readout for Module 21 Calibration**, alongside the Brier score.
- **Offline:** `t2_incremental.py`.

### G. Reliability
- Log-loss differences are noisy and autocorrelated. Use a block bootstrap with block ≥ max(2H, one session); here B = max(2H, bars per session).

### H. Failure
- Log-loss is unbounded. A single q ≈ 0 on a realised event dominates the mean, so probabilities must be clipped (here at [10⁻¹², 1 − 10⁻¹²]) and floored in production (e.g. [0.02, 0.98]).
- Comparing log-losses across different target base rates is meaningless; compare each model with its own base rate.

### I. Validation
- §7.1 uses exactly this design.

### J. APEX integration
- **Log-loss / cross-entropy as the primary skill score:** INCLUDE-CORE in Module 21 Calibration and Module 26 Diagnostics.
- **Kelly-information ceiling:** INCLUDE-OPTIONAL in Module 22 Risk Assessment, as a sanity check that a claimed edge is not larger than its information allows.
- **A "surprise" or "shock" feature:** EXCLUDE as a separate feature. It is |r|/σ (Module 09/18 displacement) re-labelled.

### K. Sources
See §10: S14-S16.

---

## 5. Topic D: complexity measures (permutation entropy, sample entropy, Lempel-Ziv)

### A. Concept
- **Permutation entropy (PE)** [Bandt & Pompe 2002, Phys. Rev. Lett. 88:174102; PR, abstract]: the normalised Shannon entropy of the distribution of **ordinal patterns** (rank orders) of m consecutive values.
- **Sample entropy (SampEn)**: −ln of the conditional probability that two segments that match for m points (within tolerance r) also match at point m+1. Self-matches are excluded. SampEn was introduced by Richman & Moorman (2000, Am. J. Physiol.) [PR, not opened]. The definition used here was verified from Żurek et al. 2020 (Entropy 22:694) [PR, passage] and Delgado-Bonal & Marshak 2019 (Entropy 21:541, tutorial) [ED/PR, abstract and passage].
- **Lempel-Ziv complexity (LZ76)**: the number of new phrases in a left-to-right parsing of a symbol string, normalised as c·log₂n/n. It is a surrogate for the entropy rate [lit: Vidakovic 2026, Entropy 28:176, passage; Borowska 2021, Entropy 23:832, passage].
- Evidence level: **L2**. "Market in an orderly/chaotic state" is **L4**. "Informed traders active" is **L5**.

### B. Foundation
- Physics and physiology, adopted for market-efficiency studies:
  - Zunino et al. 2009 (Physica A 388:2854) and 2010 (Physica A 389:1891) [PR, not opened; references seen];
  - Sigaki, Perc & Ribeiro 2019, arXiv 1901.04967 [PR (Sci. Rep.), passages opened]. They use rolling PE (d = 4) on daily BTC log returns over 500-day windows and call a window "efficient" when PE and complexity are inside a 95% shuffled-surrogate band;
  - Gao et al. 2020, Entropy 22:75 [PR, abstract]: the US index "basically fully random" by LZ and PE at daily and minute frequency;
  - Garland, James & Bradley 2014, arXiv 1404.6823 [PR (PRE), abstract]: weighted PE as a model-free predictability index across 120 series;
  - Singha 2025, arXiv 2512.15720 [PH, unreviewed, abstract]: order-flow entropy predicted the *size* but not the *direction* of 5-minute SPY moves. The author flags that it is one instrument over 36 days.

### C. Mechanism, derived here
**PE3 of returns is a direction-blind, quadratically attenuated measure of short-lag linear autocorrelation.** [D+N, T1b]
- For a Gaussian stationary series with lag correlations ρ₁, ρ₂, the increments D₁ = r₂ − r₁ and D₂ = r₃ − r₂ have correlation c = (2ρ₁ − 1 − ρ₂)/(2(1 − ρ₁)).
- By Sheppard's orthant formula, P(r₁<r₂<r₃) = ¼ + arcsin(c)/(2π), and P(monotone) = 2 × that.
- The four non-monotone patterns are equiprobable (by time reversal and sign flip; checked: 0.1450/0.1450/0.1453/0.1453 at φ = 0.3).
- **AR(1):** c = −(1−φ)/2, so
  - **P_mono(φ) = ½ − arcsin((1−φ)/2)/π**, with slope 1/(π√3) = 0.184 at φ = 0;
  - **1 − PE3 ≈ (2.25/ln 6)(P_mono − ⅓)² ≈ 0.0424 φ²**.
- Simulation matches: φ = ±0.1 gives P_mono 0.3514 / 0.3146 (theory 0.3514 / 0.3146) and 1 − PE3 = 0.00042 / 0.00046 (theory 0.00041 / 0.00044).
- Consequences:
  1. PE3 falls for momentum (φ > 0) **and** for bid-ask bounce (φ < 0). It cannot tell them apart. Any directional use requires the **sign** information that PE discards.
  2. The share of monotone patterns ("ordinal persistence", `ordpers` = P_mono − ⅓) keeps the sign. For Gaussian AR(1) it is a rank-based estimate of ρ₁ (≈ 0.184 φ).
  3. Volatility clustering alone barely moves PE3: GARCH(1,1) with a = 0.10, b = 0.88 gives mean PE3 0.99176 vs iid 0.99179 [D+N]. Ordinal patterns are scale-free, so unlike the 3-symbol entropies of Calcagnile et al., PE3 is **not** a volatility proxy.
- **Sample entropy mechanism.**
  - For iid data, SampEn = −ln P(|X − Y| ≤ r). With r = 0.2 SD and Gaussian data that is **2.1851** [D+N].
  - Because r is set by the window SD, a window that mixes calm and active sub-periods has many more matches among its calm points. Heteroskedasticity *inside* the window lowers SampEn: GARCH returns give 2.174 vs 2.277 for iid at W = 120 [D+N].
  - So SampEn mixes temporal regularity with the **shape** of the window's return distribution. §7.4 tests which one carries the information.
- **LZ mechanism.** A median-binarised return string has normalised LZ ≈ 1.17 for iid data at n = 120 (finite-size overshoot of the asymptotic normalisation) and 0.17 for a period-2 string [D+N]. It responds to any sequential regularity of above/below-median returns.

### D. Mathematics and estimator properties (all [D+N] unless noted)

| Measure | Definition used | iid value | Sampling SD (one window) | Bias notes |
|---|---|---|---|---|
| PE3, W = 120 | −Σ p_π ln p_π / ln 6 over the 118 patterns in the window; ties ordered by occurrence | 0.99179 | **0.00682** | Overlapping patterns are not independent. The multinomial-MM formula predicts a mean of 0.98818, but the true mean is 0.99179: overlap pushes counts toward uniform. SD is 0.92× the independent-pattern SD |
| PE4, W = 240 | m = 4, 24 patterns | 0.98633 | 0.00519 | SD is 1.12× the independent-pattern SD |
| SampEn, m = 2, r = 0.2 SD, W = 120 | ln(B/A), N − m templates | analytic 2.1851; observed mean 2.2774 | **0.359** | Bias +0.09 at W = 120, +0.005 at W = 1000 (SD 0.050). Undefined if A = 0, which happens in under 10% of windows for N > 200, m = 2 (Bajić & Japundžić-Žigon 2021, Entropy 24:73 [PR, passage]); 0 of the windows here |
| LZ76, W = 120 | median-binarised; c·log₂W/W | 1.1736 | 0.063 | normalisation is asymptotic. Typical random finite strings fall short of the maximum (Estevez-Rams et al. 2013, arXiv 1311.0546 [PH, abstract]) |

**Detectability limit (the key number).**
- At W = 120 the PE3 deficit from AR(1) persistence is 0.0424φ², against an iid SD of 0.0068.
  - φ = 0.05 gives a deficit of 0.016 SD; φ = 0.10 gives 0.062 SD.
  - A 2-SD deficit needs **φ ≈ 0.57**.
- Ordinal persistence is linear in φ: φ = 0.10 shifts it by 0.42 SD.
- Real intraday lag-1 return autocorrelations are an order of magnitude below 0.57. **Rolling PE3 cannot see realistic autocorrelation inside one window** [D+N].

**Ties.**
- With the occurrence-order convention, a tie (r_i = r_j) is ranked as increasing. Discreteness therefore inflates the monotone pattern and depresses PE.
- Simulated with returns rounded to tick/σ:
  - tick/σ = 0.5: 14% zero steps, PE3 0.975, P_mono 0.349;
  - tick/σ = 1: 27%, 0.929, 0.391;
  - tick/σ = 2: 52%, 0.765, 0.551.
- This is the "equal values can lead to false conclusions" problem: Traversaro et al. 2018, Chaos 28 [PR, abstract]; 2017, arXiv 1707.01517 [PH, abstract]. Amarantidis & Abásolo 2019 [PR, passage] note that ties are usually broken by order of appearance or by added noise.
- In the project data, consecutive-return ties are under 0.3% of steps, so this effect is small *here* [T-here]. It would dominate on 1-minute data of large-tick contracts.

### E. Data
- Close-to-close log returns, causal window W.
- The real-data PE3 distribution is **indistinguishable from the iid simulation**: means 0.9891-0.9919 and SDs 0.0056-0.0095 across the 11 datasets [T-here, `out/data_qc.json`], vs iid 0.99179 ± 0.0068.

### F. Implementation
- **Pine v6:**
  - **PE3: feasible and cheap.**
    - Compute each bar's pattern code from three returns, kept in a 6-cell `array.new_int` of counts. Add the new code, subtract the code leaving the window (`code[W−2]` via the history operator on a series variable), then 6 log terms.
    - O(1) per bar, no loops beyond 6. No repaint on confirmed bars.
  - **SampEn: O(W²) per bar** (≈ 7,000 pair comparisons at W = 120).
    - The loop limit is 500 ms per bar, and total script time is plan-dependent: `jabez4jc_pinescriptv6/writing_scripts/limitations.md` [OD, local mirror]; `pine_eng.final.md` §1.8.
    - Feasible on a few thousand bars, but unmeasured. An O(W) incremental update (only pairs involving the newest and oldest template change) is possible.
  - **LZ76: O(W²)** worst case per bar, a `while` loop; same caveat.
- **Offline:** `itlib.rolling_pe`, `rolling_sampen`, `rolling_lz` (numba).
  - Each was checked against brute force or a known answer: the textbook LZ string "0001101001000101" has c = 6; PE matches a brute-force count to 1e-16.

### G. Reliability
- PE3/PE4/LZ: the window-to-window variation in market data is about the size of pure sampling noise (above). A rolling PE line on a chart is mostly a random walk around 0.991.
- SampEn: a coefficient of variation of about 16% per window. See §7 for its one replicated use.

### H. Failure
- Interpreting the level as "efficiency": the shuffle band answers a different question from forecasting value.
- Ties on coarse ticks.
- Window too short relative to m! (rule of thumb W ≫ m!, or 5·m! ≤ W [lit, ordpy paper, opened]).
- Comparing PE across different W (the bias depends on W).
- Reading low PE as trend: it is equally consistent with mean reversion.

### I. Validation
- §7.1-7.4 (pre-registered Q1, MI, post-hoc mechanism).

### J. APEX integration
- Summary: PE3, PE4 and LZ are **EXCLUDE**. SampEn is **RESEARCH-ONLY**, pending the conditions in §8.

### K. Sources
See §10: S17-S30.

---

## 6. Topic E: signal-to-noise ratio

### A. Concept
- Signal-to-noise ratio (SNR) is the ratio of the predictable component's variance to the unpredictable component's.
- In markets three versions appear:
  1. **Per-bar drift SNR** s = μ/σ (a Sharpe ratio per bar);
  2. **Path SNR**, the Kaufman efficiency ratio ER = |net move| / path length;
  3. **Forecast SNR** = R²/(1 − R²), linked to information by I = ½ ln(1 + SNR).
- Evidence level: **L2**. "Trend quality" is **L4**.

### B. Foundation
- Shannon's Gaussian-channel capacity [not opened; the identity is checked in T1b].
- Kaufman's efficiency ratio [ED; cited by `quant_regime.final.md`].

### C. Mechanism
- A drift is detectable only when s·√n is large compared with the noise of the estimator.
- For a driftless Gaussian walk, E[ER_n] ≈ 1/√n: simulated 0.2250 for n = 20 (approximation 0.2236) and 0.0909 for n = 120. P(ER20 ≥ 0.4) = 0.158 [D+N]. This matches the study's empirical noise floor (mean ER20 = 0.225, 15.7% ≥ 0.40; `quant_regime.final.md` §0) [lit, internal].
- With drift, ER ≈ √(π/2)·|s√n + Z|/√n. So ER is a noisy estimate of √(π/2)|s|, with noise SD of order √(π/2)/√n ≈ 0.28 at n = 20 [D+N].
- Per-bar SNRs of real markets are around 0.01-0.03, so ER20's signal component is about 0.01-0.04 against noise of 0.28.

### D. Mathematics
- s = μ/σ.
- ER_n = |Σr|/Σ|r|.
- R² = SNR/(1 + SNR).
- I = ½ ln(1 + SNR) = −½ ln(1 − R²).
- Conversion table (T1b):
  - IC 0.02 → MI 0.00020 nats;
  - IC 0.05 → 0.00125;
  - IC 0.10 → 0.0050.

### E. Data
- Closes, or high/low for range-based versions.

### F. Implementation
- **Pine v6:** ER is `math.abs(ta.change(close, n)) / math.sum(math.abs(ta.change(close)), n)`. O(1).
- **Offline:** `itlib.features` (`er20`, `ser20`, `er120`).

### G. Reliability
- ER20 has no persistence from one window to the next (`quant_regime.final.md`: corr ER20(t), ER20(t+20) between −0.04 and +0.01) [lit, internal].

### H. Failure
- Treating ER ≥ 0.4 as "trend": it fires on about 16% of random-walk bars.
- Confusing a high in-sample R² with SNR.
- Forgetting that information = ½ ln(1 + SNR) is tiny at market SNRs.

### I. Validation
- In this study ER is a **baseline** (B1), not a candidate.
- Its MI ranking is in §7.3. Its incremental value was tested by E9 and the study, not repeated here.

### J. APEX integration
- ER: INCLUDE-OPTIONAL as a Module 08 Trend Engine descriptor.
  - It is a volatility-normalised displacement, not a regime switch, per `quant_regime.final.md`.
  - It must not be counted as an independent vote alongside momentum (spec XXVII-15).
- The I = ½ ln(1 + SNR) conversion: INCLUDE-CORE in Module 21/26 documentation, to translate any reported IC or R² into nats and Kelly ceilings.

### K. Sources
See §10: S16, S31.

---

{{RESULTS_AND_REST}}
