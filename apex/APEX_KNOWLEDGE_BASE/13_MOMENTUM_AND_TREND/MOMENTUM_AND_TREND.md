# 13 · Momentum and trend: moving averages, oscillators, vote inflation, consolidated factors, divergence, trend strength and state, time-series and intraday momentum, stretch, drift

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 13. Role: knowledge-base writer, momentum and trend. Scope: moving-average systems and
their slopes, separations and crossovers; the oscillator family (RSI, stochastics, MACD, ROC, CCI, DMI/ADX, Williams
%R, TSI); their redundancy and the vote-inflation it causes; consolidated factors and their out-of-sample value;
divergence; trend strength, efficiency and the engine's trend state; persistence statistics (variance ratio, Hurst);
time-series momentum at daily horizons and intraday momentum; stretch and exhaustion; forecast drift. Key:
`KB13_momentum_trend`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §11 ("Trend intelligence": moving-average systems, EMA,
SMA, WMA, HMA, VWMA, KAMA, DEMA, TEMA, adaptive averages, slope, separation, crossovers, persistence, strength,
exhaustion; "Do not add every moving average to the production engine"), §11.1 (directional movement: "A signal from
RSI and stochastic RSI should not automatically count as two independent confirmations"), §11.2 (divergence: "a warning
or condition, not proof of a reversal"), §10 (momentum persistence, mean reversion, trend persistence, return
autocorrelation), §10.1 (regime-specific statistics), §1.3 (evidence levels) and Part XXIII §31 (the A-K template).
Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§12 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n, AI-n]** and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**.

**Companion documents (cross-referenced, not repeated):**
- `17_TIME_SERIES/TIME_SERIES.md` **[KB17]** §10: trend persistence, variance ratios and Hurst as statistics; §3:
  autocorrelation tests.
- `12_VOLATILITY/VOLATILITY.md` **[KB12]**: the units every momentum feature is divided by; compression and expansion.
- `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` **[KB06]**: swing-based trend (HH/HL), BOS/CHoCH, displacement (§11),
  exhaustion (§15). This document owns indicator-based trend; KB06 owns structure-based trend.
- `10_PRICE_ACTION/PRICE_ACTION.md` **[KB10]**: Dow theory (§6), trendlines and regression channels (§10).
- `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` **[KB11]**: VWAP and volume-price divergence.
- `28_INTERMARKET/INTERMARKET.md` **[KB28]**: multi-timeframe trend agreement (the same redundancy argument across
  timeframes).
