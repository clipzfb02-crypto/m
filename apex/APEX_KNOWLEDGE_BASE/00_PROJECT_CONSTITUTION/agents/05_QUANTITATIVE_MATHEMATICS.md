# 05 Quantitative mathematics: probability, statistics, regression, econometrics, time series, information theory and uncertainty, agent synthesis

- **Role:** Agent 5, Mathematics and Statistics Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-12 (first draft); verification pass and final re-run of all four checks 2026-12-16.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine, with
  `apex/APEX_MATHEMATICS.md` ("MATH") for formulas and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` ("LEDGER") for the
  decision per concept; ARCH §20 supersedes the ledger where they differ. Where this document reads a source
  differently, the difference is stated in §15 "Disagreements", with the reading that governs.
- **Scope:** the probability, statistics, regression, econometrics, time-series, information-theory and uncertainty
  content behind the engine's formulas (MATH Part A and F-28 … F-67), and the offline validation rules
  (`33_VALIDATION/VALIDATION_PLAN.md` §5, "VP"). Modules: M02 (normalisation), M17 (priors, ranking, Draw Score, race,
  ETA), M20 (forecast cone), M21 (calibration), M22 (risk), M23 (signal), M26 (debug), and M09 where it supplies the
  volatility state.
- **R-106 (ARCH §20.2, user decision 2026-12-16):** BUY/SELL is removed completely. M19 Setup, M22 Risk Assessment
  and M23 Signal Engine are not built (markers, scenario, O7 marker/mirror/placebo ledgers, R rates of markers, the
  verdict F-65 to F-67, stop, costs, CRR, CMR, break-even, the −CRR drag F-57 and survival F-58). M20's path and
  cone are OFF by default and always grey; the cone coverage readout is the only R number left. This document was
  written before R-106: its M22/M23 rows and decisions are kept for the record and marked **REMOVED by R-106**; the
  mathematics (break-even identity, tie bias, CS arithmetic) stands. ARCH governs.

**How this relates to the topic documents.** The detail lives elsewhere; this document cites it and does not repeat it:
- KB14 `14_STATISTICS/STATISTICS.md` **[KB14 §n]** owns descriptive statistics, dependence and intervals. Its check
  `14_STATISTICS/checks/dependence_and_intervals.py` is cited as **[S1-chk Part n]**.
- KB15 `15_PROBABILITY/PROBABILITY.md` **[KB15 §n]** owns typed numbers, first passage (§3), the race (§4), "direction
  is not profitability" (§5), OE50 (§7), scores (§8) and the gate (§9). Its check
  `15_PROBABILITY/checks/probability_identities.py` (KB15's [KB15-chk]) is cited here as **[P-chk Part n]**. This
  document's first draft was written before KB15's main text existed; it was re-read against KB15 in the
  verification pass, and the one substantive difference (the cause of the short-horizon over-prediction, KB15 §3 G
  and §15 Q3) is resolved in §15 D1 by **[QM4]**.
- KB16 `16_ECONOMETRICS/ECONOMETRICS.md` and KB17 `17_TIME_SERIES/TIME_SERIES.md` share one test namespace
  **[K1-Tn]**. KB18 `18_INFORMATION_THEORY/INFORMATION_THEORY.md` is cited as **[KB18 §n]**.
- KB20 `20_FORECASTING/FORECASTING.md` **[KB20 §n]** owns the six targets, the cone, its coverage (§5), the typical move
  and the EM_H fallback (§6) and the self-check (§9). Its check `checks/cone_coverage_mechanics.py` (KB20's
  [KB20-chk]) is cited here as **[F-chk Part n]**. KB20 §5 and §13 D6 reach the same finite-sample reading as §11 here.
- The atlas in `apex/MARKET_KNOWLEDGE_BASE/` is frozen and cited by section: `11_statistical_mathematics.md` (estimators,
  Pine forms, protections) and `13_probability_calibration.md` (number types, calibration hierarchy, the gate and its
  real-probe test R8-G).
- Experiments in `apex/research/experiments/`: E1 (forecast paths), E3 (DOL priors), E4 (calibration, R4), E5 (the
  statistics library and the base rates S3), E15 (learners), E17 (horizons and targets), and E12/E16 through MATH §A3.
- Sibling deliverables: 06 (`06_VOLATILITY_REGIME_RESEARCH.md`) owns the volatility unit and the intraday clock; its
  disagreements D1/D2 (clock-adjusted unit vs ATR14) are not repeated here. 04's check **[PM1]** measured the race F-34
  on range races and is cited where it agrees.

This document adds four things that only a cross-cutting role can give:
1. **A map of which engine numbers depend on the scale constant σ₁ = 0.625 and which do not** (§0 reading A, §3, §4),
   with two checks of the formulas *as shipped* on seven datasets and a Gaussian control: **[QM1]** (the touch prior
   F-28) and **[QM2]** (the race F-34 and the break-even identity of MATH §A3). A third, arithmetic check **[QM4]**
   shows that E17's "+4 to +6 pp" over-prediction of the touch formula comes from E17's choice of scale, not from F-28.
2. **The dependence budget:** every measured design effect in one table, with the rule that governs each use (§7).
3. **One check of the interval printed next to a K4 number [QM3]**, which reconciles atlas 13's "±5" with MATH F-53
   (§11).
4. A decision table tied to modules (§14), the definition conflicts (§15) and the open questions (§16).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact |
| Mathematical results | An identity or theorem (reflection principle, optional stopping, Beta-Binomial conjugacy) is exact **under its stated assumptions**; it is tagged "math". Whether market data satisfy the assumptions is a separate claim with its own level |
| Number types **K1-K4, R** | ARCH §7.1: K1 heuristic score; K2 rank; K3 uncalibrated or research-calibrated model estimate; K4 calibrated probability after the gate; R realised rate |
| Source class | [PR] peer-reviewed; [PRE] preprint or working paper; [DOC] official documentation; [EDU] educational or book; [PH] practitioner hypothesis |
| Verification | *search-verified*, *study-verified*, *atlas-verified*, *opened* (as recorded by the internal document named); *unverified*. **No web search was run for this document**; every external source carries the status recorded by the internal document that cites it, except the classics marked *search-verified 2026-12-17*, checked by the Phase 3b completeness pass (KB14 §16 holds the records); *publisher-verified 2026-12-17* / *source-opened 2026-12-17* mark records the CR-6 citation pass opened at the publisher or on arXiv (KB14 §16) |
| Tags | [MATH F-28] formula; [MATH EX-19] worked example; [ARCH R-37] ruling in ARCH §20.2; [ARCH A-8], [ARCH C-04] rows of ARCH §20 (errata to the ledger); [LEDGER C-06] a ledger decision; [LEDGER row 174]; [VP §5 item 4]; [atlas 11 §3.19]; [atlas 13 §0.2 R8-G] the atlas's real-probe gate test; [E4 R4] experiment section; [E5 §7 item 3]; [E17 T2]; [K1-T8] KB16/KB17 test; [KB14 §5], [KB15 §3], [KB18 §0], [KB20 §5] KB sections; [S1-chk], [P-chk], [F-chk] the KB14/KB15/KB20 checks; [PM1] agent 04's check; **[QM1]** … **[QM4]** this role's checks (§13) |
| Signs | "p₀ − obs" negative means the formula is **below** the observed rate (under-predicts). Log-loss changes are written in words ("costs", "gains"), because atlas 13 prints "worse than raw" as negative and E4/MATH print an improvement as negative |
| Symbols | d distance to a level in ATR14 units; A = ATR14 (Wilder RMA); H horizon in bars; σ₁ = 0.625 ATR per √bar (F-28); p₀(d, H) = 2Φ(−d/(σ₁√H)); σ₁* the scale that makes p₀ match an observed rate; a target and b stop distance in ATR; (Π↑, Π↓, N) the race triple (F-34); R gross R in units of the stop; tie a bar that crosses both barriers; deff design effect; n_eff = n/deff; u(v) the confidence-sequence radius (MATH §A8); CITL calibration in the large (mean prediction minus mean outcome); β the calibration slope (MATH writes b̂; β avoids a clash with the stop distance b) |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | **Direction at chart horizons is indistinguishable from a random walk.** 0 of 99 pre-registered path tests beat it [E1 §11.1]; lag-1 return ACF within ±0.042 on 12/12 intraday series [K1-T2]; every out-of-sample mean-return regression has R² ≤ +0.12 %, 39 of 42 cells negative [K1-T8]; logistic sign models have AUC 0.475-0.543 [K1-T8]; all 528 pre-registered entropy/complexity tests fail for direction and big moves [KB18 §0]. | L2 (many datasets, pre-registered) | Zero drift everywhere: the flat Expected Path (F-36), μ = 0 in F-28 and F-34, no directional probability, no regression on chart (MATH §A5) |
| 2 | **Scale is structured and partly predictable.** \|r\| ACF 0.20-0.35 at lag 1 [K1-T2]; quantile regression on the volatility state lowers τ = 0.9 pinball loss by 5.6-15.3 % (6/6) [K1-T8]; only volatility-type features carry replicated information, and only about the size of the move [KB18 §0 item 4]. | L2 | Every quantity in ATR14 units (M02); tercile-conditional empirical quantiles for the cone (F-37 … F-41); details in agent 06 |
| 3 | **The touch probability is close to driftless Brownian first passage at the right scale.** The reflection ratio is 0.96-1.11 on every real set at d ≤ 3 (0.91-1.21 at d = 4-5, where touches are rare) [QM1]. With the shipped σ₁ = 0.625 the mean error of p₀ over seven distances is −0.3 to −1.8 pp on NQ 1m, 5m futures and BTC 1h at every H, but −5.1 to −5.8 pp on CME 1h at H ≥ 20 (p₀ under-predicts), and p₀ is too steep at H = 5 (slope 0.58-0.80) [QM1]. The "+4 to +6 pp over-prediction" quoted for the Brownian formula (E17 T2) belongs to E17's scale, the SD of one-bar changes: with that scale the same observed rates give +2.1 to +10.3 pp at H ≤ 20 [QM4]. | L2 measured; p₀ itself L4 | F-28 is the K3 prior of every NONE cell; OE50 corrects its level per distance bucket (F-50); ranking and Draw Score do not depend on σ₁ at all (§0 reading A) |
| 4 | **The CME 1h scale error is a clock lag of ATR14.** At H = 20, origins at 00-11 UTC see forward true range 1.10-1.24 × A and touch at d = 2 that is 7.2-13.3 pp above p₀; origins at 12-23 UTC are within −1.8 to +2.3 pp [QM1 Q8]. | L2 (two CME 1h sets); cause L4 | Nothing on chart conditions p₀ on the hour. The gate's session clause (e′) blocks a K4 label while a session bucket stays biased [MATH B12.3] |
| 5 | **The race split is scale-free; the "neither" share is not.** Conditional P(target first \| decided) matches b/(a + b) within 1.7 pp at H ≥ 20 on seven datasets [QM2]; F-34's decided value has calibration slope 0.92-1.03 on range races [PM1]. At H = 5-20 the observed "neither" share exceeds the series by up to 6.2 pp (four-bracket mean) [QM2]. | L2 | F-34 triple and tilt are Detailed/Debug K3 readouts [ARCH R-80]; no race threshold gates a marker (F-56 D) |
| 6 | **The zero-drift break-even identity holds on real bars, minus the same-bar tie rule.** Pooled gross R of fixed brackets equals −(tie share)·(1 + a/b)/2 within its standard error: −0.004 R (1m) to −0.032 R (NQ 1h) for a 1-ATR bracket; −0.002 to −0.007 R for a 2-ATR bracket [QM2]. | math (identity) + L2 | "Not an edge" text, the −CRR drag (F-57), gross-R marker-vs-placebo verdict (F-67), whose matched geometry cancels the tie bias to first order (all **REMOVED by R-106**) |
| 7 | **Overlapping outcomes inflate apparent evidence, but never by more than H in any measurement.** One-sided touch rates: deff 4-28 on NQ/ES 1h [E5 S3], ≈ 0.56-0.61·H synthetic [S1-chk Part 2]; two-sided pooled residuals 1.0-20.4 on the seven real sets (0.6-16.1 on the Gaussian control) [QM1]; an H-bar sum ≈ H (theory) [KB14 §5]. | L2 + math | Block variance with deff = max(1, V/Σp̂(1 − p̂)) on chart (MATH §A8); VP's n_eff = n/H offline is conservative |
| 8 | **Repeated looks need anytime-valid inference.** Fixed-α re-testing gave a false "EDGE" on 13.5 % of 288 no-skill paths [LEDGER row 171 via MATH §A8], z ≥ 2 rechecked after every record on 10-20 % of null runs [atlas 11 §1 fact 6]. | L2 (simulation on real-like paths) | The normal-mixture confidence sequence u(v) (Howard et al. 2021) in the drift audit (F-51), gate clauses (c), (e), (e′), (f) and the verdict (F-67; **REMOVED by R-106**) |
| 9 | **Calibration is expensive to certify.** Gate clause (c) alone needs n ≥ 789 / 5,172 / 8,949 at deff 1 / 5 / 8 even with zero bias, and a perfectly calibrated display passes it with probability ½ only at n ≈ 1,199 / 7,536 / 12,848 [MATH EX-19; P-chk Part 6]. On real probes the gate labelled the calibrated backbone on 58.8 % of the last 1,000 bars (1h 100 %, 5m 43 %) and false-labelled on 0.3 % of checks [atlas 13 §0.2 R8-G]. | L2 (simulation, real probes) | K3 → K4 only through the gate (F-48 … F-53). Most displays stay K3 ("Draw Score", "Reach"); that is the gate working |
| 10 | **Learners do not beat a calibrated distance baseline out of sample; shrinkage does no harm.** OE50 is never worse than its prior by more than 0.85 % log loss and repairs a wrong prior [E4 R4]; isotonic and binned recalibration are worse than raw on 48/48 [E4 R4] and 13/13 [atlas 13 R8-G] comparisons; no ML model beats the heuristic HEUR2 [E15]. | L2 | OE50 only (ARCH C-06); gated online Platt is the Phase 6 challenger (MATH §A4) |
| 11 | **Small-sample facts set the honest wording of intervals.** A Hazen [q10, q90] band from c effective reference windows covers 0.8c/(c + 1) of new outcomes (0.769 at c = 25) [F-chk Parts 1-2]; at n_eff = 25 a Wilson interval excludes 0.80 only when ĉ ≤ 0.643 or ≥ 0.957 [F-chk Part 4]; a perfectly calibrated forecast shows ECE ≈ 4.6 pp at n = 500 [P-chk Part 7]; F-53's interval covers ≥ 0.933 for n_b/deff ≥ 150 and equals ±5 pp whenever n_b/deff ≥ 385 [QM3]. | math + L2 (simulation) | Cone status thresholds 25/10 (F-40, F-42), ECE beside its floor (F-54), "±5" next to K4 (F-53), VP W5's 0.74 coverage floor |
| 12 | **Standard tools fail in known ways on these data.** The block bootstrap is anti-conservative at n ≈ 500 (size 0.10) [E5 §7 item 1]; Diebold-Mariano needs the uniform kernel for h > 1 [E5 §7 item 2]; one PBO value on pure noise ranges 0.36-0.81 [E5 §7 item 5]; Ljung-Box rejects on 90.7 % of simulated zero-autocorrelation GARCH paths [K1-T2]; two independent random walks give \|t\| > 1.96 in 92.6 % of level regressions [K1-T1b]; DSR and PBO do not catch look-ahead [atlas 11 §1 fact 7]. | L2 (simulation) | Offline rules only (VP §5): larger of bootstrap and HAC SE, uniform-kernel DM, PBO with its distribution, construction rules against leakage |

**Cross-cutting reading.**

- **A. Scale-dependent and scale-free numbers.** σ₁ enters p₀ (F-28), the Approaching state on NONE cells (F-32),
  ETA50 (F-35), the race's "neither" share N and its finite-H split (F-34), and the EM_H fallback (F-41). It does not
  enter the ranking (F-30: distance order for any σ₁), the Draw Score (F-33: a temporal percentile of a logit that is
  strictly monotone in d̃ for a fixed σ₁ and H, so any constant σ₁ gives the same ranks; math), the race's limit
  split b/(a + b), or the break-even identity. So a scale error moves **levels and times**, never **orders**. The engine
  shows levels only as K3 and corrects them with OE50; it shows orders as K2. On CME 1h the true touch scale is
  σ₁* ≈ 0.71-0.83 at d = 2 [QM1], so the levels are too low, Approaching is conservative and ETA50 is too long (§3 G).
- **B. Shape at short H, scale at long H.** At H = 5 the error of p₀ and of the race is a *shape* error: the implied
  scale rises with distance (σ₁* 0.52-0.60 at d = 0.5 to 0.86-1.01 at d = 5 on real data, 0.63-0.66 flat on the
  Gaussian control) [QM1], which is the signature of fat-tailed short-horizon moves. It disappears by H = 60 on 1m, 5m
  and BTC. On CME 1h a *scale* error remains at H ≥ 20, from the session clock (item 4).
- **C. Dependence is the binding constraint on every on-chart statistic.** Every rate, interval and verdict counts
  blocks or effective outcomes, never raw records; the measured design effects (item 7) are why a 300-record ring is
  worth 25-30 independent observations and why the gate rarely fires on 5m charts.
- **D. Nothing here argues for a directional number.** The only positive predictive results in this domain are about
  scale (item 2) and about the distance baseline itself (items 3, 5). The engine's design (zero drift, K2 orders,
  K3 levels, R records against placebo, the last REMOVED by R-106) is the one these data support.

---

## 1. Formula map: which formula rests on which mathematics

| Formula (MATH) | Quantity | Module | Uses σ₁ = 0.625? | Mathematics | Evidence (this document) | Type · level |
|---|---|---|---|---|---|---|
| F-02 ff. (§B1) | ATR14, ATR100, lvr | M02 | — | EWMA (Wilder RMA) | §2; agent 06 T2 | L2 |
| F-28 | p₀(d, H) | M17 | yes | reflection principle | §3; [QM1]; [E4 R4] | K3 · L4 |
| F-29 | RESEARCH prior (EQIDX/ENERGY ≤ 15 min, H = 60) | M17 | no (fitted logistic) | logistic MLE offline | §3, §8; [E3 B.7]; [QM1] F-29 rows | K3 · L4 |
| F-30 | ranking | M17 | no | order statistic | §0 reading A | K2 · L4 |
| F-32 | Approaching | M17 | yes on NONE cells (p₀ ≥ 0.5 ⇔ d̃ ≤ 0.42156·√H) | quantile of the first-passage law | §3 G | L4 |
| F-33 | Draw Score | M17 | no (rank-invariant) | temporal percentile | §0 reading A | K2 · L4 |
| F-34 | race (Π↑, Π↓, N), tilt | M17 | yes for N and finite-H split; no for the limit | two-barrier series | §4; [QM2]; [PM1] | K3 · L4 |
| F-35 | ETA50 | M17 | yes (∝ σ₁⁻²) | median first-passage time | §3 G | L4 |
| F-36 | Expected Path | M20 | — | martingale (zero drift) | §8; [E1 §11.1] | L4 |
| F-37 … F-41 | cone rings, Hazen quantiles, √k interpolation, EM_H | M20 | only the EM_H fallback | order statistics | §11; [F-chk] | L2 |
| F-42, F-43 | coverage self-check, FQS | M20 | — | binomial with n_eff | §11; [F-chk Parts 2, 4] | R · L2; K1 · L4 |
| F-44 … F-49 | probes, blocks, block statistics | M21 | p₀ as the probe prior | design effect | §7 | L2 |
| F-50 | OE50 | M21 | — | Beta-Binomial posterior mean | §5; [E4 R4] | K3 |
| F-51 | drift audit | M21 | — | confidence sequence | §7 | L2 |
| F-52 | calibration slope | M21 | — | logistic IRLS | §5; [QM1] slopes | L2 |
| F-53 | interval next to K4 | M21 | — | Wald with a 5 pp floor | §11; [QM3] | K4 |
| F-54 | ECE and its floor | M26 | — | binomial noise | §5; [P-chk Part 7] | L2 |
| F-57 | zero-edge drag −CRR | M22 (**REMOVED by R-106**) | — | optional stopping | §4; [QM2] | L4 |
| F-65 … F-67 | placebo, R rates, verdict | M23 (**REMOVED by R-106**) | — | Wilson-deff, CS on a difference | §4, §7, §12 | R · L2 |

---

## 2. T1 · Units, returns and robust description

### A. Concept
Every engine statistic is a **difference measured in a volatility unit**: distances d = |P − C|/A, cone residuals
z = (C_{s+k} − C_s)/A_s, trade outcomes in units of the stop. Typical values are medians and empirical quantiles, not
means and standard deviations.

### B. Foundation
- Prices have a unit root, returns do not (ADF/KPSS on 12/12 intraday series) [K1-T1]. Hence differences, never levels
  (MATH §A6). L2.
- Returns are heavy-tailed: SD/(1.4826·MAD) 1.51-2.15 on raw returns, Hill index 2.4-4.6 [atlas 11 §3.2, §3.5 via
  MATH §A2]. L2, with MATH's caveat that the CME figures came from unrepaired vendor files.
- Heteroskedasticity is universal (Breusch-Pagan and White p < 1e-10 on 6/6 series) [K1-T8]. Dividing by a volatility
  scale is the first-order remedy. L2.

### C. Mechanism
ATR14 tracks the local level of volatility, so d and z are comparable across instruments, years and regimes. What it
does not remove: the intraday clock (a 14-bar RMA lags the session cycle; agent 06 T3) and the shape of the return
distribution (tails), which no scale can remove.

### D. Mathematics
- A_t = A_{t−1} + (TR_t − A_{t−1})/14 (Wilder RMA = EWMA with α = 1/14).
- Brownian range constant: E[range of one Brownian bar] = √(8/π)·σ = 1.596·σ, so σ ≈ A/1.6 and σ₁ = 0.625 (MATH §A3).
- Three scales of the one-bar close change in ATR units, measured on the same seven datasets [QM1, header lines]:

| Dataset | SD | 1.4826·MAD | SD/(1.4826·MAD) | σ₁* at d = 2, H = 20 / 120 |
|---|---|---|---|---|
| NQL 1m | 0.786 | 0.608 | 1.29 | 0.624 / 0.650 |
| NQL 5m | 0.726 | 0.542 | 1.34 | 0.611 / 0.638 |
| ES 5m | 0.749 | 0.553 | 1.35 | 0.608 / 0.634 |
| CL 5m | 0.892 | 0.571 | 1.56 | 0.635 / 0.623 |
| NQL 1h | 0.784 | 0.471 | 1.66 | 0.711 / 0.770 |
| ES 1h | 0.770 | 0.499 | 1.54 | 0.706 / 0.834 |
| BTC 1h | 0.750 | 0.509 | 1.47 | 0.620 / 0.661 |
| Gaussian control | 0.653 | 0.649 | 1.01 | 0.643 / 0.639 |

### E. Data
QM1's seven sets (NQL 1m and 5m, last 60,000 bars; ES 5m panama and CL 5m clean, 2026-01-20 … 04-15; NQL 1h
2022-12-26 … 2025-12-12; ES 1h panama 2025-03-21 … 2026-04-15; BTC 1h clean, last 60,000 bars) and a Gaussian walk
with OHLC from 400 sub-steps (§13).

### F. Implementation
ATR14 as the only unit (M02); percentile ranks over previous values only (`ta.percentrank`); Hazen quantiles (F-38);
medians for typical values (F-41, F-65); clamps as the bounded transform (d̃ ∈ [0.25, 6], p ∈ [0.01, 0.99]). The
robust z (x − median)/(1.4826·MAD) is documented and not used (MATH §A2).

### G. Reliability
- The scale that governs touching is neither the SD nor the MAD of one-bar changes. On 1m, 5m and BTC 1h the
  first-passage scale σ₁* at d = 2 is 0.61-0.66 for H ≥ 20, close to the Brownian range constant 0.625. Across the
  seven real sets the SD (0.726-0.892) sits 16-43 % above 0.625 and the MAD-based scale (0.471-0.608) 3-25 % below it;
  on the five sets where σ₁* ≈ 0.625 the SD exceeds σ₁* by 13-43 % [QM1]. Using the SD as the touch scale turns the
  shipped formula's small under-prediction into an over-prediction of +2.1 to +10.3 pp at H ≤ 20 [QM4]. L2.
- The coincidence of ATR/1.6 with σ₁* is empirical (L2), not a theorem: it fails on CME 1h (σ₁* 0.71-0.83).
- One reading of why the SD over-states the touch scale: the SD is a root-mean-square dominated by the tails and by
  high-volatility episodes, while a touch rate averages over windows. L4, not tested separately.

### H. Failure
- ATR lags the session clock (CME 1h; §3 C).
- Roll gaps and bad prints enter TR and inflate A for 14+ bars (GC 1h was excluded from the KB17 tests as corrupted;
  atlas 13's "broken base" is GC 1h).
- An SD-based scale inherits the tails: E17's analytic touch model used the training SD of one-bar changes and
  over-predicted by +4 to +6 pp at H ≤ 20 (E17 T2); the same scale on QM1's rates gives +2.1 to +10.3 pp [QM4]
  (§3 H, §15 D1).

### I. Validation
[QM1] Q2 (implied σ₁*) and its header lines; atlas 11 §3.2-§3.6; KB17 T3 (calibrated ATR14 is the best single
volatility forecast without a clock) [K1-T3].

### J. APEX integration
- **M02:** ATR14 is the unit of every distance, residual and threshold (LEDGER rows 6-7). Kept.
- **Robust z (atlas 11 §3.3):** not used, because no shipped feature needs a standardised scale beyond ATR units and
  percentile ranks (MATH §A2).
- **SD of close changes as the touch scale:** not used, because it sits 16-43 % above 0.625 on these data [QM1] and
  makes the touch formula over-predict by up to 10 pp at H ≤ 20 [QM4].
- **Clock-adjusted unit:** not used in v1 (ARCH governs; agent 06 D1/D2).

### K. Sources
atlas 11 §3.1-§3.6; MATH §A1-§A2, §A3; KB14 §2-§4; [K1-T1], [K1-T3], [K1-T8]; [QM1]; [QM4]. Hampel (1974) and Rousseeuw &
Croux (1993) on the MAD [PR, search-verified 2026-12-17]; Hill (1975) on tail indices [PR, search-verified 2026-12-17].

---

## 3. T2 · First passage: the touch prior p₀, its scale and its errors

### A. Concept
p₀(d, H) is the probability that the path reaches a level d ATR away within H bars, under zero drift. It is the base
rate every liquidity claim must beat: a level 1 ATR away on NQ/ES 1h is reached within 20 bars 73-77 % of the time
anyway [E5 S3; E5 §7 item 4], and "the baseline that matters is a random level at the same distance" [atlas 11 §1
fact 2].

### B. Foundation
- **Reflection principle** (math): for a driftless Brownian motion with per-bar sd σ₁,
  P(max over (0, H] ≥ d) = 2·P(X_H > d) = 2Φ(−d/(σ₁√H)) [EDU, standard result].
- **Discrete observation lowers the hit rate** (math + simulation): observing the path once per bar gives
  P(max ≥ d)/P(X_H > d) = 1.58-1.76 instead of 2 at H = 20; 64 observations per bar give 1.93-1.98; shifting the
  barrier by 0.5826·σ_step reproduces the discrete values [P-chk Part 2]. Bars record highs and lows, which is
  close to continuous observation inside a bar. The continuity correction is due to Broadie, Glasserman & Kou [PR,
  search-verified 2026-12-16].
- **Prior studies** put the effective scale in the same range: 2Φ(−κd/√H) with κ = 1.39-1.54 (σ₁ = 1/κ = 0.65-0.72) on
  CME futures and EURUSD [atlas 11 §1 fact 2, study:skeptic]. L2 as recorded.

### C. Mechanism
- **Why it works:** at H ≥ 20 the sum of bar moves is close to Gaussian (aggregational Gaussianity) and ATR tracks the
  local scale. The reflection ratio on every real set and horizon is 0.96-1.11 at d ≤ 3; at d = 4-5, where the
  terminal "beyond" probability is small and noisy, it spreads to 0.91-1.21 (control 0.81-1.02, also lowest at the
  far, rare distances) [QM1]. So the *form* of the law holds; the errors are in scale and shape.
- **Shape at short H:** at H = 5 the implied σ₁* rises with distance on every real set (for example NQL 5m 0.580 at
  d = 0.5 to 0.915 at d = 5; NQL 1h 0.516 to 1.013), while the control is flat (0.632-0.656) [QM1]. Small moves are
  less likely and large moves more likely than a Gaussian at one scale: p₀ is too high near and too low far, i.e. too
  steep (slope β < 1). L2.
- **Scale on CME 1h:** a 14-hour ATR at an overnight origin under-states the scale of the next session. At H = 20,
  by UTC hour of origin [QM1 Q8]:

| Set | Origin block | p₀ − obs at d = 2 (pp) | σ₁* at d = 2 | forward TR / A | A / Ā |
|---|---|---|---|---|---|
| NQL 1h | 00-05 / 06-11 / 12-17 / 18-23 | −8.4 / −13.3 / −1.1 / +2.3 | 0.765 / 0.870 / 0.641 / 0.594 | 1.116 / 1.238 / 0.945 / 0.857 | 0.979 / 0.878 / 1.020 / 1.129 |
| ES 1h | same | −7.2 / −12.4 / −1.8 / +2.0 | 0.741 / 0.848 / 0.652 / 0.598 | 1.097 / 1.214 / 0.978 / 0.884 | 0.993 / 0.901 / 1.010 / 1.108 |
| BTC 1h | same | +0.0 / −3.1 / +2.1 / +2.3 | 0.625 / 0.671 / 0.597 / 0.593 | 1.044 / 1.145 / 1.030 / 1.008 | 1.002 / 0.947 / 0.993 / 1.026 |

  The forward scale ratio explains the sign and the size of the hour pattern. L2 for the numbers; "clock lag of ATR14"
  is the L4 reading, consistent with agent 06 T3 and [K1-T7]. Why σ₁* on CME 1h keeps rising from H = 20 to H = 120
  (0.71 → 0.77 NQL, 0.71 → 0.83 ES) is not isolated (§16 U1).

### D. Mathematics
- p₀ = 2Φ(−d/(σ₁√H)); p₀ = 0.5 at d½ = Φ⁻¹(0.75)·σ₁·√H = 0.42156·√H [ARCH R-37]; ETA50 = the smallest grid H′ with
  H′ ≥ (d/0.42156)² (F-35).
- Implied scale from an observed rate: σ₁* = d/(√H·Φ⁻¹(1 − obs/2)).
- Scale sensitivity: d½ ∝ σ₁ and the median first-passage time ∝ σ₁⁻². If the true scale is σ₁*, the printed ETA50
  over-states the true median time by the factor (σ₁*/0.625)² before grid rounding.
- Calibration slope β: logistic regression of the outcome on logit p₀, here grouped over the seven distances (QM1 Q3;
  the engine's F-52 does the same on 20 logit bins).

### E. Data
Mean over the seven distances of (p₀ − obs) in pp, and slope β, every-bar origins, both sides pooled [QM1 summary]:

| Dataset | H = 5 | H = 20 | H = 60 | H = 120 |
|---|---|---|---|---|
| NQL 1m | −0.7 · 0.80 | −0.9 · 0.92 | −1.1 · 0.98 | −0.9 · 0.99 |
| NQL 5m | −0.3 · 0.74 | −0.8 · 0.89 | −1.1 · 0.92 | −1.4 · 0.93 |
| ES 5m | −0.4 · 0.75 | −0.6 · 0.87 | −0.8 · 0.91 | −1.3 · 0.93 |
| CL 5m | −0.9 · 0.71 | −1.8 · 0.86 | −1.4 · 0.90 | −1.1 · 0.90 |
| NQL 1h | −0.9 · 0.58 | −5.5 · 0.83 | −5.5 · 0.89 | −5.2 · 0.90 |
| ES 1h | −1.0 · 0.61 | −5.1 · 0.85 | −5.6 · 0.93 | −5.8 · 0.97 |
| BTC 1h | −0.5 · 0.64 | −1.5 · 0.84 | −1.7 · 0.94 | −1.6 · 0.97 |
| Gaussian control | −0.7 · 0.96 | −1.1 · 0.96 | −0.9 · 0.97 | −0.4 · 0.99 |

The mean is unweighted over distances, so far distances (where errors are largest, e.g. −4.7 to −5.8 pp at d = 5 on
5m, H ≥ 60) weigh as much as near ones. Other evidence, consistent with this table:
- E4 R4: p₀ is within 4.2-5.9 pp of the leave-stream-out truth on 1h, 1.2-2.4 on 5m, 0.9-2.5 on BTC before any
  learning (MATH F-28). L2.
- E5 S3: one-sided NQ/ES 1h, d = 1, H = 20: 0.727-0.766 observed against p₀ 0.721. L2.
- E3's 1h-like logistic curve (78 % BTC rows) under-predicts CME 1h by 6.6-10.5 pp and is not used at launch (MATH
  F-29 note; A-9): the same CME 1h effect seen through a different model. L2.
- F-29 (5m-like RESEARCH prior) on the 5m sets at H = 60: within −1.8 to +3.8 pp of the observed rate per distance
  (in-sample overlap with E3's fit period on the 5m sets) [QM1]. L2.

### F. Implementation
F-28 uncapped, Φ by the Numerical Recipes erfc (MATH EX-01); evaluated at d̃ = clamp(d, 0.25, 6). Cell rule
(MATH B10.1): RESEARCH (F-29) only for EQIDX/ENERGY at ≤ 15 min and H = 60 with lvr valid; NONE (p₀) everywhere else,
including every 1h chart. OE50 shifts the level per distance bucket (F-50).

### G. Reliability
- p₀ is a good regime-blind baseline on 1m, 5m and BTC 1h (mean error ≤ 1.8 pp, slope 0.84-0.99 at H ≥ 20) and a
  biased one on CME 1h (−5 to −6 pp). L2.
- **What the CME 1h bias touches** (L4, derived from the L2 numbers; not measured on engine output):
  - the K3 level of every NONE-cell prior: corrected on average by OE50, not per hour;
  - **Approaching (F-32)** on NONE cells: at H = 20 the observed 0.5 crossing is at d ≈ 2.15-2.17 on CME 1h
    (interpolated between d = 2 and 3) against the threshold 1.885, so Approaching is about 13 % stricter in distance
    than intended: fewer Draw markers, never more. On the 5m sets the observed crossing is 1.83-1.91, within ±3 % of
    1.885;
  - **ETA50 (F-35):** on CME 1h the true median time is about (0.625/σ₁*)² ≈ 0.66-0.77 of the printed value at
    σ₁* 0.71-0.77, before grid rounding;
  - the EM_H fallback 0.42156·√H (F-41), used only while the cone has n_eff < 10 and labelled "model"; KB20 §6 D
    and §13 D7 quantify its error against the empirical typical move (+4-19 % at H = 5, −4-14 % at H = 120).
- **What it does not touch:** ranking (F-30) and Draw Score (F-33), which are order statistics of a function strictly
  monotone in d̃ (math, §0 reading A).

### H. Failure
- **Custom H = 5:** raw p₀ has slope 0.58-0.80 on every real set [QM1], outside the gate's clause (d) interval
  [0.8, 1.25]. Whether OE50's seven per-bucket shifts restore the slope is untested (§16 U3). Grid horizons
  (H ≥ 20) have β = 0.83-0.99.
- **Broken data:** atlas 13's "broken base" (GC 1h with roll gaps; CITL −6.0 pp) was never labelled by any gate
  [atlas 13 §0.2]. The prior is only as good as A.
- **Hour-dependent bias** survives OE50, which averages over hours (RT_math gate simulation: a ±0.10 cell bias stays
  ±0.06-0.07 after OE50 [MATH B12.3]); clause (e′) is what keeps it from becoming a K4 label.
- **The wrong scale.** E17's L1 is the same formula with σ̂₁ = the training SD of one-bar close changes (E17 T2
  definition), 16-43 % above 0.625 on these data. Re-scored with that scale, QM1's observed rates give a mean error of
  +3.7 to +9.2 pp at H = 5 and +2.1 to +10.3 pp at H = 20 (over both: 1m, 5m and BTC +3.7 to +10.3; CME 1h +2.1 to
  +5.3), against −0.3 to −5.5 pp with 0.625; the control, whose SD is 1.04 × 0.625, moves by under 1 pp [QM4]. L2 on QM1's grid.

### I. Validation
[QM1] (every-bar touches, seven sets, control); [QM4] (the scale effect, arithmetic on QM1); E4 R4
(leave-stream-out); E5 S3 (one-sided base rates with bootstrap intervals); VP P6-P1 (gate false labels) and P6 marker
tests. QM1 is the test KB15 §3 I lists as not done ("per-H CITL of the uncapped p₀ with the strict rule on CME and
BTC"), with hi/lo-resolved touches; the strict-vs-non-strict comparison it also asks for is still open (§16 U7).
Recommended Phase 6 addition: an hour-of-origin probe audit on CME 1h (§14 D3).

### J. APEX integration
- **M17:** F-28 as the NONE-cell prior (K3, never shown as a percentage), F-29 for the RESEARCH cell, F-32 Approaching,
  F-35 ETA50 (coded per ARCH R-63). Kept as specified.
- **M21:** OE50 (F-50) and the gate (B12.3) carry the level correction and its certification.
- **M20:** EM_H fallback only.

### K. Sources
MATH §A3, F-28, F-29, F-32, F-35, B10.1, B12.3; ARCH §8.5, R-37, R-63; KB15 §3, §13 D8, §15 Q3; KB20 §6 D; atlas 11
§1, §3.12; atlas 13 §0.2; E3 B.7; E4 R4; E5 S3, §7; E17 T2; [P-chk Part 2]; [QM1]; [QM4]. Broadie, Glasserman & Kou
(1997), the continuity correction for discretely monitored barriers [PR, search-verified 2026-12-16; not
opened].

---

## 4. T3 · Competing risks: the race, conditional probability and the break-even identity

### A. Concept
Target at +a, stop at −b, horizon H: three outcomes (target first, stop first, neither within H). (Π↑, Π↓, N) is the
**joint** law of the first event; Π↑ + N is the **marginal** "stop not hit first"; P↑ = Π↑/(Π↑ + Π↓) is the
**conditional** probability of target first given a decision (MATH §A3). Separately, the **break-even identity**:
under zero drift, every bracket has expected gross R = 0, so a direction probability is not a profitability
statement (spec ∞ §8.4).

### B. Foundation
- Two-barrier first exit of driftless Brownian motion: a Fourier sine series in exp(−n²π²σ₁²H/(2L²)), L = a + b, with
  limit b/(a + b) as H → ∞ (gambler's ruin) [EDU, standard result; MATH F-34].
- Optional stopping: a martingale stopped at a bounded time min(τ, H) has expectation equal to its start, so the
  bracket's expected gross R is 0 for any (a, b, H) (math; MATH §A3).

### C. Mechanism
- **Why the split is scale-free:** once σ₁√H ≫ L the split is b/(a + b) whatever σ₁ is; σ₁ only sets how fast N decays
  and how far the finite-H split sits from its limit. So F-34's split inherits none of p₀'s CME 1h bias at H ≥ 20.
- **Why N fails at short H:** the same fat-tailed shape as in §3 C. For small brackets real data reach a barrier less
  often than the Gaussian at scale 0.625 (N too low in the model); for wide brackets at short H more often (fat
  tails).
- **Why gross R is not exactly 0 on bars:** a bar that crosses both barriers is a tie, and the O7 rule (MATH F-63)
  books it as stop first. With a symmetric chance of either order inside the bar, the expected bias is
  −tie·(1 + a/b)/2 R.

### D. Mathematics
- F-34 series, term count n_T, clamps; P↑ and N as above.
- Gross R: +a/b on target first, −1 on stop first, s·(C_{t+H} − C_t)/(b·A_t) on neither; E[R] = 0 (zero drift).
- O7 tie bias: −tie·(1 + a/b)/2 (derived here; measured below).
- Overshoot: crediting an exit at the barrier when a discrete path crossed beyond it biases R by about
  0.5826·σ_step·(P(stop first) − P(target first))/b; crediting at the crossing price gives 0 [P-chk Part 4].

### E. Data
[QM2], every-bar origins, long and short brackets pooled (a sample drift cancels to first order), strict touch, ties
as stop first, brackets (a, b) ∈ {(1,1), (2,2), (1,2), (2,1)} ATR, same seven sets as QM1:

**Race triple.** Mean over the four brackets of (obs − model), pp, for the "neither" share N:

| Dataset | H = 5 | H = 20 | H = 60 | H = 120 |
|---|---|---|---|---|
| NQL 1m | +0.6 | +2.4 | +0.3 | +0.1 |
| NQL 5m | +3.6 | +4.4 | +1.0 | +0.3 |
| ES 5m | +3.3 | +4.3 | +0.9 | +0.2 |
| CL 5m | +1.6 | +2.8 | +0.7 | +0.2 |
| NQL 1h | +6.2 | +0.4 | +0.0 | −0.0 |
| ES 1h | +4.6 | +1.0 | +0.1 | −0.0 |
| BTC 1h | +4.8 | +4.4 | +0.5 | +0.0 |
| Control, model at 0.625 | −1.8 | −0.6 | −0.0 | −0.0 |

- 1-ATR bracket at H = 5: observed N 0.154-0.292 against 0.114 modelled. 2-ATR bracket at H = 5: observed N
  0.637-0.684 against 0.695, i.e. *more* decisions than modelled (fat tails). L2.
- Control at its own scale (0.6514): observed N exceeds the series by +0.8 to +1.3 pp at H = 5 and ≤ +0.4 pp at
  H = 20, the combined effect of discrete monitoring and ATR estimation noise. A 64-sub-step simulation moves the
  (1, 2, 20) race by 0.4 pp [P-chk Part 3]. So discrete monitoring explains at most about 1 pp of the real-data
  excess; the rest is the shape of short-horizon moves. L2 (control) + L4 (attribution).

**Conditional split.** P(target first | decided) against b/(a + b): within 1.7 pp on every set and bracket at
H ≥ 20 (e.g. (1, 2): 0.655-0.676 against 0.667). The largest deviations are on 1h symmetric brackets (NQL 1h (1,1)
0.484), where target-first falls short of 0.5 by half the tie share (0.032): the O7 rule, not the market. At H = 5
the finite-H split differs from the limit by design: (1, 2) observed 0.722-0.754, finite-H model
0.474/(0.474 + 0.148) = 0.762, limit 0.667. On range races F-34's decided value has slopes 0.92-1.03 [PM1]. L2.

**Break-even identity.** Pooled gross R (batch-means SE):

| Dataset | (1,1): R · tie share | (2,2): R · tie share |
|---|---|---|
| NQL 1m | −0.0044 (0.0004) · 0.004 | −0.0016 (0.0005) · 0.002 |
| NQL 5m | −0.0103 (0.0006) · 0.010 | −0.0046 (0.0008) · 0.005 |
| ES 5m | −0.0088 (0.0012) · 0.009 | −0.0021 (0.0007) · 0.002 |
| CL 5m | −0.0090 (0.0012) · 0.009 | −0.0026 (0.0016) · 0.003 |
| NQL 1h | −0.0324 (0.0024) · 0.032 | −0.0071 (0.0019) · 0.007 |
| ES 1h | −0.0223 (0.0040) · 0.022 | −0.0063 (0.0034) · 0.006 |
| BTC 1h | −0.0168 (0.0011) · 0.017 | −0.0045 (0.0010) · 0.005 |
| Control | −0.0003 (0.0001) · 0.000 | +0.0000 (0.0000) · 0.000 |

(H = 60 shown; H = 20 and 120 are the same to ±0.001.) On symmetric brackets R equals −tie share to the third
decimal; asymmetric brackets agree with −tie·(1 + a/b)/2 within about 2 SE. Long and short means differ by the sample
drift (CL 5m (2,2): long +0.031 to +0.036, short −0.036 to −0.042). L2.

### F. Implementation
- F-34 (M17) is a Detailed/Debug K3 readout shown as the joint triple, never on markers or alerts and never K4 in v1
  [ARCH §8.5], computed on the last confirmed engine bar only [ARCH R-19]; no race threshold enters the marker logic
  (MATH F-60, clause D·Draw: "No race threshold").
- F-57 (M22) prints the zero-edge drag −CRR in O7's unit R = S (MATH §A3, AI-17 superseded). **REMOVED by R-106.**
- F-65 opens permission-matched placebo records with the median marker geometry, and F-67 (M23) compares marker and
  placebo **gross** R with one confidence sequence on the difference, margin 0.02 R. **REMOVED by R-106.**

### G. Reliability
- The conditional split is the most reliable probability statement in this domain (scale-free; L2 on seven sets plus
  PM1). The "neither" share at H ≤ 20 is the least reliable (model too low by up to 6.2 pp on average).
- The identity is exact in the control and holds on real bars up to the tie rule (L2).
- At the engine's 2-ATR scale of geometry (the placebo's pre-30-marker default a = 2.0, b = 1.9 [MATH F-67]; markers
  have b > a [MATH F-60, derived property]) the tie bias is about −0.002 to −0.005 R on 5m and −0.005 to −0.007 R on
  1h (the (2,2) tie shares of QM2 times (1 + a/b)/2 ≈ 1), below the 0.02 R materiality of F-67. The verdict compares
  markers with placebo records that copy the median a/A and b/A of the last 30 markers and excludes default-geometry
  records [MATH F-67; ARCH RT_math M-6], so the two ledgers share fills and close-to-equal geometry and the bias
  cancels in the difference to first order. L4 (derived from L2).

### H. Failure
- Drift: a K3 race is zero-drift by construction; in trending samples the long/short split moves by several pp.
  That is the definition, not an error, and it is why the race is not shown as a directional probability.
- Gaps through a barrier: QM2 credits the barrier exactly; real fills at the open are worse, the separate gap-risk
  term of F-57 [MATH §A3, RSK-03].
- A first-passage probability is not a win probability: as a win probability E17's race has BSS −0.30 to −0.39 at
  H = 5 (MATH §A3).

### I. Validation
[QM2]; [PM1]; [P-chk Parts 3-4]; E17 T3 and T6 (no positive net R in 32 cells); E16 (setups ≈ random entries with the
same geometry before costs); VP P6-M1 (the kill rule on marker vs placebo).

### J. APEX integration
- **M17:** F-34 triple and tilt as K3 Detailed/Debug readouts. Kept. KB15 §13 D7 says the race's K3 values "carry
  the +4-6 pp short-H bias"; with σ₁ = 0.625 QM2 puts that bias mostly in N (decisions over-predicted by up to 6.2 pp
  on average at H ≤ 20, each side by at most 3.6 pp; four-bracket means), not in the split.
- **M22:** −CRR drag as the zero-edge benchmark. **REMOVED by R-106** (was: kept; the O7 tie bias is documented here as a known, sub-material
  addition, §14 D6).
- **M23:** gross-R difference verdict with matched placebo. **REMOVED by R-106** (was: kept; QM2 supports the choice of
  gross R and matched geometry).

### K. Sources
MATH §A3, F-34, F-57, F-60, F-63, F-65, F-67; ARCH §8.5, R-19, R-45, RT_math M-6; KB15 §4, §5, §13 D7-D8; E16; E17
T3, T6; [P-chk Parts 3-4]; [PM1]; [QM2].

---

## 5. T4 · Bayesian updating and calibration: OE50, the slope and the K3 → K4 gate

### A. Concept
A prior probability is corrected by the outcomes it predicted (Bayesian shrinkage), and a number is called a
probability only after an equivalence test shows it is calibrated (calibration in the large, slope, per-cell
equivalence). The calibration hierarchy and the number types are atlas 13's; the engine's forms are MATH §A4 and B12.

### B. Foundation
- Beta-Binomial conjugacy (math): with a Beta(m·p̄, m·(1 − p̄)) prior and K hits in n trials the posterior mean is
  (K + m·p̄)/(n + m); minus p̄ this is (K − E)/(m + n) (MATH §A4, EX-18; [P-chk Part 5] reproduces 0.0400).
- Calibration regressions: the logistic slope of outcomes on logit p̂ is the probability analogue of the
  Mincer-Zarnowitz forecast regression [Mincer & Zarnowitz 1969, PR, search-verified by KB16].
- Proper scoring rules reward calibration and sharpness together (§10).

### C. Mechanism
OE50 shrinks each distance bucket's level toward its prior with a prior worth m = 50 outcomes. It repairs a wrong
*level* and cannot repair a bias that varies *within* a bucket (by hour, regime or cell): the RT_math gate simulation
found a ±0.10 cell bias stays ±0.06-0.07 after OE50 while the overall CITL is ≈ 0 [MATH B12.3]. That is why the gate's
cell clauses (e), (e′) are equivalences, not "no proven bias".

### D. Mathematics
- shift_b = (K_b − E_b)/(50 + n_b); p_disp = clamp(p_prior + shift_b, 0.01, 0.99); weighted PAV on the shifts keeps
  monotonicity (F-50).
- Gate (B12.3): (a) sample, (b) frozen value, (c) |S|/n + u(V)/n ≤ 0.05, (d) β ∈ [0.8, 1.25], (e)/(e′) the same
  equivalence per tercile and session bucket, (f) selected-target clause, (g) n_b/deff ≥ 150; OFF thresholds 0.06 and
  [0.75, 1.33].
- ECE floor of a perfectly calibrated forecast ≈ Σ_k (n_k/n)·√(2/π)·√(deff·p̄_k(1 − p̄_k)/n_k) (F-54).

### E. Data
- **E4 R4:** OE50 is never worse than its prior by more than 0.85 % log loss; it repairs a wrong prior (BTC with a
  cross-asset prior, a gain of 0.93-1.39 %); it costs 0.3-1.3 % when the prior is already right. Isotonic and 10-bin
  recalibration are worse than the prior in 48/48 comparisons (MATH F-50, §A4). L2.
- **Atlas 13 R8-G** (real candidate probes): the APEX-style gate false-labelled materially miscalibrated forecasts on
  0.3 % of checks (1.0 % among checks where its sample clauses held) and on 2 of 102 streams; it labelled the
  calibrated backbone on 58.8 % of the last 1,000 bars (1h 6/6 streams, 100 %; 5m 11/18, 43 %). Gated online Platt
  cost 0.00-0.04 % on 13 clean sets and gained 5.59 % on the broken GC 1h base, where OE50 cost 1.00 % [atlas 13
  §0.2]. L2.
- **Clause (c) arithmetic:** n ≥ 789 / 5,172 / 8,949 at deff 1 / 5 / 8 with zero bias; P(pass) = ½ for a calibrated
  display at n ≈ 1,199 / 7,536 / 12,848 [MATH EX-19; P-chk Part 6]. Math + simulation.
- **ECE noise:** a perfectly calibrated iid forecast with p ~ U(0.05, 0.95) and ten bins shows median ECE 4.57 pp at
  n = 500 (floor formula 4.63), 3.24 at 1,000, 2.30 at 2,000, 1.62 at 4,000 [P-chk Part 7]. Simulation.
- **Raw p₀ slopes** (what the gate would see before OE50): 0.58-0.80 at H = 5, 0.83-0.99 at H ≥ 20 [QM1]. L2.

### F. Implementation
F-48 (blocks), F-49 (142 block statistics), F-50 (OE50, ON for every cell at launch), F-51 (drift audit), F-52 (IRLS
slope on 20 logit bins), F-53 (interval), F-54 (ECE with floor, Debug only, ≥ 2,000 records over ≥ 1,000 bars).

### G. Reliability
L2 for OE50's safety and the gate's low false-label rate; the gate's availability is low on 5m by design. The
equivalence form of (e)/(e′) is supported by simulation (RT_math), not by real-probe data. L4 for the claim that (e′)
blocks the CME 1h hour pattern (§3 H): the session biases at H = 20, d = 2 (−7 to −13 pp in two of four blocks [QM1
Q8]) are well outside the 5 pp equivalence, so (e′) should fail there until enough data shows otherwise.

### H. Failure
- A broken base (data errors) is not repaired by OE50 [atlas 13 R8-G]; the conflict with E4's BTC repair is open
  (atlas 13 §8 P4; §15 D8).
- Hysteresis of the gate is untested (P6-P1).
- An ECE read without its floor looks like miscalibration at n ≤ 1,000 (4.6 pp at n = 500 on a perfect forecast).

### I. Validation
E4 R4; atlas 13 R8-G (reproduced by R10); RT_math gate simulation (`apex/APEX_TESTS/math/rt_math_gate_sim.py`, cited
by MATH B12.3); [P-chk Parts 5-7]; VP P6-P1, P6-P10 style tests.

### J. APEX integration
- **M21:** OE50 only (LEDGER C-06, as adopted in ARCH §10.3); gated online Platt is the Phase 6 challenger (MATH §A4;
  atlas 11 rank 7 and atlas 13 §3.13 are overridden by C-06; KB15 §13 D1). The gate as specified (KB15 §9 holds its
  full A-K treatment).
- **M26:** ECE beside its floor, never alone.

### K. Sources
MATH §A4, F-48 … F-54, B12.3, EX-18, EX-19; ARCH §10.3, §10.5, §20 C-04; LEDGER C-06; KB15 §7-§9, §13 D1-D3; atlas
13 §0.2, §3.17-§3.18; atlas 11 §3.13-§3.14, §3.18; E4 R4; E15; [P-chk Parts 5-7]; [QM1]. Mincer & Zarnowitz (1969) [PR, search-verified by KB16]; Bröcker &
Smith (2007), consistency bars [PR, as recorded by atlas 13 via the study].

---

## 6. T5 · Dependence: the design effect, effective sample size and anytime-valid inference

This topic is §7 (its A-K are there), because the dependence budget is easier to read after the regression and time
series facts it rests on are in view. The order here follows the engine: T2-T4 produce the outcomes, T5 counts them.

---

## 7. T5 · Dependence (continued): A-K

### A. Concept
Outcomes whose windows overlap share one price path, so n records carry less information than n independent ones. The
design effect deff = Var(mean)/(Var(one)/n) measures by how much; n_eff = n/deff is the honest count (KB14 §5). Repeated
looks at accumulating data need intervals that are valid at every look (confidence sequences).

### B. Foundation
- For an H-bar sum of a driftless random walk deff ≈ H; for its sign ≈ 1 + 0.727·H (math) [KB14 §5].
- Normal-mixture confidence sequence: u(v) = √((v + ρ)·ln((v + ρ)/(ρα²))), ρ = 10, α = 0.05, valid uniformly over
  looks (asymptotically when V is estimated) [Howard et al. 2021, PR, study-verified; MATH §A8].

### C. Mechanism
- One-sided touch indicators of nearby origins are positively correlated because the same excursion resolves them.
- **Pooling sides cancels part of it:** for one origin the up-touch residual and the down-touch residual are
  negatively correlated (a path that went far up rarely went far down within H), so a ledger that mixes both sides has
  a smaller deff than either side alone. KB14 records the same effect on the engine's probe population: deff 3.8 for
  14 probe slots per issue bar (2.2 for 8) because up- and down-side residuals of one path partly cancel [KB14 §5].
- Block variances with blocks of 4H under-state the true deff by 4-9 %, with 2H by 10-16 % (synthetic) [S1-chk
  Part 2; KB14 §5 G]; the engine's blocks are ≥ 4H, so its intervals are a few percent narrow (RT_math found 5-9 %).
  E5 S3's real-data deffs come from a stationary bootstrap with mean block 2H, so they read 10-16 % low on the same
  argument [KB14 §5 G].

### D. Mathematics
V = G/(G − 1)·Σ_g (E_g − N_g·ē)², deff = max(1, V/Σp̂(1 − p̂)), n_eff = n/deff (MATH §A8; the floor is a spec-fill,
AI-11). Wilson on (k/deff, n/deff) (F-66). CS on a sum: S/n ± u(V)/n.

### E. Data: the dependence budget

| Outcome | H | deff | deff/H | Source |
|---|---|---|---|---|
| Synthetic one-sided touch at p ≈ 0.5 | 20 / 60 | 12.2 / 33.8 | 0.61 / 0.56 | [S1-chk Part 2] |
| H-bar sum of a random walk (theory) | any | ≈ H | 1 | [KB14 §5] |
| Sign of an H-bar sum (theory) | any | ≈ 1 + 0.727·H | ≈ 0.73 | [KB14 §5] |
| Real one-sided touch, NQ/ES 1h, d = 0.5-3 | 20 | 4.4-10.8 | 0.22-0.54 | [E5 S3] |
| same | 60 | 5.6-27.9 | 0.09-0.47 | [E5 S3] |
| Real two-sided pooled touch residual (y − p₀), seven sets, d = 0.5-5, blocks 4H | 5 | 1.0-4.1 | 0.20-0.82 | [QM1 Q5] |
| same | 20 | 2.1-10.9 | 0.11-0.55 | [QM1 Q5] |
| same | 60 | 2.3-17.3 | 0.04-0.29 | [QM1 Q5] |
| same | 120 | 3.0-20.4 | 0.03-0.17 | [QM1 Q5] |
| ES 5m H = 30 coverage-type indicator (batch means / bootstrap / Newey-West) | 30 | 4.2 / 4.0 / 3.8 | ≈ 0.13 | [atlas 11 §3.19 via KB14 §5] |
| Engine probe population, synthetic, 14 slots | 60 | 3.8 | — | [KB14 §5] |

Reading: every measured deff is below H; the largest ratios are synthetic one-sided touches (≈ 0.6·H) and the
theoretical H-bar sum (≈ H). QM1's deff grows with distance (far levels resolve slowly and together) and is lowest
near the price. QM1's values carry the 4H-block under-statement of a few percent (C above). L2 + math.

Repeated looks: re-testing at fixed α after every record gave a false edge on 13.5 % of 288 no-skill paths [LEDGER
row 171 via MATH §A8]; a two-window "drift changed" rule false-alarmed on 77-99 % of null paths [atlas 11 §1 fact 6].
The CS reaches u(10) 11.56, u(100) 30.38, u(1,000) 103.50, u(10,000) 359.35 [MATH EX-19; P-chk Part 6]. L2 + math.

### F. Implementation
- **On chart:** block statistics (F-48, F-49), deff with the floor (MATH §A8), Wilson on effective counts (F-66), the
  CS in F-51, gate clauses (c), (e), (e′), (f) and F-67; coverage on n_eff = count·S/H (F-42; ARCH R-87).
- **Offline (VP §5 item 4):** overlapping-window outcomes use deff = V/Σp(1 − p) and n_eff = n/H.

### G. Reliability
The direction of every comparison is the same: the measured deff never exceeds H. So VP's n/H accounting is
conservative for touch indicators and about right for continuous H-bar outcomes (sums, R with a time exit). The
engine's estimated deff is adequate but slightly narrow (4-9 %). L2.

### H. Failure
- Too few blocks: V is noisy at G < 20, which is why clause (a) requires G ≥ 20 and F-67 ≥ 20 blocks.
- Dependence across instruments on one session (pooled offline tests) needs clustering by calendar day [atlas 11
  §1 fact 4, §3.20; Cameron, Gelbach & Miller 2008, on few clusters].
- Dependent-data CS theory beyond the asymptotic argument is recent [Ge & Liu 2026, arXiv 2610.29288, PRE,
  study-verified, abstract only; record source-opened 2026-12-17]; the engine's CS is asymptotic in V (MATH §A8).

### I. Validation
[S1-chk Part 2] (true deff vs block estimate); [E5 S3] (bootstrap deff); [QM1 Q5]; RT_math deff 3.8 / 2.2; VP P6
statistics use the larger of the bootstrap and HAC standard errors (VP §5).

### J. APEX integration
M21 (V, deff, n_eff, CS), M23 (Wilson-deff R rates, verdict CS; **REMOVED by R-106**), M20 (coverage n_eff), M26 (readouts of n, n_eff,
deff). Offline: VP §5.

### K. Sources
MATH §A8, F-42, F-48, F-49, F-51, F-66, F-67; ARCH R-45, R-87; KB14 §5; atlas 11 §1, §3.19-§3.21; atlas 13 §3.17; E5
S3, §7; [S1-chk Part 2]; [P-chk Part 6]; [QM1]. Howard, Ramdas, McAuliffe & Sekhon (2021) [PR, study-verified];
Johari, Koomen, Pekelis & Walsh (2017) on peeking [PR, search-verified]; Cameron, Gelbach & Miller (2008) [PR,
search-verified];
Kish (1965) on the design effect [EDU, search-verified 2026-12-17]; Ge & Liu (2026) [PRE, study-verified, abstract only].

---

## 8. T6 · Regression and econometrics

### A. Concept
Regression estimates a conditional mean or quantile from features; econometrics adds the inference rules for
dependent, heteroskedastic and non-stationary data (HAC errors, spurious regression, cointegration, forecast
comparison).

### B. Foundation
Gauss-Markov and its failure modes (heteroskedasticity, serial correlation, collinearity) [EDU]; spurious regression of
independent random walks [Granger & Newbold 1974; Phillips 1986, PR, search-verified]; HAC variance [Newey & West 1987,
PR, search-verified by KB16]; quantile regression [Koenker & Bassett 1978, PR, search-verified]; out-of-sample R²
against the historical mean [Welch & Goyal 2008; Campbell & Thompson 2008, PR, search-verified].

### C. Mechanism
- Mean-return regressions fail because there is no stable linear signal to estimate (§8 of KB17; item 1 of §0): with
  R² ≈ 0 any fitted coefficient is mostly noise, and noise costs out of sample.
- Quantile regression works partly because the volatility state predicts the spread, not the centre (§0 item 2).
- Overlapping 12-bar targets make residuals autocorrelated by construction: Durbin-Watson 0.166-0.175 against the
  theoretical 2/12 = 0.167 [K1-T8]. Classical t-statistics are then too large; Newey-West(12) cut the count of
  |t| > 2 coefficients from 0-8 to 0-4 per series [K1-T8].

### D. Mathematics
OLS, ridge, lasso, elastic net, Huber; logistic IRLS; quantile (pinball) loss; Newey-West HAC with lag ≥ H − 1 on
overlapping targets; Engle-Granger cointegration test; VIF = 1/(1 − ρ²). All verified numerically by KB16 (e.g. VIF
10.276 at ρ = 0.95; DW ≈ 2(1 − ρ̂₁); own Newey-West SE = statsmodels) [K1-T0b, T0c].

### E. Data [K1-T8, T1, T1b]
- 14 standard technical features, six 1h series, chronological 60/40 split with a 12-bar purge: in-sample R²
  0.6-1.4 % (F-test p < 0.01 on 5/6); out of sample R² ≤ +0.12 % for every mean model, 39 of 42 cells negative (down
  to −7.5 %); cross-validated lasso and elastic net set all coefficients to zero on 5/6 series.
- Logistic sign models: OOS log loss worse than the base rate on 6/6, AUC 0.475-0.543.
- Quantile regression on volatility state: τ = 0.9 pinball loss −5.6 to −15.3 % (6/6); τ = 0.1 −2.2 to −6.9 %; median
  −0.8 to +0.6 %.
- Collinear trend trio: VIF 8.6-24.4; fitting on the two halves of the training block flips the sign of 1-3 of 3
  trend slopes on every series.
- Spurious regression: independent random walks, n = 1,000: |t| > 1.96 in 92.6 % of level regressions (75.8 % even
  with Newey-West(12)), 5.0 % in differences.
- Equity-index futures: Engle-Granger does not reject "no cointegration" (p 0.08-0.71) although level R² is
  0.43-0.99 with DW 0.003-0.017.
All L2.

**Information view (derived here, L4):** with the Gaussian-channel conversion I = ½·ln(1 + SNR) [KB18 §0 item 5], the
best positive OOS R² of 0.12 % carries at most ½·ln(1 + 0.0012/0.9988) ≈ 0.0006 nats per 12-bar window about the
return, against a ceiling of 0.26 nats that an oracle knowing the next 20 bars' realised volatility has about |R_20|
[KB18 §0 item 4]. Direction carries three orders of magnitude less usable information than scale in these data.

### F. Implementation
Offline only: the logistic MLE behind F-29 (ARCH §8.2 export protocol: leave-one-instrument-out and fresh-period
acceptance). On chart the only regression is the calibration slope F-52 (logistic IRLS on 20 binned statistics).
Quantile information is used non-parametrically as tercile-conditional empirical quantiles (U3) (MATH §A5).

### G. Reliability
L2 and strong for the negative results (pre-registered, six series, two families of models, consistent with E1 and
KB17). The quantile-regression gain is L2 but met the pre-registered "≥ 5 % at both tails" on only 2/6 series.

### H. Failure
Level-on-level regressions between instruments (spurious); in-sample significance read as evidence; collinear trend
features whose signs flip; any regression line extended as a forecast path (7-118 % worse than the random walk,
E1 §10 via MATH §A5).

### I. Validation
KB16 T8 and T1 with Diebold-Mariano (uniform kernel, HAC) [K1-T8]; E1 and E17 path tests; E15 learners.

### J. APEX integration
- **M17:** F-29 is an offline logistic fit, frozen. Kept.
- **M21:** F-52 IRLS slope. Kept.
- **M20:** U3 empirical tercile quantiles instead of quantile regression (MATH §A5 governs; §15 D5).
- **Not used:** any mean-return or sign regression, regression paths, online re-fitting in Pine, R²/t displays,
  inter-instrument level regressions (KB16 EXCLUDE; MATH §A5).

### K. Sources
KB16 §0, §13, §16; MATH §A5; atlas 11 §3.10-§3.11, §3.14, §3.20; E1 §10; E3 B.7; [K1-T0b, T0c, T1, T1b, T8].
Granger & Newbold (1974), Phillips (1986), Newey & West (1987), Koenker & Bassett (1978), Welch & Goyal (2008),
Campbell & Thompson (2008), Engle & Granger (1987), Durbin & Watson (1950, search-verified through secondary reference
lists), Breusch & Pagan (1979), White (1980), Mincer & Zarnowitz (1969), Clark & West (2007) [all PR, search-verified
by KB16].

---

## 9. T7 · Time series: stationarity, memory, clustering and the clock

### A. Concept
Which properties of the return process persist through time (and can therefore be used by a causal indicator), and
which are artefacts of tests that assume what the data violate.

### B. Foundation
Unit-root and stationarity tests (ADF, KPSS) [Dickey & Fuller 1979; Kwiatkowski et al. 1992, PR, search-verified by
KB17]; portmanteau tests and their robust versions [Ljung & Box 1978; Lobato, Nankervis & Savin 2001, PR,
search-verified]; GARCH [Bollerslev 1986, PR, atlas-verified]; intraday periodicity [Andersen & Bollerslev 1997, PR,
study-verified]; stylised facts [Cont 2001, PR, search-verified by KB17].

### C. Mechanism
Returns are close to a martingale difference with strongly persistent, clock-modulated variance. Classical tests that
assume constant variance (Ljung-Box) or no seasonality (GARCH on raw intraday data) mistake the variance structure for
something else.

### D. Mathematics
ACF and robust portmanteau Q*; GARCH(1,1) α + β; Wilder RMA as EWMA (α = 1/14); hysteresis state machines. Details
in KB17 §2-§9.

### E. Data [K1-T1 … T7]
Prices I(1), returns stationary (12/12); lag-1 return ACF within ±0.042; AR/ARMA OOS R² −1.5 % to −0.01 %; |r| ACF
0.20-0.35 at lag 1, 0.12-0.22 at lag 20; Ljung-Box(20) rejects on 90.7 % of simulated GARCH paths with zero linear
autocorrelation (robust Q* 4.3 %); GARCH(1,1) α + β = 1.000 on every raw intraday set; hour-of-day volatility profile
correlates 0.86-0.94 between halves on CME (0.71 on BTC), hour-of-day mean returns not significant; BIC "breaks"
appear as often on no-break simulations; Markov-switching labels flip every 4-6 bars and never beat EWMA. All L2.

### F. Implementation
Wilder RMA for ATR14/ATR100; deseasonalised volatility percentile on ≤ 1h charts (F-17, agent 06); hysteresis labels;
zero drift; bounded windows instead of break detection (MATH §A6).

### G. Reliability
L2 and replicated across 12 intraday series for every row above. The one time-series fact that touches this role's
formulas directly is the clock: it is the cause (L4) of the CME 1h scale error of p₀ (§3 C) and of the session clause
(e′) in the gate.

### H. Failure
Reading Ljung-Box p-values on raw returns as predictability; reading GARCH persistence on raw intraday data as long
memory; using rolling Hurst, variance-ratio or Markov labels as live regime switches (MATH §A6 rejects all four).

### I. Validation
KB17 T1-T7 with simulations of each test's size; agent 06 [VR1] for the engine's three volatility states.

### J. APEX integration
M02 (RMA scales), M09 (deseasonalised percentile, hysteresis; agent 06), M17 (zero drift in F-28/F-34), M20 (F-36 flat
path), M21 (clause (e′)). Not used: ARIMA, Kalman or regression drift, GARCH in Pine, break detection, Markov
switching (MATH §A6).

### K. Sources
KB17 §0, §11-§14; MATH §A6; atlas 11 §3.7-§3.8, §3.17; agent 06 T3; [K1-T1 … T7]; sources as listed in B.

---

## 10. T8 · Information theory and scoring rules

### A. Concept
How much a forecast tells about an outcome (entropy, mutual information), and how to score a probability so that
honesty is the best strategy (proper scoring rules).

### B. Foundation
Shannon entropy and mutual information [Shannon 1948, PR, not opened per KB18]; KL divergence [Kullback & Leibler 1951,
PR, not opened]; strictly proper scoring rules [Gneiting & Raftery 2007, PR, not opened, cited via the atlas]; the
k-nearest-neighbour MI estimator [Kraskov, Stögbauer & Grassberger 2004, PR, passage read by KB18]; growth rate equals
information [Kelly 1956, PR, bibliographic record per KB18].

### C. Mechanism
Log loss is cross-entropy: its improvement over a baseline is the information the forecast adds, in nats. MI detects
any dependence, including scale dependence, which is why MI between a volatility feature and a *signed* return is not
evidence about direction [KB18 §0 item 4].

### D. Mathematics
LL = −(1/n)Σ[y ln p + (1 − y) ln(1 − p)]; Brier = (1/n)Σ(p − y)²; information gain = LL(baseline) − LL(model);
I = ½·ln(1 + SNR) for a Gaussian channel (MATH §A7; KB18 §5).

### E. Data [KB18 §0, §7]
- All 528 pre-registered OOS tests of permutation entropy, Lempel-Ziv and ordinal persistence fail for the big-move and
  direction targets. PE3 is a quadratically attenuated, direction-blind measure of lag-1 autocorrelation: a 2-SD PE3
  signal in a 120-bar window needs φ ≈ 0.62, against real |φ| ≤ 0.042.
- Only volatility-type features carry replicated MI, and only about the size of the move; five qualify at H = 5, none
  at H = 20; none carries replicated MI with direction.
- A jump-robust scale (ln median|r|) subsumes sample entropy.
All L2.

### F. Implementation
Offline: log loss is the primary score for model selection (E4 R4, E15); MI with a rank screen for the feature
registry. On chart: no information-theoretic number; calibration is monitored by CITL CS and slope; ECE is Debug with
its floor (MATH §A7).

### G. Reliability
L2 for the negative results (pre-registered, 11 datasets); math for the identities. The derived comparison in §8 E
(≤ 0.0006 nats about direction vs ≤ 0.26 nats about scale) is L4.

### H. Failure
Entropy read as "randomness" or as a directional signal (spec ∞ §8.8); MI on a signed return read as directional; MI
without a dependence-aware null (overlap inflates it); any score that is not proper (accuracy, hit rate) used to choose
between probability models.

### I. Validation
KB18 T1-T7 (numerical identity checks, pre-registered OOS tests, a disjoint 2026 holdout).

### J. APEX integration
M21 and M26 (log loss and Brier as offline and Debug metrics, ECE with floor), M15 (feature registry audit offline).
Not used: PE, LZ, SampEn, ordinal persistence, binned-return entropy, "surprise" scores (MATH §A7). FQS (F-43, K1) uses
coverage, not an information measure.

### K. Sources
KB18 §0, §5, §7, §10; MATH §A7; atlas 13 §3.18 (proper scores); E4 R4; E15; sources as listed in B.

---

## 11. T9 · Uncertainty of quantiles and intervals: the cone, its coverage check and the K4 interval

### A. Concept
Every range and every rate on the chart is an estimate from a finite, dependent sample. Its honest statement includes
what a *correct* estimate looks like at that sample size.

### B. Foundation
- Sample quantile definitions [Hyndman & Fan 1996, PR, search-verified by KB14]; MATH F-38 is their type 5 (Hazen).
- Binomial intervals: Wald fails at small n and extreme p; Wilson does not [Brown, Cai & DasGupta 2001, PR,
  search-verified by KB14; Wilson 1927, search-verified 2026-12-17].
- Interval-forecast coverage tests [Kupiec 1995; Christoffersen 1998, PR, search-verified by KB14].

### C. Mechanism
- The expected coverage of a new value by order statistics of c independent reference values is a ratio of ranks:
  for the Hazen [q10, q90] it is 0.8·c/(c + 1), whatever the distribution (math). A correct band is therefore narrow
  by construction at small c.
- Overlapping reference windows behave like c = W/k independent ones [F-chk Part 2].

### D. Mathematics
- E[coverage] = 0.8c/(c + 1): 0.667 (c = 5), 0.727 (10), 0.769 (25), 0.776 (33), 0.784 (50) [F-chk Part 1, matching
  Gaussian and t(3) simulation].
- F-53: hw = max(0.05, 1.96·√(deff·p(1 − p)/n_b)). The floor binds when p(1 − p) ≤ m·0.05²/1.96² with m = n_b/deff,
  i.e. always (for any p) once m ≥ 385 (computed here).

### E. Data
- **Cone coverage, overlapping origins** [F-chk Part 2]: with evaluations 20 or 60 bars apart, Gaussian, t(3) and
  GARCH paths, coverage at c = 25 is 0.775-0.781 and at c = 33 0.778-0.791, close to the iid values 0.769/0.776.
  Simulation.
- **Coverage self-check power** [F-chk Part 4]: at n_eff = 25 a Wilson 95 % interval excludes 0.80 only when
  ĉ ≤ 0.643 or ĉ ≥ 0.957; EX-29's ĉ = 0.770 gives [0.576, 0.892]. Math.
- **√k interpolation** [F-chk Part 3]: if the true quantile grows like k^α with α ∈ [0.39, 0.77] (E17 B4's range), the
  interpolation between anchors errs by at most 2.8 % in width at H = 20 (coverage error ≤ 1.2 pp), 3.8 % at H = 60
  (≤ 1.65 pp) and 9.6 % at H = 120 (≤ 4.0 pp, at k = 7 between the anchors 3 and 20); the mean error over non-anchor k
  is ≤ 0.5 pp. Math (synthetic growth laws).
- **K4 interval** [QM3] (exact binomial sums on m = n_b/deff effective outcomes):

| m | F-53 minimum coverage over p ∈ [0.50, 0.99] | Wald (no floor) minimum | Wilson minimum | F-53 = ±5 for every outcome when |
|---|---|---|---|---|
| 150 | 0.9335 (p 0.82) | 0.7777 (p 0.99) | 0.9353 (p 0.99) | p̂(1 − p̂) ≤ 0.098 (p̂ ≥ 0.89) |
| 300 | 0.9428 (p 0.62) | 0.7987 (p 0.99) | 0.9411 (p 0.97) | p̂ ≥ 0.73 |
| 600 | 0.9873 (p 0.50) | 0.9304 (p 0.99) | 0.9412 (p 0.99) | always |
| 1,500 | 0.9999 (p 0.50) | 0.9203 (p 0.99) | 0.9422 (p 0.97) | always |

### F. Implementation
F-37 rings (W_g = 33·H per tercile), F-38 Hazen, F-39 √k interpolation (E1 §11.4 NOT RUN; atlas 12 R8-I within
0.6-1.0 pp; P6-F1), F-40 status at n_eff = count/H with thresholds 25 and 10, F-42 coverage on n_eff = count·S/H with
Wilson, F-43 FQS shrinking ĉ toward 0.80 with weight 25, F-53 and F-66.

### G. Reliability
- A correctly working cone is expected to read ĉ ≈ 0.77-0.78 at c = 25-33, not 0.80 (math + simulation). VP W5's
  acceptance floor ĉ ≥ 0.74 at n_eff ≥ 25 (VP-D4) already sits below that expectation, so the acceptance rule is
  compatible; the label "80 % of closes" states the asymptote and is honest to within about 2-3 pp.
- On one chart the coverage check can only detect gross failures (ĉ ≤ 0.64 at n_eff 25).
- F-53 is at least as good as Wilson in its domain (m ≥ 150 by clause (g)): its floor makes it conservative, and for
  m ≥ 385 it is exactly atlas 13's "±5". The unfloored Wald form would under-cover (0.78 at m = 150, p = 0.99).
  Math (exact sums).

### H. Failure
- Reading ĉ = 0.78 as under-coverage; reading ±5 as a per-bucket certificate (it is the gate's in-the-large
  tolerance; atlas 13 §3.18 R10).
- F-53's p is the OE50 display, not the raw bucket rate, and the effective-count model treats dependence as a pure
  variance inflation; QM3's coverage is for that model.
- √k interpolation at H = 120 between k = 3 and 20 can err by up to 4 pp of coverage if the true growth exponent is
  far from ½.

### I. Validation
[F-chk Parts 1-4]; [QM3]; VP P6-F1 (interpolation), VP-D4/W5 (coverage claim); EX-29.

### J. APEX integration
M20 (F-37 … F-43), M21 (F-53), M23 (F-66; **REMOVED by R-106**). Kept as specified; §14 D7-D8 record the reading rules.

### K. Sources
MATH F-37 … F-43, F-53, F-66, EX-29; ARCH R-87, §10.5; atlas 13 §3.18; atlas 12 R8-I; E1 §11.4-§11.7; E17 B4; VP-D4,
P6-F1; [F-chk Parts 1-4]; [QM3]. Hyndman & Fan (1996), Brown, Cai & DasGupta (2001), Kupiec (1995), Christoffersen
(1998) [PR, search-verified by KB14]; Wilson (1927) [PR, search-verified 2026-12-17].

---

## 12. T10 · Inference discipline: significance, practical value, multiple testing, overfitting and leakage

### A. Concept
A statistically significant difference can be too small to matter; many tried variants produce a "significant" one by
chance; a backtest can be overfit or leak the future. Each needs its own protection.

### B. Foundation
Holm and Benjamini-Hochberg corrections [Holm 1979; Benjamini & Hochberg 1995, PR, search-verified 2026-12-17]; reality check and
superior predictive ability [White 2000; Hansen 2005, PR, search-verified by KB16]; Diebold-Mariano with the
Harvey-Leybourne-Newbold correction [Diebold & Mariano 1995; Harvey, Leybourne & Newbold 1997, PR, verified as
recorded]; deflated Sharpe ratio and the probability of backtest overfitting [Bailey & López de Prado 2014; Bailey,
Borwein, López de Prado & Zhu 2017, PR, PDF re-read by E5]; block and stationary bootstrap [Künsch 1989; Politis &
Romano 1994, PR, search-verified 2026-12-17].

### C. Mechanism
Every protection answers one failure: HAC and block methods for dependence (§7); multiple-testing control for
selection among variants; DSR and PBO for selection among backtests; construction rules for look-ahead, which no
statistic detects.

### D. Mathematics
Materiality bounds (MATH §A8): 5 pp for calibration in the large (clause (c)), 2 pp / 0.02 R for verdicts (F-67); the
MDE of F-67 includes the margin (MDE ≈ 0.02 + h + 0.84·√V̂_Δ). One-chart power: with per-trade variance 1 R² the
difference CS is ±0.79 R at 30 records per ledger and ±0.26 R at 300; "no material edge" needs ≈ 78,000 records per
ledger [MATH F-67, EX-30]. Math.

### E. Data [E5 §7; atlas 11 §1]
Block bootstrap: 95 % intervals covered 0.90-0.92 and the mean test rejected 0.088-0.100 at nominal 0.05 on AR(1)
φ = 0.5 with n = 500; close to nominal at n = 2,000. Diebold-Mariano at h = 5: uniform kernel size 0.0525, Bartlett
0.102. PBO on pure noise: 0.36-0.81 across 20 seeds (sd 0.137). CSCV degradation slope mechanically negative (−0.9995
with one dominant strategy). A leaky oracle with Sharpe 35 survives DSR and PBO [atlas 11 §1 fact 7]. All L2.

### F. Implementation
Offline (VP §5): larger of bootstrap and HAC standard errors; DM with the uniform kernel for h > 1; PBO with its CSCV
distribution, degradation slope and P(OOS loss), alongside DSR with the number of independent trials; purge and embargo
≥ H; design-in-sample datasets declared as such (VP D1-D3, D7). On chart: only the CS-based words of F-67 ("BEATS",
"WORSE", "NO MATERIAL EDGE", "INCONCLUSIVE (MDE x R)"), never a p-value, t-statistic or R². R-106 removes F-67, so
no verdict word is on the chart either.

### G. Reliability
L2 for the failure rates of the tools (simulation with known truth). The one-chart power arithmetic (math) explains
why the honest on-chart outcome is "INCONCLUSIVE" and only the pooled offline P6-M1 can fire the kill rule.

### H. Failure
Borderline bootstrap p-values in [0.02, 0.10] read as decisive; Bartlett-kernel DM at h > 1; a single PBO number;
"significance" on design-in-sample data presented as a new edge (VP §1).

### I. Validation
E5 T3, T7d, T16b-T19c, T29 and its R10 reproduction; VP §5; atlas 11 §3.20-§3.29.

### J. APEX integration
M23 (verdict words through F-67 only; **REMOVED by R-106**), M26 (n, n_eff, MDE readouts), offline harness (VP). Not on chart: Holm/BH, DSR,
PBO, bootstrap, DM (MATH §A8).

### K. Sources
E5 §7, R10; atlas 11 §1, §3.20-§3.29; MATH §A8, F-67, EX-28, EX-30; VP §1, §5; sources as listed in B; López de Prado
(2018), *Advances in Financial Machine Learning* [EDU, search-verified 2026-12-17].

---

## 13. The checks of this document (QM1-QM4)

All four were run by this role. QM1 and QM2 read `apex/validation/data` (git-ignored) through the project loader
`apexdata`; QM3 is exact arithmetic; QM4 reads only QM1's printed output. Nothing is fitted; each script has a
self-test against MATH worked examples, exact values or QM1's own printed numbers.

| Check | What it measures | Command (from the repository root) | Runtime | Result file |
|---|---|---|---|---|
| **QM1** `agents/checks/qm1_fallback_prior.py` | F-28 p₀ as shipped (σ₁ = 0.625, strict touch, both sides pooled) on every-bar origins; d ∈ {0.5, 1, 1.5, 2, 3, 4, 5}, H ∈ {5, 20, 60, 120}: error, implied σ₁*, grouped slope, reflection ratio, block deff (4H blocks), F-29 on 5m at H = 60, forward TR/A, and the CME/BTC 1h pattern by UTC hour of origin (Q8); seed 20261211 | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.py > …/qm1_fallback_prior.out.txt` with any Python 3 that has numpy, pandas and scipy (the recorded runs used numpy 2.5.5, pandas 3.1.1, scipy 1.18.1 in a scratch virtual environment; the system `python3` here lacks scipy) | 4-24 s (machine load) | `qm1_fallback_prior.out.txt` |
| **QM2** `agents/checks/qm2_race_breakeven.py` | F-34 as shipped (`race_H` imported unchanged from `apex/APEX_TESTS/math/apex_math_reference.py`, SHA-256 prefix e6bd2ebcfedbe4d1) on fixed brackets (1,1), (2,2), (1,2), (2,1) ATR, H ∈ {5, 20, 60, 120}; long and short pooled; strict touch; ties as stop first (O7); gross R with a time exit at C[t+H]; batch-means SE over 4H blocks; control also at its own σ₁; seed 20261212 | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm2_race_breakeven.py > …/qm2_race_breakeven.out.txt` (numpy and pandas only; the system `python3` and QM1's interpreter give identical output) | 1.6-2.6 s | `qm2_race_breakeven.out.txt` |
| **QM3** `agents/checks/qm3_k4_interval_coverage.py` | exact binomial coverage of F-53 (Wald with a 5 pp floor), unfloored Wald and Wilson on m = n_b/deff ∈ {150, 300, 600, 1,500} effective outcomes | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm3_k4_interval_coverage.py > …/qm3_k4_interval_coverage.out.txt` | 0.3 s | `qm3_k4_interval_coverage.out.txt` |
| **QM4** `agents/checks/qm4_sd_scale_citl.py` | re-scores QM1's printed observed strict-touch rates with the touch formula at (a) σ₁ = 0.625 (must reproduce QM1's printed means within 0.1 pp: self-test, worst 0.072 pp) and (b) σ = the dataset's SD of one-bar close changes in ATR units (E17 T2 L1's scale); mean error over the seven distances per H | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm4_sd_scale_citl.py > …/qm4_sd_scale_citl.out.txt` | < 0.1 s | `qm4_sd_scale_citl.out.txt` |

**Provenance.** QM1 was written by an earlier attempt of this role and committed with the project's research sync
(commit 7308fa8); QM2, QM3 and the first draft of this document were committed by a later research sync (commit
abcbb79), and QM4 with the verification-pass edits by a third (commit 1aed35a), each before this role's own commit.
In the verification pass QM1-QM3 were re-run unchanged and each output matched the committed file line for line
(blank lines aside). In the final pass (2026-12-16) all four were re-run again and matched their committed outputs;
the only later change to any script is the run instruction in the QM1 and QM2 docstrings, made machine-independent
(comment only; QM1 re-run afterwards, byte-identical output). QM2 imports `race_H` from
`apex/APEX_TESTS/math/apex_math_reference.py`, whose SHA-256 prefix was still e6bd2ebcfedbe4d1 at the final run.

**Datasets** (QM1 and QM2): NQL 1m and NQL 5m (last 60,000 bars each), ES 5m panama and CL 5m clean
(2026-01-20 … 2026-04-15), NQL 1h (2022-12-26 … 2025-12-12), ES 1h panama (2025-03-21 … 2026-04-15), BTC 1h clean
(last 60,000 bars), and a Gaussian random walk of 20,000 bars with OHLC from 400 sub-steps.

**Limits.**
- Every-bar fixed distances and brackets, not the engine's selected pools or probe population; these checks measure
  the formulas, not the engine's outputs.
- Both sides pooled: one-sided rates (E5 S3) and a trending sample give different numbers per side.
- The NQL 5m and ES 5m data overlap the period E3 used to fit F-29, so the F-29 rows are in-sample.
- Batch-means SEs over 4H blocks are descriptive and a few percent narrow (§7 C).
- QM2 credits exits at the barrier; gap-through fills are not modelled.
- QM1 Q8 conditions on the hour at H = 20 only.
- QM4 isolates the scale only: it keeps QM1's strict touch and fixed distances, so it does not reproduce E17's
  selected pools or its non-strict touch rule (§16 U7).

---

## 14. Decisions for APEX

| # | Decision | Module | Evidence | Level |
|---|---|---|---|---|
| D1 | Keep ATR14 as the single unit and σ₁ = 0.625 as the fallback scale. Do not replace it with the SD of one-bar changes (16-43 % above 0.625; turns the shipped −0.3 to −5.5 pp error at H ≤ 20 into +2.1 to +10.3 pp) or the MAD-based scale (3-25 % below 0.625). | M02, M17 | §2 D-G; [QM1]; [QM4] | L2 |
| D2 | Keep F-28 as the NONE-cell prior, K3, never printed as a percentage, with OE50 correcting its level. On 1m, 5m and BTC 1h it is within 1.8 pp on average at every grid H; on CME 1h it under-predicts by 5-6 pp, which OE50 and the gate exist to handle. | M17, M21 | §3 E-G; [QM1]; [E4 R4] | L2 |
| D3 | **Phase 6 addition (recommended):** audit the NONE-cell probes on CME 1h by UTC hour of origin (the four session buckets of F-49) and report whether clause (e′) keeps the K4 label off while the hour bias persists. | M21, VP | §3 C, H; [QM1 Q8] | L2 → test |
| D4 | Document that Approaching (F-32) and ETA50 (F-35) on NONE cells inherit the scale of p₀: on CME 1h Approaching is about 13 % stricter in distance than intended (conservative) and ETA50 over-states the median time by a factor of about 1.3-1.5 (0.66-0.77 inverse). No formula change in v1. | M17, M26 | §3 G | L4 (derived) |
| D5 | Keep the race as a K3 Detailed/Debug triple. Its conditional split is reliable at H ≥ 20 (within 1.7 pp); its "neither" share is not at H ≤ 20 (model low by up to 6.2 pp). Never print N at H ≤ 20 as a calibrated number. | M17 | §4 E-G; [QM2]; [PM1] | L2 |
| D6 | Keep −CRR as the zero-edge benchmark and gross R in F-67. The O7 tie rule adds −tie·(1 + a/b)/2: −0.002 to −0.007 R at 2-ATR brackets, below the 0.02 R margin, and it cancels to first order in the marker-vs-placebo difference because the placebo copies the markers' median geometry and default-geometry records are excluded (MATH F-67). Record the magnitude next to F-57 in the knowledge base; no code change. | M22, M23 (**REMOVED by R-106**: decision moot) | §4 E-G; [QM2] | L2 + L4 |
| D7 | Read cone coverage against its finite-sample expectation 0.8c/(c + 1) (0.769-0.776 at c = 25-33), not 0.80. VP W5's 0.74 floor is compatible; offline pooled tests with large n must use the finite-c target or they will flag a correct cone. | M20, VP | §11 C-G; [F-chk Parts 1-2] | math + L2 |
| D8 | Keep F-53 as specified: in its domain (n_b/deff ≥ 150) it covers ≥ 0.933 and equals atlas 13's ±5 whenever n_b/deff ≥ 385. Wilson would not be materially better. | M21 | §11 E; [QM3] | math |
| D9 | Keep VP §5 item 4's n_eff = n/H for offline accounting of overlapping outcomes: it is conservative for every measured touch indicator (deff ≤ 0.82·H) and about right for H-bar sums. On chart, the measured block deff (MATH §A8) governs. | VP, M21 | §7 E-G | L2 + math |
| D10 | No directional number, no regression or learner on chart, zero drift everywhere. | M17, M20 (M23 REMOVED by R-106) | §0 items 1, 10; §8; §9 | L2 |
| D11 | OE50 only on chart; gated online Platt stays the Phase 6 challenger. | M21 | §5 E; [atlas 13 R8-G]; [E4 R4]; LEDGER C-06 (ARCH §10.3) | L2 |
| D12 | Every offline acceptance test uses the E5 §7 rules (HAC-or-bootstrap max, uniform-kernel DM, PBO with its distribution, independent-trial DSR) and the construction rules against leakage. | VP | §12 | L2 |

**Cross-module consequences.**
- M17 → M23: the qualified state requires Approaching (MATH F-60, clause D·Draw), so on CME 1h NONE cells the marker
  rate is lower than the scale-correct rate would give (D4). This is in the safe direction. **Moot after R-106** (no M23).
- M17 → M21: p₀ is the prior that OE50 corrects and the probe population's expectation E_b; its hour-dependent bias on
  CME 1h shows up in the session block statistics (F-49), which is what clause (e′) reads (D3).
- M20 ↔ M21: the cone's coverage readout and the K4 interval both rest on n_eff; neither can certify small deviations
  on one chart (§11 G); both are honest about it through "calibrating" states and the ±5 floor.

---

## 15. Disagreements

| # | Topic | Source A says | ARCH/MATH says | Governs | Note |
|---|---|---|---|---|---|
| D1 | Bias of the analytic touch formula | E17 T2 L1: the Brownian touch formula over-predicts by +4 to +6 pp at H ≤ 20 and is never calibrated on 1h. KB15 §3 G repeats this under p₀'s reliability and lists its cause as open (KB15 §13 D8, §15 Q3: (i) √H scaling, (ii) volatility mean reversion, (iii) the touch rule, (iv) hi/lo vs close resolution) | MATH F-28 "Known biases" quotes E17 (with its σ̂₁ and non-strict touch) | MATH F-28 for the formula | Different estimands. E17's σ̂₁ is the training SD of one-bar changes (E17 T2 definition), 0.73-0.89 ATR on these data, 16-43 % above 0.625; its targets are selected pools. F-28 *as shipped* is −0.3 to −1.8 pp on average on 1m/5m/BTC and **under**-predicts CME 1h by 5-6 pp at H ≥ 20 [QM1]. Re-scoring the same observed rates with E17's SD scale gives +2.1 to +10.3 pp at H ≤ 20 [QM4], so the scale choice alone reproduces E17's sign and size. For KB15's candidates: the scale (a fifth candidate) is the main cause (L2 on QM1's grid); (i) √H scaling holds with 0.625 at H ≥ 20 except on CME 1h, where σ₁* rises with H (§16 U1); (iv) touches here are hi/lo-resolved and the error is small, consistent with KB15's argument; (iii) is untested (§16 U7); (ii) is not needed to explain the mean error. MATH's sentence is accurate about E17 and should not be read as a bias of F-28. Recommend the MATH and KB15 owners add the QM1/QM4 figures beside it |
| D2 | Why the race over-predicts decisions at short H | MATH F-34/EX-06: discrete observation is "one candidate explanation (untested)" for F2's +4-6 pp. KB15 §13 D7-D8: the race's K3 values "carry the +4-6 pp short-H bias"; discreteness is at most a small part | — | MATH (formula); QM2 (explanation) | Tested: discrete monitoring moves the race by ≤ about 1 pp (control at its own scale; 64-sub-step simulation 0.4 pp [P-chk Part 3]), agreeing with KB15. The shipped F-34 (σ₁ = 0.625) still leaves N low by up to 6.2 pp at H = 5-20 on real data, i.e. it over-predicts decisions, with each side over-predicted by at most 3.6 pp (four-bracket means) and the split within 1.7 pp of b/(a + b) at H ≥ 20 [QM2]. So KB15's statement holds in sign for the shipped race, with the bias in N rather than in the split. The main causes are the fat-tailed shape of short-horizon moves and, in E17, the larger σ̂₁ (D1). No formula change |
| D3 | Overlap accounting | VP §5 item 4: n_eff = n/H; MATH §A3 and LEDGER row 174: "deff 4-28" | MATH §A8: measured block deff with a floor of 1 | ARCH/MATH on chart; VP offline | Not a contradiction but three scopes: "4-28" is one-sided NQ/ES 1h at H = 20/60 [E5 S3] (a 2H-block bootstrap, so 10-16 % low [KB14 §5 G]); two-sided pooled residuals are 1.0-20.4 on the seven real sets [QM1]; n/H is the conservative bound (§7 E). State the scope when quoting "4-28" |
| D4 | Volatility unit | KB17 §0: a fast/slow Garman-Klass+gap unit × intraday clock as the INCLUDE-CORE unit | ATR14, no clock in the reach level (ARCH A-8) | ARCH | Agent 06 D1/D2 holds the argument. This document adds one consequence: the clock is the L4 cause of p₀'s CME 1h bias (§3 C), which a clock-adjusted unit would reduce; v1 handles it with OE50 and clause (e′) instead |
| D5 | Conditional quantiles | KB16 §0: quantile regression as INCLUDE-CORE for the cone | U3 tercile-conditional empirical quantiles (MATH §A5) | MATH | Same conditioning, non-parametric, tested by E1, nothing fitted on chart |
| D6 | Interval next to a K4 number | Atlas 13 §3.18: print the gate's certified "±5"; no per-level interval (it needs 150-400 outcomes per bucket for ±10 pp) | F-53: max(0.05, 1.96·√(deff·p(1 − p)/n_b)) with clause (g) n_b/deff ≥ 150 (ARCH §10.5) | ARCH | Reconciled by [QM3]: F-53 equals ±5 whenever n_b/deff ≥ 385 and covers ≥ 0.933 above 150. The atlas's caveat stands: ±5 is an in-the-large tolerance, asymptotic, on this chart's past |
| D7 | Robust standardisation | Atlas 11 §1 module map (M1 NORM): robust z with the MAD | MATH §A2: documented, not used in v1 | MATH | Stated openly by MATH already; recorded here for completeness |
| D8 | Learner after the prior | Atlas 11 rank 7 and atlas 13 R8-G: gated online Platt (gains 5.59 % on the broken GC 1h base, where OE50 costs 1.00 %) | LEDGER C-06 (ARCH §10.3): OE50 only; gated Platt is the Phase 6 challenger | ARCH | The OE50-vs-broken-base conflict with E4 (which found OE50 repairs a wrong prior on BTC) is open in atlas 13 §8 P4; KB15 §13 D1 and §15 Q2 record the same split |
| D9 | Effective Brownian scale | Atlas 11 §1 fact 2: κ = 1.39-1.54 (σ₁ = 0.65-0.72) on CME futures and EURUSD | σ₁ = 0.625 (κ = 1.60) (F-28, E4 R4) | MATH | QM1's σ₁* at d = 2 is 0.61-0.66 on 1m/5m/BTC (κ 1.52-1.64) and 0.71-0.83 on CME 1h (κ 1.20-1.41); the atlas's range spans both groups. OE50 corrects the level per bucket |
| D10 | Size of the O7 bias | MATH §A3: the same-bar rule "only adds a small negative bias" (unquantified) | — | MATH | Quantified by [QM2]: −tie·(1 + a/b)/2, −0.002 to −0.007 R at 2-ATR brackets, up to −0.032 R at 1-ATR brackets on NQ 1h. Agreement, now with numbers (§14 D6) |
| D11 | Nominal cone coverage | Display text "80 % of closes H bars ahead fell inside this range"; FQS compares ĉ with 0.80 | — | ARCH | A correct Hazen band from c effective windows covers 0.8c/(c + 1) [F-chk]: 0.77-0.78 at c = 25-33. VP W5's 0.74 floor is compatible; the asymptotic wording is honest to within 2-3 pp (§14 D7) |
| D12 | Log-loss sign convention | Atlas 13 R8-G prints "worse than raw" as negative | E4 R4 and MATH F-50 print an improvement as negative | — | A reading hazard, not a substantive conflict: "OE50 −1.00 % on GC 1h" (atlas: worse) and "−0.93 to −1.39 % on BTC" (MATH: better) have opposite meanings. This document states changes in words |

---

## 16. What remains unknown

| # | Question | Why it matters | How to settle it |
|---|---|---|---|
| U1 | Why does the CME 1h implied scale keep rising from H = 20 to H = 120 (σ₁* 0.71 → 0.77 NQL, 0.71 → 0.83 ES)? The hour-of-origin effect (Q8) is measured at H = 20 only; forward TR/A on CME 1h is nearly flat with H (1.05-1.09). Session-break gaps that ATR14 dilutes are one candidate (L5, untested). | p₀, Approaching and ETA50 on CME 1h at H ≥ 60 | QM1 Q8 extended to H = 60/120 and split by whether the window contains a session break or a weekend |
| U2 | Does the CME 1h bias appear in the engine's own probe population (selected candidates, F-45 stride, both cells) as it does in every-bar fixed distances? | Whether D3 finds what QM1 predicts | SUT-R or engine probe ledgers on NQ/ES 1h, by session bucket |
| U3 | Do OE50's seven per-bucket shifts restore a slope in [0.8, 1.25] at Custom H = 5, where raw p₀ has 0.58-0.80? | K4 availability at H = 5 | Gate simulation on 5m/1h probes at H = 5 |
| U4 | How much of the short-H "neither" excess is tail shape vs intrabar path structure (e.g. bars whose high and low are set at the open)? | F-34's N at H ≤ 20 | A bootstrap of real one-bar moves in ATR units (iid resampling) as a second control in QM2 |
| U5 | Does the O7 tie bias cancel in F-67 on real engine ledgers, where marker and placebo geometries differ record by record? | Verdict bias near the 0.02 R margin on 1h | Compute −tie·(1 + a/b)/2 per record on S15/P6-M1 ledgers. **Moot after R-106** (S15 and P6-M1 removed) |
| U6 | The engine's true deff for its probe population on real data (KB14's 3.8 is synthetic). | Gate availability and CS width | Block-bootstrap deff of the real probe residuals, compared with the engine's V |
| U7 | How much does the touch rule add to the scale effect? QM4 isolates the scale with QM1's strict touch on fixed distances; E17 used a non-strict touch on selected pools (KB15 §15 Q3 (iii)). | Whether any of E17's +4-6 pp remains once the scale is right | QM1 re-run with a non-strict touch (high ≥ level) and with E17's pool selection, both at σ₁ = 0.625 |

---

## 17. Sources

The writer ran no web search. Every external source below is cited by an internal document, and its verification
status is as recorded there, except where marked "search-verified 2026-12-16": those were re-checked with generic
bibliographic queries in the Phase 3b verification (also Howard et al. 2021, Brown et al. 2001, Hyndman & Fan 1996,
Christoffersen 1998, Diebold & Mariano 1995, Harvey et al. 1997, Lobato et al. 2001 and Broadie et al. 1997, whose
records below match).

**Peer-reviewed [PR]:**
- Howard, S. R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2021). Time-uniform, nonparametric, nonasymptotic confidence
  sequences. *Annals of Statistics* 49(2). [study-verified, per KB14 §16; MATH §A8]
- Johari, R., Koomen, P., Pekelis, L. & Walsh, D. (2017). Peeking at A/B tests: why it matters, and what to do about
  it. *KDD '17*, 1517-1525. [search-verified 2026-12-16; the earlier print dropped Koomen. Atlas 13 cites the same
  group's arXiv 1512.04922 by Johari, Pekelis & Walsh]
- Cameron, A. C., Gelbach, J. B. & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered
  errors. *Review of Economics and Statistics* 90(3), 414-427. [search-verified 2026-12-16; the earlier print gave a
  topic, "Cluster-robust inference", as its title]
- Brown, L. D., Cai, T. T. & DasGupta, A. (2001). Interval estimation for a binomial proportion. *Statistical
  Science* 16(2), 101-133. [search-verified by KB14]
- Hyndman, R. J. & Fan, Y. (1996). Sample quantiles in statistical packages. *The American Statistician* 50(4),
  361-365. [search-verified by KB14]
- Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. *The Journal of Derivatives*
  3(2) (Winter 1995), 73-84; doi:10.3905/jod.1995.407942. [publisher-verified 2026-12-17, per KB14 §16]
- Christoffersen, P. F. (1998). Evaluating interval forecasts. *International Economic Review* 39, 841-862.
  [search-verified by KB14]
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*
  13(3), 253-263; doi:10.1080/07350015.1995.10524599. [study-verified per KB14; publisher-verified 2026-12-17 (Taylor &
  Francis page gives pp. 253-263)]
- Harvey, D., Leybourne, S. & Newbold, P. (1997). Testing the equality of prediction mean squared errors.
  *International Journal of Forecasting* 13, 281-291. [search-verified by KB16]
- Clark, T. E. & West, K. D. (2007). Approximately normal tests for equal predictive accuracy in nested models.
  *Journal of Econometrics* 138(1), 291-311. [search-verified by KB16]
- Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation
  consistent covariance matrix. *Econometrica* 55(3), 703-708. [search-verified by KB16 and again 2026-12-17; listed as unverified by
  atlas 11 §9]
- White, H. (1980). A heteroskedasticity-consistent covariance matrix estimator and a direct test for
  heteroskedasticity. *Econometrica* 48(4), 817-838. [search-verified by KB16]
- Breusch, T. S. & Pagan, A. R. (1979). *Econometrica* 47(5), 1287-1294. [search-verified by KB16]
- Durbin, J. & Watson, G. S. (1950). *Biometrika* 37, 409-428. [search-verified by KB16 through secondary reference
  lists only]
- Granger, C. W. J. & Newbold, P. (1974). Spurious regressions in econometrics. *Journal of Econometrics* 2(2),
  111-120. [search-verified by KB16/KB17]
- Phillips, P. C. B. (1986). Understanding spurious regressions in econometrics. *Journal of Econometrics* 33(3),
  311-340. [search-verified by KB16's red team: record and abstract]
- Engle, R. F. & Granger, C. W. J. (1987). Co-integration and error correction. *Econometrica* 55(2), 251-276.
  [search-verified by KB16]
- Koenker, R. & Bassett, G. (1978). Regression quantiles. *Econometrica* 46(1), 33-50. [search-verified by KB16]
- Mincer, J. & Zarnowitz, V. (1969). The evaluation of economic forecasts. In *Economic Forecasts and Expectations*,
  NBER, 3-46. [search-verified by KB16]
- Welch, I. & Goyal, A. (2008). A comprehensive look at the empirical performance of equity premium prediction.
  *Review of Financial Studies* 21(4), 1455-1508. [search-verified by KB16]
- Campbell, J. Y. & Thompson, S. B. (2008). Predicting excess stock returns out of sample. *Review of Financial
  Studies* 21(4), 1509-1531. [search-verified by KB16/KB17]
- White, H. (2000). A reality check for data snooping. *Econometrica* 68(5), 1097-1126. [search-verified by KB16's
  red team: record and abstract]
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business & Economic Statistics* 23(4),
  365-380. [search-verified by KB16's red team: record and abstract]
- Bailey, D. H. & López de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
  [PDF re-read by E5]
- Bailey, D. H., Borwein, J., López de Prado, M. & Zhu, Q. J. (2017). The probability of backtest overfitting. [PDF
  re-read by E5]
- Dickey, D. A. & Fuller, W. A. (1979). *JASA* 74(366a), 427-431. [search-verified by KB17]
- Kwiatkowski, D., Phillips, P. C. B., Schmidt, P. & Shin, Y. (1992). *Journal of Econometrics* 54(1-3), 159-178.
  [search-verified by KB17]
- Ljung, G. M. & Box, G. E. P. (1978). *Biometrika* 65(2), 297-303. [search-verified by KB17]
- Lobato, I., Nankervis, J. C. & Savin, N. E. (2001). Testing for autocorrelation using a modified Box-Pierce Q test.
  *International Economic Review* 42(1), 187-205. [search-verified by KB17]
- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics* 31(3),
  307-327. [atlas-verified]
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *Journal of Empirical Finance* 4(2-3), 115-158. [study-verified; search-verified by KB17's red team]
- Cont, R. (2001). Empirical properties of asset returns: stylized facts and statistical issues. *Quantitative
  Finance* 1(2), 223-236. [search-verified by KB17 and again 2026-12-17]
- Shannon, C. E. (1948). A mathematical theory of communication. *Bell System Technical Journal* 27. [not opened, per
  KB18]
- Kullback, S. & Leibler, R. A. (1951). On information and sufficiency. *Annals of Mathematical Statistics* 22.
  [not opened, per KB18]
- Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *JASA* 102.
  [not opened, per KB18; cited by the atlas]
- Kraskov, A., Stögbauer, H. & Grassberger, P. (2004). Estimating mutual information. *Physical Review E* 69, 066138.
  [passage read by KB18]
- Kelly, J. L. (1956). A new interpretation of information rate. *Bell System Technical Journal* 35. [bibliographic
  record, per KB18]
- Bröcker, J. & Smith, L. A. (2007), reliability diagrams and consistency bars. [as recorded by atlas 13, via the
  study]
- Broadie, M., Glasserman, P. & Kou, S. (1997). A continuity correction for discrete barrier options. *Mathematical
  Finance* 7(4), 325-349. [search-verified by KB15 and again 2026-12-16; not opened]
- Classics cited from knowledge by atlas 11 §9: Wilson (1927); Holm (1979); Benjamini & Hochberg (1995); Künsch (1989);
  Politis & Romano (1994); Hampel (1974); Rousseeuw & Croux (1993); Hill (1975). [search-verified 2026-12-17 by the
  Phase 3b completeness pass: venue, volume and pages; primary texts not opened; KB14 §16 lists the records]

**Preprints [PRE]:**
- Ge, M. & Liu, Y. (2026). Time-Uniform Dependent Central Limit Theory. arXiv 2610.29288 (v3, 4 December 2026).
  [study-verified, abstract only; authors and title source-opened 2026-12-17, per KB14 §16]

**Official documentation [DOC]:**
- Pine Script v6 reference: `ta.percentrank`, `ta.atr`, `ta.rma`, `array.percentile_linear_interpolation`.
  [atlas-verified via the local mirror]
- statsmodels 0.15.0, scipy 1.18.1, scikit-learn 1.9.1 (used by KB16/KB18 for the K1 and KB18 tests).

**Educational [EDU]:**
- Reflection principle, two-barrier first-exit series, optional stopping, Beta-Binomial conjugacy: standard results
  (no single text cited; each is reproduced numerically by MATH's reference script or [P-chk]).
- Kish, L. (1965). *Survey Sampling* (design effect). New York: John Wiley & Sons. [search-verified 2026-12-17;
  publisher confirmed in library catalogue records by the CR-6 pass, per KB14 §16]
- López de Prado, M. (2018). *Advances in Financial Machine Learning*. Hoboken, NJ: Wiley. [search-verified 2026-12-17]
- Cover, T. M. & Thomas, J. A. *Elements of Information Theory*. [not opened, per KB18]

**Project sources (internal):**
- Governing: `apex/APEX_ARCHITECTURE.md` (§7.1, §8, §8.5, §10, §10.3, §10.5, §12; §20 rows C-04, A-8, A-9; §20.2
  R-19, R-37, R-45, R-63, R-87; RT_math M-6); `apex/APEX_MATHEMATICS.md` (Part A §A1-§A8; F-28 … F-67, notably F-60
  for the qualified state; B10.1; B12.3; EX-01, EX-06, EX-18, EX-19, EX-29, EX-30; Part E AI-11, AI-17);
  `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (rows 6-7, 171, 174; decision C-06); `33_VALIDATION/VALIDATION_PLAN.md`
  (§1, §5, VP-D4, P6-F1, P6-M1, P6-P1).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md` (§1, §3.1-§3.29, §9);
  `13_probability_calibration.md` (§0.2 R8-G, §3.17-§3.18, §8 P4).
- Knowledge base: KB14 `STATISTICS.md` (§5, §5 G) and `checks/dependence_and_intervals.*`; KB15 `PROBABILITY.md`
  (§3 G-I, §4 G, §7-§9, §13 D1, D7-D8, §15 Q2-Q3) and `checks/probability_identities.*`; KB16 `ECONOMETRICS.md`; KB17
  `TIME_SERIES.md`; KB18 `INFORMATION_THEORY.md`; KB20 `FORECASTING.md` (§5, §6 D, §13 D6-D7) and
  `checks/cone_coverage_mechanics.*`; agents 04 (`checks/pm1_range_choice_race.*`) and 06.
- Experiments: E1 §8, §10, §11; E3 B.6-B.7; E4 §5.4, §6, R4; E5 S3, §7, R10; E15; E16; E17 T2 (model L1 and its σ̂₁
  definition), T3-T6, B4.
- This document's checks (all under `00_PROJECT_CONSTITUTION/agents/checks/`): `qm1_fallback_prior.py`,
  `qm2_race_breakeven.py`, `qm3_k4_interval_coverage.py` and `qm4_sd_scale_citl.py`, all four re-run in the final
  pass with output identical to the committed files (§13 Provenance); each writes the `.out.txt` of the same name.
