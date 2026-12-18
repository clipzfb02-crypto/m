# 06 · Market structure: pivots, swings, breaks, protected extremes, ranges and the structure state

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 06. Role: knowledge-base writer, market structure: swing detection (fractal, ATR
directional change, percentage and adaptive pivots), the tie rule, developing versus confirmed pivots, internal and
external structure, HH/HL labels and equal highs/lows, break rules and the BOS reference, BOS, CHoCH and MSS,
protected and weak extremes, the dealing range, displacement, failed and accepted breaks, range boundaries and
compression, the structure state machine, trend exhaustion, higher-timeframe structure, structural quality and the
setups built on structure. Key: `KB06_structure`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part III §5 ("Develop a complete structural event system.
Do not treat every high or low as equally important"), §5.1 (swing detection: "Compare their lag, stability,
false-positive rates and repainting risks. Never backdate a signal to an earlier bar when the required confirmation
only became available later"), §5.2 (BOS: wick, close, minimum ATR distance, relative volume, follow-through,
structural significance; "Avoid defining BOS through a single untested arbitrary threshold"), §5.3 (CHoCH and MSS: "A
CHoCH event must not be automatically treated as a profitable reversal"), §5.4 (structural quality: "Study each
component independently before combining them"), §1.3 (evidence levels) and Part XXIII §31 (the A-K template).
Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§18 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n, AI-n]** and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**. The SUT-R reference implementation
`apex/APEX_TESTS/phase6/ref/sutr_structure.py` **[SUT-R]** is the executable reading of those rules.

**Companion documents (cross-referenced, not repeated):**
- `08_ICT_AND_SMC/ICT_AND_SMC.md` **[KB08]**: the ICT/SMC vocabulary (§5) and the dealing range, premium/discount, OTE
  and IPDA (§6, with checks I1 and I2). This document owns the structure *engine*; KB08 owns the vocabulary's
  provenance and the P/D race mathematics.
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: swing extremes as pools, the 14-state lifecycle, sweeps, reach
  and the distance-matched baseline S(d).
- `09_WYCKOFF/WYCKOFF.md` **[KB09]**: trading ranges (§3), springs and upthrusts (§5): the failed-break object in
  Wyckoff's vocabulary.
