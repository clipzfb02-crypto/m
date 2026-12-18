# 03 Liquidity and the draw on liquidity: agent synthesis

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.
> `00_LEAD_ARCHITECT_SYNTHESIS.md` §3 lists the rows of this deliverable that R-106 turned into history.

- **Role:** Agent 3, Liquidity and DOL Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-11.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine. The DOL
  specification (`apex/APEX_DOL_SPECIFICATION.md`, "DOL") governs M04-M07 and M17 below ARCH. Where this document
  reads a source differently, the difference is stated in "Disagreements", with the reading that governs.
- **Scope:** liquidity pools; buy-side (BSL) and sell-side (SSL) liquidity; structural levels as pool sources; equal
  highs and lows; the lifecycle (sweep, reclaim, acceptance); reach; and target ranking, selection and the Draw Score,
  as the engine now defines and tests them.

**How this relates to the topic documents.** The topic documents carry the detail, and this document does not repeat
them:
- KB07 `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` treats each liquidity topic in A-K form (§2-§10) and keeps a
  register of definition conflicts (§11) and open questions (§13);
- KB08 `08_ICT_AND_SMC/ICT_AND_SMC.md` §7 covers the ICT/SMC liquidity vocabulary (BSL/SSL, inducement, IRL/ERL,
  daily bias, PD-array ranking);
- the DOL specification is the engine's definition of every object named here;
- the atlas files `03_liquidity_theory.md` (features F01-F28) and `05_ict_smc.md` in `apex/MARKET_KNOWLEDGE_BASE/`
  are the earlier sources;
- the experiment reports E3, E6, E7 (and E8, E16, E17) are in `apex/research/experiments/`; the study lens reports
  (ict_liq, calib_ml, academic_sr, ict_time, x1_behavioral) are in `dev-notes/study/`.

