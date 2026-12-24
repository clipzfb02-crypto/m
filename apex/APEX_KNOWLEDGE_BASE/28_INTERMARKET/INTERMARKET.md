# 28 · Intermarket and multi-timeframe context: reference symbols, alignment and staleness, HTF reads and leakage, timeframe agreement, correlation stability, lead-lag, SMT, the sister-swept state, relative strength, macro references

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 28. Role: knowledge-base writer, intermarket. Scope: everything that brings a second
series into the chart's analysis. That covers another symbol (a "reference": a sister index future, a metal pair, the
dollar, yields, breadth, crypto) and the same symbol on a higher timeframe (an "HTF row"). Both raise the same three
questions: how to read the second series causally, how much independent information it carries, and whether it
changes any forecast out of sample. Key: `KB28_intermarket`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §15 (intermarket: "Do not hardcode economic relationships
as permanent truths"; dollar, yields, gold, oil, indices, breadth, volatility indices, crypto, risk-on/off) and §13
(multi-timeframe: "If timeframes disagree, reduce confidence or remain neutral"; no repainting HTF reads), with §1.3
(evidence levels) and Part XXIII §31 (the A-K template). Control document:
`00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§12 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]**,
`apex/APEX_FEATURE_REGISTRY.md` **[REG id]** and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**.

**Companion documents (cross-referenced, not repeated):**
- `29_MACROECONOMICS/MACROECONOMICS.md` **[KB29]**: macro drivers (§2), scheduled releases and event windows (§3, §5),
  correlation stability by volatility regime and the Forbes-Rigobon adjustment (§4).
- `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` **[KB06]** §16: HTF *structure* (what the HTF row's state is); this
  document covers how it is read and aggregated.
- `13_MOMENTUM_AND_TREND/MOMENTUM_AND_TREND.md` **[KB13]** §4: the vote-inflation algebra, which is the same for
  indicators and for timeframe rows.
- `12_VOLATILITY/VOLATILITY.md` **[KB12]** §10: implied volatility (VIX family) as a variance input.
- `23_FUTURES/FUTURES.md` **[KB23]** §6 (basis), §8 (sessions and halts that make a reference stale);
  `27_CRYPTO/CRYPTO.md` **[KB27]** (crypto references, funding).
- `30_SESSION_RESEARCH/SESSION_RESEARCH.md` **[KB30]**: the session clock, which also decides when a reference is
  open.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §15 reference symbols; data alignment and missing data (§13.2 data quality) | §2 |
| §13 HTF requests without repainting; confirmed vs provisional HTF | §3 |
| §13 "If timeframes disagree, reduce confidence or remain neutral" | §4 |
| §15 correlation, "relationships change" | §5 |
| §15 lead-lag between related markets | §6 |
| §15 SMT divergence | §7 |
| §15 sister-market sweeps (the persistent sister-swept state) | §8 |
| §15 relative strength, reference-structure agreement | §9 |
| §15 dollar, yields, gold, oil, indices, breadth, volatility indices, crypto, risk-on/off | §10 |
| default reference per chart | §11 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 14 Fn]**, **[atlas 15 In]** | `apex/MARKET_KNOWLEDGE_BASE/14_multi_timeframe.md`, `15_intermarket.md` (frozen; cited by entry). Atlas tests: **[R7-Tn]**. |
| **[E11 …]**, **[E3 …]**, **[E14 …]**, **[E2 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/` reports: `smt_inter`, `x1_internals`, `x1_implied_vol`, `bias_dol`, `ict_struct`, `pine_eng`. |
| **L1-L5** | Evidence level, spec §1.3 (L5 = hypothesis, never stated as fact). |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[atlas-verified]**, **[study-verified]**, **[unverified]** | Verification status as recorded by the citing document. |
| **[publisher-verified 2026-12-17]** | Added by the CR-6 citation pass: the publisher's own page for the item was opened and the venue, volume, issue and pages read from it. Figures not shown on that page keep their earlier tag. |

**What this document does not repeat.** Atlas 15 (23 entries I1-I23) and atlas 14 (14 entries F1-F14) hold the
per-feature definitions, Pine patterns, ticker notes and R7 tables. E11 holds the pre-registered MTF and intermarket
tests on 13 datasets. This document adds: (i) one A-K treatment per spec topic with the engine rule that governs;
(ii) the E11 results that superseded the atlas recommendations (I8, F8); (iii) the definition differences between the
atlas, E11 and the architecture, and which governs (§12); (iv) what remains unknown (§14). No new check was run for
this folder; the one derived number (§4 D) is arithmetic on MATH F-27's priors.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Does agreement of the higher timeframes raise direction or target-hit accuracy? | No. Pre-registered, OOS, 13 datasets: 1H chart −1.0 pp [−3.5, +1.6]; 5m chart −1.3 pp [−2.6, −0.0] (wrong sign); DOL hit +3.7 pp (Holm 0.12, all from BTC) and +0.5 pp. 0 of 4 pass. | [E11 A1-A4]; [atlas 14 §1.1] |
| 2 | How much do the HTF rows add as independent evidence? | About 2 of 3 rows: n_eff 2.14 (Day) and 2.03 (Scalp); all three agree 0.44 of the time vs 0.28 under independence. | [E11 §5.4]; [MATH F-27] |
| 3 | What does a leaked (developing-bar) HTF read do? | It manufactures an edge: +4.8 to +18.5 pp for HTF candle direction, +0.7 to +1.9 pp for structure, and it flips the two direction nulls to "significant" (+3.1, +2.0 pp). The causal developing read gives nothing (−1.2 to +0.7 pp). | [E11 §6]; [MATH F-26] |
| 4 | Does a related market's last return predict the chart's next return? | No. 10 pairs × TF: OOS R²_rel −0.0012 to +0.0032; smallest Holm p 0.16. At 1H no liquid index pair exceeds its band; the only Holm-surviving 15m lag (ES→GC, ρ 0.048) explains 0.25% of variance. | [E11 C1]; [atlas 15 I6, R7-T1/T1d] |
| 5 | Is SMT divergence at a sweep a reversal signal? | No. OOS adjusted coefficients −0.074 [−0.182, +0.033] (reversal race) and −0.061 (opposite pool first); raw reversal 49.5% vs 51.0% for joint sweeps. Public 55-62% win rates fall to 49.4-50.8% once the look-ahead is removed. | [E11 C6]; [atlas 15 I7] |
| 6 | Does anything intermarket carry information? | One weak effect: a pool whose sister twin was taken 2-31 bars ago is hit slightly more often (+0.078 logit pooled; OOS +0.138, but inside the discovery sample). Not built in v1. | [E11 C2, R10]; [ARCH A-40, §21] |
| 7 | Is correlation stable? | Same-complex index pairs keep their sign (100-bar p10 ≥ 0.55) but vary 2.6-3.9× more than iid; BTC-NQ moved 0.19 → 0.61 by quarter (CUSUM break 2024-04); ES-CL and GC-CL have the opposite sign in 31-65% of windows. | [E11 C4]; [KB29 §4] |
| 8 | How often is a reference missing or stale? | Same-complex index refs ≤ 0.01%; thinner CME refs 0.5-2.6% of 1m bars; a BTC chart with an NQ reference is stale on 32.6% of bars (96.6% at weekends). | [E11 C5] |

**What APEX does** (ARCH governs; this document documents, it does not change):
- **INCLUDE-CORE:** the confirmed HTF read `[1]` + `lookahead_on` (M13, F-26); the HTF row quality q_k; the consensus
  readout A_c and n_eff,rows (M18, F-27), weight λ = 0.
- **Product rule (accuracy-neutral):** BALANCED abstains when A_c = −1 (N17; REG HTF-03).
- **OPTIONAL-OFF:** the reference-symbol readout q_ref (INT-03, R8); correlation display with a stability status.
- **RESEARCH-ONLY:** the sister-swept reach shift (INT-04; re-run C2 on bars after 2026-04-15 first); breadth and
  VIX-family feeds (atlas 15 I14/I15); funding on BTC perps.
- **EXCLUDE:** any intermarket or MTF term in direction, ranking or probability; SMT as a reversal input; lead-lag as
  a predictor; risk-on/off composites; correlation-regime switching; the developing HTF value in any computation.

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M13 HTF read:** three rows per style, states s_k and quality q_k; new-period flag (REG HTF-01, HTF-02).
- **M18 Directional Engine:** A_c and n_eff,rows (readout; BALANCED abstention input).
- **M14 Intermarket & Events:** events (KB29, KB30) and the optional reference readout q_ref (R8, OFF).
- **M23 Signal:** clause N17 (BALANCED, A_c = −1 → NEUTRAL).
- **M25 / M26:** display and debug of the rows, A_c, n_eff and q_ref.
- ARCH §0 rows: "INTERMARKET | events (M14); reference (OFF) | 0 | none in v1"; HTF: "0 (λ = 0) | none | BALANCED
  abstention at A_c = −1 (product choice, accuracy-neutral)" [REG group table].

**Notation:**

| Symbol | Meaning |
|---|---|
| A (chart), B (reference) | the two series; r_t the aligned log return |
| k ∈ {top, mid, chart} | timeframe rows; s_k ∈ {−1, 0, +1} confirmed structure state; q_k ∈ {0, 1} row quality |
| A_c | signed consensus toward the marker side s (F-27) |
| ρ_jk | correlation of row states; n_eff,rows the Kish-type effective number of rows |
| q_ref | 1 when the reference bar is fresh, else 0 |
| ΔIC, R²_rel | out-of-sample gains over a chart-only baseline |

---

## 2. Reference-symbol mechanics: alignment, freshness, staleness

### A. Concept
A reference series requested on the chart's time axis must be aligned bar by bar and known to be fresh before any
statistic uses it. Most intermarket "effects" that fail later were alignment artefacts. [L2]

### B. Foundation
Pine adapts requested data to the chart's time axis: with `gaps_off` a missing reference bar repeats the last value,
so staleness is invisible unless the bar time is requested as well [DOC: Pine v6 manual, "Other timeframes and data",
gaps and data-feed sections, atlas-verified via the local mirror]. Asynchronous closes bias short-interval correlation
toward 0 and create symmetric lagged correlation (the Epps effect) [unverified; atlas 15 I2 and atlas 11 both mark it
unverified].

### C. Mechanism
Different trading hours (RTH-only indices, CME halts vs 24/7 crypto), holidays, vendor holes and thin minutes produce
reference bars that are old or absent. A delayed chart with a real-time reference (or the reverse) shifts the two
series in time. [L1]

### D. Mathematics
- Alignment (atlas 15 I2): bAl_t = not na(t_ref) and t_ref == time[1]; returns only when bAl_t and bAl_{t−1}.
- Returns: price log returns; yields as Δy in basis points (a log return of a yield is undefined at or below zero);
  inverse pairs normalised by high′ = −low, low′ = −high for twin logic.
- Freshness (atlas 15 I2): fresh = not na(t_ref) and t_ref < time and time − t_ref ≤ 2·tf_ms.
- Freshness (E11 §9.4, for the sister term): q_ref = 0 when the reference's last bar is ≥ 5 chart bars old or fewer
  than 100 aligned bars are in the window; 1-4-bar staleness tolerated but flagged.
- Engine request (ARCH R8, REG INT-03): `request.security(refSym, timeframe.period, [close[1], high[1], low[1],
  time[1]], lookahead_on, ignore_invalid_symbol = true)`; q_ref = 0 when stale.

### E. Data
E11 C5: CME 1m/5m/1h (ES, NQ, YM, RTY, 6E, GC, CL, SI) and BTC (Bitstamp) on their common coverage windows.

### F. Implementation
R8 is OFF by default and then requests the chart's own symbol, which makes it inert (ARCH request table). One request
slot. When on, an invalid symbol yields q_ref = 0 and an exact-zero contribution.

### G. Reliability — results [E11 C5]
| Chart / reference | TF | Bars without a same-time reference bar | Notes |
|---|---|---|---|
| NQ / ES, ES / NQ | 1m | 0.00-0.01% | max stale 1 bar |
| ES / YM, RTY, 6E | 1m | 0.67%, 1.32%, 1.97% | 1-4 minutes stale; clustered 03-05 UTC |
| ES / GC | 1m | 0.73% | max 104 bars |
| ES / CL | 1m; 1h vendor | 2.63%; 12.3% | Good Friday 2026 (CL closed 3 days); vendor holes of 3-10 days |
| BTC / NQ | 1h | 32.6% | weekday 7.1%, weekend 96.6%, US holiday 37.6% |

The delayed-feed case is the costliest: ES/NQ/YM were 585 s and VIX 930 s late relative to real-time internals, and
the unaligned data produced a t = +14.3 "predictive" coefficient that fell to t = −0.4 after alignment [atlas 15 I2;
study: x1_internals §0.2, §2.2]. [L2]

### H. Failure
Returns spanning a gap (a weekend return correlates with nothing); levels instead of returns; assuming a reference
present because Pine filled it.

### I. Validation
E11 C5 (measured). Open: the staleness threshold of INT-03 is not stated numerically in REG or MATH (§12 D4, §14 Q2).

### J. APEX integration
M14 (R8, INT-03): readout only, OFF. Its only planned consumer, INT-04, is RESEARCH (§8).

### K. Sources
Pine v6 manual [DOC, atlas-verified]; [atlas 15 I1, I2, I21]; [study: x1_internals §0.2, §2.2]; [E11 C5]; [ARCH R8];
[REG INT-03].

---

## 3. Multi-timeframe reads: confirmed, provisional and leaked

### A. Concept
An HTF value can be read (i) confirmed: the last completed HTF bar; (ii) provisional: the developing HTF bar as it
stands now (causal but repaints in realtime); (iii) leaked: the developing bar's final value, which a backtest sees and
a live chart never does. [L1]

### B. Foundation
The Pine manual documents `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)` as the
non-repainting pattern and `lookahead_on` without the `[1]` offset as future leakage on historical bars [DOC,
atlas-verified: atlas 14 F2, §6.1].

### C. Mechanism
Leak size ≈ (share of the outcome window that the unseen part of the HTF bar overlaps) × (how often the feature
changes inside one HTF bar). A candle's direction is decided inside the bar, often by the same move the outcome
measures; a structure state changes rarely [E11 §6]. [L2]

### D. Mathematics
F-26: x^HTF_t = `request.security(sym, f_tfSafe(tf), x[1], lookahead = barmerge.lookahead_on)`. On every chart bar
inside HTF bar j it returns HTF bar j − 1's final value. A new HTF period is detected when the request's own `time[1]`
changes. A row with HTF ≤ chart TF is discarded (q_k = 0); a row is stale when its age net of scheduled breaks exceeds
2.0·tf (R-54, R-82).

### E. Data
E11: 13 datasets (CME 1h and 5m; BTC), DAY template (chart 1H; rows D, 4H) and SCALP (chart 5m; rows 1H, 15m); E14
PineTS prototype P6.

### F. Implementation
M13; R1-R6 requests. E14 P6: `timeframe.change("240")` disagreed with the request on 1,693 of 1,699 checks; the
`time[1]` rule on 0 of 1,634 [MATH F-26]. The fresh "HTF-close" read is also causal but its early-final test could not
be verified offline (PineTS returns the HTF bar's open for `time_close(htf)`), so it is RESEARCH (V-F11b) [E11 §9.3;
ARCH §21].

### G. Reliability — results [E11 §6, OOS]
| Row · feature (DAY) | LEAK − CONF | DEV − CONF |
|---|---|---|
| D structure | +1.9 [+1.4, +2.4] pp | −0.1 [−0.3, +0.1] |
| 4H structure | +1.0 [+0.8, +1.2] | −0.0 |
| D candle direction | +18.5 [+16.9, +20.2] | −1.2 [−3.0, +0.7] |
| 4H candle direction | +6.8 [+6.3, +7.4] | −0.6 |

SCALP: structure +0.7 to +1.7 pp; candle direction +4.8 to +15.9 pp. The alignment verdict flips under the leak:
DAY-DIR −1.0 → +3.1 [+0.6, +5.4] (p 0.011); SCALP-DIR −1.3 → +2.0 [+0.9, +3.2] (p 0.001); under the leak all four
primaries would pass [E11 §0 L, §6]. Earlier estimates agree: +1.1 to +2.2 pp for structure (atlas 14 R7-T2b) and
+10 pp for a daily candle-direction read on a 1-ATR race [study: pine_eng §2.2]. [L2]

### H. Failure
Any backtest of "HTF alignment" with an unshifted read. E11's red-team alarm: an HTF candle-direction feature with
more than +4 pp excess at a 12-bar horizon is a probable leak (honest values −0.9 to −1.6) [E11 §9.3].

### I. Validation
Repaint audit: E11's prefix test ported to PineTS (0 mismatches for the confirmed read, > 0 for a deliberately leaked
build) [E11 §9.3]. TradingView Bar Replay is NOT RUN [MATH F-26].

