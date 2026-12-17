# 20 · Forecasting: targets, the flat path, the empirical cone, coverage, horizons, invalidation and forecast evaluation

APEX ∞ knowledge base, folder 20. Role: knowledge-base writer, forecasting. Scope: what APEX forecasts and what it
refuses to forecast. That covers:
- the six forecast targets and the firewall between them;
- the forward path and why it is flat;
- the empirical uncertainty cone, its coverage, magnitude and horizon rules;
- scenario invalidation;
- the live self-check and the Forecast Quality Score;
- the metrics and tests that accept or reject a forecasting component.

Key: `KB20_forecasting`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md`:
- §16 (forecasting as a formal discipline: conditional mean and median, prediction intervals, quantile and scenario
  forecasting), §16.1 (multiple horizons; "never transfer a 5-bar calibration result to a 60-bar prediction"), §16.2
  (the six targets; "never use the result of one as proof of another"), §16.3 (conditional forward path), §16.4
  (invalidation);
- §17.2 (prediction intervals; "display uncertainty honestly");
- §23.1 (forward path requirements);
- §28.4 (forecast metrics);
- §1.3 (evidence levels) and Part XXIII §31 (the A-K template).

Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine; §13 lists every
difference:
- `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**;
- `apex/APEX_MATHEMATICS.md` **[MATH F-n, EX-n, AI-n]**;
- `apex/APEX_FORECASTING_SPECIFICATION.md` **[FS §n, FI-n]**, which details M20 and is itself subordinate to ARCH;
- `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**;
- `33_VALIDATION/VALIDATION_PLAN.md` **[VP id]**.

**Status after ARCH §20.2 R-106 (user decision 2026-12-16).** This document was written before R-106, which removes
BUY/SELL completely: M19 Setup, M22 Risk Assessment and M23 Signal Engine are not built (markers, the scenario, the
O7 marker/mirror/placebo ledgers, their R rates and the marker-vs-placebo verdict F-65 to F-67, the shock-window
marker block, stop, costs, CRR, CMR, break-even and survival F-58). M20's path and cone are OFF by default and always
grey, and the cone coverage self-check is the only R number left. Lines below that name those modules or objects as
consumers are kept for the record and marked **REMOVED by R-106**; ARCH governs.
For this document: ARCH §9.5 (scenario lifecycle) is removed, because with no marker there is no scenario, stop line
or outcome tag; EM_H stays an M20 quantity, but its CMR consumer in M22 is gone. The research results of §8 (E17 B3)
and every cone, coverage and evaluation result stand.

**Companion documents (cross-referenced, not repeated):**
- `14_STATISTICS/STATISTICS.md` **[KB14]**: the Hazen quantile and its finite-sample bias (§4); overlapping outcomes
  and the design effect (§5); Wilson intervals (§6); Diebold-Mariano with HAC (§8); overfitting control (§9).
- `15_PROBABILITY/PROBABILITY.md` **[KB15]**: touch and first-passage probabilities (§3, §4); "direction is not
  profitability" (§5); typed numbers (§2).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: quantile regression (§9) and forecast-evaluation econometrics (§11).
- `17_TIME_SERIES/TIME_SERIES.md` **[KB17]**: ARIMA (§4), volatility models (§5), state-space and Kalman filters (§6).
- `12_VOLATILITY/VOLATILITY.md` **[KB12]**: the ATR unit (§3); mean reversion of variance (§4); the cone tercile (§6);
  shocks (§8).
- `32_BACKTESTING/BACKTESTING.md` **[KB32]**: forecast metrics in the backtest protocol (§5).

Written 2026-12-12; updated 2026-12-16 (§6 H: the EM_H fallback on CME 1h, from [QM1]; §2 B and §16: the Gneiting &
Katzfuss citation). Spec coverage:

| Spec item | Where |
|---|---|
| §16.2 six targets; firewall | §2 |
| §16 conditional mean/median; §16.3 conditional forward path; §23.1 path requirements | §3 |
| §16 prediction intervals, quantile forecasting; §17.2 | §4, §5 |
| §16.2 magnitude target | §6 |
| §16.1 multiple horizons, no transfer | §7 |
| §16.4 invalidation | §8 |
| §17.2 "display uncertainty honestly"; spec §33 forecast score | §9, §10 |
| §28.4 forecast metrics | §11 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 12 §n]** | `apex/MARKET_KNOWLEDGE_BASE/12_forecasting.md` (frozen; cited by section, never edited). Its checks keep their tags: **[R8-I]** (√k interpolation), **[R8-S]** (scenario shape), **[R8-D]** (design effect). |
| **[E1 …]**, **[E17 …]**, … | The pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[KB20-chk Part n]** | This document's check, `checks/cone_coverage_mechanics.py` → `checks/cone_coverage_mechanics.out.txt`. |
| **[KB14]**, **[KB15]**, **[KB15-chk]**, **[S1-chk]** | The companion documents and checks. |
| **[QM1]**, **[AG05 §n]** | The touch-prior check of the quantitative-mathematics agent deliverable, `00_PROJECT_CONSTITUTION/agents/05_QUANTITATIVE_MATHEMATICS.md`, in `00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.py` (re-run on 2026-12-16; output identical to the committed file). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement or mathematical identity; L3 objectively defined event; L4 model interpretation; L5 hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint or working paper. |
| **[search-verified]**, **[study-verified]**, **[unverified]** | As in KB14 and KB15: "search-verified" means confirmed in this session by a generic bibliographic web search, with no product or project terms in the query. |

**What this document does not repeat.**
- FS (≈640 lines) is the M20 specification: strings, per-style defaults, derived constants per H, the interface, and
  the issue list FI-1 … FI-16.
- Atlas 12 holds the forecasting tool catalogue (§3.1-§3.20), the [R8-I]/[R8-S] tables and pre-registrations F1-F10.
- MATH §B11 (F-36 to F-43) states the formulas.

This document adds four things:
1. one A-K treatment per spec topic, with the rule that governs;
2. what E17 and the R10 passes established after the atlas;
3. one check of its own on why the cone under-covers, how much √k interpolation can err, what the self-check can
   detect, and how noisy the FQS coverage factor is (§4 G, §5 G, §9 G, §10 G);
4. the definition differences (§13) and what is still unknown (§15).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Can APEX forecast direction over H bars? | No. 0 of 160 pre-registered tests show directional skill at any of 8 horizons (AUC 0.49-0.53), and 0 of 99 path tests beat zero drift. Direction gets no probability and no sloped path. | [E17 T1]; [E1 §4-§5]; C-14 |
| 2 | Then what is drawn? | A flat Expected Path at the last close, and an empirical 80% cone of past H-bar moves, conditioned on the volatility tercile and re-anchored every bar. | [ARCH §9.1-§9.2]; [E1 §11]; [E17 T5] |
| 3 | Does the "80%" cone cover 80%? | Pooled, close to it: 0.777-0.825 at H = 60 by family. Per instrument, not always: 49 of 136 dataset × H cells fail ±5/±8 pp out of sample, with CME 5m at 0.69-0.75 at H = 120. | [E17 T5, R10.5] |
| 4 | Why does it run 1-2 pp narrow even with long history? | A Hazen [q10, q90] from n independent past values covers a new value with probability 0.8n/(n+1): 0.769 at n = 25, 0.784 at n = 50. With overlapping origins, n is about c = W/k. That alone reproduces E1's shortfall, with no volatility shift needed. | [KB20-chk Parts 1-2]; [E1 §8.3] |
| 5 | Can one horizon's fit be used at another? | No. A 5-bar touch surface used at 60 bars under-predicts by 42-45 pp, and a 5-bar band covers 0.28-0.30. Even √H-rescaled bands cover only 0.71-0.78 and fail the tercile criterion. | [E17 B2] |
| 6 | When is a scenario withdrawn? | Only when its boundary is touched. No structure, sweep, shock or regime rule passed the withdraw test (0 of 16 at H = 60), and a frozen cone loses 10-25 pp after such events, so the cone re-anchors instead. | [E17 B3]; [ARCH §9.5] |
| 7 | How good is √k interpolation between the 8 anchors? | On real data within 1.0 pp (post hoc). In a synthetic worst case, up to +4 pp at one k inside the widest anchor gap (3 → ⌊H/6⌉ at H = 120), but ≤ 0.5 pp averaged over k. P6-F1 decides. | [R8-I]; [KB20-chk Part 3] |
| 8 | What can the live self-check detect? | Only gross failures. At n_eff 25 its Wilson interval excludes 0.80 only if the observed coverage is ≤ 0.643 or ≥ 0.957, so the 0.69-0.75 shortfalls found on CME 5m go unseen. | [KB20-chk Part 4]; [FS §4.2] |
| 9 | Is the Forecast Quality Score validated? | No. It is a K1 heuristic of sample size, shrunk coverage, data quality and regime stability; nothing shows that it ranks future coverage error. Its coverage factor is mostly noise at the chart's n_eff 25: it halves the score on about 1 calibrated chart in 5, and its mean is 0.69 when calibrated against 0.54 at a true coverage of 0.72. | [MATH F-43]; [FS §4.3]; [KB20-chk Part 5] |
| 10 | What is missing for evaluation? | CRPS, Kupiec and Christoffersen coverage tests, and any test of clustering of cone misses. Coverage, interval score, pinball loss and DM/HAC exist. | [E5 "not covered"]; [KB14 §11] |

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M20 Forecast Engine:**
  - the Expected Path (F-36);
  - the U3 cone: rings, anchors, Hazen quantiles, √k interpolation, status and caps (F-37 to F-40);
  - EM_H (F-41);
  - the live coverage self-check (F-42) and FQS (F-43).
- **M17 DOL Ranking:** the touch target of the scenario and its K3 reach (KB15 §3, §6). The path never bends toward it.
- **M21 Calibration Engine:** outcome O6 (cone coverage) is registered there (KB15 §2), but it is scored inside M20's
  own ring.
- **M22 Risk:** EM_H feeds CMR and the horizon cost check. **REMOVED by R-106.**
- **M23 Signal Engine:** the shock window blocks new markers for ⌈H/4⌉ bars after TR ≥ 3·A; the scenario lifecycle
  ties the path colour to a LIVE marker record (§8). **REMOVED by R-106** (the path is always grey).
- **M25 Visual Engine:** path, cone, invalidation tags, and the wording "80% of closes H bars ahead fell inside this
  range".
- **Offline only:** the evaluation harness (E1, E17, VP) decides whether any path or band change ships (§11).
- **Not fed:** M18 direction. Structure bias is a description, never a forecast (§2).

**Notation**

| Symbol | Meaning |
|---|---|
| C_t, A_t | close and ATR14 at bar t |
| z_{s,k} | (C_{s+k} − C_s)/A_s, the k-bar move from origin s in origin-ATR units |
| H, k | horizon; step inside the horizon (1 … H) |
| K(H) | anchors {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, de-duplicated |
| g | volatility tercile, from `ta.percentrank(A/C, 500)` cut at 1/3 and 2/3 (F-19) |
| R_{k,g}, W_g | residual ring at anchor k for tercile g; capacity 33·H |
| n_eff,cone | size(R_{H,g})/H, the number of independent H-bar outcomes in the ring |
| ĉ, n_eff,cov | live coverage at k = H; its effective count, count·S/H with S = max(1, ⌊H/12⌉) |
| c = W/k | window length in units of the horizon (E1 §8.3) |
| α | exponent in band width ∝ H^α (E17 B4) |

---

## 2. What can be forecast: six targets, and why direction gets nothing (spec §16.2)

### A. Concept
"Forecast" covers six different prediction tasks:
- direction at H;
- touch of a liquidity pool within H;
- first passage (target before invalidation);
- magnitude;
- path;
- trade outcome after costs.

Each needs its own target definition, model and test. The result of one is never evidence for another. [L2 for the
definitions]

### B. Foundation
Spec §16.2 defines the six and forbids using one as proof of another. Gneiting & Katzfuss (2014) frame probabilistic
forecasting as a predictive distribution that maximises sharpness subject to calibration [PR, search-verified];
the formal criteria cited here are Gneiting, Balabdaoui & Raftery (2007) [PR, search-verified].

### C. Mechanism
- Bar returns of liquid futures and BTC show no exploitable drift at these horizons in the tested samples. What is
  predictable is **scale**: volatility clusters and mean-reverts. **Distance geometry** is predictable too: a near
  level is reached more often than a far one.
- So the touch, first-passage and magnitude targets carry skill, and direction, path and trade outcome do not. [L4]
- A target with skill does not lend it to a target without: a calibrated touch probability is not a direction call,
  and a first-passage probability is not a win probability (KB15 §4 G, §5). [L2]

### D. Mathematics
The six targets (FS §1.1; E17 A4):

| Target | Event or quantity | Best tested model | Skill | What APEX shows |
|---|---|---|---|---|
| T1 direction | 1{C_{t+H} > C_t} | none beats climatology | none | nothing; path colour = live qualified state only (R-106: always grey) |
| T2 touch | pool traded through within H | per-H isotonic or logistic in ln d, lvr | BSS 0.256 (H = 5) → 0.083 (H = 120) | K3 reach; K4 after the gate |
| T3 first passage | target before invalidation within H | per-H logistic F3 | BSS 0.17-0.26 | race triple, K3 |
| T4 magnitude | quantiles of abs(z_H) | per-H × tercile empirical (G2) | pinball skill ≥ 0.02 only at H ≥ 40 on 1h/15m | cone; EM_H |
| T5 path | the realised path vs a drawn path | zero-drift random walk | nothing beats it | flat Expected Path |
| T6 trade | net R of the scenario as a trade | — | net R < 0 in 32/32 cells | R ledger only (REMOVED by R-106) |

### E. Data
E17: 17 datasets (CME index and energy futures, NQ long history, BTC) in four timeframe families; WF-dev and an
untouched TEST split; 8 horizons. E1: CME 5m, CME 1h and BTC 1h pools, holdout.

### F. Implementation
- **The firewall (FS §1.2):** no target's result may be cited for another in any string, tooltip or rule.
- The path's colour is the live qualified state (C-31; R-106: always grey, as no scenario exists), never a predicted
  direction, and the path-end label reads
  "no-drift scenario · not a forecast".

### G. Reliability — results
- **Direction (E17 T1):**
  - 0 of 160 tests show skill; AUC 0.49-0.53 for the logistic D6 and 0.47-0.53 over all five directional models;
  - the spec §28.2 rule baselines (trend, momentum, mean reversion, structure bias) have BSS in [−0.018, +0.004];
  - the PBO of choosing the best directional model at H = 60 is 0.58-0.72;
  - the up-rate drifts from 0.506-0.533 at H = 5 to 0.529-0.572 at H = 120. That is sample drift, which climatology
    already carries. [L2]
- **Structure bias as a direction (E1 R10, fourth pass; exploratory, 1 of 108 cells):** Mincer-Zarnowitz slope on the
  H = 60 move −0.90 [−1.48, −0.31] on CME 1h, negative in 5 of 5 symbols; the bias hit rate was 0.430 against 0.537
  for always-up. A bias-coloured path would have pointed the wrong way more often than not there. [L2]
- **Machine learning:** E15 found no directional model passing on any of 12 datasets (0/12). [L2]
- **Touch and first passage** carry large calibrated skill, but per dataset they fail the bounds in 29 (L2) and 24
  (F3) of 136 cells (E17 T2 R10). [L2]

### H. Failure
- A touch probability shown as "chance the price goes up".
- A path coloured by structure bias and read as a forecast.
- A track record of the touch target quoted as evidence of trade profitability.

### I. Validation
E1 and E17 settled direction and path on pre-registered tests with Holm correction. The promotion rule for any
future drift component (E1 §11.9):
- Holm-corrected pooled DM on the holdout;
- a majority of symbols better;
- the same sign in WF-dev;
- a ≥ 2% MAE gain.

### J. APEX integration
- M20 shows T4 and T5.
- M17/M21 handle T2 and T3 (KB15).
- M23 records T6 as R. **REMOVED by R-106.**
- M18 direction is not used as a forecast, because no skill exists (C-14). INCLUDE-CORE for the firewall.

### K. Sources
[FS §1.1-§1.2]; [E17 A4, T1-T6, R10]; [E1 §4-§5, §11.9, R10]; [E15 D]; [ARCH §9.1, C-14, C-31]; Gneiting,
Balabdaoui & Raftery (2007).

---

## 3. The forward path: methods tested and why it is flat (spec §16, §16.3, §23.1)

### A. Concept
A forward path is a conditional point forecast of price at each k = 1 … H. The honest path is the one with the
smallest expected error out of sample. [L4]

### B. Foundation
- Conditional mean and median forecasting [EDU].
- Rolling regression, local linear trend (Kalman) and regime-conditioned drift are the candidate trend components;
  KB17 §6 covers the state-space form.
- The random-walk benchmark is the reference in forecast evaluation [EDU].

### C. Mechanism
- With no drift to find, any estimated drift μ̂ only adds error. If the future k-step move has variance k·σ² and the
  drift estimate has variance Var(μ̂) independent of it, the squared error of the forecast k·μ̂ is
  k·σ² + k²·Var(μ̂).
- The excess over the random walk grows linearly in k. That matches the measured pattern: rolling OLS extrapolation
  is 3% worse at H = 5 and 31-42% worse at H = 120 (E17 T5). [L2 for the identity; L4 for the attribution]

### D. Mathematics
- **Expected Path:** P^E_t(k) = C_t for k = 0 … H (F-36).
- It is not the rolling q50 of past moves: E1 §8.1 found that the trailing q50 carried the development period's
  rally (CME 1h q50 exceedance 0.41-0.43 at k = 120).

### E. Data
- E1: point forecasts, holdout, 99 pre-registered tests.
- E17 T5: PMAE ratio vs the random walk on TEST, 4 families × 8 H, 192 tests.
- [R8-S]: 93,418 CME 5m, 26,267 CME 1h and 78,371 BTC 1h origins at H = 60 (descriptive).

### F. Implementation
- One dotted polyline from the last confirmed bar to x0 + H: grey #8A8F98 when no scenario is live; the marker colour
  and width 3 while one is LIVE. R-106: OFF by default, and always grey, width 2, dotted (ARCH §9.1).
- Rebuilt only when its signature changes.
- No sloped "scenario bridge" in v1 (ARCH §9.1).

### G. Reliability — results
- **E1:** 0 of 99 tests beat zero drift. Regression, EMA momentum, target-bent and state-drift paths were measurably
  worse (E1 §11.1). [L2]
- **E17 T5:** 0 of 192 tests. No ratio is below 0.9975; the best is −0.25% (15m Kalman, CI [0.9929, 1.0017]) against a
  2% "meaningful" threshold. [L2]
- **Kalman local linear trend (E17 T5, R10):** the slope noise MLE is effectively zero on CME/NQ, a real optimum by
  profile likelihood. BTC 1h is the exception, with an interior slope noise and a moving slope. The Kalman path's
  deviation from the random walk comes from extrapolating the slope, not from the level offset. [L2]
- **Regime-conditioned drift:** no improvement (−0.15% to +0.8% raw). [L2]
- **Path shape given success [R8-S]:**
  - conditional on the move ending on the scenario side, the median path is linear in k/H (within ±0.054) and not
    √k-shaped (off by up to 0.26);
  - 50.0-59.1% of such paths went more than 1 ATR against the scenario first, and 26.3-38.7% more than 2 ATR. [L2]
- **The path is not an envelope:** the share of realised paths entirely inside the pointwise U3 band falls from
  0.54-0.59 at H = 5 to 0.17-0.27 at H = 120 (E17 T5). [L2]

### H. Failure
- **Any sloped line.** It encodes no measured information. At H = 60 it would overshoot typical targets: M_{H,g} ≈
  3.2-3.6 ATR against targets of 1.6-2.4 ATR (ARCH §9.1).
- **A q50 line.** It slopes with the window's drift while its label denies drift.
- **"The path stays inside."** Only 17-59% of paths do.

### I. Validation
Done (E1, E17). A future drift idea must pass the E1 §1.5 promotion rule (§2 I). Falsifier W2 (ARCH §23) reopens a
scenario bridge only on user request after seeing the product.

### J. APEX integration
- M20 Expected Path: INCLUDE-CORE.
- Scenario bridge, q50 line, regression, momentum or target-bent paths: EXCLUDE (ARCH §9.1, §18).

### K. Sources
[ARCH §9.1]; [MATH F-36]; [FS §2]; [E1 §8.1, §11.1]; [E17 T5, R10.3]; [atlas 12 §3.10, R8-S]; [KB17 §6].

---

## 4. The U3 cone: construction (spec §16 "prediction intervals, quantile forecasting")

### A. Concept
A prediction interval for the close k bars ahead. It is built from this chart's own past k-bar moves, measured in
origin-ATR units and taken only from origins in the same volatility tercile as now. [L2]

### B. Foundation
- **Empirical quantile prediction intervals** [EDU].
- **The Hazen rule** (type 5 of Hyndman & Fan 1996) [PR, search-verified in KB14].
- **Pinball loss** for quantiles (Koenker & Bassett 1978) [PR, search-verified].
- **The interval score** (Gneiting & Raftery 2007) [PR, search-verified].

### C. Mechanism
- **ATR at the origin** makes moves comparable across instruments and volatility levels.
- **Tercile conditioning** removes most of the bias that volatility mean reversion creates in an unconditional band:
  after quiet periods moves are larger in ATR units, after loud ones smaller (E1 §8.1; E17 T4). [L4]
- **Re-anchoring every bar** keeps the band centred on the current close and scaled by the current ATR. A fan frozen
  at the scenario origin goes stale after a shock (§8). [L4]

### D. Mathematics
- **Rings:** on every confirmed bar and each anchor k, with s = t − k, append z = (C_t − C_s)/A_s to R_{k,g_s}. Skip
  if A_s is invalid, g_s is na, or a HOLE lies in (s, t]. GAP windows are kept (F-37; FI-1).
- **Hazen quantile (F-38):** κ = p·n/100 − 0.5, linear between order statistics, clamped at the ends.
- **√k interpolation (F-39):** Q̃_k = Q̂_{k_a} + (Q̂_{k_b} − Q̂_{k_a})·(√k − √k_a)/(√k_b − √k_a). It is exact when the
  quantile grows like √k. When the true quantile grows like k^α, the interpolant over-states the width between anchors
  for α > 0.5 and under-states it for α < 0.5. The error is largest where the anchor ratio k_b/k_a is largest.
- **Drawn cone (F-40):** lower(k) = C_t + A_t·Q̃_{k,g_t}(10); upper(k) = C_t + A_t·Q̃_{k,g_t}(90).
- **Status:**
  - NORMAL at n_eff ≥ 25;
  - PROVISIONAL at 10-25;
  - U0 pooled fallback when the tercile ring is below 10 but the pooled count is not (AI-6);
  - NONE below 10;
  - caps to PROVISIONAL on 15m-30m with H > 20, and on EQIDX/ENERGY 5m-1h with H ≥ 40.

### E. Data
- E1 §8.1: U0-U4 band schemes at W = 2,000 on CME 5m, CME 1h and BTC 1h.
- E1 §8.3: the post-hoc window study (c = W/k).
- E17 T5: U0/U3/U4 by family and H.
- [R8-I]: 8,531 CME 5m, 1,442 CME 1h and 3,800 BTC 1h origins at H = 60, plus H = 120 (post hoc).

### F. Implementation
- The k = H anchor keeps a sorted mirror per tercile, giving an O(1) quantile every bar. The other anchors are
  sorted once on the last bar (A-19).
- Values come from `close[k]`, `atr14[k]` and `g[k]`, so no origin queue is needed (E14 P2).
- Hazen matches `array.percentile_linear_interpolation` within 1e-10 in PineTS. The built-in's rule is undocumented
  on TradingView (F-38).
- History needed in the current tercile: NORMAL ≈ 75·H + 500 + H bars (H = 60: ≈5,100), PROVISIONAL ≈ 30·H + 500 + H
  (H = 60: ≈2,400) (ARCH §9.2; EX-15).

### G. Reliability — results
- **Scheme comparison (E1 §8.1, W = 2,000):**
  - unconditional bands (U0, U1) mis-size by tercile, with a tercile spread of 13-27 pp at k = 60: 0.63-0.73 in low
    volatility, 0.85-0.89 in high;
  - U3 cuts the spread to 1-6 pp;
  - Gaussian ±1.28σ (U4) over-covers CME by up to 8 pp, because fat tails make it too wide;
  - no scheme passes all three pools, and the verdicts near ±5 pp are within sampling error (R10). [L2]
- **E17 T5 (TEST):** U3 passes the pooled ±5 / tercile ±8 pp rule at all 8 H on 1m, 5m and 1h, and on 15m only at
  H ≤ 20. Pooled terminal coverage at H = 60: 0.803 (1m), 0.801 (5m), 0.825 (15m), 0.777 (1h). [L2]
- **Interpolation on real data [R8-I] (post hoc, on data E1 had seen):**
  - with 8 anchors, max |Δcoverage| vs direct quantiles is 1.0 pp (CME 5m, H = 120, k = 10), with interval-score
    ratio ≤ 1.003;
  - with 6 anchors {H/6 … H}, it fails below the first anchor (+1.5 to +4.2 pp);
  - single-anchor √(k/H) scaling over-covers short k by up to +6.3 pp. [L2]
- **Interpolation, synthetic worst case (KB20-chk Part 3):** true quantile ∝ k^α with α from E17 B4's range, Gaussian
  coverage error at the worst k.

  | H | α = 0.39 | α = 0.60 | α = 0.70 | α = 0.77 | mean over non-anchor k (α = 0.77) |
  |---|---|---|---|---|---|
  | 20 | −0.27 pp (k = 2) | +0.36 | +0.83 | +1.22 | +0.30 pp |
  | 60 | −0.34 pp (k = 5) | +0.48 | +1.12 | +1.65 | +0.28 pp |
  | 120 | −0.86 pp (k = 7) | +1.19 | +2.72 | +3.97 | +0.48 pp |

  The worst k lies in the anchor gap with the largest ratio k_b/k_a: 1 → 3 at H = 20 (⌊20/6⌉ = 3 merges with the
  anchor 3), 3 → 10 at H = 60 (ratio 3.3) and 3 → 20 at H = 120 (ratio 6.7). That last gap is where [R8-I] found its
  real-data maximum (k = 10 at H = 120). At α = 0.7 the width error at k = 25 between anchors 20 and
  30 is +0.28%, matching MATH EX-14. [L2]

### H. Failure
- **A pointwise band read as a path envelope** (§3 G).
- **A thin tercile.** At NONE or PROVISIONAL, expected coverage is 0.68-0.79 (E1 §11.5).
- **Tercile lag after a shock.** The band under-covers for a while (§8 G).
- **The widest anchor gap.** A per-k error up to several pp at k ≈ 5-10 when α is far from 0.5, hidden in a pooled
  coverage number (§11 H).

### I. Validation
P6-F1 on D10, H ∈ {20, 60, 120}. Pass when |ĉ_interp − 0.80| ≤ 0.02 and |ĉ_interp − ĉ_anchor| ≤ 0.01 on the same
origins. A miss confined to the interpolation means drawing the anchors only (VP; AC-12). The mean errors of Part 3
(≤ 0.5 pp) suggest P6-F1 will pass on its pooled statistic even where single k values err by 1-4 pp (§15 Q2).

### J. APEX integration
- M20: U3 with tercile, Hazen and the 8 anchors, INCLUDE-CORE.
- √k interpolation: INCLUDE-CORE provisionally, pending P6-F1.
- U0: fallback only.
- U1 (√k from one anchor), U2 (time-of-day clock) and U4 (Gaussian): EXCLUDE (E1 §11.4).

### K. Sources
[ARCH §9.2, A-19]; [MATH F-37 to F-40, EX-13 to EX-15, AI-6]; [FS §3]; [E1 §8.1, §11.4-§11.5, R10]; [E17 T5, B4];
[atlas 12 §3.12-§3.13, R8-I]; [KB20-chk Part 3]; [KB14 §4]; Hyndman & Fan (1996); Koenker & Bassett (1978);
Gneiting & Raftery (2007).

---

## 5. Coverage: what the "80%" really is (spec §17.2 "display uncertainty honestly")

### A. Concept
Coverage is the share of future closes that land inside the band. A band labelled 80% should cover about 80% out of
sample: overall, in each volatility tercile, and on the instrument the user is looking at. [L2]

### B. Foundation
- **Order-statistic coverage:** for n exchangeable values, the interval between the i-th and j-th order statistics
  contains a new exchangeable value with probability (j − i)/(n + 1). This is the distribution-free basis of
  conformal-type prediction intervals [EDU].
- Unconditional and conditional coverage tests: Kupiec (1995) and Christoffersen (1998) [PR, search-verified in KB14].

### C. Mechanism
Three separate effects pull coverage below nominal:
1. **Finite reference sample.** Hazen's q10 and q90 sit at 1-based ranks 0.1n + 0.5 and 0.9n + 0.5, so they span
   0.8n order-statistic gaps out of n + 1. [L2]
2. **Overlapping origins.** Consecutive k-bar moves share k − 1 bars, so a ring of W origins holds only about c = W/k
   independent outcomes; finite-sample coverage follows c, not W (E1 §8.3; KB14 §5). [L2]
3. **Non-stationarity.** Volatility shifts, regime changes and instrument-specific behaviour the tercile does not
   capture. [L4]

Effects 1 and 2 are arithmetic and predictable. Effect 3 is what the self-check and VP-D4 are for.

### D. Mathematics
- E[coverage of Hazen [q10, q90] | n iid values] = 0.8n/(n + 1): 0.667 (n = 5), 0.727 (10), 0.769 (25), 0.776 (33),
  0.784 (50), 0.792 (100), 0.799 (1,000) (KB20-chk Part 1; KB14 §4 D).
- **Candidate correction [L5, untested]:** to make the expected coverage exactly 0.80, the levels would be
  p = 50 ± 40·(n + 1)/n with n the effective count (KB14 §15 Q1).

### E. Data
- KB20-chk Part 1: 200,000 replications per n, Gaussian and t(3).
- KB20-chk Part 2: one long path per process (Gaussian, t(3), GARCH-t5 with an RMA14 ATR), overlapping origins,
  trailing U0 window W = c·k, evaluations k bars apart.
- E1 §8.3: real holdout data, c ∈ {5, 10, 17, 25, 33, 50}.

### F. Implementation
- **Status thresholds count independent horizons:** n_eff = size(R_{H,g})/H ≥ 25 for NORMAL. The ring capacity
  W_g = 33·H gives c ≈ 33 per tercile at full history (E1 §11.4-§11.5).
- **Wording:** "80% of closes H bars ahead fell inside this range", a statement about this chart's past.
- **Tooltip caveat:** out-of-sample coverage ran as low as 0.69 on some CME markets (ARCH §9.2).

### G. Reliability — results
- **Finite sample (KB20-chk Part 1):** the Monte Carlo agrees with 0.8n/(n + 1) to within 0.5 pp for Gaussian and
  t(3) data at n ≥ 25. At n = 10 the empirical draws cover 0.749-0.760 against 0.727, because of interpolation
  between nearby order statistics. [L2]
- **Overlapping origins (KB20-chk Part 2):** coverage of a trailing band vs c = W/k:

  | c | synthetic, k = 20 (Gaussian / t3 / GARCH) | synthetic, k = 60 | iid n = c | E1 §8.3 real, U0c (k = 20 / 60 / 120) |
  |---|---|---|---|---|
  | 5 | 0.693 / 0.693 / 0.700 | 0.688-0.695 | 0.667 | 0.682-0.712 / 0.698-0.700 / 0.700-0.725 |
  | 10 | 0.748 / 0.744 / 0.743 | 0.745-0.747 | 0.727 | 0.742-0.751 / 0.752-0.759 / 0.751-0.761 |
  | 25 | 0.775 / 0.777 / 0.780 | 0.776-0.781 | 0.769 | 0.777-0.779 / 0.782-0.786 / 0.776-0.785 |
  | 33 | 0.784 / 0.781 / 0.791 | 0.778-0.787 | 0.776 | 0.783-0.788 / 0.783-0.785 / 0.779-0.780 |
  | 50 | 0.786 / 0.785 / 0.789 | 0.788-0.795 | 0.784 | 0.787-0.790 / 0.790-0.796 / 0.781-0.787 |

  Synthetic data with no volatility regime at all (Gaussian, t3) reproduce the real c-dependence to within about
  1-2 pp at every c. The GARCH process changes nothing material. [L2]
- **The residual at k = 120.** E1 reports 0.781-0.787 at c = 50 and attributes it to "past quantiles do not foresee
  future volatility shifts" (E1 §8.3). The finite-sample value at n = 50 is 0.784. The residual is therefore what an
  ideal stationary process produces, and no volatility-shift explanation is needed to account for its size (§13 D6).
  [L2 for the arithmetic; L4 for the attribution]
- **Not a data artefact:** BTC (no rolls) shows 0.781; repaired CME 5m shows 0.790 (0.788 with roll windows excluded)
  (E1 §8.3 R10). [L2]
- **Tercile conditioning works at large c:** U3c keeps every tercile within 0.76-0.83 for c ≥ 25, while U0c stays at
  0.61-0.89 for c ≥ 10 (E1 §8.3). [L2]
- **Per instrument, out of sample (E17 R10.5; descriptive, static DEV fits on short TEST windows):**
  - 49 of 136 dataset × H cells fail ±5/±8 pp;
  - every CME 5m set fails at H ≥ 40-60 (0.69-0.75 at H = 120, tercile minima 0.57);
  - YM 1h fails at every H (0.70-0.76), and ES 1h at H = 10-80 (0.69 at H = 40);
  - NQL 1h over-covers (0.85-0.86);
  - all five 1m datasets pass.

  This is effect 3, and it is larger than effects 1 and 2 on those markets. [L2]
- **Pooled passes are carried by a few datasets:** the pooled 5m pass rests on NQL 5m and the pooled 1h pass on BTC 1h
  (E17 T5 R10). [L2]

### H. Failure
- An "80%" label on a band whose expected coverage at its own n_eff is 0.73-0.77 (PROVISIONAL).
- Pooled calibration quoted as if it held per instrument.
- A per-tercile band right after a shock (§8).
- CME 5m-1h at H ≥ 40, which is why those cones are capped at PROVISIONAL with no coverage claim.

### I. Validation
- VP-D4: live ĉ per dataset, H ∈ {20, 60, 120}, tercile, NORMAL vs PROVISIONAL, with Wilson intervals on n_eff;
  capped cones reported as their own group (DEV-16).
- W5 / AC-13: ĉ < 0.74 at n_eff ≥ 25 on fresh data → relabel "≈ x% observed" or widen by a documented factor.
- The finite-sample widening of §5 D is a separate hypothesis that needs its own pre-registration (§15 Q1).

### J. APEX integration
M20 status, caps and wording: INCLUDE-CORE. A finite-sample correction of the quantile levels: RESEARCH-ONLY. A
volatility-shock widening: OPTIONAL-OFF in the ledger, not in ARCH (FS §3.9, FI-4).

### K. Sources
[ARCH §9.2, §6.3]; [MATH F-40]; [FS §3.9]; [E1 §8.3, §11.4-§11.5, R10]; [E17 T5, R10.5]; [VP VP-D4, DEV-16, AC-13];
[KB14 §4-§5, §15 Q1]; [KB20-chk Parts 1-2]; Kupiec (1995); Christoffersen (1998).

---

## 6. Magnitude: the typical H-bar move (spec §16.2 "magnitude target")

### A. Concept
How far price typically travels in H bars, regardless of direction, in ATR units. It sizes the cone, sets the scale
for cost checks, and tells the user whether a target is near or far relative to normal movement. [L2]

### B. Foundation
For a symmetric distribution, the median of abs(z) equals q75(z) [EDU]. Under a driftless Brownian model the median
abs move is Φ⁻¹(0.75)·σ₁·√H = 0.42156·√H ATR (MATH EX-01).

### C. Mechanism
- **Short H:** at H = 5, ATR_t already sets the scale, so tercile conditioning adds little.
- **Long H:** volatility mean-reverts, so a low-volatility origin realises a larger move in ATR_t units than a
  high-volatility origin. Conditioning pays at long H (E17 T4).
- **Growth exponent:** if moves grow faster than √H on average (α > 0.5), a √H model under-states long-H magnitude and
  over-states short-H magnitude. [L4]

### D. Mathematics
- M_{H,g} = median abs(z) over R_{H,g} (Hazen at 50% of abs values); EM_H = A_t·M_{H,g_t} (F-41).
- **Fallback** while n_eff < 10: EM_H = A_t·0.42156·√H, labelled "model".
- **Arithmetic on E17 T4's reported medians (done here, range midpoints):** 0.85 ATR at H = 5, 3.45 at H = 60, 5.1 at
  H = 120. These imply a pooled growth exponent ln(3.45/0.85)/ln 12 = 0.564 for 5 → 60 and ln(5.1/3.45)/ln 2 = 0.564
  for 60 → 120.

  | H | Brownian fallback | E17 T4 measured | fallback vs measured |
  |---|---|---|---|
  | 5 | 0.943 | 0.79-0.91 | +4% to +19% too large |
  | 60 | 3.265 | 3.3-3.6 | −1% to −9% |
  | 120 | 4.618 | 4.8-5.4 | −4% to −14% too small |

### E. Data
- E17 T4: pinball skill vs per-H unconditional quantiles, 4 families × 8 H.
- E17 B4: α per dataset and tercile.
- [R8-S]: median abs(z_60) 3.56 / 3.61 / 3.18 ATR (CME 5m / CME 1h / BTC).

### F. Implementation
- O(log W) selection from the sorted mirror of z: the order statistics of abs(z) are a merge of the reversed
  negative part and the positive part (F-41).
- EM_H feeds CMR and the horizon cost check in M22 (ARCH §9.3, §11). **REMOVED by R-106.**
- The fallback cannot decide a marker (FS §3.7).

### G. Reliability — results
- **Vol conditioning (E17 T4):** pinball skill ≥ 0.02 only at H ≥ 40 on 1h (G2/G3) and 15m (G3). There is no
  meaningful skill on 1m at any H. The prior expectation that conditioning matters most at short H was falsified.
  [L2]
- **Tercile spread grows with H:** NQL 5m [q10, q90] at H = 120 is [−17.3, +20.5] ATR in the low tercile against
  [−6.0, +6.7] in the high tercile (E17 B4). [L2]
- **Brownian transfer** (G1) is worse than per-H quantiles in 29 of 32 cells and never demonstrably better (E17 T4
  R10). [L2]
- **The scenario side carries no magnitude information:** the conditional median given the scenario side equals the
  unconditional median of abs(z) to within 0.01 ATR [R8-S]. [L2]

### H. Failure
- The fallback at short H over-states the typical move. A cost check fed by it is then lenient at H = 5.
- At long H in a low tercile it under-states the move.
- A single α hard-coded for all instruments (α ranges over 0.39-0.77).
- **CME 1h.** On two CME 1h sets the touch-implied scale σ₁* at d = 2 is 0.71-0.83 for H ≥ 20, against the
  fallback's σ₁ = 0.625. The excess sits on origins at 00-11 UTC, where forward true range is 1.10-1.24 × ATR14 (a
  clock lag of the ATR) [QM1; AG05 §3 C, G]. [L2] [R8-S]'s CME 1h median abs(z_60) of 3.61 ATR implies a Brownian
  scale of 3.61/(0.67449·√60) = 0.69 (arithmetic here), which agrees. So on CME 1h at H ≥ 20 the fallback
  under-states the typical move by roughly 9-25% (0.625/0.69 to 0.625/0.83). This assumes the touch-implied scale is
  also the scale of the terminal move, which QM1's reflection ratio of 0.96-1.11 at d ≤ 3 supports. [L4] The
  fallback is used only while n_eff < 10, is labelled "model", and cannot decide a marker (FS §3.7).

### I. Validation
E17 T4 per family. No live test of EM_H exists beyond the cone's own coverage. QM1 measures the scale of the
touch formula, not EM_H itself.

### J. APEX integration
M20 EM_H, INCLUDE-CORE; it feeds M22 (**REMOVED by R-106**). The fallback is INCLUDE-CORE as a labelled "model" readout only.

### K. Sources
[MATH F-41, EX-01]; [ARCH §9.3]; [FS §3.7, §6.2]; [E17 T4, B4, R10]; [atlas 12 R8-S]; [QM1]; [AG05 §3].

---

## 7. Horizon identity and transfer danger (spec §16.1)

### A. Concept
Every forecast is a function of its horizon. A model fitted at one H does not describe another H, even after
rescaling. [L2]

### B. Foundation
Spec §16.1: "Never transfer a 5-bar calibration result to a 60-bar prediction."

### C. Mechanism
- Touch base rates rise steeply with H (0.20 → 0.64 from H = 5 to 60), so a fixed surface is badly off in level.
- Band widths grow like H^α with α ≠ 0.5, and their tercile structure changes with H through volatility mean
  reversion, so √H rescaling fixes neither. [L2]

### D. Mathematics
Transfer error (E17 B2, fit at H = 5, apply at H = 60, TEST):

| Target | ECE 5 → 60 | ECE native 60 | BSS 5 → 60 | BSS native 60 |
|---|---|---|---|---|
| L2 touch (four families) | 0.419-0.448 | 0.005-0.025 | −0.649 to −0.762 | +0.128 to +0.159 |
| F3 first passage | 0.290-0.316 | 0.007-0.017 | −0.179 to −0.260 | +0.166 to +0.205 |
| D6 direction | 0.020-0.029 | 0.008-0.040 | ≈ 0 | ≈ 0 |

- L2's ECE on 1m grows monotonically with the evaluation horizon: 0.10 (H = 10), 0.23 (20), 0.42 (60), 0.52 (120).
- Bands: the 5-bar band at 60 bars covers 0.28-0.30. √(60/5)-rescaled, it covers 0.707-0.779, with terciles down to
  0.58 (15m).

### E. Data
E17 B2: 4 families; full 8 × 8 transfer matrices in `results_test.json`.

### F. Implementation
- Every ring, prior cell, gate, record and Draw Score ring is keyed by the selected H. Changing H recomputes the chart
  from history, so no state crosses horizons (ARCH §9.4; FS §6.1).
- Within one H, the cone never scales the k = H quantiles by √(k/H) (§4).

### G. Reliability — results
- E17 B2's danger is demonstrated for every target with skill; direction has nothing to lose (ECE changes by −0.020
  to +0.014). [L2]
- **Ranking power falls with H:** L2 AUC from 0.78-0.83 (H = 5) to 0.69-0.73 (H = 120), because far pools become
  reachable (E17 T2). [L2]
- **The A7 default H** is the shortest usable H, because BSS against climatology falls as the base rate rises. The
  default is a convention, not a quality ranking (E17 B4). [L4]

### H. Failure
- A quoted offline record re-labelled to the chart's H; every record prints its own H (ARCH §12.7).
- ETA50 reads p₀ at grid H′ ≠ H. That is allowed only as a K3 "model, unconditional" readout.
- A K4 label carried across an H change. This is impossible by construction, because recomputation empties every
  block.

### I. Validation
FS §6.2 lists every cross-horizon shortcut with its rule. Static review in the build plan; P6 tests run per H.

### J. APEX integration
M20, M21 and M17 are keyed by H: INCLUDE-CORE. Any cross-H table: EXCLUDE.

### K. Sources
[ARCH §9.4, §12.7]; [FS §6.1-§6.4]; [E17 B2, T2, B4]; [atlas 12 R8-I].

---

## 8. Scenario lifecycle and invalidation (spec §16.4)

**R-106:** ARCH §9.5 is REMOVED (no marker, so no scenario, stop line, outcome tag or shock-window marker block).
The E17 B3 results in G stand as research; the F table and the J rows are kept for the record.

### A. Concept
A scenario has a defining condition. Once that condition has clearly failed, the scenario must stop being shown as
live. The question is which events count as failure and which are merely news. [L3 for the boundary touch]

### B. Foundation
Spec §16.4 lists candidate invalidators: a confirmed structural break against the scenario, an opposing liquidity
sweep with displacement, a volatility shock, a regime change, and loss of directional persistence. E17 B3 tested each
as a withdraw rule with a landmark design, which avoids conditioning on the future.

### C. Mechanism
- **Withdrawal vs geometry.** After a structure break or a sweep, the target is often farther away in current-ATR
  units. A geometry-only surface recomputed from the current distance already predicts the lower reach. A withdraw
  rule would add value only if it carried information beyond geometry. [L4]
- **Re-anchoring.** A cone anchored at the scenario origin becomes wrong after a large move. One anchored at the
  current bar does not. [L2]

### D. Mathematics
Landmark j = H/4. The population is scenarios with the target still untouched at the landmark. Two tests:
- **Excess reach:** reach when the rule fired minus reach when it did not, beyond what the geometry at the landmark
  predicts.
- **Re-anchor test:** coverage of the origin-anchored cone vs the landmark-anchored cone.

### E. Data
E17 B3 TEST, 4 families, H ∈ {20, 60, 120}, rules I1-I4 (I5 exploratory).

### F. Implementation
ARCH §9.5:

| Event | What happens |
|---|---|
| Stop touched (a gap through I counts) | "✕" tag; the path turns grey and dashed for ⌈H/6⌉ bars |
| Target traded through by one tick | "✓" |
| H bars elapsed | "EXP" |
| Opposite marker | "↺" |
| Structure break, opposing sweep, shock, regime change | no withdrawal; a reason code only |

New markers are blocked for ⌈H/4⌉ bars after TR ≥ 3·A[1] (N6).

### G. Reliability — results
- **Withdraw tests (E17 B3):**
  - excess reach is significant in 1 of 48 tests (15m, H = 120, I2) and in 0 of 16 at H = 60;
  - scenario-signed return is significant in 0 of 48;
  - no rule justifies withdrawal on TEST. [L2]
- **Raw reach is lower after I1/I2/I3 fire (−5 to −15 pp)**, but the landmark geometry explains it. R10 tempers
  "fully explains": I3 (vol shock) is negative at H = 120 in three families with unadjusted CIs excluding 0, none
  surviving Holm. On WF-dev, I3 passed in 15m and 1h at H = 60 and did not replicate on TEST. [L2]
- **Re-anchoring (E17 B3):** after I1/I2/I3, the origin-anchored cone under-covers by 10-25 pp at H = 60 (15-42 pp at
  H = 20); re-anchored at the landmark it covers 0.74-0.81. After a vol shock even the re-anchored cone under-covers
  vs not-fired scenarios: −11 pp on 15m and −3 pp on 5m at H = 60; −17 / −9 / −6 / −1 pp at H = 20 (descriptive). The
  tercile lags a shock. [L2]
- **Practical cost of a structure rule:** I1 fires on 15% of pending scenarios within 5 bars and on 72-76% within 30
  bars. Loss of persistence (I5) fires on 93-95% within 30 bars. [L2]
- **Why path-following invalidation is wrong:** 50-59% of scenarios that ended on their side went more than 1 ATR
  against it first [R8-S]. A rule that withdraws on adverse movement would have withdrawn most eventual successes. [L2]

### H. Failure
- Withdrawal on any of I1-I4 blanks most scenarios with no information gain.
- A frozen fan after a shock (−10 to −25 pp).
- The first bars after a shock, where even the re-anchored cone runs narrow (descriptive).

### I. Validation
- Done: E17 B3 (pre-registered, landmark).
- Open:
  - shock widening (FS §3.9; FI-4) needs a pre-registered follow-up;
  - I3 at H = 120 leans negative and needs fresh data (§15 Q4).

### J. APEX integration
- M20/M23/M25 lifecycle: boundary touch only, re-anchor every bar, reason codes for I1-I4: INCLUDE-CORE (C-09).
  **REMOVED by R-106** except the cone's re-anchoring every bar (M20).
- Withdraw rules on I1-I5: EXCLUDE.
- Shock block of new markers: INCLUDE-CORE (N6). **REMOVED by R-106.**

### K. Sources
[ARCH §9.5]; [FS §5]; [E17 B3, B4 invalidation rules, R10]; [atlas 12 §3.14, R8-S]; spec §16.4.

---

## 9. The live coverage self-check and what it can detect (spec §17.2)

### A. Concept
The chart keeps its own ledger of past cones at k = H and reports what share of closes landed inside. It is the
user's only per-chart evidence of calibration. [L2]

### B. Foundation
- Wilson score interval on an effective count [EDU; KB14 §6].
- Binomial coverage tests (Kupiec 1995) [PR, search-verified in KB14].

### C. Mechanism
- Origins are taken every S bars and scored H bars later. Origins within H of each other share outcomes, so the
  effective count is count·S/H.
- With 25 effective horizons, the binomial noise is wide. Only gross miscalibration is distinguishable from 0.80.
  [L2]

### D. Mathematics
- S = max(1, ⌊H/12⌉).
- Ring of ⌈25·H/S⌉ origins. It is rounded up: at H = 40, S = 3, rounding to nearest gives n_eff 24.975, and the
  readout would never leave "calibrating" (FI-2).
- ĉ = mean(1{q10 ≤ z ≤ q90}), with a Wilson 95% interval on n_eff = count·S/H (F-42).
- Detection limits (KB20-chk Part 4): at n_eff = 25, 0.80 is excluded only if ĉ ≤ 0.6432 or ĉ ≥ 0.9568. EX-29:
  ĉ = 0.770 gives [0.576, 0.892].

  | n_eff | Wilson interval when ĉ = 0.80 |
  |---|---|
  | 25 | [0.609, 0.911] |
  | 50 | [0.670, 0.888] |
  | 100 | [0.711, 0.867] |
  | 400 | [0.758, 0.836] |

### E. Data
Live, per chart. Synthetic arithmetic only (Part 4).

### F. Implementation
- Strides keyed on τ (calendar time), never `bar_index`, so two charts score the same origins.
- Origins issued in U0 or NONE are not scored (FI-13).
- Detailed shows "range check: 77% [58-89%] inside the 80% band (last 25 horizons)" once n_eff ≥ 25, else
  "calibrating". The tooltip states the detection limit.

### G. Reliability — results
- **Blind zone:** the per-instrument shortfalls of E17 R10.5 (0.69-0.75 on CME 5m beyond 40 bars) lie inside the
  [0.643, 0.957] region at n_eff 25. A reading near 80% therefore does not confirm calibration (FS §4.2). [L2]
- To exclude 0.80 for a true coverage of 0.75, ĉ would have to fall well outside its sampling spread. Even at
  n_eff 400 the interval around 0.80 is ±4 pp, so a 5 pp shortfall is detectable only with several hundred
  effective horizons: years of 1h data at H = 60. [L2]

### H. Failure
- The readout taken as certification.
- Misses that cluster in time (after shocks) behave differently from independent misses. Nothing tests clustering
  (§11).

### I. Validation
VP-D4 runs the same statistic offline per dataset with pooled power. The on-chart readout is not a pass/fail rule.

### J. APEX integration
M20 self-check (R · L2): INCLUDE-CORE as a readout. No automatic rule acts on it (falsifier W5 is a Phase 6 decision
on pooled data).

### K. Sources
[MATH F-42, EX-29]; [ARCH §9.3]; [FS §4.1-§4.2, FI-2, FI-13]; [E17 R10.5]; [KB14 §6]; [KB20-chk Part 4]; Kupiec
(1995).

---

## 10. The Forecast Quality Score (spec §33 "forecast score")

### A. Concept
A 0-100 heuristic summary of how much the current cone can be trusted. It is built from sample size, recent
coverage, data quality and regime stability. [L4]

### B. Foundation
The spec asks for a forecast score. E1 §11.7 requires it to be built from n_eff and live coverage, never from
directional agreement, because no directional skill exists.

### C. Mechanism
Each factor is in [0, 1] and they multiply, so any one weak factor pulls the score down. Coverage is shrunk toward
nominal with 25 pseudo-horizons, so a thin ring cannot swing the score. [L4]

### D. Mathematics
FQS = 100·Q_n·Q_cov·Q_data·Q_reg (F-43):
- Q_n = min(1, n_eff,cone/25), with n_eff,cone = size(R_{H,g_t})/H;
- ĉ_s = (n_eff,cov·ĉ + 25·0.80)/(n_eff,cov + 25), with n_eff,cov = count·S/H (a different sample from Q_n's; FI-3);
- Q_cov = max(0, 1 − abs(ĉ_s − 0.80)/0.10);
- Q_data = 1 − (share of the last H bars with an integrity flag);
- Q_reg = 1 if the tercile has been unchanged for ≥ ⌈H/6⌉ bars, else 0.8.

EX-22: n_eff 14, ĉ 0.77 → ĉ_s 0.7892, Q_n 0.56, Q_cov 0.892, FQS 50.0.

### E. Data
None. FQS has no validation sample.

### F. Implementation
"forecast quality 50 (score)" in the Detailed tooltip and Debug; never "%", never on markers. It gates nothing.

### G. Reliability — results
- Unvalidated: no test shows that FQS ranks future coverage error. Atlas 12's F10 test is not in ARCH §19.2 (FI-15).
  [L4]
- **Q_cov reacts to noise more than to miscalibration (KB20-chk Part 5).** With the shrinkage, ĉ_s − 0.80 =
  (n/(n + 25))·(ĉ − 0.80), so at the chart's n_eff,cov = 25 Q_cov halves when ĉ is 10 pp from nominal and reaches 0 at
  20 pp. The self-check's Wilson interval needs about 16 pp to exclude 0.80 (§9). Under an exact binomial on 25
  independent horizons (an approximation for overlapping origins):

  | True coverage | mean Q_cov | P(Q_cov ≤ 0.5) | P(Wilson interval excludes 0.80) |
  |---|---|---|---|
  | 0.80 (calibrated) | 0.688 | 0.207 | 0.074 |
  | 0.75 | 0.619 | 0.306 | 0.156 |
  | 0.72 | 0.540 | 0.415 | 0.249 |
  | 0.70 | 0.480 | 0.497 | 0.325 |

  So about one calibrated chart in five shows its FQS at least halved by the coverage factor alone, and the mean factor
  separates a calibrated chart from one at 0.72 (the CME 5m shortfall) by only 0.15. The factor is not useless (it
  does fall with the true coverage), but it does not mean "this cone is miscalibrated". Offline, at n_eff 100, the
  same rule halves 10% of calibrated and 63% of 0.72 charts. [L2 for the arithmetic; L4 for the reading]

### H. Failure
- Read as a probability or as an accuracy.
- Compared across instruments as a quality ranking.
- A low FQS read as evidence of miscalibration: at n_eff,cov = 25 the coverage factor alone halves it on about 20% of
  calibrated charts (G).

### I. Validation
Atlas 12 F10 (FQS vs future coverage error, rank correlation) is pre-registered but not adopted (§15 Q5).

### J. APEX integration
M20/M26, K1, INCLUDE-CORE as a tooltip readout only.

### K. Sources
[MATH F-43, EX-22]; [ARCH §9.3, C-29]; [FS §4.3, FI-3, FI-15]; [E1 §11.7]; [atlas 12 F10].

---

## 11. Forecast evaluation: metrics and acceptance tests (spec §28.4)

### A. Concept
A forecasting component ships only when it beats the reference out of sample by a pre-registered margin, under a
test that respects the overlap of multi-step forecasts. [L2]

### B. Foundation
- **Point forecasts:** MAE and RMSE against the random walk; Diebold & Mariano (1995) for comparing losses [PR,
  study-verified]; HAC variance for h-step overlaps (KB16 §11; KB14 §8).
- **Quantiles and intervals:**
  - pinball loss (Koenker & Bassett 1978) [PR, search-verified];
  - the interval score (Gneiting & Raftery 2007) [PR, search-verified];
  - unconditional and independence coverage tests: Kupiec (1995); Christoffersen (1998) [PR, search-verified in KB14].
- **Distributions:**
  - CRPS (Matheson & Winkler 1976) [PR, search-verified];
  - the probability integral transform for density forecasts (Diebold, Gunther & Tay 1998) [PR, search-verified];
  - calibration and sharpness (Gneiting, Balabdaoui & Raftery 2007) [PR, search-verified].

### C. Mechanism
- **Overlap.** k-step errors from adjacent origins overlap, so naive standard errors are too small by about √h. DM
  needs a HAC variance with an adequate kernel. [L2]
- **Coverage vs sharpness.** Coverage alone rewards wide bands. The interval score and pinball loss penalise width and
  misses together. [L2]
- **Independence of misses.** A band can have the right average coverage while its misses cluster after shocks. That
  is what Christoffersen's independence test detects. [L2]

### D. Mathematics
- **Interval score at level 1 − α:** IS = (u − l) + (2/α)·(l − y)·1{y < l} + (2/α)·(y − u)·1{y > u}.
- **Pinball loss at τ:** ρ_τ(y − q) = (y − q)·(τ − 1{y < q}).
- **CRPS:** CRPS(F, y) = ∫(F(x) − 1{y ≤ x})² dx = the integral over τ of twice the pinball loss.
- **DM statistic:** mean loss differential over its HAC standard error. For h > 1 the uniform kernel holds size
  (0.0525 at h = 5) where the Bartlett default does not (0.102) (E5 T7d; KB14 §8).

### E. Data
E1 (holdout), E17 (TEST + WF-dev), D10 (P6-F1), D1-D4 (VP-D4).

### F. Implementation
`apexstats` (E5) implements DM/HAC, block bootstrap, coverage and interval score. Missing: pinball as a library test,
CRPS, Kupiec, Christoffersen, SPA (KB14 §11, §15 Q7).

### G. Reliability — results
- **What decided the current design:**
  - E1 and E17 used PMAE ratios with Holm-corrected DM tests (paths);
  - terminal and path-mean coverage with the ±5/±8 pp rule (bands);
  - pinball skill (magnitude);
  - interval scores reported beside coverage (E1 §8.1: 21.29-27.64 ATR at k = 60). [L2]
- **Interval score and coverage can disagree:** U4 (Gaussian) has the best interval score on BTC (25.78) while
  over-covering CME; U3 is not the interval-score winner on every pool. Coverage per tercile was the pre-registered
  criterion (E1 §8.1). [L2]
- **No test of clustering of cone misses exists.** The descriptive shock results (§8 G) suggest misses do cluster
  after shocks. [L4]

### H. Failure
- A coverage-only acceptance that rewards wide bands.
- A DM test with the Bartlett kernel at h > 1 (size 0.10).
- One pooled coverage number hiding per-k interpolation errors (§4 H) or per-instrument shortfalls (§5 G).

### I. Validation
- P6-F1 (interpolation), VP-D4 / W5 / AC-13 (coverage), VP-D1 and VP-D8 (other descriptive checks with pass rules).
- Any change to the path or band needs DM/HAC acceptance on the E1 harness (§2 I).

### J. APEX integration
Offline only, INCLUDE-CORE in the validation plan. Nothing in this section runs on the chart except the self-check
(§9).

### K. Sources
[E1 §1.4-§1.5, §8.1]; [E5 T7d, "not covered"]; [E17 A7, T4-T5]; [VP P6-F1, VP-D4, AC-12, AC-13]; [KB14 §8, §11];
[KB16 §11]; [KB32 §5]; Diebold & Mariano (1995); Koenker & Bassett (1978); Gneiting & Raftery (2007); Kupiec (1995);
Christoffersen (1998); Matheson & Winkler (1976); Diebold, Gunther & Tay (1998); Gneiting, Balabdaoui & Raftery
(2007).

---

## 12. Conclusions

| Tool | Verdict | Where |
|---|---|---|
| Flat Expected Path at the last close; colour = live qualified state (R-106: OFF by default, always grey) | INCLUDE-CORE | M20, M25 |
| U3 cone: per-k rings by tercile, Hazen, 8 anchors, re-anchored every bar, status/caps | INCLUDE-CORE | M20 |
| √k interpolation between anchors | INCLUDE-CORE pending P6-F1 (fallback: anchors only) | M20 |
| EM_H with its labelled Brownian fallback | INCLUDE-CORE | M20 (→ M22 REMOVED by R-106) |
| Horizon identity (everything keyed by H) | INCLUDE-CORE | M17, M20, M21 |
| Boundary-touch invalidation; reason codes for I1-I4; shock block | INCLUDE-CORE; **REMOVED by R-106** | M20, M23, M25 |
| Live coverage self-check | INCLUDE-CORE as a readout | M20 |
| FQS | K1 readout, unvalidated | M20, M26 |
| Finite-sample widening of quantile levels; shock widening of the cone | RESEARCH-ONLY | M20 candidates |
| Sloped or bias-coloured paths; q50 line; regression, momentum, Kalman-trend paths; single-anchor √(k/H) scaling; U1/U2/U4 bands; frozen fans; withdraw rules on I1-I5; cross-H tables | EXCLUDE | — |

---

## 13. Definition differences (which governs)

| # | Topic | Atlas / experiments say | ARCH / MATH / FS say | Governs |
|---|---|---|---|---|
| D1 | The forward path | Atlas 12 §0, §3.10: a Scenario Path, linear in k, ending at the conditional median move, coloured by the bias state. E1 §11.2: colour the cone by bias state | A flat path at the last close; colour = the live qualified state; no scenario bridge (C-31) | ARCH §9.1. E1's own R10 fourth pass found the bias colour pointing the wrong way on CME 1h |
| D2 | Invalidation | Atlas 12 §3.14 and spec §16.4 examples: withdraw on a confirmed structural break or a statistical range break | Boundary touch only; re-anchor; reason codes for I1-I4 (C-09) | ARCH §9.5 on E17 B3 (0 of 16 at H = 60). Spec §16.4 is met: "clearly failed" means the boundary touch |
| D3 | Coverage effective count | Atlas 12 §3.18: n_eff = count·min(1, S/k) | n_eff = count·S/H at k = H (F-42) | ARCH. The two coincide at k = H, the only k scored |
| D4 | FQS coverage term | Atlas 12: Q_cov from raw ĉ | ĉ shrunk toward 0.80 with 25 pseudo-horizons (F-43, FI-3) | ARCH/MATH |
| D5 | U0 fallback trigger | ARCH §9.2: "tercile WARMUP" | MATH AI-6: when the current tercile's ring is below 10 but the pooled count is not (ARCH's trigger cannot fire, because appends need a valid g) | MATH, as the spec-fill implementing ARCH |
| D6 | Cause of the residual 1-2 pp under-coverage | E1 §8.3: "past quantiles do not foresee future volatility shifts" | Not addressed (FS §3.9 lists it as a known limit) | Neither governs a rule. [KB20-chk Parts 1-2] show the finite-sample effect alone, 0.8n/(n+1) at n ≈ c, reproduces E1's c-dependence and the k = 120 residual (0.784 at c = 50 vs 0.781-0.787 observed). Volatility shifts are not needed to explain the residual, though they do explain the per-instrument failures (§5 G). KB14 §13 D4 records the same difference |
| D7 | √H in magnitude | MATH §A1: no √H scaling is assumed anywhere | The EM_H fallback uses 0.42156·√H | ARCH/MATH. No contradiction in a rule: the fallback is labelled "model", applies only at n_eff < 10, and cannot decide a marker. §6 D quantifies its error (+4-19% at H = 5, −4-14% at H = 120) |
| D8 | Quantile routine | E1 §11.4: `array.percentile_linear_interpolation` | Hazen (F-38), with parity to the built-in within 1e-10 in PineTS | MATH. The built-in's rule is undocumented, so the engine states its own |

---

## 14. Red-team notes (what could make this document wrong)

- **KB20-chk Part 2 uses synthetic paths.** It shows the finite-sample mechanism is sufficient, not that real
  volatility shifts contribute nothing. On the instruments that fail out of sample (CME 5m at long H, YM/ES 1h), the
  shortfall exceeds the finite-sample value, and something else is at work.
- **Part 3 assumes a pure power law in k.** Real quantile curves need not be power laws inside an anchor gap. [R8-I]'s
  real-data maximum (1.0 pp) is the better guide, and it is post hoc.
- **The magnitude exponent (§6 D) uses range midpoints** of E17 T4's pooled medians. It is a summary, not a fit.
- **E17's per-dataset coverage failures** come from static DEV-fitted bands on short TEST windows (about one month on
  CME 1m/5m). APEX's trailing window is untested per instrument.
- **Interpretive claims are L4:** for example, that the FQS coverage factor "does not mean this cone is
  miscalibrated" (§10 G). The arithmetic behind them is L2.
- **KB20-chk Part 5 treats the 25 effective horizons as independent binomial trials.** The scored origins overlap, so
  the real sampling spread of ĉ at n_eff,cov = 25 may differ from the binomial; the direction of the finding (Q_cov
  is noisier than the Wilson readout) does not depend on that.

---

## 15. Open questions

| # | Question | Why it matters | How to settle |
|---|---|---|---|
| Q1 | Should the quantile levels be widened by the finite-sample factor (p = 50 ± 40·(n_eff + 1)/n_eff)? | It would remove most of the 1-3 pp under-coverage at NORMAL/PROVISIONAL status | Pre-register on D10 with fresh-period data; ĉ at k = H with and without (KB14 §15 Q1) |
| Q2 | Does P6-F1's pooled statistic hide per-k interpolation errors? | A 1-4 pp error at k ≈ 5-10 averages to ≤ 0.5 pp | Report ĉ_interp per k in P6-F1; add an anchor between 3 and ⌊H/6⌉ at H ≥ 60 if a single k misses by > 2 pp |
| Q3 | Why do CME 5m-1h cones under-cover at long H out of sample? | The CME cap rests on it | VP-D4 on fresh data per root and TF; compare trailing-window vs DEV-fitted bands |
| Q4 | Should the cone widen after a volatility shock, and does I3 carry withdraw information at H = 120? | Descriptive under-coverage of up to −17 pp at H = 20; I3 leans negative | A pre-registered follow-up on fresh data (FI-4; E17 B4 rule 4) |
| Q5 | Does FQS rank future coverage error? | It is a displayed score with no validation, and its coverage factor halves it on ~20% of calibrated charts (§10 G) | Atlas 12 F10: rank correlation of FQS with future abs(ĉ − 0.80) |
| Q6 | Do cone misses cluster? | Average coverage can be right while misses bunch after shocks | Christoffersen's independence test on VP-D4 ledgers (needs the library addition, KB14 §15 Q7) |
| Q7 | Would CRPS or a full PIT check change any band verdict? | Coverage at two quantiles ignores the rest of the distribution | Add CRPS and PIT histograms to the E1 harness; re-score U0-U4 |

---

## 16. Sources

**Peer-reviewed, search-verified in this session** (generic bibliographic queries only):
- Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the
  American Statistical Association* 102(477), 359-378. [PR, search-verified]
- Gneiting, T., Balabdaoui, F. & Raftery, A. E. (2007). Probabilistic forecasts, calibration and sharpness. *Journal
  of the Royal Statistical Society Series B* 69(2), 243-268. [PR, search-verified]
- Koenker, R. & Bassett, G. (1978). Regression quantiles. *Econometrica* 46(1), 33-50. [PR, search-verified]
- Matheson, J. E. & Winkler, R. L. (1976). Scoring rules for continuous probability distributions. *Management
  Science* 22(10), 1087-1096. [PR, search-verified]
- Diebold, F. X., Gunther, T. A. & Tay, A. S. (1998). Evaluating density forecasts, with applications to financial
  risk management. *International Economic Review* 39(4), 863-883. [PR, search-verified]

**Peer-reviewed, search-verified in KB14** (same session): Hyndman & Fan (1996), *The American Statistician* 50(4),
361-365; Kupiec (1995), *The Journal of Derivatives* 3(2), 73-84 (doi:10.3905/jod.1995.407942; publisher page
opened by the CR-6 pass, 2026-12-17); Christoffersen (1998), *International Economic Review* 39, 841-862.

**Peer-reviewed, verified by the studies:** Diebold, F. X. & Mariano, R. S. (1995). Comparing predictive accuracy.
*Journal of Business & Economic Statistics* 13(3), 253-263. [PR, study-verified; volume, issue and pages read on the
publisher's page by the CR-6 pass, 2026-12-17]

**Peer-reviewed, search-verified on 2026-12-16** (generic bibliographic query): Gneiting, T. & Katzfuss, M. (2014).
Probabilistic forecasting. *Annual Review of Statistics and Its Application* 1, 125-151. [PR, search-verified; cited
as framing only]

**Educational:** order-statistic coverage of empirical prediction intervals; the random-walk benchmark.

**Official documentation:** Pine Script v6 reference: `array.percentile_linear_interpolation`, `ta.percentrank`
[DOC, atlas-verified via the local mirror].

**Practitioner hypotheses:** none relied on. The spec §16.4 invalidators were tested as hypotheses (E17 B3), not
assumed.

**Project sources:**
- Atlas 12: §0, §3.10, §3.12-§3.14, §3.18, R8-I, R8-S, F10.
- Agent deliverable `00_PROJECT_CONSTITUTION/agents/05_QUANTITATIVE_MATHEMATICS.md` [AG05] §3 C and G, with its
  check QM1 (`agents/checks/qm1_fallback_prior.py`), re-run on 2026-12-16 with identical output (§6 H).
- Experiments: E1 (§1.4-§1.5, §4-§5, §8.1-§8.3, §11, R10), E5 (T7d, "not covered"), E14 (P2), E15 (D), E17 (A4, A7,
  T1-T6, B2-B4, R10, R10.5, R10b).
- ARCH: §3.1, §6.3, §9.1-§9.5, §12.7, §18, §19.2, §23, A-19, C-09, C-14, C-29, C-31.
- MATH: §A1, F-19, F-36 to F-43, EX-01, EX-13 to EX-15, EX-22, EX-29, AI-6.
- FS: §1-§6, FI-1 to FI-4, FI-13, FI-15. VP: P6-F1, VP-D4, DEV-16, AC-12, AC-13, W5.
- Companion documents: KB12, KB14, KB15, KB16, KB17, KB32.

**This document's check:** `checks/cone_coverage_mechanics.py` → `checks/cone_coverage_mechanics.out.txt`
**[KB20-chk]**. Command (repository root): `python3 -I
apex/APEX_KNOWLEDGE_BASE/20_FORECASTING/checks/cone_coverage_mechanics.py >
apex/APEX_KNOWLEDGE_BASE/20_FORECASTING/checks/cone_coverage_mechanics.out.txt` (seed 20261211). Parts:
1. finite-sample coverage of a Hazen [q10, q90];
2. overlapping origins vs c = W/k for Gaussian, t(3) and GARCH-t5 paths;
3. √k interpolation error under a k^α law;
4. Wilson detection limits of the self-check;
5. the FQS coverage factor on a calibrated and a miscalibrated chart (exact binomial, no random numbers).