This document adds four things:
1. the cross-cutting reading that only the liquidity role can give (§0, statement C);
2. three new checks (LD1, LD2, LD3), each run and reported with its command;
3. one register of the conflicts between those sources and the engine;
4. a decision table that ties each item to a module.

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact |
| Number types **K1-K4, R** | ARCH §7.1: K1 heuristic score; K2 rank ("DS n", "rank r of N"); K3 uncalibrated or research-calibrated model estimate ("≈ … est."); K4 calibrated probability after the gate; R realised rate with n and an interval |
| Source class | [PR] peer-reviewed; [PRE] preprint; [DOC] official documentation; [EDU] educational; [PH] practitioner hypothesis; [INST] research published by an official institution in its own series (here the Federal Reserve Bank of New York's *Economic Policy Review*). Not an academic refereed journal, so not [PR]; how the institution reviews its articles was not checked. Added by the X13 label audit, 2026-12-17. |
| Verification | *publisher-verified 2026-12-17* (the publisher's own page and full text were opened in the 2026-12-17 citation pass (CR-6/X13); venue, volume, issue, pages and any quoted figure were read there.); *search-verified here* (checked by a generic web search for this document); *study-verified* or *search-verified KB07* (checked by that document, cited from it); *as recorded* (cited by an internal document, not re-checked); *unverified* |
| Tags | [E6 B.5] experiment section; [E7 R10] red-team section of an experiment; [atlas 03 F05] atlas feature; [KB07 §11 row 9]; [ARCH R-67] ruling in ARCH §20.2; [DOL §3.3]; [DOL AI-11] DOL §16 issue; [VP RT-2] VALIDATION_PLAN row; [study: ict_liq §1.2]; [LD1], [LD2], [LD3] checks run for this document (see "Checks run") |
| d, d̃, A, lvr, H | d = (P − C)/A for a BSL level, (C − P)/A for an SSL level; d̃ = clamp(d, 0.25, 6); A = Wilder ATR14; lvr = ln(ATR14/ATR100); H = horizon in chart bars (default 60) [DOL §2] |
| T₊, T₋ | the best buy-side and sell-side target (selection memory, DOL §8.3) |
| p₀ | the NONE-cell prior 2Φ(−d̃/(0.625·√H)) [DOL §10.1] |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | Whether a level is reached within H bars is set by its distance in ATR14 and by H. The volatility regime (lvr) and the time of day move every candidate's probability together and never reorder them. A distance-only model beats climatology (Brier skill +17.3% on 1h, +14.5% on 5m) [E3 B.6]; a selected pool is reached like an arbitrary level at the same distance in all 4 TF families and both splits [E17 R10.4] | L2 (OOS measurement) | M17's frozen prior (RESEARCH curve or p₀) is a function of d̃, lvr and H only; rank = distance order, asserted on every bar [DOL §8.2] |
| 2 | No level type, tier, age, touch count, confluence, momentum or HTF term adds to reach out of sample [E3 H6; E8 0/33; E6 B.6; E9 0/38; DOL §7.1]. Power caveat: per-type effects below about 6.5-8.7 pp (5m/15m) and 8.1-13.2 pp (60m) are not excluded [E8 R10.5 #4] | L2 (null, power-limited) | weight 0; types are names and reason codes [DOL §3.3 "a name, not a tier"] |
| 3 | First trade-throughs split almost identically on every instrument and TF: wick probe about 35%, sweep and reclaim about 35%, accepted beyond about 29%, gap-through about 1%; no subtype carries direction (0 of 42 real-minus-placebo tests) [E6 summary 1-2; DOL §6.1]. Mechanised sweep-reversal entries are DROP on every TF [E16 B.1, B.9] | L3 events, L2 shares | M06 bookkeeping and labels; destination and reaction are separate processes [DOL §11] |
| 4 | The lifecycle constants are universal on 5m-1h: reclaim window N = 3 closes, acceptance K = 3, failed-breakout window M = 11 bars, WP/SR boundary 0.33·A [E6 D.1; DOL §5.1] | L2 | M06's 14 states [DOL §5] |
| 5 | No level age is robustly reached less once the baseline is matched on hour of day [E6 B.6]. Because there is no expiry, the displayed target depends on how much history is loaded [ARCH R-67, R-69, R-94] | L2 (null) + L1 (platform fact) | M04 has no age cap; the dependence is disclosed (R-69) and attributed in tests (R-67, R-94) |
| 6 | For chart swings, the engine counts an equal high/low only when the later print is inside or equal to the earlier pool (a later print beyond has already traded it through, T3 C). 34-45% of near-equal swing pairs (pooled 39.4%) have the later print beyond, and enter the engine as a shallow first trade-through plus a fresh pool [LD2]. The EQ effect itself is unresolved (+0.29 logit on 1H in one study, null in another) [atlas 03 F05] | L2 (descriptive) | `eqCount`, weight 0 pending LIQ-E3 (C-19) [VP RT-2]; LIQ-E3 must state which definition it tests |
| 7 | The two Approaching thresholds (p₀: 0.42156·√H; E6: 0.33·H^0.57) differ by 0.14 ATR at H = 60. On six series, the realised reach at the p₀ threshold is in [0.45, 0.55] on 5 of 6 at H = 60; E6's H^0.57 law fits better at H ≤ 20 but its advantage does not extend to H = 120 [LD1]. DOL-P2's adoption rule, as worded, picks the larger threshold at each H by construction [LD3] | L2 (exploratory) + L4 (derivation) | ARCH's rule (pPrior ≥ 0.5) stays; DOL-P2's estimand should be restated before it runs (Disagreements D2) |
| 8 | Structural levels may hold slightly: fractal swings are traded through 2.1-2.4 pp less within 10 bars than a random level at the same distance [E7 B0 item 1], but the effect is carried by BTC [E7 R10]; levels under 1 ATR are reached 2-6 pp less at H ≤ 5 (IS; mixed OOS) [E6 summary 4]; 15m pools are touched 1.4-2.7 pp less at H ≥ 40 on TEST, in one dataset [E17 R10.4] | L2 (small, not robust) | weight 0; a common level shift is what M21's OE50 level learner absorbs; no type term |
| 9 | The Draw Score is a temporal percentile of the logit prior. On a NONE chart it is a monotone function of the best target's clamped distance alone, so VP-D1 / AC-15 ("DS orders reach") tests distance geometry [this document, T6 D] | L4 (derivation) on L2 inputs | DS stays a K2 rank with "(rank)" visible; VP-D1 is read as a conformance check, not as evidence about liquidity |

**Cross-cutting statement (C).** In the engine, "liquidity" is entirely a statement about *which prices are
candidates and how each is counted once*. After a candidate exists, everything the user sees about it (rank, best
target, leading side, Approaching, Draw Score, K3 reach, ETA50) reads only d, plus lvr and H, which are common to all
candidates on the bar. Three consequences follow, and they organise the rest of this document:
1. **Every liquidity hypothesis that can change the engine is a question about the candidate set and its
   bookkeeping:** which sources enter (T2), how near-equal prints merge (T3), what ends a pool (T4), what retains or
   swaps a target (T6), and what history the set was built from (T7). None of them is a weight.
2. **The set definition must be stated in every test.** Two definitions of "equal highs" differ on about 40% of
   pairs (LD2); the engine's own two Approaching laws differ by up to 0.44 ATR over H = 20-120 [DOL AI-11]; and a
   test estimand can decide between definitions by construction rather than by data (LD3).
3. **The user-facing claims must stay geometric.** "The nearer liquidity is above" is true by construction; "price is
   drawn to liquidity" is L5 and is never printed [DOL §7.1 wording rule].

---

## T1. Pools, BSL and SSL: what the engine calls liquidity

### A. Concept
- A **pool** is a price beyond which resting orders are assumed to sit: buy stops and breakout buys above a high
  (buy-side liquidity, BSL), sell stops and breakout sells below a low (sell-side liquidity, SSL) [KB08 §7; KB07 §2].
- The engine's operational object is narrower and fully defined: an **untraded candidate price** held by M04, alive in
  states 3-6 or 11, whose life ends at the first strict trade-through (high > P for BSL, low < P for SSL) [DOL §2,
  §5.3]. Whether orders actually rest there is not part of the object.

### B. Foundation
- Order-level evidence exists for currency markets: stop-loss and take-profit orders cluster at round numbers, with
  stop-loss buys just above and stop-loss sells just below them (Osler 2003) [PR, search-verified here]; crossing
  such levels is followed by faster, larger moves, consistent with stop cascades (Osler 2005) [PR, search-verified
  here]; support and resistance levels named by analysts coincide with peaks in limit-order depth (Kavajecz and
  Odders-White 2004) [PR, search-verified here].
- No source was found that shows stops resting beyond *swing extremes* in particular [KB07 §13 Q8]. "Stops sit beyond
  each swing high" is therefore L5 when applied to the engine's pools.

### C. Mechanism
- If stops rest beyond a level, a trade-through triggers them, the triggered orders take liquidity on one side, and
  the move can extend (the cascade mechanism; KB03 and agent 02 T8).
- The engine does not model the orders. It models a price and whether that price was traded through. That is why the
  same machinery serves prior-period levels, session levels, swings and zones (T2).

### D. Mathematics
- Distance: d = (P − C)/A (BSL) or (C − P)/A (SSL), A = Wilder ATR14 at the bar [DOL §2].
- Trade-through: strict, high_t > P (BSL). A touch (high_t = P) is not a trade-through, and a retained target at
  d = 0 is "touched, not traded" [ARCH R-16].
- Reflection-principle geometry behind p₀: for driftless Brownian motion with per-bar scale σ₁ = 0.625 ATR,
  P(max over H bars ≥ d) = 2Φ(−d/(σ₁√H)) (Karatzas and Shreve 1991, reflection principle) [EDU, search-verified
  here]. The engine uses this as the NONE-cell prior [DOL §10.1].

### E. Data
- OHLC only. The chart is observability rung 0 (agent 02 conventions); no order-level claim is observable in Pine.

### F. Implementation
- M04 holds `lqPool` (≤ 40), `lqReg` (≤ 60), `imPark` (≤ 30) [ARCH §3.1 row 04]; key = (kind, `keyTk`, `formT`),
  computed once and immutable [DOL §3.3]; validity at insertion (untraded); dead-keys ring of 64 [DOL §3.3]; parking,
  ejection beyond 15·atrE and re-entry within 10·atrE [DOL §3.4].
- M06 owns the trade-through and the state; M17 reads d.

### G. Reliability
- Pools are reached like arbitrary levels at the same distance. E17's GENERIC benchmark says "generic geometry" in
  all 4 families and both splits; the arbitrary level is never worse (no CI above 0) [E17 R10.4] (L2; descriptive,
  run after TEST was read).
- Beyond 1 ATR, real levels are reached like a random price at the same distance within about ±2 pp [E6 summary 4].

### H. Failure
- Wording failure: "liquidity attracts", "hunted", "magnet" state an L5 mechanism as fact; the engine never prints
  them [DOL §7.1; KB07 §12 last row].
- Inference failure: a correct "reach ≈ 0.62 est." is a statement about distance and volatility, not about orders.

### I. Validation
- No Phase 6 row asks whether pools differ from arbitrary levels on fresh data; E17 R10.4 is descriptive and
  post-TEST (see "What remains unknown" U1).
- The lifecycle and merge behaviour are checked by S7/S8 acceptance and DOL-P5 (T4).

### J. APEX integration
- **M04** (the candidate set), **M06** (the trade-through), **M17** (d). The wording lint belongs to M26 [KB07 §12].

### K. Sources
- KB07 §2-§3; KB08 §7; DOL §2, §3, §7.1; ARCH §3.1, R-16; E17 R10.4; E6 summary 4; Osler (2003, 2005); Kavajecz and
  Odders-White (2004); Karatzas and Shreve (1991).

---

## T2. Structural levels as pool sources

### A. Concept
- Which prices become candidates: chart swings (pivot p = 5), prior-period extremes (PD/PW/PM), session extremes,
  opening-range edges, range edges, STF and HTF swings, registry levels, and FVG/OB/GAP zones (types T1-T12)
  [DOL §3.1; KB07 §3]. Internal p = 3 pivots are structure labels only, not candidates [DOL AI-15].
- ICT calls the extremes of the dealing range "external range liquidity" (ERL) and the gaps inside it "internal range
  liquidity" (IRL) [KB08 §7] [PH].

### B. Foundation
- Analyst-named support and resistance levels carry information about intraday turning points in currency markets
  (Osler 2000) [INST, publisher-verified 2026-12-17]; S/R levels coincide with order-book depth (Kavajecz and
  Odders-White 2004) [PR].
- That a *specific* type (a prior-day high, a London low) concentrates more orders than another is a practitioner
  hypothesis [PH; atlas 03 §2].

### C. Mechanism
- "Obvious" levels attract more resting orders, so they should behave differently (L5). The engine's sources are
  chosen for coverage (every level a practitioner might mark), not because a type is believed to matter.

### D. Mathematics
- Chart swing: a high pivot at q if H[q] > max H[q−5..q−1] and H[q] ≥ max H[q+1..q+5] (leftmost wins); confirmed and
  inserted at q + 5 [DOL §3.1 T1]. Window levels (sessions, periods) are untraded on their own window by construction
  and checked by high_t ≤ P on the insertion bar [DOL §3.3].

### E. Data
- Session and period levels need exact session membership. v2's bar-open membership put the NY AM pool wrong on 76% of 1H days
  [atlas 03 §2 row 7; study: ict_time §0].
- HTF and registry levels anchored in the past are checked by an anchor scan of at most 300 bars; older bars are
  assumed untraded [DOL §3.3]. This assumption feeds T7.

### F. Implementation
- M03 (pivots), M07 (FVG zones), M12 (sessions, periods), M13 (HTF), M04 (insertion, merge). The display source of a
  merged pool follows a fixed naming order, PM > PW > PD > session > OR > HTF > STF > range > swing; it is a name, and
  no number reads it [DOL §3.3].

### G. Reliability
- Type: no detected effect [E3 H6; E8 0/33]. On 5m, PD and PW levels are reached *less* than distance implies (PD
  40.9% vs 46.3% on NQL, 39.6% vs 48.5% on CME, OOS) [E3 R10.4, via DOL §7.1].
- Holding: fractal swing levels are traded through 2.1-2.4 pp less within 10 bars of confirmation than a random level
  at the same ATR distance (F3: 48.1% vs 50.3%, n 9,038 OOS); against each market's own sign-flip null only BTC lies
  outside its band [E7 B0 item 1, R10]. ATR-ZigZag levels show no such effect [E7 B0 item 1].
- Barrier at long H: 15m pools are touched 1.4-2.7 pp less than a generic level at H ≥ 40 on TEST and 0.6-2.1 pp less
  on WF-dev, in a single dataset; 5m pools show +1.1 to +1.6 pp on TEST and −0.15 to −0.30 pp on WF-dev, a sign that
  does not replicate [E17 R10.4].
- **Reading (this document, L4):** the E7, E6 (under 1 ATR, H ≤ 5; IS, mixed OOS) and E17 (15m) results all point to "levels hold
  slightly", never to "levels attract". None is robust across markets, and none is type-specific. A common downward
  level shift of this size is what M21's OE50 per-bucket level learner can absorb on a chart; a type-specific shift
  it cannot (ARCH §10.6 forbids a learned feature lift). This is KB07 §13 Q4.

### H. Failure
- Resolution dependence: a 5m swing is not a 1m swing; levels are chart-TF objects.
- Silent assumption: "older bars are assumed untraded" can make a registry level look untraded when the loaded
  history does not reach its true trade-through (T7).

### I. Validation
- DOL-P4 (the 5m PD/PW deficit on fresh data, before any type term is considered) [DOL §14].
- No Phase 6 row re-tests E7 Q1 or the E17 barrier (U3).

### J. APEX integration
- Sources: **M03, M07, M12, M13 → M04**. Type weight: none in **M17**. Internal p = 3 pivots: **not used as
  candidates, because no reach test exists for p = 3 levels** [DOL AI-15].

### K. Sources
- DOL §3.1, §3.3, §7.1, AI-15; KB07 §3, §13 Q4; KB08 §7; atlas 03 §2, F01-F12; E3 H6, R10.4; E7 B0, R10; E8 R10.5;
  E17 R10.4; Osler (2000); Kavajecz and Odders-White (2004).

---

## T3. Equal highs and lows, merge and clustering

### A. Concept
- **Equal highs/lows (EQ):** two or more same-side prints at nearly one price. ICT's "relative equal highs" also
  include a pair whose later print is slightly *beyond* the earlier one (atlas 03 F05: "RH, right-higher") [PH].
- **Engine:** a new point candidate within 0.10·A of a live same-class candidate merges into it at creation; an
  inside, exact or outer chart print adds `eqCount` (chart prints only; not a print on the pool's own candle), and an
  outer print also shifts the price outward; the key never changes [DOL §3.3]. For a pair of chart swings the outer
  branch cannot fire (C below). M05 groups live objects into bounded-span regions (span 0.75·A from the first member) for
  display and reason codes; no number reads a region [DOL §4].

### B. Foundation
- No peer-reviewed source on equal highs as such was found. The rationale is "obviousness" (L5) [atlas 03 F05].
- The study results conflict: calib_ml finds EQ +0.291 logit on 1H (t +3.6, n 22,135, Holm p 0.007) and +0.082 on 5m
  (t 0.7); ict_liq finds EQ +0.3 ± 1.8 pp on 1H (n 2,230) and −0.1 ± 2.1 pp on 5m [atlas 03 F05, citing study:
  calib_ml §B(b) and ict_liq §1.2]. The two use different baselines and samples.

### C. Mechanism (of the definition gap)
- A pool dies at its first strict trade-through, and a chart pivot at bar q is inserted at q + 5 [DOL §3.1, §3.3].
- If the later pivot of a near-equal pair is *beyond* the live earlier pool, bar q itself trades through the earlier
  pool. The engine records a first trade-through (a sweep event) of the earlier pool at q and inserts the later pivot
  at q + 5 as a fresh pool with `eqCount` 0, unless it meets another live pool. For a pair of chart swings the "outer
  print" branch therefore cannot fire (L3, follows from the definitions); the study lens reported this for v2 ("EQ
  merges are one-sided") [study: ict_liq §0 item 8a; atlas 03 §2 row 10].

### D. Mathematics
- LD2 classes, for a new pivot at price x and the nearest live same-side pool P_j with abs(x − P_j) ≤ 0.10·A_{q+5}:
  EXACT (x = P_j), INSIDE (x inside P_j), BEYOND (x beyond P_j). The engine merges EXACT and INSIDE; BEYOND becomes a
  sweep plus a fresh pool [LD2 header].

### E. Data — LD2 results (six series, chart-swing pools p = 5) [LD2]

| Series | Near-equal pairs (share of pivots) | EXACT | INSIDE | BEYOND | Engine counts as EQ | BEYOND overshoot, median / q80 (ATR) | Relative-equal pokes among trade-throughs with penetration < 0.33 |
|---|---|---|---|---|---|---|---|
| NQL 5m | 2,009 (0.079) | 0.112 | 0.528 | 0.360 | 0.640 | 0.056 / 0.083 | 0.077 |
| NQL 1h | 145 (0.071) | 0.021 | 0.531 | 0.448 | 0.552 | 0.051 / 0.086 | 0.088 |
| ES 5m | 173 (0.085) | 0.260 | 0.399 | 0.341 | 0.659 | 0.057 / 0.083 | 0.072 |
| GC 5m | 109 (0.068) | 0.055 | 0.596 | 0.349 | 0.651 | 0.060 / 0.080 | 0.074 |
| BTC 1h | 484 (0.071) | 0.035 | 0.523 | 0.442 | 0.558 | 0.048 / 0.080 | 0.117 |
| BTC 15m | 1,974 (0.074) | 0.076 | 0.503 | 0.421 | 0.579 | 0.046 / 0.077 | 0.106 |
| Pooled | 4,894 | 0.092 | 0.514 | 0.394 | 0.606 | — | 0.091 |

- Statement S1 ("a material share of relative-equal pairs enter as a sweep plus a fresh pool"; BEYOND ≥ 0.25 on ≥ 4
  of 6): **material, 6 of 6**.
- Statement S2 ("relative-equal pokes are a non-trivial part of shallow trade-throughs"; ≥ 0.10 on ≥ 4 of 6):
  **minor, 2 of 6** (both BTC). Over all first trade-throughs the poke share is 0.025-0.035.
- The BEYOND overshoot is tiny (median 0.046-0.060 ATR, q80 ≤ 0.086), far below the 0.33·A depth that separates a
  wick probe from a sweep and reclaim [DOL §6.1].

### F. Implementation
- M04 merge at creation (tie: earliest-created member; a re-merge that changes no field is not a merge [ARCH R-4]);
  `eqCount` is an attribute, weight 0 (C-19) [ARCH §6.1 `Liq`]. Observed merge shares: 40.2 / 39.0 / 22.9% of
  candidates on 1h / 15m / 5m [E6 D.1, via DOL §3.3]. The 0.10 tolerance is not calibrated (row 53).
- M05 regions: `nIndep`, `RC_REGION_MULTI`, `RC_CONFLUENCE`; display and reason codes only [DOL §4.3].

### G. Reliability
- EQ reach effect: unresolved (B). The engine's definition is reproducible and documented; ICT's is not one
  definition (KB08 §2 provenance problem).
- Clustering stability across volatility regimes: not run (DOL-P1) [DOL §4.1].

### H. Failure
- **The test-definition failure (new here).** VP RT-2 runs LIQ-E3 as "pool reach by eqCount at matched distance". With
  the engine's definition, about 40% of what an ICT reader calls relative-equal highs never carry `eqCount`; they
  appear as a shallow sweep of the first pool and a fresh single pool. A null, positive or negative LIQ-E3 result is
  therefore a result about *left ≥ right* clusters only, and must not be reported as a result about "relative equal
  highs" in the ICT sense.
- Resolution dependence: equal within 0.10·A on 5m is not equal on 1m [atlas 03 F05].
- A fixed density reward (v2's `0.9·eqCount`) would turn an unresolved bit into a ranking term; the engine has none
  [atlas 03 F05; DOL §7.1].

### I. Validation
- VP RT-2 (LIQ-E3): should declare the definition and, if the owner agrees, add a definition-sensitivity arm (the
  engine's merge vs atlas 03 F05's two-sided lineage, in which the swept parent's constituents pass to the later pivot
  and RH = true). This is a proposal to the VALIDATION_PLAN owner; it changes no engine rule.
- DOL-P1 (cluster stability; not in VALIDATION_PLAN, U4).

### J. APEX integration
- **M04** (`eqCount`, weight 0), **M05** (regions, display), **M06** (BEYOND pairs counted as first trade-throughs).
  The two-sided lineage of atlas 03 F05 is **not used in v1, because** the EQ bit has no weight to protect and the
  lineage adds state (constituent arrays) for a label only; it becomes relevant only if LIQ-E3 passes.

### K. Sources
- DOL §3.3, §4; ARCH §6.1, R-4; atlas 03 F05, F14, §2 rows 9-10; study: ict_liq §0 item 8a, §1.2; study: calib_ml
  §B(b); E6 D.1; KB07 §4, §11 rows 2 and 11; KB08 §7; VP RT-2; LD2.

---

## T4. Lifecycle, sweeps and reclaim

### A. Concept
- Fourteen states from creation to removal [DOL §5]. A **sweep** is the first strict trade-through. It is then
  labelled by what follows: gap-through (open beyond), wick probe (WP: rejected or reclaimed within N = 3 closes with
  penetration < 0.33·A_w), sweep and reclaim (SR: the same with deeper penetration), accepted beyond, failed breakout
  (FB) and accepted and held (AH) [DOL §6.1].
- ICT/SMC call the reclaim case a "liquidity grab", "turtle soup" or (at the open) a "Judas swing" [KB08 §7] [PH].

### B. Foundation
- Stop cascades on crossing (Osler 2005) [PR] give a mechanism for continuation after a trade-through, not for
  reversal. No peer-reviewed source supports a reversal after a reclaim on intraday futures or crypto (KB07 §6).

### C. Mechanism
- The lifecycle is bookkeeping: it guarantees that each pool is counted once (one event per side per bar; the first
  trade-through ends the pool) and gives the user a vocabulary [E6 Part E items 1, 6, 7].

### D. Mathematics
- Parameters: N = 3 closes including the sweep bar; K = 3 consecutive closes beyond; M = 11 bars after acceptance;
  WP/SR boundary 0.33·A_w with A_w = A_{ts−1}; "Imminent" d ≤ 0.18 [DOL §5.1].

### E. Data
- Shares of first trade-throughs, 1h / 15m / 5m: GAP 1.2 / 1.3 / 1.1%; WP 35.0 / 34.7 / 34.7%; SR 35.5 / 34.7 /
  34.8%; accepted beyond 28.3 / 29.4 / 29.4%; FB 12.9 / 14.8 / 15.1%; AH 15.4 / 14.6 / 14.3%; about half (48.5-50.9%)
  close back inside on the sweep bar itself [DOL §6.1; E6 summary 1].

### F. Implementation
- M06: `Liq.st/stBar`, watch list `lqWatch` (≤ 32), dead-keys ring (64) [ARCH §3.1 row 06]; segment break on a HOLE
  bar; unconfirmed (intrabar) sweep display-only and OPTIONAL-OFF [DOL §6.4; KB07 §12].
- Post-event outcome labels (continuation vs reversal) are Detailed only [DOL §6.3].

### G. Reliability
- Constants: universal in ATR and bar units across the pooled TFs [E6 D.1]; N is 3-4 per instrument (4 on NQL 5m),
  which moves coverage by about 3 pp [DOL §5.1].
- Direction: every subtype's P(continuation first) tracks the driftless race geometry of its classification close
  within about ±5 pp; 0 of 42 real-minus-placebo tests pass; nearest miss 15m WP OOS +4.6 pp (Holm 0.084, on the
  most favourable of 11 placebo draws) [E6 summary 2, R10].
- The raw reversal gradient by depth (19 → 26 → 30 → 67%) is geometry [E3 H2, via DOL §11].
- Mechanised: RV_SWEEP (sweep below live SSL, close back above, stop beyond the sweep) is DROP on every TF; against
  geometry-matched random entries neither a held nor a rejected raid has an edge, and fading a held raid is negative
  in 5 of 6 cells [E16 B.1, B.9, via KB07 §6 G].

### H. Failure
- Reading a reclaim as a reversal signal (the v2 `liqEvt` mapping, deleted; it flipped sign on about 25% of raid bars)
  [DOL §11 rule 5; E6 B.7].
- Double counting: one event per side per bar; a merged or swept pool never counts again [E6 Part E items 6-7].
- Knife-edge cells (15m WP continuation lean; 5m age-0 same-bar reclaim excess +1.7 to +1.8 pp OOS) may replicate
  [KB07 §13 Q5].

### I. Validation
- DOL-P5 (lifecycle shares inside E6's ranges per TF; BUILD_PLAN S8 acceptance) [DOL §14]; DOL §5.5 invariants as
  Debug asserts.
- LD2 adds a check on DOL-P5's denominator: relative-equal pokes are 2.5-3.5% of all first trade-throughs and
  7-12% of those shallower than 0.33·A, so the WP share is not dominated by them [LD2].

### J. APEX integration
- **M06** (states and labels), **M24** (alerts), **M25** (ghosts). No lifecycle state feeds **M17**; no destination
  quantity feeds the labels [DOL §11 rules 1-2].

### K. Sources
- DOL §5, §6, §11; E6 summary 1-2, D.1, Part E, R10; E3 H2; E16 B.1, B.9; KB07 §5-§6, §13 Q5; KB08 §7; Osler (2005).

---

## T5. Reach and the Approaching boundary

### A. Concept
- **Reach:** the probability that a level is traded through within H bars [DOL §10].
- **Approaching** (derived state 5): a live pool object whose frozen prior pPrior(d̃, H) ≥ 0.5; a reason code and one
  clause of M23's D check; it changes no number [DOL §8.5; ARCH R-17].

### B. Foundation
- Driftless first passage (T1 D). With a frozen σ₁ = 0.625 ATR, p₀ = 0.5 exactly at d½ = Φ⁻¹(0.75)·0.625·√H =
  0.42156·√H [ARCH R-37].
- E6 measured d50(H) = c·H^β with c = 0.31-0.36 and β = 0.55-0.59 on H ≤ 20, and rejected √H (β CIs 0.52-0.63)
  [E6 summary 4]. Fat tails and volatility clustering make the short-horizon excursion distribution differ from
  Brownian [KB07 §7].

### C. Mechanism
- Both forms are geometry. They differ in how reach scales with H: E6's law reaches farther at long H and less far at
  short H than √H. They cross at H = 33.0 [LD1 Part A].

### D. Mathematics
- Thresholds [LD1 Part A; DOL §8.5]:

| H | p₀ d½ = 0.42156·√H | E6 law 0.33·H^0.57 | p₀ at the E6 distance |
|---|---|---|---|
| 5 | 0.943 | 0.826 | 0.555 |
| 10 | 1.333 | 1.226 | 0.535 |
| 20 | 1.885 | 1.820 | 0.515 |
| 60 | 3.265 | 3.405 | 0.482 |
| 120 | 4.618 | 5.054 | 0.460 |

- RESEARCH cell: η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr; η = 0 at d = 3.810 / 3.397 / 3.019 ATR for
  lvr = −0.3 / 0 / +0.3; turning point 0.049 ATR, below the eligibility floor [LD1 Part A; DOL §8.5].
- ETA50 = the smallest grid H′ with d ≤ d½(H′), i.e. H′ ≥ 5.627·d² under p₀ [LD1 Part A; DOL §10.6].

### E. Data — LD1 results (empirical d50(H) of live chart-swing pools; 95% week-bootstrap CI) [LD1]

| Series | d50 at H = 5 / 10 / 20 / 60 / 120 (ATR) | β over H = 20-120 [CI] | Realised reach at p₀'s H = 60 threshold (3.27 ATR) |
|---|---|---|---|
| NQL 5m | 0.859 / 1.254 / 1.835 / 3.347 / 4.865 | 0.545 [0.507, 0.563] | 0.512 |
| NQL 1h | 0.897 / 1.291 / 2.135 / 4.001 / beyond grid | 0.572 [0.459, 0.645] | 0.573 |
| ES 5m | 0.838 / 1.401 / 1.814 / 3.288 / 4.650 | 0.527 [0.410, 0.617] | 0.516 |
| GC 5m | 0.828 / 1.361 / 1.772 / 3.026 / 4.576 | 0.526 [0.395, 0.560] | 0.497 |
| BTC 1h | 0.892 / 1.360 / 1.836 / 3.552 / 5.021 | 0.565 [0.520, 0.598] | 0.519 |
| BTC 15m | 0.830 / 1.254 / 1.800 / 3.322 / 4.965 | 0.565 [0.546, 0.587] | 0.516 |

- Inside E6's range LD1 is close to E6 but not identical: at H = 10 its d50 is 1.25-1.40 ATR (E6: 1.18-1.28); LD1
  uses chart swings only, E6 its own live-level set.
- Q1 (long-horizon form, β over 20-120): **mixed** — the CI contains 0.5 on 3 series (NQL 1h, ES 5m, GC 5m),
  contains 0.57 and excludes 0.5 on 2 (BTC 1h, BTC 15m), neither on 1 (NQL 5m, 0.545 [0.507, 0.563]).
- Q2 (engine boundary at H = 60): **about even odds** — realised reach at 3.27 ATR in [0.45, 0.55] on 5 of 6; NQL 1h
  (0.573) outside.
- At H = 60 the measured d50 does not separate the two thresholds (3.27 vs 3.40): five of six CIs contain both 3.265
  and 3.405 (NQL 5m's [3.241, 3.408] and BTC 15m's [3.263, 3.477] only just), and NQL 1h's [3.839, 4.455] lies above
  both. The point estimates are nearer E6's value on NQL 5m, NQL 1h and BTC 1h, and nearer p₀'s on ES 5m, GC 5m and
  BTC 15m.
- At H = 5, realised reach at the p₀ threshold is below 0.5 on all six series (0.449-0.492), consistent with KB07's
  check that E6's d50 is 8-15% below Brownian at H ≤ 10 [KB07 §11 row 9].
- Which threshold puts realised reach closer to 0.5 (boundary band ±0.10 ATR) [LD3]: at H = 20, E6 on 5 of 6 series;
  at H = 120, split 3-3 (p₀ on NQL 5m, ES 5m, GC 5m; E6 on NQL 1h, BTC 1h, BTC 15m). "E6 closer at both H" holds on
  BTC 1h and BTC 15m only, and on none of the four CME series.

### F. Implementation
- M17: Approaching = pPrior(d̃, H) ≥ 0.5 for every pool object in 4/5; the guard d ≤ 0.33·H^0.57 applies only when
  pPrior is na [ARCH R-17; DOL §8.5]. The threshold printed in reason code N11 is the inverse of the active prior.
- The guard never binds while A is valid: pPrior is na only when A is invalid, and then d is na too (this document's
  reading of DOL §8.5 and AI-12, L4).

### G. Reliability
- At the default H = 60 both forms give about even odds at their thresholds (Q2; ARCH notes that the H = 60 evidence
  from E3 B.7 5m, 3.40 vs 3.27, sides with E6) [LD1; ARCH RT_math residual concern 5].
- Away from H = 60: E6's law is better at H ≤ 20 (both E6 and LD1); beyond H = 20 neither form wins on these series
  (LD1, LD3). Exploratory, six series, chart swings only.

### H. Failure
- **The DOL-P2 estimand (new here).** DOL-P2 compares "the realised reach rate within H" of *flagged* candidates under
  the two rules and adopts E6's law on NONE cells "only if its realised rate is closer to 0.5 at both H" [DOL §14].
  The flagged-set rate R(θ) = E[hit | d ≤ θ] averages reach over every distance below the threshold θ. Because reach
  falls with d [E6 B.5], R(θ) falls as θ grows and stays above the rate at θ itself, so both rules' flagged rates are
  well above 0.5 and "closer to 0.5" selects the *larger* threshold at each H: p₀ at H = 20 (1.885 > 1.820), E6 at
  H = 120 (5.054 > 4.618). E6 can then never win "at both H" (L4 derivation). LD3 confirms it on all six series:
  flagged rates 0.641-0.746, and the larger threshold wins at both H on 6 of 6 [LD3]. The estimand that does compare
  calibration is the realised rate *at* the threshold (a narrow band, or an isotonic fit evaluated there), which LD1
  and LD3 report.
- At short H the frozen p₀ sets the Approaching flag slightly too far out (realised 0.449-0.492 at H = 5); OE50 does
  not correct it, because Approaching reads the frozen prior, not the displayed K3 value: the learner may change only
  K3/K4 readouts, never targets, ranks, DS or Approaching flags [DOL §8.5; VP X-LEARN; ARCH principle 10].

### I. Validation
- DOL-P2 on CME 5m/15m/1h at H = 20 and 120 [DOL §14], with its estimand restated (Disagreements D2). DOL-P2 has no
  row in VALIDATION_PLAN §3 (U4).
- S10 asserts R-37's constant and the rank = distance order on every bar [DOL §8.2; ARCH R-37].

### J. APEX integration
- **M17** (Approaching, N11 threshold, ETA50), **M23** (D check clause), **M21** (K3 → K4 gate; Approaching is not
  gated, because it is a permission, not a displayed probability [ARCH RT_math residual concern 5]).

### K. Sources
- DOL §8.5, §10.1, §10.6, §14, AI-11, AI-12; ARCH R-17, R-37, RT_math residual concern 5; E6 summary 4, B.5; E3 B.7; KB07
  §7, §11 row 9; LD1; LD3; Karatzas and Shreve (1991).

---

## T6. Target ranking, selection memory, the leading side and the Draw Score

### A. Concept
- **Eligibility:** `st` ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6 [ARCH R-15].
- **Within-side rank:** pPrior descending, then smaller d, then smaller key; with lvr common to the bar and both prior
  forms decreasing in d on [0.25, 6], rank order = distance order [DOL §8.2; ARCH R-17].
- **Best target T_σ (selection memory):** the incumbent is kept while 0 ≤ d ≤ 6.6 and `st` ∈ {4, 5, 6, 11} (R-16); a
  challenger replaces it after n_ch consecutive bars as rank 1 by more than 1e-6 (BALANCED 2, FAST 1; R-23, MATH
  F-30b); an incumbent death replaces it at once [DOL §8.3].
- **Leading side:** the side whose best target has the larger pPrior by more than 1e-6, i.e. the nearer best target;
  wording "the nearer liquidity is above/below" [DOL §8.4; ARCH R-17].
- **Draw Score:** DS(i) = round(100·#{x ∈ ring : x ≤ η_i}/#ring), η = logit of the clamped prior, ring = the best
  targets' η of both sides over the last 500 bars [DOL §9; ARCH R-18].

### B. Foundation
- Distance carries the ranking information [E3 B.6]; the nearer of two levels is traded first 66-70% of the time,
  within 2 pp of driftless geometry at H = 60 [E8 P1c; E3 H1a]; toward-nearest *travel* is 49.4-53.0% OOS [E3 H1b].
- Selection memory is a display-stability device, not evidence: the retention band below 0.25 ATR stops the target
  swapping just before it is hit (the overhaul P1 defect) [DOL §8.3 item 2].

### C. Mechanism
- The engine ranks by geometry and then damps changes. The `tgtChgWhy` code names what changed the target: 1 first,
  2 lifecycle, 3 ejected, 4 trimmed, 5 band, 6 challenger, 7 unexplained (must be 0) [ARCH R-21]; a state exit's code
  wins over the band code on the same bar [ARCH R-62].

### D. Mathematics
- **DS is a distance percentile on NONE charts (this document, L4).** On a NONE chart η = logit(p₀(d̃, H)), with H
  fixed per chart, is a strictly decreasing function of d̃ alone. So x ≤ η_i ⇔ d̃_x ≥ d̃_i, and DS(i) is the share of
  the last 500 bars' best-target slots whose clamped distance was at least d̃_i. On a RESEARCH chart η also moves with
  lvr (coefficient −0.573), so DS mixes distance and regime; it still contains no liquidity attribute.
- **Consequence for VP-D1 / AC-15.** VP-D1 bins leading targets by DS decile and requires Spearman ρ(decile, realised
  reach) > 0 on every dataset [VP-D1; AC-15]. On NONE charts this is a test that reach falls with distance, which E6
  B.5, E3 B.6 and E17 T2 already establish. Passing confirms that the DS implementation is faithful to geometry; it
  is not evidence that liquidity draws price. Failing would indicate an implementation or ring defect, which is what
  makes it worth running.
- The count uses `binary_search_rightmost` with an equality fix, because the leftmost search miscounts absent values
  (Pine v6 reference, as recorded in DOL §9) [DOL AI-6; ARCH R-18].

### E. Data
- Ring: one slot per bar for each side; a side without T leaves an empty slot; DS only on warm engine bars (bar ≥
  513), "DS —" while the ring holds fewer than 100 values [ARCH R-18].
- ETA50: grid {5, 10, 20, 40, 60, 80, 100, 120}; 999 codes "> 120 bars" and is never averaged [ARCH R-19, R-63].

### F. Implementation
- M17 owns selection memory and the DS ring (500 × 2) [ARCH §3.1 row 17]. Probes for M21: per side and bucket, the
  nearest eligible candidate; role 1 is T_σ when eligible [ARCH R-20]. The prior cell is evaluated per bar; a
  RESEARCH chart whose lvr is na uses p₀ on that bar and the ring is not emptied [ARCH R-22].
- The challenger is a pure function so SUT-R can replay it with 0 mismatches [ARCH R-23].

### G. Reliability
- The rank claim (geometry orders reach) is L2 and strong. The leading side is L3/L4 and non-directional. DS is a K2
  rank whose meaning is "easier to reach than DS of every 100 leading targets this chart showed over the last 500
  bars" [DOL §9].
- First-touch (which target first) is K3 geometry, Detailed only, never K4 in v1 [VP-D12; ARCH R-19].

### H. Failure
- Reading DS as a probability ("74%") — forbidden; "(rank)" always visible [DOL §9; ARCH §7.1].
- Reading the leading side as a forecast ("bullish") — forbidden; the nearer level is not the next move [DOL §8.4].
- A target that swaps on the last bars before the touch (the P1 defect) — prevented by retention to d = 0 and tested
  by DOL-P3 [DOL §14].
- History dependence of T and therefore of DS (T7).

### I. Validation
- VP-D1 / AC-15 (read as above); DOL-P3 (zero T swaps in the 3 bars before T is traded through); S10 asserts and
  replays (rank = distance order, challenger replay, DS count identity) [ARCH R-23, R-101].
- RT-4 LIQ-E13: the γ expected-reach objective (d·PoT(d)) as a UX metric, OPTIONAL-OFF [VP RT-4; DOL §9 "Rejected"].

### J. APEX integration
- **M17** (rank, T_σ, leading side, DS, ETA50, first touch), **M21** (probes), **M22**, **M23**, **M25** (display).

### K. Sources
- DOL §8, §9, §10.6; ARCH R-15 to R-23, R-62, R-63, R-101, §7.1, §3.1; E3 B.6, H1a, H1b; E8 P1c; E6 B.5; E17 T2;
  VALIDATION_PLAN VP-D1, VP-D12, AC-15, RT-4; KB07 §9.

---

## T7. History dependence: no expiry, start points and disclosure

### A. Concept
- With no age cap and no expiry, an untraded level formed long ago stays a candidate. Two charts with different
  loaded history can show different targets [ARCH R-69].

### B. Foundation
- E6 found no robust ageing effect once the baseline is matched on hour of day; expiry "should be a resource rule"
  [E6 summary 5]. The study lens academic_sr reported stale pools reached 8-14 pp less, without hour matching [KB07
  §11 row 10].
- TradingView loads 5,000-40,000 bars depending on the plan and moves the first bar as time passes (Pine docs, as
  recorded in ARCH R-69) [DOC].

### C. Mechanism
- A pre-start level can be the nearest untraded level on one chart and absent on another. Through T, the same
  difference reaches the DS ring for up to 500 bars [ARCH R-94].

### D. Mathematics
- Start-point identity bounds: DS identical from later-run bar 1,013 (= 513 + 500) on NONE charts and 1,349 on
  RESEARCH charts with skip ≥ 1,000 [ARCH R-94, R-24, R-61].

### E. Data
- On ES 5m, "DOL Price" took 188 bars (later start at skip 250) and 2,289 bars (skip 1,000) to converge, with 100%
  tail agreement;
  NQ 1h passed [ARCH R-67]. The S10 DS differences on ES 5m were all explained by T disagreements inside the ring
  window [ARCH R-94].
- Levels older than about 2,000 bars (5m: about 7 trading days) were not tested for ageing [KB07 §13 Q7].

### F. Implementation
- Typed provenance attribution: a target disagreement is attributed only by W (warm-up), P (a selection input with a
  window start before the later run's first bar), U (a recorded unit straddle) or S; tail gate ≥ 98%; the 2·H rule
  applies to unattributed disagreements [ARCH R-67]. R-93 defines the exports (near set, nearest in-band candidate,
  challenger, decision records); R-94 carries T's verdict through the ring to DS; R-95-R-101 fix lengths and
  identities for the checker.
- User disclosure (owned by S16, S17, S20): a formation date and age in the target tooltip, a "formed before this
  chart's first bar" note, alert text with the formation date, a Limitations paragraph, and an Advanced age-cap input
  that stays off; `firstBarTime` is display-only [ARCH R-69].

### G. Reliability
- The rulings make the behaviour testable and honest; they do not make two charts agree. That is a deliberate choice
  of disclosure over an age cap, because an age cap with no evidence of ageing would be an evidence rule in disguise
  [E6 Part E item 4; ARCH R-69].

### H. Failure
- A user comparing two charts sees different targets and suspects repainting. R-69's tooltip and checklist step are
  the answer; the age-cap switch exists for reproducibility.
- A defect hidden as "history dependence": R-67's planted controls and the 2% cap on attributed disagreements guard
  against it [ARCH R-67].

### I. Validation
- P6-S1 start-point parity under DEV-50 / R-67; VP-R3; AC-5; the S10 gate B6 under R-94 [ARCH R-67, R-94].

### J. APEX integration
- **M04** (no age cap; resource rules), **M17** (T and the ring), **M24/M25** (disclosure), **M26** (L-BIX lint on
  `firstBarTime`).

### K. Sources
- ARCH R-24, R-53, R-61, R-67, R-69, R-93 to R-101; E6 summary 5, Part E item 4; KB07 §11 row 10, §13 Q7.

---

## T8. Path resistance and destination vs reversal (by reference)

- **Path resistance** (opposing untouched FVGs, stacked pools between price and target) is a readout with weight 0
  [DOL §7.3]. Opposing FVGs lower reach only on BTC 1h (E3 H4b: −0.105 logit per FVG on 1h, p 0.0014, BTC only [E3 B.0]; CME 1h +0.053, p 0.36; 5m
  −0.028, p 0.32) [DOL §7.1; E3 R10.2 #1]; VP RT-3 tests LIQ-E12 on CME 1h/5m [VP RT-3]. Detail: KB07 §8.
- **Destination vs reversal** are two processes with separate owners (M17, M06) and no cross-feeding [DOL §11]; the
  only "reversal odds" shown are the first-touch geometry of the remaining pools (K3). Detail: KB07 §6, §10.
- **J. APEX integration:** M17 (readout), M06 (labels); no weight in M17 or M23.

---

## Decisions for APEX

| Item | Decision | Module | Supporting evidence |
|---|---|---|---|
| Candidate set (types T1-T12, key, validity, merge at creation, registry, budget, ejection) | keep as specified | M03, M04, M07, M12, M13 | DOL §3; E6 D.1; KB07 §12 |
| Strict trade-through ends a pool; one event per side per bar | keep | M06 | E6 Part E items 6-7 |
| Type, tier, age, touch, confluence, momentum weights | none | M17 | E3 H6; E8 0/33; E6 B.6; DOL §7.1 |
| `eqCount` | attribute, weight 0, pending LIQ-E3 | M04 | atlas 03 F05 (conflicting studies); LD2 |
| LIQ-E3 (RT-2) definition | state the engine's merge definition in the test; consider a lineage arm (proposal to the VALIDATION_PLAN owner) | — (Phase 6) | LD2: BEYOND 0.34-0.45 of pairs |
| Two-sided EQ lineage (atlas 03 F05) | not in v1 | M04 | no weight to protect; LD2 S2 minor |
| 14-state lifecycle with N = K = 3, M = 11, WP/SR 0.33·A | keep (bookkeeping, labels) | M06 | E6 D.1, Part E; DOL §5.1 |
| Sweep subtypes as direction | never | M06, M17, M23 | E6 0/42; E16 B.1, B.9 |
| Reach prior (RESEARCH cell or p₀) with OE50 level learner | keep | M17, M21 | E3 B.6; E17 T2, R10.4 |
| Approaching = pPrior ≥ 0.5 | keep ARCH's rule | M17 | LD1 Q2 (5 of 6 even odds at H = 60); LD3 (no clear winner beyond H = 20) |
| DOL-P2 estimand | restate as the realised rate at the threshold before the test runs (architect's decision) | — (Phase 6) | LD3 S3 (6 of 6) |
| Rank = distance order; selection memory (R-15 to R-23, R-62) | keep | M17 | DOL §8; ARCH rulings |
| Draw Score as K2 rank, "(rank)" visible | keep | M17, M25 | DOL §9; ARCH §7.1 |
| VP-D1 / AC-15 | run; report it as a geometry conformance check | — (Phase 6) | T6 D derivation |
| No expiry; disclosure of history dependence; age-cap input off | keep | M04, M24, M25 | E6 B.6; ARCH R-67, R-69, R-94 |
| Internal p = 3 pivots as candidates | not in v1 | M03 | DOL AI-15 |
| Opposing-FVG weight | readout only, weight 0 | M17 | E3 H4b BTC-only; VP RT-3 |
| "Hunted", "magnet", "pull" wording | never | M26 lint | L5 |

---

## Disagreements

The architecture governs the engine. Rows 1-6 are new in this document; rows 7-13 repeat KB07 §11 and KB08 §9 only by
reference, so that one register lists every conflict in this role's scope.

| # | Topic | Reading A | Reading B | Governs | Note |
|---|---|---|---|---|---|
| D1 | Equal highs/lows | ICT "relative equal highs" and atlas 03 F05: a pair within tolerance is one cluster whichever print is higher (RH = true, lineage) | Engine: only an inside or exact later print merges; a later print beyond the pool sweeps it first and becomes a fresh pool [DOL §3.3] | Engine (DOL §3.3) | LD2: 39.4% of pairs differ. LIQ-E3 results apply to the engine's definition only |
| D2 | DOL-P2 estimand | DOL §14: compare the realised reach rate of flagged candidates; adopt E6 only if closer to 0.5 at both H | This document: the flagged-set rate picks the larger threshold by construction; compare the realised rate at each threshold instead | DOL §14 until the architect rules | LD3 S3 holds 6 of 6; a proposal, not a change |
| D3 | Approaching law | E6: d50 = 0.33·H^0.57, √H rejected on H ≤ 20 | ARCH: pPrior ≥ 0.5, i.e. 0.42156·√H under p₀ | ARCH (R-17) | LD1: E6 better at H ≤ 20; beyond it mixed; at H = 60 about even odds for both [DOL AI-11] |
| D4 | The H = 60 evidence | ARCH RT_math residual concern 5 (on DOL AI-11): E3 B.7 5m (3.40 vs 3.27) sides with E6 | LD1: no series' d50 CI separates the forms (five contain both; NQL 1h's lies above both); the point estimates lean to E6 on NQL 5m, NQL 1h and BTC 1h and to p₀ on ES 5m, GC 5m and BTC 15m | ARCH (no rule depends on it) | E3 B.7's sign is matched by NQL 5m's point estimate but not by ES 5m or GC 5m; the difference is within noise on every series |
| D5 | Role of the analytic prior | atlas 03 R10.5 item 7: the analytic surface is misspecified at short H and should be a fallback only | Engine: p₀ is the prior on every chart outside the RESEARCH cell (EQIDX/ENERGY futures, TF ≤ 15m, H = 60), i.e. most charts [ARCH §8.2] | ARCH | LD1: p₀'s boundary is about even odds at H = 60 but slightly too far at H = 5 (0.449-0.492); OE50 corrects displayed levels, not Approaching |
| D6 | What VP-D1 shows | VALIDATION_PLAN: claim 1, "the Draw Score ranks targets by how easily they are reached" | This document: on NONE charts DS is a distance percentile, so VP-D1 tests geometry and cannot speak to liquidity | VALIDATION_PLAN (the test stays) | reporting wording only |
| D7 | Draw Score definition | atlas 03 F22: DS = 100·min(1, ER/ER*), ER = d^γ·p̃ | DOL §9: temporal percentile of the logit prior | DOL §9 | KB07 §11 row 3; γ objective is RT-4 |
| D8 | Staleness | study: academic_sr: stale pools reached 8-14 pp less | no stale penalty; expiry is a resource rule (C-20) | ARCH (C-20) | not hour-matched; KB07 §11 row 10; consequence is T7 |
| D9 | Lifecycle states | atlas 03 F18: 10 states | DOL §5: 14 states; the 10 names are aliases | DOL §5 | KB07 §11 row 1 (C-15) |
| D10 | Merge tolerance | atlas 03 F14: tol from Ã = √(ATR14·medTR20), span 2·tol | 0.10·A at creation; region span 0.75·A | DOL §3.3, §4 | neither calibrated; DOL-P1; KB07 §11 row 2 |
| D11 | Opposing-FVG weight | atlas 03 F23: −0.10 logit per zone, crypto ≥ 1H | readout, weight 0; crypto term not built | DOL §7.3 | KB07 §11 row 5; RT-3 |
| D12 | Internal pivots | atlas 03 F09: p = 3 points are pool sources; spec ∞7.1 lists internal swings | not candidates in v1 | ARCH §8.1, DOL AI-15 | KB07 §11 row 12 |
| D13 | "Draw on liquidity" as bias | ICT: the draw is a directional expectation (daily bias, IRL → ERL) [KB08 §7] | Engine: "the nearer liquidity is above/below", categorical, never a forecast [DOL §8.4] | DOL §8.4 | E3 H1b 49.4-53.0% toward-nearest travel |

---

## What remains unknown

| # | Unknown | Why it matters | What would settle it |
|---|---|---|---|
| U1 | Whether pools differ from arbitrary levels on fresh data | E17 R10.4 is descriptive and was run after TEST; every user-facing claim rests on "pools are geometry" | a pre-registered GENERIC benchmark on fresh windows (not in VALIDATION_PLAN) |
| U2 | The EQ effect, and under which definition | the first bit expected to earn weight; studies conflict | LIQ-E3 (RT-2) with the definition stated; optional lineage arm (T3 I) |
| U3 | Whether "levels hold slightly" is one effect (E7 Q1, E6 under 1 ATR, E17 15m) | it is the only consistent non-geometric sign in the evidence | one pre-registered test across those three readings, per market against its own null [KB07 §13 Q4] |
| U4 | The Approaching law beyond H = 20 on CME; DOL-P1, P2, P4 and P5 have no VALIDATION_PLAN row (P3 is S10 acceptance) | a pre-registration without an owner does not run | add rows to VALIDATION_PLAN §3; restate DOL-P2's estimand (D2) |
| U5 | Target behaviour with long histories (levels older than about 2,000 bars) | no expiry plus untested ageing; R-69 discloses but does not measure | an ageing test on 5,000-40,000-bar histories with hour matching [KB07 §13 Q7] |
| U6 | Whether stops rest beyond swing extremes | the mechanism in every liquidity narrative | order-level data (not available on the chart) [KB07 §13 Q8] |
| U7 | Per-type effects below about 6.5-8.7 pp (5m/15m) or 8.1-13.2 pp (60m) | E8 cannot exclude them | a pooled, pre-registered type test with more power [E8 R10.5 #4] |
| U8 | Zone lifecycle (partial consumption, CE delivery) | E6 calibrated point levels only | an E6-style calibration on zones [KB07 §13 Q6] |
| U9 | Knife-edge reaction cells (15m WP continuation; 5m age-0 reclaim excess) | either could become the first replicated reaction effect | replication on new data [KB07 §13 Q5] |
| U10 | Whether DS helps a user more than the distance in ATR itself | DS adds a rank over 500 bars, not information about the level | a UX study; not a statistical test |

---

## Checks run

All three are exploratory knowledge-base checks. None is a pre-registered Phase 6 test, and none changes an engine
decision by itself. Each file carries its decision rule, frozen before its first output, in its header.

| Check | Command (from the repository root) | Output | Runtime |
|---|---|---|---|
| LD1 reach boundary | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld1_reach_boundary.py` | `checks/ld1_reach_boundary.out.txt`: Part A constants; Part B d50(H) per series; Q1 mixed (3 / 2 / 1); Q2 about even odds (5 of 6) | 8.2 s |
| LD2 relative-equal pairs | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld2_relative_equal.py` | `checks/ld2_relative_equal.out.txt`: S1 material (6 of 6); S2 minor (2 of 6) | 3.1 s |
| LD3 DOL-P2 estimand | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld3_p2_estimand.py` | `checks/ld3_p2_estimand.out.txt`: S3 holds (6 of 6); boundary-band comparison per H | 6.3 s |

- **Data:** NQL 5m, NQL 1h, ES 5m, GC 5m (raw, the loader's defaults) and BTC 1h, BTC 15m (2020-01-01 to 2025-12-31),
  through `apex/validation/python/apexdata.py`; the same six series as agent 02's MS1.
- **Data touch:** these windows include BTC rows after 2025-01-07 and the CME windows, all already marked FITTED in
  `apex/APEX_TESTS/phase6/DATA_TOUCH.md`. The audit's scan roots do not include `APEX_KNOWLEDGE_BASE`; its owner may
  add these checks.
- **Limits:** chart-swing pools only (no registry, session, HTF or FVG sources; no 40-candidate cap; no merge in LD1
  and LD3); contract rolls left in; LD3 uses six series, not DOL-P2's CME 5m/15m/1h set, because it tests a property
  of the estimand.
- The closer-to-0.5 counts quoted for LD1 in T5 E are read from LD3's boundary band (±0.10 ATR); a hand tabulation of
  LD1's isotonic values gives the same split (E6 closer at H = 20 on 5 of 6; 3-3 at H = 120). That tabulation was not
  kept as a file.

---

## Sources

**Institutional research [INST]**
- Osler, C. L. (2000). Support for resistance: technical analysis and intraday exchange rates. *Economic Policy
  Review* (Federal Reserve Bank of New York) 6(2), July 2000, 53-68. [publisher-verified 2026-12-17: the New York
  Fed's article page and full text, and its Fed in Print record; bounce frequencies 60.8% at published levels vs
  56.2% at arbitrary levels (text and Table 8), 10,000 arbitrary level sets, six firms, 1996-98]

**Peer-reviewed [PR]**
- Osler, C. L. (2003). Currency orders and exchange rate dynamics: an explanation for the predictive success of
  technical analysis. *Journal of Finance* 58(5), 1791-1819. [search-verified here]
- Osler, C. L. (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and
  Finance* 24(2), 219-241. [search-verified here]
- Kavajecz, K. A. & Odders-White, E. R. (2004). Technical analysis and liquidity provision. *Review of Financial
  Studies* 17(4), 1043-1071. [search-verified here]

**Educational [EDU]**
- Karatzas, I. & Shreve, S. E. (1991). *Brownian Motion and Stochastic Calculus*, 2nd ed. Graduate Texts in
  Mathematics 113, Springer (the reflection principle). [search-verified here]

**Official documentation [DOC]**
- Pine Script v6 reference: `array.binary_search_rightmost` / `binary_search_leftmost` behaviour [as recorded in DOL
  §9, docs mirror `Functions.md`]; history depth by plan and first-bar alignment by timeframe [as recorded in ARCH
  R-69 and atlas 14 FM9].

**Practitioner hypotheses [PH]**
- ICT/SMC liquidity vocabulary: buy-side and sell-side liquidity, relative equal highs and lows, inducement, internal
  and external range liquidity, turtle soup, Judas swing, the draw on liquidity as a daily bias [KB08 §7; atlas 05].
  These are definitions and claims to test, never facts.

**Internal evidence (experiments, rulings, specifications, knowledge base)**
- Experiments: E3 (`E3_dol_hypotheses.md`: B.0, B.6, B.7, H1a, H1b, H2, H4b, H6, R10.2, R10.4); E6
  (`E6_sweep_lifecycle.md`: summary 1-5, B.5, B.6, B.7, D.1, Part E, R10); E7 (`E7_structure_rules.md`: B0 item 1,
  R10); E8 (P1c, R10.5 #4); E9 (0/38, via DOL §7.1); E16 (`E16_setups.md`: B.1, B.9, via KB07 §6); E17
  (`E17_horizons_targets.md`: T2, R10.4).
- Architecture and specifications: ARCH §3.1, §7.1, §8, §10.6, §20.2 R-4, R-15 to R-24, R-37, R-53, R-61 to R-63,
  R-67, R-69, R-93 to R-101, RT_math residual concern 5 (on DOL AI-11); DOL §2-§16; VALIDATION_PLAN §3.5-§3.6 (VP-D1, VP-D12, RT-2, RT-3,
  RT-4), AC-15.
- Knowledge base: KB07 §2-§14; KB08 §2, §7, §9; atlas 03 §1.3, §2, F01-F28, R10.5; atlas 05.
- Study lens reports (`dev-notes/study/`): ict_liq (§0 item 8a, §1.2), calib_ml (§B(b)), academic_sr, ict_time (§0),
  x1_behavioral — cited through atlas 03 and KB07 where marked.
- Checks: LD1, LD2, LD3 (`agents/checks/`).