### J. APEX integration
M13 (INCLUDE-CORE as the only read). The developing value may be displayed with a "provisional" tag but never feeds
A_c, alerts or scores [E11 §9.2].

### K. Sources
Pine v6 manual [DOC, atlas-verified]; [atlas 14 F2-F4, §6.1, R7-T2b]; [study: pine_eng §2.2]; [E11 §6, §9.3];
[E14 P6]; [MATH F-26]; [ARCH R-54, R-82, §21].

---

## 4. Timeframe agreement: consensus, effective rows and abstention

### A. Concept
Summarise how far the HTF rows point the same way as the chart call, and decide what to do when they disagree (spec
§13). [L2 for the measurement; L4 for any reading as confidence]

### B. Foundation
The design effect of equicorrelated signals (Kish): n_eff = (Σ w_k)² / Σ_j Σ_k w_j w_k ρ_jk. Naive Bayes over
correlated rows overcounts by about 3/n_eff [atlas 14 F8]. The same algebra applies to indicator votes (KB13 §4).

### C. Mechanism
Nested timeframes see the same path at several scales, so their states correlate. Agreement is mostly the same
information counted again. [L4]

### D. Mathematics
F-27 (engine):
- A_c = s·Σ_k q_k s_k / Σ_k q_k ∈ [−1, 1] toward the marker side s; undefined when Σ q_k = 0 (then no abstention).
- n_eff,rows = (Σ q_k)² / Σ_j Σ_k q_j q_k ρ_jk, priors (top-mid, mid-chart, top-chart) = (0.22, 0.31, 0.06) Day and
  (0.25, 0.36, 0.08) Scalp.
