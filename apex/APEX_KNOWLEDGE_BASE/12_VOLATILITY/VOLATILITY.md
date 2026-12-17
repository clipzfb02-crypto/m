# 12 · Volatility: estimators, the volatility unit, clustering, the intraday clock, regimes, compression, shocks and event variance

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 12. Role: knowledge-base writer, volatility. Scope: true range and ATR, range-based
estimators, the volatility unit and horizon variance, clustering and forecasting, intraday and weekly seasonality (the
volatility clock), volatility regime states and their hysteresis, compression and expansion, shocks and abnormal moves,
event and break variance, implied volatility, and volatility-adjusted movement. Key: `KB12_volatility`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §9 ("Volatility science": historical, realised and implied
volatility, Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang, ATR, true range, EWMA, GARCH, clustering,
volatility-of-volatility, the volatility risk premium, term structure and skew), §9.1 (regimes from extremely low to
extreme, plus transitioning; percentile measures; hysteresis; no flicker), §9.2 (volatility-adjusted movement), §9.3
(volatility and forecasting: "Do not assume a constant ATR remains a valid forecast over long horizons"), §10
(volatility clustering, jumps, heavy tails), §1.3 (evidence levels) and Part XXIII §31 (the A-K template). Control
document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§12 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]** and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**.

**Companion documents (cross-referenced, not repeated):**
- `17_TIME_SERIES/TIME_SERIES.md` **[KB17]**: EWMA, GARCH(1,1), GJR, EGARCH and their out-of-sample scores (§5), the
  intraday and weekly seasonality model (§9), trend persistence (§10). This document owns the *volatility unit* and the
  *state*; KB17 owns the conditional-variance models.
- `29_MACROECONOMICS/MACROECONOMICS.md` **[KB29]**: scheduled-release variance (§3), volatility indices (§2.9), the
  manual event-window design (§5), the abnormal-move flag (§5.6).
- `23_FUTURES/FUTURES.md` **[KB23]**: halts, weekends, holidays and roll gaps (§5, §8).
- `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` **[KB06]**: displacement (§11) and range boxes and compression (§13) as
  structure objects.
- `13_MOMENTUM_AND_TREND/MOMENTUM_AND_TREND.md` **[KB13]**: the ER20 efficiency state (atlas 09 lists it with
  volatility; KB13 owns it).
