# 14 · Statistics: units, robust description, dependence, intervals, testing, forecast comparison and overfitting control

APEX ∞ knowledge base, folder 14. Role: knowledge-base writer, statistics. Scope: the statistical machinery under every
number APEX measures, shows or uses to accept a feature: returns and units, descriptive statistics and fat tails,
robust scale and percentile ranks, dependence between overlapping outcomes, interval estimation, hypothesis and
sequential testing, forecast comparison, overfitting control, leakage and data hygiene, and the offline statistics
library. Key: `KB14_statistics`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part V §8.1 (returns), §8.2 (descriptive statistics), §8.3
(standardisation: z, robust z with MAD, percentile, "no future data in normalisation"), §8.6-§8.7 where they touch
inference (residual dependence, stationarity), §10 (statistical significance is not practical value), §28.2-§28.5
(baselines, trading and forecast metrics, overfitting controls), §1.3 (evidence levels) and Part XXIII §31 (the A-K
template). Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§13 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH §An, F-n, EX-n]**,
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]** and `33_VALIDATION/VALIDATION_PLAN.md` **[VP id]**.

**Status after ARCH §20.2 R-106 (user decision 2026-12-16).** This document was written before R-106, which removes
BUY/SELL completely: M19 Setup, M22 Risk Assessment and M23 Signal Engine are not built (markers, the scenario, the
O7 marker/mirror/placebo ledgers, their R rates and the marker-vs-placebo verdict F-65 to F-67, the shock-window
marker block, stop, costs, CRR, CMR, break-even and survival F-58). M20's path and cone are OFF by default and always
grey, and the cone coverage self-check is the only R number left. Lines below that name those modules or objects as
consumers are kept for the record and marked **REMOVED by R-106**; ARCH governs.

**Companion documents (cross-referenced, not repeated):**
- `15_PROBABILITY/PROBABILITY.md` **[KB15]**: proper scores, calibration metrics, the K3 → K4 gate. This document owns
  the interval and dependence arithmetic the gate uses; KB15 owns what the gate decides.
- `20_FORECASTING/FORECASTING.md` **[KB20]**: the cone, its coverage self-check and forecast metrics.
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: regression, heteroskedasticity, HAC inference for overlapping targets
  (§4), forecast-evaluation econometrics (§11: Diebold-Mariano, Clark-West, Mincer-Zarnowitz).
- `17_TIME_SERIES/TIME_SERIES.md` **[KB17]**: stationarity and unit roots (§2), autocorrelation and portmanteau tests (§3).
- `18_INFORMATION_THEORY/INFORMATION_THEORY.md` **[KB18]**: log loss as cross-entropy (§4).
- `19_MACHINE_LEARNING/MACHINE_LEARNING.md` **[KB19]**: leakage traps with measured magnitudes (§6).
- `21_RISK_MANAGEMENT/RISK_MATHEMATICS.md` **[KB21]**: Sharpe, Sortino, drawdown statistics (§7, §9).
- `32_BACKTESTING/BACKTESTING.md` **[KB32]**: chronological design, purging and embargo (§2), baselines (§3), DSR, PBO
  and power (§6). This document gives the statistical reasons; KB32 gives the backtest protocol.