- Derived (arithmetic): with all q_k = 1 the denominator is 3 + 2·Σρ, so n_eff = 9/(3 + 2·0.59) = 9/4.18 = 2.15 (Day)
  and 9/(3 + 2·0.69) = 9/4.38 = 2.05 (Scalp), MATH EX-23. With three equal non-zero rows A_c ∈ {1, 1/3, −1/3, −1}.
- λ = 0: m_MTF = 1 + λ·A_c = 1, so A_c enters no score or probability [E11 §9.2].

### E. Data
E11 §5 (13 datasets, pivots L = 3); atlas 14 R7-T2/T3 (5 CME futures 1H, BTC 1H 2019-2025).

### F. Implementation
M18 computes A_c from M13's rows; M23 applies N17 in BALANCED only. FAST ignores MTF.

### G. Reliability — results
- E11 primaries (OOS): A1 −1.0 pp [−3.5, +1.6]; A2 +3.7 pp [+0.5, +6.9], Holm 0.12, all from BTC (futures +0.4
  [−5.3, +6.0]); A3 −1.3 pp (IS −1.8 [−2.7, −0.9]); A4 +0.5 pp. Under the `[1]` read R10 recomputed 0 of 4 passing
  [E11 §0, §9.3]. [L2]
- The pre-declared confidence-reduction rule is undefined: the chart call's own OOS excess is negative in all four
  cells (−2.4, −2.0, −1.5, −0.5 pp), and OPPOSED bars are not worse than ALIGNED (−1.0 vs −2.9; −0.6 vs −2.3), so the
  measured reduction is λ = 0 [E11 §9.2]. [L2]
