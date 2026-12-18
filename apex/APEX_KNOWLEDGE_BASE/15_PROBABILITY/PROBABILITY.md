# 15 · Probability: typed numbers, first passage, competing outcomes, priors and learners, proper scores, and the K3 → K4 gate

APEX ∞ knowledge base, folder 15. Role: knowledge-base writer, probability. Scope: every number APEX shows that refers to
the chance of a future event. That covers what the event is, which model produces the number, how the number is
learned and scored, and when it may be called a probability. Key: `KB15_probability`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md`:
- §8.4 (conditional, joint and marginal probability; base rates; survival and censoring; first passage; competing
  risks; "do not confuse a high probability of direction with a high probability of profitability");
- §8.5 (priors, likelihood, posteriors, shrinkage; "every Bayesian model must specify its priors, target and update
  procedure");
- §17 (the four number types), §17.1 (calibration and its metrics), §17.2 (uncertainty), §17.3 (ensembles);
- §1.3 (evidence levels) and Part XXIII §31 (the A-K template).

Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine; §13 lists every
difference:
- `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**;
- `apex/APEX_MATHEMATICS.md` **[MATH §An, F-n, EX-n, AI-n]**;
- `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**;
- `33_VALIDATION/VALIDATION_PLAN.md` **[VP id]**.

**Status after ARCH §20.2 R-106 (user decision 2026-12-16).** This document was written before R-106, which removes
BUY/SELL completely: M19 Setup, M22 Risk Assessment and M23 Signal Engine are not built (markers, the scenario, the
O7 marker/mirror/placebo ledgers, their R rates and the marker-vs-placebo verdict F-65 to F-67, the shock-window
marker block, stop, costs, CRR, CMR, break-even and survival F-58). M20's path and cone are OFF by default and always
grey, and the cone coverage self-check is the only R number left. Lines below that name those modules or objects as
consumers are kept for the record and marked **REMOVED by R-106**; ARCH governs.

**Companion documents (cross-referenced, not repeated):**
- `14_STATISTICS/STATISTICS.md` **[KB14]** owns the dependence and interval arithmetic: the design effect and block
  variance (§5), Wilson and the deff-adjusted interval (§6), the normal-mixture confidence sequence and sequential
  testing (§7). This document owns what those numbers decide.
- `20_FORECASTING/FORECASTING.md` **[KB20]**: the six forecast targets, the cone and its coverage (outcome O6), and
  why direction gets no probability (§2).
- `18_INFORMATION_THEORY/INFORMATION_THEORY.md` **[KB18]**: log loss as cross-entropy and KL divergence (§4).
- `19_MACHINE_LEARNING/MACHINE_LEARNING.md` **[KB19]**: learned models and their deployment protocol (§7).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: logistic regression (§8), forecast-evaluation tests (§11).
- `21_RISK_MANAGEMENT/RISK_MATHEMATICS.md` **[KB21]**: expected value, win rate and break-even (§3).
- `12_VOLATILITY/VOLATILITY.md` **[KB12]**: the ATR unit and σ₁ (§3); the cone tercile (§6).

Written 2026-12-12; updated 2026-12-16 with the quantitative-mathematics agent's checks QM1, QM2 and QM4 (§3 G-I,
§4 G-H, §5 G, §13 D7, D8 and D11, §14, §15 Q3). Spec coverage:

| Spec item | Where |
|---|---|
| §17 four number types; §17.2 uncertainty; §8.4 conditional, joint, marginal, base rates | §2, §11 |
| §8.4 first-passage events, survival, censoring | §3, §10 |
| §8.4 competing risks | §4 |
| §8.4 "direction is not profitability" | §5 |
| §8.5 priors and regime-specific priors | §6 |
| §8.5 updating, shrinkage, hierarchical models; §17.1 Platt, isotonic, Beta calibration | §7 |
| §17.1 reliability diagrams, Brier, log loss, slope, intercept, ECE | §8 |
| §17.1 "a 70% probability must achieve ≈70%" | §9 |
| §17.3 ensembles | §7 J (one learner per outcome) |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 12 §n]**, **[atlas 13 §n]** | `apex/MARKET_KNOWLEDGE_BASE/12_forecasting.md`, `13_probability_calibration.md`. These files are frozen; they are cited by section and never edited. Atlas checks keep their own tags (**[R8-G]**, **[R8-I]**, …). |
| **[E1 …]** … **[E17 …]** | The pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md`. Lenses used: `calib_ml`, `quant_pot`, `skeptic`, `x1_behavioral` (the last through atlas 13). |
| **[KB15-chk Part n]** | This document's check, `checks/probability_identities.py` → `checks/probability_identities.out.txt`. |
| **[KB14]**, **[KB20-chk]** | The companion documents and checks. |
| **[QM1]**, **[QM2]**, **[QM4]** | The checks of the quantitative-mathematics agent deliverable, `00_PROJECT_CONSTITUTION/agents/05_QUANTITATIVE_MATHEMATICS.md` **[AG05 §n]**, in `00_PROJECT_CONSTITUTION/agents/checks/`: QM1 the touch prior p₀ as shipped (σ₁ = 0.625, strict hi/lo touch, every-bar origins, seven real sets and a Gaussian control); QM2 the race F-34 and the break-even identity on the same sets; QM4 the touch formula re-scored at E17's scale. Re-run for this document on 2026-12-16; each output matched its committed file byte for byte. |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement or mathematical identity; L3 objectively defined event; L4 model interpretation; L5 hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint or working paper. |
| **[search-verified]**, **[study-verified]**, **[unverified]** | Verification status. "search-verified" means that a generic bibliographic web search in this session confirmed the authors, title, venue, volume and pages; no product or project terms were used. "study-verified" is as recorded by the citing study; it was not re-opened here. |

**What this document does not repeat.**
- Atlas 13 (≈1,200 lines) holds the number types (§3.1), the outcome registry (§3.2), 25 calibration tools with their
  v2 line references (§3.3-§3.25), the [R8-G] gate and calibrator experiments, and pre-registrations P1-P10.
- MATH §A3-§A8 and §B10-§B12 state the engine's formulas with worked examples (EX-01 … EX-22).
- ARCH §7 and §10 state the display grammar and the calibration engine.

This document adds four things:
1. one A-K treatment per spec topic, with the engine rule that governs;
2. what E4, E15, E17, RT_math and [R8-G] established after or beside the atlas;
3. one check of its own: discrete monitoring of first passage, the race series, gross R under zero drift, the gate's
   sample arithmetic and the ECE noise floor (§3 G, §4 G, §5 G, §8 G, §9 G);
4. the definition differences and which governs (§13), and what is still unknown (§15).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Which numbers may carry "%"? | Only a K4 calibrated probability (always with ± and a horizon) and an R realised rate (always with n and an interval). A K3 model estimate is a decimal with "≈ … est." and is shown in Detailed and Debug only. | [ARCH §7.1]; spec §17 |
| 2 | Which events can a probability refer to? | Only the registered outcomes O1, O5, O2a, O6 and O7. A direction-at-H outcome is never given a probability, because no directional skill exists to calibrate (0 of 160 tests). | [ARCH §10.1]; [E17 T1] |
| 3 | What is the driftless touch prior? | p₀(d, H) = 2Φ(−d/(0.625·√H)), with d in ATR. It is 0.5 at d = 0.42156·√H (1.885 ATR at H = 20; 3.265 at 60; 4.618 at 120). It lies within 1-6 pp of truth before any learning. On every-bar touches its mean error is −0.3 to −1.8 pp on 1m, 5m and BTC 1h and −5 to −6 pp on CME 1h at H ≥ 20 (an under-prediction); at H = 5 it is too steep (slope 0.58-0.80). | [MATH F-28]; [KB15-chk Part 1]; [E4 §5.4]; [QM1] |
| 4 | Does discrete observation bias it? | Only for quantities observed at closes. Observed once per bar, the touch probability is 0.03-0.10 lower than the continuous formula at H = 20 (d = 4 to 0.5 ATR), and the Broadie-Glasserman-Kou shift fits it to within 0.004. Touches resolved by highs and lows are close to continuous monitoring. | [KB15-chk Part 2] |
| 5 | What does the race add? | The joint triple (up first, down first, neither within H), which sums to 1. The conditional "up first given decided" depends on H: 0.639 at H = 60 against the limit b/(a + b) = 0.609 for (3.23, 5.03). On real bars the split is within 1.7 pp of b/(a + b) at H ≥ 20, but "neither" is up to 6.2 pp larger than the series at H ≤ 20. | [MATH F-34]; [KB15-chk Part 3]; [QM2] |
| 6 | Can direction make money? | Not by itself. Under zero drift the target-first probability equals the break-even hit rate, so gross R = 0 for every geometry and net R = −CRR. Every tested geometry rule is negative after costs (0 of 32 cells positive). | [MATH §A3]; [KB15-chk Part 4]; [E17 T6] |
| 7 | Which on-chart learner? | OE50, a Beta-Binomial shift (K_b − E_b)/(50 + n_b) per distance bucket. Over the Brownian prior it is never worse by more than 0.85% log loss, and it repairs a wrong prior (log loss −0.93% / −1.39% on BTC with a CME prior). Over a cross-market prior that is already right (CME) it costs +0.33% to +1.32%, and it failed on a roll-gapped GC 1h chart where gated online Platt gained +5.59%. | [MATH F-50]; [E4 §5.4]; [atlas 13 §0.3] |
| 8 | Is ECE a usable gate? | No. A perfect forecast shows a median ECE of 4.6 pp at 500 iid outcomes and 5.5-8.7 pp at 1,000 grid-probed outcomes. An "n ≥ 200, ECE ≤ 5 pp" gate false-labelled 36% of miscalibrated streams. | [KB15-chk Part 7]; [E4 §5.4 R10]; [R8-G] |
| 9 | When does K3 become K4? | When a compound gate passes: a CITL equivalence test with an anytime-valid margin, slope in [0.8, 1.25], the same equivalence in the current volatility tercile and session cell, and sample floors in effective counts. At deff 5 a calibrated display needs about 5,200 resolved records for S = 0 and 7,500 for an even chance. | [ARCH §10.5]; [KB15-chk Part 6] |
| 10 | What is still unknown? | The gate's real false-label rate and availability (P6-P1). Whether OE50 or gated Platt is the better learner on a wrong prior (atlas 13 P4). The effect of the PAV projection. Why p₀ under-predicts CME 1h by 5-6 pp at H ≥ 20 (an hour-of-origin pattern) and is too steep at H = 5 (slope 0.58-0.80). The "+4-6 pp short-H over-prediction" quoted for the analytic models is now largely explained: it belongs to E17's scale (the SD of one-bar changes, 16-43% above 0.625), not to p₀ as shipped (§3 G). | [VP P6-P1]; [QM1]; [QM4]; §15 |

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M17 DOL Ranking:** the frozen prior p_prior (K3) that orders candidates (§6); ETA50 (§10); the first-touch geometry
  of the race (§4).
- **M21 Calibration Engine:** the outcome registry, probes and their O(1) resolution, the OE50 learner and its PAV
  projection (§7), the drift audit, the block ring, and the K3 → K4 gate with its interval (§9).
- **M22 Risk:** break-even as a decimal; position survival N(k) and the survival-weighted break cost (F-58), which
  reuse the race series (§4, §5). **REMOVED by R-106.**
- **M23 Signal Engine:** the O7 ledger and the marker-vs-placebo verdict (R rates, not probabilities; §5 J; KB14 §7).
  **REMOVED by R-106.**
- **M25 Visual Engine:** the display grammar of K3, K4 and R through `f_fmtProb`, with the L-PCT lint (§2, §11).
- **M26 Debug:** gate clauses ✓/✕, OE50 shifts, the drift audit, slope, n, deff, and the ECE beside its noise floor.
- **Offline only:** Brier and log-loss scoring in the validation harness (E-reports, VP), which decides what enters
  the engine (§8).