- `12_VOLATILITY/VOLATILITY.md` **[KB12]**: the ATR unit (§3) and the percentile volatility state (§6).

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §8.1 returns, log returns, units | §2 |
| §8.2 mean, median, variance, skew, kurtosis, outliers | §3 |
| §8.3 z, robust z, MAD, percentile rank, rolling quantiles, no future data | §4 |
| §8.6-§8.7 residual dependence, overlapping outcomes | §5 |
| §10 confidence intervals; §28.4 forecast metrics (interval part) | §6 |
| §10 significance vs practical value; §28.5 multiple testing, data snooping | §7 |
| §28.4 forecast comparison | §8 |
| §28.5 overfitting controls (walk-forward, DSR, PBO) | §9 |
| §28.1/§28.5 leakage, survivorship, data errors | §10 |
| §28 the measuring instrument itself | §11 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 11 §n]**, **[atlas 12 §n]**, **[atlas 13 §n]** | `apex/MARKET_KNOWLEDGE_BASE/11_statistical_mathematics.md`, `12_forecasting.md`, `13_probability_calibration.md` (frozen; cited by section, never edited). Atlas checks keep their own tags (**[R5]**, **[R8-I]**, **[R8-G]**, …). |
| **[E1 …]** … **[E17 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md`. Lenses used: `calib_ml`, `quant_pot`, `skeptic`. |
| **[S1-chk]** | This document's own check, `checks/dependence_and_intervals.py` → `checks/dependence_and_intervals.out.txt`. |
| **[KB20-chk]**, **[KB15-chk]** | The companion checks in `20_FORECASTING/checks/` and `15_PROBABILITY/checks/`. |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint or working paper. |
| **[search-verified]**, **[atlas-verified]**, **[study-verified]**, **[unverified]** | Verification status. "search-verified" = title, venue, volume and pages confirmed by a generic web search in this session (no product or project terms in the query). The others are as recorded by the citing document and not re-opened here. "publisher-verified 2026-12-17" and "source-opened 2026-12-17" (CR-6 citation pass): the publisher's own page, or the arXiv record, was opened and the record read from it. |

**What this document does not repeat.** Atlas 11 (2,298 lines) holds the formulas, Pine sketches and R5 tables for 29
statistical tools (§3.1-§3.29), the ranked recommendations (§7) and the pre-registered S1-S16 designs (§8). MATH Part A
(§A1, §A2, §A8) states the engine's choices. E5 documents the offline library test by test. This document adds:
(i) one A-K treatment per spec topic with the engine rule that governs; (ii) what E1, E4, E5, E15, E17 and RT_math
established after the atlas; (iii) one check of my own on the design effect of overlapping outcomes and on interval
coverage, which also measures how much the engine's block variance under-states the true variance (§5 G, §6 G);
(iv) the definition differences and which governs (§13); (v) what is still unknown (§15).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Which unit carries APEX's statistics? | Price differences divided by an origin-fixed ATR14. Not percentages, not log returns, not σ50. Horizons ≤ 120 bars keep the log/simple difference second order. | [MATH §A1]; [LEDGER rows 6-7, C-22] |
| 2 | Are means and SDs of bar returns usable? | Not as displayed statistics. SD/(1.4826·MAD) is 1.51-2.22 (1.51-2.15 on clean CME once the defective raw GC 1-minute file is removed), the Hill tail index 2.4-4.6, BTC 1h excess kurtosis 7.5-115 by year; a "6σ" BTC hour occurs 0.29% of hours against 2e-9 under a normal law. | [atlas 11 §1, §3.5] |
| 3 | How much do overlapping outcomes inflate variance? | By roughly H for an H-bar sum and 1 + 2H(1 − 2/π) for its sign. For a touch indicator at p ≈ 0.5 the synthetic design effect is 12.2 at H = 20 and 33.8 at H = 60; on real NQ/ES 1h first-passage rates it is 4-28. | [S1-chk Part 2]; [E5 S3] |
| 4 | Does the engine's block variance see the full design effect? | Not quite. With blocks of 2H it under-states the true deff by 10-16%, with 4H by 4-9% (synthetic). The engine's blocks are ≥ 4H at every grid horizon, so its confidence sequences are a few percent too narrow, as RT_math found (5-9%). | [S1-chk Part 2]; [MATH B12.3] |
| 5 | Which interval for a rate? | Wilson on the effective count (k/deff, n/deff). The Wald interval's exact coverage falls to 0.456 at n = 20, p = 0.97, and to 0.18 at n = 20, p = 0.01; Wilson stays ≥ 0.895 on the whole grid for n ≥ 20. | [S1-chk Part 1]; [atlas 11 §3.19]; [MATH F-66] |
| 6 | Is the block bootstrap safe? | Only with enough data. At n = 500 and AR(1) φ = 0.5 its 95% intervals cover 0.90-0.92 and its 5% test rejects 8.75-10% of the time. | [E5 T3, T29] |
| 7 | Can a fixed-α test be repeated as data arrive? | No. Re-testing gave a false "edge" on 13.5% of 288 no-skill paths, and peeking gave 10-20% false edges; the normal-mixture confidence sequence keeps it at ≤ 1.4%. | [LEDGER row 171]; [study: calib_ml] |
| 8 | Which forecast-comparison test? | Diebold-Mariano on a loss differential with a HAC variance; for h > 1 use the uniform kernel (size 0.0525 at h = 5) and not the Bartlett default (0.102). | [E5 T7d]; [KB16 §11] |
| 9 | Do DSR and PBO catch overfitting? | They catch selection, not leakage: a leaky oracle with Sharpe 35 survives both. One PBO number is noisy (0.36-0.81 on pure noise over 20 seeds). | [atlas 11 §1 fact 7]; [E5 T19b] |
| 10 | What is still missing from the offline toolset? | Pinball loss, CRPS, the Kupiec and Christoffersen coverage tests, White's Reality Check / SPA. The cone and the gate are validated without them today. | [E5 §"not covered"] |

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M02 Instrument Normalisation:** the ATR unit of every distance and residual (§2; KB12 §3).
- **M09 Volatility Engine:** percentile ranks `ta.percentrank(·, 500)` for the volatility state and the cone tercile
  (§4; F-16, F-19).
- **M20 Forecast Engine:** Hazen quantiles of residual rings (F-38), the median of abs(z) (F-41), the Wilson interval of
  the coverage self-check on n_eff = count·S/H (F-42; KB20).
- **M21 Calibration Engine:** block sufficient statistics, the centred block variance V and deff (§5; F-49), the
  normal-mixture confidence sequence u(v) (§7; MATH §A8), the IRLS calibration slope (F-52), the ECE noise floor
  (F-54; KB15).
- **M23 Signal Engine:** R rates with the deff-adjusted Wilson interval (F-66) and the marker-vs-placebo confidence
  sequence (F-67). **REMOVED by R-106.**
- **M26 Debug:** readouts of n, n_eff, deff and the ECE beside its floor.
- **Offline only:** the validation harness and `apexstats` (E5; VP), which decide what enters the engine (§9, §11).
- **Not fed:** M18 direction. No statistic in this folder is ever presented as a directional forecast (C-14; KB20 §2).

**Notation**

| Symbol | Meaning |
|---|---|
| C_t, A_t | close and ATR14 at bar t |
| z_{s,k} | (C_{s+k} − C_s)/A_s, the k-bar move in origin ATR units |
| H | horizon in bars |
| n, k | number of resolved outcomes, number of hits |
| deff, n_eff | design effect, effective sample size n/deff |
| V | centred block variance G/(G − 1)·Σ_g (E_g − N_g·ē)² of a sum of residuals |
| u(v) | normal-mixture boundary √((v + ρ)·ln((v + ρ)/(ρα²))), ρ = 10, α = 0.05 |
| W_blk | block width in bars (F-48) |

---

## 2. Returns, price differences and the unit (spec §8.1)

### A. Concept
A return or a move must be measured in a unit that is comparable across instruments, price levels and horizons, and
additive where the engine adds moves. [L2]

### B. Foundation
Simple and log returns, their aggregation rules and the r − r²/2 relation are textbook [EDU]; MATH §A1 states them
with the sizes that matter here (2·10⁻⁴ difference at a 2% move).

### C. Mechanism
For horizons ≤ 120 bars the log/simple difference is second order, while the scale of the move varies by an order of
magnitude across instruments and volatility states. Dividing a price difference by a volatility scale fixed at the
origin makes z additive in price over k and comparable across symbols. [L4]

### D. Mathematics
z_{s,k} = (C_{s+k} − C_s)/A_s; d = abs(P − C_t)/A_t (F-04). The width of the H-bar move grows like H^α with α between
0.39 and 0.77 across 17 datasets, so no √H rescaling is assumed anywhere (E17 B4; MATH §A1).

### E. Data
E3/E4/E15/E17 coefficients are all in chart-TF ATR14 units [LEDGER row 7]; the √H failure is measured on 17 datasets
in E17 B4 and on the E1 pools in E1 §8.1 (U1).

### F. Implementation
Pine `ta.atr(14)` (Wilder RMA) and `close[k]`, `atr14[k]` for origin-fixed scaling (F-02, F-37). Ticks only for
costs (F-56).

### G. Reliability — results
- σ50 (v2's 50-bar close-change σ) is below the median of 8-10 volatility forecasts (C-22; KB17 Q7); ATR14 wins the
  QLIKE comparisons of atlas 09 R6-T1 (KB12 §2 G). [L2]
- A 5-bar surface used unrescaled at 60 bars under-predicts touch by 42-45 pp; √H-rescaled 5-bar bands cover only
  0.71-0.78 (E17 B2). [L2]

### H. Failure
Percent thresholds make one rule mean different things on ES and BTC; any horizon rescaling by √H mis-states the
width wherever α ≠ 0.5 (E17 B4).

### I. Validation
Done offline (E3, E4, E17). Pine parity of TR/ATR is a build gate (S3).

### J. APEX integration
M02, INCLUDE-CORE. Percentage units, σ50 and √H scaling: EXCLUDE [MATH §A1].

### K. Sources
[MATH §A1]; [LEDGER rows 6-7, C-22]; [E17 B2, B4]; [E1 §8.1]; [KB12 §2-§3].

---

## 3. Descriptive statistics, fat tails and outliers (spec §8.2)

### A. Concept
Location, scale, skew and tail weight of bar returns and of the derived features the engine uses. [L2]

### B. Foundation
Stylised facts of returns (Cont 2001) [PR, search-verified 2026-12-17]; L-moments (Hosking 1990) and the Hill
tail index (Hill 1975) [PR, search-verified 2026-12-17]. The descriptive numbers below are the atlas's own R5 measurements.

### C. Mechanism
Heavy tails and volatility clustering make sample moments dominated by a few bars: the fourth moment may not exist
when the tail index is below 4, so a rolling kurtosis is a record of the largest recent bar. [L4]

### D. Mathematics
Robust alternatives: MAD with σ̂ = 1.4826·MAD (1/Φ⁻¹(0.75)); L-kurtosis τ₄; trimmed moments; Hill α̂ on the k
largest absolute returns.

### E. Data
CME 1-60 min and BTC returns as in atlas 11 §3.5 (R5). MATH §A2 records a caveat: the CME figures were computed on the
unrepaired vendor files and R10 recomputed only GC, so off-contract prints and unadjusted roll steps may still inflate
the YM and RTY tails.

### F. Implementation
Pine has `ta.stdev`, `ta.median`, `array.percentile_*`; `ta.dev` is the mean absolute deviation from the SMA, not
the MAD (atlas 11 §3.2). No moment beyond the second is computed on the chart.

### G. Reliability — results
| Statistic | Range | Source |
|---|---|---|
| SD/(1.4826·MAD) (normal = 1) | 1.51-2.22; clean CME 1.51-2.15 (2.22 is the defective raw GC 1-minute file, R10) | [atlas 11 §3.5] |
| Hill tail index α̂ | 2.4-4.6 (13 tabulated series: 2.39-4.28; the raw GC 1-minute 1.87 is a data artefact, 2.81 once repaired) | [atlas 11 §3.5, reading 2] |
| BTC 1h excess kurtosis by calendar year | 7.5-115 | [MATH §A2] |
| Raw 5m excess kurtosis before / after time-of-day deseasonalisation | 154-343 → 3.1-6.0 | [MATH §A2]; [atlas 11 §3.3] |
| ES 5m excess kurtosis raw → trimmed | 343 → 4.9 | [atlas 11 §3.5] |
| A "6σ" BTC hour: observed vs normal | 0.29% of hours vs 2e-9 | [atlas 11 §3.5] |

Gaussian bands consequently miscover: ±1.2816σ√H covers 0.82-0.88 on CME (over-cover) and BTC under-covers
[atlas 11 §1 fact 5]; Gaussian U4 over-covers CME by up to 8 pp [E1 §8.1]. [L2]

### H. Failure
Means and SDs computed over windows that include a roll gap, a halt or a release bar; kurtosis read as a regime
signal (it is unstable year to year); deseasonalisation forgotten on intraday data, which makes every session open an
"outlier" (KB12 §8).

### I. Validation
Descriptive only; no pass rule. The YM/RTY tail figures on repaired data are an open item (§15 Q3).

### J. APEX integration
No moment-based feature is displayed or used. Ranges are empirical quantiles, not mean ± k·SD (M20, F-38); scale is
ATR (M02). Kurtosis/skew as features: EXCLUDE [MATH §A2]. INCLUDE-CORE: robust scale as a principle.

### K. Sources
Cont (2001); Hosking (1990); Hill (1975) [PR, search-verified 2026-12-17]; [atlas 11 §3.2-§3.5]; [MATH §A2]; [E1 §8.1].

---

## 4. Robust scale, standardisation and percentile ranks (spec §8.3)

### A. Concept
Put a feature on a common scale without letting outliers or the future set the scale. [L2]

### B. Foundation
Robust scale (Hampel 1974; Rousseeuw & Croux 1993) [PR, search-verified 2026-12-17]; the nine sample-quantile definitions of
Hyndman & Fan (1996), of which type 5 is the "Hazen" rule the engine uses [PR, search-verified].

### C. Mechanism
A z-score whose mean and SD come from a trailing window is itself noisy; a percentile rank is bounded and invariant
to monotone transforms, which is why the engine uses ranks for states and quantiles for ranges. A normaliser that
includes the current or future bars leaks. [L4]

### D. Mathematics
- Robust z: (x − median)/(1.4826·MAD); bounded form tanh(z/2) (atlas 11 §3.3).
- Pine `ta.percentrank(x, L)` = 100·#{i = 1…L : x_{t−i} ≤ x_t}/L counts previous values only (MATH §A2).
- Hazen quantile (F-38): κ = p·n/100 − 0.5, linear interpolation between order statistics, clamped at the ends.
- Finite-sample bias of an empirical interval: for n independent reference values the expected coverage of the Hazen
  [q10, q90] is (κ₉₀ − κ₁₀)/(n + 1) = 0.8·n/(n + 1) for uniform order statistics (both positions inside), i.e. 0.769
  at n = 25 and 0.776 at n = 33; Monte Carlo agrees within 0.5 pp for Gaussian and t(3) data at n ≥ 25 [KB20-chk
  Part 1]. [L2]

### E. Data
Atlas 11 §3.4 measured P² streaming quantiles on real 5m data (9.5-12.3% error). E14 P2 checked the Hazen rule
against the Pine builtin in PineTS (agreement within 1e-10) (MATH F-38).

### F. Implementation
Percentile ranks and rings are built-ins or arrays; the k = H anchor keeps a sorted mirror per tercile (A-19). Rings
of already-realised values only (no full-sample or expanding normalisation; ARCH principle 5).

### G. Reliability — results
- Percentile ranks with L = 500 are the volatility-state input (F-16, F-19); the E4 Hys-B state on them was the only
  regime rule to pass (KB12 §6). [L2]
- P² quantiles: 9.5-12.3% error → excluded (atlas 11 §3.4). [L2]
- The 0.8·n/(n + 1) bias is the size of the residual under-coverage E1 §8.3 measured on real data at c = W/k ≥ 25
  (0.776-0.799): see KB20 §5 G. [L2 for the arithmetic; L4 for the attribution]

### H. Failure
Expanding-window normalisation never converges across chart start points (E14 E.3); `ta.dev` used as a MAD; mid-rank
tie handling ignored on tick-quantised data (atlas 11 §3.4); percentiles computed over a window shorter than the
state's persistence.

### I. Validation
Start-point invariance (R-65 checker, VP) covers the "no expanding state" rule. The quantile-bias correction is not
tested (§15 Q1).

### J. APEX integration
M09 (percentile ranks), M20 (Hazen quantiles), INCLUDE-CORE. Robust z: documented, not used in v1 (EX-01; MATH §A2).
P² quantiles, winsorisation, `ta.dev`: EXCLUDE.

### K. Sources
Hyndman & Fan (1996) [PR, search-verified]; Hampel (1974); Rousseeuw & Croux (1993) [PR, search-verified 2026-12-17]; [atlas 11
§3.2-§3.4]; [MATH §A2, F-16, F-19, F-38]; [KB20-chk Part 1].

---

## 5. Dependence and the design effect of overlapping outcomes

### A. Concept
Every H-bar outcome issued at every bar (or every S bars) shares most of its path with its neighbours. Counting such
outcomes as independent overstates the information they carry. The design effect deff = Var(mean)/(Var(one)/n) says
by how much; n_eff = n/deff is the honest count. [L2]

### B. Foundation
Kish (1965) design effect [EDU, search-verified 2026-12-17]; Newey & West (1987) HAC and Hansen & Hodrick (1980) for overlapping
horizons [PR, search-verified 2026-12-17]; the block variance with cluster-robust form (Cameron, Gelbach &
Miller 2008) [PR, study-verified via x1_tv_validation].

### C. Mechanism
Two H-bar sums that start j bars apart share H − j increments, so their correlation is (H − j)/H. For a binary
transform of the sum the correlation is smaller (for the sign of a Gaussian sum it is (2/π)·arcsin((H − j)/H)), but it
still spans H − 1 lags. [L2]

### D. Mathematics
- Sum of a driftless random walk: deff = 1 + 2·Σ_{j<H}(1 − j/H) ≈ H.
- Sign: deff = 1 + 2·Σ_{j<H}(2/π)·arcsin(1 − j/H) ≈ 1 + 2H(1 − 2/π) = 1 + 0.727·H.
- Engine estimator (MATH §A8): V = G/(G − 1)·Σ_g (E_g − N_g·ē)², deff = max(1, V/Σ p̂(1 − p̂)).
- With probes every S_p bars instead of every bar the same arithmetic applies to the slots that overlap; RT_math's
  simulator gives deff 3.8 for 14 probe slots per issue bar (2.2 for 8), because up- and down-side residuals of one path
  partly cancel (MATH B12.3).

### E. Data
Real data: E5 S3 (NQ/ES 1h, levels 1-2 ATR away, H = 20/60); atlas 11 §3.19 (ES 5m H = 30); atlas 12 [R8-D].
Synthetic: [S1-chk Part 2], 400 independent driftless Gaussian streams × 5,000 every-bar origins, 8 Brownian sub-steps
per bar for the highs, H = 20 and 60, seed 20261211.

### F. Implementation
On the chart: block sufficient statistics in a ring of ≤ 253 blocks of W_blk = max(2H, min(max(4H, B_d), W_cal/25))
bars (F-48, F-49). Arithmetic of F-48 at the grid horizons: W_blk = 4H on 1h charts (B_d = 24), 288 bars at H = 60 on
5m, 400 at H = 60 on 1m, so W_blk ≥ 4H at every grid H. Offline: `apexstats` block bootstrap and HAC (E5).

### G. Reliability — results
| Outcome (every-bar origins) | True deff, H = 20 | Theory | Block estimate W = 2H / 4H | True deff, H = 60 | Theory | Block estimate W = 2H / 4H |
|---|---|---|---|---|---|---|
| H-bar sum | 19.3 ± 1.4 | 20.0 | −13% / −5% | 58.7 ± 4.2 | 59.8 | −15% / −7% |
| sign of the sum (p = 0.50) | 14.8 ± 1.0 | 14.6 | −16% / −8% | 42.3 ± 3.0 | 43.5 | −12% / −4% |
| touch of C_t + 0.6745·√H by the highs (p 0.47-0.49) | 12.2 ± 0.9 | none | −15% / −9% | 33.8 ± 2.4 | none | −10% / −4% |

Source: [S1-chk Part 2] (± is the sampling sd of the true-deff estimate). Real data: deff 4-28 for every-bar
first-passage rates on NQ/ES 1h (E5 S3: 4.4-10.8 at H = 20 and 5.6-27.9 at H = 60, rising with distance; these use a
stationary bootstrap with mean block 2H, which by the table above itself reads 10-16% low); ES 5m H = 30 deff 4.2
(batch means), 4.0 (bootstrap), 3.8 (Newey-West) (atlas 11 §3.19). For every-bar sign outcomes deff/H ≈ 0.70-0.73,
matching 1 + 2H(1 − 2/π) (atlas 12 [R8-D], R10 3,000-rep re-run); for touch indicators quant_pot uses n/(0.6H) (atlas
12 §3.17), which the touch row above reproduces (0.56-0.61·H). [L2]

Reading:
- The synthetic sign row reproduces the closed form within one sampling sd, which validates the simulator. [L2]
- The touch indicator's design effect is about 0.6·H at p ≈ 0.5: a ledger of 5,000 every-bar probes at H = 60 holds
  about 150 independent outcomes. [L2]
- The centred block variance is biased low because a block of width W loses the covariance across its edges: the
  fraction lost is about H/W for a triangular autocovariance, i.e. tens of percent at W = H and a few percent at W = 4H.
  This matches RT_math's statement that V under-states Var(S) by 5-9% at W_blk 120-400 bars, and means the gate's
  confidence sequence is a few percent narrow. [L2 for the measurement; L4 for the H/W explanation]

### H. Failure
- iid Wilson intervals on overlapping rates are 2-5 times too narrow (E5 §6 item 3). [L2]
- Short windows: with G < 20 blocks V is itself very noisy (the gate requires G ≥ 20, clause (a)).
- Durbin-Watson on 12-bar overlapping sums is 0.166-0.175 against a theory of 2/12 (KB16 Q4): any regression on
  overlapping targets needs HAC standard errors (KB16 §4).

### I. Validation
P6-P1 measures the gate's false-label rate with the block variance as built; the 4-9% under-statement found here is
inside that simulation, so it is accounted for if P6-P1 passes. No separate test is needed.

### J. APEX integration
M21 (deff, V, n_eff), M23 (Wilson on n_eff, verdict CS; **REMOVED by R-106**), M20 (coverage on n_eff = count·S/H). INCLUDE-CORE.

### K. Sources
Kish (1965) [EDU, search-verified 2026-12-17]; Newey & West (1987); Hansen & Hodrick (1980) [PR, search-verified 2026-12-17]; Cameron, Gelbach & Miller
(2008) [PR, study-verified]; [E5 S3, §6]; [atlas 11 §3.19-§3.20]; [atlas 12 R8-D]; [MATH §A8, B12.3, F-48, F-49];
[KB16 §4]; [S1-chk Part 2].

---

## 6. Interval estimation: Wilson, the deff-adjusted Wilson interval and the bootstrap

### A. Concept
An interval that states what a rate or a mean could be, given the evidence. Every R rate and every displayed K4
number carries one. [L2]

### B. Foundation
Wilson (1927) score interval [PR, search-verified 2026-12-17]; Brown, Cai & DasGupta (2001), who show the Wald interval's "chaotic"
coverage and recommend Wilson or Jeffreys for small n [PR, search-verified]. Efron (1979), Künsch (1989), Politis &
Romano (1994) for the iid, block and stationary bootstrap [PR, search-verified 2026-12-17].

### C. Mechanism
The Wald interval centres on p̂ and uses p̂(1 − p̂) for its width, so near 0 or 1 it collapses to a point; Wilson inverts
the score test and keeps sensible coverage. A bootstrap reproduces the dependence only up to its block length and
needs many blocks. [L2]

### D. Mathematics
- Wilson(k, n): centre (p̂ + z²/(2n))/(1 + z²/n), half-width z·√(p̂(1 − p̂)/n + z²/(4n²))/(1 + z²/n), z = 1.96.
- Deff-adjusted: Wilson(k/deff, n/deff) (F-66). EX-20: 412/950 → iid [0.402, 0.465]; with deff 2.82, [0.382, 0.487].
- K4 interval: hw = max(0.05, 1.96·√(deff·p(1 − p)/n_b)) (F-53). The 5 pp floor exceeds the Wald half-width whenever
  n_b/deff > 0.2304/6.51·10⁻⁴ ≈ 354 at p = 0.64, and > 138 at p = 0.9; clause (g) of the gate requires n_b/deff ≥ 150,
  so at extreme displayed values the floor always binds and the Wald form's tail failure (below) cannot appear. [L2,
  derived here]

### E. Data
Exact binomial arithmetic [S1-chk Part 1]; E5 T3/T29 (AR(1) φ = 0.5 simulations).

### F. Implementation
`f_wilson` (v2 L509-521) is kept (F-66). Offline: `apexstats.wilson_ci(deff=…)`, block and stationary bootstrap with
the automatic block length (E5; D2 fixed its crash on constant series).

### G. Reliability — results
Exact coverage of nominal 95% intervals, iid binomial [S1-chk Part 1]:

| n | Wald at p = 0.97 | Wilson at p = 0.97 | Wald minimum over p ∈ [0.01, 0.99] | Wilson minimum |
|---|---|---|---|---|
| 20 | 0.456 | 0.979 | 0.182 (p 0.01) | 0.899 |
| 50 | 0.781 | 0.937 | 0.395 | 0.895 |
| 100 | 0.802 | 0.969 | 0.633 | 0.921 |
| 200 | 0.933 | 0.944 | 0.800 | 0.933 |
| 500 | — | — | 0.871 | 0.935 |

- The n = 20, p = 0.97 pair reproduces atlas 11 §3.19 exactly. Wilson's average coverage over the grid is 0.950-0.954
  for every n. [L2]
- Block bootstrap at n = 500, AR(1) φ = 0.5: interval coverage 0.90-0.92; test size 0.0875-0.100 at nominal 0.05. At
  n = 2,000 it is close to nominal; a doubled block helped (E5 §6 item 1). [L2]
- On E15's 16-day 5m windows the bootstrap was liberal (size 9-15%) (E15 D4). [L2]

### H. Failure
Wald intervals on small or extreme samples; any interval on overlapping outcomes without deff (§5); a bootstrap on
fewer than about 20 blocks; an interval on a selected subset reported as if unselected (§7).

### I. Validation
VP-D4 uses Wilson on n_eff for the cone; P6-M1 uses a fixed-sample interval for its one-look kill rule and the CS for
monitoring (VP §5). Nothing else open.

### J. APEX integration
M23 R rates (**REMOVED by R-106**), M21 K4 interval, M20 coverage readout. INCLUDE-CORE: Wilson on n_eff. EXCLUDE: Wald for displayed rates
(the K4 form is Wald-shaped but protected by its floor and clause (g), above).

### K. Sources
Wilson (1927) [PR, search-verified 2026-12-17]; Brown, Cai & DasGupta (2001) [PR, search-verified]; Efron (1979); Künsch (1989);
Politis & Romano (1994) [PR, search-verified 2026-12-17]; [E5 T3, T29, §6]; [E15 D4]; [MATH F-53, F-66]; [S1-chk Part 1].

---

## 7. Hypothesis testing, multiple testing and sequential monitoring (spec §10, §28.5)

### A. Concept
Decide whether an observed difference is more than noise, when many differences are examined and when the same
statistic is watched as data arrive. Separately, decide whether a real difference is large enough to matter. [L2]

### B. Foundation
Holm (1979), Benjamini & Hochberg (1995), Benjamini & Yekutieli (2001) [PR, search-verified 2026-12-17]; Johari et al.
(2017) on peeking and Howard, Ramdas, McAuliffe & Sekhon (2021) on time-uniform confidence sequences [PR,
study-verified]; Ge & Liu (2026) for dependent-data confidence sequences [PRE, study-verified, abstract only; arXiv
record
source-opened 2026-12-17].

### C. Mechanism
- Each additional test is another chance for a false positive; Holm controls the family-wise rate, BH the false
  discovery rate.
- A fixed-α test repeated at every look is a sequence of chances: its false-positive rate grows with the number of
  looks. A confidence sequence is wide enough to hold at every look simultaneously.
- Significance measures noise, not size: a 0.3% log-loss gain can be "significant" on a million probes and
  irrelevant on the chart. [L4]

### D. Mathematics
- Normal-mixture boundary (MATH §A8; Howard et al. 2021 eq. 14): u(v) = √((v + ρ)·ln((v + ρ)/(ρα²))), ρ = 10,
  α = 0.05; u(10) 11.56, u(100) 30.38, u(1,000) 103.50, u(10,000) 359.35 (EX-19; reproduced in [KB15-chk Part 6]).
- Gate clause (c) form: abs(S)/n + u(V)/n ≤ 0.05 (an equivalence test, KB15 §9).
- Minimum detectable effect against a fixed vs an anytime test: atlas 11 §3.19 gives the anytime MDE as 9.9 / 3.1 /
  0.99 pp at 1,000 / 10,000 / 100,000 paired outcomes.
- Materiality bounds (MATH §A8): 5 pp for calibration in the large, 2 pp or 0.02 R for verdicts (F-67).

### E. Data
Atlas 11 §3.22 (m = 55 simulated null tests), study calib_ml (peeking), LEDGER row 171 (288 no-skill paths),
RT_math gate simulator (MATH B12.3).

### F. Implementation
Offline: `apexstats` Holm/BH (E5). On the chart: only confidence sequences (gate, drift audit F-51; the verdict F-67 is REMOVED by R-106); no
p-value is displayed (atlas 11 rank 21).

### G. Reliability — results
| Procedure | Result | Source |
|---|---|---|
| Unadjusted, m = 55 tests (50 null, 5 true at z = 3.5) | FWER 0.922 | [atlas 11 §3.22] |
| Bonferroni / Holm | FWER 0.046 / 0.048 | [atlas 11 §3.22] |
| BH | FDR 0.046 (FWER 0.201, as designed) | [atlas 11 §3.22] |
| Fixed-α re-testing on a chart (v2 "EDGE") | false edge on 13.5% of 288 no-skill paths | [LEDGER row 171] |
| Peeking, three look schedules | 10% / 15% / 20% false edges | [study: calib_ml] |
| Normal-mixture CS, same paths | ≤ 1.4% | [study: calib_ml] |
| Two-window drift rule | false alarm on 77-99% of null paths | [atlas 11 §1 fact 6] |

[L2] Consequences already in the engine: the v2 EDGE z-test is dropped (atlas 13 §3.25), the drift audit and the
gate use the CS, and descriptive VP-D flags use BH q = 0.10 (VP §3).

### H. Failure
- The CS is asymptotic in V: V is estimated, and §5 G shows it runs a few percent low. [L2]
- Holm/BH assume the family is declared; a family assembled after looking (E17 Part C: TEST seen twice, a p-value
  changed after the first look) is outside their guarantee. [L2]
- "Not significant" is not evidence of no effect when power is low: E1 R10's power table shows the null was
  uninformative for methods a2, d and e on CME 1h at H ≥ 60. [L2]

### I. Validation
P6-P1 (gate false-label rate ≤ 2% FLR_ever) is the decisive test of the sequential design; ρ = 10 is not tuned (§15 Q5).

### J. APEX integration
M21 (gate, drift audit), M23 (verdict; **REMOVED by R-106**). INCLUDE-CORE: CS for anything watched over time; Holm/BH offline. EXCLUDE:
displayed p-values, t-statistics, "significance" badges (atlas 11 rank 21).

### K. Sources
Holm (1979); Benjamini & Hochberg (1995); Benjamini & Yekutieli (2001) [PR, search-verified 2026-12-17]; Johari et al. (2017);
Howard et al. (2021) [PR, study-verified]; Ge & Liu (2026) [PRE, study-verified]; [atlas 11 §3.19, §3.22]; [LEDGER row
171]; [study: calib_ml]; [E1 R10 power]; [MATH §A8, EX-19].

---

## 8. Forecast comparison: Diebold-Mariano with HAC variance (spec §28.4)

### A. Concept
Is forecast A's average loss lower than B's by more than noise, on the same outcomes? [L2]

### B. Foundation
Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997) small-sample correction; Clark & West (2007) for nested
models [PR; DM study-verified, the others search-verified 2026-12-17]. KB16 §11 holds the full treatment.

### C. Mechanism
Losses of h-step forecasts on overlapping outcomes are autocorrelated up to lag h − 1, so the variance of the mean
loss differential needs a HAC estimator with at least h − 1 lags. [L2]

### D. Mathematics
DM = d̄/√(Ŝ/T), d_t = L(A)_t − L(B)_t, Ŝ a HAC long-run variance; HLN multiplies by
√((T + 1 − 2h + h(h − 1)/T)/T) and uses t(T − 1). KB16 §11 D.

### E. Data
E5 T7d (MA(4) loss differential, h = 5); E1 and E17 use DM/HAC for every path and band comparison.

### F. Implementation
`apexstats` DM with kernel choice (E5). Offline only.

### G. Reliability — results
- Size at h = 5: uniform kernel + HLN 0.0525 [0.044, 0.063]; Bartlett with default lags 0.102 [0.090, 0.116];
  Bartlett with 4h = 20 lags 0.070 (E5 T7d). [L2]
- E1: 0/99 path methods beat the random walk; the best MAE ratio 0.997 had p = 0.28; R10 found c/d/g significantly
  worse in 11/36 cells (0.1-1.9%) (E1). [L2]

### H. Failure
Bartlett default lags at h > 1 (over-rejects); DM on nested models without Clark-West; DM applied to forecasts chosen
on the same data (selection belongs to §9).

### I. Validation
Done for the library (E5). Nothing open.

### J. APEX integration
Not used on the chart, because no forecast competition runs live. Offline: INCLUDE-CORE as the acceptance test for
any path or band change (VP; KB20 §11).

### K. Sources
Diebold & Mariano (1995) [PR, study-verified]; Harvey, Leybourne & Newbold (1997); Clark & West (2007) [PR, search-verified 2026-12-17];
[E5 T7d]; [E1 §5-§10, R10]; [KB16 §11].

---

## 9. Overfitting control: walk-forward, purging and embargo, DSR, PBO and the honest trial count (spec §28.5)

### A. Concept
A rule chosen as the best of many on one history looks better than it is. Overfitting control estimates how much
better, or refuses the rule. [L2]

### B. Foundation
Bailey & López de Prado (2014), the Deflated Sharpe Ratio, *J. Portfolio Management* 40(5) [PR; E5 re-read the PDF and
reproduced the example]; Bailey, Borwein, López de Prado & Zhu (2017), the Probability of Backtest Overfitting [PR;
E5 re-read the PDF]; López de Prado (2018) for purging, embargo and uniqueness [EDU, search-verified 2026-12-17]. KB32 §2 and §6 hold
the protocol.

### C. Mechanism
Selection inflates the maximum of N noisy Sharpe ratios by about σ·√(2 ln N); DSR deflates by that expectation. PBO
asks how often the in-sample winner falls below the out-of-sample median across combinatorial splits. Purging removes
training labels that overlap the test period; the embargo adds a gap after it. [L2]

### D. Mathematics
DSR = Φ((SR̂ − SR̂₀)·√(T − 1)/√(1 − γ̂₃SR̂ + (γ̂₄ − 1)/4·SR̂²)), SR̂₀ from E[max] of N trials; PBO by CSCV over C(S, S/2)
splits (KB32 §6 D; atlas 11 §3.23-§3.24).

### E. Data
E5 T15-T19 (paper examples and pure-noise simulations); E1 economics; E17 T6.

### F. Implementation
`apexstats`: `deflated_sharpe_ratio`, `expected_max_sharpe`, `pbo_cscv`, `purged_kfold_splits`, `purge_embargo` (E5).

### G. Reliability — results
- DSR paper example reproduced: SR̂₀ 0.113172, DSR 0.900397 (N = 100), 0.950502 (N = 46) (E5 T15, independently
  recomputed in E5 R10). [L2]
- `expected_max_sharpe` overstates E[max] by 2.3% at N = 10, making DSR slightly conservative at small N (E5 T16). [L2]
- PBO on pure noise (N = 50, T = 1,600, S = 16, 12,870 splits): mean 0.540, range 0.364-0.810 over 20 seeds (E5 T19b).
  The paper's "12,780" is a typo for C(16, 8) = 12,870. [L2]
- E5 R10 D1: the purged splitters' embargo was a no-op; it is now counted from the test's last label end (KB32 §2). [L2]
- A leaky oracle with Sharpe 35 survives DSR and PBO (atlas 11 §1 fact 7): neither detects look-ahead. E5's S1 null
  test cannot detect it either (E5). [L2]
- Project outcomes: E1 maximum DSR 0.555; E17 T6 DSR ≤ 0.036; E16 0/59 setups. [L2]

### H. Failure
An understated trial count N (every variant, horizon and data cut tried counts); PBO reported as one number; DSR
applied to overlapping-trade Sharpe ratios without the dependence; any of these used to certify a rule whose data
pipeline was not audited for leakage (§10).

### I. Validation
VP W4 requires PBO (`pbo_cscv`, 16 blocks) for any re-tuned gate configuration and rejects PBO > 0.5 (VP P6-P1). The
honest N for the project's own search is not counted (§15 Q6).

### J. APEX integration
Offline only. INCLUDE-CORE as acceptance machinery (VP, KB32). Not on the chart: no Sharpe, DSR or PBO is displayed.

### K. Sources
Bailey & López de Prado (2014) [PR, E5 re-read]; Bailey, Borwein, López de Prado & Zhu (2017) [PR, E5 re-read];
López de Prado (2018) [EDU, search-verified 2026-12-17]; [E5 T15-T19, R10 D1]; [atlas 11 §1, §3.23-§3.26]; [KB32 §2, §6].

---

## 10. Leakage, data errors and statistical hygiene (spec §28.1, §28.5)

### A. Concept
A statistic computed on data that contain the answer, or on data that are wrong, measures the error and not the
market. [L2]

### B. Foundation
Look-ahead, survivorship and leakage taxonomies (KB19 §6; atlas 11 §3.27). No external source needed beyond those.

### C. Mechanism
Leakage enters through normalisers, labels that overlap features, splits that ignore overlap, and repeated use of a
test set. Data errors enter through roll steps, off-contract prints, thin back-month stretches and vendor
back-adjustment. Statistics cannot detect either reliably (§9 G). [L4]

### D. Mathematics
None beyond the purge/embargo definitions (§9) and the knowable-at rule (every value KA ≤ t).

### E. Data
Project findings, all measured: ES roll date error (2025-05-22, not 2025-06-08; E5 R10.2); GC 1h broken base
(CITL −4.25 pp; study calib_ml); unrepaired CME vendor files behind atlas 11's tail figures (MATH §A2); TradingView
back-adjustment is off by default (study calib_ml); E15's Test windows overlap E3's OOS period (E15 D4); E17 Part C
(TEST seen twice; a session-id bug).

### F. Implementation
Knowable-at (KA) annotations on every engine quantity (MATH); trailing rings only (ARCH principle 5); start-point
checker (R-65, R-67); data audit VP-0b.

### G. Reliability — results
- Repaired vs raw: E1's k = 120 under-coverage is not a data artefact (BTC 0.781; repaired CME 5m 0.790; 0.788 with roll
  windows excluded; E1 §8.3 R10). [L2]
- GC 1h: OE50 and gated OPS reacted differently to the broken base (OPS −1.00% vs +5.59% … see KB15 §7 G). [L2]

### H. Failure
Any statistic in this folder computed on a feed whose roll handling is unknown; reusing a TEST split after a design
change; a "fresh" period that overlaps the discovery period (E11 R10: 40.4% overlap; MATH §A4).

### I. Validation
VP-0b data-touch audit (done); P6 fresh-data rules (VP §3). The 2026-04-15 cutoff defines "fresh" for C2-type re-runs
(MATH §A4).

### J. APEX integration
Design rules, INCLUDE-CORE: trailing windows, KA ≤ t, no full-sample normalisation, purged and embargoed splits.

### K. Sources
[atlas 11 §3.26-§3.27]; [KB19 §6]; [E5 R10.2]; [E15 D4]; [E17 Part C]; [study: calib_ml]; [MATH §A2, §A4].

---

## 11. The offline statistics library (`apexstats`, E5)

### A. Concept
One tested implementation of every statistic the experiments use, so that results differ by design and not by code.
[L2]

### B. Foundation
The papers above; E5 re-read the DSR and PBO PDFs and reproduced their examples.

### C. Mechanism
Unit tests against closed forms, paper examples and simulations with known truth; a red-team probe for edge cases.

### D. Mathematics
As §5-§9.

### E. Data
Synthetic for unit tests; NQ/ES 1h for smoke S1-S3.

### F. Implementation
Location and API: E5 §5. 54/54 unit tests at E5; 68/68 after R10's fixes. Defects found and fixed: F1-F3 (E5 code
review), D1 no-op embargo, D2 constant-series crash in the automatic block length, D3 NaN windows labelled as misses,
D4 calibration-slope crash under separation (E5 R10.3). [L2]

### G. Reliability — results
Smoke S1-S3 outputs byte-identical before and after D1-D4 (E5 R10). E15 imports the library (E5 R10 note). [L2]

### H. Failure
Not covered: pinball loss, CRPS, the Kupiec and Christoffersen coverage tests, White's Reality Check / Hansen's SPA.
The cone experiments computed coverage directly; nothing tests clustering of cone misses (KB20 §11). [L2]

### I. Validation
Done (E5, R10). Adding the missing tests is a Phase 6 tooling item (§15 Q7).

### J. APEX integration
Offline acceptance machinery for every module change; not shipped.

### K. Sources
[E5 §2-§6, R10]; Kupiec (1995) [PR, search-verified]; Christoffersen (1998) [PR, search-verified] (named here as the
missing tests).

---

## 12. Conclusions

| Tool | Verdict | Where |
|---|---|---|
| ATR-unit price differences; empirical quantiles; percentile ranks; trailing rings | INCLUDE-CORE | M02, M09, M20 |
| Block variance, deff, n_eff; Wilson on (k/deff, n/deff) | INCLUDE-CORE | M20, M21 (M23 REMOVED by R-106) |
| Normal-mixture confidence sequence for anything watched over time | INCLUDE-CORE | M21 (M23 REMOVED by R-106) |
| DM/HAC (uniform kernel for h > 1), Holm/BH, DSR, PBO, purged walk-forward | INCLUDE-CORE offline | VP, KB32 |
| Robust z (MAD) | RESEARCH-ONLY (documented, no consumer in v1) | — |
| Finite-sample correction of the cone's quantile levels (§4 D) | RESEARCH-ONLY (hypothesis; §15 Q1) | M20 candidate |
| Kurtosis/skew features, P² quantiles, `ta.dev` as robust scale, Wald intervals for displayed rates, displayed p-values, fixed-α re-testing | EXCLUDE | — |

---

## 13. Definition differences (which governs)

| # | Topic | This folder's sources say | ARCH / MATH say | Governs |
|---|---|---|---|---|
| D1 | Standardisation | Spec §8.3: z and robust z with MAD; atlas 11 §3.2: MAD for features | ATR units for every distance and residual; robust z documented but unused (MATH §A2) | ARCH. The two agree on "robust"; they differ on the scale because every coefficient was fitted in ATR units |
| D2 | Module identifiers | Atlas 11-13 use the R5 proposal (M0 DATA, M1 NORM, M2 REGIME … M8 CAL, MV) | M01-M26 (ARCH §3.1) | ARCH; this document uses M01-M26 |
| D3 | Interval for displayed probabilities | Atlas 11 §3.19: Wilson everywhere | F-53: a Wald-shaped half-width with a 5 pp floor for K4 numbers; Wilson for R rates (F-66) | ARCH. §6 D shows the floor and clause (g) remove the Wald tail failure |
| D4 | Residual under-coverage of empirical bands | E1 §8.3: "past quantiles do not foresee future volatility shifts" | not addressed | Neither governs a rule. [KB20-chk Part 2] reproduces the size of the shortfall with no volatility shift at all, so the finite-sample reading is at least sufficient (KB20 §13 D6) |
| D5 | "Significance" display | Atlas 11 §3.20 and v2: a z-test badge ("✓ EDGE") | No p-value or t-statistic on the chart; CS-based three-way verdict (F-67) | ARCH (LEDGER row 171) |
| D6 | Block variance accuracy | Atlas 13 §3.17 treats V as the variance of S | RT_math: V under-states Var(S) by 5-9% at W_blk 120-400 | MATH (and [S1-chk] agrees: −4 to −9% at 4H) |

---

## 14. Red-team notes (what could make this document wrong)

- The synthetic design effects assume Gaussian increments and constant volatility. Clustering raises the deff of
  sums and changes the touch deff; the real-data range (4-28) is the governing number for the engine, the synthetic
  one is for mechanism.
- The block-variance bias is measured with a constant forecast p; the engine's residuals y − p̂ with varying p̂ may
  behave differently. P6-P1 measures the gate with the real estimator, which is the decisive test.
- Several classical references come from the atlas's list of standard works (atlas 11 §9). Their bibliographic records
  were search-verified on 2026-12-17 (§16), but the primary texts were not opened: the formulas were checked
  numerically by the atlas (R5) and by this document's check where stated, not against the primary texts.
- Atlas 11's tail statistics on CME were computed on unrepaired files (MATH §A2); they justify robust scales
  qualitatively and are not used as constants.

---

## 15. Open questions

| # | Question | Why it matters | How to settle |
|---|---|---|---|
| Q1 | Should the cone's nominal quantile levels be widened by the finite-sample factor (e.g. Hazen p = 50 ± 40·(n + 1)/n)? | It would remove most of the 1-2 pp residual under-coverage at n_eff 25-50 (§4 D; KB20 §5) | Pre-register on D10 with fresh-period data; compare ĉ at k = H with and without the factor (VP-D4 metric) |
| Q2 | How large is the design effect of the actual probe ledger on real data per H and TF? | n_eff sets the gate's availability | SUT-R block statistics on D1-D4 (VP P6-P1 real streams) |
| Q3 | Tail statistics of YM/RTY on repaired data | Atlas 11's figures may be inflated by data errors | Recompute on the repaired files |
| Q4 | Does the block bootstrap need a minimum number of blocks rule in the harness? | Liberal size (8.75-15%) on short windows | A simulation sweep of size vs blocks (E5 extension) |
| Q5 | Is ρ = 10 a good mixing parameter for the CS at the gate's V? | The CS width at a given V depends on ρ | Part of P6-P1 W4 only if the gate fails; otherwise leave |
| Q6 | What is the honest trial count N for the project's whole search? | DSR deflation depends on it | Count variants across E1-E17 and the atlas tests; report DSR at that N |
| Q7 | Pinball, CRPS, Kupiec, Christoffersen and SPA in the library | Cone evaluation and multi-model comparison lack them | Add with unit tests against published examples |

---

## 16. Sources

**Peer-reviewed, search-verified in this session** (generic bibliographic queries only; the four below were
re-checked by generic searches in the Phase 3b verification, 2026-12-16; Kupiec's journal record was confirmed
through a secondary reference list, the primary record found being the Federal Reserve FEDS 95-24 working paper. The
CR-6 citation pass (2026-12-17) then opened the publisher's page, which gives the record below):
- Hyndman, R. J. & Fan, Y. (1996). Sample quantiles in statistical packages. *The American Statistician* 50(4),
  361-365. [PR, search-verified]
- Brown, L. D., Cai, T. T. & DasGupta, A. (2001). Interval estimation for a binomial proportion. *Statistical Science*
  16(2), 101-133. [PR, search-verified]
- Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. *The Journal of Derivatives*
  3(2) (Winter 1995), 73-84; doi:10.3905/jod.1995.407942. [PR, publisher-verified 2026-12-17 on the PM Research
  page; working-paper version: Federal Reserve Board FEDS 95-24]
- Christoffersen, P. F. (1998). Evaluating interval forecasts. *International Economic Review* 39, 841-862. [PR,
  search-verified]

**Peer-reviewed, verified by the study or by E5** (status as recorded there):
- Howard, S. R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2021). Time-uniform, nonparametric, nonasymptotic confidence
  sequences. *Annals of Statistics* 49(2). [PR, study-verified]
- Johari, R., Koomen, P., Pekelis, L. & Walsh, D. (2017). Peeking at A/B tests: why it matters, and what to do about
  it. *KDD '17*, 1517-1525. [PR, search-verified 2026-12-16; the earlier print here dropped Koomen. Atlas 13 cites the
  same group's arXiv 1512.04922, "Always valid inference", by Johari, Pekelis & Walsh]
- Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy. *J. Business & Economic Statistics* 13(3),
  253-263; doi:10.1080/07350015.1995.10524599. [PR, study-verified; record publisher-verified 2026-12-17 on the
  Taylor & Francis page (vol. 13, no. 3, pp. 253-263). An NBER listing of the working paper gives 253-265; the
  publisher's 253-263 governs]
- Cameron, A. C., Gelbach, J. B. & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered
  errors. *Review of Economics and Statistics* 90(3), 414-427. [PR, search-verified 2026-12-16]
- Bailey, D. H. & López de Prado, M. (2014). The deflated Sharpe ratio. *J. Portfolio Management* 40(5). [PR, PDF
  re-read by E5]
- Bailey, D. H., Borwein, J., López de Prado, M. & Zhu, Q. J. (2017). The probability of backtest overfitting. [PR, PDF
  re-read by E5]

**Peer-reviewed or classical, search-verified 2026-12-17** (Phase 3b completeness pass). Cited from knowledge by
atlas 11 §9 and listed here as unverified until this pass. Generic bibliographic searches confirmed venue, volume,
issue and pages in publisher, library or RePEc records; the primary texts were not opened. Newey & West, Harvey,
Leybourne & Newbold, Clark & West and Cont had already been search-verified by KB16 or KB17. The inline tags in §2-§13
were changed to match.
- Wilson (1927). *JASA* 22(158), 209-212. [PR]
- Kish, L. (1965). *Survey Sampling*. New York: John Wiley & Sons (origin of the design effect). [EDU; publisher and
  year confirmed 2026-12-17 in library catalogue records (WorldCat OCLC 256017; New York Public Library); a Wiley
  Classics reprint appeared in 1995]
- Newey, W. K. & West, K. D. (1987). *Econometrica* 55(3), 703-708. [PR]
- Hansen, L. P. & Hodrick, R. J. (1980). *Journal of Political Economy* 88(5), 829-853. [PR]
- Harvey, D., Leybourne, S. & Newbold, P. (1997). *International Journal of Forecasting* 13(2), 281-291. [PR]
- Clark, T. E. & West, K. D. (2007). *Journal of Econometrics* 138(1), 291-311. [PR]
- Efron, B. (1979). *Annals of Statistics* 7(1), 1-26. [PR]
- Künsch, H. R. (1989). *Annals of Statistics* 17(3), 1217-1241. [PR]
- Politis, D. N. & Romano, J. P. (1994). *JASA* 89(428), 1303-1313. [PR]
- Holm, S. (1979). *Scandinavian Journal of Statistics* 6(2), 65-70. [PR]
- Benjamini, Y. & Hochberg, Y. (1995). *JRSS B* 57(1), 289-300. [PR]
- Benjamini, Y. & Yekutieli, D. (2001). *Annals of Statistics* 29(4), 1165-1188. [PR]
- Hampel, F. R. (1974). *JASA* 69(346), 383-393. [PR]
- Rousseeuw, P. J. & Croux, C. (1993). *JASA* 88(424), 1273-1283. [PR]
- Hosking, J. R. M. (1990). L-moments: analysis and estimation of distributions using linear combinations of order
  statistics. *JRSS B* 52(1), 105-124; doi:10.1111/j.2517-6161.1990.tb01775.x. [PR, publisher-verified 2026-12-17 on
  the Oxford Academic page; earlier recorded from secondary sources only]
- Hill, B. M. (1975). *Annals of Statistics* 3(5), 1163-1174. [PR]
- Cont, R. (2001). *Quantitative Finance* 1(2), 223-236. [PR]
- López de Prado, M. (2018). *Advances in Financial Machine Learning*. Hoboken, NJ: Wiley. [EDU]

**Preprint:** Ge, M. & Liu, Y. (2026). Time-Uniform Dependent Central Limit Theory. arXiv 2610.29288 (v1 21 October
2026, v3 4 December 2026; math.ST, stat.ME): asymptotic confidence sequences for nonstationary dependent time series
with HAC-type estimators [PRE, study-verified, abstract only; authors, title and versions source-opened 2026-12-17 on
the arXiv record].

**Official documentation:** Pine Script v6 reference: `ta.percentrank`, `ta.dev`, `ta.stdev`,
`array.percentile_linear_interpolation` [DOC, atlas-verified via the local mirror].

**Project sources:** atlas 11 (§1, §3.2-§3.27, §7, §9), atlas 12 (R8-D), atlas 13 (§3.17, §3.25); E1 (§5-§10, §8.3,
R10), E5 (T3, T7d, T15-T19b, T29, S3, §6, R10.2-R10.3), E14 (P2, E.3), E15 (D4), E16, E17 (B2, B4, Part C, T6); study
calib_ml; ARCH (§3.1, principle 5, R-65, A-19); MATH (§A1, §A2, §A4, §A8, B12.3, F-02, F-04, F-16, F-19, F-38, F-41,
F-42, F-48, F-49, F-51 to F-54, F-56, F-66, F-67, EX-01, EX-19, EX-20); LEDGER (rows 6-7, 171, C-14, C-22); VP (P6-P1,
P6-M1, VP-D4, VP-0b, W4); KB12, KB16, KB17, KB19, KB32.

**This document's check:** `checks/dependence_and_intervals.py` → `checks/dependence_and_intervals.out.txt`
**[S1-chk]**. Command (repository root): `python3 -I
apex/APEX_KNOWLEDGE_BASE/14_STATISTICS/checks/dependence_and_intervals.py >
apex/APEX_KNOWLEDGE_BASE/14_STATISTICS/checks/dependence_and_intervals.out.txt` (seed 20261211; about 3 s).