- Abstention cost: BALANCED's A_c = −1 rule removes 21-22% of chart-signal bars with no accuracy change [E11 §9.2]. [L2]
- Redundancy: ρ(D, 4H) 0.22 [0.03, 0.39], ρ(4H, 1H) 0.31, ρ(D, 1H) 0.06; n_eff 2.14 [1.94, 2.45] (Day), 2.03
  [2.01, 2.12] (Scalp); P(all agree) 0.44 vs 0.28 independent; a D-state flip every 3-5 weeks [E11 §5.4]. [L2]
- Earlier exploratory evidence: all three agree −4.3 pp [−8.2, −0.6] vs drift on CME, +1.3 pp [−0.7, +3.6] on BTC
  (the sign flips) [atlas 14 F8, R7-T2b]; HTF swing bias 48.3-52.4% vs matched random walks 47.8-51.8% [study:
  ict_struct §1.15]; E3 H3 (pre-registered): proximity × HTF alignment ΔBrier n.s. on 1h and 5m [atlas 14 §1.1].
  [L2]
- E2's BALANCED − FAST net R per trade: every CI includes 0 [atlas 14 F8 R10 note, E2 T10]. [L2]

### H. Failure
Selling agreement as accuracy; feeding HTF direction twice (through A_c and through a structure vote); a hard neutral
rule on |agreement| < 0.5, which would block BALANCED on about 59% of bars where all rows are non-zero (atlas 14 F8 R10
granularity note).

### I. Validation
E11 VC. Atlas 14's MTF-E2 (does a confidence factor g track Brier) never ran; ARCH does not build g (§12 D2).