- **Not fed:** M18 direction. No probability in this folder refers to direction at H (C-14; KB20 §2).

**Notation**

| Symbol | Meaning |
|---|---|
| d | distance to a level in ATR14 units at the decision close (F-04); d̃ = clamp(d, 0.25, 6) |
| H | horizon in bars |
| σ₁ | 0.625 ATR, the per-bar sd of the driftless Brownian model (MATH §A3) |
| p₀(d, H) | 2Φ(−d/(σ₁√H)), the driftless touch prior (F-28) |
| p_prior, p_disp, p̂ | frozen prior; displayed value after OE50; the frozen displayed value being graded |
| a, b | up-target and down-target (or target and stop) distances in ATR |
| Π↑, Π↓, N | race: up first within H, down first within H, neither within H (F-34) |
| n, k, S | resolved records, hits, Σ(y − p̂) |
| n_b, K_b, E_b | per distance bucket: records, hits, Σ p_prior |
| V, deff, u(v) | centred block variance, design effect, normal-mixture boundary (KB14 §5-§7) |
| CITL | calibration in the large, mean(y − p̂) |

---

## 2. Typed numbers, the outcome registry and the probability vocabulary (spec §17, §8.4)

### A. Concept
A probability is a statement about the long-run frequency of a defined event, at a stated horizon, over comparable
cases. A number without a defined event, horizon and reference class cannot be calibrated, so it cannot honestly be
called a probability. [L2 for the definition]

### B. Foundation
- **Calibration.** Spec §17.1 defines calibration as frequency matching: a 70% forecast must be followed by the event
  about 70% of the time over adequate independent data. Gneiting, Balabdaoui & Raftery (2007) formalise it and state
  the paradigm of maximising sharpness subject to calibration [PR, search-verified].
- **Number types.** Spec §17 names four types (feature score, rank, uncalibrated model confidence, calibrated
  probability). ARCH §7.1 adds a fifth, R (realised rate), and the measurement type L1/L2.
- **Probability vocabulary.** Joint, marginal and conditional probabilities, base rates, survival and censoring are
  textbook [EDU]. MATH §A3 states how each appears in APEX.

### C. Mechanism
- The registry ties each number to one event, one decision time, one resolution time and one hit rule. Probes are
  fixed-horizon binaries that are resolved exactly H bars after issue, even after an early hit. Nothing is censored,
  so no survivorship enters (MATH §A3; E4 BB50c). [L2]
- A base rate is not skill. Touch base rates of the selected pool are 0.20-0.22 at H = 5, 0.63-0.65 at H = 60 and
  0.73-0.75 at H = 120 (E17 T2). A displayed "64%" at H = 60 is close to the base rate of a typical target, so its
  information lies in how it varies with distance, not in its level. [L2]
- The race gives a joint distribution. Π↑ + N = 1 − Π↓ is a marginal ("not stopped first"); P↑ = Π↑/(Π↑ + Π↓) is a
  conditional ("up first, given decided within H"). Printing a conditional next to an unconditional invites
  subtraction errors (§4 H). [L2]

### D. Mathematics

| ID | Event, decided at the close of t | Resolution | Hit rule | Used by |
|---|---|---|---|---|
| O1 | the displayed best target T is traded through within H | at t + H | strict: high > T (BSL), low < T (SSL) on the tick grid; equality is not a hit | Clean/Classic K4 label |
| O5 | every probed candidate is traded through within H | at t + H | as O1 | OE50 and the gate |
| O2a | up target touched before down target, given decided within H | first barrier or t + H | symmetric strict | first-touch geometry (K3 only in v1) |
| O6 | close at t + k inside [q10, q90] | at t + k | — | cone self-check (KB20 §9) |
| O7 | the marker as a trade (net R) | target, stop or time | F-63 | marker, mirror and placebo ledgers (**REMOVED by R-106**) |

Source: ARCH §10.1. Atlas 13 §3.2 also registered O3 ("neither within H") and O4 ("direction at H; never K3/K4").
ARCH drops both. "Neither" survives only as the N term of the race triple (§4). Resolution of O1/O5 is O(1):
y = 1{`ta.highest(high, H)` > P} read exactly H bars after issue (ARCH §10.2).

### E. Data
- Strict trade-through is the E3 A.0 rule, carried into ARCH §10.1. [L3]
- Base rates: E17 T2, 12 CME and BTC datasets in four timeframe families, 2022-2025. [L2]

### F. Implementation
- **K3:** "reach ≈0.62 est." with its source tag, in Detailed and Debug tooltips only; never "%".
- **K4:** "PoT 60b 64% ±6", only after the gate (§9).
- **R:** "51% [40-62] · n 80".
- Every probability string passes through `f_fmtProb`. The L-PCT lint rejects any "%" outside the whitelisted
  formatters and phrases (ARCH §7.3). Every label carries its evidence tag, e.g. `[L4 · K3]`.

### G. Reliability — results
- The live v2 PoT moved by a median 10.9 pp inside one 1h bar (p90 26.4 pp) on NQ 1-minute paths; it crossed 70%
  inside 27.3% of bars [atlas 13 §3.24, study: x1_behavioral T5]. An unanchored live number cannot be graded,
  which is why the gate grades the frozen bar-close value (clause (b)). [L2]
- E15 B.14: v2's analytic driftless PoT with σ50 (HEUR0) has a median calibration slope of 0.71 (0.51-0.73; in
  [0.8, 1.25] on 0 of 12 datasets). A two-number Platt map fixes most of it (slope 0.93, in range on 10 of 12).
  Scope: σ50 is v2's 50-bar close-change σ, not the engine's 0.625·ATR, so this result does not test F-28 (§14). [L2]

### H. Failure
- An estimate made for O5 (any probed candidate) shown as if it were O1 (the selected target): role-1 probes are
  graded separately by clause (f) for exactly this reason (§9).
- A rank (K2 Draw Score) or a score (K1 FQS) read as a chance.
- A conditional race number printed beside an unconditional one (§4 H).

### I. Validation
- Static lints L-PCT and the type map (ARCH §7.3-§7.4).
- Visual and string tests X-* in VP.
- The decisive test of the K4 label is P6-P1 (§9 I).

### J. APEX integration
- M21 owns the registry; M17 produces K3; M25 formats; M26 shows the clauses. INCLUDE-CORE.
- O3/O4 as separate outcomes: not used, because "neither" is carried inside the race triple and direction at H has
  no skill (E17 T1 0/160; E1 0/99).

### K. Sources
[ARCH §7.1-§7.4, §10.1-§10.2]; [MATH §A3]; [atlas 13 §3.1-§3.2, §3.24]; [E17 T1-T2]; [E15 B.14]; [E3 A.0]; Gneiting,
Balabdaoui & Raftery (2007).

---

## 3. First passage under zero drift: reflection, the p₀ prior and discrete monitoring (spec §8.4)

### A. Concept
The probability that price trades through a level at distance d within H bars, under a driftless random walk scaled
by the current ATR. It is the engine's fallback prior, the source of ETA50, and the reference forecast that Brier
skill is measured against. [L4]

### B. Foundation
- **Reflection principle.** For driftless Brownian motion, P(max over (0, H] ≥ d) = 2·P(X_H ≥ d). This is a textbook
  result [EDU]; MATH §A3 states it with σ₁.
- **σ₁ = 0.625 ATR.** E[range of a Brownian bar] = √(8/π)·σ = 1.596·σ, so σ ≈ ATR/1.6 (MATH §A3; E4 R4).
- **Discrete monitoring.** When the maximum is observed at m equally spaced points instead of continuously, the
  continuous formula with the barrier shifted outward by β·σ·√Δt, with β ≈ 0.5826, is accurate (Broadie, Glasserman
  & Kou 1997) [PR, search-verified]. The correction descends from Siegmund's (1979) corrected diffusion
  approximations for random walks [PR, search-verified].

### C. Mechanism
- **Zero drift.** No drift estimate beat zero drift: E1 0 of 99 tests, E17 T1 0 of 160. Removing v2's drift improved
  the empirical surface's log loss by 3.66% (CI +2.99 … +4.32%), on all 6 symbols [study: quant_pot via atlas 13 §3.4].
  [L2]
- **Distance in ATR** makes one formula serve every instrument and volatility state. The cost is that the prior is
  regime-blind (H). [L4]
- **Hi/lo resolution.** O1/O5 are resolved by `ta.highest(high, H)` and `ta.lowest(low, H)`. A bar's high and low
  are the extremes of every trade in the bar, so the observation is close to continuous monitoring, up to tick
  discreteness. A quantity resolved at closes (cone coverage O6; close-beyond rules) is monitored once per bar. [L3]

### D. Mathematics
- p₀(d, H) = 2Φ(−d/(σ₁√H)), uncapped; p₀ = 0.5 at d = Φ⁻¹(0.75)·σ₁·√H = 0.42156·√H (F-28; EX-02).
- **Discrete monitoring, BGK form** (KB15-chk Part 2): with m observation points per bar,
  P(max ≥ d) ≈ 2Φ(−(d + 0.5826·σ₁/√m)/(σ₁√H)).
- **Reference values (KB15-chk Part 1, equal to EX-02):**

| H | d = 0.5 | d = 1 | d = 2 | d = 4 | p₀ = 0.5 at |
|---|---|---|---|---|---|
| 20 | 0.858 | 0.721 | 0.474 | 0.152 | 1.885 |
| 60 | 0.918 | 0.836 | 0.680 | 0.409 | 3.265 |
| 120 | 0.942 | 0.884 | 0.770 | 0.559 | 4.618 |

### E. Data
- E4 R4: non-overlapping 3,000-bar CME streams (8 on 1h, 29 on 5m) and 15 BTC 5,000-bar streams, scored against
  leave-stream-out truth.
- E17 T2 L1 (σ̂₁ fitted once, scaled by √H, non-strict touch): 4 families, TEST splits.

### F. Implementation
- Φ comes from the v2 Numerical Recipes erfc, because Pine v6 has no normal CDF (max abs error 4.2e-8, EX-01).
- p₀ is evaluated at d̃ = clamp(d, 0.25, 6), so a retained incumbent at d → 0 cannot produce an infinite logit
  (F-28, as amended by RT_math).

### G. Reliability — results
- **Accuracy before learning:** within 4.2-5.9 pp of the leave-stream-out truth on CME 1h, 1.2-2.4 pp on 5m and
  0.9-2.5 pp on BTC (E4 §5.4). [L2]