- `30_SESSION_RESEARCH/SESSION_RESEARCH.md` **[KB30]**: intraday momentum as a session-timing effect.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §11 moving averages, slope, separation, crossovers, adaptive averages | §2 |
| §11.1 RSI, Stoch, StochRSI, MACD, ROC, CCI, Momentum, DMI, ADX, W%R, TSI; their relationships | §3 |
| §11.1 "not two independent confirmations" | §4 |
| §11 "select features only where they contribute distinct information"; §10.1 regime-specific statistics | §5 |
| §11.2 divergence (regular, hidden, multi-swing, price-momentum) | §6 |
| §11 trend strength, trend persistence; §10 trend persistence | §7 |
| §10 momentum persistence (academic time-series momentum; intraday momentum) | §8 |
| §11 trend exhaustion; §10 mean reversion | §9 |
| §10 market efficiency; the forecast drift | §10 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 10 …]**, **[atlas 09 …]**, **[atlas 14 …]** | `apex/MARKET_KNOWLEDGE_BASE/10_momentum.md`, `09_volatility.md`, `14_multi_timeframe.md` (frozen; cited by entry). Atlas tests carry **[R6-Tn]**. |
| **[E1]**, **[E4 …]**, **[E9 …]**, **[E15 …]**, **[E16 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md`: `quant_regime`, `quant_pot`, `bias_dol`, `price_action`, `ict_time`. |
| **[M1-chk]** | This document's own check, `checks/er20_state_definitions.py` (§7 G). |
| **L1-L5** | Evidence level, spec §1.3 (L5 = hypothesis, never stated as fact). |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[atlas-verified]**, **[study-verified]**, **[unverified]** | Verification status as recorded by the citing document. |
| **[publisher-verified 2026-12-17]**, **[source-opened 2026-12-17]** | Added by the CR-6 citation pass. Publisher-verified: the journal's own page was opened and the venue, volume and pages read from it. Source-opened: the arXiv record (and, where stated, the full text) was opened; a preprint stays [PRE]. |

**What this document does not repeat.** Atlas 10 (about 760 lines) holds one entry per indicator with Pine sketches,
the R6-T4/T5/T6 tables and the MOM-X1…X8 designs. E9 holds the 15-dataset tables. This document adds: (i) one A-K
treatment per spec topic, with the engine rule that governs; (ii) how E9, E4, E15 and E16 overturned atlas 10's
"learned weights" recommendation; (iii) one check of my own that measures how far the two written ER20 trend-state
definitions disagree (§7 G); (iv) the definition differences and which governs (§12); (v) what is still unknown (§14).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | How many independent numbers do the classic trend/momentum indicators carry? | About three. 22 directional features have an eigen participation ratio of 2.51-2.75 in all 15 datasets; PC1 explains 55-59%; 68 of 231 pairs are redundant (dist20~RSI 0.98, slope50~MACD 0.98, RSI~DI difference 0.93). | [E9 Q1]; [atlas 10 §4.2] |
| 2 | Why are they redundant? | Every signed trend indicator is a kernel on past price changes; two kernels correlate by their overlap, ρ = Σa_i b_i / √(Σa_i² Σb_i²), which matches measured correlations within about 0.02 on futures, crypto and indices. The redundancy is mathematical. | [atlas 10 §4.1, R6-T6] |
| 3 | What does counting them as votes do? | Ten classic votes have N_eff ≈ 1.9-2.0; all ten agree on 24.5-29.6% of bars against 0.19-0.35% if independent (76-144×); the hit rate is flat in the vote count. | [E9 T5]; [LEDGER row 90] |
| 4 | Do any of them, or any combination, predict direction at APEX horizons? | No. 0 of 38 signals useful at H = 20 and 0 of 38 at H = 60 (15 datasets, OOS); 0 P-IC in 570 OOS tests at H = 20; no regime gives a reliable sign (5 of 240 Holm-significant differences, the chance level). | [E9 Q3, D2]; [LEDGER rows 91, 103] |
| 5 | Is RSI divergence a reversal signal? | No. 0 of 12 tests pass; CME confirmed-pivot divergences reverse first 50.5% vs 50.2% without divergence. | [E9 Q4]; [LEDGER row 92] |
| 6 | Is a trend/range label persistent or predictive? | Its persistence equals its own window mechanics on direction-randomised data; it does not set the sign of momentum vs reversion. The engine's percentile ER20 state labels about 31% of bars TREND on every series, a Gaussian random walk included. | [E4 R5]; **[M1-chk]** |
| 7 | Does momentum exist anywhere? | Yes, at 1-12 month horizons (time-series momentum), decaying since 2009 for fast signals on small-tick contracts; and as an intraday *session* effect on US index products, which no OHLCV family turns into a profit after costs. Neither is at APEX's 20-120-bar horizons. | [atlas 10 TSMOM, intraday entries]; [study: ict_time §0 item 8] |
| 8 | Should the forecast carry momentum drift? | No. The legacy 50-bar drift was the largest single probability error: removing it improved log-loss by 3.66% (CI +2.99 to +4.32) on all six symbols; regression extrapolation is 7-118% worse than the random walk. | [LEDGER row 96]; [E1]; [MATH F-36] |

**What APEX does** (ARCH governs; this document documents, it does not change):
- **INCLUDE-CORE:** nothing directional. The ER20 trend state (M08, F-21) is computed, weight 0.
- **CONTEXT-ONLY:** the ER20 state as a label (`trState`); trend/range labels in M16 [LEDGER rows 91, 93, 102].
- **OPTIONAL-OFF:** the "EXTENDED" stretch descriptor; a divergence warning label [LEDGER rows 92, 94].
- **EXCLUDE:** every oscillator as a vote (row 90); divergence as a signal (row 92); per-chart learned momentum weights
  (row 95, C-14); momentum or regression drift in the forecast (row 96); regime-adaptive weights (row 103).

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M08 Trend Engine:** ER20 hysteresis state, descriptive, weight 0; drift ≡ 0 → M16, M26 (ARCH row 08).
- **M16 Regime Engine:** the label "<vol state> · <trend state> · abnormal" (R-86).
- **M20 Forecast Engine:** the Expected Path P^E_t(k) = C_t (zero drift; F-36).
- **M26 Debug:** `trState` export.
- **Not fed:** M17 ranking, M18 direction, M23 signal. ARCH §0 table: "TREND / MOMENTUM | ER20 state (M08) | 0 | none |
  none | E9 (0/38; 2.6 effective dimensions)".

**Notation:**

| Symbol | Meaning |
|---|---|
| Δ_t | C_t − C_{t−1} |
| A | ATR14 (KB12 §2) |
| E_k | EMA of close, length k, α = 2/(k + 1) |
| ER_n | Kaufman efficiency ratio abs(C_t − C_{t−n}) / Σ_{i=0}^{n−1} abs(Δ_{t−i}) ∈ [0, 1]; sER_n the signed version |
| IC | Spearman rank correlation of a feature with the forward H-bar return in ATR units |
| P-IC | an IC the pre-registered rule calls "useful" (E9 A8) |
| N_eff | effective number of independent votes, K/(1 + (K − 1)ρ̄) for K votes with mean correlation ρ̄ |

---

## 2. Moving averages: SMA, EMA, WMA, HMA, VWMA, KAMA, DEMA, TEMA; slope, separation, crossovers

### A. Concept
A moving average is a linear (or adaptive) filter of past prices. Trend readings built from it are price minus the
average, the average's slope, the separation of a fast and a slow average, and their crossovers. [L2]

### B. Foundation
Levine & Pedersen (2016, *Financial Analysts Journal* 72(3), 51-66): time-series momentum and moving-average
crossovers "are equivalent representations in their most general forms", and capture "the Hodrick-Prescott (HP)
filter, the Kalman filter, and all other linear filters" [PR, atlas-verified (abstract)]. Kaufman's adaptive moving
average uses the efficiency ratio as its smoothing control [PH, study-verified].

### C. Mechanism
Any zero-sum filter of prices is a weighted sum of past price changes. Its value is positive when recent changes were
mostly positive under its weighting. Different averages differ only in the weighting shape (box, exponential, linear,
"hump" for a separation). The claimed mechanism for a trend signal is persistence of order flow; the measured
persistence at APEX horizons is nil (§5). [L4]

### D. Mathematics
For a filter with weights a_k summing to zero, Σ_k a_k C_{t−k} = Σ_{i≥0} b_i Δ_{t−i} with b_i = Σ_{k≤i} a_k
[atlas 10 §4.1]:

| Indicator | Kernel b_i on Δ_{t−i} | Shape |
|---|---|---|
| ROC_n | 1 for i < n | box |
| Price − EMA_n | (1 − α)^{i+1} | exponential |
| EMA_f − EMA_s (separation, MACD line) | (1 − α_s)^{i+1} − (1 − α_f)^{i+1} | hump, zero at lag 0 |
| OLS slope over n | 6j(n − j)/(n(n² − 1)), j = n − 1 − i | parabola |
| Signed ER_n | box / box of abs(Δ) | normalised box |

Under independent increments, the correlation of two features is their kernel overlap ρ(a, b) = Σa_i b_i /
√(Σa_i² · Σb_i²). DEMA = 2E − E(E) and TEMA = 3E − 3E(E) + E(E(E)) are further linear combinations of exponential
kernels; HMA is a combination of WMAs; VWMA weights changes by volume; KAMA's α varies with ER, so it is nonlinear but
still a weighted sum of past changes at each bar.

### E. Data
R6-T6 (kernel theory vs measured Spearman): ES 5m, NQ 5m, ES 1H, BTC 1H, SPX daily [atlas 10 §4.1]. E9: 15 datasets
(NQ 5m/15m/1h 2022-12 → 2025-12; ES/YM/RTY/NQ 5m 2026 quarter; ES/YM/RTY 1h 2025-03 → 2026-04; 6E/6B 5m; BTC 1h/4h/1d
2016-2025), first 600 bars dropped [E9 A1].

### F. Implementation
Pine has `ta.sma`, `ta.ema`, `ta.wma`, `ta.hma`, `ta.vwma`, `ta.rma`, `ta.alma`, `ta.linreg` [DOC]. None is used as a
directional input in APEX. EMAs appear only inside E9's TREND/STRETCH definitions (research) and E16's setup
definitions (rejected).

### G. Reliability — results
| Pair | Theory (iid) | ES 5m | ES 1H | BTC 1H | SPX D |
|---|---|---|---|---|---|
| ROC20 vs price − EMA20 | 0.86 | 0.86 | 0.85 | 0.86 | 0.85 |
| EMA20−50 vs 50-EMA slope (10 bars) | 0.97 | 0.97 | 0.97 | 0.97 | 0.98 |
| EMA20−50 vs MACD 12/26 | 0.89 | 0.87 | 0.88 | 0.88 | 0.90 |
| MACD 12/26 vs 50-EMA slope | 0.96 | 0.95 | 0.96 | 0.95 | 0.96 |
| ROC20 vs EMA50−200 | 0.21 | 0.17 | 0.20 | 0.20 | 0.34 |

Source: [atlas 10 §4.1, R6-T6]. The only material deviation is the slow pair on SPX daily (+0.13 above theory), where
serially dependent increments make distant kernels correlate *more*, which strengthens the case for consolidation. [L2]

### H. Failure
Treating two averages, or an average and its slope, as two confirmations. Crossover systems are a sign of a hump
kernel; they add no information beyond the separation itself.

### I. Validation
Done (R6-T6, E9 Q1). Nothing open.

### J. APEX integration
Not used, because every average is one of about three kernel families already shown to carry no directional
information at APEX horizons (E9). Not in M08 either: M08 uses ER20, which is direction-free.

### K. Sources
Levine & Pedersen (2016) [PR, atlas-verified]; Kaufman [PH, study-verified]; Pine v6 `ta.*` reference [DOC]; [atlas 10
§3 EMA entries, §4.1, R6-T6]; [E9 Q1].

---

## 3. Oscillators and directional movement: RSI, Stochastic, StochRSI, MACD, ROC, CCI, Momentum, DMI, ADX, Williams %R, TSI

### A. Concept
Bounded or normalised transforms of recent price changes, read as momentum, overbought/oversold or trend strength.
[L2 as measurements; L5 as the practitioner readings "overbought → down", "ADX > 25 → trend"]

### B. Foundation
Wilder (1978) introduced RSI, DMI and ADX [EDU, study-verified]. Their kernels are in §2 D; the oscillators add a
normalisation.

### C. Mechanism
- RSI: (RSI − 50)/50 = RMA_n(Δ)/RMA_n(abs(Δ)), an exponential kernel divided by an exponential kernel on abs(Δ).
- Stochastic %K = (C − LL_n)/(HH_n − LL_n): close location in the n-bar range; Williams %R = %K − 100 (identical up
  to sign and offset).
- StochRSI: the stochastic of RSI, i.e. a range-normalised transform of an exponential kernel.
- CCI: (TP − SMA_n(TP))/(0.015·MD_n): price minus a box average, divided by mean deviation.
- DMI ratio: the RSI form on high/low extensions; ADX: an RMA of abs(+DI − −DI)/(+DI + −DI), direction-free.
- TSI: double-smoothed Δ over double-smoothed abs(Δ), an RSI form with two exponential passes.
[atlas 10 §3; Pine v6 `ta.rsi`, `ta.stoch`, `ta.cci`, `ta.dmi`, `ta.tsi`, `ta.wpr`] [DOC]

### D. Mathematics
Every signed oscillator is (kernel on Δ)/(kernel on abs(Δ)) or (kernel on Δ)/(range): monotone in the same kernel sum
for fixed volatility. So two oscillators with similar lengths rank bars almost identically, and Williams %R and the
stochastic are the same number.

### E. Data
E9 15 datasets (§2 E); atlas R6-T4 (ES/NQ 5m, 1H, BTC, EURUSD, daily).

### F. Implementation
Built-ins exist for all of them. The engine computes none of them except as research features in the offline
harness.

### G. Reliability — results
- 68 of 231 pairs redundant (|ρ| ≥ 0.7, and ≥ 0.5 in every dataset), e.g. slope200~dist200 0.99, dist20~RSI 0.98,
  slope50~MACD 0.98, RSI~(+DI − −DI) 0.93; at the 0.5 cut there are only two clusters, momentum *change* (acc20,
  accroc, dmacdh, macdh, roc10) and *everything else* [E9 Q1]. [L2]
- Atlas clusters [R6-T4]: medium trend level (EMA20−50, 50-EMA slope, MACD line, 50-bar regression t) 0.80-0.98;
  fast momentum / stretch (price − EMA20, RSI14, DMI ratio, ROC20, sER20, 20-bar t) 0.76-0.99; momentum change (MACD
  histogram, Δ₅ of the 20-bar t) 0.72-0.76; direction-free strength (ADX, abs(sER), abs(t), R², CHOP) 0.30-0.71. PCA
  of 15 features: PC1 58-64%, first three 88-92% [atlas 10 §4.2]. [L2]
- ADX on a random walk: ADX ≥ 25 fires on about 38% of bars and keeps corr ≈ 0.22 at 28 bars [study: quant_regime, via
  E9 prior knowledge]. [L2]

### H. Failure
"Overbought/oversold" thresholds have no tested optimum (atlas 10 §9 "unverified": no RSI or MACD threshold was
tested or is recommended). StochRSI and RSI as "two confirmations" violates spec §11.1 directly.

### I. Validation
Done (E9 Q1, T5). Nothing open.

### J. APEX integration
Not used, because of E9 Q1/Q3 (redundant and without OOS value) [LEDGER row 90: EXCLUDE; "Spec: RSI and StochRSI
are not two confirmations."].

### K. Sources
Wilder (1978) [EDU, study-verified]; Pine v6 reference [DOC]; [atlas 10 §3, §4.2, R6-T4]; [E9 Q1]; [LEDGER row 90].

---

## 4. Vote counting and confluence: why agreement is not evidence

### A. Concept
"Signal when k of N indicators agree" treats N correlated readings as N independent witnesses (spec §11.1). [L4]

### B. Foundation
The variance of a mean of K equicorrelated votes is σ²(1 + (K − 1)ρ̄)/K, so the effective number of independent votes
is N_eff = K/(1 + (K − 1)ρ̄) (the Kish-type design effect; the same algebra appears for timeframe rows in MATH F-27
and KB28 §4). Naive Bayes, which adds the log-odds of each vote, overcounts by about K/N_eff. [L2]

### C. Mechanism
Correlated votes agree most of the time for mechanical reasons (shared kernels), so agreement is frequent and carries
no extra information. If the votes have no skill, a naive combination is confidently wrong in either direction. [L4]

### D. Mathematics
- E9: K = 10 classic votes, ρ̄ = 0.43-0.48 → N_eff = 10/(1 + 9·0.45) ≈ 1.9-2.0.
- Under independence with symmetric votes, P(all 10 agree) = 2·0.5^10 ≈ 0.2%; E9 computes it from the measured
  marginals as 0.19-0.35%.

### E. Data
E9 15 datasets, OOS bars [E9 T5].

### F. Implementation
None in APEX. The legacy scripts' vote patterns (k of {MA cross, MACD, RSI}; an averaged RSI+MACD+DMI composite) are
not carried forward [atlas 10 §4.3].

### G. Reliability — results [E9 T5, with R10]
- N_eff ≈ 1.9-2.0 of 10 in every dataset; all 10 agree on 24.5-29.6% of OOS bars (76-144× independence). [L2]
- The realised hit rate is flat in abs(S): S = 10 is no better than S = 1. [L2]
- The naive-Bayes "probability" ranges 0.05-0.81 while realised hit rates stay within 0.35-0.57 [E9 D4]. [L2]
- R10: only the design-effect-corrected overconfidence counts are valid, because the plain Wilson interval ignores
  the outcome overlap (design effect 7-34); the robust findings need no interval. The registered rule gives 3/15 and
  4/15 overconfident cells at H = 20/60; 6/15 and 9/15 are the exploratory sign-agnostic X3 counts [E9 B7 (b), R10]. [L2]
- E9 B7 (d): mixing momentum votes with DOL evidence turns the composite into a trend gauge [E9 D4 rule 3]. [L2]

### H. Failure
Any confluence count built from these features overstates evidence by about 5× [E9 D4 rule 1].

### I. Validation
Done.

### J. APEX integration
Not used. Engine rule: confidence comes from calibration (M21), never from agreement counts [E9 D4 rule 4]. The same
principle governs timeframe agreement (KB28 §4: n_eff,rows ≈ 2.05-2.15 of 3; F-27).

### K. Sources
[E9 T5, D4, R10]; [atlas 10 §4.3]; [MATH F-27]; [LEDGER row 90].

---

## 5. Consolidated factors and their out-of-sample value

### A. Concept
If the indicators carry about three numbers, replace them with three orthogonal factors and test whether any of the
three predicts direction. [L2]

### B. Foundation
Gram-Schmidt orthogonalisation; information coefficients with block bootstraps; Holm correction (KB16).

### C. Mechanism
If momentum existed at chart horizons it would show in at least one orthogonal factor, in at least one regime, out of
sample. [L4]

### D. Mathematics
**E9 D1 (exact, Pine-implementable):** with n(x) = clamp(x/√SMA_500(x²), −3, 3),
- TREND = avg(n(stack), n((E50 − E200)/A), n((E50 − E50[5])/(5A)), n(tstat50), n((C − C[40])/A)), where stack =
  sign(C − E20) + sign(E20 − E50) + sign(E50 − E100) + sign(E100 − E200);
- STRETCH = avg(n((C − E20)/A), n(RSI14 − 50), n((C − sessionVWAP)/A)) − 0.7128·TREND;
- MOMCHG = avg(n(acc20), n(accroc), n(dmacdh)); MOMCHG⊥ = MOMCHG + 0.0693·TREND − 0.7244·STRETCH (exploratory).

**Atlas 10 alternative (T, M, S⊥):** one trend level T, one momentum change M, and the residual stretch S⊥ = S − β_T T −
β_M M with trailing 500-bar betas, tanh-bounded; Pine has no `math.tanh`, so it is written out [atlas 10 consolidated
entry]. After orthogonalisation all pairwise abs(ρ) ≤ 0.02 in-sample and ≤ 0.06 with causal betas [R6-T5, R6-T7].

### E. Data
E9 (§2 E); E15 (ablation on 12 datasets); atlas R6-T4/T5/T7.

### F. Implementation
None in the engine. E9 D3: TREND may be shown as one descriptive state (up/flat/down from its sign and abs(TREND) ≥ 1);
the architecture shows the ER20 state instead (§12 D2).

### G. Reliability — results
- **E9 Q3:** 0 of 38 signals "useful" at H = 20 and 0 of 38 at H = 60. At H = 20 there is no P-IC in 570 OOS tests;
  4.6% have abs(z) > 1.96, the null rate (IS: 20%). The 24 nominal P-ICs at H = 60 are one market episode (CME 1h
  Dec 2025 → Apr 2026; reversion-signed ICs −0.10 to −0.39 on YM/RTY 1h); with calibrated sampling SDs the count is
  0 to 13 depending on the null model, all in that episode [E9 §0 item 3, R10]. [L2]
- No feature adds OOS value over a TREND-only baseline: 0 of 24 models × 2 H; a 22-feature ridge loses 0.008-0.014 IC
  [E9 T4]. [L2]
- No regime gives any factor a reliable sign: 5 of 240 Holm-significant regime differences, the chance level [E9 D2;
  LEDGER row 95, 103]. [L2]
- E15: TREND/MOMENTUM feature groups matter in 0-1 of 12 datasets in the model ablations [LEDGER row 91]. [L2]
- Atlas 10 §4.4 (before E9): intraday ICs within ±0.03 at H = 12 on 5m; BTC 1H M⊥ +0.047 ± 0.009 and S⊥ −0.053 ±
  0.007 (8 years, one asset); daily indices slow trend +0.05 to +0.07; trend features added to distance geometry never
  improved OOS log-loss by more than 0.25%. [L2]

### H. Failure
Fitting a model to the CME 1h Dec 2025 → Apr 2026 reversion episode [E9 D2]. Using the frozen MOMCHG (not orthogonal
to STRETCH, median abs(ρ) 0.50).

### I. Validation
Done. Atlas 10's MOM-X experiments that would learn per-chart weights are superseded by E9 and E15 (C-14).

### J. APEX integration
Not used, because E9 found no OOS value for any factor in any regime. TREND, MOMCHG and STRETCH are all weight 0
[E9 D3]; per-chart learned momentum weights: EXCLUDE (row 95, C-14).

### K. Sources
[E9 D1-D3, Q2-Q3, T4, R10]; [E15 ablation via LEDGER row 91]; [atlas 10 consolidated entry, §4.3-§4.4, R6-T4/T5/T7];
[LEDGER rows 91, 95, 103, C-14].

---

## 6. Divergence: regular, hidden, multi-swing, price-momentum

### A. Concept
Price makes a new swing extreme while an oscillator does not (regular), or the reverse at a pullback (hidden); read
as a reversal (regular) or continuation (hidden) warning (spec §11.2). [L5 as a reversal claim]

### B. Foundation
Practitioner theory; the spec itself calls it "a warning or condition, not proof of a reversal".

### C. Mechanism
An oscillator is a normalised kernel (§3), so a lower RSI at a lower price low means the most recent changes were less
negative on average than at the earlier low: a deceleration. Deceleration is not mean reversion unless price changes
are negatively autocorrelated, which they are not at these horizons (KB17 §10). [L4]

### D. Mathematics
E16 RV_DIVERG (bullish): a confirmed swing low at pivot bar i (confirmed i + 3 ≤ t) with L_i < L_i′ (the previous
confirmed swing low within 60 bars) and RSI14_i > RSI14_i′ + 2; trigger the first C_t > H_i for t ∈ [i + 3, i + 10]
[E16 setup table]. E9 Q4 uses confirmed pivots and compares with the same price pattern without divergence.

### E. Data
E9 (15 datasets); E16 (CME and BTC families, 59 setup × TF cells overall).

### F. Implementation
None. A pivot must be confirmed before a divergence is known; computing it at the swing bar is look-ahead (the public
SMT study in KB28 §7 shows the same artefact).

### G. Reliability — results
- 0 of 12 pre-registered tests pass; on CME confirmed-pivot divergences reverse first 50.5% of the time vs 50.2% for
  the same pattern without divergence (base 50.0%); the 20/60-bar mean difference is −0.01 to −0.08 ATR, CIs include 0
  [E9 Q4]. [L2]
- BTC is mixed: +4.3 to +4.6 pp reversal-first, but a mean move of −0.23 to −0.46 ATR in the *continuation* direction
  [E9 Q4]. [L2]
- E16: no setup qualifies among 59 cells, divergence included; before costs every setup equals a random entry with
  the same stop and target geometry [E16 via KB10 §0 row 10; LEDGER row 92]. [L2]

### H. Failure
Unconfirmed pivots (look-ahead); multi-swing divergences multiply the number of tests without a new mechanism.

### I. Validation
Done (E9 Q4, E16).

### J. APEX integration
Not used as a signal (EXCLUDE); a warning label "pattern only, no measured edge" is OPTIONAL-OFF [LEDGER row 92;
E9 D3]. Volume-price divergence: KB11.

### K. Sources
[E9 Q4, D3]; [E16 RV_DIVERG]; [LEDGER row 92]; [atlas 10 divergence entry].

---

## 7. Trend strength and the engine's trend state: ER20, ADX, CHOP, variance ratio, Hurst

### A. Concept
A direction-free measure of "how trending" the recent path is, and a label (TREND / TRANSITION / RANGE) derived from
it (spec §11 "trend strength", §10 "trend persistence"). [L2 measure; L4 label]

### B. Foundation
- Kaufman efficiency ratio [PH, study-verified].
- Under a driftless random walk ER_n ≈ abs(Z)·√(π/(2n)), so a threshold with false-positive rate α is θ_n(α) =
  z_{1−α/2}·√(π/(2n)); for n = 20, θ(10%) = 0.46, θ(5%) = 0.55 [atlas 09 efficiency entry, from study: quant_regime
  1.1]. R10 simulation: ER20 ≥ 0.46 on 9.8% of Gaussian bars, 9.4% GARCH, 11.7% tick-rounded, 15.3% Student-t3, so
  0.46 is an approximate 10-15% noise floor [atlas 09].
- Variance ratio VR(q) = Var(R_q)/(q·Var(r)) ≈ 1 + 2Σ_{j=1}^{q−1}(1 − j/q)ρ_j (Lo & MacKinlay 1988, *Review of
  Financial Studies* 1(1)) [PR; KB17 §10 B marks it unverified in that session]; Hurst via VR(q) ≈ q^{2H−1} [EDU].

### C. Mechanism
A high ER means the last 20 changes mostly had one sign. On a random walk this happens by chance at a known rate; a
label is informative only if the market produces it more persistently or more predictively than chance. [L4]

### D. Mathematics
- **Engine (F-21):** ER_t = abs(C_t − C_{t−20})/Σ_{i=0}^{19} abs(C_{t−i} − C_{t−i−1}) (0 if the denominator is 0);
  erPct = percentrank(ER, 500); TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40; else TRANSITION; dwell 5;
  na until bar 520 (R-80). Marked spec-fill AI-15 (ARCH M08 names no thresholds).
- **Atlas 09 #7 (quoted by LEDGER row 93):** TREND(sign) enter ER ≥ 0.46, stay while ER ≥ 0.36 and the sign is
  unchanged; RANGE enter ER < 0.15, stay while < 0.20; else MIXED; a change needs 2 confirming bars and ≥ 5 bars since
  the last change.
- The two are different kinds of rule: F-21 is **relative** (efficient compared with this chart's last 500 bars); the
  atlas rule is **absolute** (efficient compared with what a random walk produces 90% of the time).

### E. Data
E4 R5 (1h CME, 5m CME, BTC; sign-flip null); **[M1-chk]** on NQL 1h (2022-12 → 2025-12), ES 1h (2025-03 → 2026-04),
BTC 1h (last 60,000 bars), NQL 5m (last 60,000), ES 5m (2026 quarter), and a Gaussian random walk; GC 1h has only
1,087 bars in the lab file and is reported but not used.

### F. Implementation
M08 computes ER20 and erPct on engine bars with the SUT-R transition function (`sutr_structure.trend_next`: first
valid value → RANGE if < 30, TREND if > 70, else TRANSITION; while dwell < 5 no transition; na percentile holds).

### G. Reliability — results
**E4 R5** [E4 §5.5]: real classifiers are indistinguishable from direction-randomised data.

| Classifier | Dwell, real (null) | Switches per 1,000, real (null) | P(same@20), real (null) |
|---|---|---|---|
| ER20 hysteresis | 8.6-9.1 (8.7-9.2) | 110-116 (108-115) | 0.32-0.33 (0.32-0.33) |
| ADX14 hysteresis | 19.1-20.3 (19.4-20.1) | 49-52 (50-51) | 0.43-0.45 (0.44-0.46) |
| VR(4, 96) hysteresis | 24.7-27.5 (26.8-27.8) | 36-41 (36-37) | 0.62-0.63 (0.63) |

Momentum vs reversion by state (TREND − RANGE, OOS, Holm over 18): no cell passes; CME 1h at h = 60 goes the opposite
way (−0.99 ER, −1.13 ADX ATR); BTC ER is a near-miss (+0.35 at h20, +0.82 at h60, Holm 0.11 / 0.06; positive in 7 of
9 years, negative in 2018 and 2022). [L2]

**[M1-chk] The two ER20 state definitions side by side.** Command (from the repository root):
`python3 -I apex/APEX_KNOWLEDGE_BASE/13_MOMENTUM_AND_TREND/checks/er20_state_definitions.py`
(output: `checks/er20_state_definitions.out.txt`; seed 20261211; the F-21 transition function is imported from the
SUT-R reference, the percentile follows Pine's "previous 500 values ≤ current" rule).

| Dataset | Bars | F-21 TREND / RANGE / TRANSITION | F-21 switches per 1,000 | Atlas #7 TREND / RANGE / MIXED | Atlas switches per 1,000 | ER20 ≥ 0.46 | 3-way agreement | F-21 TREND bars with ER20 < 0.46 |
|---|---|---|---|---|---|---|---|---|
| NQL 1h | 16,968 | 31.7 / 32.4 / 35.9% | 104.3 | 22.6 / 39.2 / 38.2% | 82.1 | 18.4% | 69.4% | 49.4% |
| ES 1h | 5,750 | 32.5 / 31.9 / 35.5% | 114.3 | 17.7 / 41.0 / 41.3% | 86.4 | 14.3% | 62.4% | 61.8% |
| BTC 1h | 59,480 | 31.5 / 32.5 / 36.0% | 113.7 | 13.8 / 45.7 / 40.5% | 82.8 | 11.4% | 59.9% | 67.7% |
| NQL 5m | 59,480 | 31.4 / 32.0 / 36.6% | 115.8 | 13.4 / 44.2 / 42.4% | 87.8 | 10.9% | 60.7% | 68.9% |
| ES 5m | 16,266 | 31.5 / 32.2 / 36.3% | 116.3 | 13.3 / 43.0 / 43.7% | 85.2 | 11.4% | 61.1% | 67.3% |
| Gaussian random walk | 59,480 | 31.3 / 31.9 / 36.8% | 117.5 | 11.3 / 47.2 / 41.5% | 84.3 | 9.3% | 57.4% | 72.7% |

Reading [L2 for the numbers; L4 for the interpretation]:
1. The engine's state labels 31-33% of bars TREND on every series, the random walk included. That is the
   percentile construction: it says "more efficient than usual here", never "trending".
2. The absolute rule labels 11% of random-walk bars TREND and 13-23% of real bars; its switch rate (82-88 per 1,000)
   reproduces the atlas's 77-85, and the F-21 switch rate (104-118) reproduces E4's 110-116, so both implementations
   match their sources.
3. The two labels agree on the three-way class on only 57-69% of bars. Half to three quarters of F-21's TREND bars
   have an ER20 that a driftless random walk exceeds more than 10% of the time.
4. The excess of ER20 ≥ 0.46 on 1h index futures (14-18% vs 9.3%) is within the range that fat tails alone produce
   (Student-t3: 15.3%, atlas 09) and is not evidence of predictability (E4 R5; E9).
5. Neither label forecasts. The choice matters only for what the label *means* on screen (§12 D1).

Rolling VR/Hurst at chartable windows is noise: the SE of VR(4) on 96 bars is about 0.19 [study: quant_regime via E9
prior knowledge]; corr(ER20(t), ER20(t + 20)) is −0.04 to +0.01 on 23 series, the same as the sign-flip null [atlas 09
§ efficiency entry]. [L2]

### H. Failure
- Reading a percentile label as "the market is trending".
- Switching logic (momentum vs mean reversion) on the label: tested null (E4 R5; LEDGER row 103).
- ADX's 14-bar double smoothing gives it persistence on a random walk (corr ≈ 0.22 at 28 bars).

### I. Validation
Done (E4 R5). Open: none for v1; the label's wording is a UX decision (§14 Q1).

### J. APEX integration
M08 → M16 label, M26 export. CONTEXT-ONLY, weight 0 [ARCH row 08; LEDGER row 93: "Display and ledger stratification
only"]. The definition used is F-21 (§12 D1).

### K. Sources
Kaufman [PH, study-verified]; Lo & MacKinlay (1988) [PR, search-verified in the Phase 3b review]; [E4 R5, §5.5, §6.5]; [MATH
F-21, AI-15]; [ARCH row 08, R-80]; [LEDGER rows 93, 102, 103]; [atlas 09 efficiency entry, #7]; **[M1-chk]**.

---

## 8. Time-series momentum (days to months) and intraday momentum (the session effect)

### A. Concept
- **Time-series momentum (TSMOM):** an instrument's own past 1-12-month return predicts its next month's return.
- **Intraday momentum:** the first half-hour (or the open-to-15:30) return predicts the last half-hour return on US
  index products.
[L2 in the literature]

### B. Foundation
- Moskowitz, Ooi & Pedersen (2012, *Journal of Financial Economics* 104(2)): 58 futures, persistence for 1-12 months,
  partial reversal after a year [PR, study-verified].
- Kurth, Eisler, Rej & Bouchaud (2026, arXiv:2607.01550): about 100 futures 1995-2025; Sharpe 1995-2009 → 2009-2025
  for τ = 5 days 0.84 → 0.12, τ = 20 0.79 → 0.27, τ = 50 0.70 → 0.40; small-tick contracts (equity index, FX)
  "completely degraded" [PRE, source-opened 2026-12-17: the figures are in the paper's Table 1 (EWM τ vs 4τ, sub-periods
  1995-2009 and 2009-2025); the abstract dates the break "since approximately 2009" and the body says "after 2008"].
- Gao, Han, Li & Zhou (2018, *JFE* 129(2)): SPY 1993-2013, R² 1.6% in sample, 1.2% out of sample; Baltussen, Da,
  Lammers & Martens (2021, *JFE* 142(1)): > 60 futures 1974-2020, linked to dealers' negative-gamma hedging, reverts
  over the following days; Li, Sakkas & Urquhart (2022, *Journal of Financial Markets* 57): 12 of 16 developed markets
  [PR, study-verified].
- Mesfin (2026, arXiv:2605.04004): 0 of 14 OHLCV intraday-momentum families pass costs on MNQ 5m (947 days) [PRE,
  study-verified; arXiv record source-opened 2026-12-17 (v3, 15 September 2026): none of the 14 families passes all
  five falsification criteria].
- Safari & Schmidhuber (2025, *Physica A* 675:130796; arXiv:2501.16772): from hours to years weak trends persist and
  strong trends revert before they become significant; below about 15-30 minutes the pattern reverses [PR, journal
  record publisher-verified 2026-12-17; the findings are study-verified from the arXiv version].

### C. Mechanism
TSMOM: under-reaction, slow-moving capital, hedging demand. Intraday momentum: dealer gamma hedging and late-informed
trading near the close. Both are tied to a calendar horizon or a time of day, not to a bar count. [L4]

### D. Mathematics
TSMOM signal sgn(r_{t−L,t}) or r_{t−L,t}/σ̂_t with L = 1-12 months; EWMA crossover forms (Kurth et al.: EWM τ vs 4τ).
Intraday: r_last30 = β·r_first30 + ε per session [atlas 10 TSMOM and intraday entries].

### E. Data
Literature samples above; atlas R6-T4 daily SPX/NDX 1999-2018 (effectively one sample).

### F. Implementation
TSMOM on an intraday chart would need a daily request with `[1]` and `lookahead_on` (KB28 §3). Not built.

### G. Reliability — results
- R6-T4: daily slow-trend ICs +0.049 to +0.068 on SPX/NDX, consistent with TSMOM [atlas 10]. [L2]
- E9's BTC 4h/1d datasets show no useful factor at H = 20/60 bars (E9 Q3), i.e. 3-10 days on 4h and 20-60 days on
  1d: shorter than the 1-12-month TSMOM horizon. [L2]
- Intraday: the project's lenses found no OHLCV intraday-momentum family that survives costs on MNQ 2021-25; ict_time
  dropped its TIME-9 proposal [study: ict_time §0 item 8]. [L2]

### H. Failure
Transferring a monthly-horizon result to 20-120-bar intraday horizons; ignoring the post-2009 decay on small-tick
contracts.

### I. Validation
Atlas MOM-X2 (daily arm) is not scheduled in v1.

### J. APEX integration
Not used, because APEX forecasts 20-120 bars (minutes to days) where neither effect has been shown, and ARCH sets drift
≡ 0 everywhere (F-36). Intraday momentum is a session-timing question (KB30), not a momentum feature.

### K. Sources
Moskowitz, Ooi & Pedersen (2012); Gao, Han, Li & Zhou (2018); Baltussen, Da, Lammers & Martens (2021); Li, Sakkas &
Urquhart (2022) [PR, study-verified]; Kurth et al. (2026); Mesfin (2026) [PRE, study-verified]; Safari & Schmidhuber
(2025) [PR, *Physica A* 675, publisher-verified 2026-12-17]; [atlas 10 TSMOM and intraday entries]; [study: ict_time
§0 item 8].

---

## 9. Stretch, mean reversion and trend exhaustion

### A. Concept
A move far from its average (stretch) is expected to revert; a long or climactic trend is expected to exhaust
(spec §11 "trend exhaustion", §10 "mean reversion"). [L5 as a reversal claim]

### B. Foundation
Short-horizon reversal exists at very short scales (bid-ask bounce, liquidity provision; Safari & Schmidhuber 2025
below 15-30 minutes) [PR, *Physica A* 675; finding study-verified from the arXiv version]. KB06 §15 covers structural
exhaustion; KB09 covers Wyckoff climaxes.

### C. Mechanism
Stretch = price − average = an exponential kernel on Δ (§2 D). Its sign carries the same information as momentum with
the opposite reading; with no autocorrelation it carries none. [L4]

### D. Mathematics
"EXTENDED" descriptor: abs(price − EMA20) ≥ 2·u_H [LEDGER row 94; atlas 10 #5]. E16 RV_EXHAUST: (EMA20 − C)/A ≥ 2.5 at
t − 1 and a climax bar (TR ≥ 2A, V ≥ 2·SMA20(V)) in t − 3 … t − 1, trigger C_t > H_{t−1}, target EMA20 [E16 setup
table].

### E. Data
E16 families; E9 STRETCH factor (15 datasets).

### F. Implementation
None in the engine.

### G. Reliability — results
- STRETCH: weight 0, no regime with a reliable sign; the VWAP stretch had no edge in E10 either [E9 D3]. [L2]
- RV_EXHAUST: a development "winner" (15m) that regressed to zero on test (+0.147 [−0.005, +0.301] in development);
  no setup qualifies [E16 B.3]. [L2]
- BTC 1H S⊥ −0.053 ± 0.007 (level mean reversion, one asset, 8 years) [atlas 10 §4.4]. [L2]

### H. Failure
"Overextended → reversal" without a measured edge; ignoring that the measured "exhaustion" probabilities in practitioner
sources are random-walk geometry (KB10 §3, §5).

### I. Validation
Done (E9, E16).

### J. APEX integration
"EXTENDED" descriptor: OPTIONAL-OFF ("location context; no reversal claim") [LEDGER row 94]. No reversal logic. ARCH
assigns it to no module (`grep -i "stretch"` in `apex/APEX_ARCHITECTURE.md` returns nothing, 2026-12-17), so v1 does not
carry it.

### K. Sources
[E9 D3]; [E16 RV_EXHAUST, B.3]; [atlas 10 stretch entry, §4.4]; [LEDGER row 94]; Safari & Schmidhuber (2025) [PR,
publisher-verified 2026-12-17; findings study-verified].

---

## 10. Drift: why the Expected Path is flat

### A. Concept
A forecast path or a touch probability can carry a drift term estimated from momentum or a regression slope. The
alternative is zero drift (a martingale path). [L2]

### B. Foundation
Shrinkage of noisy means toward zero (Efron & Morris 1975) [PR, study-verified: quant_pot]; the efficient-markets null
at short horizons. Atlas 10's fallback rule for a chart-validated drift is μ_eff = μ̂·max(0, 1 − 1/t²) with a block
standard error. R10 notes that for one parameter this is an empirical-Bayes plug-in of James-Stein form, not a dominance
result (dominance needs three or more parameters) [atlas 10 consolidated entry, R10 item 6]. ARCH does not build it:
drift is 0 with no validation path in v1.

### C. Mechanism
A trailing drift estimate on 20-120 bars has a standard error larger than any plausible true drift, so using it adds
variance and bias to every probability. [L4]

### D. Mathematics
F-36: P^E_t(k) = C_t for k = 0 … H; the race and reach priors use μ = 0 (F-34). The forecast cone is centred on C_t
(F-37).

### E. Data
E1 (99 pre-registered tests); quant_pot (326 symbol-days, 6 symbols); E17 D.4.

### F. Implementation
`potMu` (v2 L969) removed; M08 exports drift ≡ 0 (ARCH row 08).

### G. Reliability — results
- E1: 0 of 99 pre-registered tests beat the random-walk path [MATH F-36]. [L2]
- Regression extrapolation 7-118% worse than the random walk; engine-style momentum 6-23% worse; zero drift improves
  log-loss +3.66% (CI +2.99 to +4.32, 326 symbol-days) [LEDGER row 96]. [L2]
- E17 D.4: a Kalman trend path is ≈ the random walk [MATH F-36]. [L2]

### H. Failure
Any non-zero drift in v2-style PoT; "trend-following" projections.

### I. Validation
Done; M21's drift audit (F-51) watches for a persistent bias on the chart's own ledger.

### J. APEX integration
M08 (drift ≡ 0), M20 (flat path), M17 (μ = 0). INCLUDE-CORE as a *rule* (no drift) [LEDGER row 96: EXCLUDE drift].

### K. Sources
[E1 §11]; [LEDGER row 96]; [MATH F-34, F-36, F-51]; [ARCH row 08]; Efron & Morris (1975) [PR, study-verified].

---

## 11. Regime-specific momentum (spec §10.1)

The spec asks whether a trend-following feature behaves differently in directional sessions, low-volatility balance,
high-volatility reversals, news impulses and low-volume periods. E9 B5 tested every factor in every volatility,
trend/range and session cell: median OOS ICs within ±0.06 for CME and crypto (FX ±0.20 on two 5-week sets); no cell
with a sign stable across datasets and supported in-sample; 5 of 240 Holm-significant differences [E9 D2]. E4 R5 found
no state that sets the sign of momentum vs reversion. E16 B.10: 605 regime and session cells, 5 replicate with the same
sign in both splits, all negative edges [E16 B.10]. Decision: no regime-adaptive weights (EXCLUDE, LEDGER row 103).
[L2]

---

## 12. Definition differences (which governs)

| # | Topic | This folder's sources say | ARCH / MATH say | Governs |
|---|---|---|---|---|
| D1 | ER20 state thresholds | Atlas 09 #7 / LEDGER row 93: absolute 0.46 enter / 0.36 exit, range < 0.15 / < 0.20, confirm 2, dwell 5 | F-21: 500-bar percentile, 70/60 and 30/40, dwell 5 (E4 §6.5), marked spec-fill AI-15 | MATH F-21 (ARCH M08 names no thresholds; MATH resolves AI-15). **[M1-chk]**: the two agree on 57-69% of bars |
| D2 | What trend context to show | E9 D3: one signed TREND state (up/flat/down from sign and abs(TREND) ≥ 1) | M08: direction-free ER20 state; drift ≡ 0 | ARCH |
| D3 | Momentum in the bias model | Atlas 10: T, M, S⊥ as BIAS candidates with learned per-chart weights starting at 0 (INCLUDE-OPTIONAL/RESEARCH) | No momentum factor; "TREND / MOMENTUM … 0 … E9 (0/38)"; per-chart learned weight EXCLUDE (row 95, C-14) | ARCH (E9 and E15 came after atlas 10) |
| D4 | Factor set | Atlas 10: T, M, S⊥ (tanh-bounded, 500-bar betas) | E9: TREND, STRETCH, MOMCHG⊥ (clamped n(x)); neither is in the engine | ARCH (neither is built); E9's set is the tested one |
| D5 | TSMOM | Atlas 10: INCLUDE-OPTIONAL as the daily/weekly arm of T | Drift ≡ 0 everywhere; no momentum input | ARCH |

---

## 13. Red-team notes

- **[M1-chk]** uses closes as stored (no roll repair for NQL/ES; E9 repaired CME 1h interleaving before computing
  autocorrelation statistics, E9 C1). Roll jumps add a few efficient-looking windows; they cannot create the 31%
  construction effect.
- E9's OOS windows are short on CME 1h (5 months) and FX (5 weeks); the R10 note shows the registered bootstrap is
  anti-conservative there. The null conclusion is robust to that (it can only shrink the nominal P-ICs).
- The literature results in §8 are study-verified citations, not re-opened here.

---

## 14. Open questions

1. Should the on-screen trend label say what it measures ("efficiency vs this chart's last 500 bars") rather than
   "TREND"? A wording decision for the UX owner; the evidence in §7 G favours explicit wording.
2. Does the BTC ER near-miss (E4 R5, Holm 0.06-0.11) replicate on other coins and venues?
3. Does the daily-horizon TSMOM IC (+0.05 to +0.07, one sample) survive on futures daily data in the lab, and is any
   APEX horizon long enough to use it (Swing H = 60 on 1d = 3 months)?
4. Is the CME 1h trend reversion at 60 bars (Dec 2025 → Apr 2026) a recurring episode type or a one-off?

---

## 15. Sources

**Peer-reviewed** (status as recorded by the citing document):
- Levine, A. & Pedersen, L. H. (2016). Which trend is your friend? *Financial Analysts Journal* 72(3), 51-66.
  [PR, atlas-verified]
- Moskowitz, T. J., Ooi, Y. H. & Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics*
  104(2). [PR, study-verified]
- Gao, L., Han, Y., Li, S. Z. & Zhou, G. (2018). Market intraday momentum. *Journal of Financial Economics* 129(2).
  [PR, study-verified]
- Baltussen, G., Da, Z., Lammers, S. & Martens, M. (2021). Hedging demand and market intraday momentum. *Journal of
  Financial Economics* 142(1). [PR, study-verified]
- Li, Z., Sakkas, A. & Urquhart, A. (2022). Intraday time series momentum: global evidence and links to market
  characteristics. *Journal of Financial Markets* 57. [PR, study-verified]
- Lo, A. W. & MacKinlay, A. C. (1988). Stock market prices do not follow random walks: evidence from a simple
  specification test. *Review of Financial Studies* 1(1), 41-66. [PR, search-verified in the Phase 3b review]
- Efron, B. & Morris, C. (1975). Data analysis using Stein's estimator and its generalizations. *Journal of the
  American Statistical Association* 70. [PR, study-verified: quant_pot "Efron & Morris 1975 JASA 70"]

- Safari, S. A. & Schmidhuber, C. (2025). Trends and reversion in financial markets on time scales from minutes to
  decades. *Physica A: Statistical Mechanics and its Applications* 675, article 130796 (October 2025);
  doi:10.1016/j.physa.2025.130796; preprint arXiv:2501.16772. [PR, journal record publisher-verified 2026-12-17 on
  ScienceDirect; the findings quoted here are study-verified via quant_regime from the arXiv version, not re-read in
  the journal version. Moved from the preprint list by the CR-6 pass.]

**Preprints:** Kurth, J. G., Eisler, Z., Rej, A. & Bouchaud, J.-P. (2026). Is Trend Still Your Friend?: A
Microstructural Account of the Demise of Short-Term Trend-Following. arXiv:2607.01550 (v1, 2 July 2026)
[source-opened 2026-12-17, full text]; Mesfin, M. (2026). Structural Limits of OHLCV-Based Intraday Momentum Signals
in MNQ Futures: A Systematic Falsification Study. arXiv:2605.04004 (v3, 15 September 2026) [source-opened 2026-12-17,
record]. The arXiv numbers and titles were search-verified in the Phase 3b review.

**Practitioner / educational:** Wilder, J. W. (1978), *New Concepts in Technical Trading Systems* (RSI, DMI, ADX)
[EDU, study-verified]; Kaufman, P. J., efficiency ratio and adaptive moving average [PH, study-verified; edition not
recorded by the study].

**Official documentation:** Pine Script v6 reference (`ta.ema`, `ta.rma`, `ta.rsi`, `ta.macd`, `ta.roc`, `ta.dmi`,
`ta.stoch`, `ta.cci`, `ta.tsi`, `ta.wpr`, `ta.linreg`, `ta.percentrank`; no `math.tanh`) [DOC, atlas-verified via the
local mirror].

**Project sources:** atlas 10 (all entries, §4.1-§4.4, R6-T4/T5/T6/T7, §9); atlas 09 (efficiency entry, #7); E1;
E4 (R5, §5.5, §6.5); E9 (A1, Q1-Q4, T4, T5, B5, D1-D5, R10); E15 (ablation, via LEDGER); E16 (setup table, B.3,
B.10); KB06, KB10, KB11, KB17 §10; lenses quant_regime, quant_pot, bias_dol, price_action, ict_time; ARCH (§0 table,
§3.1 row 08, R-80, R-86); MATH (F-21, F-27, F-34, F-36, F-37, F-51, AI-15); LEDGER (rows 90-96, 102, 103, C-14).

**This document's check:** `checks/er20_state_definitions.py` → `checks/er20_state_definitions.out.txt` **[M1-chk]**.