### J. APEX integration
M13 → M18 (A_c, n_eff readout) → M23 N17 (BALANCED). Labelled as a product choice ("do not trade against both higher
timeframes"), not as an edge [E11 §9.2; ARCH A-41].

### K. Sources
[E11 §0, §5, §9.2-§9.3, R10]; [atlas 14 §1.1, F8, R7-T2/T2b/T3]; [study: ict_struct §1.15; bias_dol §2.7]; [E3 H3];
[MATH F-27, EX-23]; [REG HTF-03]; [ARCH A-41].

---

## 5. Correlation of returns and its stability

### A. Concept
Rolling correlation of aligned returns between the chart and a reference; whether its value is stable enough to
show, gate or use (spec §15 "relationships change"). [L2]

### B. Foundation
Correlation is conditional on volatility; adjusted for it, three crises show "virtually no increase in unconditional
correlation" (Forbes & Rigobon 2002, *Journal of Finance* 57(5), 2223-2261) [PR, verified in KB29 §4 B]. Fisher-z
intervals assume iid pairs [EDU]; clustered and fat-tailed returns widen the true dispersion.

### C. Mechanism
Common factors (equity beta, the dollar, rates) drive co-movement; their mix changes with the news cycle, so
cross-asset correlation is episodic. Same-complex index futures share one factor and stay correlated. [L4]

### D. Mathematics
ρ_W over W = 100 aligned returns (winsorised Pearson as the Pine default; Spearman offline); iid Fisher-z SE ≈
1/√(W − 3) ≈ 0.102 for W = 100; dispersion ratio = SD of window Fisher-z / 0.102 [E11 C4; atlas 15 I3/I4].

### E. Data
E11 C4: BTC-NQ 2022-12 → 2025-12 (1h, 5m); CME 5m 2026 Q1 (ES, NQ, YM, RTY, GC, CL); vendor 1h 2025-03 → 2026-04.
KB29 §4 adds a 1990-2025 VIX-tercile regime split.

### F. Implementation
Display only (OPTIONAL-OFF): rolling ρ with sign and a stability status; never an iid band. If a band is shown it
must be widened by the measured ratio (about 2-4) [E11 §9.4].

### G. Reliability — results [E11 C4]
- Index complex: sign never flips; 100-bar p10 ≥ 0.55 (5m) and ≥ 0.63 (1h); monthly heterogeneity rejects in 11 of 12
  pair × TF cells; no single CUSUM break. [L2]
- The iid Fisher interval is 2.0-9.3× too narrow (block CI width / iid width). [L2]
- BTC-NQ 1h: ρ 0.39; quarterly 0.19 → 0.61; CUSUM break 2024-04 (p 0.0004); Q p 1e-23; 10% of 100-hour windows below
  0.16. [L2]
- Cross-asset: ES-CL Pearson −0.45 vs Spearman −0.25 (jump bars); ES-CL and GC-CL have the opposite sign in 31-65% of
  windows. [L2]
- The vendor YM/RTY 1h files biased the atlas's R7-T1 ES-YM and ES-RTY correlations down by about 0.02-0.03;
  the qualitative conclusion stands [E11 C4]. [L2]
- KB29 §4: the ES-CL HIGH-VIX −0.50 cell is the March-April 2026 episode; no persistence edge for regime switching
  (0/9) [KB29 §4, §6]. [L2]

### H. Failure
Treating a full-sample ρ as structural; correlating levels; reading a correlation change as a forecast.

### I. Validation
Done (E11 C4, KB29 §4).

### J. APEX integration
Not used in any computation. Optional display through M14/M25 is the atlas's INCLUDE-OPTIONAL; ARCH's v1 ships no
correlation readout beyond q_ref (§12 D5). Correlation-regime switching: EXCLUDE [KB29 §6].

### K. Sources
Forbes & Rigobon (2002) [PR, verified in KB29]; [E11 C4, §9.4]; [atlas 15 I3, I4, R7-T1/T1b/T1c]; [KB29 §4, §6].

---

## 6. Lead-lag

### A. Concept
Whether one market's returns lead another's by one or more bars. [L2]

### B. Foundation
At tick scale the most liquid venue leads related instruments, but predicting the lagger's next mid-quote (60.3-63.6%
vs 56.7-59% from its own autocorrelation) loses −2.73 to −3.44 bp per trade to the spread (Huth & Abergel 2014,
*Journal of Empirical Finance* 26, 41-58; arXiv:1111.7103) [PR; venue publisher-verified 2026-12-17, whose abstract
reports "60% of accuracy" and no profit for a naive market-order strategy "because of the bid/ask spread"; the exact
percentages and bp figures above are study-verified]. A stock's own lagged order imbalance predicted its returns at up
to 30 minutes in 1996 and only up to 5 minutes in 2002 (Chordia, Roll & Subrahmanyam 2005, *Journal of Financial
Economics* 76(2), per-stock regressions for the 150 largest NYSE stocks) [PR, publisher-verified 2026-12-17; CR-6
corrected an earlier "market-wide" wording].

### C. Mechanism
Price discovery concentrates in the most liquid contract within seconds; at bar scale the lead has already been
absorbed. [L4]

### D. Mathematics
ρ(L) = corr(r_A,t, r_B,t+L); in Pine with k ≥ 1, `ta.correlation(rA[k], rB, W)` estimates ρ(+k) (A leads) and
`ta.correlation(rA, rB[k], W)` estimates ρ(−k) [atlas 15 I6, R10 correction]. Holm over pairs × lags.

### E. Data
R7-T1 (12 pairs × 4 lags, 1H); R7-T1d (6 same-source 15m pairs, 2026-01-20 → 04-15); E11 C1 (10 pairs × TF, OOS).

### F. Implementation
None (diagnostic only).

### G. Reliability — results
- R7-T1: no liquid index pair exceeds its band (ES-NQ −0.003 to +0.023, band ±0.025); 8 of 48 raw exceedances vs 2.4
  expected; none survives Holm; NQ-MBT significant at both ±1 lags, the signature of stale prices [atlas 15 I6]. [L2]
- R7-T1d: five raw exceedances vs 1.2 expected; smallest Holm p 0.028 (ES leading GC by 30 minutes, ρ 0.048: 0.25% of
  variance) [atlas 15 I6]. [L2]
- E11 C1 (pre-registered, OOS): R²_rel −0.0012 to +0.0032; the reference moves the prediction by 0.07-0.08 ticks for
  ES/NQ at 1m; smallest Holm p 0.16 [E11 C1]. [L2]

### H. Failure
A single significant lag read as tradable; significance at both ±1 (non-synchronous trading, not leadership).

### I. Validation
Done (E11 C1).

### J. APEX integration
Not used, because E11 C1 found no out-of-sample predictive value (ARCH §0 intermarket row; REG INT-03 evidence).

### K. Sources
Huth & Abergel (2014) [PR, publisher-verified 2026-12-17]; Chordia, Roll & Subrahmanyam (2005) [PR, publisher-verified
2026-12-17]; [atlas 15 I6,
R7-T1/T1d]; [E11 C1].

---

## 7. SMT divergence

### A. Concept
Bearish SMT: the chart trades through its prior swing high while a correlated reference fails to trade through its
time-matched swing high (bullish: the mirror). Read by practitioners as a stop run before reversal. [L5 as a reversal
claim]

### B. Foundation
Practitioner theory (ICT "smart money technique") [PH]. No peer-reviewed support was found by the studies [study:
smt_inter §2.1].

### C. Mechanism (as claimed)
The non-confirming sister shows the sweep lacked broad participation. The measured mechanism is different: the small
"opposite pool first" tilt is the chart's own overshoot and raid class [atlas 15 I7]. [L4]

### D. Mathematics
Swing on A at bar T (strict pivot, usable from T + L); twin on B: R_B = max(high_B[T − w … T + w]), w ≤ 2; B intact at
A's confirmation; divergence if B has not exceeded R_B by the decision bar. With the `[1]` reference read the
classification is deferred one confirmed bar [atlas 15 I7].

### E. Data
smt_inter: CME 1h 2025-03 → 2026-04 and 5m/15m 2026-01 → 04, 14 pair orientations; E11 C6: chronological split,
13,448 / 10,295 events.