- **E17's short-H bias belongs to E17's scale.** E17's L1 is the same formula with σ̂₁ = the training SD of one-bar
  close changes in ATR units, fitted once (E17 T2 definition), and a non-strict touch on selected pools. With that
  scale it over-predicts touch by +4 to +6 pp (CITL) at H ≤ 20, is calibrated only at long H on 1m/5m/15m and never
  on 1h, and its BSS is 0.006-0.030 below the per-H isotonic surface at H ≤ 20 (E17 T2 and R10). [L2] On the seven
  sets of QM1 that SD is 16-43% above 0.625 (SD/0.625 = 1.16-1.43). Re-scoring QM1's observed rates with it gives a
  mean error of +3.7 to +9.2 pp at H = 5 and +2.1 to +10.3 pp at H = 20; with 0.625 the same rates give −1.0 to
  −0.3 pp at H = 5 and −5.5 to −0.6 pp at H = 20 [QM4]. The scale choice alone reproduces E17's sign and size, so the
  E17 figure is not a bias of p₀ as shipped. [L2 on QM1's grid; [AG05 §15 D1]]
- **p₀ as shipped (σ₁ = 0.625, strict hi/lo touch, every-bar origins, both sides pooled) [QM1]:** mean (p₀ − obs)
  over d ∈ {0.5, 1, 1.5, 2, 3, 4, 5}, pp, with the grouped calibration slope β:

  | Set | H = 5 | H = 20 | H = 60 | H = 120 |
  |---|---|---|---|---|
  | NQL 1m, NQL 5m, ES 5m, CL 5m, BTC 1h (range over the five) | −0.3 to −0.9 · β 0.64-0.80 | −0.6 to −1.8 · β 0.84-0.92 | −0.8 to −1.7 · β 0.90-0.98 | −0.9 to −1.6 · β 0.90-0.99 |
  | NQL 1h, ES 1h | −0.9 to −1.0 · β 0.58-0.61 | −5.1 to −5.5 · β 0.83-0.85 | −5.5 to −5.6 · β 0.89-0.93 | −5.2 to −5.8 · β 0.90-0.97 |
  | Gaussian control | −0.7 · β 0.96 | −1.1 · β 0.96 | −0.9 · β 0.97 | −0.4 · β 0.99 |

  So on average over distances p₀ slightly **under**-predicts on every set, by 5-6 pp on CME 1h at H ≥ 20, and is too
  steep at H = 5 (β 0.58-0.80, outside clause (d)'s [0.8, 1.25]). On CME 1h the implied scale σ₁* at d = 2 is
  0.71-0.83 for H ≥ 20, and the excess is
  concentrated on origins at 00-11 UTC, where forward true range is 1.10-1.24 × ATR14: a clock lag of the ATR, not a
  failure of the reflection law (the reflection ratio is 0.96-1.11 at d ≤ 3 on every set) [QM1; AG05 §0 rows 3-4].
  This agrees with E4 R4 (4.2-5.9 pp on CME 1h before learning). [L2; cause L4]
- **What the CME 1h scale does to the readouts built on p₀** (derived from the QM1 numbers; not measured on engine
  output) [AG05 §3 G, §14 D4]:
  - **Approaching (MATH F-32)** on NONE cells: at H = 20 the observed 0.5 crossing is at d ≈ 2.15-2.17 on CME 1h
    against the threshold 0.42156·√20 = 1.885, so Approaching is about 13% stricter in distance than intended
    (conservative: fewer flags, never more). On the 5m sets the crossing is 1.83-1.91, within ±3% of 1.885.
  - **ETA50 (MATH F-35):** at σ₁* 0.71-0.77 the true median time to touch is about (0.625/σ₁*)² ≈ 0.66-0.77 of the
    printed value before grid rounding, so ETA50 over-states it by about 1.3-1.5× (§10 G).
  - Ranking and the Draw Score are order statistics of a function monotone in d̃ and are not affected. [L4]
- **Discrete observation, synthetic (KB15-chk Part 2; H = 20, 200,000 paths per cell):** with one observation per bar
  (m = 1), the observed touch rate is far below the continuous p₀.

  | d | p₀ (continuous) | m = 1 | m = 4 | m = 64 | BGK-shifted, m = 1 |
  |---|---|---|---|---|---|
  | 0.5 | 0.858 | 0.758 | 0.807 | 0.846 | 0.757 |
  | 1 | 0.721 | 0.629 | 0.672 | 0.708 | 0.626 |
  | 2 | 0.474 | 0.401 | 0.434 | 0.465 | 0.398 |
  | 4 | 0.152 | 0.120 | 0.135 | 0.147 | 0.118 |

  The ratio P(max ≥ d)/P(X_H > d) is 1.58-1.76 at m = 1 and reaches 1.93-1.98 only at m = 64. The factor 2 of the
  reflection identity is a continuous-monitoring result. [L2]
- **What this explains and what it does not.** MATH F-34 (EX-06) names discrete observation as one candidate for the
  analytic race's +4-6 pp short-H over-prediction. Part 2 shows the size of the effect when the path is observed at
  closes (0.03-0.10 at H = 20). The touches in E17 T2/T3, in O1/O5 and in QM1 are resolved by highs and lows, which
  is near continuous, so discreteness is at most a small part of that bias. [L4] QM2's Gaussian control, scored at
  its own scale, puts the combined effect of discrete monitoring and ATR noise at about 1 pp or less [QM2; AG05 §4 E].
  [L2] The other candidates, as they now stand:
  - **The scale (added by QM4).** The main cause of E17's figure, as above. [L2 on QM1's grid]
  - (i) **√H scaling.** Band widths grow like H^α with α between 0.39 and 0.77 (E17 B4). With σ₁ = 0.625, √H scaling
    holds at H ≥ 20 on 1m, 5m and BTC 1h (β 0.84-0.99), but on CME 1h σ₁* rises with H [QM1]. [L2]
  - (ii) **Volatility mean reversion.** In ATR units, a low-volatility origin realises much larger moves than a
    high-volatility origin (E17 T4). That is what the E3 curve's lvr term (−0.573) absorbs. It is not needed to
    explain the mean error once the scale is right [AG05 §15 D1]; it remains a conditional (per-origin) error. [L4]
  - (iii) **The touch rule.** The engine's strict trade-through lowers the realised rate against a non-strict touch.
    E17's L1 used the non-strict rule; QM1 used the strict rule. The size of this difference is still untested
    ([AG05 §16 U7]; §15 Q3). [L5]

### H. Failure
- **Regime.** The prior under-predicts after quiet periods and over-predicts after loud ones (G ii).
- **Gaps and session breaks.** A gap through a level counts as a trade-through (O1). Over a weekend the Brownian time
  scale is wrong (KB12 §9).
- **Trends.** A real drift raises one side and lowers the other. Over the tested samples no drift was detectable,
  but the prior cannot react to one (OE50 can, §7).
- **Close-observed quantities.** Applied to anything resolved at closes, p₀ over-states by the Part 2 margin.
- **CME 1h hour of origin.** p₀ under-predicts by 5-6 pp on average at H ≥ 20, concentrated on 00-11 UTC origins
  (touch at d = 2, H = 20 7.2-13.3 pp above p₀; 12-23 UTC within −1.8 to +2.3 pp) [QM1 Q8]. OE50 corrects the level
  per distance bucket but averages over hours; clause (e′) keeps a session-biased cell from a K4 label
  [AG05 §3 H; MATH B12.3]. [L2]
- **Short custom H.** At H = 5 p₀ is too steep (β 0.58-0.80 on every real set) [QM1]. Whether OE50's per-bucket shifts
  restore the slope is untested [AG05 §16 U3]. [L2]
- **The wrong scale.** Using the SD of one-bar close changes as σ₁ turns the small under-prediction into a +2 to +10 pp
  over-prediction at H ≤ 20 [QM4]. The engine fixes σ₁ = 0.625 (MATH F-28), which is the correct choice here. [L2]

### I. Validation
- Done: E4 R4 (level error per stream); E17 T2 (BSS, CITL, by H, at E17's σ̂₁).
- Done by agent 05: per-H CITL and slope of the uncapped p₀ with the strict hi/lo rule on CME 1h, 5m, 1m and BTC 1h,
  every-bar origins, with a Gaussian control [QM1], and the re-scoring at E17's scale [QM4]. This was this section's
  "not done" item in the first draft; it settles the scale question.
- Not done: strict vs non-strict touch on the same data, and E17's pool selection at σ₁ = 0.625 ([AG05 §16 U7];
  §15 Q3). An hour-of-origin probe audit on CME 1h in Phase 6 is recommended by [AG05 §3 I].

### J. APEX integration
- M17: the fallback prior for ranking wherever no research curve applies (ARCH §8.2). INCLUDE-CORE as a K3 prior,
  never K4 by itself.
- M17: ETA50 (§10).
- M22: the zero-drift race series for position survival N(k) in F-58. **REMOVED by R-106.**
- The 0.95 cap of v2's `f_pot` is not used (uncapped, AI-4).

### K. Sources
[MATH §A3, F-28, EX-01, EX-02, B12.3]; [E4 §5.4]; [E17 T2, T4, B4, R10]; [atlas 13 §3.4]; [KB15-chk Parts 1-2];
[QM1]; [QM2]; [QM4]; [AG05 §0, §3, §15 D1, §16 U3, U7]; Broadie, Glasserman & Kou (1997); Siegmund (1979).

---

## 4. Competing outcomes: the zero-drift two-barrier race (spec §8.4 "competing risks")

### A. Concept
With an up target at a ATR and a down target (or stop) at b ATR, three things can happen within H bars: up first,
down first, or neither. Their probabilities form a joint distribution. [L4]

### B. Foundation
The two-barrier first-exit problem for Brownian motion has a classical Fourier-series solution [EDU; MATH F-34 states
it]. Competing risks and censoring are standard survival-analysis concepts [EDU].

### C. Mechanism
- As H → ∞ the race is always decided, and the conditional "up first" tends to b/(a + b), the martingale answer.
- At finite H a share N is still undecided. The undecided paths are mostly the ones far from both barriers, so P↑
  given decided is not b/(a + b): the nearer barrier is over-represented among decided races. [L2]

### D. Mathematics
Π(a, b; H) = b/L − Σ_{n≥1} [2(−1)^{n+1}/(nπ)]·sin(nπb/L)·exp(−n²π²σ₁²H/(2L²)), with L = a + b (F-34).
Π↑ = Π(a, b), Π↓ = Π(b, a), N = 1 − Π↑ − Π↓, P↑ = Π↑/(Π↑ + Π↓).

KB15-chk Part 3 (series values):

| a | b | H | Π↑ | Π↓ | N | P↑ | b/(a + b) |
|---|---|---|---|---|---|---|---|
| 1 | 2 | 20 | 0.6591 | 0.3257 | 0.0152 | 0.6692 | 0.6667 |
| 1.8 | 2.1 | 60 | 0.5381 | 0.4612 | 0.0006 | 0.5385 | 0.5385 |
| 3.23 | 5.03 | 60 | 0.4987 | 0.2812 | 0.2202 | 0.6394 | 0.6090 |
| 1 | 1 | 5 | 0.4428 | 0.4428 | 0.1144 | 0.5000 | 0.5000 |

### E. Data
- E17 T3: TEST pooled per family, F1 (b/(a + b)), F2 (this series with σ̂₁), F3 (per-H logistic).
- [study: quant_pot §2.3a]: 598,178 races (479,485 decided within H = 30) on 6 CME 5m futures.

### F. Implementation
- n_T series terms, chosen so that the first dropped term has decayed by e^(−40); the result is clamped to [0, b/L]
  (F-34).
- Displayed only in Detailed and Debug as the joint triple, "▲ first ≈0.50 · ▼ first ≈0.28 · neither within 60 bars
  ≈0.22 est. (distance race, zero drift)". P↑ appears only in Debug, labelled "of races decided within H".
- tiltUp = P_up/(P_up + P_dn) on T₊ and T₋ is a Detailed/Debug K3 readout (R-80).

### G. Reliability — results
- **Series vs simulation (KB15-chk Part 3):** at (1, 2, 20), a Monte Carlo with 64 sub-steps per bar gives up 0.6546
  and down 0.3262 against the series' 0.6591 and 0.3257. The BGK-shifted series gives 0.6519 and 0.3284. MATH EX-06
  reports 0.648 / 0.328 at 20 sub-steps and 0.600 / 0.331 at one step per bar. [L2]
- **Horizon matters for the conditional:** at (3.23, 5.03, 60), P↑ is 0.639 against the limit 0.609, and 22% of races
  are undecided. A horizon-blind b/(a + b) over-predicts by 35 pp at H = 5 and has BSS −0.59 to −0.73 there (E17 T3
  F1). [L2]
- **Analytic vs fitted (E17 T3):** F2 (this series with E17's σ̂₁, the SD of one-bar changes) ranks as well as the
  per-H logistic F3 (BSS within 0.034) but over-predicts by +4 to +6 pp at short H. F3 is calibrated in 31 of 32
  family × H cells. [L2]
- **The race as shipped (σ₁ = 0.625) on real bars [QM2]:** fixed brackets (1,1), (2,2), (1,2), (2,1) ATR, every-bar
  origins, long and short pooled, strict touch, ties stop-first, the seven QM1 sets and a Gaussian control.
  - The *split* is right: P(target first | decided) is within 1.7 pp of b/(a + b) on every set and bracket at H ≥ 20.
    The largest deviation, NQL 1h (1,1) at 0.484, is half the tie share: the O7 rule, not the market.
  - The *undecided share* is wrong at short H: observed N exceeds the series by up to 6.2 pp (four-bracket mean) at
    H = 5-20 (5m sets +1.6 to +4.4; CME 1h +4.6 to +6.2 at H = 5; BTC 1h +4.4 to +4.8), and by ≤ 1.0 pp at H ≥ 60.
    Each side is over-predicted by at most 3.6 pp. The control is −1.8 / −0.6 pp at H = 5 / 20.
  - Discrete monitoring explains at most about 1 pp of this (control at its own scale; KB15-chk Part 3's 64-sub-step
    run moves the (1, 2, 20) race by 0.4 pp). The rest is the shape of short-horizon moves: a 1-ATR bracket at H = 5
    leaves 0.154-0.292 undecided against 0.114 modelled, while a 2-ATR bracket leaves *fewer* (0.637-0.684 against
    0.695). [L2; attribution L4] [AG05 §4 E, §15 D2]
  - So §13 D7's statement that "the race's K3 values carry the short-H bias" holds in sign for the shipped race, but
    the bias sits in N (too many decisions) rather than in the split.
- **Scale choice [study: quant_pot]:** calibration slopes on 598,178 races were 1.20 for b/(a + b), 0.89 for the σ50
  driftless race, 0.69 for v2's drifting race, and 1.00 for a driftless race on a forward-variance clock σ_eff (best
  log loss; +4.29% over v2's race, CI +3.38 … +5.11%). The engine uses σ₁ = 0.625 ATR instead (§13 D7). [L2]
- **A race probability is not a trade-win probability:** used as P(net R > 0), the first-passage forecast has BSS
  −0.30 to −0.39 at H = 5, where 66% of trades end at the time exit; it is positive (+0.12 to +0.18) only at H ≥ 60
  (E17 T6). [L2]

### H. Failure
- **Mixed conditioning.** Printing P↑ beside N invites the reading Π↓ = 1 − P↑ − N, which is 0.14 where the truth is
  0.28 at (3.23, 5.03, 60) (RT_math, ARCH §8.5). Hence the joint triple.
- **Short H.** E17's F2 over-predicts by +4-6 pp (E17 T3, at E17's σ̂₁). The shipped series at 0.625 under-states
  "neither" by up to 6.2 pp at H ≤ 20 and over-states each side by at most 3.6 pp [QM2].
- **Same-bar ambiguity.** When both barriers lie inside one bar, the order is unknown. O7 resolves it stop-first
  (F-63). In the synthetic check such bars were too rare at a, b ≥ 1 ATR to move R at all (Part 4: O7 equal to R_bar
  to four decimals). On real bars they are not: the tie share of a (1,1) bracket is 0.004 (NQL 1m) to 0.032 (NQL 1h),
  and stop-first moves the (1,1) gross R by that amount to the third decimal [QM2]. [L2]

### I. Validation
- E17 T3 per family and H.
- The P6-B1 survival-weighted break cost tests N(k) on E12 positions (VP).
- No live calibration of the race in v1: O2a is never gated (ARCH §10.6).

### J. APEX integration
- M17 first-touch geometry: K3, Detailed/Debug, never on markers or alerts, never K4 in v1.
- M22 F-58 survival-weighted break cost uses N(k). **REMOVED by R-106.**
- v2's `f_raceAdj` and the race threshold: removed (LEDGER rows 167-168; ARCH D2 summary).

### K. Sources
[MATH §A3, F-34, F-58, EX-06]; [ARCH §8.5, §10.6, R-80]; [E17 T3, T6]; [atlas 13 §3.13]; [study: quant_pot §2.3a];
[KB15-chk Part 3]; [QM2]; [AG05 §4 E, §15 D2].

---

## 5. Direction is not profitability (spec §8.4)

### A. Concept
A high chance of reaching a target before a stop does not imply a positive expected return. Under zero drift the
chance and the payoff exactly offset. [L2]

### B. Foundation
- Optional stopping for a martingale at a bounded stopping time [EDU].
- Break-even hit rate of a fixed-payoff bet [EDU; KB21 §3].

### C. Mechanism
- **Gross.** The target-first probability b/(a + b) equals the gross break-even hit rate 1/(1 + a/b). For a driftless
  price, the expected exit price equals the entry price whatever the exit rule, as long as the exit time is bounded
  (time exit at H). [L2]
- **Net.** Costs are the only systematic term, so the zero-edge expectation is −CRR in O7's unit R = S (MATH §A3;
  EX-10).