- `05_AUCTION_THEORY/AUCTION_THEORY.md` **[KB05]**: acceptance and rejection in AMT terms (§4), failed auctions (§6).
- `10_PRICE_ACTION/PRICE_ACTION.md` **[KB10]**: legs and the overshoot law, measured moves, Brooks concepts, S/R.
- `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` **[KB11]**: volume at breakouts (§11; the relative-volume item of spec §5.2).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: block bootstraps, multiple testing, overlap-aware intervals.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| ∞5 fractal pivots, major/minor swing points; ∞5.1 fixed windows, ATR thresholds, directional change, zigzag, adaptive and volatility-normalised pivots; lag, stability, false positives | §2 |
| ∞5.1 equal prints and the tie rule (a stability and repaint question) | §3 |
| ∞5.1 repainting risk; "never backdate a signal" | §4 |
| ∞5 swing, internal and external structure | §5 |
| ∞5.2 wick vs close, minimum ATR distance, relative volume, structural significance | §6 |
| ∞5.2 bullish/bearish, internal/external, confirmed BOS; ∞5.3 CHoCH, previous structure, follow-through | §7 |
| ∞5.3 invalidation; protected extremes and the dealing range | §8 |
| premium / discount (∞6.3, as a structural location) | §9 |
| ∞5.3 MSS and why definitions differ | §10 |
| ∞5.4 relative ATR displacement, break magnitude | §11 |
| ∞5 price acceptance, breakout failure; ∞5.2 failed BOS | §12 |
| ∞5 range boundaries; compression and expansion | §13 |
| ∞5 market state, trend transitions, breakout continuation | §14 |
| ∞5 reversal confirmation; trend exhaustion | §15 |
| ∞5.4 higher-timeframe alignment | §16 |
| ∞5.4 structural quality and each component | §17 |
| setups built on structure (BOS, CHoCH, retest, failed breakout) | §17 G |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 04 …]**, **[atlas 14 …]**, **[atlas 11 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited by entry name, never edited). Atlas 04 is the feature-level structure reference. |
| **[R1-T1]**, **[R1-T2]**, **[R1-T3]** | Tests run for atlas 04 (pivot lag/density; flip rates and the FIX rule; the BOS reference), as reported there. **[R10-C1…C6]** are atlas 04's red-team checks. |
| **[R7-T2]**, **[R7-T2b]** | Tests run for atlas 14 (HTF leak size; MTF agreement with week-block CIs). |
| **[E7 …]**, **[E16 …]**, **[E3 …]**, **[E11 …]**, **[E10 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. E7 has been red-teamed since atlas 04 was written (E7 "Red-team verification (R10)", R1-R5); where atlas 04 says "not yet red-teamed", E7 R3 governs. |
| **[study: x §n]** | `dev-notes/study/x.final.md` lens reports (`ict_struct`, `smc_impl`, `price_action`, `quant_regime`, `wyckoff_sd`, `bias_dol`, `academic_sr`), as quoted by atlas 04 or read directly. |
| **[S1-chk]** | This document's own check in `checks/` (§2 G, §3 G). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[study-verified]**, **[unverified]**, **[classic]** | Verification status as recorded by the citing project document. Not re-opened here. |
| **[publisher-verified 2026-12-17]**, **[source-opened 2026-12-17]** | Added by the CR-6 citation pass. Publisher-verified: the journal's own page was opened and the venue, volume, issue and pages read from it. Source-opened: the arXiv or SSRN record was opened and the title, authors and dates read from it (a preprint stays [PRE]). |

**What this document does not repeat.** Atlas 04 (1,209 lines) holds every structure feature's definition, Pine
form, data budget, R1 test tables and the STR-X1…X12b designs. E7 holds the pre-registered rule tests and the rule
set S1-S17. KB08 §5-§6 holds the ICT/SMC reading. This document adds: (i) one A-K treatment per spec topic, with the
engine rule that governs; (ii) what E7's red team, E16 and E2 found after atlas 04 was written; (iii) one check of my
own showing that pivot density is random-walk geometry and quantifying when the tie rule matters (§2 G, §3 G);
(iv) the definition differences and which governs (§18); (v) what is still unknown (§20).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Which pivot method? | Fractal p = 3 (internal) and p = 5 (swing), leftmost-wins, hand-coded; HTF rows p = 3. ATR-ZigZag k = 3 is an optional display only. Chosen on lag, density and stability; no method has directional skill. | [ARCH §3.1 row 3; MATH F-08; LEDGER rows 20, 22; C-16] |
| 2 | Is pivot density (about 19 per 100 bars at p = 3, 12 at p = 5) a market property? | No. It is the Sparre Andersen probability for a symmetric random walk: 19.53 and 12.11 per 100 bars in closed form; 18.2 and 11.5 on Brownian bar highs/lows. Real data sit near these values (E7 F3 19.91 pooled; R1-T1 18.7-20.3); the CME series match their R1-T1 sign-flip nulls within 0.3, while BTC 1h sits 0.8-1.2 above its null (§2 G). E7's pooled figure has no null of its own. | **[S1-chk]**; [E7 B1]; [R1-T1] |
| 3 | Do confirmed fractal levels "hold"? | Slightly: traded through 2.1-2.4 pp less often than a random level at the same ATR distance within 10 bars (pooled). After E7's red team: **significant on BTC 1h only**; every CME market lies below its own null mean but inside its band. | [E7 B0 item 1, R3 item 1; LEDGER rows 20-21] |
| 4 | When does the tie rule (leftmost vs newest equal) matter? | When ATR spans few ticks: the two rules disagree on 46-67% of pivots at ATR 2-4 ticks, 16% at 16 ticks, 5% at 100 ticks. The engine hand-codes leftmost-wins. | **[S1-chk]**; [C-23; MATH AI-14] |
| 5 | Close or wick break? | Close. Same follow-through (paired Δ within ±0.04 ATR), 21-23 pp fewer 5-bar false breaks, 36-59% fewer flips. Wick breaks are sweeps (KB07), not structure. | [E7 Q2; LEDGER rows 23-24] |
| 6 | Do BOS or CHoCH predict follow-through? | No: 0/10 tests pass OOS (−0.07 to +0.08 ATR). The study's swing-CHoCH hint (53.7%) was not confirmed (+2.0 pp [−1.6, +5.3], n 834). MSS 49.4% (n 4,032). | [E7 Q2, A11.3; study: ict_struct B1] |
| 7 | Is the structure state a direction? | No, and mildly the reverse: its 20-bar hit rate is 2.1-3.7 pp **below** drift, on the CME pool alone too (F3 −3.9 pp [−6.9, −0.7]). Not linear autocorrelation. As a vote (E2 STRUCT_MOM) it passes 0 of 8 datasets. | [E7 Q6, R3 item 4, C5; LEDGER rows 25, 34] |
| 8 | What do protected and weak extremes give? | Geometry: the weak-before-protected race is calibrated to the driftless formula (65.3% vs 65.8%, n 12,148, v2 rule). For the corrected rule, real 1h data give −3.4 / −4.3 / −0.4 pp (NQ/ES/BTC), inside or at the edge of the random-walk spread (sd 1.9 pp). | [study: ict_struct B2; R10-C5, C6; LEDGER row 31] |
| 9 | Do failed breaks, ranges, displacement or HTF alignment add direction? | No. Failed breaks are the modal outcome (49-58%) but "fail more than extend" is BTC-only; NR7 breaks go with the trend 4.7 pp *less* than geometry; DB2.0's pass is BTC 1-bar-return momentum; HTF agreement −1.0 pp [−3.5, +1.6]. | [E7 Q2-Q4, R3; E11; LEDGER rows 27, 28, 33, 35] |
| 10 | Any setup built on structure that works? | No. E16: RV_CHOCH net −0.046 R, edge −0.000; EX_STRUCT 15m hits target 2-4 pp more than random with no R edge; TC_RETEST 1h is *worse* than random (BTC-driven). | [E16 T.1, R10] |

**What APEX should do.**
- **INCLUDE-CORE (geometry, zero direction weight):** fractal pivots p = 3/5 leftmost-wins as a level source; the
  protected reference and the dealing range [protected, weak]; the close-rule break as the state update.
- **CONTEXT-ONLY:** BOS/CHoCH labels, the structure state ("structure, not a forecast"), HH/HL labels and EQH/EQL
  (0.10·A), failed-break labels, displacement as an attribute, P/D, the range box (edges are DOL levels), HTF
  agreement as a readout.
- **OPTIONAL-OFF:** ATR-ZigZag k = 3 leg display; the MSS reason code; the "fractal level holds" first-passage offset.
- **RESEARCH-ONLY:** a crypto continuation term keyed on the signed 1-bar return; the CME contrarian HTF-state lead;
  exhaustion and swing-contraction features; EX_STRUCT 15m hit-rate context.
- **EXCLUDE:** wick-confirmed BOS; any structure-derived direction vote (`wS`, counter-draw ×0.5); a structural
  quality composite; breakout-direction or expansion bonuses after compression.

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M03 Market Structure:** "chart pivots p = 3 (internal) / p = 5 (swing), leftmost-wins; protected refs; range box;
  EQ marks"; outputs pivot events at the confirmation bar (i + p), close-rule BOS/CHoCH, protH/protL, failed-break
  and MSS reason codes, and the structure state s_str ∈ {−1, 0, +1} with weight 0 → M04, M18, M19, M22, M25.
- **M04 Liquidity Database:** pivots and EQH/EQL as pool sources (KB07 §3).
- **M13 Higher-Timeframe Engine:** HTF pivots and tuples (`expr[1]` + `lookahead_on`).
- **M18 Directional Engine:** the structure state as context ("not a forecast"), the MTF consensus A_c (readout), the
  first-touch tilt (from MATH F-34, not from structure).
- **M19 Setup Engine:** setup-family tags (continuation / reversal / range / expansion) as reason codes.
- **M22 Risk Assessment:** the structural stop I per side (protected extreme as an invalidation option).
- **M25 Visual Engine**, **M26 Debug & Diagnostics:** labels, boxes, data-window exports.
- **Not fed:** M17 DOL ranking receives levels from M04, never a structure vote; M20/M21/M23 take no structure
  direction input [LEDGER row 34].

**Notation** (atlas 04 §0; MATH F-08…F-10):

| Symbol | Meaning |
|---|---|
| τ, A, A^f | tick (`syminfo.mintick`); Wilder ATR(14); the frozen ATR at the event |
| p, i | fractal order (bars on each side); pivot bar index |
| I(3), S(5) | the internal machine on p = 3 pivots; the swing machine on p = 5 pivots [ARCH R-80] |
| R^H, R^L | the BOS reference level (bullish, bearish) |
| P_L, P_H | protected low (bullish state), protected high (bearish state) |
| W_H, W_L | weak extreme: the running high (bull) or low (bear) of the current leg |
| pos | (C − DR_lo)/(DR_hi − DR_lo), position in the dealing range |
| G = b/(a+b) | driftless geometry: P(target at distance a before stop at distance b) for a continuous martingale |
| δ = k·A | directional-change threshold (ATR ZigZag) |
| K@t | knowable at the close of bar t (`barstate.isconfirmed`) |

**Evidence levels in this domain.** L1: OHLC. L2: pivot density, lag, swing size, ATR-normalised break distance.
L3: "pivot confirmed at i + p", "close beyond R^H" (BOS/CHoCH), "close back inside within 5 bars" (failed break),
"NR7 box". L4: "bullish structure", "trend", "transition", "range", "the weak high is the objective". L5: "smart money
broke structure", "stops rest beyond the swing", "a CHoCH means sellers took control", "trapped breakout traders".

**How evidence is judged.** A level claim must beat a distance-matched random level (and the sign-flip null); a
race claim must beat G; a direction claim must beat the drift baseline *and* the sign-flip null; a density or
frequency claim must beat a null that keeps the volatility path. Pooled results are read per asset class after E7's
red team, which found most pooled "structure effects" to be BTC 2016-2025 phenomena [E7 R4].

---

## 2. Swing detection: fractal, directional-change, percentage and adaptive pivots

### A. Concept
A swing point is a local extreme that the market has visibly turned away from. Methods differ in how "turned away" is
measured: by **time** (a fractal pivot dominates p bars on each side), by **size** (a directional-change / ZigZag
pivot is confirmed by a retracement of δ = k·ATR from the running extreme), or by a **percentage** threshold. "Major"
and "minor" swings are the same object at two scales.

### B. Foundation
- Fractal pivots: Williams' 5-bar fractal (p = 2); ICT's "3-candle swing" (p = 1) [PH, via study: ict_struct §1.1].
- Directional change: Glattfelder, Dupuis & Olsen (2011), 12 empirical scaling laws in tick FX data, including mean
  overshoot ≈ δ [PR, study-verified full text]; for driftless Brownian motion the maximum gain before a drawdown δ is
  Exponential with mean δ (Taylor 1975; Lehoczky 1977; restated by Glattfelder & Golub 2022) [PRE/EDU, via study:
  price_action L6].
- Pivot density on a random walk: the Sparre Andersen theorem — for a symmetric continuous random walk, the
  probability of staying below the start for p steps is C(2p, p)/4^p, whatever the step distribution [EDU].
- Pine: `ta.pivothigh/pivotlow` "returns price of the pivot high point"; the tie rule is undocumented [DOC, via atlas
  04 Sources].

### C. Mechanism
A pivot is a *measuring device*. Practitioners hold that stops rest beyond swing extremes (L5); the only measured
analogue is stop clustering just beyond **round numbers** in FX (Osler 2003) [PR], not beyond swings. The detector
supplies levels, legs and invalidation points; whether price respects them is an empirical question answered in G.

### D. Mathematics
- **Fractal, leftmost-wins (engine) [MATH F-08]:** bar i is a swing high of order p iff
  H_i > max(H_{i−p..i−1}) and H_i ≥ max(H_{i+1..i+p}); lows mirror. K@ i + p. Pine form at t = i + p:
  `high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)` (AI-14). Type L3.
- **Density on a driftless random walk of closes** (each side independent):
  P(centre is a strict max) = (C(2p, p)/4^p)², so highs + lows per 100 bars = 200·(C(2p, p)/4^p)²:
  p = 1: 50.0; p = 2: 28.1; p = 3: 19.5; p = 5: 12.1; p = 8: 7.7 [S1-chk, closed form].
- **ATR ZigZag [atlas 04 "ATR ZigZag pivots"]:** up mode tracks the running max M and the minimum m of lows after
  bar(M) (reset when a new extreme prints); confirm the high when L_t ≤ M − k·A_t; a bar that sets a new extreme
  never confirms. K@ the confirming bar; lag variable.
- **Percentage ZigZag:** δ_t = π·M_t; not volatility-adaptive (spec §13.1 forbids instrument-specific thresholds).
- **Adaptive / volatility-normalised options:** δ_t = k·√(A14·A100) (study: quant_regime §1.6) or a time-of-day
  deseasonalised ATR (E4; E7 §E S3). Fractal pivots need no normalisation: their density is scale-free.

### E. Data
OHLC on confirmed bars. Session gaps and contract rolls create artificial extremes (atlas 04 "Fails when").

### F. Implementation
M03 computes pivots by F-08 on the chart (p = 3 and p = 5); M13 supplies HTF pivots (p = 3, v2 `biasLen`) through
`expr[1]` + `lookahead_on`. ZigZag k = 3 is OPTIONAL-OFF display [LEDGER row 22]. The SUT-R reference reproduces the
same machine off-platform [SUT-R].

### G. Reliability — results
**[S1-chk] Pivot density is random-walk geometry (new).** `checks/s1_pivot_density_ties.py` (seed 20261211, 200,000
driftless Brownian bars, 32 sub-steps per bar, no market data). Output `checks/s1_pivot_density_ties.out.txt`:

| p | closed form (walk of closes) | sim: closes | sim: bar highs/lows | real (pooled 1h, E7 B1) | real (R1-T1, NQ1h / ES1h / BTC1h / NQ5m) |
|---|---|---|---|---|---|
| 2 | 28.12 | 28.27 | 25.60 | 27.88 | 26.3 / 26.3 / 28.6 / 26.8 |
| 3 | 19.53 | 19.51 | 18.19 | 19.91 | 19.0 / 18.7 / 20.3 / 19.2 |
| 5 | 12.11 | 12.05 | 11.52 | 12.76 | 11.8 / 11.9 / 13.2 / 12.2 |

Reading (L2): the "about 19 and 12 per 100 bars" that atlas 04 and E7 report are the Sparre Andersen values; no market
behaviour is needed to produce them. Real bar-high/low densities sit 0.3-3 per 100 bars *above* the Brownian-bar
value. On the CME series R1-T1's sign-flip nulls (which keep the volatility path) match the real values within
0.3 (e.g. NQ1h p = 3: 19.0 real vs 19.1 null), so there the excess over Brownian bars is in the volatility path
(clustering, the intraday clock, tick ties), not in direction. BTC 1h is the exception: 0.8-1.2 per 100 bars above its
own null at every p. A plausible reading (L4, not tested) is BTC's negative short-lag autocorrelation in the E7
in-sample window (ac1 −0.048, VR(20) 0.87; E7 C5), since mean reversion creates extra local extremes. Density
therefore cannot choose p; only lag and use can.

Earlier results:
- **Lag:** fractal exactly p bars; ZA1.5 mean 2.4 / median 1 / p90 5; ZA3 8.2 / 6 / 16.8 (1h) [E7 B1].
- **Density by session:** fractal roughly flat (NQ 5m F3 18.3-19.4 per 100 bars; NQ 1h 18.1-21.5); raw-ATR ZigZag
  follows the clock: NQ 1h ZA1.5 7.89 in Asia vs 29.94 in New York [E7 B1, R10 note].
- **Alternation:** 18-21% of consecutive fractal pivots repeat the same type; ZigZag alternates by construction
  [E7 B1; R1-T1].
- **Stability ("hold"):** within 10 bars of confirmation, fractal levels are traded through 2.1-2.4 pp less often than
  a random level at the same ATR distance (F3 48.1% vs 50.3%, n 9,038 OOS), decaying from 5 to 20 bars; ZigZag levels
  show no effect [E7 B1]. **E7 R3 item 1:** BTC is 71% of OOS pivots and is the only market outside its own null band;
  the CME-only pool fails the registered rule (F3 −2.2 pp, null −1.2 [−3.0, +0.1]); on NQ 5m a tick-rounded null
  absorbs F3, F5 survives. The pooled effect survives hour-of-day and ATR-percentile matching. L2, asset-specific.
- **Pivot levels as targets** are reached at the distance-matched rate at the DOL horizon (E3: level type neutral)
  [E7 §E S2; KB07 §7].

### H. Failure
Fast trends with no p-bar pullback (no pivot, no reference); coarse-tick feeds (ties, §3); gap and roll bars; a raw
ATR ZigZag in Asia hours (pivot drought) and after a volatility spike; reading density or a hold rate as "the market
respects swings".

### I. Validation
STR-X1 (= E7 Q1) is done; its open part is the asset-class calibration of the optional hold offset (Phase 6,
LEDGER row 21). STR-X12 (prefix-invariance repaint test) applies to every pivot object.

### J. APEX integration
**M03** (F-08 pivots, p = 3/5), **M13** (HTF p = 3), **M04** (pivots as pool sources, KB07 §3), **M25** (optional
ZigZag display). The −2 pp hold offset is OPTIONAL-OFF and may be switched on only per asset class after Phase 6
calibration [LEDGER row 21].

### K. Sources
[atlas 04 "Fractal swing pivots", "ATR ZigZag pivots", "Percentage ZigZag pivots"]; [E7 B1, C1, R3]; [R1-T1];
**[S1-chk]**; [MATH F-08, AI-14]; [LEDGER rows 20-22, C-16]; Glattfelder, Dupuis & Olsen (2011) [PR]; Glattfelder &
Golub (2022) [PRE]; Osler (2003) [PR]; Pine v6 `ta.pivothigh` reference [DOC].

---

## 3. Equal prints and the tie rule; EQH/EQL

### A. Concept
When two bars in a pivot window share the same high, a rule must say which (if either) is the pivot. "Leftmost
wins" marks the first print; "newest equal wins" marks the last. **Equal highs/lows** (EQH/EQL) are two swing
extremes within a tolerance: practitioners read them as stacked stops.

### B. Foundation
TradingView's `ta.pivothigh` tie behaviour is undocumented; two independent Pine runtimes (PineTS, PyneCore) implement
newest-equal-wins (study: smc_impl §1.15) [DOC gap; PH evidence]. The EQ-as-liquidity reading is ICT/SMC [PH].

### C. Mechanism
On a tick grid, equal prints are frequent when the bar range spans few ticks. Ties are therefore a property of the
instrument's tick size relative to volatility, not of order flow.

### D. Mathematics
- Leftmost-wins: H_i > max(left) and H_i ≥ max(right) (F-08). Newest-equal: H_i ≥ max(left) and H_i > max(right).
- EQH/EQL [ARCH R-80; MATH F-09]: against the previously registered swing of the same side,
  |x − x_prev| ≤ 0.10·A_t. K@ the confirmation of the new swing. L3.
- Tie count k_tie (prints within 0.5τ in the left window) feeds the EQ count; the zone anchors at the first print
  (study: SMC-8) [atlas 04].

### E. Data
OHLC on the instrument's tick grid; `syminfo.mintick`.

### F. Implementation
M03 hand-codes leftmost-wins with `ta.highest` (AI-14: a post-filter on `ta.pivothigh` cannot restore a pivot it
rejected). EQH/EQL marks go to M04 as pool sources [LEDGER row 30]. The departure from TradingView's apparent
behaviour is documented [C-23].

### G. Reliability — results
**[S1-chk] When the tie rule matters (new).** Same script, part (2): Brownian bars rounded to a tick grid, ATR =
s₁/0.625; share of leftmost-rule pivots that the newest-equal rule does not mark on the same bar (equal to the share
a fully strict rule would lose):

| ATR in ticks | p = 3 | p = 5 |
|---|---|---|
| 2 | 0.664 | 0.671 |
| 4 | 0.455 | 0.458 |
| 8 | 0.277 | 0.280 |
| 16 | 0.164 | 0.164 |
| 40 | 0.087 | 0.087 |
| 100 | 0.054 | 0.053 |

Reading (L2, model): below about 8 ticks of ATR, the tie rule is the largest single definitional choice in the
structure engine — it moves a quarter to two thirds of pivots by at least one bar. Above 40 ticks it moves fewer than
1 in 11. The share is the same for p = 3 and p = 5. (Verifier note, Phase 3b, check S1b: with 32 sub-steps the simulated
bars' own mean true range is 1.40·s₁, not the nominal 1.6·s₁ = s₁/0.625, so each "ATR in ticks" label is about 14%
above the simulated bars' measured ATR; e.g. the "16 ticks" row has a measured ATR of about 14 ticks. The ordering
and the thresholds' order of magnitude are unchanged.) Measured real shares are of the same order: 12.0% of Pine-rule
pivots on ES 5m and 40.6% on 6E 1m have an exact older tie in the left window, 0.6-5.5% on 1H (study: smc_impl §1.15,
via atlas 04); E7's 1h tie shares are 0.05-0.19% (E7 R3). The atlas statistic counts a different event (an older tie
in the window), so the comparison is order-of-magnitude only; the ATR-in-ticks of those feeds was not measured here.

Earlier results: EQH/EQL labels "not tested for direction; touch counts carry no OOS skill" [LEDGER row 30]. Equal
highs as a pool kind are reached at random-level rates (KB07 §7).

### H. Failure
Applying a fixed tie rule across instruments without reporting ATR in ticks; comparing pivot counts between
TradingView's native function and the engine on coarse contracts (they will differ by design); EQ tolerance in ticks
rather than ATR (floods on coarse feeds).

### I. Validation
STR-X12b: count mismatches between `ta.pivothigh` and the hand-coded rule on ES 5m and 6E 1m in TradingView. Not run.
The S1 table predicts the size of the mismatch from ATR in ticks.

### J. APEX integration
**M03** (F-08, hand-coded leftmost-wins), **M04** (EQH/EQL pools), **M25** (EQ marks). Under R-80 the EQ reference
is the previously registered same-side swing.

### K. Sources
[atlas 04 "Fractal swing pivots" (Pine native rule, tie count)]; [study: smc_impl §1.15, via atlas 04]; **[S1-chk]**;
[MATH F-08, F-09, AI-14]; [ARCH R-80]; [LEDGER rows 20, 30, C-23]; [E7 R3].

---

## 4. Developing versus confirmed pivots, knowable-at and repainting

### A. Concept
A developing (provisional) pivot satisfies the left side and the right side *so far*; a confirmed pivot satisfies the
full rule. The running extreme of a leg is a third object: always known, monotone, not a pivot.

### B. Foundation
Pine documentation: pivot-offset plots are misleading repainting; "plot without an offset by default"
(`concepts/repainting.md`); `barstate.isconfirmed` "will not work when used in a `request.security()` call"
(`concepts/bar_states.md`) [DOC, via atlas 04].

### C. Mechanism
None: this is information availability. Spec §5.1: "Never backdate a signal to an earlier bar when the required
confirmation only became available later."

### D. Mathematics
Developing at stage j < p: H_i > max(left) and H_i ≥ max(H_{i+1..i+j}); K@ i + j, provisional only. Confirmed at
stage p: K@ i + p. ZigZag provisional extreme: the current M, confirmed only by a δ retracement.

### E. Data
OHLC.

### F. Implementation
Provisional pivots never enter scores, signals, alerts, ledgers or the dealing range; drawings may start at the
pivot bar but carry the confirmation bar's time (E7 §E). Within a bar, the break, raid and fire tests run first, then
the bar's pivot registers [ARCH R-80].

### G. Reliability — results
P(confirmed | provisional at stage j): F3 stage 0/1/2 = 0.26-0.34 / 0.63-0.68 / 0.83-0.86; F5 stage 4 = 0.88-0.91;
so even one bar before confirmation 9-25% of provisional pivots vanish; ZigZag provisional extremes become the pivot
30-35% (k 1.5) and 17-22% (k 3) of the time [R1-T1]. L2.

### H. Failure
Unlabelled provisional pivots (the classic repaint); `offset = −p` plots; HTF pivots read without `[1]`.

### I. Validation
STR-X12 prefix-invariance test (E7's `test_e7.py` prefix test is the off-platform reference); the Phase 6 repaint
audit.

### J. APEX integration
**M03** (event stamps at i + p), **M25** (no offset by default), **M26** (prefix tests).

### K. Sources
[atlas 04 "Developing versus confirmed pivots"]; [R1-T1]; [ARCH R-80]; [E7 §E]; Pine v6 `concepts/repainting.md`,
`concepts/bar_states.md` [DOC].

---

## 5. Internal and external structure; HH/HL/LH/LL labels

### A. Concept
Structure has two knobs: **scale** (which swings count) and **convention** (which level flips the state).
**Internal** structure flips on a close through the latest swing; **external** (swing) structure flips only through
the protected extreme. HH/HL/LH/LL compare each swing with the previous one of the same type (Dow).

### B. Foundation
Dow theory [EDU]; long-horizon Dow timing (Hamilton's calls 1902-29) has support (Brown, Goetzmann & Kumar 1998,
*J. Finance* 53:1311-1333) [PR, study-verified abstract]. Scale labels have no canonical numeric definition (one
public SMC script uses sizes 5 and 50; ICT uses nesting) [PH, via study: smc_impl §1.2].

### C. Mechanism
The same move can be an internal CHoCH and an external BOS (study: ict_struct §1.4). In ranges internal structure
flips on every pullback.

### D. Mathematics
- Engine: I(3) = the internal machine on p = 3 pivots, S(5) = the swing machine on p = 5 pivots; **S(5) feeds `bos`,
  `choch` and `sStr`; I(3) feeds `brkI3`** [ARCH R-80].
- Labels: on each new confirmed swing (S2, p = 5), HH if S_k > S_{k−1} + ε, LH if S_k < S_{k−1} − ε, else EH; lows
  mirror; ε = 0.10·A [E7 §E S4; R-80]. K@ the confirmation bar; a label is never rewritten.

### E. Data
OHLC; HTF tuples.

### F. Implementation
M03 runs both machines; M25 draws labels (CONTEXT-ONLY, off by default). Never sum internal and external states: the
v2 `sV = 0.5·htfBias + 0.3·stfBias + 0.2·exeIB` did, and is removed [atlas 04 §1.1; LEDGER row 34].

### G. Reliability — results
- Flips per 1,000 bars, latest-swing vs protected (FIX): NQ1h 39.9 vs 22.4; ES1h 38.1 vs 23.8; BTC1h 33.7 vs 18.1;
  NQ5m 35.6 vs 19.8; mean run 25-30 vs 42-55 bars; nulls similar [R1-T2]. L2.
- With-trend legs (up-leg from a higher low) overshoot +0.06 to +0.14 δ more than counter-trend legs; P(OS ≥ 1δ)
  +2.6 pp vs the null contrast on 1H, n 13,823 (study: price_action B1(b)). Weak, post hoc, not replicated (STR-X11).
- Internal CHoCH 50.1% (n 2,467) vs random walk 50.4% (study: ict_struct B6).

### H. Failure
Mixing scales across timeframes; labels without an equality band (tick noise flips HH/LH); treating HH+HL as a
forecast.

### I. Validation
STR-X6 (state as direction, done in E7 Q6); STR-X11 (with-trend leg flag on fresh data; not run).

### J. APEX integration
**M03** (I(3), S(5)), **M18** (S(5) state as context), **M25** (labels). No label enters a score.

### K. Sources
[atlas 04 "Internal versus external structure", "Swing classification"]; [R1-T2]; [E7 §E S4, Q6]; [ARCH R-80];
[study: ict_struct §1.2, §1.4, B6; price_action B1]; Brown, Goetzmann & Kumar (1998) [PR].

---

## 6. Break rules and the BOS reference level

### A. Concept
A break rule decides *when* price has broken a reference R (wick, close, body, buffered close); a reference rule
decides *which* level is R (the latest swing, or the leg's extreme swing).

### B. Foundation
No published comparison of body vs wick confirmation exists (study: smc_impl §1.2). Close confirmation is the
consensus of open-source SMC implementations and DOL v2 [PH]. The daily analogue (trading-range break) was
significant against bootstrap nulls on the DJIA 1897-1986 (Brock, Lakonishok & LeBaron 1992) but not after
data-snooping correction (Sullivan, Timmermann & White 1999) [PR, classic, not re-fetched].

### C. Mechanism
A close beyond a level means the bar's last trade was there (L3 acceptance by one close); a wick beyond means price
traded there and came back (a probe or sweep, KB07 §6). Volume at the break is a consequence of triggered orders
(KB11 §11), not evidence of what follows.

### D. Mathematics
- **Close rule (engine):** C_t > R + β·A_t, β = 0 [MATH F-09; LEDGER row 23]. Body rule: min(O, C) > R. Wick rule:
  H_t > R — not structure [LEDGER row 24].
- **Reference (swing machine):** the best candidate swing since the last break — the leg-extreme convention of atlas
  04 (R^H = the highest confirmed swing high whose pivot bar is at or after the last bullish break bar). SUT-R
  implements it as `_best(candH)` [SUT-R; C-16].
- **Reference (internal machine):** the latest confirmed swing not yet broken (E7 §E S5-S6).
- A bar breaking both references under the same rule is skipped and flagged.
- Spec §5.2 items: *minimum ATR distance* = β (tested as "buffered 0.1 ATR"); *relative volume* = KB11 §11 (E10);
  *follow-through* = §7 G; *structural significance* = the scale (§5).

### E. Data
OHLC; volume only for the E10 test.

### F. Implementation
M03 on confirmed bars; `var` references. HTF breaks become knowable at the first chart bar of the next HTF period
(the `[1]` read).

### G. Reliability — results
- **Flip rates by rule** (per 1,000 bars, F3, close / wick / buffered / body): NQ1h 22.4 / 41.6 / 20.7 / 14.6; ES1h
  23.8 / 41.0 / 22.5 / 19.3; BTC1h 18.1 / 34.1 / 16.1 / 12.0; NQ5m 19.8 / 34.3 / 17.9 / 13.6. Nulls close. The wick
  rule multiplies flips by 1.7-1.9 — geometry [R1-T2, R10-C1].
- **Close vs wick (E7 Q2):** same follow-through (paired Δ ex20 within ±0.04 ATR, n.s.); the close rule has 21-23 pp
  fewer 5-bar false breaks and 36-59% fewer opposite breaks within 10 bars → close is the default [E7 B0 item 2].
- **Defect B (latest-pivot reference):** 41.8% (NQ1h, n 371), 41.1% (ES1h), 46.4% (BTC1h), 44.0% (NQ5m) of bullish
  "BOS" events close *below* the leg's prior high; the broken pivot sits a median 1.1-1.6 ATR below it. With the
  leg-extreme reference and the FIX rule, swing BOS events fall from 35-38 to 14.4-22.5 per 1,000 bars [R1-T3,
  R10-C4]. L2 (a bookkeeping defect, not a predictive claim).
- **Relative volume at breaks (spec §5.2):** high vs low RVOL +1.7 pp [−3.7, +7.3] (FAIL); breakout volume on 21 new
  instruments +3.4 pp [−1.5, +8.0] (FAIL after R10) [E10 via KB11 §11].
- **Minimum ATR distance:** the buffered rule changes flips by 6-11% vs close (R1-T2 table); no follow-through test
  separates them.

### H. Failure
Gap opens that jump R with no trade at it (flag "gap break"); roll bars; a latest-pivot reference that resets the leg
high inside a pullback (defect B); a single untested threshold (spec §5.2's warning).

### I. Validation
STR-X2 done (E7 Q2). STR-X7 (FIX vs ENG whipsaw) open: "does the FIX protected rule raise the 10-bar flip-back rate?"

### J. APEX integration
**M03** (F-09 close rule, leg-extreme S(5) reference, latest I(3) reference). Wick-only bars go to M04/M06 as sweeps.

### K. Sources
[atlas 04 "Break rules and the BOS reference level"]; [R1-T2, R1-T3, R10-C1, R10-C4]; [E7 Q2, §E S5-S7]; [KB11
§11; E10]; [MATH F-09]; [LEDGER rows 23-24, C-16]; [SUT-R]; Brock, Lakonishok & LeBaron (1992); Sullivan,
Timmermann & White (1999) [PR, classic].

---

## 7. BOS and CHoCH: events, conventions and follow-through

### A. Concept
**BOS:** a close through the reference *with* the current state (continuation). **CHoCH:** the first close through
the level that defends the state (a change of state). Bullish/bearish mirror; internal/external by machine; "confirmed"
= close rule; "failed BOS" = §12.

### B. Foundation
SMC/ICT vocabulary [PH] (KB08 §5). Two CHoCH conventions exist: latest-swing (most public SMC scripts) and protected
(DOL v2 swing bias, close to ICT's "ITL is protected") (study: ict_struct §1.4). Intraday technical rules on US equity
index data do not survive data-snooping tests: none of 7,846 rules from five families (filter, moving average,
support and resistance, channel breakout, on-balance volume) is profitable after two bootstrap corrections, on 5-minute
SPDR (S&P 500 ETF) prices, 2002-2003 (Marshall, Cahan & Cahan 2008) [PR, publisher-verified 2026-12-17; CR-6
corrected an earlier "US index futures": the paper tests the SPDR exchange-traded fund, not futures]. Open-source SMC
detectors
(44 of them, 2.2 M events) do not beat random entry (Tangirala 2026, SSRN 7483658) [PRE, study-verified abstract].

### C. Mechanism
A CHoCH says the buyers who drove the leg did not defend its launch low: a state change (L3), not a forecast. Spec
§5.3: "A CHoCH event must not be automatically treated as a profitable reversal."

### D. Mathematics
Bullish BOS from b ∈ {0, +1} (atlas 04 "BOS", with the R10 corrections):
1. Trigger C_t > R^H_t, K@t.
2. Protected low P_L ← min{L_s : s ∈ [bar(R^H), t]} (FIX).
3. Weak high W_H ← max{H_s : s ∈ [bar(R^H), t]}; b ← +1; R^H ← na until the next swing high confirms.
4. Each later bar: W_H ← max(W_H, H_t).

Bearish CHoCH from b = +1: C_t < P_L, K@t; then P_H ← W_H, W_L ← L_t, b ← −1. A CHoCH needs no swing low after the
BOS: P_L exists from the break bar. SUT-R confirms both the FIX P_L (`runLo` since the reference pivot) and P_H ← W_H
on the flip [SUT-R].

### E. Data
OHLC; HTF via `[1]`.

### F. Implementation
M03 emits BOS/CHoCH labels (CONTEXT-ONLY, weight 0) [LEDGER row 23]; S(5) events feed `bos`, `choch`, `sStr`
[ARCH R-80]. Alerts once per bar close (M24).

### G. Reliability — results
- **E7 Q2:** 0/10 follow-through tests pass OOS. IS +0.14 to +0.40 ATR at 20 bars; OOS −0.07 to +0.08, every CI
  includes 0; CME negative, BTC positive per market [E7 B0 item 2].
- **E7 A11.3 (swing CHoCH, the study's 53.7% hint):** 52.0% continuation vs 50.0% drift, +2.0 pp [−1.6, +5.3], n 834
  OOS — not confirmed. Swing BOS −2.6 pp [−5.3, +0.2] [E7 B0 item 7]. E7 ported the live engine machine (partial
  defect-A fix, latest-pivot reference); the corrected machine has no CHoCH follow-through test yet.
- **E7 R10 leave-one-market-out:** without BTC, Q2 F3 *wick* breaks are followed by reversal −0.30 ATR [−0.50,
  −0.11] on CME; one of 234 post-hoc comparisons, period-dependent, a Phase 6 lead only [E7 R3 item 5].
- **Rates:** CHoCH per 1,000 bars ENG / FIX / latest: 14.5 / 22.3 / 39.9 (NQ1h) … 14.6 / 19.8 / 35.6 (NQ5m)
  [R1-T2].
- **As a setup (E16 RV_CHOCH, bullish CHoCH after a bearish state, stop below the last swing low, nearest-pool target,
  5m dev):** n 5,706, hit 0.446, net −0.046 R [−0.069, −0.023], edge vs matched random −0.000 [−0.022, +0.022]
  [E16 T.1]. The single positive test cell out of 258 (RTY 1h +0.248 R, n 39) is what multiplicity predicts
  [E16 R10]. L3 events with L2 outcomes; no edge.

### H. Failure
Reading CHoCH as a reversal entry; the latest-swing convention in ranges (twice the flips); a deep v2 protected level
(defect A) that delays or misses the CHoCH.

### I. Validation
STR-X11 (swing-CHoCH hint on post-2026-04 data or new symbols, one-sided, Holm over 3); STR-X7.

### J. APEX integration
**M03** (events), **M18** (state context), **M19** (reversal / continuation tags as reason codes), **M24** (alerts).
Not used in M17/M20/M23 as a direction.

### K. Sources
[atlas 04 "BOS", "CHoCH"]; [E7 Q2, A11.3, R3]; [E16 T.1, R10]; [R1-T2]; [SUT-R]; [LEDGER rows 23, 25]; KB08 §5;
Marshall, Cahan & Cahan (2008) [PR, publisher-verified 2026-12-17]; Tangirala (2026) [PRE, source-opened 2026-12-17].

---

## 8. Protected and weak extremes; the dealing range; invalidation

### A. Concept
In a bullish state the **protected low** P_L is the low of the pullback that launched the last break (the structural
invalidation); the **weak high** W_H is the leg's running high (the textbook objective). The **dealing range** is
[P_L, W_H] (bull) or [W_L, P_H] (bear).

### B. Foundation
ICT/SMC definition [PH]; the race between the two extremes is first-passage geometry (gambler's ruin) [EDU].

### C. Mechanism
Practitioners: pullback buyers stop out below P_L; breakout and covering orders sit above W_H (L5). Measurable: the
race between W_H and P_L, whose driftless probability of W_H first is pos = (C − P_L)/(W_H − P_L).

### D. Mathematics
- **FIX rule (engine):** P_L ← min{L_s : s ∈ [bar(R^H), t_break]}, K@ t_break [atlas 04; C-16; SUT-R].
- **v2 (ENG) rule (defect A):** P_L ← min over [t_prevbreak, t_break], which includes the previous break bar's low.
- Weak-first readout W1st = pos (bull) or 1 − pos (bear); valid only when P_L < C < W_H and W_H − P_L ≥ 0.5·A^f;
  clamp and flag "at invalidation" otherwise. Within a horizon H the race has three outcomes (MATH F-34): pos is
  exact only for unbounded H (KB08 §6, I1).

### E. Data
OHLC.

### F. Implementation
M03 holds protH/protL and the leg extremes; M22 uses the protected extreme as a structural stop option; M04 registers
W as a labelled DOL candidate before pivot confirmation [LEDGER row 31].

### G. Reliability — results
- **v2 rule, 8 markets 1H:** weak-first 0.653 observed vs 0.658 geometry, n 12,148; random walks 0.673 / 0.675; per
  market −3.4 pp (CL) to +3.0 pp (BTC) (study: ict_struct B2) [LEDGER row 31]. L2, calibrated geometry.
- **Defect A size:** P_L differs on 42.5 / 44.1 / 50.9 / 44.0% of bullish bars (NQ1h / ES1h / BTC1h / NQ5m), ENG
  deeper by a median 1.4-2.3 ATR; ENG catches up a median 4-8 bars later, or never in 33-50% of those episodes
  [R1-T2].
- **Corrected machine (FIX + leg-extreme):** NQ1h 0.608 vs 0.642 (−3.4 pp, n 2,868); ES1h 0.588 vs 0.631 (−4.3,
  n 1,000); BTC1h 0.600 vs 0.604 (−0.4, n 12,292) [R10-C5]. On 30 driftless random walks the corrected rule gives mean
  −0.0 pp, sd 1.9, range [−3.7, +2.8]: not biased by construction; NQ sits at the edge, ES and BTC inside [R10-C6].
- Changing W_H at the break from H_t to max H over [bar(R^H), t] changes W1st by at most 0.3 pp [R10-C6].

### H. Failure
Gap and roll extremes; very deep protected levels (old rule) making stops uninformative; showing pos as a probability
for a wide range and short horizon (up to ±18.8 pp off, KB08 I1); calling W1st a per-chart probability before
calibration.

### I. Validation
STR-X8 (W1st calibration after the fixes; Brier not worse than ENG); STR-X7 (whipsaw). M21 grades W1st per chart
before the word "probability" is used.

### J. APEX integration
**M03** (FIX P_L, W, dealing range), **M22** (structural stop I), **M04** (W as a labelled DOL candidate), **M25**
(optional "W1st (geometric)" display). Weight 0 in any direction.

### K. Sources
[atlas 04 "Protected and weak extremes", "Dealing range"]; [R1-T2]; [R10-C5, R10-C6]; [study: ict_struct B2,
ICTS-4/5/7]; [SUT-R]; [LEDGER row 31, C-16]; KB08 §6 [I1-chk]; [MATH F-34].

---

## 9. Premium, discount and equilibrium as a structural location

### A. Concept
Position inside the dealing range: premium above 50%, discount below, equilibrium near 50%.

### B. Foundation
ICT "buy in discount" [PH]. KB08 §6 holds the full treatment (OTE, IPDA, the race mathematics, checks I1/I2).

### C. Mechanism
In bullish structure, "discount" means the protected low is nearer than the weak high: geometry, not value.

### D. Mathematics
pos as in §8; zones: discount < 0.475 ≤ equilibrium ≤ 0.525 < premium (one public SMC script's equilibrium band, via
study: smc_impl §1.3). That script draws "premium"/"discount" only as the outer 5% bands; the wide halves are the ICT
reading [atlas 04 R10 note]. E7 S13 uses 0.5 as the split.

### E. Data
OHLC.

### F. Implementation
M03 computes pos; M25 displays it (CONTEXT-ONLY) [LEDGER row 32].

### G. Reliability — results
E7 Q5: the slope of the 20-bar return on (pos − 0.5) fails 0/5 OOS; IS slopes positive (+0.26 to +0.93 ATR per unit),
OOS −0.35 to +0.35; CME OOS reverts (−0.85 to −1.4 per dataset), BTC ≈ 0, BTC's yearly slope fell from +0.7
(2016-17) to ≈ 0 [E7 B0 item 5, C3]. Price is inside the ICT range on 99% of bars vs 69% for the last-pivot range
[E7 §E S13]. The IPDA 20-day "premium momentum" (+15.2 pp) is +8.4 pp (z 2.1) under the horizon-correct null
[KB08 I2]. L2; no direction.

### H. Failure
Using P/D as a direction vote; comparing zone frequencies across tools with different zone widths.

### I. Validation
Done (STR-X5 = E7 Q5). No open test.

### J. APEX integration
**M03**, **M25** (display), weight 0. Not used in M17/M18/M23 because its sign changes with the period.

### K. Sources
[atlas 04 "Premium, discount and equilibrium"]; [E7 Q5, C3, §E S13]; KB08 §6 [I1-chk, I2-chk]; [LEDGER row 32];
[study: smc_impl §1.3; bias_dol §1.9].

---

## 10. Market structure shift (MSS) and why CHoCH/MSS definitions differ

### A. Concept
ICT MSS (bearish): a run above an old high (a wick suffices), then a close below the short-term low that formed before
the run, ideally with displacement.

### B. Foundation
ICT [PH], via study: ict_struct §1.5. Definitions differ across methodologies because the *reference* differs: SMC
CHoCH uses the latest or protected swing of the current state; ICT MSS requires a liquidity raid first and uses the
pre-raid short-term swing; Wyckoff's "change of character" refers to a change in the character of price/volume
behaviour, not to a level [KB09 §4]. These are three different events that share a name space.

### C. Mechanism
Claimed: stops above the old high are taken, then sellers take control (L5). OHLC cannot see the stops.

### D. Mathematics
Engine reading [ARCH R-80; MATH F-09; E7 §E S10]: at a raid bar s (a wick through an unswept swing), the level is the
latest registered internal (p = 3) swing of the other side; fire at the first t ∈ [s, s + 8] with a strict close
through it; a full raid pool drops its oldest entry. Atlas 04 used p = 1 for the short-term low; the engine uses
p = 3 (§18).

### E. Data
OHLC; the pool set (M04).

### F. Implementation
M03 reason code, OPTIONAL-OFF [LEDGER row 26].

### G. Reliability — results
All MSS 49.4% (n 4,032; random walk 50.3%); with the HTF bias 50.0%, against 48.7%, with displacement 50.2%, leaving an
FVG 47.7% (study: ict_struct B1). 2022-model target race 55.7% vs 56.8% geometry (−1.2 ± 0.8 pp, n 3,784) (B1b). Open
backtests of the 2022 model: PF 0.87 (ES, 337 trades), 0.74 (NQ, 322) [study-verified READMEs, via atlas 04]. L3
event; no edge.

### H. Failure
Treating MSS as a reversal signal; counting an MSS and a CHoCH on the same bar as two confirmations.

### I. Validation
STR-X9: a per-chart follow-through ledger reported with n (report only).

### J. APEX integration
**M03** reason code (OPTIONAL-OFF), **M25** label; deduplicated with CHoCH and sweep-reject events. Not used in any
score.

### K. Sources
[atlas 04 "Market structure shift"]; [study: ict_struct §1.5, B1, B1b]; [ARCH R-80]; [E7 §E S10]; [LEDGER row 26];
KB08 §5; KB09 §4.

---

## 11. Displacement and break magnitude

### A. Concept
An unusually large, decisive move: one large-bodied bar closing near its extreme, a fast multi-bar leg, or such a move
that also breaks structure.

### B. Foundation
ICT/SMC [PH]. Large intraday moves partly **revert** in equities (Zawadowski, Andor & Kertész 2006); at the
half-hour scale, short-lag reversal (commonly attributed to bid-ask bounce) sits beside continuation at daily lags of
the same half hour (Heston, Korajczyk & Sadka 2010) [PR, study-verified abstracts]. 14 OHLCV intraday momentum families on MNQ: none passes
out-of-sample gates (Mesfin 2026, arXiv 2605.04004) [PRE, study-verified abstract].

### C. Mechanism
Aggressive orders consuming resting liquidity (L5 on OHLC: body size is a proxy, not aggressor flow).

### D. Mathematics
Engine [MATH F-10]: up if C > O and [(body ≥ 1.2·A_{t−1} and body/range ≥ 0.6) or (two-candle leg: both body ratios
≥ 0.5, summed body ≥ 1.8·A_{t−1}, both up)]; K@t; L3; weight 0. Graded magnitude g = body/A_{t−1} is the useful
attribute. Break magnitude (C − R)/A_t is stored with each break event.

### E. Data
OHLC.

### F. Implementation
M03/M07 attribute (FVG/OB quality, reason codes) [LEDGER row 28].

### G. Reliability — results
- Engine rule DENG +0.13 ATR at 20 bars [−0.01, +0.28] (fail). DB2.0 (body ≥ 2·A[1], ratio ≥ 0.6) +0.47 [+0.19,
  +0.78], n 1,043 OOS (pass), with dose-response +0.09 / +0.21 / +0.47 for k = 1.0 / 1.5 / 2.0 [E7 B0 item 3].
- It is BTC's (+0.62 every year; without BTC +0.15 [−0.23, +0.55]). **E7 R3 item 2:** matching every event to the 50
  non-event bars with the nearest signed 1-bar return gives +0.17 [−0.11, +0.47] (BTC +0.11 [−0.24, +0.51]): the
  body/range "quality" adds nothing beyond the 1-bar move.
- Displacement in its direction, ±1 ATR race: 0.500 (5m), 0.484 (15m), 0.548 ± 0.015 (1H; null 0.509), 0.516 (BTC;
  null 0.516) (study: quant_regime §2.8).
- E16 EX_STRUCT (a break with displacement): see §17 G.

### H. Failure
News spikes, gaps and rolls; a large bar in a thin hour vs a busy hour (the clock); counting displacement, the FVG
creation bar and the momentum factor as three votes.

### I. Validation
A crypto continuation term keyed on the signed 1-bar return in ATR stays a Phase 6 candidate, to be re-tested on new
BTC data and other crypto [LEDGER row 28].

### J. APEX integration
**M03/M07** attribute; **M19** reason code; no direction weight in M18/M23.

### K. Sources
[atlas 04 "Structural displacement"]; [E7 Q3, C2, R3]; [MATH F-10]; [LEDGER row 28]; [study: quant_regime §2.8;
ict_struct B6]; Zawadowski et al. (2006); Heston et al. (2010); Mesfin (2026).

---

## 12. Failed breaks, accepted breaks and price acceptance

### A. Concept
A **failed breakout** is a close-confirmed break that closes back inside within N bars; **acceptance** is a break
that holds. Both differ from a wick probe, which is a sweep (KB07).

### B. Foundation
Brooks: "a failed breakout tends to test the other side of the range" [PH, quoted via study: price_action, not
re-opened]. AMT acceptance (KB05 §4) and Wyckoff springs/upthrusts (KB09 §5) are the same object in other
vocabularies.

### C. Mechanism
"Trapped breakout traders" is L5. Measured: whether the failure changes the race to the opposite side beyond G.

### D. Mathematics
- **Engine failed break [ARCH R-80; MATH F-09]:** on I(3) breaks, a strict re-close back through the broken level
  within 5 engine bars (`bar_index` windows) sets FB_UP/FB_DN; a close exactly at the level is not a failure; S(5)
  breaks set none.
- **Atlas 04 lifecycle reading:** FAILED at the first t ∈ (t₀, t₀ + 5] with C_t < R; ACCEPTED if 3 consecutive closes
  hold beyond R; the first label to become knowable is final for that record.

### E. Data
OHLC.

### F. Implementation
M03 reason codes FB_UP/FB_DN (CONTEXT-ONLY) [LEDGER row 27]; the level's lifecycle state lives in M06 (KB07 §5).

### G. Reliability — results
- Failure is the modal outcome: 49-58% of close-rule breaks [E7 §E S8].
- "Fails more often than it extends" (+4.5 to +7.6 pp raw, +4.8 to +7.7 vs the null mean) is **BTC-only OOS**: BTC
  +8.2 to +12.0 pp above its band; CME pool −1.7 to −4.0 pp, inside [E7 R3 item 3].
- After a failure (2-8 ATR, 20-bar range), the opposite edge is reached before the failed extreme at about the
  geometry rate: 1H +1.8 ± 0.8 pp (n 3,198; from narrow 2-4 ATR ranges), 5m −1.7 ± 0.8 (equal to its null), daily
  +0.7 ± 1.9 (study: price_action B3).
- Raids that close back inside lean to *continuation*: 52.6% (n 1,402); +1.5 ± 0.7 pp (n 5,899) (study: ict_struct
  §0.3, ict_liq B7).
- E16 RV_FAILBO (close back above a broken 20-bar low within 3 bars; 5m dev): n 8,352, hit 0.194, net −0.120 R
  [−0.154, −0.086], edge −0.001 [−0.036, +0.031] [E16 T.1].
- Pre-declared EURUSD H1 failed-breakout fade: −0.085 R, PF 0.87 (835 trades) after costs (study: bias_dol §1.10).

### H. Failure
Using failure as a reversal signal; gap-driven closes inside; double-counting a failed break of a swing and the
sweep-reclaim of the same pool (one lifecycle record per level).

### I. Validation
STR-X10: failed break → opposite edge before the failed extreme vs G, per asset class. Not run.

### J. APEX integration
**M03** (FB reason codes), **M06** (lifecycle), **M19** (range/reversal tags); a BTC asset note only. No direction.

### K. Sources
[atlas 04 "Failed breakouts and failed breakdowns"]; [E7 §E S8, R3]; [ARCH R-80; MATH F-09]; [LEDGER row 27]; [E16
T.1]; [study: price_action B3, T4; ict_struct §0.3; ict_liq B7; bias_dol §1.10]; KB05 §4; KB07 §5; KB09 §5.

---

## 13. Range boundaries, compression and expansion

### A. Concept
A **range box** is a bounded region where alternating swings fail to progress, frozen once qualified. **Compression**
is shrinking ranges; **expansion** is a break out of it with larger ranges.

### B. Foundation
Lo, Mamaysky & Wang (2000), "Foundations of Technical Analysis…", *J. Finance* 55(4): algorithmic patterns
(including rectangles) on US stocks 1962-1996; conditional return distributions differ in shape [PR, verified abstract
via atlas 04]. Volatility clustering (HAR, Corsi 2009, via atlas 09) [PR]. Bulkowski rectangle and NR7 statistics
without a random baseline [PH, unverified].

### C. Mechanism
Two-sided trade around value (AMT balance, KB05 §2). Intraday "compression" is mostly the clock: NR7 bars cluster in
quiet hours (atlas 09).

### D. Mathematics
Engine box [ARCH R-80; E7 §E S15]: start on an NR7 bar (H − L ≤ min of the previous 6); box = [min L, max H] of the
last 10 bars (formT = `time`[t0 − 9]); extends with non-breaking bars while within 7 bars of the latest NR7, then
freezes; break = close beyond; life 100 bars; emitted on the first non-breaking engine bar after the start without
NR7, suppressed on an expiry bar. Swing contraction (three decreasing legs) fires by chance at 1/6 of legs if leg sizes
are i.i.d.

### E. Data
OHLC.

### F. Implementation
M03 box; edges are DOL levels via M04 (merged with swing pools by M05); M09/M16 own the volatility state (E4
Hys-B, not BB width) [LEDGER row 33].

### G. Reliability — results
- NR7 boxes: 0.92 per day (1h), median 11 bars to break. 63.1% of breaks go with the prior 20-bar trend vs a
  sign-flip null of 66-70% (mean 67.8%): 4.7 pp *less* than geometry [E7 B0 item 4].
- Post-break expansion +0.63 ATR raw (BW boxes) is the ATR14-unit artefact: decile-matched +0.20 vs the null's +0.16
  [E7 B4]. After NR7, the next range exceeds its 20-bar median only 26-45% of the time (base 48-50%) (study: bias_dol
  §2.11).
- NR7 break continuation (±1 ATR race): 0.482-0.515 across 5m-D, each at its null (study: quant_regime §2.8).
- "Breaks fail more than extend" (+5.6 pp) is BTC-only (BTC +10.9, CME −4.0, inside) [E7 R3 item 3].
- Ranges (low ER, high CHOP) do not raise distance-matched P(both sides raided); compression does (15m/1H) (study:
  quant_regime §0.7).

### H. Failure
Rolling Donchian boxes (swallow springs); BB-width seeds (break within a median 4 bars); "range expansion likely"
labels (not supported once units match).

### I. Validation
STR-X4 done (E7 Q4). Open: whether box edges differ from swing pools at the DOL horizon (expected: no).

### J. APEX integration
**M03** (box, CONTEXT-ONLY), **M04/M05** (edges as levels), **M09/M16** (volatility state). No breakout-direction,
expansion or failed-break bonus [LEDGER row 33].

### K. Sources
[atlas 04 "Consolidation and range formation", "Compression and expansion"]; [E7 B4, §E S15, R3]; [ARCH R-80];
[LEDGER row 33]; [study: quant_regime §0.7, §2.8; bias_dol §2.11; wyckoff_sd §0.1-0.2]; Lo, Mamaysky & Wang (2000)
[PR]; KB09 §3.

---

## 14. The structure state, trend transitions and structure as direction

### A. Concept
A finite-state description: UNDEFINED, TREND_UP/DOWN, TRANSITION(d), RANGE, driven by BOS, CHoCH and box events. "Trend
continuation" = a BOS with the state; "transition" = a state flip.

### B. Foundation
Time-series momentum is strong at 1-12 months (Moskowitz, Ooi & Pedersen 2012, *JFE* 104(2)) [PR, classic]; short-term
trend Sharpe fell from about 0.8 to 0.1-0.4 after about 2009 on daily 5-50-day signals, near zero on small-tick
contracts (Kurth, Eisler, Rej & Bouchaud 2026, arXiv 2607.01550, Table 1: Sharpe 0.84 → 0.12 at τ = 5 and 0.70 → 0.40
at τ = 50 between 1995-2009 and 2009-2025) [PRE, source-opened 2026-12-17: full text read]. Intraday direction is
close to
a random walk (study: quant_regime §0.11).

### C. Mechanism
Descriptive only: it organises events so that the UI and REG speak one language.

### D. Mathematics
s_str ∈ {−1, 0, +1} from S(5) [ARCH §3.1 row 3; R-80]; FSM transitions as atlas 04 "Structural transitions" with a
3-bar dwell for non-structural reclassifications. ER20 (M08) is a separate trend descriptor (weight 0).

### E. Data
OHLC; HTF tuples.

### F. Implementation
M03 state → M18 ("structure state, not a forecast"; never mapped to P(up)) → M25 [LEDGER row 25]. M16 displays the
efficiency × volatility regime alongside without double counting.

### G. Reliability — results
- **E7 Q6:** as every-bar direction calls (pooled 1h OOS, n 45,480 bars), F3, F5, ZA3 and HTF states show no mean
  edge (excess y20 −0.03 to −0.09 ATR); their 20-bar hit rates are 2.1-3.7 pp **below** drift, outside the null; F3
  negative in 6/6 markets IS and OOS [E7 B0 item 6].
- **E7 R3 item 4 (strengthened):** on the CME pool alone F3 −3.9 pp [−6.9, −0.7], F5 −3.1, HTF −5.2, engine swing
  bias −3.7; same sign IS (F3 −2.5 [−4.5, −0.5]) and on repaired data. **E7 C5:** not linear autocorrelation (BTC OOS
  ac1 −0.001, VR(20) 0.99, yet BTC carries the effect): a sign/skew effect with mean excess ≈ 0.
- **E2 C1 STRUCT_MOM** (structure bias + momentum as a BUY/SELL family): 0 PASS on 8 datasets × 2 modes [LEDGER row
  34]. The v2 draw vector D (structure 0.5) called the first side right 47.4-52.7% on 8 markets; selecting targets by
  D loses 3.8-8.3 pp of first-touch accuracy [LEDGER row 34].
- Always-In direction +0.2 ± 0.5 pp (n 10,169) (study: price_action T4). Trend labels are noisy: ER20 ≥ 0.40 on 15.7%
  of random-walk bars (study: quant_regime, via atlas 04).

Reading (L2 measurement, L4 interpretation): the structure state is not a coin flip *centred on zero skill* — it is a
mild contrarian **sign** call (the 20-bar return lands against the state slightly more often than drift implies)
with no stable mean edge. That is consistent with a positively skewed with-state return (fewer, larger with-state
moves). It is a lead for a fresh pre-registration, not a signal.

### H. Failure
Mapping the state to P(up); showing a trend label as a forecast; using the FSM to drive signals.

### I. Validation
STR-X6 done; a daily/weekly arm (H = 5-20 days) is open (atlas 04 §8). The CME contrarian HTF lead needs a fresh
Phase 6 pre-registration (E7 R3 item 5).

### J. APEX integration
**M03** (state), **M18** (context), **M21** (strata for calibration: grading *by* state is legitimate, using it as a
vote is not), **M25**. EXCLUDE as a vote [LEDGER row 34].

### K. Sources
[atlas 04 "Trend continuation", "Structural transitions"]; [E7 Q6, R3, C5]; [LEDGER rows 25, 34]; [study:
price_action T4; quant_regime §0.11]; Moskowitz, Ooi & Pedersen (2012) [PR, classic]; Kurth et al. (2026) [PRE].

---

## 15. Trend exhaustion and reversal confirmation

### A. Concept
Claims that a trend is near its end: shrinking swings, divergence, climax bars, failed BOS; "reversal confirmation" =
a CHoCH, MSS or failed break after such signs.

### B. Foundation
Filimonov & Sornette (2011), "Spurious trend switching phenomena in financial markets", arXiv 1112.3868: the volume and
volatility "signatures" at trend switching points (Preis, Schneider & Stanley 2011, *PNAS* 108(19):7674-7678) reproduce
in a Gaussian random walk once extremes are selected after the fact [PRE, study-verified full text]. Schmidhuber (2021,
arXiv 2006.07847): strong trends revert at a critical significance, with small coefficients and no effect at the
engine's horizon [PRE].

### C. Mechanism
Leg lengths follow a memoryless overshoot law (KB10 §3), which is incompatible with a general rising reversal hazard.

### D. Mathematics
Extension e = (W_H − R_last)/δ_b with δ_b = 2·A frozen at the BOS; swing contraction s_k = |impulse_k|/|impulse_{k−1}|;
climax bar = new 20-bar extreme, range ≥ 2·A_{t−1}, close in the opposite half. All research-only.

### E. Data
OHLC.

### F. Implementation
None in the engine beyond the labels it already has (S8 failed break, swing CHoCH). "Extended" display comes only from
the momentum stretch (atlas 10).

### G. Reliability — results
- Final extension of BOS legs on real 1h data: median 0.94 / 0.77 / 0.96 δ (NQ / ES / BTC), P(e ≥ 1) 0.47 / 0.40 / 0.48,
  n 382 / 141 / 1,136; sign-flip nulls similar — the closed form 1 − exp(−e) is the wrong reference for this e [R10-C3].
- Climax (5m selling climax → 50% retrace before the low is retaken): +6.6 ± 2.5 pp (overnight +9.2 ± 3.1, n 231); none
  on 1H; continuation on BTC 1H (study: wyckoff_sd §0.5). E16 RV_EXHAUST (5m dev): n 514, net −0.096 R [E16 T.1].
- Divergence: no edge (atlas 10).

### H. Failure
Hindsight selection of extremes; treating any of these as a reversal trigger.

### I. Validation
STR-X11 ledger features (zero prior); climax replication per asset and timeframe on fresh data.

### J. APEX integration
Not used as a weight, because every measured exhaustion feature is at its null except a 5m thin-hours climax effect
that E16's tradable version (RV_EXHAUST) did not convert into net R. **M19** may tag "exhaustion" as a reason code.

### K. Sources
[atlas 04 "Trend exhaustion"]; [R10-C3]; [study: wyckoff_sd §0.5; price_action T1, L19]; [E16 T.1]; Filimonov &
Sornette (2011) [PRE]; Preis, Schneider & Stanley (2011) [PR]; Schmidhuber (2021) [PRE]; KB10 §3.

---

## 16. Higher-timeframe structure and alignment

### A. Concept
The structure state of a higher timeframe, read without lookahead, and the agreement of states across a timeframe
ladder (D/4H/1H).

### B. Foundation
Top-down analysis [EDU/PH]. Pine: `request.security(..., expr[1], lookahead_on)` is the non-repainting idiom; an
unshifted `lookahead_on` read leaks the future [DOC, via atlas 14 F2].

### C. Mechanism
If structure has no direction at one scale, agreement of several correlated scales has none either unless the scales
carry independent information.

### D. Mathematics
HTF state on completed HTF bars (`[1]`); MTF consensus A_c = Σ q_k·s_k / Σ q_k (raw; na when Σ q_k = 0) [ARCH R-80;
MATH F-27]. HTF pivots p = 3 (F-08).

### E. Data
HTF tuples via M13; weekend staleness (an HTF break becomes knowable at the next HTF period's first chart bar).

### F. Implementation
M13 → M18 (A_c readout; BALANCED abstention input per E11 VC) → M25 [LEDGER row 35; λ = 0, row 133].

### G. Reliability — results
- HTF swing bias as a 30-bar call: 48.3-52.4% on 8 markets (random walks 47.8-51.8%) (study: ict_struct §1.15).
- **E3:** aligned-vs-counter coefficient −0.009 (1h, p 0.90), +0.064 (5m, p 0.34). **E11:** D/4H agreement on the 1H
  call −1.0 pp [−3.5, +1.6]; 1H/15m on 5m −1.3 pp [−2.6, −0.0] (wrong sign) [LEDGER row 35].
- **R7-T2b:** all three rows agree −4.3 pp [−8.2, −0.6] on CME (n 1,743) but +1.3 pp [−0.7, +3.6] on BTC 1H: the sign
  flips, so it is "not a reason to fade agreement, and … a reason not to reward it" [atlas 14 F8].
- **E7 R10 lead:** the CME HTF state as a 20-bar call −0.311 ATR [−0.550, −0.065] OOS, same sign IS; one of 234 post-hoc
  comparisons [E7 B0 item 2, R3 item 5].
- **Leak size:** an unshifted HTF read inflates a slow structure state's race by only +1.1 to +2.2 pp (CME and BTC,
  week-block CIs excluding 0) — small enough to go unnoticed [R7-T2b].

### H. Failure
Unshifted HTF reads; summing correlated timeframes as independent votes; rewarding agreement.

### I. Validation
A fresh pre-registration of the CME contrarian HTF-state reading (Phase 6). Prefix test of the HTF read (STR-X12).

### J. APEX integration
**M13**, **M18** (A_c readout, CONTEXT-ONLY), **M25**. Not used in M17/M20/M23 because agreement has no stable sign
across asset classes.

### K. Sources
[atlas 14 F2, F6, F8]; [R7-T2, R7-T2b]; [E3 H3]; [E11]; [E7 R3]; [LEDGER rows 35, 133]; [ARCH R-80; MATH F-27].

---

## 17. Structural quality (spec §5.4) and setups built on structure

### A. Concept
Spec §5.4 asks for a structural quality measure built from swing separation, break magnitude, ATR displacement,
follow-through, retest behaviour, time between events, HTF alignment, nearby opposing liquidity and the number of failed
breaks, each studied independently first. Setups (BOS continuation, CHoCH reversal, retest, failed breakout) are the
trading use of the same components.

### B. Foundation
Spec §5.4 [governing]; E16's pre-registered setup tests [E16 §A]; the multiple-testing frame (DSR, PBO; Bailey & López
de Prado 2014, via E2 §A8) [PR].

### C. Mechanism
A composite of components that are each null counts the same null several times and adds degrees of freedom.

### D. Mathematics
Component status:

| Component (spec §5.4) | Measured as | Result | Where |
|---|---|---|---|
| Swing separation | swing size, pivot lag | geometry (S1, R1-T1) | §2 |
| Break magnitude | (C − R)/A | no follow-through by rule or buffer | §6, §7 |
| Relative ATR displacement | body/A[1] | BTC 1-bar-return momentum only | §11 |
| Follow-through | y20 after the event | 0/10 OOS | §7 |
| Retest behaviour | E16 TC_RETEST | worse than random on 1h (BTC-driven) | below |
| Time between structural events | bars since BOS | not tested as a predictor; transition definitions matter (E16 cooldown) | below |
| HTF alignment | E3, E11, R7-T2b | null or wrong-signed | §16 |
| Nearby opposing liquidity | distance to the opposite pool | reach is distance-matched geometry | KB07 §7 |
| Number of failed breaks | failure rate | modal outcome; BTC-only excess | §12 |

### E. Data
As each component.

### F. Implementation
EXCLUDE as a score; parts survive as attributes and reason codes [LEDGER row 29: "STRUCTURE group contributes on 0-1
of 12 datasets"].

### G. Reliability — results (E16, 5m development, FAST, structural target, H = 24, base costs) [E16 T.1]
| Setup | Rule (bullish) | n | hit | net R [95% CI] | edge vs matched random |
|---|---|---|---|---|---|
| TC_RETEST | retest of a level broken in the last 12 bars, state still +1 | 6,745 | 0.271 | −0.163 [−0.213, −0.111] | +0.001 [−0.047, +0.052] |
| RV_CHOCH | bullish CHoCH after a bearish state | 5,706 | 0.446 | −0.046 [−0.069, −0.023] | −0.000 [−0.022, +0.022] |
| EX_STRUCT | BOS or CHoCH with displacement | 3,841 | 0.424 | −0.062 [−0.104, −0.021] | −0.001 [−0.040, +0.045] |
| RV_FAILBO | failed 20-bar breakdown | 8,352 | 0.194 | −0.120 [−0.154, −0.086] | −0.001 [−0.036, +0.031] |

- **TC_RETEST 1h is inverse context:** gross edge vs matched random −0.132 R [−0.192, −0.070] (dev), −0.116 [−0.220,
  −0.010] (test). R10: BTC 1h carries it (65-67% of trades); without BTC −0.081 [−0.181, +0.018]; with a 2R target
  −0.033 [−0.083, +0.020]. "What the data supports is 'BTC 1h retests with a nearest-pool target', not '1h retests' in
  general" [E16 R10].
- **EX_STRUCT 15m knife-edge:** a 2-4 pp higher target-hit rate than matched random entries in both splits under three
  of four implementations, with **no R edge** (net +0.012 / +0.009 R, CIs include 0) [E16 R10 pass 3].
- **Design lesson:** a 6-bar same-direction cooldown removes 13-48% of raw triggers of state-type setups (TC_PULLBACK
  48%, RV_FAILBO 13%) but 0.1% of RV_CHOCH and 2.4% of EX_STRUCT, which are already transitions: "define a signal as a
  state TRANSITION, not as a state" [E16 B.8].

### H. Failure
Building the composite anyway; presenting a retest as continuation; reading the EX_STRUCT hit-rate gain as an edge
(a higher hit rate with equal R expectancy is a geometry trade-off).

### I. Validation
EX_STRUCT 15m as a fresh pre-registered hit-rate context test on new data; TC_RETEST on BTC with a 2R target.

### J. APEX integration
**M19** tags only; a TC_RETEST 1h caution reason code ("retest entries were worse than random entries on 1h") [E16];
no composite in M15/M17/M23.

### K. Sources
Spec §5.4; [E16 T.1, R10]; [LEDGER row 29]; [E2 §A8]; §2-§16 of this document; KB07 §7.

---

## 18. Definition conflicts (sources vs the engine)

| # | Topic | Readings | Governs |
|---|---|---|---|
| D1 | Pivot tie rule | Atlas 04 recommends the native rule (newest equal wins) with a tie count; E7 §E and the engine hand-code leftmost-wins. | **Leftmost-wins** [C-23; MATH F-08, AI-14]. S1 shows the choice matters at ATR < 8 ticks; STR-X12b measures TradingView's behaviour. |
| D2 | Pivot scales | Atlas 04 #1: F3 on each requested TF; shared ATR-ZigZag k = 2 CORE. E7: p = 3 internal, p = 5 swing; ZigZag k = 3 display-only. | **E7** [C-16]: chart p = 3 / 5, HTF p = 3, ZigZag OPTIONAL-OFF. KB10's leg engine (k = 2) is a research readout, not M03. |
| D3 | BOS reference | v2 and E7's port: latest confirmed pivot; atlas 04: leg-extreme swing. | **Leg-extreme** for S(5) [C-16; SUT-R `_best(candH)`]; latest for I(3). |
| D4 | Protected low | v2 (ENG): min since the previous break bar (includes its low); E7 S9: lowest low since the latest swing-high pivot; atlas 04 FIX: min over [bar(R^H), t_break]. | **FIX** [C-16; SUT-R]. STR-X7 tests whipsaw. |
| D5 | Failed-break reference | MATH F-09 and REG STR-04 originally worded it against S(5)'s protected reference; ref_s5 and SUT-R use I(3); atlas 04 uses any close-rule break with an ACCEPTED state. | **I(3), strict re-close within 5 engine bars; S(5) breaks set none** [ARCH R-80; F-09 now says so]. No ACCEPTED state in M03 (M06 holds acceptance for pools). |
| D6 | MSS short-term level | Atlas 04: p = 1 swing (`ta.pivotlow(low, 1, 1)`); engine: latest registered internal p = 3 swing. | **p = 3** [ARCH R-80]. |
| D7 | EQ tolerance | Atlas 04: 0.5τ tie count; engine: 0.10·A_t vs the previous registered same-side swing. | **0.10·A** [R-80; LEDGER row 30]. |
| D8 | P/D zones | ICT halves split at 50%; one public SMC script's equilibrium band 0.475-0.525 and premium/discount only as outer 5% bands. | Display only; E7 S13 0.5 split. No zone carries weight [LEDGER row 32]. |
| D9 | Range box seed | Atlas 04: swing-bounded RB-S or compression-seeded (BBW, NR7 or V-state). | **NR7 seed, 10-bar box, 7-bar hysteresis, 100-bar life** [E7 §E S15; R-80]. |
| D10 | "Fractal levels hold" | Atlas 04 and E7 B0: a pooled PASS (6/6 markets same sign). | **E7 R3:** BTC 1h only; OPTIONAL-OFF, per-asset calibration [LEDGER row 21]. |

---

## 19. Conclusions for APEX

1. The structure engine is a **geometry and labelling** engine: it supplies levels, legs, invalidation points and the
   dealing range, each stamped at the bar it became knowable. No structure output carries direction weight (E7: 6 of
   39 tests pass, none for direction; E2 C1 0/8; E16 0 setups).
2. Pivot density, the IB-style "almost always broken" statistics and the trend-label frequencies are random-walk
   geometry; S1 adds the closed form for pivot density. Any future claim about "how often" structure forms must beat a
   null that keeps the volatility path.
3. The tie rule is a tick-size question: report ATR in ticks with any pivot statistic on a coarse contract.
4. The structure state is a mild contrarian *sign* indicator with no mean edge (CME and BTC); it must never be mapped to
   P(up). The CME HTF-state lead is the only structure finding that deserves a fresh pre-registration.
5. Most remaining "structure effects" (fractal hold, failed breaks, displacement) are BTC 2016-2025 phenomena and belong
   in asset-class calibration (M21), not in hand-set weights.

---

## 20. Open questions

1. Does the corrected machine (FIX + leg-extreme) keep W1st calibrated out of sample, and is NQ's −3.4 pp a CME
   property or noise (STR-X8)?
2. Does the FIX rule raise 10-bar whipsaw by more than 2 pp against ENG (STR-X7)?
3. What does TradingView's `ta.pivothigh` actually do on ties (STR-X12b), and what is the ATR-in-ticks of ES 5m and
   6E 1m, so that the S1 table can be checked against real tie shares?
4. Is the structure state's below-drift hit rate a skew effect (fewer, larger with-state moves)? A test: compare the
   distribution of 20-bar returns conditional on the state with the sign-flip null, not only the hit rate.
5. Does the CME HTF structure state replicate as a contrarian 20-bar call on post-2026-04 data (E7 R3 item 5)?
6. Does the swing-CHoCH hint replicate on the corrected machine and fresh data (STR-X11)?
7. Is the fractal hold effect on BTC a tick or venue artefact (BTC 1h ties are rare, so probably not) or a crypto
   microstructure property, and does it appear in other crypto?
8. Daily and weekly arm of STR-X6: does structure state carry information at 5-20 days, where TSMOM is documented?

---

## 21. Sources

**Engine documents and project records (govern the engine):**
`apex/APEX_ARCHITECTURE.md` §3.1 rows 3, 13, 18, 19, 22 and §20.2 R-80; `apex/APEX_MATHEMATICS.md` F-08, F-09, F-10,
F-27, F-34, AI-14; `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` rows 20-35, 133 and conflicts C-16, C-23;
`apex/APEX_TESTS/phase6/ref/sutr_structure.py` (RS-1…RS-19; the swing machine's break and FIX code).

**Experiments (pre-registered; R10 sections read):** `E7_structure_rules.md` (B0-B7, C1-C5, §E S1-S17, R1-R5);
`E16_setups.md` (A.3, T.1, R10 passes 1-3); `E2_signals.md` (§A, C1 definition; results via LEDGER row 34);
`E10_volume_vwap.md` (via KB11 §11); E3 and E11 (via LEDGER row 35).

**Atlas (frozen):** `04_market_structure.md` (§1.1, §2, §3 all entries, §7-§9, R10 review); `14_multi_timeframe.md`
(F2, F6, F8, R7-T2, R7-T2b); `09_volatility.md` and `10_momentum.md` (via atlas 04).

**Study lenses:** `price_action.final.md` (§0, §7, L1-L22, T1-T6, B1-B3); via atlas 04: `ict_struct`, `smc_impl`,
`quant_regime`, `wyckoff_sd`, `bias_dol`, `academic_sr`, `skeptic`, `ict_pd`.

**This document's check:** `checks/s1_pivot_density_ties.py` → `checks/s1_pivot_density_ties.out.txt`. Command:
`cd apex/APEX_KNOWLEDGE_BASE/06_MARKET_STRUCTURE/checks && python3 -I s1_pivot_density_ties.py | tee
s1_pivot_density_ties.out.txt` (seed 20261211; synthetic Brownian bars only; no market data).

**Peer-reviewed [PR]** (verification status as recorded by the citing project document):
- Brock, W., Lakonishok, J., LeBaron, B. (1992). *Journal of Finance* 47(5) [classic, not re-fetched].
- Brown, S., Goetzmann, W., Kumar, A. (1998). The Dow Theory: William Peter Hamilton's Track Record Reconsidered.
  *Journal of Finance* 53:1311-1333 [study-verified, abstract].
- Glattfelder, J. B., Dupuis, A., Olsen, R. B. (2011). Patterns in high-frequency FX data: discovery of 12 empirical
  scaling laws. *Quantitative Finance* 11(4):599-614; arXiv 0809.1040 [study-verified, full text].
- Lo, A. W., Mamaysky, H., Wang, J. (2000). Foundations of Technical Analysis: Computational Algorithms, Statistical
  Inference, and Empirical Implementation. *Journal of Finance* 55(4); NBER w7613 [verified abstract, via atlas 04].
- Marshall, B. R., Cahan, R. H., Cahan, J. M. (2008). Does intraday technical analysis in the U.S. equity market have
  value? *Journal of Empirical Finance* 15(2):199-210 (March 2008); doi:10.1016/j.jempfin.2006.05.003
  [publisher-verified 2026-12-17: abstract and introduction read; data are 5-minute SPDR prices, 2002-2003]. The same
  authors' futures paper is a different one: "Can commodity futures be profitably traded with quantitative market
  timing strategies?", *Journal of Banking & Finance* 32(9):1810-1819 (2008) [record opened on RePEc 2026-12-17; not
  cited for any finding here].
- Moskowitz, T., Ooi, Y. H., Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics* 104(2)
  [classic, unverified this session].
- Osler, C. L. (2003). Currency orders and exchange rate dynamics: an explanation for the predictive success of
  technical analysis. *Journal of Finance* 58(5):1791-1819 [study-verified].
- Preis, T., Schneider, J. J., Stanley, H. E. (2011). Switching processes in financial markets. *PNAS*
  108(19):7674-7678 [as listed by price_action §7].
- Sullivan, R., Timmermann, A., White, H. (1999). *Journal of Finance* 54(5) [classic, not re-fetched].
- Corsi, F. (2009). HAR model, via atlas 09 [PR].
- Filimonov, V., Sornette, D. (2012). Spurious trend switching phenomena in financial markets. *European Physical
  Journal B* 85:155; arXiv 1112.3868 (2011) [study-verified, full text; journal reference web-verified in Phase 3b].
- Heston, S. L., Korajczyk, R. A., Sadka, R. (2010). Intraday patterns in the cross-section of stock returns.
  *Journal of Finance* 65(4):1369-1407; arXiv 1005.3535 [study-verified, abstract; journal reference web-verified in
  Phase 3b].
- Schmidhuber, C. (2021). Trends, reversion, and critical phenomena in financial markets. *Physica A*, doi
  10.1016/j.physa.2020.125642; arXiv 2006.07847 [journal reference web-verified in Phase 3b].
- Zawadowski, A. G., Andor, G., Kertész, J. (2006). Short-term market reaction after extreme price changes of liquid
  stocks. *Quantitative Finance* 6(4):283-295; arXiv cond-mat/0406696 [study-verified, abstract; journal reference
  web-verified in Phase 3b].

**Preprints [PRE]:**
- Glattfelder, J. B., Golub, A. (2022). Bridging the Gap: Decoding the Intrinsic Nature of Time in Market Data.
  arXiv 2204.02682 [study-verified, full text; arXiv record source-opened 2026-12-17].
- Kurth, J. G., Eisler, Z., Rej, A., Bouchaud, J.-P. (2026). Is Trend Still Your Friend?: A Microstructural Account
  of the Demise of Short-Term Trend-Following. arXiv 2607.01550 (v1, 2 July 2026) [source-opened 2026-12-17: the
  abstract dates the break "since approximately 2009"; Table 1 compares 1995-2009 with 2009-2025; the text says
  short-trend PnL "completely degraded for small-tick contracts after 2008"].
- Mesfin, M. (2026). Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic
  Falsification Study. arXiv 2605.04004 (v3, 15 September 2026) [source-opened 2026-12-17: 14 signal families, 947
  days of 5-minute data 2021-2025, none passes all five criteria].
- Tangirala, K. H. (2026). Do Smart Money Concepts Predict Returns? Evidence from 44 Formalised Detectors on S&P 500
  Daily Bars, 2010-2026. SSRN 7483658 (posted 19 September 2026) [source-opened 2026-12-17: 496 constituents, about
  2.2 million events, no detector beats random entry after Benjamini-Hochberg control across 352 hypotheses].
- Mahadzva, S. (2026). Smart Money or Costly Folklore? A Systematic Evaluation of ICT/Smart-Money-Concepts Trading
  Rules in G10 FX. SSRN 7430998 (posted 14 September 2026) [source-opened 2026-12-17; the study graded it weak; moved
  here from the practitioner list by the CR-6 pass because it is a working paper, not a practitioner claim].

**Official documentation [DOC]:** TradingView Pine Script v6 (local mirror `docsrc/jabez4jc_pinescriptv6`, via atlas
04 and atlas 14): `reference/ta.md` (`ta.pivothigh`, `ta.pivotlow`; tie rule undocumented); `concepts/repainting.md`
(the `[1]` + `lookahead_on` idiom; plot pivots without an offset by default); `concepts/bar_states.md`
(`barstate.isconfirmed` not usable inside `request.security`); `writing_scripts/limitations.md` (tuple element budget).

**Educational [EDU]:** Dow theory as taught; the Sparre Andersen theorem for symmetric random walks; Taylor (1975) and
Lehoczky (1977) on the maximum gain before a drawdown, as restated by Glattfelder & Golub (2022).

**Practitioner hypotheses [PH]** (as quoted by the study; not re-opened): ICT (MSS, protected/weak, dealing range, P/D);
SMC open-source scripts (algorithms only, no code copied; via study: smc_impl); Brooks (failed breakouts test the
other side; Always-In); Bulkowski (rectangles, NR7) [unverified]; open 2022-model backtest READMEs [study-verified
README]. (Mahadzva (2026) is now under [PRE] above.)

No web search was made for this document; every external citation is taken as recorded by the atlas, the lenses or the
experiment reports.

**Phase 3b verifier note (2026-12-12).** The writer ran no web search. The verifier checked these references with
generic web searches (bibliographic details only; findings stay as recorded): Heston, Korajczyk & Sadka (2010) J.
Finance 65(4):1369-1407; Filimonov & Sornette (2012) EPJ B 85:155; Zawadowski, Andor & Kertész (2006) Quantitative
Finance 6(4):283-295; Schmidhuber (2021) Physica A; Mesfin (2026) arXiv 2605.04004. These four journal papers were
listed as preprints and are now under [PR]. Not re-checked: Kurth et al. (2026), Glattfelder & Golub (2022),
Tangirala (2026), Mahadzva (2026); Marshall, Cahan & Cahan (2008) stays [unverified]. [CR-6 pass, 2026-12-17: all
five have since been opened; see their entries above. Marshall, Cahan & Cahan is publisher-verified and its data
corrected from "index futures" to the SPDR ETF.] The verifier also re-ran
`checks/s1_pivot_density_ties.py` (byte-identical output) and added `checks/s1b_substep_density.py` (command: `cd
apex/APEX_KNOWLEDGE_BASE/06_MARKET_STRUCTURE/checks && python3 -I s1b_substep_density.py | tee
s1b_substep_density.out.txt`): with 512 or 2,048 sub-steps per bar the bar-high/low densities move by at most 0.09 per
100 bars (p = 3: 18.19 → 18.26), so the density reading holds; the bars' mean true range rises from 1.40·s₁ (32
sub-steps) to 1.57·s₁ (2,048).