### F. Implementation
None in v1 (no reference request is on by default).

### G. Reliability — results
- E11 C6 (pre-registered, OOS), adjusted for overshoot and raid class: reversal race −0.074 [−0.182, +0.033];
  opposite-pool-first −0.061 [−0.191, +0.068]; Holm 0.35; raw reversal 49.5% (SMT) vs 51.0% (joint). Unchanged with a
  true `[1]` sister read and without corrupt GC 1h events [E11 C6, R10]. [L2]
- smt_inter (pooled): 1-ATR reversal 50.5% vs 50.8% (n 16,258 / 16,187); with Pine's 1-bar delay 49.7% vs 50.7%; at
  PDH/PDL, 2-ATR reversal SMT 41.6% vs joint 59.2%; PSP 50.4% vs 49.8% [atlas 15 I7]. [L2]
- Public studies: 55-62% win rates fell to 49.4-50.8% once events moved to the confirmation bar [atlas 15 I7]. [L2]
- Breadth divergence at a new high or low (the internals analogue): continuation *more*, −5.3 pp [−12.2, +2.4]
  [atlas 15 I7; study: x1_internals §0.3]. [L2]

### H. Failure
Computing divergence at the swing bar (look-ahead); using it as a reversal vote or a side chooser.

### I. Validation
Done (E11 C6). A per-chart ledger race (SMT-reversal vs joint-reversal, z ≥ 2.5, n ≥ 100 per arm, same sign in both
halves) is the only path the atlas allows to a reversal reading [atlas 15 I7].

### J. APEX integration
Not used, because E11 C6 is null with both OOS signs negative: weight 0 everywhere (D, signal state, raid class, PoT)
[E11 §9.4; ARCH A-41].

### K. Sources
[E11 C6, §9.4, R10]; [atlas 15 I7]; [study: smt_inter §1.1, §1.6-1.10, §2.1-2.2; x1_internals §0.3].

---

## 8. The persistent sister-swept state

### A. Concept
A chart liquidity pool whose time-matched twin on the reference was traded through 2-31 bars ago while the chart's
pool is still intact. [L2 as a measured association; L4 as a reach shift]

### B. Foundation
Consistent with convergence between closely related instruments (pairs convergence at longer horizons: Gatev,
Goetzmann & Rouwenhorst 2006, *Review of Financial Studies* 19(3)) [PR, study-verified]; no causal claim.

### C. Mechanism
Unknown. The large "fresh" effect at ages 0-1 is the chart's own wick proximity and range burst, visible without a
second symbol [atlas 15 I8]. [L4]

### D. Mathematics
REG INT-04 (not built): logit p += β·f(age)·q_ref with f = 0 at ages 0-1, 1 at 2-31, a linear taper to 0 over 32-47;
β prior +0.05 [E11 §9.4]. Atlas 15 I8's version: β prior +0.08 with 50 prior records, clamp [−0.2, +0.3] (§12 D1).

### E. Data
smt_inter (discovery, all dates); E11 C2 re-split: n 168,321 pool-bars, 19,787 in state.

### F. Implementation
Not computed in v1 [REG INT-04].

### G. Reliability — results [E11 C2 with R10]
- OOS refit +0.138 logit [+0.058, +0.218]; placebo −0.035 [−0.168, +0.099]; survives every data-quality filter
  (+0.128 to +0.133). [L2]
- IS +0.047 [−0.030, +0.125]; strict filter IS +0.018 [−0.067, +0.103]. [L2]
- Not independent: smt_inter chose this state and its 2-31 age bucket on all dates; E11's OOS rows are 40.4% of that
  discovery sample (37.8% of state rows). The pooled fit on E11's rows is exactly smt_inter's +0.0777 [+0.023, +0.133].
  Grade stays **weak** [E11 §0 C2, §9.6; ARCH A-40]. [L2]
- Size: about +1 pp hit rate at a 35% base [E11 §9.4]. [L2]

### H. Failure
Pairs decouple (§5); different trading hours freeze the state; treating it as direction (it is target-specific).

### I. Validation
Re-run C2 unchanged on bars after 2026-04-15 before building; the offline data end on 2026-04-15 (except 12 MNQ RTH
sessions), so this needs new data [ARCH §21, §22.2].

### J. APEX integration
Not used in v1, because the only positive test ran inside its discovery sample (ARCH A-40; REG INT-04 RESEARCH).

### K. Sources
Gatev, Goetzmann & Rouwenhorst (2006) [PR, study-verified]; [E11 C2, §9.4, §9.6, R10]; [atlas 15 I8]; [study:
smt_inter SMT-2/3/4]; [ARCH A-40, §21]; [REG INT-04].

---

## 9. Relative strength and reference-structure agreement

### A. Concept
(i) β-residual relative strength: has the chart moved less than its beta-implied share of the reference's move?
(ii) Structure agreement: does the reference's structure bias agree with the chart's? [L5 as "laggard catches up" or
"confirmation"]

### B. Foundation
Pairs convergence at daily-to-monthly horizons, declining profitability (Gatev et al. 2006; Do & Faff 2010) [PR,
study-verified]; the literature does not say which leg moves.

### C. Mechanism
Same as §8; the continuous residual and the discrete sister state measure the same thing [atlas 15 I5]. [L4]

### D. Mathematics
β = Cov(r_A, r_B)/Var(r_B); ε_t = r_A,t − β·r_B,t; RS_n = Σ_{i<n} ε_{t−i}; z_RS = RS_n/(σ_ε √n), a display scale
(asynchronous closes make ε autocorrelated) [atlas 15 I5].

### E. Data
smt_inter own-path-controlled panel; E11 C3 (1h, 5m).

### F. Implementation
None.

### G. Reliability — results
- Residual RS: +0.014 [−0.004, +0.031] logit to pool-hit odds, n.s. [atlas 15 I5]; an NQ-minus-ES leadership proxy had
  no effect [study: x1_internals §1.9]. [L2]