### D. Mathematics
- E[R_gross] = (b/(a + b))·(a/b) − (a/(a + b))·1 = 0.
- Net: −c/S = −CRR (O7, R = S); −CRR/(1 + CRR) in E12's unit R = S + c. The two differ by < 0.002 R at CRR 0.03
  (EX-10; AI-17).
- **Simulation bias (KB15-chk Part 4).** A simulator that observes a discretised path but credits exits at the
  barrier ignores the overshoot. The expected bias is about 0.5826·σ_step·(P(stop first) − P(target first))/b, which
  is positive whenever the stop is hit more often.

### E. Data
- Real: E17 T6 (all valid TEST scenario origins); E2 C3; E16; [study: skeptic §0.4] (Monte Carlo and 7 datasets).
- Synthetic: KB15-chk Part 4 (H = 20, 64 sub-steps per bar).

### F. Implementation
- M22 prints break-even as a decimal ("break-even 0.55"), never as "%" (ARCH §7.1). **REMOVED by R-106.**
- O7 fills follow F-63: stop at I by touch (at the open on a gap), target with hi ≥ T + tick, same bar → stop first,
  time exit at H; net R charges costs once.

### G. Reliability — results
- **Synthetic (Part 4):** filled at the observed crossing, R_fill is −0.0024 … +0.0087 for every geometry (zero within
  2 se). Filled at the barrier, R_bar carries the overshoot bias. On the same paths, R_bar − R_fill equals the
  predicted bias to within 0.0001 in every geometry, so the formula in D is the whole of the difference:

  | a | b | R_fill | R_bar | R_bar − R_fill | predicted bias |
  |---|---|---|---|---|---|
  | 2 | 1 | +0.0087 | +0.0232 | +0.0145 | +0.0145 |
  | 3 | 1.5 | +0.0031 | +0.0130 | +0.0099 | +0.0098 |
  | 4 | 1 | +0.0019 | +0.0285 | +0.0266 | +0.0267 |
  | 1 | 2 | +0.0040 | −0.0035 | −0.0075 | −0.0075 |
  | 1 | 1 | −0.0024 | −0.0022 | +0.0002 | +0.0001 |

  [L2]
- **Real data:**
  - E17 T6: net mean R is negative in all 32 family × H cells; the CI lies below 0 in 22 and includes 0 in 10
    [R10b]; DSR ≤ 0.036 everywhere. First-passage success at H = 60 is 0.49-0.52 while P(net > 0) is 0.53-0.56; neither
    number is an edge. [L2]
  - E2 C3: −0.086 R (ARCH §9.1).
  - [study: skeptic]: v2's "EV" from decided races showed −0.62 R (2R target, σ√H = 1R) to −0.97 R (3R) where the
    truth is 0, a survivorship artefact (atlas 13 §3.19). [L2]
  - [QM2] (fixed brackets on every-bar origins, long and short pooled, exits credited at the barrier, time exit at
    C[t + H]): pooled gross R equals −(tie share)·(1 + a/b)/2 within about 2 batch-means SE on all seven real sets.
    At H = 60 that is −0.004 R (NQL 1m) to −0.032 R (NQL 1h) for the (1,1) bracket and −0.002 to −0.007 R for (2,2);
    the Gaussian control is −0.0003 and +0.0000. The identity of D holds on real bars, minus the stop-first tie rule
    (O7, F-63), which costs more on 1h than on 1m (1-ATR barriers fall inside one bar more often there [L4]). Long and short
    means differ by the sample drift (CL 5m (2,2): long +0.031 to +0.036, short −0.036 to −0.042), so neither side
    alone is evidence of an edge. [L2] [AG05 §4 E]

### H. Failure
- A "win rate" shown without the break-even beside it.
- EV computed from decided races only (survivorship; §10).
- A backtest that credits fills at barriers on coarse simulated paths (D).
- Treating a direction label as a profitable forecast; spec §8.4 forbids it.

### I. Validation
- P6-M1 (markers not worse than random entries) with the placebo ledger and the three-way verdict (VP; KB14 §7).
  Out of scope after R-106 (VP DEV-56).
- Any synthetic harness must credit exits at the observed crossing or model gap-through explicitly (D).

### J. APEX integration
- M22 break-even and CRR (L2); M23 O7 ledger with mirror and placebo (R). **Both REMOVED by R-106**; the
  identity itself stays the reason no direction label is shown as a profitable forecast (spec §8.4).
- EV readouts: EXCLUDE (atlas 13 §3.19 REPLACE; ARCH §12.8).

### K. Sources
[MATH §A3, F-63, EX-10, AI-17]; [E17 T6, R10b]; [E2 C3]; [atlas 13 §3.19]; [study: skeptic §0.4];
[KB15-chk Part 4]; [KB21 §3]; [QM2]; [AG05 §4 E].

---

## 6. Priors: which number the chart starts from (spec §8.5 "prior probabilities", "regime-specific priors")

### A. Concept
Before any outcome on this chart has resolved, the engine needs a reach estimate for every candidate. That estimate,
the prior, also orders the candidates. The question is which frozen prior is closest to the truth for this instrument
class, timeframe and horizon. [L4]

### B. Foundation
- Bayesian prior specification and shrinkage [EDU; MATH §A4].
- A frozen, pooled fit used out of sample is the deployment pattern of KB19 §7.

### C. Mechanism
- **Prior hierarchy (ARCH §8.2; A-9):**
  - the E3 B.7 "5m-like" curve as a RESEARCH K3 prior for EQIDX/ENERGY at ≤ 15m and H = 60;
  - p₀ everywhere else;
  - OE50 ON over either (§7).
- **Ranking reads only the frozen prior** (principle 10). Learned state changes what a number reads, never which
  target is chosen, so OE50 noise cannot reorder targets. [L4]

### D. Mathematics
- **RESEARCH curve (F-29):** η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr; p_prior = 1/(1 + e^(−η)).
- It is monotone on [0.25, 6] because the turning point exp(−β1/(2β2)) = 0.0485 ATR lies below 0.25 (EX-03). Within a
  side the rank is therefore the distance order for any lvr.
- EX-03 at lvr 0, for d = 0.5 / 1 / 2 / 4: 0.900 / 0.825 / 0.676 / 0.439. Compare p₀ at H = 60: 0.918 / 0.836 /
  0.680 / 0.409.

### E. Data
- E3 B.7: pooled in-sample fit on CME index/energy 5m, 2025-26, with out-of-sample transfer checked.
- E15: 12 datasets (HEUR0-2).
- E4 R4: cross-market prior (XP) built from other CME symbols in non-overlapping periods.