- `30_SESSION_RESEARCH/SESSION_RESEARCH.md` **[KB30]**: the session templates whose slots the clock is keyed by.
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: proper scores (QLIKE), Diebold-Mariano tests, quantile regression.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §9 historical and realised volatility; TR and ATR; Parkinson, GK, RS, YZ; EWMA | §2 |
| §9.2 current / baseline volatility; the unit in which every distance is measured | §3, §11 |
| §9 GARCH, clustering, volatility-of-volatility; §9.3 horizon forecasts | §4 |
| §9.3 session conditioning; §10 seasonality | §5 |
| §9.1 regimes, percentiles, windows, hysteresis, persistence | §6 |
| §9.1 "transitioning"; compression and expansion; squeeze | §7 |
| §10 jumps, heavy tails; abnormal moves | §8 |
| §15.1 event risk as variance; gaps and breaks | §9 |
| §9 implied volatility, volatility risk premium, term structure, skew | §10 |
| §9.2 displacement / target / stop / range expansion in ATR | §11 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 09 …]**, **[atlas 15 …]** | `apex/MARKET_KNOWLEDGE_BASE/09_volatility.md`, `15_intermarket.md` (frozen; cited by entry, never edited). Atlas tests carry their own tags **[R6-Tn]**. |
| **[E1]**, **[E4 …]**, **[E15 …]**, **[E16 …]**, **[E17 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[K1-Tn]**, **[K5-Tn]** | KB tracks: KB17 (`K1_econometrics_ts`) and KB29 (`K5_macro_news`). |
| **[study: x §n]** | `dev-notes/study/x.final.md` (or `x.md` for the `x1_*` reports). Lenses used: `quant_pot`, `quant_regime`, `ict_time`, `session_stats`, `asset_specific`, `x1_implied_vol`. |
| **[V1-chk]** | This document's own check, `checks/shock_rule_rates.py` (§8 G). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint or working paper. |
| **[atlas-verified]**, **[study-verified]**, **[unverified]** | Verification status as recorded by the citing document. Not re-opened here. |

**What this document does not repeat.** Atlas 09 (979 lines) holds every estimator formula with its Pine sketch, the
R6/R10 test tables and the VOL-X1…X11 experiment designs. KB17 §5 holds the GARCH-family fits and the T3/T3b/T3c
forecast tables; KB29 §3 holds the release-variance tests. This document adds: (i) one A-K treatment per spec topic with
the engine rule that governs; (ii) what E4, E15, E17 and the ledger decided after the atlas was written; (iii) one check
of my own on the engine's shock rule, which shows how much of it is the intraday clock and how many bars it removes from
marker eligibility (§8 G); (iv) the definition differences and which governs (§12); (v) what is still unknown (§14).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Which estimator should measure bar volatility? | True range and Wilder ATR14 are the robust base. Pure intrabar estimators (Parkinson, GK, RS) ignore gaps and collapse on gappy data (+965% QLIKE on GC 5m); the engine's legacy 50-bar close-to-close σ is 2-26% worse than ATR14. | [atlas 09 R6-T1]; [LEDGER row 104] |
| 2 | Which unit forecasts forward variance best? | A fast/slow GK+gap level times a causal time-of-day clock: better than calibrated ATR14 in 34 of 36 OOS cells (17 after Holm). The engine nevertheless ships ATR14 distances, the blended unit u = √(A·Ā) for the prior key, and no clock (A-8). | [K1-T3c]; [ARCH A-8]; §3, §12 D1 |
| 3 | Does volatility cluster? | Yes, strongly: the deseasonalised state's agreement at lag 12 is κ +0.46 to +0.55 on 5m against +0.09 on a random walk. Clustering is the only volatility property that persists. | [atlas 09 R6-T7] |
| 4 | How big is the intraday clock? | ES 5m variance at 09:30 is 4.67× the day mean and 0.20× at 23:30; NQ 6.17×. On 5m a 30-minute time-of-day table explains the next-H absolute range 3.6-7× better than any volatility state. | [study: quant_pot via atlas 09]; [E4 R10.2] |
| 5 | Is a volatility regime label informative? | Weakly. Hys-B states persist 1.4-3.1× longer than shuffled data, but beyond time of day they add 0 to +0.043 R² (1h H = 20 only, Holm fails). The label is display and gate input, not a forecaster. | [E4 §5.1, R10.2]; [LEDGER row 97, 105] |
| 6 | Does compression predict a breakout or its direction? | No. Compression → expansion range ratios (1.10-1.18 in ATR14 units) equal the random-walk figure (1.13); no OOS difference in failure or follow-through. | [atlas 09 R6-T7]; [E4 R3]; [LEDGER row 99-100] |
| 7 | What does a shock bar (TR ≥ 3·ATR14[1]) tell? | Bigger forward ranges (+15 to +36% intraday) and cone under-coverage for some bars; no stable direction (+0.16 ATR on 5m, −0.27 on 1H index futures). Intraday the raw rule is partly a clock detector: 23-32% of 5m shocks fall in the 09:30 slot, and the H/4 window removes 13.5-16% of CME 5m bars (19.5% on BTC 5m) and 27-33% of 1h bars at H = 60. | [atlas 09]; [E17 B3]; **[V1-chk]** |
| 8 | How large are scheduled-event variances? | Release minute 18-40× the control-day variance on NQ; the release hour 3.4-4.0×. Multipliers must be stated in variance (range squared). | [K5-T2]; [study: ict_time §0 item 8] |
| 9 | Does implied volatility help? | Second-order intraday (+0.3 to +1.6% log-loss when blended with a clock-aware realised level); larger at daily horizons; raw IV overstates touch probability (VRP). No options data in the lab beyond VIX-family dailies. | [study: x1_implied_vol §0]; [LEDGER row 107] |
| 10 | Is ATR a valid long-horizon forecast? | Only through the cone's empirical residual quantiles, which do not assume √H scaling; variance mean-reverts (GARCH weight w_H), and the cone's coverage fails on CME 5m-1h at H ≥ 40, so the status is capped at PROVISIONAL there. | [MATH F-37]; [ARCH A-44] |

**What APEX should do** (decisions already made in ARCH and the ledger; this document documents, it does not change them):
- **INCLUDE-CORE:** TR (F-01), ATR14 and ATR100 (F-02), lvr and u (F-03), the deseasonalised TR percentile on charts
  ≤ 1h and the raw ATR percentile above (F-16, F-17), Hys-B (F-18), the cone tercile g (F-19), the shock clock (F-20),
  the THIN window and the break calendar (F-24), the event windows as variance and abstention (F-25).
- **CONTEXT-ONLY:** the vState label, the "abnormal" reason code, the shock reason code; trend/range labels (KB13).
- **OPTIONAL-OFF:** the GK+gap level; the TTM squeeze-off alert; implied-volatility blend [LEDGER rows 99, 104, 107].
- **RESEARCH-ONLY:** the causal clock factor in the reach level (C-02, A-8 OFF, RT-7); the deseasonalised z-hysteresis
  axis (C-01, RT-1 / VOL-X11); vol-of-vol widening; HAR.
- **EXCLUDE:** GARCH in Pine; Bollinger-bandwidth compression or NR7 as inputs; a compression-breakout bonus; any
  directional use of volatility events; HMM/GMM regime engines [LEDGER rows 99, 100, 104, 106].

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M01 Data Integrity:** GAP = abs(O_t − C_{t−1}) > 4·A_{t−1}; HOLE = a break longer than 4 h inside a session
  (F-06). A gap is a volatility event before it is a data event (§9).
- **M02 Instrument Normalisation:** TR, A = ATR14, Ā = ATR100, lvr, u (F-01 to F-03). Every distance in APEX is in
  these units (§3).
- **M09 Volatility Engine:** the TR slot table (48 slots × 20 sessions on charts ≤ 1h), pct_ds or pct_raw, Hys-B,
  dwell, cone tercile g, vState ∈ {WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2}, `shockAge` (ARCH §3.1 row 09,
  §6.3).
- **M12 Session Engine:** slot index, THIN_WINDOW, break calendar (F-24; KB30).
- **M14 Intermarket & Events:** manual event windows (F-25; KB29 §5).
- **M16 Regime Engine:** the descriptive label "<state> · <trend> · abnormal"; EXPANDED as a permission, never a
  direction (R-86).
- **M20 Forecast Engine:** the zero-drift path and the U3 cone, whose residual rings are keyed by g (F-36 to F-39).
- **M22 Risk Assessment**, **M23 Signal Engine:** the V check of the marker gate (ARCH §12, line 920): Hys-B ∉
  {EXPANDED, WARMUP}, no shock within ⌈H/4⌉ bars, cone available.
- **Not fed:** M17 ranking (lvr is common to every candidate at a bar, so it never re-ranks; F-30) and M18 direction.

**Notation** (MATH B1, B6):

| Symbol | Meaning |
|---|---|
| TR_t | true range, `ta.tr(true)`: max(H − L, abs(H − C_{t−1}), abs(L − C_{t−1})) |
| A, Ā | ATR14 and ATR100, Wilder RMA (α = 1/n) |
| lvr | ln(A/Ā), the log volatility ratio |
| u | √(A·Ā), the blended unit; d_u = d·exp(lvr/2) converts an ATR14 distance d |
| π | the 500-bar percentile of A (pct_raw) or of the RMA14 of the slot-deseasonalised TR ratio (pct_ds) |
| g | cone tercile: percentrank(A/C, 500) cut at 33.33 and 66.67 |
| s(τ) | clock factor of time-of-day slot τ (mean of s² over a day = 1) |
| V(H) | forward variance over H bars |
| H | the forecast horizon in bars |

---

## 2. Bar volatility estimators: TR, ATR, close-to-close, Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang, GK+gap, EWMA

### A. Concept
A per-bar or per-window measurement of how much price moves, used to normalise every distance and to forecast the
range of the next H bars. Two families: **range-based** (use H, L, O, C of each bar) and **return-based** (use close
changes). [L2]

### B. Foundation
- Wilder's true range and ATR (Wilder 1978, *New Concepts in Technical Trading Systems*) [EDU, study-verified].
- Parkinson (1980) high-low estimator; Garman & Klass (1980) OHLC estimator; Rogers & Satchell (1991) drift-robust
  estimator; Yang & Zhang (2000, *J. Business* 73(3)) gap-aware combination [PR, study-verified, via atlas 09 §9].
- Patton (2011, *J. Econometrics* 160(1), 246-256): QLIKE is a loss that ranks variance forecasts correctly even when
  the realised proxy is noisy [PR, atlas-verified]. Every comparison below uses it.

### C. Mechanism
A bar's range contains more information about its variance than its close change, because the path visits both
extremes. The gain disappears when prices jump between bars (session breaks, weekends, releases): an intrabar estimator
sees none of the gap. True range includes the gap from the previous close, which is why it survives on futures data
with a daily halt. [L4]

### D. Mathematics
For one bar, with o = ln(O/C_{t−1}), h = ln(H/O), l = ln(L/O), c = ln(C/O):
- Parkinson: σ²_P = (h − l)²/(4 ln 2).
- Garman-Klass: σ²_GK = 0.5·(h − l)² − (2 ln 2 − 1)·c².
- Rogers-Satchell: σ²_RS = h(h − c) + l(l − c).
- GK+gap (the atlas form): σ²_GK + o², so the overnight or halt jump is added back.
- Yang-Zhang over n bars: σ²_YZ = σ²_o + k·σ²_c + (1 − k)·σ²_RS, k = 0.34/(1.34 + (n + 1)/(n − 1)).
- Wilder ATR: A_t = A_{t−1} + (TR_t − A_{t−1})/n, seeded with the SMA of the first n TR (F-02). The weight of a bar
  k back is (1/n)(1 − 1/n)^k: mean age n − 1 = 13 bars, half-life ln 0.5/ln(13/14) = 9.4 bars, the same smoothing as
  an EMA of span 2n − 1 = 27 [atlas 09].
- EWMA variance (RiskMetrics form): σ²_t = λσ²_{t−1} + (1 − λ)r²_{t−1}.
- QLIKE(σ̂², x) = x/σ̂² − ln(x/σ̂²) − 1, minimised at σ̂² = E[x] (Patton 2011).

### E. Data
R6-T1 used ES/NQ/YM/RTY/CL/GC 5m (2026 quarter), five CME 1h series, BTC 1h, EURUSD 1h and SPX/NDX daily, 2-fold OOS
[atlas 09 §9]. KB17 T3/T3c used the CME 1h (2025-03 → 2026-04) and 5m sets and BTC 1h [K1-T3].

### F. Implementation
- Pine: `ta.tr(true)` and `ta.atr(14)` (Wilder RMA) are built-ins; the engine uses exactly these (F-01, F-02). GK, RS
  and YZ are a few lines each; YZ needs a rolling window of n bars [atlas 09 §3].
- The engine keeps no estimator other than TR/ATR; the GK+gap level is OPTIONAL-OFF [LEDGER row 104].

### G. Reliability — results
| Comparison (QLIKE, relative to ATR14-RMA; negative = better) | 5m | 1H | BTC 1H | Daily | Source |
|---|---|---|---|---|---|
| Engine v2 50-bar close-to-close σ | +15.0% (H 12) | +2.0% (H 6) | +22.4% | +7.0% (H 1), +26.3% (H 5) | [atlas 09 R6-T1] |
| EWMA(20) of r² | +13.4% | +10.6% | +16.5% | +14.7% (H 5) | [atlas 09 R6-T1] |
| Blended unit √(A·Ā) | +1.8% (H 12), −3.1% (H 48) | −3.2% (H 6), −5.7% (H 24) | −1.3% / −6.6% | +2.3% / +8.7% | [atlas 09 R6-T1] |
| GK+gap EWMA × clock | −13.3% (H 12; −4.7 to −20.5 per series) | −24.0% (H 6), +1.6% (H 24) | −0.5% / +2.5% | — | [atlas 09 R6-T1] |

- Pure intrabar estimators without the gap term lose +965% QLIKE on GC 5m [LEDGER row 104]. [L2]
- Return-based EWMA and the legacy σ50 lose to ATR14 everywhere intraday. [L2]
- The GK+gap × clock gain is an upper bound in R6-T1 (the clock was read at the future slots with full-sample bucket
  means); KB17 T3c re-ran it with a training-half clock and kept the result (§3 G). [L2]

### H. Failure
- Intrabar estimators on gappy series (any CME product across the 17:00 ET halt; weekend reopen; roll days).
- Tick-quantised thin bars: many zero-range bars give a zero estimate; GK can go negative on a single bar.
- ATR14 lags a regime change by about its half-life (9 bars); after a shock it is inflated for about 13 bars on
  average.

### I. Validation
Done: R6-T1, K1-T3/T3b/T3c (offline). Pine parity of TR/ATR is part of the build gates (S3, M02). Nothing open for
the shipped estimator.

### J. APEX integration
M02 owns TR, A, Ā (F-01, F-02). INCLUDE-CORE. GK+gap: OPTIONAL-OFF; GARCH in Pine: EXCLUDE [LEDGER row 104].

### K. Sources
Wilder (1978) [EDU, study-verified]; Parkinson (1980); Garman & Klass (1980); Rogers & Satchell (1991); Yang & Zhang
(2000) [PR, study-verified]; Patton (2011) [PR, atlas-verified]; [atlas 09 §3, R6-T1]; [LEDGER row 104].

---

## 3. The volatility unit: ATR14, ATR100, lvr, the blended unit u and forward variance V(H)

### A. Concept
The **unit** turns a price distance into "how many typical moves away" (spec §9.2: "the same 20-point move is not
equally significant in every instrument or regime"). The engine needs one unit for distances (targets, stops,
displacement) and one notion of forward variance for "how far can price go in H bars". [L2]

### B. Foundation
- Under a driftless Brownian motion the probability of touching a level d away within H bars is
  p₀ = 2Φ(−d/(σ₁√H)); with d in ATR14 units the Brownian range constant gives σ₁ ≈ 0.625 (σ_bar ≈ ATR/1.6)
  [E4 §4.2, MATH F-34]. Everything that changes σ over the next H bars (clustering, the clock, events) changes p₀.
- Forward variance with a clock: V(H) = Σ_{k=1}^{H} s²(τ_{t+k})·σ²_level [KB17 §9 D].

### C. Mechanism
ATR14 is a trailing average of past ranges. It is a good unit for "how big is a bar now", and a biased forecast of
"how big will the next H bars be" whenever the next H bars cross a different part of the day (the clock) or the
current level is far from its long-run mean (mean reversion of variance, §4). The blended unit u = √(A·Ā) shrinks
the fast level toward the slow one. [L4]

### D. Mathematics
- F-03: lvr = ln(A/Ā); u = √(A·Ā) = A·exp(−lvr/2); a distance d in ATR14 units is d_u = d·exp(lvr/2) in u units.
  EX-05: A 26.667, Ā 22.0 → lvr 0.1924, u 24.221 [MATH F-03].
- Atlas 09's recommended forward unit u_H = √V(H), with V(H) = Σ_{k=1}^{H} s(τ_{t+k})·[L_s + φ^k(L_f − L_s)],
  φ = 0.5^{1/30}, L_f an EWMA (span 20) and L_s an EWMA (half-life 5 days) of the deseasonalised GK+gap proxy
  [K1-T3c candidate E; atlas 09 forecast-unit entry].

### E. Data
K1-T3c: CME 1h (NQ, ES, YM, RTY, CL; 2025-03 → 2026-04) and 5m sets, BTC 1h; training-half fits; DM tests with HAC lag
H against calibrated ATR14 [KB17 §5 G5].

### F. Implementation
- Shipped: ATR14 distances everywhere; the reach prior p₀ is keyed by distance in the blended unit per H (C-02:
  "keyed by distance in the blended unit, per H"); lvr enters only as the RESEARCH cell β3·lvr (ARCH §0 table, line
  542); no clock (A-8).
- Not shipped: u_H, the GK+gap level, the clock factor.

### G. Reliability — results
- K1-T3c (post hoc, exploratory): the fast/slow-20 GK+gap × clock form beats calibrated ATR14 in **34 of 36** OOS
  cells, 19 with DM t < −2 and 17 after a one-sided Holm correction over the 36 cells; none significantly worse; it is
  the best of seven forms in 24 of 36; ATR14·ATR100 wins 4 cells (5m YM/RTY, H = 12-30) [K1-T3c; KB17 §0 row 6]. [L2]
- Without a clock, calibrated ATR14 is the best single forecast; raw-return GARCH(1,1) is not [KB17 §0 row 6]. [L2]
- The clock's gain is concentrated at short H: at 1h H = 1 it beats the best non-clock model by ΔQLIKE −0.12 to −0.31
  and fades by 1h H = 30 [KB17 §0 row 6]. [L2]
- The blended unit over-corrects the compression/expansion range ratio (0.89-0.99, reversed) [atlas 09 R6-T7]. [L2]

### H. Failure
- Any unit that includes a clock must be causal: a clock estimated on the whole sample inflates every gain (the R6-T1
  caveat; KB17's T3c froze a training-half clock, the causal Pine version is untested, TS-V4).
- The clock must be keyed by the instrument's home session (KB30): a UTC-keyed clock on a CME product shifts by an
  hour twice a year.
- u lags Ā's 100-bar memory; after a regime change it is wrong for a long time in the slow direction.

### I. Validation
RT-7 (E15 D3.3 on fresh windows) decides whether a clock term enters the reach *level*; it never enters ranking
[VALIDATION_PLAN RT-7]. TS-V4 (KB17) would score the causal u_H.

### J. APEX integration
M02 (F-03) and M17's prior key. The unit choice is a recorded definition difference (§12 D1). The forecasting-optimal
unit (K1-T3c) is RESEARCH-ONLY until RT-7 or TS-V4 pass on fresh data.

### K. Sources
[MATH F-03, F-34]; [ARCH §0, A-8]; [LEDGER C-02]; [KB17 §5 G5, K1-T3c]; [atlas 09 forecast-unit entry, R6-T1, R6-T7];
[E4 §4.2].

---

## 4. Clustering, mean reversion of variance and horizon forecasts (EWMA, GARCH, HAR, vol-of-vol)

### A. Concept
Large moves follow large moves (clustering), and variance drifts back to a long-run level (mean reversion). A horizon
forecast must combine the current level, the long-run level and the decay between them (spec §9.3). [L2]

### B. Foundation
Engle (1982, *Econometrica* 50(4)) ARCH; Bollerslev (1986, *J. Econometrics* 31(3)) GARCH [PR, atlas-verified];
RiskMetrics (1996) EWMA; Corsi (2009) HAR [study-verified via atlas 09]. Model details, fits and scores are in KB17 §5.

### C. Mechanism
Information arrival and liquidity are themselves persistent; a volatility shock raises volatility for hours to days
before decaying. [L4]

### D. Mathematics
GARCH(1,1) term structure: E_t[σ²_{t+j}] = σ̄² + φ^{j−1}(σ²_{t+1} − σ̄²), φ = α + β. The average over H bars is
σ̄²_H = σ̄² + (σ²_{t+1} − σ̄²)·w_H with w_H = (1 − φ^H)/(H(1 − φ)). Worked example: a 30-bar half-life
(φ = 0.5^{1/30} ≈ 0.977) and H = 30 give w_H = 0.73, so 27% of the current excess has already decayed on average over
the horizon [atlas 09]. This is the precise sense in which "a constant ATR is not a valid forecast over long horizons".

### E. Data
KB17 §5: CME 1h and 5m sets, BTC 1h; R6-T7: 5m (6 series), 1H (5), BTC, EURUSD, daily.

### F. Implementation
- Shipped: no conditional-variance model. Horizon uncertainty comes from the U3 cone: empirical residuals
  z = (C_{s+k} − C_s)/A_s in rings keyed by g_s at anchors K(H), Hazen quantiles, √k interpolation between anchors
  (F-37 to F-39). The empirical quantiles absorb whatever mean reversion the chart's own history shows, without
  assuming √H scaling of ATR.
- GARCH in Pine: EXCLUDE (integrated fits; worst forecast at 1h H = 30) [LEDGER row 104; KB17 §0 row 6].

### G. Reliability — results
- Clustering: the deseasonalised state agrees with itself at lag 12 with κ +0.46 to +0.55 (5m, 6 series), +0.24 to
  +0.33 (1H), +0.32 (BTC), +0.21 (EURUSD), +0.39 to +0.41 at lag 10 (daily), against +0.09 on an iid random walk
  (EWMA overlap alone) [atlas 09 R6-T7]. [L2]
- The raw (not deseasonalised) 1H state has κ −0.05 to −0.20: it is the clock, not clustering [atlas 09 R6-T7]. [L2]
- ACF of abs(r): 0.20-0.35 at lag 1, still 0.12-0.22 at lag 20 [MATH §0 table, from KB17 Q3]. [L2]
- HAR: mixed (−6.7% SPX, +2.1% NDX); vol-of-vol widening: untested [LEDGER row 107]. [L2]
- Cone coverage, the operational test of all this: per-dataset TEST coverage fails in every CME 5m set at H ≥ 40-60
  (0.69-0.75 at H = 120) and on CME 1h (YM at every H; ES at H = 10-80; CL at H ≥ 40), so on EQIDX/ENERGY charts
  from 5m to 1h with H ≥ 40 the cone is capped at PROVISIONAL [ARCH A-44; E17 R10.5]. [L2]

### H. Failure
- GARCH on raw intraday returns fits the clock as persistence (Andersen & Bollerslev 1997, KB17 §9 B) and sits on
  the integrated boundary [LEDGER row 104].
- An empirical cone keyed only by g cannot react to a new regime faster than its rings refill.

### I. Validation
VP-D4 (fresh-data coverage per root and TF) can lift the A-44 cap. KB17 §13 lists the open model questions.

### J. APEX integration
M20 (U3 cone; F-37 to F-39), M09 (g; F-19). No conditional-variance model in v1.

### K. Sources
Engle (1982), Bollerslev (1986) [PR, atlas-verified]; Corsi (2009) [PR, study-verified]; [KB17 §5, §0]; [atlas 09
R6-T7]; [ARCH A-44]; [E17 R10.5]; [LEDGER rows 104, 107].

---

## 5. Intraday and weekly seasonality: the volatility clock

### A. Concept
Volatility follows the clock: exchange opens, scheduled releases, session hand-offs, the CME halt and, for crypto,
funding times. A deterministic factor s(τ) per time-of-day slot captures it. [L2]

### B. Foundation
Andersen & Bollerslev (1997) intraday periodicity; Engle & Sokalska (2012) multiplicative daily × diurnal ×
intraday GARCH; Ederington & Lee (1993, *J. Finance* 48(4)): scheduled announcements cause most of the time-of-day and
day-of-week pattern in rates and FX futures [PR, study-verified; KB17 §9 B].

### C. Mechanism
Information and liquidity arrive on a schedule. The clock is a level effect: it says *when* variance is large, not in
which direction price moves. [L4]

### D. Mathematics
- Multiplicative model r_t = σ_day·s(τ_t)·z_t with mean s² = 1 over a day; deseasonalise by r_t/s(τ_t); forward
  variance V(H) = σ²_day Σ_{k=1}^{H} s²(τ_{t+k}) [KB17 §9 D].
- Engine deseasonalisation (F-17): ratio_t = TR_t / m_slot, where m_slot = the mean of the slot's per-session mean TR
  over the last min(n_j, 20) previous sessions; ratio 1.0 if n_j < 5 or m ≤ 0; then RMA14 of the ratio, then
  percentrank over 500. WARMUP is latched until every one of the last 500 engine bars read a slot with ≥ 5 sessions
  (R-32). Bars needed (CME, 20 sessions vs 5): 1m 28,114 vs 7,414; 5m 6,034 vs 1,894; 15m 2,354 vs 974; 1h 974 vs 629
  [MATH F-17].

### E. Data
Clock sizes: [study: quant_pot 1.8] via atlas 09 (ES/NQ/CL/GC 5m). E4 R10.2: 1h CME (8,993 OOS bars at H = 20) and 5m
(37,497). ict_time: 6 CME futures, about 1.2 M level-windows on 5m.

### F. Implementation
- M09 keeps a 48 × 20 slot table on charts ≤ 1h (30-minute slots; occurrence key = home-zone date and slot, R-86) and
  uses pct_ds there; pct_raw on charts > 1h [ARCH §6.3; C-01].
- The clock is **not** in the reach level in v1 (A-8: "OFF; gate clause (e′) guards the label"; E15 D3.3 "not
  deployable"; no frozen κ exists). Gate clause (e′) checks calibration per session bucket {Asia, London, NY, other}
  on charts ≤ 1h (F-45), so a clock-driven miscalibration shows on the label.

### G. Reliability — results
- Size: ES 5m variance at 09:30 ET = 4.67× the day mean, at 23:30 = 0.20×; NQ 09:30 = 6.17×; CL 09:30 2.17× and the
  18:00 reopen 1.94×; GC max/min 6.7× [atlas 09 clock entry, from study: quant_pot 1.8]. [L2]
- E4 R10.2 (pre-registered T1): on 5m a 30-minute time-of-day table alone gives R²(Ya) 0.271 (H = 20) and 0.269
  (H = 60) for the absolute next-H range; the volatility state adds −0.005 to +0.017 (all CIs include 0). On 1h the
  state adds +0.043 [+0.000, +0.081] (ATR) and +0.035 [+0.008, +0.060] (RV) at H = 20, Holm 0.27 / 0.064; nothing at
  H = 60. Six of eight cells are "seasonal" [E4 R10.2]. [L2]
- Reach probabilities are biased by hour when the clock is ignored: mean absolute hour bias 7.3 pp (5m, H = 30) and
  8.4 pp (1H, H = 12); a robust NY-keyed clock cuts it to 2.1 pp; it fails on GC 1H (−9.8% Brier) [study: ict_time §0
  items 1, 3]. [L2]
- E3 B.6/D.1: adding the clock to the probability level on 5m improves Brier by 55.7e-4 (Holm < 1e-4), the only
  secondary effect that survived every R10 correction [LEDGER C-02]. [L2]
- E15 D3.3: time of day is the only recurring extra term in the learned models, but "not deployable on this
  evidence" [LEDGER C-02; ARCH A-8]. [L2]

### H. Failure
- A full-sample clock leaks the future (R6-T1 upper bound).
- DST: a clock keyed by UTC or by a fixed ET offset mislabels London and Tokyo hours for 3-5 weeks a year (KB30 §3).
- Holidays and early closes put a short session's bars into normal slots (F-24 does not predict them).
- A single halt-slot print can keep the slot table cold; the latch avoids 455 WARMUP bars after one such print (R-32).

### I. Validation
AI-V2 (pct_ds warm-up), RT-7 (clock in the level on fresh windows), X-DST (`dst_check.py` D1-D3) [VALIDATION_PLAN].

### J. APEX integration
M09 (slot table, pct_ds), M12 (slot index), M21 clause (e′). The reach-level clock: RESEARCH-ONLY (A-8). Definition
difference with the ledger's C-02 text: §12 D2.

### K. Sources
Andersen & Bollerslev (1997); Engle & Sokalska (2012); Ederington & Lee (1993) [PR, study-verified]; [KB17 §9];
[atlas 09 clock entry]; [E4 R10.2]; [study: ict_time §0]; [LEDGER C-02]; [ARCH A-8, §6.3, R-32, R-86]; [MATH F-17].

---

## 6. Volatility regime states: percentile, hysteresis, dwell, the cone tercile

### A. Concept
A discrete label for "how volatile is it now, relative to this chart's own recent history", stable enough to show
and to gate markers (spec §9.1). [L4]

### B. Foundation
Percentile ranks are scale-free and asset-agnostic. Hysteresis (separate enter and exit thresholds) plus a minimum
dwell is the standard cure for flicker [atlas 09 hysteresis entry]. Regime-switching models exist (Hamilton 1989
[PR, study-verified]), but KB17 §8 and E15 D3.7 found Markov-switching labels flip every 4-6 bars and an HMM splits
bars into "quiet" and "single large bar" [LEDGER rows 102, 106].

### C. Mechanism
Clustering (§4) makes a smoothed volatility level persistent; the percentile of that level inherits the persistence.
The label carries no direction. [L4]

### D. Mathematics
- Hys-B (F-18): COMPRESSED enter π ≤ 15, exit π > 35; EXPANDED enter π ≥ 85, exit π < 65; dwell 10 bars, so the
  shortest completed run is 11 bars (EX-16). Hys-A (20/30, 80/70, dwell 5) is an input.
- vState ∈ {WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2} (ARCH §20.2 R-73).
- Cone tercile g (F-19): percentrank(A/C, 500) cut at 33.33 / 66.67; `gAge` counts bars since g changed; Q_reg = 1 iff
  gAge ≥ ⌈H/6⌉ (R-86).
- Atlas 09's alternative (#4): z of ln(L_f/L_s) on the deseasonalised GK+gap level, enter ±0.43, leave ±0.30,
  dwell 3 (RT-1 implements exactly this; DEV-11).

### E. Data
E4: 1h CME (4 index futures, 13 months), 5m CME (6 series, one quarter), BTC (8 years); OOS splits; shuffle null and
direction-randomised null.

### F. Implementation
M09 computes π (pct_ds ≤ 1h, pct_raw > 1h), Hys-B and g; M16 builds the label; the V check reads vState. E14 P4
prototyped Hys-B in Pine with 0 parity mismatches [LEDGER row 97].

### G. Reliability — results [E4 §5.1, R10.2]
| Definition (H = 20) | 1h dwell real (null) | 5m | BTC |
|---|---|---|---|
| ATR14 pct, Hys-A | 20.1 (12.8) | 47.9 (12.4) | 30.8 (13.7) |
| ATR14 pct, Hys-B | 28.6 (20.2) | 60.5 (19.4) | 44.6 (21.2) |
| TOD-deseasonalised ATR pct, Hys-A | 33.9 (13.1) | 33.9 (12.5) | 34.1 (13.7) |
| BBW pct, Hys-A | 16.0 (15.3) | 21.0 (15.0) | 18.8 (15.2) |

- ATR-based states persist 1.6-3.9× longer than shuffled data (Hys-B on 1h: 1.4×); the deseasonalised state 2.5-2.7×
  [E4 §5.1; LEDGER row 97]. On 5m the raw state's long dwell (47.9) partly follows the session cycle (R10 T1). [L2]
- Hys-B makes 17-22 switches per 1,000 bars on 5m/BTC, half of raw 20/80 cuts, but keeps only 0.30-0.72 of the raw
  state's absolute-range R² on 5m and 0.41-0.55 on BTC: stability is bought with information [E4 §6.1 R10]. [L2]
- Information: the Hys-A ATR state gives R²(Ya) 0.024 (1h, CI includes 0), 0.071 (5m), 0.000 (BTC) at H = 20 and
  ≤ 0.03 at H = 60; the continuous percentile beats the 3-state label [E4 §6.2]. Beyond time of day: §5 G. [L2]
- The z-axis (atlas 09 #4) has never been compared with E4 on the same data (C-01, VOL-X11). [—]

### H. Failure
- A raw percentile on intraday data is the clock (6 of 8 E4 T1 cells seasonal on 5m).
- A 500-bar window is 1.7 days on 5m CME and 5 weeks on 1h: the same label means different things per TF.
- Seven spec states (extremely low … extreme, transitioning) cut the same continuous π more finely; E4 found the
  continuous value more informative than any discretisation, so finer labels add display detail, not information.

### I. Validation
RT-1 / VOL-X11 (Hys-B vs the z-axis; persistence and reach-level information; "nothing in v1 unless Hys-B is
dominated"); AI-V2 (warm-up).

### J. APEX integration
M09 → M16 (label), M23 (V check: EXPANDED and WARMUP block markers), M20 (g keys the cone rings), M21 (clause (e):
calibration equivalence within the current tercile). CONTEXT-ONLY as a label; the continuous π feeds calibration
audits [LEDGER row 97]. C-01 resolved: ship E4 Hys-B.

### K. Sources
[E4 §5.1, §6.1, §6.2, R10.2]; [MATH F-16 to F-19]; [ARCH §6.3, R-32, R-73, R-86]; [LEDGER rows 97, 98, 102, 106,
C-01]; [atlas 09 #4]; Hamilton (1989) [PR, study-verified].

---

## 7. Compression, expansion and breakouts (squeeze, Bollinger bandwidth, NR7, ATR percentile)

### A. Concept
The practitioner claim: low volatility "coils" and is followed by expansion, and the break of a compressed range
tells the direction of the next move (Crabel 1990 NR7; the TTM squeeze) [PH, study-verified via atlas 09]. [L5 as a
directional claim]

### B. Foundation
Mean reversion of variance (§4) implies a compressed level tends to rise and an expanded one to fall, in *magnitude*.
Nothing in the variance dynamics implies a direction.

### C. Mechanism
Measured in a trailing unit (ATR14), any low-volatility period is followed by a larger range *relative to ATR14*,
because ATR14 is small. Part of the "expansion after compression" is the unit, part is mean reversion. [L4]

### D. Mathematics
- Bollinger bandwidth BBW = (upper − lower)/basis = 2k·σ_n/SMA_n; Keltner width uses ATR; the squeeze is
  BB inside KC.
- NR7: the bar's range is the smallest of the last 7.
- Forward-range ratio COMP/EXP = E[R_{t,H}/A_t | compressed] / E[R_{t,H}/A_t | expanded].

### E. Data
R6-T2/T7 (atlas 09 breakout entry): 5m 6 series (n 280-352 COMP, 150-216 EXP per series), 1H, BTC, daily; E4 R3;
E7 Q4; E16 EX_COMPRESS.

### F. Implementation
Not built as inputs. KB06 §13 owns the range box as a structure object.

### G. Reliability — results
- 5m forward range in ATR14 units: COMP 1.08-1.22, EXP 0.95-1.03; ratio **1.10-1.18**, against **1.13** on an iid
  random walk; in the clock unit 1.01-1.15; the blended unit reverses it (0.89-0.99) [atlas 09 R6-T7]. [L2]
- E4 R3: no OOS difference in breakout failure rate or follow-through between compression and expansion; BTC 20-bar
  breakouts fail more often than they extend in every volatility state (one asset) [E4 §6.5; LEDGER row 100]. [L2]
- BBW "compression" is barely more persistent than shuffled data (dwell 16.0 vs 15.3 on 1h) and the least informative
  state [E4 §5.1; LEDGER row 99]. [L2]
- E16 EX_COMPRESS (BBW percentile ≤ 20, then a 20-bar breakout; FAST, structural target, H = 24, BASE costs): DEV
  1h 1,210 trades, hit 0.426, net −0.028 R [−0.091, +0.036], edge over a matched random entry +0.031 R [−0.038, +0.100];
  TEST 1h 468 trades, net −0.127 R [−0.233, −0.025], edge +0.007 R [−0.096, +0.111], verdict DROP; the 5m and 15m
  families are also null on edge [E16 appendix T.1]. [L2]
- Direction after compression breakouts flips sign with the definition of compression [atlas 09 §6]. [L2]

### H. Failure
"Compression → expansion" is true in ATR units and almost entirely mechanical; "compression → direction" has no
support.

### I. Validation
VOL-X4 (atlas 09 §8) would re-test magnitude and continuation with documented definitions; not scheduled in v1.

### J. APEX integration
Not used as inputs, because the magnitude effect is the unit plus mean reversion, which the cone already reflects,
and the directional effect is null. The TTM squeeze-off alert: OPTIONAL-OFF [LEDGER row 99]. COMPRESSED is shown as a
vState label only.

### K. Sources
Crabel (1990) [PH, study-verified]; [atlas 09 breakout entry, R6-T2, R6-T7]; [E4 R3, §6.5]; [E16 EX_COMPRESS];
[LEDGER rows 99, 100]; [KB06 §13].

---

## 8. Shocks and abnormal moves

### A. Concept
A bar whose range is extreme relative to recent bars: news, liquidation cascades, stop runs, or a data error. The
engine uses it for one job: to keep markers off for a while after it (spec §10 "jump processes", "tail risk"). [L3]

### B. Foundation
Fat tails and jumps are standard (spec §10). Ederington & Lee: after an announcement variance stays well above normal
for about 15 minutes and elevated for hours [PR, study-verified via atlas 09].

### C. Mechanism
A shock both raises the next bars' variance (clustering) and inflates ATR14 for its mean age (13 bars), so the cone
built from ATR-scaled residuals is too narrow right after it. [L4]

### D. Mathematics
- **Engine rule (F-20):** shock_t = TR_t ≥ 3·A_{t−1}; shockAge = bars since the last shock; the V check fails while
  shockAge < ⌈H/4⌉ (H = 20 → 5 bars; H = 60 → 15). "Not evaluable" (TR or A[1] na) fails the check; "no shock on
  record" passes (R-86). Type L3.
- **Atlas 09 rule:** deseasonalise first, TR*_t = TR_t/ŝ(τ_t) ("else every session open is abnormal"); robust log z,
  z_t = (ln TR*_t − med_100)/(1.4826·MAD_100); abnormal ⇔ z_t ≥ Z*, Z* = the 99.5th percentile of z over 2,000
  bars, floored at 3.
- The two rules differ (§12 D3); the architecture's governs.

### E. Data
Atlas R6-T2/T7 (5m, 1H, BTC, EURUSD, daily); E17 B3 (cone coverage after shocks by TF); **[V1-chk]**: ES 5m
(2026-01-20 → 04-15), NQL 5m (2022-12 → 2025-12), CL and GC 5m (2026 quarter), ES 1h (2025-03 → 2026-04), NQL 1h
(2022-12 → 2025-12), BTC 1h (2012 → 2026-11), BTC 5m (2023 → 2026-11), loaded as stored.

### F. Implementation
M09 computes shock and shockAge with a validity flag beside it (R-86); M16 adds "abnormal" to the label; M23 applies
the window. No withdrawal of an existing marker on a shock (ARCH line 719: I3 leans negative, n.s.).

### G. Reliability — results
**Literature-grade facts from the atlas** [atlas 09 abnormal-move entry]:
- Tail rates: linear (not deseasonalised) z of TR ≥ 5 on 2.1-4.0% of 5m CME bars vs 0.15% on a Gaussian walk;
  documented deseasonalised log z ≥ 3 on 0.67-1.09% (5m), 0.86-1.15% (1H), 1.25% (BTC) vs 0.10%. [L2]
- Magnitude after linear z ≥ 4: forward 12-bar range +15 to +36% (5m), +3 to +12% (1H), +15% (BTC), +25% (daily);
  the shuffle null reproduces them, so it is clustering. [L2]
- Direction (mean 12-bar move in the shock direction, ATR): 5m +0.16 ± 0.06, 1H −0.27 ± 0.07 (all 5 series
  negative), BTC +0.21 ± 0.06, daily SPX/NDX −0.37 / −0.45 (SE 0.25). Opposite signs on 5m and 1H index futures in the
  same months: no universal directional rule. [L2]

**Cone coverage after a shock** [E17 B3, descriptive, via MATH F-20]: even re-anchored cones under-cover by −11 pp
(15m) and −3 pp (5m) at H = 60, and −17 / −9 / −6 / −1 pp on 15m / 5m / 1m / 1h at H = 20. ⌈H/4⌉ is E17 B4 rule 4's
suggested minimum window, not a measured duration. [L2]

**[V1-chk] What the F-20 rule fires on.** Command (from the repository root):
`python3 -I apex/APEX_KNOWLEDGE_BASE/12_VOLATILITY/checks/shock_rule_rates.py`
(output saved as `checks/shock_rule_rates.out.txt`; seed 20261211). "ds" = the same rule on the F-17-style slot ratio
(TR / mean TR of the same 30-minute slot over the previous 20 trading days, ≥ 5 days, against its RMA14 at t−1).
"blk" = share of bars with shockAge < ⌈H/4⌉. "open" = the slot holding 09:30 ET (the 09:00 bar on 1h).

| Dataset | Bars | Shocks / 1,000 bars, raw | ds | blk H = 20 | blk H = 60 | blk H = 60, ds | Share of raw shocks in the open slot (slot's share of bars) | same, ds |
|---|---|---|---|---|---|---|---|---|
| ES 5m | 16,772 | 10.97 | 7.33 | 4.9% | 13.5% | 9.4% | 23.4% (2.1%) | 0.8% |
| NQL 5m | 209,738 | 11.67 | 7.02 | 5.0% | 13.7% | 9.1% | 32.0% (2.2%) | 0.5% |
| CL 5m | 16,595 | 11.93 | 10.91 | 5.4% | 15.5% | 13.7% | 2.5%; top slot 18:00 reopen 11.1% (2.2%) | 2.2% |
| GC 5m | 12,986 | 14.94 | 8.09 | 6.0% | 16.2% | 9.9% | 4.6%; top slot 18:00 reopen 20.6% (2.2%) | 1.0% |
| ES 1h | 6,256 | 25.90 | 15.35 | 11.7% | 32.0% | 19.2% | 22.2% (4.4%) | 0.0% |
| NQL 1h | 17,474 | 28.73 | 11.79 | 12.2% | 33.3% | 15.2% | 30.9% (4.4%) | 1.0% |
| BTC 1h | 130,192 | 25.52 | 24.89 | 10.7% | 27.3% | 26.6% | top slot 14:00 UTC 8.1% (4.2%) | — |
| BTC 5m | 406,639 | 17.08 | 16.00 | 7.4% | 19.5% | 18.6% | top slot 13:30 UTC 7.3% (2.1%) | — |
| Gaussian walk, constant σ (ES 5m times) | 16,772 | 0.06 | 0.18 | 0.0% | 0.1% | 0.3% | — | — |
| Gaussian walk with ES 5m's median-TR clock only | 16,772 | 4.17 | 0.24 | 1.9% | 5.3% | 0.4% | 71.4% (2.1%) | 0.0% |

Reading [L2 for the numbers, L4 for the interpretation]:
1. On a constant-volatility Gaussian walk the rule almost never fires (0.06 per 1,000 bars). Every real firing is a
   fat tail, a clock step or a gap.
2. A pure clock with no clustering and no events reproduces 4.2 of ES 5m's 11.0 shocks per 1,000 bars, 71% of them at
   09:30. On real 5m index futures 23-32% of shocks sit in the 09:30 slot, 11-15× that slot's share of bars. On CL and
   GC the 18:00 reopen bar dominates, because TR includes the halt gap (§9).
3. Deseasonalising removes the open concentration (to ≤ 1%) and cuts the rate by 33-40% (ES/NQL 5m) and 41-59% (1h
   index futures). On BTC, with a weak clock, it changes little (25.5 → 24.9).
4. The window removes 5-6% of 5m bars from marker eligibility at H = 20 and 13.5-16% at H = 60; on 1h, 11-12% at
   H = 20 and **27-33% at H = 60**.
5. This is not by itself an argument for the deseasonalised rule. The E17 B3 under-coverage was measured with the raw
   rule against a cone that has no clock (A-8), so after the open an ATR-scaled cone *is* too narrow, and the raw rule's
   clock content may be doing useful work. Which rule better predicts cone under-coverage was not measured. On 1h the
   measured under-coverage at H = 20 is only −1 pp, while the H = 60 window blocks about a third of 1h bars: the 1h
   window rests on the weakest evidence (§14 Q3).

### H. Failure
- A spliced contract, a bad print or a roll gap looks like a shock: M01's GAP flag and the roll guard must run first.
- Raw rule intraday: the cash open and the CME reopen fire it on ordinary days (above).
- Atlas rule: needs a robust MAD floor on tick-quantised data (MAD can be 0) and N valid bars before flagging.

### I. Validation
VOL-X5 (atlas 09 §8) would test magnitude and direction with the documented definition; RT and VP items: none
scheduled specifically for the window length. Proposed in §14 Q3: E17 B3's coverage analysis by rule (raw vs
deseasonalised) and by TF, on fresh data.

### J. APEX integration
M09 (shock, shockAge, validity flag) → M16 (label), M20 (cone status), M23 (V check), M26 (chips). CONTEXT-ONLY
[LEDGER row 101]: blocks new markers for ⌈H/4⌉ bars and never sets direction; it widens nothing directly, because the
cone re-anchors and the shock is a reason code only [ARCH line 719, §12 line 920]. LEDGER row 101's note "widens the
cone and feeds tradeability" is superseded by ARCH on this point (D6, §12).

### K. Sources
[MATH F-20]; [ARCH line 719, §12 line 920, R-86]; [E17 B3, B4]; [atlas 09 abnormal-move entry, R6-T2, R6-T7];
[LEDGER row 101]; Ederington & Lee (1993) [PR, study-verified]; **[V1-chk]**.

---

## 9. Event, gap and break variance

### A. Concept
Some variance is scheduled (releases, the open) or structural (the daily halt, weekends, holidays, rolls). It arrives
as a jump between bars or a burst inside one bar. [L1/L3]

### B. Foundation
KB29 §3 holds the release-variance literature and tests; KB23 §8 holds the futures halts, weekends and gaps; this
section records only how they enter the volatility measurements.

### C. Mechanism
A jump between bars is invisible to intrabar estimators and visible to TR; an event inside a bar raises that bar's TR
and, through RMA, ATR for about 13 bars; an unpredicted closure (holiday) lands in an ordinary slot. [L4]

### D. Mathematics
- Event inputs must be stated in variance: a release-hour *range* ratio R becomes a variance multiplier ≈ R²
  [study: ict_time §0 item 8].
- Event windows (F-25): [e − pre, e + post) with A-FOMC (5, 120) min, A (5, 45), B (2, 15); the POOR part of a tier-A
  window is [e − pre, e + 15 min).
- M01: GAP = abs(O_t − C_{t−1}) > 4·A_{t−1}; HOLE = a break > 4 h inside a session (F-06).

### E. Data
K5 (NQ 1m 2022-12 → 2025-12, 771 weekdays; 15 CME roots 2026 quarter; official calendars); asset_specific and
x1_implied_vol lenses; KB23 §8 [K4-T4] gap tables.

### F. Implementation
Manual event list (empty by default, "event risk unknown" until filled; KB29 §5); F-24 break calendar (CME halt
17:00-18:00 ET, weekend Fri 17:00 → Sun 18:00 ET; holidays not predicted); THIN_WINDOW 16:00-18:00 ET on CME (E12 A4,
C3).

### G. Reliability — results
- Release minute variance ratio VR(1): CPI 35.0 [19.8, 58.8], NFP 18.5 [10.1, 31.4], FOMC 39.8 [19.6, 73.0]; the
  release hour 3.4-4.0×; 08:30 ET is the largest unconditional 1m volatility jump on NQ (rank 1 of 1,020 minutes)
  [K5-T1, T2; KB29 §0.1]. [L2]
- The 08:30 CPI/NFP bar carries 3.9× (median 6.7×) the variance of the same hour on other days; the FOMC 14:00 bar
  4.8× (median 8×) [study: x1_implied_vol §0 item 6]. [L2]
- The H3 abnormal-move detector at k = 4 flags 2.41 false events per control day; 98% of weekday flags are not at a
  listed release [K5-T3]. A volatility spike is not evidence of news. [L2]
- The CME 18:00 reopen bar holds 11-21% of raw F-20 shocks on CL and GC 5m **[V1-chk]**. [L2]

### H. Failure
Unlisted holidays and early closes (F-24); NFP dates moved by government schedule changes [study: asset_specific];
pre-release windows are fragile in width (KB29 §0.2 item 3).

### I. Validation
X-DST and red-team tests 9-11 (overnight, DST, holiday) [VALIDATION_PLAN]; KB29 §3.I.

### J. APEX integration
M14 (event windows), M12 (breaks, THIN), M01 (GAP, HOLE), M22 (survival-weighted break costs, A-3). Event information
is variance and abstention, never direction [KB29 §0.2].

### K. Sources
[KB29 §0, §3, §5]; [KB23 §8]; [MATH F-06, F-24, F-25]; [study: ict_time §0, x1_implied_vol §0, asset_specific];
**[V1-chk]**.

---

## 10. Implied volatility, the volatility risk premium, term structure and skew

### A. Concept
Option prices imply a forward variance (IV); its excess over realised variance is the volatility risk premium (VRP);
the IV curve across maturities is the term structure, across strikes the skew (spec §9). [L2]

### B. Foundation
Poon & Granger (2003) review: IV beats historical models in most of 93 studies; VIX1D beats HAR at one day (Albers
2025); Carr & Wu (2009) on the VRP [PR, study-verified via x1_implied_vol and atlas 09 §9; Albers and Carr & Wu
search-verified in the Phase 3b review].

### C. Mechanism
IV is a risk-neutral expectation plus a premium, so raw IV overstates realised variance; when the term structure
inverts (stress), the premium shrinks. [L4]

### D. Mathematics
Geometric blend of a realised level L and IV: σ² = L^{1−w}·(κ·IV²)^w with a unit-preserving κ [study: x1_implied_vol
X1-1]. The study's fitted sd scale: about 0.70 for VIX and 0.83 for VIX1D.

### E. Data
The lab has VIX-family dailies (`VIX_1D`) and no option chains, no open interest, no skew data
(SPEC_RECONCILIATION data inventory). The study used Cboe index histories.

### F. Implementation
Pine can request an IV index as a symbol; alignment decides whether it helps: `request.security(sym, "D", close[1],
lookahead_on)` on an RTH-only index returns the day-before-yesterday's close from 16:15 to 09:30 [study:
x1_implied_vol §0 item 3].

### G. Reliability — results [study: x1_implied_vol §0, lens tests]
- Against the clock-aware realised level, IV alone is worse (−1.5 to −6%); a blend with w = 0.25-0.5 adds +0.3 to
  +1.6% log-loss intraday (ES 1H +0.5-0.6%, RTY 1H +1.3-1.6%, NQ and ES 5m n.s.). [L2]
- Daily: 1-day touch on SPX, VIX1D −5.4% log-loss vs ATR14; HAR + VIX1D raises next-day range-variance R² from 0.32
  to 0.50. [L2]
- VRP: realised daily variance is 0.51-0.66 × VIX² and 0.75 × VIX1D²; the scale is about 0.63 in contango and 0.90
  in backwardation. [L2]
- Ledger summary: "IV +0.3 to +1.6% intraday over the clock" [LEDGER row 107]. [L2]

### H. Failure
Stale daily alignment; RTH-only index vs 24-hour futures; VIX1D's own intraday methodology artefact (rises during RTH,
falls outside) [study: x1_implied_vol]; no skew or term-structure data for most roots.

### I. Validation
X1-1 … X1-3 proposals in the lens; none pre-registered in VALIDATION_PLAN.

### J. APEX integration
Not used in v1, because the intraday gain is second-order and needs a clock-aware realised level the engine does not
ship (A-8). OPTIONAL-OFF / research [LEDGER row 107]. Volatility indices as context: KB29 §2.9 and atlas 15 I15/I20.

### K. Sources
Poon & Granger (2003); Carr & Wu (2009); Albers (2025) [study-verified]; [study: x1_implied_vol §0]; [LEDGER row 107];
[KB29 §2.9]; [atlas 15 I15, I20].

---

## 11. Volatility-adjusted movement (spec §9.2)

### A. Concept
Every movement quantity the engine shows or tests is divided by the unit: displacement / ATR, target distance / ATR,
stop distance / ATR, range expansion / historical range, current / baseline volatility. [L2]

### B. Foundation
§3; the Brownian reach law makes ATR-scaled distance the sufficient statistic for driftless reach (E3, E6).

### C. Mechanism
Normalising by a trailing unit removes the instrument's scale and most of the regime's, leaving the clock and
mean reversion (§3 C).

### D. Mathematics
| Quantity | Engine form | Where |
|---|---|---|
| Target distance | d = abs(P − C)/A; band [0.25, 6] for markers | F-30, ARCH §12 |
| Stop distance | ≥ 0.5 ATR structural stop | ARCH §0 item 8 |
| Displacement | body or range ≥ k·A′ (A′ = the R-7 unit) | KB06 §11; ARCH R-7 |
| Current / baseline | lvr = ln(A/Ā) | F-03 |
| Range expansion | π, g | F-16 to F-19 |

### E.-F. Data and implementation
M02 computes the units once per bar; every module reads them (ARCH §3.1).

### G. Reliability
Distance in ATR is the one robust predictor of reach (E3 H1-H6 fail beyond it; ARCH §0 "only four things carry
information"). [L2]

### H. Failure
ATR lag after shocks (§8); clock-blind units intraday (§5).

### I. Validation
Covered by E3/E6/E17 and the M21 calibration audit.

### J. APEX integration
M02 → all modules. INCLUDE-CORE.

### K. Sources
[ARCH §0]; [MATH F-03, F-30]; [KB06 §11]; [KB07 §7].

---

## 12. Definition differences (which governs)

| # | Topic | This folder's sources say | ARCH / MATH say | Governs |
|---|---|---|---|---|
| D1 | The volatility unit | Atlas 09 recommends a per-chart forward unit u_H chosen among {ATR14, √(ATR14·ATR100), clock V(H)} with a GK+gap fast/slow level; K1-T3c finds the GK+gap × clock form best in 34/36 cells | ATR14 distances; blended u for the prior key (C-02); GK+gap OPTIONAL-OFF; "ATR14 / blended unit stays the shipped unit" (row 104); clock OFF (A-8) | ARCH |
| D2 | The clock in the reach level | Ledger C-02 text: one causal clock factor, ON on charts ≤ 1h ("provisional") | A-8: OFF; clause (e′) guards the label; RT-7 decides | ARCH (A-8 is later than C-02) |
| D3 | Shock definition | Atlas 09: deseasonalised robust log-TR z ≥ adaptive Z* (floor 3); "deseasonalise first, else every session open is abnormal" | F-20: raw TR ≥ 3·A[1]; window ⌈H/4⌉ | ARCH. **[V1-chk]** quantifies the difference (§8 G) |
| D4 | Volatility state rule | Atlas 09 #4: z of ln(L_f/L_s), ±0.43 / ±0.30, dwell 3 | E4 Hys-B on pct_ds (≤ 1h) / pct_raw (> 1h), C-01 resolved | ARCH; the z-axis is RT-1 only |
| D5 | Number of regime states | Spec §9.1: seven states (extremely low … extreme, transitioning) | vState has four values; π and g carry the continuous information | ARCH (E4: the continuous value beats any discretisation) |
| D6 | Cone widening after shocks | Atlas 09: gate widening per TF by VOL-X5; "the 1H effect is too small to justify it". LEDGER row 101 note: "widens the cone and feeds tradeability" | F-20 blocks new markers for ⌈H/4⌉ bars on every TF; the cone re-anchors but is not widened | ARCH |

---

## 13. Red-team notes (what could make this document wrong)

- The clock sizes (§5 G) come from one 2026 quarter for most CME roots; the NQL history is 2022-2025. A different
  quarter could move them by tens of percent; the 09:30 dominance is not in doubt.
- **[V1-chk]** uses data as stored (no `clean`, no `drop_thin`), so roll days and data holes are included. That
  inflates shock counts slightly on all series; it cannot create the open concentration. The 1h ES set is one year.
  BTC 1h starts in 2012 (an illiquid era); the BTC 5m slice starts 2023.
- The synthetic clock-only walk uses ES's *median* TR per slot, which understates the open's mean ratio, so 4.2 per
  1,000 is a lower bound on the clock's share.
- KB17 T3c is post hoc and exploratory; its 34/36 is not a pre-registered result.

---

## 14. Open questions

1. **VOL-X11 / RT-1:** does the deseasonalised z-axis dominate Hys-B on persistence and reach-level information? (C-01)
2. **RT-7:** does a causal clock factor in the reach level improve fresh-data calibration enough to turn A-8 ON?
3. **Shock window (new, from [V1-chk]):** which rule (raw F-20 or slot-deseasonalised) better predicts cone
   under-coverage, by TF and H, on fresh data? Is a 15-bar window on 1h at H = 60, which removes 27-33% of 1h bars,
   supported by any 1h under-coverage measurement (E17 B3 reports −1 pp at 1h H = 20 and +0.3 pp, i.e. no
   under-coverage, at 1h H = 60)?
4. Does the cone's PROVISIONAL cap (A-44) lift on fresh CME data (VP-D4), and is the failure a clock effect (fixable
   by a clock-keyed ring) or a fat-tail effect?
5. Is vol-of-vol widening of the cone useful (untested; LEDGER row 107)?
6. Does the BTC shock-continuation lean (+0.21 ± 0.06) replicate on other coins and venues (VOL-X5b)?
7. Which part of the 1h H = 20 state information (+0.043, Holm 0.27) survives on fresh data?

---

## 15. Sources

**Educational (book):** Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*. Trend Research. [EDU,
study-verified]

**Peer-reviewed** (verification status as recorded by the citing document):
- Parkinson, M. (1980). The extreme value method for estimating the variance of the rate of return. *Journal of
  Business* 53(1). [PR, study-verified]
- Garman, M. B. & Klass, M. J. (1980). On the estimation of security price volatilities from historical data.
  *Journal of Business* 53(1). [PR, study-verified]
- Rogers, L. C. G. & Satchell, S. E. (1991). Estimating variance from high, low and closing prices. *Annals of Applied
  Probability* 1(4). [PR, study-verified]
- Yang, D. & Zhang, Q. (2000). Drift-independent volatility estimation based on high, low, open, and close prices.
  *Journal of Business* 73(3). [PR, study-verified]
- Engle, R. F. (1982). *Econometrica* 50(4), 987-1007. [PR, atlas-verified]
- Bollerslev, T. (1986). *Journal of Econometrics* 31(3), 307-327. [PR, atlas-verified]
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics*
  160(1), 246-256. [PR, atlas-verified]
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *Journal of Empirical Finance* 4. [PR, study-verified]
- Engle, R. F. & Sokalska, M. E. (2012). Forecasting intraday volatility in the US equity market. *Journal of
  Financial Econometrics* 10(1). [PR, study-verified]
- Ederington, L. H. & Lee, J. H. (1993). How markets process information: news releases and volatility. *Journal of
  Finance* 48(4). [PR, study-verified]
- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *Journal of Financial
  Econometrics* 7(2). [PR, study-verified]
- Hamilton, J. D. (1989). *Econometrica* 57(2). [PR, study-verified]
- Poon, S.-H. & Granger, C. W. J. (2003). Forecasting volatility in financial markets: a review. *Journal of Economic
  Literature* 41(2). [PR, study-verified]
- Carr, P. & Wu, L. (2009). Variance risk premiums. *Review of Financial Studies* 22(3), 1311-1341. [PR,
  study-verified; search-verified in the Phase 3b review]
- Albers, S. (2025). A new star is born: does the VIX1D render common volatility forecasting models for the US equity
  market obsolete? *Journal of Futures Markets* 45(11), 2092-2108. [PR, study-verified via x1_implied_vol;
  search-verified in the Phase 3b review. Earlier drafts of this document listed it as a preprint; the SSRN version
  (2023) was the working paper]

**Practitioner:** Crabel, T. (1990). *Day Trading with Short Term Price Patterns and Opening Range Breakout* (NR7)
[PH, study-verified]; the TTM squeeze (Carter) [PH, unverified: atlas 09 §9 lists the original specification as
unverified].

**Official documentation:** Pine Script v6 reference (`ta.tr`, `ta.atr`, `ta.rma`, `ta.percentrank`,
`request.security`) [DOC, atlas-verified via the local mirror].

**Project sources:** atlas 09 (entries, R6-T1/T2/T7, §7-§9); atlas 15 I15/I20; E1, E3, E4 (§4.2, §5.1, §6.1-§6.5,
R10.2), E12 (A4, C3), E15 (D3.3, D3.7), E16 (EX_COMPRESS), E17 (B3, B4, R10.5); KB16; KB17 (§0, §5 G5, §8, §9);
KB23 §8; KB29 (§0, §2.9, §3, §5); lenses quant_pot, quant_regime, ict_time, session_stats, asset_specific,
x1_implied_vol; ARCH (§0, §3.1, §6.3, §12, A-3, A-8, A-44, R-7, R-32, R-73, R-86); MATH (F-01 to F-06, F-16 to F-20,
F-24, F-25, F-30, F-34, F-36 to F-39); LEDGER (rows 97-107, C-01, C-02); VALIDATION_PLAN (RT-1, RT-7, AI-V2, X-DST,
VP-D4, DEV-11).

**This document's check:** `checks/shock_rule_rates.py` → `checks/shock_rule_rates.out.txt` **[V1-chk]**.