- E11 C3: reference structure agreeing with the chart's: 1h −2.0 pp [−7.0, +3.1]; 5m +2.5 pp [−3.2, +8.7]; Holm 0.77.
  [L2]

### H. Failure
Using both RS and the sister state (double counting); "long the strongest, short the weakest" (no quantitative
support).

### I. Validation
Done (E11 C3).

### J. APEX integration
Not used, because C3 and the RS panel are null (ARCH §0 intermarket row: weight 0).

### K. Sources
Gatev et al. (2006); Do & Faff (2010) [PR, study-verified]; [atlas 15 I5]; [E11 C3]; [study: smt_inter §1.11-1.12,
§2.3; x1_internals §1.9].

---

## 10. Macro references: dollar, yields, gold, oil, breadth, volatility indices, crypto, risk-on/off

These references share one A-K profile, so they are treated together; KB29 holds the macro drivers.

- **A Concept.** A macro series shown beside, or used inside, the chart's analysis. [L5 as any fixed relationship]
- **B Foundation.** Spec §15: "Do not hardcode economic relationships as permanent truths." Dollar index composition:
  USDX = 50.14348112 × EURUSD^−0.576 × USDJPY^0.136 × GBPUSD^−0.119 × USDCAD^0.091 × USDSEK^0.042 × USDCHF^0.036 (ICE
  methodology) [DOC, study-verified: atlas 15 I9]. Sentiment and breadth measures do not predict near-term returns
  (Brown & Cliff 2004) and are caused by past returns (Wang, Keswani & Taylor 2006) [PR, study-verified].
- **C Mechanism.** Common macro factors; their sign changes with the regime (stock-bond correlation sign history
  unverified in atlas 15). [L4]
- **D Mathematics.** As §2 D; yields as Δy in bp; ZN price moves opposite to yield.
- **E Data.** 6E as the closest dollar proxy (5 weeks); x1_internals: 35-37 sessions in 2026 (1,571 race events); VIX
  history (KB29); BTC perpetual funding 2019-09 → 2025-01.
- **F Implementation.** None in v1 beyond the optional R8 request (one reference at a time).
- **G Reliability — results** [L2 each]:

| Reference | Measured | Source |
|---|---|---|
| Dollar (6E proxy) | 6E-GC +0.50, 6E-ES +0.65 over five weeks; no predictive test | atlas 15 I9, R7-T1 |
| Yields / ZN | none in the studies | atlas 15 I10 |
| Gold-silver | GC-SI 15m ρ 0.798, p10 0.69, no sign flips, inside fat-tail nulls | atlas 15 I11, R7-T1d |
| Crude oil | ES-CL full ρ −0.27, rolling median +0.07, 53-59% opposite-sign windows | atlas 15 I12; E11 C4 |
| Index sisters | ρ 0.80-0.96; dispersion 1.3-1.8× fat-tail nulls | atlas 15 I13 |
| Breadth (TICK, ADD, VOLD, TRIN) | no race prediction beyond geometry (ΔADD −0.011 [−0.111, +0.089]); log-loss worse when added | atlas 15 I14; study: x1_internals |
| VIX family | ΔVIX predictive correlation 0.000; as a variance input see KB12 §10 | atlas 15 I15 |
| BTC perp funding | negative funding: BSL first +5.2 ± 2.1 pp above calibrated geometry (Binance BTC 1h, 7,444 races) | atlas 15 I16; study: x1_positioning §0.5 |
| Risk-on/off composite | none | atlas 15 I17 |

- **H Failure.** Fixed signs; composites that repeat their components with unstable loadings; breadth on a delayed
  chart without the freshness guard.
- **I Validation.** None scheduled for v1. Funding is the only candidate with a two-half sign check (ledger-gated).
- **J APEX integration.** Not used, because no macro reference has a tested predictive role at APEX horizons (ARCH §0
  intermarket weight 0). Event timing from macro releases is used, via M14's manual event list (KB29 §3, §5; KB30).
- **K Sources.** [atlas 15 I9-I17, I22, I23]; [KB29 §2-§4]; [study: x1_internals §0-2; x1_positioning §0.5;
  x1_implied_vol §0]; Brown & Cliff (2004), Wang, Keswani & Taylor (2006) [PR, study-verified].

---

## 11. Default reference symbols (when the user turns R8 on)

Rule (E11 §9.5, pre-declared): a same-complex sister with rolling W100 p10 ≥ 0.5, no sign flips, and fresh on ≥ 95%
of chart bars.

| Chart | Default reference | Evidence |
|---|---|---|
| ES ↔ NQ | each other | ρ 0.96, p10 0.92 (5m) / 0.89 (1h); 0.00% missing |
| YM | ES | 0.91, p10 0.77; ES fresh on 99.99% of YM bars |
| RTY | ES | 0.88, p10 0.70 |
| GC | SI | atlas R7-T1d (0.80, p10 0.69); not re-tested in E11 |
| 6E | 6B | atlas R7-T1d (0.88, p10 0.82) |
| CL | none (user-configurable) | ES-CL and GC-CL flip sign in 31-65% of windows |
| BTC | none (ETH if available) | BTC-NQ quarterly 0.19-0.61; NQ stale on 33% of BTC bars |

[L2] ARCH ships R8 OFF; the table is the default *when* it is turned on [ARCH A-41: "the reference defaults … stand"].

---

## 12. Definition differences (which governs)