### F. Implementation
Coefficients are frozen constants (F-29), and the prior cell is NONE until lvr is valid (F-03). The 1h-like curve
and any curve at H ≠ 60 are not used.

### G. Reliability — results
- **RESEARCH curve:** leave-one-instrument-out level within ±4.3 pp on 6 of 6 held-out 5m instruments (ECE 0.02-0.05;
  F-29). [L2]
- **1h-like curve rejected:** it rests on ≈78% BTC rows and under-predicts CME 1h by 6.6-10.5 pp (A-9). [L2]
- **Fitted surfaces beat the analytic form:** a HEUR2-type surface (spline in ln d plus lvr) beat the
  Platt-recalibrated σ50 PoT on 9 of 12 datasets (11 of 12 by point estimate, 87% of 47 walk-forward folds). A frozen
  pooled version is within +0.25% (median) of per-dataset fits, with slope 1.02 (E15 D3.1, R10b). [L2]
- **A shipped prior beats on-chart learning when it is right:** on CME the cross-market prior XP without learning had
  the best log loss of all pipelines; its error against leave-stream-out truth was 0.3-1.1 pp on 1h and 0.3-0.6 pp on
  5m. A CME 1h prior applied to BTC was 4.4-5.7 pp off (E4 §5.4 #4 and its first table). [L2]
- **Atlas 13's empirical backbone** (the driftless, distance-matched surface that v2 learns on the chart) is
  calibrated on clean data: slope 0.93-1.04, CITL −1.4 to +2.0 pp on 13 datasets [study: calib_ml]; slope 0.99, ECE
  0.004 on ≈1.2M rows [study: quant_pot]. ARCH does not ship it as the producer (§13 D2). [L2]

### H. Failure
- **Unvalidated markets** (no FX, equity or options data): the OTHER class stays on p₀ + OE50 with "unvalidated
  market" in K3 tooltips (R-15).
- **Wrong class.** Applying a curve outside its class (the BTC/CME asymmetry above).
- **Horizon transfer.** Any prior used at another H: a 5-bar surface used at 60 bars under-predicts by 42-45 pp (E17
  B2; KB20 §7).

### I. Validation
- Done: E3 B.7 LOIO; E15 D3.1 walk-forward.
- Phase 6: P6-P1 runs OE50 over an injected-error prior.
- A fresh-data test of any further pooled surface before use (E15 D3.3).

### J. APEX integration
- M17 (frozen prior, ranking, K3 display). INCLUDE-CORE: p₀ and the E3 B.7 5m-like curve.
- RESEARCH-ONLY: a HEUR2-type surface per asset class and timeframe, pending a fresh-data test.
- EXCLUDE: the 1h-like curve; on-chart empirical surfaces as the ranking input (they are learned state).

### K. Sources
[ARCH §8.2, principle 10, A-9, R-15]; [MATH F-03, F-29, EX-03]; [E3 B.7]; [E4 §5.4]; [E15 D3.1, D3.3, R10b];
[atlas 13 §3.4].

---

## 7. On-chart learning: the OE50 level learner, its projection, and the learners that were rejected (spec §8.5, §17.1)

### A. Concept
The frozen prior can be off by a level on this chart. A level learner moves the displayed value toward this chart's
observed hit rate, by an amount that grows with the evidence. [L4]

### B. Foundation
- **Beta-Binomial posterior mean** with a prior worth m pseudo-outcomes [EDU; MATH §A4].
- **Platt scaling:** a logistic map σ(a + b·logit p) (Platt 1999) [PR, unverified as cited by the studies]. Applied to
  logit p it contains the identity, so it can leave a calibrated forecast untouched [study: calib_ml #12].
- **Online Platt scaling** with an Online Newton Step and regret guarantees: Gupta & Ramdas (2023, ICML) [PR,
  study-verified].
- **Isotonic and binned recalibration:** the crossover with Platt is at around 1,000 points (Niculescu-Mizil & Caruana
  2005) [PR, wording not re-verified by the study].

### C. Mechanism
- OE50 adds, to every forecast in distance bucket b, the bucket's shrunk observed-minus-expected rate. With few
  outcomes the shift is near 0; with many it approaches the raw residual. [L2]
- **Count bars, not probes.** One price move resolves every probe of an issue bar together, so 14 probes per bar are
  far from 14 independent outcomes. Learners must be sized in bars or effective counts (E4 §5.4 #1). [L2]
- **The level only.** OE50 corrects the bucket average, not the shape inside a bucket, nor errors confined to one
  volatility tercile or session. A ±0.10 error in one tercile stays ≈ ±0.067 off there (RT_math). That is why the
  gate tests the current cell (§9). [L4]

### D. Mathematics
- shift_b = (K_b − E_b)/(50 + n_b); p_disp = clamp(p_prior + shift_{b(i)}, 0.01, 0.99) (F-50).
- **Identity:** with a Beta prior centred on the mean forecast and worth m = 50, the posterior mean minus the prior
  mean equals (K − E)/(m + n). KB15-chk Part 5: n 200, K 130, E 120 gives 0.0400 both ways (EX-18).
- **Monotone projection:** weighted pool-adjacent-violators on the seven shifts (non-increasing in b, weights
  50 + n_b). Because p_prior decreases with d, a farther target can then never show a higher value than a nearer one.
  Applying PAV to p_disp at the bucket midpoints does not deliver this at bucket edges: p_disp(1.7499) = 0.712 <
  p_disp(1.7501) = 0.782 (MATH AI-2, EX-18).
- **Drift audit (F-51):** S₀ = Σ(y − p_prior) with its block variance V₀. It fires when abs(S₀)/n − u(V₀)/n > 0 and
  clears when abs(S₀)/n < 0.01. In v1 it is a Debug readout, because OE50 is ON anyway.

### E. Data
- E4 R4: CME 1h/5m and BTC streams, random and pre-registered grid probe designs.
- [R8-G]: calib_ml's stored probes, 13 clean sets plus a roll-gapped GC 1h chart. Exploratory.

### F. Implementation
- Sufficient statistics (n_b, K_b, E_b) live in the block ring (F-49); updates are cohort-delayed (a probe enters at
  t + H, E4 BB50c).
- ON for every cell at launch, because every cell is NONE or RESEARCH (ARCH §10.3).

### G. Reliability — results
- **OE50 (E4 §5.4; Δ log loss, negative = better):**
  - never worse than the Brownian prior RAW it starts from by more than 0.85% (H = 60: +0.58% / +0.85% on 5m,
    +0.08% / +0.23% on BTC, random / grid design);
  - better than a bucketed Beta-Binomial by 0.44-0.75% in the random design (CIs exclude 0), tied in the grid design;
  - it repairs a wrong prior: BTC with a CME prior, XP_OE50 vs XP −0.93% / −1.39% (random design), −1.25% / −1.18%
    (grid);
  - it costs +0.33% to +1.32% where the prior is already right (XP_OE50 vs XP on CME, where XP without learning had
    the best log loss of all pipelines). [L2]
- **Time to settle:** ≈200-600 bars of resolved history for the median stream to stay below 5 pp error, and ≈2,400
  bars to reach 1-2 pp. The 90th-percentile BTC stream needs 3,200-3,700 bars (E4 §5.4 #1). [L2]
- **Per-bucket design effect:** 1.3-2.1 with sparse probing, but 3.8-12.5 in the grid design that a fixed-level
  ledger resembles. At H = 20, ±10 pp then needs about 400 resolved outcomes per bucket, ≈200 bars (E4 §5.4 R10).
  [L2]
- **Isotonic and 10-bin recalibration on the chart:** worse than their own prior in 48 of 48 comparisons by +0.14% to
  +20% (point estimates; 3 CIs include 0). They never get below ≈3.6 pp error in the random design or 5-10 pp in the
  grid design (E4 §5.4 #2). [L2]
- **The GC 1h broken base [R8-G; atlas 13 §0.3]** (roll-gapped chart; raw CITL −6.0 pp, −4.25 pp after the first 300
  probes [study: calib_ml]). Log-loss change vs the raw backbone, in R8-G's sign convention (+ = better, the opposite
  of E4's Δ log loss above):

  | Calibrator | 13 clean sets | GC 1h |
  |---|---|---|
  | Online Platt (ONS), ungated | −0.62 … −1.79% (13/13 worse) | +5.60% |
  | Gated online Platt | 0.00 … −0.04% (12/13 exactly 0) | +5.59% |
  | OE50 (7 buckets) | −0.02 … −0.59% (13/13 worse) | −1.00% |
  | Gated OE50 | 0.00 … −0.07% | −1.09% |
  | Isotonic in a 1,000-probe buffer | −1.63 … −2.95% | +0.28% |

  OE50 made the broken base worse while the slope-fitting gated Platt repaired it. That conflicts with E4's BTC
  repair; the conflict is open (atlas 13 Q6, P4). Possible reasons [L5, untested]:
  - the roll gaps produce an error that varies within buckets or over time, which a trailing level shift chases;
  - the error is in scale (slope), which a level shift cannot fix.
- **Gate lock-in:** gated OE50 on GC 1h opened on a favourable stretch and then lost (−1.09%) [R8-G]. [L2]

### H. Failure
- A learner on a prior that is already right adds noise (0.3-1.3%).
- Per-bucket levels leave cell errors (C).
- Probe-counted buffers: a 1,000-probe buffer spans ≈70 bars in the grid design, which drives isotonic and binned
  recalibration to 15-30 pp error (E4 §5.4 #1).
- Roll-gapped data (G); stacked learners on one outcome (J).

### I. Validation
- P6-P1 runs OE50 as built over injected prior errors, including tercile- and session-only ones (§9 I).
- The PAV projection is untested; P6-P1 reports its effect (ARCH §19 table).
- Atlas 13 P4 (gated OE50 vs gated Platt on a cross-asset prior) decides the Phase 6 challenger (C-06).

### J. APEX integration
- M21 OE50 + PAV: INCLUDE-CORE, ON at launch.
- Gated online Platt: Phase 6 challenger only (C-06).
- One learner per outcome; ensembles of calibrators are not used (spec §17.3 "only combine independently useful
  models").
- EXCLUDE: online isotonic, 10-bin recalibration, Beta and temperature scaling, SGD, naive-Bayes lifts, v2
  `f_calMult` and `f_raceAdj` (ARCH §10.3; LEDGER rows 167-168).

### K. Sources
[ARCH §10.3, principle 10]; [MATH §A4, F-49 to F-51, EX-18, AI-2]; [E4 §5.4, R10]; [atlas 13 §0.3, §3.12-§3.14,
P4, Q6]; [R8-G]; [study: calib_ml #12]; [LEDGER C-06, rows 165, 167-168]; [KB15-chk Part 5]; Gupta & Ramdas (2023);
Platt (1999); Niculescu-Mizil & Caruana (2005).

---

## 8. Proper scores and calibration metrics (spec §17.1)

### A. Concept
A scoring rule turns a forecast and an outcome into a number. It is *proper* when the forecaster minimises the
expected score by reporting the true probability. Proper scores compare forecasts; calibration metrics diagnose how
a forecast is wrong. [L2]

### B. Foundation
- **Brier score:** Brier (1950) [PR, search-verified].
- **Reliability-resolution-uncertainty partition:** Murphy (1973) [PR, search-verified].
- **Within-bin components:** two extra terms, Stephenson, Coelho & Jolliffe (2008) [PR, search-verified].
- **Properness, the logarithmic score and the interval score:** Gneiting & Raftery (2007) [PR, search-verified].
- **Calibration hierarchy** (mean, weak, moderate, strong): Van Calster et al. (2016) [PR, study-verified, abstract].
- **ECE bias in small samples:** Kumar, Liang & Ma (2019); Roelofs et al. (2020) [PRE, study-verified, abstracts].
- **The calibration slope** as a logistic fit of y on logit p: Cox (1958) [PR, unverified].

### C. Mechanism
- **Brier vs log loss.** Brier is bounded and decomposes into readable parts. Log loss punishes confident errors
  without bound (KB18 §4). Both are proper, so either can rank models; APEX's acceptance tests use log loss, with
  Brier skill reported beside it. [L2]
- **The reference forecast matters.** Skill against p₀ ("does distance-matched modelling help?") and calibration of p₀
  are different claims (atlas 13 §3.3). Skill against climatology mostly measures that distance matters. [L4]
- **ECE is biased upward** for a perfect forecast: each bin's |ȳ − p̄| has a positive expectation. The bias shrinks
  like 1/√n per bin and grows with the design effect. [L2]

### D. Mathematics
- Brier BS = (1/n)·Σ(p − y)². Log loss LL = −(1/n)·Σ[y·ln p + (1 − y)·ln(1 − p)]. BSS = 1 − BS/BS_ref.
- **Generalised decomposition** over K bins (bin mean forecast p̄_k, bin hit rate ȳ_k, overall ȳ):
  BS = REL − RES + UNC + WBV − 2·WBC, with
  - REL = (1/n)·Σ n_k(p̄_k − ȳ_k)²;
  - RES = (1/n)·Σ n_k(ȳ_k − ȳ)²;
  - UNC = ȳ(1 − ȳ);
  - WBV = (1/n)·ΣΣ(p_ki − p̄_k)²;
  - WBC = (1/n)·ΣΣ(p_ki − p̄_k)(y_ki − ȳ_k).

  It follows by splitting p − y = (p − p̄_k) + (p̄_k − ȳ_k) + (ȳ_k − y) within each bin; only the first and third
  terms have a non-zero cross product. Murphy's three-term form is the case WBV = WBC = 0 (forecasts constant within
  bins). The form with "−2·WBC" is this derivation; the published paper was found but its algebra was not re-read
  here.
- **Calibration in the large:** CITL = mean(y − p̂) (ARCH sign; S = n·CITL).
- **Calibration slope:** b̂ in logit P(y = 1) = a + b·logit p̂, fitted by IRLS on 20 logit bins (F-52); b̂ < 1 means
  over-confident.
- **ECE** = Σ_k (n_k/n)·|ȳ_k − p̄_k| over 10 fixed-width bins. Noise floor for a perfect forecast:
  ≈ Σ_k (n_k/n)·√(2/π)·√(deff·p̄_k(1 − p̄_k)/n_k) (F-54).

### E. Data
- Offline scoring in E3, E4, E15 and E17; [R8-G] gate operating characteristics.
- KB15-chk Part 7: 2,000 replications of a perfectly calibrated iid forecast, p ~ U(0.05, 0.95), 10 bins.

### F. Implementation
- On chart: the slope (F-52, refreshed every 50 bars) and the ECE readout beside its floor (F-54). The ECE appears in
  Debug only, with ≥ 2,000 records over ≥ 1,000 bars.
- No Brier or log loss is shown on the chart. Both are computed offline by the harness (E5 library; KB14 §11).

### G. Reliability — results
- **ECE floor (KB15-chk Part 7), iid:** median ECE of a perfect forecast vs the F-54 floor formula at deff 1:

  | n | median ECE | p90 | F-54 floor |
  |---|---|---|---|
  | 500 | 4.57 pp | 6.15 | 4.63 |
  | 1,000 | 3.24 | 4.33 | 3.28 |
  | 2,000 | 2.30 | 3.11 | 2.32 |
  | 4,000 | 1.62 | 2.21 | 1.64 |

  The formula tracks the median within 0.06 pp. [L2]
- **Grid probing raises the floor:** E4 R10 measured 5.5-8.7 pp at 1,000 outcomes (p90 8.8-18.0), against 2.8-3.3 pp
  for sparse probing. That is roughly the iid value times √deff for deff ≈ 3-7. [L2]
- **ECE gates false-label [R8-G]:** "n ≥ 200 and ECE ≤ 5 pp" labelled materially miscalibrated forecasts on 7.8% of
  checks and 36.3% of streams, against 0.3% and 2.0% for the confidence-sequence gate. [L2]
- **Slope finds over-confidence that ECE hides:** v2's σ50 PoT has slope 0.51-0.73 (E15 D3); the gate rejects
  that outside [0.75, 1.33]. [L2]
- **Pooled vs per-dataset calibration:** E17's L2 surface is calibrated on the pooled criterion at all 8 H in all 4
  families, but per dataset it is outside the ECE/CITL bounds in 29 of 136 cells (ES 1h CITL +0.046 to +0.071 at
  H ≥ 40) (E17 T2 R10). Pooled calibration does not certify one chart. [L2]

### H. Failure
- A displayed ECE read as calibration error without its floor.
- A Brier score compared across horizons or base rates (UNC differs).
- Skill quoted against climatology only.
- Bin-count choices that change REL: the reason for WBV/WBC.

### I. Validation
- The harness's proper scores and DM tests (KB14 §8; KB16 §11).
- P6-P1b tests a debiased ECE veto (ECE_obs − simulated ECE₀). It is adopted only if its false-veto rate on
  calibrated streams is ≤ 2% and it lowers the false-label rate (VP).

### J. APEX integration
- M21 slope: INCLUDE-CORE (clause d).
- M26 ECE readout: Debug only. ECE as a gate: EXCLUDE (A-6).
- Brier/log loss: offline acceptance metrics only, never displayed.

### K. Sources
[MATH F-52, F-54]; [ARCH §10.5, A-6]; [E4 §5.4 R10]; [E15 D3]; [E17 T2 R10]; [atlas 13 §3.3, §3.6, §0.3]; [R8-G];
[KB15-chk Part 7]; [KB18 §4]; Brier (1950); Murphy (1973); Stephenson, Coelho & Jolliffe (2008); Gneiting & Raftery
(2007); Van Calster et al. (2016); Kumar, Liang & Ma (2019); Roelofs et al. (2020); Cox (1958).

---

## 9. The K3 → K4 gate: an equivalence test with an anytime margin (spec §17.1)

### A. Concept
A model estimate earns the word "probability" on this chart only after this chart's own resolved outcomes show that
it is calibrated, within a stated tolerance, in the cell the user is looking at. It loses the word as soon as that
stops being true. [L4]

### B. Foundation
- **Equivalence testing:** to claim "calibrated within ±δ", the confidence region must lie inside ±δ. Failing to
  reject miscalibration is not enough [EDU].
- **Anytime validity:** the normal-mixture confidence sequence (Howard, Ramdas, McAuliffe & Sekhon 2021) [PR,
  study-verified] lets the gate be checked on every bar. KB14 §7 holds its arithmetic and the sliding-window caveat.
- **Sample minimum:** ≥ 100 events for assessing calibration (Collins, Ogundimu & Altman 2016) [PR, study-verified,
  abstract].

### C. Mechanism
- Clause (c) asks whether the whole window is calibrated; clauses (e) and (e′) ask the same of the current volatility
  tercile and session cell.
- Clause (d) catches over- and under-confidence that a level check misses. Clause (f) guards the selected targets.
  Clauses (a) and (g) make sure enough independent outcomes stand behind the number.
- Every count is divided by deff, because probes overlap (KB14 §5). [L4]

### D. Mathematics
Statistics over the window 𝒲 on the frozen p̂: n, k, S = Σ(y − p̂); G closed blocks; V = G/(G − 1)·Σ(E_g − N_g·ē)²;
deff = max(1, V/Σp̂(1 − p̂)); u(v) = √((v + ρ)·ln((v + ρ)/(ρα²))), ρ = 10, α = 0.05.

| Clause | ON requires | Source |
|---|---|---|
| (a) sample | k/deff ≥ 100, (n − k)/deff ≥ 100, G ≥ 20, span ≥ 1,000 bars, ≥ 500 distinct issue bars | atlas 13 (a); E4 §6.4 |
| (b) frozen | the graded number is the bar-close displayed value, uncapped | atlas 13 (b) |
| (c) CITL | abs(S)/n + u(V)/n ≤ 0.05 | atlas 13 (c) |
| (d) slope | b̂ ∈ [0.8, 1.25] (F-52) | atlas 13 (d) |
| (e) tercile | the (c) inequality on the current tercile's records | RT_math, A-22 |
| (e′) session, charts ≤ 1h | the (c) inequality on the current session bucket | E3 B.6; A-8 |
| (f) selected | once N_sel/deff ≥ 30: not (abs(S_sel)/N_sel − u(V_sel)/N_sel > 0.05) | atlas 13 (f) |
| (g) bucket | n_b/deff ≥ 150 for the displayed target's bucket | E4 §6.4 |

- **OFF** when (c), (e) or (e′) fails at 0.06, b̂ ∉ [0.75, 1.33], or (a) or (f) fails.
- **Interval** beside a K4 number: hw = max(0.05, 1.96·√(deff·p(1 − p)/n_b)) (F-53).
- **Sample arithmetic (KB15-chk Part 6; V = deff·n·0.21):** u(10) 11.56, u(100) 30.38, u(1,000) 103.50, u(10,000)
  359.35.

  | | deff 1 | deff 5 | deff 8 |
  |---|---|---|---|
  | n for S = 0 exactly | 789 | 5,172 | 8,949 |
  | n with a true CITL of 2 pp | 2,361 | 15,638 | 26,901 |
  | n for P(pass) = ½, calibrated display | 1,199 | 7,536 | 12,848 |

  These reproduce MATH EX-19 exactly.

### E. Data
- [R8-G]: 25 clean "charts" (18 CME 5m streams of 5,000 bars, 6 1h sets, S&P daily) × 6 forecast variants, giving
  102 materially miscalibrated stream-variants; checks every 25 bars.
- RT_math: 150 zero-drift streams each at 10,000 and 20,000 bars, H = 60, 14 probe slots per issue bar.

### F. Implementation
- One gate per H on the O5 window. O1 reads the O5 shift, and clause (f) grades the role-1 subset (R-89).
- Running sums over the block ring: O(142) per resolution bar (ARCH §10.4).
- Evaluated on resolution bars only.

### G. Reliability — results
- **Atlas 13's gate GC5 (clauses a-d, no cell clauses) [R8-G]:**
  - false label on 0.3% of checks (1.0% among checks where the sample clauses held) and on 2.0% of streams (2
    under-confident 1h streams, slope 1.34-1.35);
  - availability on a calibrated backbone: 58.8% of the last 1,000 bars (1h 100%; 5m 43%, median 19%; first label
    after a median 2,500 bars on 1h and 3,825 on 5m);
  - a ±3 pp version was almost never available (9.7%). [L2]
- **Cell clauses as equivalences (RT_math):** written as "no proven bias", (e)/(e′) left K4 ON with the current cell
  off by > 0.05 in 72-86% (one-tercile ±0.10) and 96-99% (one-session ±0.10) of streams. The equivalence form blocked
  every such stream and was ON at the end of 95% (10k bars) and 100% (20k bars) of calibrated streams. [L2]
- **Design effect of the probe layout alone:** 3.8 for S over a 10,000-bar window with 14 slots per issue bar (2.2 with
  8), because up- and down-side residuals of one path cancel; a persistent tercile bias raised it to 8.6-8.9. V
  under-states Var(S) by 5-9% (RT_math). KB14 §5 G finds −4 to −9% at blocks of 4H with its own estimator. [L2]
- **Sliding windows:** the anytime guarantee holds for a cumulative sum. On a 14,000-record sliding window checked
  every 280 records, the chance of ever crossing under H₀ rose from 1.8% over one window to 3.5% over four (ARCH
  §10.5 notes; KB14 §7). [L2]
- **What availability means:** at deff 5, a display with a true 2 pp bias needs ≈15,600 records before (c) can pass.
  A slightly biased display keeps showing "Draw Score" for a long time; that is the gate doing its job. [L4]

### H. Failure
- **Thin cells.** Equivalence per cell means K4 appears late and stays OFF in thin cells, such as the "other" session
  bucket.
- **Clause (f)** is still a fail-open "not proven" guard. If P6-P1 shows a role-1 false-label rate > 2%, it becomes an
  equivalence (ARCH, RT_math review, open item 2).
- **Hysteresis** (0.06 off, [0.75, 1.33]) is untested.
- **Overall deff in (g)** is a flagged simplification.
- **Narrow CS:** V's 5-9% under-statement makes the CS ≈3-5% narrow.

### I. Validation
P6-P1 is decisive:
- 1,000 synthetic streams per pattern, 20,000 bars each, with Brownian-bridge highs and lows, Markov volatility
  levels, a session clock and OE50 running;
- patterns: δ ∈ {0, ±0.02, ±0.05, ±0.07, ±0.10}, plus tercile-only and session-only ±0.10;
- pass: FLR_ever ≤ 2% for every |δ| = 0.10 pattern; availability reported for δ = 0 and |δ| = 0.02;
- falsifier W4 re-tunes W_cal and the off-threshold under a PBO check; if nothing passes, K4 stays disabled and the
  chart shows the Draw Score only (VP; AC-11).

### J. APEX integration
M21, INCLUDE-CORE, for O5/O1 at the selected H. Draw Score (K2) is the fallback display whenever the gate is OFF.
The race (O2a) is never gated in v1 (ARCH §10.6).

### K. Sources
[ARCH §10.4-§10.6, R-89, A-6, A-8, A-22]; [MATH B12.3, F-52, F-53, EX-19, EX-20, AI-11]; [atlas 13 §0.3, §3.17-§3.18];
[R8-G]; [E4 §6.4]; [VP P6-P1, P6-P1b, AC-11]; [KB14 §5-§7]; [KB15-chk Part 6]; Howard et al. (2021); Collins,
Ogundimu & Altman (2016).

---

## 10. Survivorship-free readouts: time to touch and what is never shown (spec §8.4 "survival analysis", "censored outcomes")

### A. Concept
"How long until the target is reached?" has an honest answer only over all paths, including the ones that never
reach it. Statistics computed over successes only are biased toward speed and toward small adverse excursions. [L2]

### B. Foundation
Survival analysis and right-censoring [EDU]. For a driftless walk, the unconditional time to reach d has a heavy
right tail: the median exists, the mean does not.

### C. Mechanism
- Conditioning on "hit within H" removes every slow path, so the conditional median time is short whatever the
  distance.
- An unconditional median that exceeds H must be shown as "> H", a right-censored label. [L2]

### D. Mathematics
ETA50(d) = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d, H′) ≥ 0.5}, equivalent to the smallest grid H′ ≥
(d/0.42156)². It reads "> 120 bars" when d > 4.618 (F-35). EX-12: d 1.0 → 10; 1.8 → 20; 3.0 → 60; 4.7 → "> 120".

### E. Data
[study: skeptic; quant_pot] via atlas 13 §3.19: v2's ETA|hit, heat|hit and EV were compared with unconditional truth
on CME data and with Monte Carlo.

### F. Implementation
- Code 999 means "> 120 bars": a label, never averaged or plotted as bars (R-63). The tooltip says "model,
  unconditional".
- Type K3 · L4.

### G. Reliability — results
- v2's ETA|hit showed 9 bars at 2 ATR where the true unconditional median was 19-25 bars (Brownian 8.8 conditional vs
  22.5 unconditional at H = 30, R10). At 3 ATR it showed 12-13 bars where the truth is "> 30" (atlas 13 §3.19). [L2]
- EV from decided races: −0.62 R to −0.97 R where the truth is 0 (§5 G). [L2]
- **ETA50 on CME 1h NONE cells** inherits p₀'s scale error (§3 G): with the implied scale σ₁* ≈ 0.71-0.77 at d = 2
  (QM1), the true median time is about 0.66-0.77 of the printed ETA50, an over-statement of about 1.3-1.5×. On 1m,
  5m and BTC 1h σ₁* is 0.608-0.661 and the printed value is within about 11% (ratio 0.89-1.06, computed from QM1's
  σ₁*). The bias is conservative in the sense that ETA50 says "later", never "sooner", on CME 1h. MATH F-35 records it;
  no formula change in v1 [AG05 §3 G, §14 D4]. [L4, derived from L2 numbers]

### H. Failure
- Any "given hit" statistic on a HUD.
- Averaging a censored code.
- A Brownian ETA applied across a session break.

### I. Validation
Atlas 13 P7 (unconditional ETA and heat unbiased on fresh ledgers: median error ≤ 2 bars or matching "> H") is
pre-registered but not in VP. ETA50 is an analytic K3 readout, not a ledger statistic, so v1 relies on the F-28
accuracy (§3 G).

### J. APEX integration
- M17 ETA50: INCLUDE-CORE (K3, Detailed).
- EXCLUDE: ETA|hit, heat|hit, EV from decided races (ARCH §18; atlas 13 §3.19).

### K. Sources
[MATH F-35, EX-12]; [ARCH §8.5, R-63]; [atlas 13 §3.19, P7]; [study: skeptic §0.4; quant_pot].

---

## 11. Displaying a probability: uncertainty, intervals and wording (spec §17.2)

### A. Concept
A displayed number has several layers of uncertainty:
- **aleatoric** (the event is random even with a perfect model);
- **parameter** (the shift and the calibration are estimated from few effective outcomes);
- **model** (the prior's functional form);
- **regime** (the window may not represent the next H bars);
- **data** (feed errors, roll gaps).

The display must state the part it can quantify and not hide the rest. [L4]

### B. Foundation
Spec §17.2 lists these layers. Spec §17.2's last lines forbid a percentage used "merely to make the interface look
advanced".

### C. Mechanism

| Layer | Handled by |
|---|---|
| Aleatoric | the probability itself |
| Parameter | the ± interval (F-53) and the effective-count clauses |
| Model | the K3 label and the gate (d) slope |
| Regime | clauses (e)/(e′), the tercile-keyed cone, the shock block |
| Data | the integrity flags and the drift audit |

[L4]

### D. Mathematics
F-53: hw = max(0.05, 1.96·√(deff·p(1 − p)/n_b)). EX-20: p 0.64, n_b 900, deff 5 → ±7.0 pp; n_b 2,000 → ±5.0 (the
floor). The floor equals the gate's certified tolerance, so the interval is never narrower than what was tested.

### E. Data
E4's per-bucket design effects (1.3-2.1 random, 3.8-12.5 grid) size the deff factor (§7 G).

### F. Implementation
- K4 label: "PoT 60b 64% ±7" (horizon, value, interval).
- K3 tooltip: "reach ≈0.62 est. · model, not calibrated on this chart · source p₀ / research (CME 5m)".
- R: "51% [40-62] · n 80".
- Unvalidated markets add "unvalidated market" (R-15).

### G. Reliability — results
- With a Wald interval, coverage at extreme p and small effective n collapses: 0.456 at n = 20, p = 0.97 (KB14 §6 G).
  The 5 pp floor plus clause (g) (n_b/deff ≥ 150) keep F-53 out of that region. [L2]
- With deff 5 and n_b = 900 the honest interval is ±7 pp. An iid interval would print ±3.1 pp. [L2]

### H. Failure
- An interval computed on raw counts.
- A K3 value given a "%" because it "looks calibrated".
- A probability shown without its horizon.

### I. Validation
Lints (ARCH §7.3); VP string tests; P6-P1 for the interval's tolerance.

### J. APEX integration
M25 (`f_fmtProb`), M21 (F-53), M26. INCLUDE-CORE.

### K. Sources
[ARCH §7.1, §7.3, §10.5, R-15]; [MATH F-53, EX-20]; [E4 §5.4]; [KB14 §6].

---

## 12. Conclusions

| Tool | Verdict | Where |
|---|---|---|
| Outcome registry; typed numbers K1-K4/R; frozen bar-close grading | INCLUDE-CORE | M21, M25 |
| Driftless touch prior p₀ (uncapped) and the E3 B.7 5m-like RESEARCH curve | INCLUDE-CORE (K3) | M17 |
| Zero-drift race as a joint triple; ETA50 | INCLUDE-CORE (K3, Detailed/Debug) | M17 (M22 REMOVED by R-106) |
| OE50 + PAV on shifts; drift audit | INCLUDE-CORE (ON at launch); PAV untested | M21 |
| K3 → K4 gate with equivalence clauses (c), (e), (e′); slope (d); deff-adjusted interval | INCLUDE-CORE | M21 |
| ECE beside its noise floor | Debug readout only | M26 |
| Gated online Platt | Phase 6 challenger (C-06; atlas 13 P4) | — |
| HEUR2-type fitted surface per class | RESEARCH-ONLY until a fresh-data test | M17 candidate |
| BGK-corrected prior for close-resolved quantities | RESEARCH-ONLY (no consumer in v1) | — |
| ECE gates; isotonic/binned/Beta/temperature on chart; ETA\|hit; EV from decided races; direction probabilities; "%" on K3 | EXCLUDE | — |

---

## 13. Definition differences (which governs)

| # | Topic | Atlas / studies say | ARCH / MATH say | Governs |
|---|---|---|---|---|
| D1 | The on-chart calibrator | Atlas 13 §3.13, #7: gated online Platt is the single default learner (INCLUDE-CORE); OE50 optional | OE50 ON at launch for every cell; gated Platt is the Phase 6 challenger (C-06) | ARCH. The evidence is split (§7 G: GC 1h vs BTC); atlas 13 P4 decides |
| D2 | The K3 producer | Atlas 13 §3.4: the empirical driftless surface v2 learns on the chart, with the analytic prior | A frozen prior (E3 B.7 or p₀) plus OE50; ranking reads only the frozen prior | ARCH (principle 10). The atlas's calibration numbers (slope 0.93-1.04) describe the empirical surface, not p₀ |
| D3 | Gate clauses | Atlas 13 §3.18: (a)-(f), with (e) "no proven state bias"; (a) without the 500-issue-bar floor | (a)-(g) plus (e′); (e)/(e′) as equivalences; ≥ 500 distinct issue bars | ARCH (A-22, RT_math) |
| D4 | How K3 is displayed | Atlas 13: "PoT ≈62%*" with a % sign and an asterisk | A decimal with ≈ and "est.", never "%", Detailed/Debug only | ARCH §7.1 |
| D5 | Interval beside K4 | Atlas 13: ±5 pp, the gate tolerance | max(5 pp, the deff-adjusted Wald half-width) | ARCH (F-53) |
| D6 | Probe ledger | Atlas 13 / calib_ml: one probe per level per H bars | One probe per side per bucket every S_p bars (≤ 14 per issue bar), resolved at exactly t + H | ARCH §10.2. E4's grid design shows its per-bucket deff is 3.8-12.5, which the gate's deff absorbs |
| D7 | Race scale | Atlas 13 §3.13 / quant_pot: σ_eff from a forward-variance clock (slope 1.00 on 598,178 races) | σ₁ = 0.625 ATR, the joint triple, never K4 in v1 | ARCH. Consequence: at H ≤ 20 the shipped race under-states "neither" by up to 6.2 pp and over-states each side by at most 3.6 pp, while its split stays within 1.7 pp of b/(a + b) at H ≥ 20 [QM2] (§4 G). E17's +4-6 pp for F2 was measured at E17's larger σ̂₁ |
| D8 | Cause of the analytic short-H over-prediction | MATH F-34 (EX-06): discrete observation is one candidate (untested) | — | Neither governs a rule. Settled in the main: the scale. E17's L1 and F2 used σ̂₁ = the SD of one-bar close changes, 16-43% above 0.625 on QM1's sets; re-scoring at that scale reproduces E17's sign and size (+2.1 to +10.3 pp at H ≤ 20) [QM4; AG05 §15 D1]. Discreteness is at most about 1 pp (§3 G, [QM2] control). Volatility mean reversion is not needed for the mean error. The touch rule (strict vs non-strict) is still untested (§15 Q3) |
| D9 | Scope of the "over-confident PoT" result | ARCH row 1470 cites E15 D3.1 slope 0.51-0.73 against v2's live PoT | E15's HEUR0 uses σ50 (2Φ(−d/(σ50√H))), not 0.625·ATR | No conflict in a rule. E15 does not test F-28; E4 R4's 1-6 pp level error is the evidence for p₀ |
| D10 | Module identifiers | Atlas 13 uses the R5 proposal (M4 DOL, M8 CAL, …) | M01-M26 (ARCH §3.1) | ARCH; this document uses M01-M26 |
| D11 | Bias of p₀ (F-28) as stated in MATH | MATH F-28 "Known biases": the analytic Brownian touch formula over-predicts by +4-6 pp at H ≤ 20 (E17 T2 L1, with a fitted σ̂₁ and a non-strict touch) | F-28 itself: σ₁ = 0.625, strict trade-through | MATH F-28 for the formula. MATH's sentence is accurate about E17 and names its σ̂₁, but it must not be read as the bias of F-28 as shipped, which is −0.3 to −1.8 pp on 1m/5m/BTC and −5 to −6 pp (under-prediction) on CME 1h at H ≥ 20 [QM1] (§3 G) |

---

## 14. Red-team notes (what could make this document wrong)

- **Synthetic checks.** KB15-chk Parts 2-4 and 7 are Gaussian, constant-volatility simulations. They establish
  mechanism and size under ideal conditions, not real-data magnitudes. Real bars have fat tails, clustering and ticks.
- **The near-continuity of highs and lows** (§3 C) is still an argument for real bars. QM1's small errors on
  hi/lo-resolved touches and QM2's control (discreteness ≤ about 1 pp) support it, but no test has compared
  hi/lo-resolved with close-resolved touches on the same real data.
- **QM1, QM2 and QM4 measure the formulas, not the engine.** They use every-bar origins at fixed distances and
  brackets, both sides pooled, on recent windows (NQL 1m/5m and BTC 1h: last 60,000 bars; ES/CL 5m: about three
  months; ES 1h: about one year; NQL 1h: three years). The engine's selected pools, probe population and OE50 were not
  run. The NQL 5m and ES 5m windows overlap E3's fit period, and QM4 is arithmetic on QM1's printed rates
  [AG05 §13 limits]. They are another role's checks, re-run here, not this document's own.
- **[R8-G] is exploratory.** It reuses the probes calib_ml already analysed, on the same CME/EURUSD/S&P data. The GC
  1h result rests on one broken chart.
- **Through-study citations.** Several literature citations (Platt 1999; Cox 1958; Niculescu-Mizil & Caruana 2005) are
  cited through the studies and marked unverified. The formulas used are stated in MATH and were checked numerically
  where this document says so.
- **The "−2·WBC" form** of the generalised Brier decomposition is derived in §8 D and agrees with atlas 13 §3.6. The
  published paper's own notation was not re-read; only its title, venue and the existence of two within-bin terms were
  confirmed.

---

## 15. Open questions

| # | Question | Why it matters | How to settle |
|---|---|---|---|
| Q1 | Does the gate meet FLR_ever ≤ 2% with OE50 + PAV as built, and how available is K4 on 1h and 5m? | K4 exists only if it does | P6-P1 (decisive), W4 if it fails |
| Q2 | OE50 or gated Platt on a wrong prior, and on non-level miscalibration? | GC 1h (gated Platt +5.59% vs OE50 −1.00%, + = better) and BTC (OE50 Δ log loss −0.93% / −1.39%, − = better) point opposite ways | Atlas 13 P4 on BTC/ETH (or FX) with a CME prior, H = 30 and 60; paired bootstrap |
| Q3 | What is left of the short-H error once σ₁ = 0.625 is used? The scale explains E17's +4-6 pp [QM4]; three parts remain: (a) the CME 1h under-prediction of 5-6 pp at H ≥ 20, concentrated on 00-11 UTC origins; (b) the too-steep shape at H = 5 (β 0.58-0.80) and the race's "neither" deficit of up to 6.2 pp at H ≤ 20; (c) how much the strict vs non-strict touch rule adds | p₀ is the K3 prior of every NONE cell and the race triple is a K3 readout; Approaching and ETA50 inherit (a) | (a) an hour-of-origin probe audit on CME 1h in Phase 6 [AG05 §3 I]; (b) whether OE50's per-bucket shifts restore the slope at H = 5 [AG05 §16 U3]; (c) QM1 re-run with a non-strict touch and with E17's pool selection at 0.625 [AG05 §16 U7] |
| Q4 | Does PAV on the shifts cost log loss when the prior is already monotone? | It is a structural constraint with no test | P6-P1 reports it; a paired run with and without PAV |
| Q5 | Should clause (f) become an equivalence? | Fail-open on the selected targets | P6-P1's role-1 pattern; switch if FLR > 2% |
| Q6 | Does a debiased ECE veto add anything to (c)-(e′)? | It could catch shape errors the slope misses | P6-P1b |
| Q7 | Is a fitted per-class surface (HEUR2-type) worth replacing p₀ outside the 5m research cell? | E15 favours it on 9 of 12 datasets | Fresh-data test of a frozen pooled fit (E15 D3.3) per class and H |
| Q8 | Are unconditional ETA50 values accurate on real data? | A K3 readout with no live check | Atlas 13 P7 on fresh ledgers |

---

## 16. Sources

**Peer-reviewed, search-verified in this session** (generic bibliographic queries only):
- Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review* 78,
  1-3. [PR, search-verified]
- Murphy, A. H. (1973). A new vector partition of the probability score. *Journal of Applied Meteorology* 12(4),
  595-600. [PR, search-verified]
- Stephenson, D. B., Coelho, C. A. S. & Jolliffe, I. T. (2008). Two extra components in the Brier score
  decomposition. *Weather and Forecasting* 23(4), 752-757. [PR, search-verified]
- Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the
  American Statistical Association* 102(477), 359-378. [PR, search-verified]
- Gneiting, T., Balabdaoui, F. & Raftery, A. E. (2007). Probabilistic forecasts, calibration and sharpness. *Journal
  of the Royal Statistical Society Series B* 69(2), 243-268. [PR, search-verified]
- Broadie, M., Glasserman, P. & Kou, S. (1997). A continuity correction for discrete barrier options. *Mathematical
  Finance* 7(4), 325-349. [PR, search-verified; one copy gives the last page as 348]
- Siegmund, D. (1979). Corrected diffusion approximations in certain random walk problems. *Advances in Applied
  Probability* 11, 701-719. [PR, search-verified]

**Peer-reviewed or preprint, verified by the studies** (status as recorded in atlas 13 §9; not re-opened here):
- Howard, S. R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2021). Time-uniform, nonparametric, nonasymptotic confidence
  sequences. *Annals of Statistics* 49(2). [PR, study-verified]
- Gupta, C. & Ramdas, A. (2023). Online Platt scaling with calibeating. ICML; arXiv 2305.00070. [PR, study-verified]
- Van Calster, B., Nieboer, D., Vergouwe, Y., De Cock, B., Pencina, M. J. & Steyerberg, E. W. (2016). A calibration
  hierarchy for risk models was defined: from utopia to empirical data. *Journal of Clinical Epidemiology* 74,
  167-176. [PR, study-verified; title search-verified 2026-12-16]
- Collins, G. S., Ogundimu, E. O. & Altman, D. G. (2016). Sample size considerations for the external validation of
  a multivariable prognostic model: a resampling study. *Statistics in Medicine* 35(2), 214-226. [PR, study-verified;
  title search-verified 2026-12-16]
- Kumar, A., Liang, P. & Ma, T. (2019), ECE bias and a debiased estimator, arXiv 1909.10155; Roelofs, R. et al. (2020),
  arXiv 2012.08668. [PRE, study-verified, abstracts]

**Peer-reviewed, unverified** (cited through the studies; primary texts not opened): Platt (1999); Cox (1958);
Niculescu-Mizil & Caruana (2005); Kull, Silva Filho & Flach (2017); Spiegelhalter (1986); Bröcker & Smith (2007).

**Educational (standard results, no single source claimed):** the reflection principle and the two-barrier
first-exit series for Brownian motion; optional stopping; the Beta-Binomial posterior; survival analysis and
censoring; equivalence testing.

**Official documentation:** Pine Script v6 reference, through atlas 13 §0.2 (the local mirror): no normal-CDF
built-in (`reference/math.md`); collection and loop limits (`writing_scripts/limitations.md`). [DOC, atlas-verified]

**Practitioner hypotheses:** none relied on. The v2 behaviours cited (live PoT swing, ETA|hit, EV) are measured
artefacts, not practitioner claims.

**Project sources:**
- Agent deliverable `00_PROJECT_CONSTITUTION/agents/05_QUANTITATIVE_MATHEMATICS.md` [AG05]: §0, §3 E-I, §4 E, §13,
  §15 D1-D2, §16 U3 and U7, with its checks QM1, QM2 and QM4 (`agents/checks/qm1_fallback_prior.py`,
  `qm2_race_breakeven.py`, `qm4_sd_scale_citl.py` and their `.out.txt`). Re-run on 2026-12-16: QM1 and QM2 with a
  Python that has numpy, pandas and scipy (the system `python3` lacks scipy), QM4 with the system `python3`; each
  output matched its committed file byte for byte.
- Atlas 13: §0.1-§0.3, §3.1-§3.4, §3.6, §3.12-§3.14, §3.17-§3.19, §3.24, §8 (P4, P7), §9, R10.
- Atlas 12 (R8-D, through KB14).
- Experiments: E1 (§11), E2 (C3), E3 (A.0, B.6, B.7), E4 (§5.4, §6.3-§6.4, R10), E15 (B.14, D3, R10b), E17 (T1-T3, T6,
  B2, B4, R10, R10b).
- Studies: calib_ml, quant_pot, skeptic, x1_behavioral (via atlas 13).
- ARCH: §3.1, §7.1-§7.4, §8.2, §8.5, §10.1-§10.6, §18, principle 10, A-6, A-8, A-9, A-22, R-15, R-63, R-80, R-89.
- MATH: §A3, §A4, §A8, B12.3, F-03, F-04, F-28 to F-35, F-49 to F-54, F-58, F-63, EX-01 to EX-03, EX-06, EX-10,
  EX-12, EX-18 to EX-20, AI-2, AI-4, AI-11, AI-17.
- LEDGER: C-04, C-06, C-14, rows 165, 167-168. VP: P6-P1, P6-P1b, P6-B1, P6-M1, AC-11, W4.
- Companion documents: KB12, KB14, KB16, KB18, KB19, KB20, KB21.

**This document's check:** `checks/probability_identities.py` → `checks/probability_identities.out.txt`
**[KB15-chk]**. Command (repository root): `python3 -I
apex/APEX_KNOWLEDGE_BASE/15_PROBABILITY/checks/probability_identities.py >
apex/APEX_KNOWLEDGE_BASE/15_PROBABILITY/checks/probability_identities.out.txt` (seed 20261211). Parts:
1. the p₀ table;
2. reflection and discrete observation (200,000 paths per cell);
3. the race series against Monte Carlo;
4. gross R under zero drift;
5. the OE50 identity;
6. the gate's sample arithmetic;
7. the ECE floor of a perfect forecast.