| # | Topic | This folder's sources say | ARCH / MATH / REG say | Governs |
|---|---|---|---|---|
| D1 | Sister-swept shift | Atlas 15 I8: INCLUDE-OPTIONAL, β prior +0.08, clamp [−0.2, +0.3]. E11 §9.4: ship as provisional, prior +0.05, clamp [0, +0.15], ledger guard | A-40, §21, REG INT-04: RESEARCH, not built in v1; re-run C2 on post-2026-04-15 bars first | ARCH (R10 found the C2 pass inside the discovery sample) |
| D2 | Agreement statistic and its use | Atlas 14 F8: unsigned A = abs(Σ)/Σ abs(s) ∈ [0, 1]; confidence factor g = C·A^γ in Forecast Quality; neutral rule A < 0.5 or C < 0.5 blocks BALANCED; β_MTF learned behind a gate | F-27: signed A_c toward the marker side ∈ [−1, 1]; abstain only at A_c = −1; no g, no learned β (λ = 0) | ARCH (E11 §9.2 measured λ = 0) |
| D3 | ρ priors for n_eff | Atlas 14 R7-T3: 0.254 / 0.285 / 0.009 → n_eff 2.20 [2.04, 2.40] (5 CME series) | F-27: 0.22 / 0.31 / 0.06 (Day), 0.25 / 0.36 / 0.08 (Scalp) → 2.15 / 2.05 (E11 §5.4, 13 datasets) | MATH |
| D4 | Freshness rule | Atlas 15 I2: time − t_ref ≤ 2·tf; E11 §9.4: stale when the last reference bar is ≥ 5 chart bars old or fewer than 100 aligned bars | F-26 (HTF rows): age net of scheduled breaks > 2.0·tf. INT-03: "q_ref = 0 when stale", threshold not stated | F-26 for HTF rows; for q_ref the threshold is open (§14 Q2) |
| D5 | Correlation display | Atlas 15 I3/I4, KB29: INCLUDE-OPTIONAL with a stability gate | ARCH v1 has no correlation readout; only q_ref (OFF) | ARCH |
| D6 | Fresh HTF-close read | Atlas 14 F3: an allowed alternative (one chart bar earlier) | Only `[1]` + `lookahead_on`; the fresh read is RESEARCH (V-F11b) until verified on TradingView | ARCH |

---

## 13. Red-team notes

- E11's BTC-only A2 effect (+5.5 pp, post hoc) and the BTC HTF-opposition candidate (about −0.2 logit when both rows
  oppose) are not shipped; they need the per-chart ledger [E11 §9.1].
- E11's A3 CI excludes 0 only with day blocks; with week blocks it is −1.3 [−2.7, +0.2] (p 0.086). The verdict "not
  supported" holds either way [E11 §0 A3 R10].
- All intermarket nulls are on 2022-2026 data. Regimes with very different cross-asset structure (2008, 2020) are not
  in the samples; KB29 §4 uses 1990-2025 VIX terciles but only one year of intraday cross-asset data.

---

## 14. Open questions

1. Does the sister-swept state replicate on bars after 2026-04-15 (C2 unchanged)? This decides INT-04.
2. What staleness threshold should INT-03 use: 2·tf (atlas 15), 5 chart bars (E11) or F-26's break-aware rule? It
   matters only once INT-03 has a consumer.
3. Is the BTC HTF-opposition effect (−4 to −6 pp target hit when both rows oppose, post hoc) real on a second crypto
   venue?
4. Does negative BTC funding's +5.2 pp BSL-first effect hold out of sample and after costs?

---

## 15. Sources

**Peer-reviewed** (status as recorded by the citing document):
- Forbes, K. J. & Rigobon, R. (2002). No contagion, only interdependence: measuring stock market comovements.
  *Journal of Finance* 57(5), 2223-2261. [PR, verified in KB29 §4]
- Chordia, T., Roll, R. & Subrahmanyam, A. (2005). Evidence on the speed of convergence to market efficiency.
  *Journal of Financial Economics* 76(2), 271-292 (May 2005). doi:10.1016/j.jfineco.2004.06.004. [PR, publisher-verified
  2026-12-17; the 30/10/5-minute horizons read in Table 2 of the accepted manuscript (eScholarship qt8wb6140g):
  per-stock regressions, not market-wide]
- Gatev, E., Goetzmann, W. N. & Rouwenhorst, K. G. (2006). Pairs trading: performance of a relative-value arbitrage
  rule. *Review of Financial Studies* 19(3), 797-827. [PR, study-verified; search-verified in the Phase 3b review]
- Do, B. & Faff, R. (2010). Does simple pairs trading still work? *Financial Analysts Journal* 66(4), 83-95. [PR,
  study-verified; search-verified in the Phase 3b review]
- Brown, G. W. & Cliff, M. T. (2004). Investor sentiment and the near-term stock market. *Journal of Empirical
  Finance* 11(1), 1-27. [PR, study-verified; search-verified in the Phase 3b review]
- Wang, Y.-H., Keswani, A. & Taylor, S. J. (2006). The relationships between sentiment, returns and volatility.
  *International Journal of Forecasting*. [PR, study-verified]
- Huth, N. & Abergel, F. (2014). High frequency lead/lag relationships: empirical facts. *Journal of Empirical
  Finance* 26, 41-58 (March 2014); doi:10.1016/j.jempfin.2014.01.003; preprint arXiv:1111.7103. [PR; journal
  record publisher-verified 2026-12-17 on ScienceDirect (abstract read); the detailed accuracy and bp figures are
  study-verified. Earlier drafts of this document listed it as a preprint only]

**Official documentation:** Pine Script v6 manual, "Other timeframes and data" (gaps, lookahead, data feeds) and
"Repainting"; reference for `request.security`, `ta.correlation` [DOC, atlas-verified via the local mirror]; ICE US
Dollar Index methodology (weights as quoted by atlas 15 I9) [DOC, study-verified].

**Practitioner:** SMT divergence ("smart money technique", ICT) [PH].

**Unverified (named, not used as evidence):** Epps (1979) on asynchronous-close correlation bias.

**Project sources:** atlas 14 (§1.1, F2-F4, F8, F14, §6.1, R7-T2/T2b/T3); atlas 15 (I1-I17, I21-I23, R7-T1/T1b/T1c/
T1d); E2 (T10 via atlas 14); E3 H3; E11 (§0, §5-§7, §9, R10); E14 P6; KB29 §2-§6; lenses smt_inter, x1_internals,
x1_implied_vol, x1_positioning, bias_dol, ict_struct, pine_eng; ARCH (§0, §3.1 rows 13/14/18, R8, R-54, R-82, A-40,
A-41, §21, §22.2); MATH (F-26, F-27, EX-23); REG (HTF-01-04, INT-03, INT-04).
