# 04 Price-action methodologies: ICT, SMC, Wyckoff, auction theory and classical price action, agent synthesis

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.
> `00_LEAD_ARCHITECT_SYNTHESIS.md` §3 lists the rows of this deliverable that R-106 turned into history.

- **Role:** Agent 4, ICT, SMC, Wyckoff and Auction Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-11.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine; its
  evidence ledger (`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`, "LEDGER") records the decision per concept. Where this
  document reads a source differently, the difference is stated in "Disagreements", with the reading that governs.
- **Scope:** methodology definitions, objective implementations, disputed concepts, structural patterns and auction
  theory, for five schools: ICT and its retail derivative SMC; Wyckoff (with the Seiden supply/demand school);
  Auction Market Theory (AMT) with Market Profile and Volume Profile; and classical price action (Dow, support and
  resistance, Brooks, Fibonacci, patterns, Elliott, candlesticks). For each concept: the objectivity verdict, the
  engine's operational definition, the decisive test and the production decision.

**How this relates to the topic documents.** The topic documents carry the detail; this document does not repeat it:
- KB08 `08_ICT_AND_SMC/ICT_AND_SMC.md` (FVG/OB/structure/dealing range/liquidity vocabulary/ICT time, checks I1, I2);
- KB09 `09_WYCKOFF/WYCKOFF.md` (ranges, climaxes, springs, effort vs result, cause and effect, check W1);
- KB07 `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` and the agent-3 synthesis `03_LIQUIDITY_DOL_RESEARCH.md` own pools,
  sweeps, reach and the draw; this document uses them only where a school's vocabulary maps onto them;
- KB05 `05_AUCTION_THEORY/AUCTION_THEORY.md` (check A1), KB06 `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` (check S1)
  and KB10 `10_PRICE_ACTION/PRICE_ACTION.md` (check P1) were written in parallel and committed while this document was
  being finished. KB05 is cited by section. Structure (T2) and classical price action (T10) were drafted from the
  atlas and the experiments directly; KB06 §0, §18 and KB10 §0, §14 were then read against §14-§15 below and agree
  with every decision here (leftmost-wins pivots, the close-rule break, zero direction weight for structure,
  projections and setups, E16's 58 dropped cells);
- the atlas in `apex/MARKET_KNOWLEDGE_BASE/`: `00_METHODOLOGY_OBJECTIVITY_MATRIX.md` (objectivity codes, shared
  nulls N1-N10, conflicts K1-K15, combination rules R1-R10, equivalence families F1-F18, recommendations MTH-1…19),
  `04_market_structure.md`, `05_ict_smc.md`, `06_wyckoff.md`, `07_auction_market_theory.md`;
- the experiments in `apex/research/experiments/` (E2 results in
  `apex/validation/python/experiments/E2_signals/out/summary.md`; E3, E6, E7, E8, E10, E16) and the study lens
  reports in `dev-notes/study/*.final.md`.

This document adds four things:
1. the cross-school reading only this role can give: one concept register for all five schools (§1), the reduction
   of every school's predictive claim to three claim forms and their nulls, and a pass tally across experiments (§0);
2. one new check (PM1), run and reported with its command (§13): it measures, on three datasets, which of the five
   dealing-range choices of spec §6.3 makes a premium/discount number an honest probability;
3. one register of conflicts between these sources and the engine (§15);
4. a decision table that ties each item to a module (§14).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact |
| Number types **K1-K4, R** | ARCH §7.1: K1 heuristic score; K2 rank; K3 uncalibrated or research-calibrated model estimate; K4 calibrated probability after the gate; R realised rate with n and an interval |
| Source class | [PR] peer-reviewed; [PRE] preprint; [DOC] official documentation; [EDU] educational; [PH] practitioner hypothesis; [INST] research published by an official institution in its own series (here the Federal Reserve Bank of New York's *Economic Policy Review*). Not an academic refereed journal, so not [PR]; how the institution reviews its articles was not checked. Added by the X13 label audit, 2026-12-17. |
| Verification | *study-verified* or *search-verified KBnn* (checked by that document, cited from it); *as recorded* (cited by an internal document, not re-checked); *unverified*. No web search was run for this document |
| Objectivity code | Atlas 00 §3: **O** exact rule once one variant is frozen; **P** computable only as a proxy or with an arbitrary choice; **S** subjective or unfalsifiable; **E** a definition or mechanism, not a forecast claim |
| Family | Atlas 00 §6.2 equivalence family F1-F18: names that measure one quantity count once (rules R4, R5) |
| Tags | [E7 Q2] experiment section; [E7 R10] red-team section; [atlas 00 §3.1]; [KB08 §6]; [LEDGER row 32]; [ARCH R-80] ruling in ARCH §20.2; [MATH F-34]; [study: price_action §0.1]; [I1-chk], [I2-chk], [W1-chk], [A1-chk] checks of KB08, KB09, KB05; **[PM1]** the check run for this document |
| pos, W, τ | pos = (C − L)/(H − L) in a range [L, H]; W = (H − L)/A in ATR14 units; τ = σ₁²·H/W² with σ₁ = 0.625·A per bar [MATH F-28, F-34]; H = horizon in bars |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | About half of the five schools' objects are exact candle rules once one variant is frozen (FVG, OB, BOS/CHoCH, MSS, sessions, range box, spring given a box, IB, POC given a profile, pivots, Fibonacci given a leg). Ranking doctrines, phases, "obvious" liquidity, aggressor intent, the composite operator and "smart money" are S or L5 and untestable on OHLCV [atlas 00 §3.1-§3.7] | L3 (definitions) / L5 (intent) | One frozen variant per concept (rule R9); school names are labels on one object (R4); intent words never appear in labels or alerts (R10; LEDGER rows 86-88, 120); M26 lints for them |
| 2 | Every predictive claim of every school reduces to one of three forms, each with a shared null: **reach** ("a magnet": null N1, distance-matched random level), **race or reaction** ("which side first", "holds or rejects": N2/MATH F-34 and the sign-flip or mirror null N10), and **tradeability** ("a setup": matched random entry and costs N7) [atlas 00 §2] | L4 (framework) | Every school feature starts at weight 0 inside one direction model (R1/MTH-2); M21 never learns feature lift [ARCH §10.6] |
| 3 | Across the pre-registered tests, school-derived claims pass at or below chance: E2 0 of 64 variant-dataset tests pass (0 raw p < 0.05 vs about 3.2 expected) [E2 summary]; E7 6 of 39 pass, of which 4 are real and small, 1 asset-specific, 1 a geometry artefact [E7 B0]; E16 0 of 59 setup cells qualify as BUY/SELL or positive context [E16 headline]; E3 H1-H6 fail [atlas 00 §5]; E10's profile hypotheses H3.1-H3.2 fail [E10] | L2 (OOS measurement) | No school-derived signal is emitted; M23 defaults to NEUTRAL; M19 emits setup-family tags only, never BUY/SELL [ARCH §3.1 rows 19, 23] |
| 4 | Market structure (BOS, CHoCH, MSS, protected/weak, HH/HL) gives no direction: BOS/CHoCH 0/10 follow-through, MSS 49.4% (n 4,032), the structure state's 20-bar hit rate is 2.1-3.7 pp **below** the drift baseline [E7 Q2, Q6, S10]. The close rule beats the wick rule only on stability: 21-23 pp fewer false breaks, 36-59% fewer flips [E7 Q2] | L2 (null) | M03 close-rule labels, structure state weight 0, shown as "structure state, not a forecast" [LEDGER rows 23-27, 34] |
| 5 | Imbalances and blocks are not magnets and do not react: FVG reach +1.15 pp [−0.79, +3.12] (1h OOS, n 19,519) and −1.62 pp [−3.26, −0.11] (5m OOS) against a random level at the same distance [E3 H4a]; first touch wins the gap-direction race 50.0-52.3%; iFVG retests hold 49.1-50.2%; order blocks −1.8 to +2.4 pp; breakers are reached 5-9 pp *less* than random [KB08 §0 rows 2-4] | L2 | M07 keeps the FVG record as a zero-weight candidate (CORE, LEDGER 77); OB and breaker OPTIONAL-OFF; quality is a display gate only |
| 6 | Premium/discount is a **location**, not a direction: 0/5 OOS for direction [E7 Q5]. It equals the zero-drift probability that the top is hit first only for an unbounded horizon. **[PM1]** on NQ 1h, NQ 5m and BTC 1h, five range choices, H = 20 and 60: the mean outcome matches the mean pos in all 30 cells (|CITL| ≤ 0.013), but pos is too timid: its calibration slope is above 1 in 29 of 30 cells (up to 1.22) and its interval excludes 1 in 24; the F-34 decided value has slopes 0.92-1.03. Pivot ranges contain the close on only 62-70% of bars | L2 (measured) + L4 (F-34) | P/D display only (LEDGER row 32), labelled as location; any probability shown is F-34's three-outcome race (M18's first-touch tilt already uses it [ARCH R-80]) |
| 7 | Sweep, stop run, turtle soup, Judas swing, spring, upthrust, failed breakout, look-above-and-fail and the failed auction are **one event** (probe and reclaim; family F5): 92-94% of upthrust events are failed breakouts and 63-64% of ICT sweeps are failed 20-bar breakouts [atlas 00 §6.1]. None carries direction beyond geometry: post-sweep race 0.497-0.510; spring excess +0.7 ± 3.2 pp (n 209); 0 of 42 sweep-subtype tests [atlas 00 K2; KB09 §0] | L3 (event) / L2 (null) | M06 lifecycle states and labels; destination and reaction are separate processes (R3); no school name adds weight |
| 8 | ICT time doctrines add nothing beyond the volatility clock except one variance window at the US cash open (+10.6 to +14.3 pp each year 2023-25, holdout +13.4 [+2.8, +24.0]; variance ratio ≈ 1, not a drive). Macros +0.58 ± 0.48 pp, Silver Bullet +0.19 ± 0.61, midnight open +0.27 ± 1.14, AMD no information beyond the trend regime [KB08 §0 row 9] | L2 | M12 exact sessions in home time zones (CORE, LEDGER 122-123); killzone affinity, AMD, macros EXCLUDE (LEDGER 88, 124); clock term OFF [ARCH A-8] |
| 9 | Wyckoff's computable parts (box, climax, spring, SOS) carry no direction beyond geometry; phases and the composite operator are S/L5. The only effect is a price-only selling climax on CME 5m (+6.6 ± 2.5 pp, n 359), almost all overnight, from one 3-month in-sample block, and a mechanised version regressed from +0.156 R to −0.051 R out of sample [KB09 §0] | L2 (null) + L4 | Not built (LEDGER 120 EXCLUDE); the NR7 range box is M03's (CONTEXT-ONLY, LEDGER 33); "Range H / Range L" names OPTIONAL-OFF |
| 10 | AMT and profile *definitions* are computable from bars, its *mechanism* claims are not (aggressor side and volume-at-price allocation are not in OHLCV) [atlas 07 §1.2]. Profile levels are reached at distance-matched rates (naked POC −0.6 pp [−4.5, +3.1], n 330, OOS); LVN "fast travel" fails (−0.9 pp [−9.1, +6.6]; secondary statistic opposite sign) [E10 H3.1-H3.2]; day types equal a sign-flip null [A1-chk]; the 80% rule and value migration carry nothing [KB05 §0] | L3 (definitions) / L2 (null) | M11 OPTIONAL-OFF: a session profile labelled "estimate", context row only, no targets, no path cost [ARCH §3.1 row 11; LEDGER 114-116] |
| 11 | Classical price action: S/R memory is real but small (Osler 2000: 60.8% vs 56.2% for placebo levels, FX 1996-98; ≤ 3 pp and only at 1m in bars); Fibonacci ratios are no more special than placebo ratios (bump 0.85-1.11 vs 0.85-1.23, about 39,000 legs); AB=CD is a coin flip; Brooks's headline numbers are geometry; one magnet survives, the prior value centre (prior RTH close +3.4 ± 1.3 pp, n 968; settlement +3.45 pp, z 3.7) [atlas 00 §3.7; study: classic_levels §0.3] | L2 | Pivots and pools as geometry (CORE); Fibonacci, harmonics, Elliott, candlesticks not built; prior-value target not in ARCH (RESEARCH, §16) |
| 12 | The schools mostly measure the same few quantities under different names: P/D correlates 0.86-0.89 with RSI and 0.88-0.90 with (C − EMA20)/ATR; 77-87% of displacement bars are strong trend bars; 64-71% of live order blocks overlap pools [atlas 00 §6.1-§6.2]. Stacking them is double counting | L2 | Confluence counts distinct evidence *types*, not names (R4, R5, MTH-1, MTH-6); M05 merges one price region; no school vote exists |

**The cross-school reading (what only this role can add).**

- **A. Three claim forms, one answer.** Stripped of vocabulary, the five schools make three kinds of forecast
  claims. *Reach* claims (FVG/OB/POC/naked POC/Fibonacci/measured-move "magnets", "draw on liquidity") all reduce to
  the touch probability of a level at distance d, and every one is reached at the rate of a random level at the same
  distance (N1). *Race and reaction* claims (premium sells, discount buys, a sweep reverses, a spring rallies, a
  failed auction rotates, an OB holds) all reduce to which side of a two-sided race wins, and every one sits on the
  zero-drift race geometry (N2, F-34) or on a sign-flip null. *Tradeability* claims (setups) reduce to a matched
  random entry with the same stop/target geometry, and the gross results equal that entry [E16 B.2]. The engine
  therefore needs the geometry (distance, race, volatility unit, clock), and the schools supply names for objects
  the geometry already tracks.
- **B. The schools disagree with each other on the same state.** Premium (ICT: sell) vs momentum (trend following:
  buy); spring (Wyckoff: buy) vs breakdown (breakout: sell); acceptance (AMT: continue) vs sweep-and-reverse (ICT:
  reverse); low-volume test (Wyckoff) vs volume confirmation (classical) [atlas 00 K1-K5, K8]. Each pair reads one
  observable state in opposite directions, and the evidence supports neither side intraday. The engine's resolution
  is structural, not a vote: one direction model at zero weight, destination separated from reaction, and NEUTRAL
  when readings conflict (R1, R3, R6).
- **C. Where an effect exists, it is not where the school says.** The surviving effects are timescale- and
  asset-specific and often carry the opposite sign: sweeps lean slightly toward *continuation* (+1.5 ± 0.7 pp)
  [study: ict_liq §0.2]; Seiden continuation zones react better than reversal zones by +1.3 to +9.1 pp (the school
  claims the reverse) [atlas 00 §3.3]; breakers are reached *less* than random [KB08 §0]; a low-volume poke is
  re-taken more, the opposite of "a low-volume test holds" [KB09 §0 row 4]; the only value-level pull is toward the
  prior value centre, whatever formula names it [atlas 00 F11].
- **D. The cost of the vocabulary is false confidence.** A display that shows a premium label, an OB box, a CHoCH
  tag and a killzone shading at once shows four names for two quantities (location and volatility timing). The
  engine's labels are reason codes with weight 0, and its only probabilities come from the geometry with the K-type
  shown [ARCH §7.1].

---

## 1. The concept register (spec ∞ §6 seven steps, all five schools)

Spec ∞ §6 requires, for every concept: (1) its authoritative definition, (2) alternatives, (3) a reproducible
operational definition, (4) its inputs, (5) failure conditions, (6) a test of predictive value, (7) removal from
production if it adds nothing. The register below records steps 3, 6 and 7 for every concept in one place; steps 1-2
and 4-5 are in the topic sections (§2-§12) and in KB05/KB07/KB08/KB09. "Code" is atlas 00 §3's objectivity code
(an asterisk marks this document's reading where the atlas gives none). Module numbers follow ARCH §3.1.

| # | Concept (school) | Code | Family | Engine definition (step 3) | Decisive result (step 6) | Decision (step 7) [LEDGER row] · module | Level |
|---|---|---|---|---|---|---|---|
| 1 | BSL/SSL pools, equal highs/lows (ICT, SMC) | O | F3, F4 | M04 pool records; EQH/EQL within 0.10·A [ARCH R-80] | Reached like a random level at the same distance [E3; E17 R10.4]; EQ effect unresolved (+0.29 logit 1H vs null) [atlas 03 F05] | CORE candidates, type weight 0 [36-44] · M04, M05 (owned by agent 3) | L3 |
| 2 | Sweep, stop run, reclaim, acceptance | O | F5 | M06 14-state lifecycle | 0 of 42 subtype tests carry direction [E6]; post-sweep race 0.497-0.510 [atlas 00 K2] | CORE bookkeeping, direction 0 [61-76, 159] · M06 | L3 |
| 3 | Inducement (SMC, ICT) | P | F5 | none (only the L3 fact "internal pool swept") | −0.23 logit (5m) vs +0.11 (1H); the v2 density sits at ≥ 2/3 on 86-98% of bars [atlas 00 §3.2] | EXCLUDE [86] | L5 as intent |
| 4 | IRL/ERL (ICT) | P* | F3 | internal bias only | not tested | OPTIONAL-OFF [48] | L3 |
| 5 | Displacement (ICT, SMC) | O (thresholds) | F8 | body ≥ k·A[1], body/range ≥ 0.6 (engine k = 1.2; "strong" k = 2.0) [E7 S12] | engine rule +0.13 ATR (fail); k = 2.0 +0.47 ATR BTC-only, size-matched +0.11 [−0.24, +0.51] [E7 Q3, C2] | CONTEXT-ONLY attribute [28] · M03, M07 | L3 |
| 6 | FVG, CE, liquidity void (ICT) | O | F2 | 3-bar gap ≥ k·A with bounds, CE, formation A, mitigation 0-3, void merge [ARCH §3.1 row 7; R-12] | reach +1.15 pp [−0.79, +3.12] (1h OOS), −1.62 [−3.26, −0.11] (5m OOS) [E3 H4a] | CORE record, weight 0 [45, 77, 79, 80] · M07 → M04 | L3 |
| 7 | FVG quality (ICT practice) | P* | F2 | MATH F-11b q ≥ 0.45 display gate [ARCH R-10] | quality never helps; on CME 1H the gaps the v2 filter rejects beat baseline by +7.0 pp [KB08 §0 row 2] | CONTEXT-ONLY clutter filter [78] · M07, M25 | L4 |
| 8 | iFVG (ICT) | O | F2 | strict close beyond the far edge; dropped on close back, > 2 closes inside or age 500 [ARCH R-12] | first retest holds 49.1-50.2% (n 25,244) [LEDGER 81] | OPTIONAL-OFF (ON in the Classic preset) [81] · M07, M25 | L3 |
| 9 | Opposing FVG as path barrier | O | F2 | reason code | OOS ΔBrier +0.58 [−3.42, +4.51] [LEDGER 85] | CONTEXT-ONLY [85] | L4 |
| 10 | Order block (ICT; SMC variant) | O (variant) | F1 | last opposing candle before a BOS | reach −1.8 to +2.4 pp vs random [study: ict_pd §0.3] | OPTIONAL-OFF, label without "institutional" [47, 82] · M07 | L3 |
| 11 | Breaker block (ICT) | O (variant) | F1 | OB after failure | reached 5-9 pp *less* than random (BTC −7.5, z −4.4); the v2 rule reproduces 11-24% of template breakers [KB08 §0 row 4] | OPTIONAL-OFF; definition RESEARCH [83] · M07 | L3 |
| 12 | Mitigation, rejection, propulsion blocks; BPR (ICT) | P / O | F1, F2 | none | not tested as objects | EXCLUDE (CE kept as attribute) [84] | L3 |
| 13 | Seiden supply/demand zones | O (thresholds) | F1 | folded into the one region object | 10,019 zones: proximal edge at random-level rates (−0.7 to +3.0 pp); continuation zones react better, opposite to the claim [atlas 00 §3.3] | no separate object or weight (R4) · M05 | L3 |
| 14 | Pivots, swing highs/lows (all) | O | F3 | fractal p = 3 internal, p = 5 swing, leftmost-wins [ARCH §3.1 row 3] | fractal levels traded through 2.1-2.4 pp less than random within 10 bars, carried by BTC [E7 B0, R10] | CORE geometry [20]; hold offset OPTIONAL-OFF [21] · M03 | L3 |
| 15 | HH/HL/LH/LL (Dow, SMC) | O | F14 | labels from alternating swings | with-trend legs overshoot +2.6 pp vs null (n 13,823), weak [atlas 04 §2] | CONTEXT-ONLY labels [30] · M03 | L3 |
| 16 | BOS, CHoCH (SMC) | O | F6 | close beyond the protected reference [E7 S6] | 0/10 follow-through [E7 Q2] | CONTEXT-ONLY [23]; wick rule EXCLUDE [24] · M03 | L3 |
| 17 | MSS (ICT) | O | F5 + F6 | raid, then a strict close through the latest internal p = 3 swing of the other side within 8 bars [ARCH R-80] | 49.4% follow-through (n 4,032) [E7 S10] | OPTIONAL-OFF reason code [26] · M03 | L3 |
| 18 | Internal vs external structure, bias state (SMC) | O | F14 | S(5) state s_str ∈ {−1, 0, +1} | hit rate 2.1-3.7 pp below drift; swing CHoCH +2.0 pp [−1.6, +5.3] (n 834) [E7 Q6, A11.3] | CONTEXT-ONLY "not a forecast" [25] · M03, M18 | L4 |
| 19 | Protected/weak extremes, dealing range (ICT, SMC) | O / P (range choice) | F3, F7 | [protected, weak] | weak-first race calibrated 65.3% vs 65.8% (n 12,148) [study: ict_struct B2] | CORE geometry [31] · M03, M17 | L3 |
| 20 | Failed breakout (Brooks, ICT, AMT) | O | F5 | strict re-close within 5 bars on I(3) breaks [ARCH R-80] | fails more than extends +4.5 to +7.6 pp, BTC only OOS [E7 S8] | CONTEXT-ONLY label [27] · M03 | L3 |
| 21 | Structural quality score (spec §5.4) | S* (weights) | — | none | STRUCTURE group contributes on 0-1 of 12 datasets [LEDGER 29] | EXCLUDE as a score [29] | L4 |
| 22 | Structure direction vote | — | F14 | none | first side right 47.4-52.7% on 8 markets; D-first selection loses 3.8-8.3 pp [LEDGER 34] | EXCLUDE [34] | L4 |
| 23 | Premium/discount/equilibrium (ICT) | P (range choice) | F7 | pos in [protected, weak] | 0/5 OOS for direction [E7 Q5]; [PM1] location, not a probability below τ ≈ 0.4 | CONTEXT-ONLY display [32] · M03, M25 | L4 |
| 24 | OTE, Fibonacci retracement (ICT, classical) | P | F7 | none (CE is the only zone level) | ratio bumps 0.85-1.11 vs placebo 0.85-1.23 (≈ 39,000 legs) [study: price_action §0.1] | EXCLUDE [84]; Fibonacci not built | L4 |
| 25 | IPDA 20/40/60 ranges (ICT) | O | F14 | none | S14 +0.17 n.s. [E7]; "premium momentum" +15.2 pp is +8.4 pp (z 2.1) under the F-34 null [I2-chk] | names OPTIONAL-OFF [49] | L4 |
| 26 | Killzones, sessions, macros, Silver Bullet, midnight open (ICT) | O | F10 | M12 exact sessions in home IANA zones | session take rates within ±3 pp of a clock-matched null; macros +0.58 ± 0.48 pp [KB08 §8] | sessions CORE [122-123]; affinity EXCLUDE [124]; opens OPTIONAL-OFF [51] · M12 | L3 |
| 27 | AMD / Power of 3 / Judas swing (ICT) | P | F10 + F5 | none | AMD 46.9% (N 484) [atlas 00 §5]; no information beyond the trend regime (Taylor 2026 [PRE]) | EXCLUDE [88] | L5 |
| 28 | US cash-open window | O | F10 | label "open volatility window" | +10.6 to +14.3 pp vs clock-only null each year; variance ratio ≈ 1 [LEDGER 126] | CONTEXT-ONLY [126] · M12 | L3 |
| 29 | Trading range box (Wyckoff, classical) | O (variant) | F12, F3 | NR7 seed, 10-bar box, 7-bar hysteresis, 100-bar life [E7 S15; ARCH R-80] | breaks with the prior trend 63.1% vs 67.8% geometric null [E7 Q4] | CONTEXT-ONLY [33] · M03 | L3 |
| 30 | SC/BC climax, AR, ST (Wyckoff) | O | F8 | none | CME 5m +6.6 ± 2.5 pp (n 359), one 3-month block; gone on 1H; continuation on BTC 1H [KB09 §0 row 3] | not built (RESEARCH per KB09) | L2 |
| 31 | Spring, UTAD, shakeout (Wyckoff) | O (given the box) | F5 | M06 events on range-edge pools | +0.7 ± 3.2 pp (n 209), +1.8 ± 2.7 (n 301), BTC +2.2 ± 4.0 (n 137); equivalence needs n ≈ 2,100-2,400 [KB09 §0; W1-chk] | EXCLUDE as names [120] · M06 | L3 |
| 32 | SOS/SOW, LPS/BUEC (Wyckoff) | O | F6 | M03 break events | mixed signs ≤ 2 SE; retest of a broken level −0.132 R (dev), −0.116 R (test) vs random entry [KB09 §0 rows 6-7] | EXCLUDE [120] | L3 |
| 33 | Effort vs result, VSA, low-volume test (Wyckoff) | P | F15 | none | E10 H1.1-H1.3 fail; H1.4 failed its hold-out (−1.4 pp [−6.0, +3.2]) [KB09 §0 row 4] | EXCLUDE [110] | L2 |
| 34 | Phases A-E, accumulation/distribution, composite operator (Wyckoff) | S | — | none | not testable on OHLCV | EXCLUDE [120] | L5 |
| 35 | P&F count, measured move (Wyckoff, classical) | P | F18 | none | measured move first 0.571 vs geometry 0.565; no published P&F test [KB09 §0 row 6] | EXCLUDE | L4 |
| 36 | Balance/imbalance, initiative/responsive (AMT) | P | F12 | balance name = M16 regime label | aggressor side unobservable [atlas 07 §1.2] | order-flow wording EXCLUDE; regime label CONTEXT · M16 | L5 as intent |
| 37 | Acceptance/rejection (AMT) | O (N closes or time) | F6, F5 | M06 accepted state | CME −4.3 pp, BTC +2.3 pp: the sign flips by asset [atlas 00 K4] | lifecycle state only · M06 | L3 |
| 38 | Failed auction, 80% rule (AMT) | O | F5 | none | 80% rule 9/36 and 9/32 vs base rates 28.7 / 27.2%; failed IB extension −8.3 ± 3.6 pp; setup RG_VAROT hit 11.4% [KB05 §0 row 5] | EXCLUDE [116] | L2 |
| 39 | Value migration (AMT) | O | F14 | none | χ² 1.05 (migration), n 1,273 sessions [KB05 §0 row 6] | EXCLUDE as bias | L2 |
| 40 | IB, range extension, day types (AMT, MP) | O (ex post) | F13 | M11 context row (OFF) | day types equal a sign-flip null (trend days 12.9% vs 12.9%; IB broken 97.4% vs 96.5%) [A1-chk] | OPTIONAL-OFF context [116] · M11 | L3 |
| 41 | Open types (AMT) | O (rules arbitrary) | F10, F13 | none | open-drive +6.2 ± 2.2 pp (n 134, Bonferroni p 0.072), not replicated on CME-R (−5.4 ± 7.0, n 28) [KB05 §0 row 7] | RESEARCH | L2 |
| 42 | Poor highs/lows, single prints (AMT, MP) | P | F4, F2 | none | poor extremes +1.0 pp [−2.8, +4.8] [atlas 00 §3.4] | not built | L3 |
| 43 | TPO / volume POC, value area (MP, VP) | O given the profile; P from bars | F11 | M11 "estimate" from intrabars | naked POC −0.6 pp [−4.5, +3.1] (n 330, OOS); VAH −2.7, VAL +1.6, both CIs include 0 [E10 H3.1] | OPTIONAL-OFF, never targets [114] · M11 | L2 |
| 44 | HVN/LVN path cost (VP) | P | F2 | none | E10 H3.2 −0.9 pp [−9.1, +6.6], secondary −4.6 [−8.1, −1.2] (opposite sign) | EXCLUDE path cost; LVN display OPTIONAL-OFF [115] | L2 |
| 45 | Profile shapes (MP) | P | — | none | −2.4 / −1.9 pp [atlas 00 §3.5] | EXCLUDE | L2 |
| 46 | Support/resistance from extremes (classical) | O | F3 | through the pool object | Osler 2000: 60.8% vs 56.2% (FX); at bar resolution ≤ 3 pp and only at 1m [atlas 00 §3.7] | via M04 pools, weight 0 | L2 |
| 47 | Prior value centre: prior RTH close, settlement, pivot point, prior-day mid (classical, AMT) | O | F11 | not in ARCH | prior RTH close +3.4 ± 1.3 pp (n 968); settlement +3.45 pp (z 3.7); placebo levels near PP pull the same [atlas 00 §3.7, F11] | RESEARCH (gap, §16) | L2 |
| 48 | AB=CD, harmonics, measured moves (classical) | P | F18 | none | P(CD ≥ AB) 0.490 / 0.498 / 0.496 vs null 0.491 / 0.498 / 0.492 [atlas 00 §3.7] | not built (MTH-18) | L2 |
| 49 | Brooks bar types, Always-In (classical) | P (thresholds) | F8, F14 | volatility events only | Always-In +0.2 ± 0.5 pp (n 10,169); "60% measured move" = geometry 0.66 [atlas 00 §3.7] | not built; F8 via M09 | L2 |
| 50 | Close-based breakouts (classical, Brooks) | O | F6 | M03 break + failed-break label | back inside within 5 bars 53-62% vs 48-53% null [atlas 00 §3.7] | CONTEXT-ONLY [27] · M03 | L3 |
| 51 | Chart patterns, Elliott, candlesticks (classical) | O / S / O | — | none | patterns change the conditional distribution but are not stand-alone profitable (Lo, Mamaysky & Wang 2000); Elliott has no controlled test; candlesticks untested by the team [atlas 00 §3.7] | not built (MTH-18) | L4 |
| 52 | Leg-length overshoot law (directional change) | O | F18 | not in ARCH | θ ≈ 1.05-1.10; derived leg-reach readout 0.151 predicted vs 0.150 observed [atlas 00 §3.7] | RESEARCH (display candidate) | L2 |

---

## 2. T1 · Provenance, objectivity and the test problem

### A. Concept
The five schools describe the same chart in different vocabularies. Each defines objects (gaps, blocks, swings,
ranges, value areas, phases) and attaches three kinds of statement to them: a **definition** (what the object is), a
**forecast** (what price will do next) and a **story** (who did it and why: "smart money", the "composite
operator", "other-timeframe participants", "the algorithm"). Only the first two can be tested; the third is L5 by the
spec's own example list (institutional accumulation, manipulation, inducement, intentional stop hunting, smart-money
positioning: spec ∞ §1.3).

### B. Foundation
- ICT is a set of mentorship videos and posts by one author; SMC is its retail derivative, spread through
  indicator scripts. Neither has a written specification [KB08 §2; Huddleston [PH], as recorded].
- Wyckoff's method comes from a 1930s course; its modern codification is educational [KB09 §2; Pruden 2007 [EDU]].
- AMT and Market Profile come from the exchange's Market Profile work in the 1980s and Dalton's practitioner books
  (Steidlmayer 1985; Dalton 1990 [PH], as recorded in KB05 §2).
- Classical price action spans Dow theory (tested only at long horizons: Brown, Goetzmann & Kumar 1998 [PR]), S/R (Osler
  2000 [INST]: a Federal Reserve Bank research review, not an academic refereed journal; KB07 §14), chart patterns (Lo,
  Mamaysky & Wang 2000 [PR]), and practitioner systems (Brooks; Fibonacci; Elliott; harmonics [PH]).
- The only peer-reviewed mechanism under all of them is the clustering of stop and take-profit orders beyond round
  numbers and recent extremes (Osler 2003, 2005 [PR]; Kavajecz & Odders-White 2004 [PR]) [KB07 §2]. That supports
  the existence of liquidity at swing extremes (an L3/L2 fact), not any school's directional reading of it.

### C. Mechanism
What OHLCV can show: the price path, time, and an unsigned, venue-dependent volume. What it cannot show: who traded,
on which side the aggressor stood, how volume was distributed inside a bar, or what orders rest in the book
[atlas 07 §1.2]. Every school concept therefore splits into an observable core and an unobservable story; the
engine can carry only the core.

### D. Mathematics
Each predictive claim reduces to one of three forms with a shared null [atlas 00 §2]:

| Claim form | Typical school statements | Null | Formula or construction |
|---|---|---|---|
| Reach (magnet) | "price is drawn to the FVG / naked POC / Fibonacci extension / measured move" | N1: a random level at the same ATR distance, matched on clock and volatility | p₀ = 2Φ(−d/(σ₁√H)), σ₁ = 0.625 ATR [MATH F-28]; the analytic touch over-predicts by 4-6 pp at H ≤ 20, so empirical surfaces are used for tests [E17 T2, as recorded in KB08] |
| Race / reaction | "sell premium", "a sweep reverses", "a spring rallies to the other edge", "an OB holds" | N2: the zero-drift two-barrier race; N10: sign-flip, mirror and clock-matched nulls | P_top(T) = x/W − Σₙ 2(−1)ⁿ⁺¹/(nπ)·sin(nπx/W)·exp(−n²π²σ₁²T/(2W²)) [MATH F-34] |
| Tradeability | "this setup works" | a random entry with the same stop/target geometry, after costs (N7) | matched random entries per setup [E16 A]; Holm/BH over the family; DSR/PBO (N8) |

Objectivity is coded O/P/S per concept [atlas 00 §3]; §1 above gives the code for every concept.

### E. Data
CME futures 1h and 1m (NQ, ES, YM, RTY, GC, CL, 6E and others), NQ 1-minute 2022-2025, BTC 1h; no equities,
options or open interest (SPEC_RECONCILIATION, platform truths). Volume is futures exchange volume or a single crypto
venue's volume, so every volume-based school claim is tested on partial data.

### F. Implementation
Freeze one variant per concept (R9/MTH-12); store school names as labels on one deduplicated object (R4/MTH-1);
count distinct evidence types, not names (MTH-6); keep L5 words out of labels, alerts and tooltips (R10/MTH-19).

### G. Reliability
Pass tally of school-derived claims in pre-registered experiments:

| Experiment | What was tested | Tests | Passed | Chance expectation | Reading |
|---|---|---|---|---|---|
| E2 [E2 summary] | 4 candidates (structure momentum, PDH/PDL sweep-and-reclaim with structure confirmation, DOL direction, composite) × FAST/BALANCED × 8 datasets | 64 | 0 PASS (8 weak); 0 raw p < 0.05; no Holm or BH survivor | ≈ 3.2 at 5% | null |
| E7 [E7 B0] | pivots, BOS/CHoCH, displacement, ranges, P/D, structure state | 39 | 6 (4 real and small, 1 asset-specific, 1 geometry artefact) | ≈ 2 | small geometry effects, no direction |
| E16 [E16 headline] | 20 setup types × 3 timeframe families | 59 cells | 0 BUY/SELL, 0 positive context, 1 inverse context; 0 of 59 pass BH in development | ≈ 3 | null; gross ≈ random entry |
| E3 [atlas 00 §5] | DOL/ICT hypotheses H1-H6 | 6 | 0 | — | null |
| E10 [E10 R5] | volume, VWAP and profile hypotheses (H1.1-H1.4, H2.1-H2.3, H3.1-H3.2) | 9 primary | 0 over all 9 (H1.4 passed its own rule, is not significant over the 9 and failed its hold-out) | ≈ 0.5 | null |

The pass counts sit at or below what chance alone would produce, and the few passes are geometric or asset-specific.
This is the strongest single statement this role can make: no school's directional vocabulary carries measurable,
transferable information at the engine's horizons (minutes to a few days). L2.

### H. Failure
- Hindsight re-reading: a discretionary school can re-label an object after the outcome ("not a real OB") (K12).
- Look-ahead in public implementations: the widely used SMC library shifts future bars into its swing detection
  [study: smc_impl §0.1]. A detector bug passed every statistical gate and was caught only by eye [study: skeptic §2.2].
- Forking paths: each free degree (pivot length, range choice, threshold) widens t-statistics by about 30% or more
  [study: skeptic §1.25].
- Unmatched baselines manufacture edges: an unmatched clock baseline produces −6 to −11 pp "effects"; an unmatched
  volatility state ±6-8 pp [KB05 §0 row 10; study: amt_profile §0.8].

### I. Validation
A new school claim enters only as a pre-registered experiment with its N1/N2/N10 null, mirror control, Holm/BH over
its family and a cost model (MTH-11). The engine's marker, mirror and placebo ledgers in M23 provide the causal
track record [ARCH §3.1 row 23; LEDGER 172].

### J. APEX integration
M26 (L5 lint and reason codes), M25 (labels, Classic preset), M23 (ledgers), M21 (never learns feature lift,
ARCH §10.6). No module adds a school-specific weight.

### K. Sources
Atlas 00 §2-§7; KB08 §2; KB09 §2; KB05 §2; Osler (2003) J. Finance [PR], Osler (2005) JIMF [PR],
Kavajecz & Odders-White (2004) RFS [PR] (study-verified, via KB07); Brown, Goetzmann & Kumar (1998) J. Finance [PR]
(as recorded); Lo, Mamaysky & Wang (2000) J. Finance [PR] (as recorded); Huddleston [PH] (unverified, KB08 §12);
Pruden (2007) [EDU] (search-verified KB09); Steidlmayer (1985), Dalton (1990) [PH] (as recorded, KB05).

---

## 3. T2 · Swing detection and market structure (Dow, SMC, ICT)

### A. Concept
A swing high/low (pivot) is a local extreme; HH/HL/LH/LL label the sequence; a **BOS** is a close beyond the
protected reference in the direction of the current state, a **CHoCH** the first such break against it; an **MSS**
is a raid of a swing followed by a break of the swing formed before the run; **internal** and **external** structure
use two pivot lengths; the **protected** extreme is the one whose loss would flip the state, the **weak** extreme the
one expected to be taken; **displacement** is a large directional bar; a **failed break** is a close back through a
level just broken.

### B. Foundation
Dow theory (trend as a sequence of higher highs and higher lows; long-horizon support only, Brown, Goetzmann & Kumar
1998 [PR]); Williams fractals [PH]; SMC and ICT retail definitions [PH] [KB08 §5]. Spec ∞ §5.1-§5.4 asks to compare
pivot methods, BOS variants, CHoCH/MSS and a structural quality score.

### C. Mechanism
Stops cluster beyond recent extremes (Osler 2003, 2005 [PR]), so swings are where liquidity rests and where probes
happen; this is why the engine keeps them as pool sources. Whether a break *continues* depends on the drift, and
under a martingale a break carries no information about what follows. A trend label computed from past swings is a
kernel of past returns, so its persistence equals its window mechanics [atlas 00 K1; E4 §5.5].

### D. Mathematics
Fractal pivot of length p (engine rule, leftmost-wins): bar i is a swing high if Hᵢ > max(H_{i−p..i−1}) and
Hᵢ ≥ max(H_{i+1..i+p}); it is known at bar i + p (lag exactly p). Pine's `ta.pivothigh` breaks ties the other way
(newest equal wins); 12% of pivots on ES 5m and 41% on 6E 1m have an older equal print, so the tie rule is not a
detail [atlas 00 §3.2; LEDGER 20]. Pivot methods compared on 1h data [E7 B1]:

| Method | Lag mean / median / p90 (bars) | Pivots per 100 bars | Same-type repeats | Swing size median (ATR) |
|---|---|---|---|---|
| Fractal p = 2 | 2 / 2 / 2 | 27.9 | 20.6% | 2.06 |
| Fractal p = 3 (engine internal) | 3 / 3 / 3 | 19.9 | 20.8% | 2.52 |
| Fractal p = 5 (engine swing) | 5 / 5 / 5 | 12.8 | 20.6% | 3.25 |
| ATR ZigZag k = 1.5 | 2.4 / 1 / 5.0 | 17.6 | 0.0% | 2.71 |
| ATR ZigZag k = 3 | 8.2 / 6 / 16.8 | 5.2 | 0.2% | 5.22 |

Fractals have a fixed lag and never repaint after confirmation but do not alternate (about a fifth are same-type
repeats); ZigZags alternate by construction but have a variable lag (p90 up to 17 bars) and a provisional last leg;
raw-ATR ZigZag density depends on the session (NQ 1h 7.9 per 100 bars in Asia vs 29.9 in New York) [LEDGER 22].
Developing (unconfirmed) pivots are not pivots: only 20-39% of new local highs become confirmed p-pivots
[atlas 04 §2].

### E. Data
OHLC only; no volume. Ties matter on coarse-tick instruments.

### F. Implementation
M03 per ARCH §3.1 row 3 and R-80: p = 3 internal and p = 5 swing pivots, leftmost-wins; within a bar the break,
raid and fire tests run before the bar's pivot registers; S(5) feeds `bos`, `choch` and the state s_str (weight 0);
I(3) feeds the internal break; a failed break is a strict re-close back through the broken level within 5 engine
bars on I(3) breaks (a close at the level is not a failure); MSS fires within [s, s + 8] on a strict close through
the latest internal swing of the other side; EQH/EQL within 0.10·A_t of the previous same-side swing; the NR7 range
box (§8). The atlas records two defects in the v2 protected/BOS reference rules (defect A: protected rule; defect B:
leg-extreme BOS reference) and asks for their fix and a calibration test STR-X8 [atlas 04 §2, §7].

### G. Reliability
- BOS/CHoCH follow-through: 0/10 pass; close and wick rules carry the same information (paired Δ within
  ±0.04 ATR), and the close rule has 21-23 pp fewer 5-bar false breaks and 36-59% fewer opposite breaks within 10
  bars [E7 Q2; LEDGER 23]. L2.
- Structure state: its 20-bar hit rate is 2.1-3.7 pp *below* the drift baseline, outside the null for all four
  states, negative in 6/6 markets IS and OOS for F3, and on CME alone [E7 Q6, R10]. L2.
- Swing CHoCH +2.0 pp [−1.6, +5.3] (n 834): the study's post-hoc 53.7% hint is not confirmed [E7 A11.3].
- MSS 49.4% (n 4,032) [E7 S10].
- Failed breaks are the modal outcome of a close break (49-58%); they fail more than they extend by +4.5 to +7.6 pp,
  but out of sample only on BTC (CME pool −1.7 to −4.0 pp, inside its band) [E7 S8].
- Displacement: the engine's rule fails (+0.13 ATR); k = 2.0 passes (+0.47 ATR at 20 bars) but is BTC-only and
  mostly the bar's own size (size-matched BTC +0.11 [−0.24, +0.51]) [E7 Q3, C2]. 77-87% of displacement bars are
  Brooks strong trend bars (family F8) [atlas 00 §6.1].
- Direction vote D: first side right 47.4-52.7% on 8 markets; 44 SMC detectors over 2.2 M events, none beats
  random [atlas 00 §5]. A structure-momentum signal lost money net: −0.080 R [−0.158, −0.006] pooled OOS, FAST
  [E2 summary].
- Protected/weak race: 65.3% observed vs 65.8% predicted (n 12,148), measured on the v2 rule; for the corrected rule
  only exploratory checks exist (NQ/ES/BTC 1h −3.4 / −4.3 / −0.4 pp, within or at the edge of the random-walk spread; not yet a test) [atlas 04 §2].

### H. Failure
Ties on coarse ticks; developing pivots shown as if confirmed (repaint); a raw-ATR ZigZag that is session-dense;
look-ahead in public libraries; a "structural quality" composite that counts one null several times [LEDGER 29].

### I. Validation
STR-X8 (weak-first calibration under the corrected protected rule) [atlas 04]; Phase 6 re-tests of the BTC-only
effects (failed breaks, k = 2.0 displacement) on new BTC data and other crypto before any asset note becomes a term
[E7 S12].

### J. APEX integration
M03 (pivots, BOS/CHoCH labels, protected references, failed-break and MSS reason codes, range box); M18 (structure
state shown as "structure state, not a forecast"); M08 (descriptive trend state, weight 0); M13 (HTF tuples; HTF
alignment CONTEXT-ONLY, LEDGER 35). Wick BOS, the quality score and the direction vote are not built (LEDGER 24, 29,
34).

### K. Sources
E7 (Q1-Q6, B1, S6-S17, R10); atlas 04 §2, §7; atlas 00 §3.2, §6.1; LEDGER rows 20-35; ARCH §3.1 row 3, R-80;
E2 summary; study: ict_struct B1-B2, smc_impl §0.1, §0.5 (as recorded); Brown, Goetzmann & Kumar (1998) [PR];
Osler (2003, 2005) [PR]; KB06 §0, §2-§8, §18 (read after drafting; agrees).

---

## 4. T3 · Imbalances and blocks (FVG, iFVG, CE, voids, BPR, OB, breaker, S/D zones)

### A. Concept
Two price-region families. **Thin regions** (F2): a fair value gap (the range between bar t−2's high and bar t's low
in an up-move, left untraded by the middle bar), its midpoint (consequent encroachment, CE), the inverted gap (iFVG)
after price closes through it, a void (several gaps in one run), a balanced price range (overlapping opposite gaps),
LVNs and single prints. **Displacement-origin zones** (F1): the order block (last opposing candle before a structure
break), the breaker (an OB that failed), mitigation/rejection/propulsion blocks, and Seiden supply/demand zones.

### B. Foundation
ICT definitions [PH] with SMC variants (an OB as the leg's extreme candle) [KB08 §3-§4]; Seiden/OTA zones [PH]
[KB09 §9]. No peer-reviewed source defines or tests these objects; the published tests are preprints and practitioner
studies (Tangirala SSRN 7483658, Barot SSRN 7148099, Mesfin 2026 arXiv 2605.04004 [PRE], as recorded in KB08 §12).

### C. Mechanism
The claimed mechanism (unfilled institutional orders at the origin of an impulse) is L5. The observable fact is that
a gap is a price range traded briefly, and that an impulse's origin is a recent extreme of the opposing side: so an
OB overlaps a liquidity pool 64-71% of the time [atlas 00 §6.2 F1], and 62-74% of displacement bars are FVG middle
candles [atlas 00 §6.2 F2]. Any reach effect of these regions must therefore be separated from distance and from
the pool they sit on.

### D. Mathematics
FVG (up): L_t > H_{t−2}, gap [H_{t−2}, L_t], size ≥ k·A; CE = midpoint; delivery at CE (δ = 0.5) [ARCH R-6];
quality q per MATH F-11b with a display gate q ≥ 0.45 [ARCH R-10]; void merge of consecutive same-direction gaps;
inversion on a strict close beyond the far edge [ARCH R-12]. The null for reach is a random level at the same
distance; for reaction, the ±1 ATR race from first touch against 50%.

### E. Data
OHLC; HTF gaps from completed HTF bars only (M13).

### F. Implementation
M07: `imFvg` (≤ 60), `imOb` (≤ 30, OFF), `imIfvg` (≤ 10); FVG records with bounds, CE, formation A, mitigation 0-3
and void merge; targets inserted through M04's API [ARCH §3.1 row 7].

### G. Reliability
- Reach: +1.15 pp [−0.79, +3.12] (1h OOS, n 19,519), −1.62 pp [−3.26, −0.11] (5m OOS) [E3 H4a]; 73.0% vs 72.9% over
  38,114 gaps in the study [atlas 00 §5]. L2.
- Quality: never improves reach; on CME 1H the gaps the v2 filter rejects beat the baseline by +7.0 pp [KB08 §0].
- Reaction: first touch wins the gap-direction ±1 ATR race 50.0-52.3%; a +5 pp minute-scale reaction appears in one
  external study and is not tradeable after costs [KB08 §0 row 3].
- iFVG: first retest holds 49.1-50.2% (n 25,244); the engine's rule forms 130-158 per 1,000 bars on 5m/1H, so an
  alert would fire every 4-8 bars [LEDGER 81; atlas 00 §3.2].
- OB: reach −1.8 to +2.4 pp vs random [LEDGER 82]. Breaker: reached 5-9 pp *less* than random on 1H (BTC −7.5, z
  −4.4); the v2 rule reproduces 11-24% of template breakers [KB08 §0 row 4].
- Opposing gaps as path barriers: OOS ΔBrier +0.58 [−3.42, +4.51] [LEDGER 85].
- Seiden zones: 10,019 zones, proximal edge revisited at random-level rates; continuation zones (RBR/DBD) react
  better than reversal zones by +1.3 to +9.1 pp, the opposite of the school's claim [atlas 00 §3.3].

### H. Failure
Object floods (iFVG density), double counting a gap, its OB and the pool beneath it, and the "institutional" label on
any candle before a breakout (spec ∞ §6.2 forbids it).

### I. Validation
ICT-E5 (breaker definition and prior), and a minute-scale reaction test with costs if the user wants one; both
RESEARCH [KB08 §11].

### J. APEX integration
M07 (records, void merge, mitigation, iFVG), M04 (gap boundaries as zero-weight candidates), M05 (one price region),
M25 (Classic preset shows iFVG boxes). OB/breaker OPTIONAL-OFF; BPR, mitigation/rejection blocks EXCLUDE; CE is an
attribute and the delivery point only [LEDGER 45-47, 77-85].

### K. Sources
KB08 §3-§4, §12; E3 H4a; atlas 00 §3.1-§3.3, §6.2; LEDGER 45-47, 77-85; ARCH R-6, R-10, R-12; preprints as recorded
in KB08.

---

## 5. T4 · Dealing range, premium/discount, OTE and Fibonacci (with PM1)

### A. Concept
A dealing range is a pair of extremes [L, H]; **premium** is the upper half, **discount** the lower, **equilibrium**
the midpoint; **OTE** is the 62-79% retracement band of a leg; Fibonacci retracements and extensions are fixed
ratios of a chosen leg. All of them are one quantity: where the close sits inside a chosen range (family F7). Spec ∞
§6.3 lists five range choices (major swing, daily, session, confirmed structural, rolling) and calls the result "a
reference to a selected range, not a universal mathematical law".

### B. Foundation
ICT [PH]; Fibonacci ratios [PH]; the gambler's-ruin identity that makes pos meaningful is textbook probability
(optional stopping for a martingale) [MATH F-34].

### C. Mechanism
Under zero drift and an unbounded horizon, pos is exactly the probability that the top is reached before the bottom.
Within H bars the race has a third outcome (neither) and the decided race depends on τ = σ₁²H/W²: when τ is small, the
nearer edge wins far more often than pos says. Nothing in the mechanism makes premium bearish: a reversal premise is
a drift claim, and drifts at these horizons are small and sign-unstable [E7 Q5].

### D. Mathematics
pos = (C − L)/(H − L); P_top(T) from MATH F-34; decided value P_top/(P_top + P_bot); KB08 I1 shows that for W = 8 ATR
and H = 20 the decided race differs from pos by up to ±18.8 pp and 49-70% of races are undecided; pos is a usable
race probability when τ ≳ 0.4 [I1-chk].

### E. Data
NQ 1h, NQ 5m and BTC 1h for PM1 (§13); eight markets for the 65.3% vs 65.8% calibration [study: ict_struct B2].

### F. Implementation
M03 keeps [protected, weak] as the CORE dealing range (LEDGER 31); P/D is a display (LEDGER 32); OTE is excluded
(LEDGER 84); M18's first-touch tilt is P_up/(P_up + P_dn) from F-34 on the two selected targets T₊ and T₋, K3,
Detailed/Debug only [ARCH R-80].

### G. Reliability
- Direction: 0/5 OOS over five range definitions (two fractal, ICT leg, ATR ZigZag, IPDA 20-session); CME OOS
  reverts, BTC ≈ 0, in-sample momentum: the sign depends on the period [E7 Q5]. L2.
- The IPDA "premium momentum" (+15.2 pp, z 3.3) is half a baseline artefact: +8.4 pp (z 2.1) under the
  horizon-conditioned F-34 null, between +4.4 and +11.5 under ±25% volatility, and the discount cells turn positive
  (drift, not momentum) [I2-chk]. L2.
- P/D is RSI under another name: correlation 0.86-0.89 with RSI and 0.88-0.90 with (C − EMA20)/ATR [atlas 00 §6.1].
- Fibonacci: bump index 0.85-1.11 at Fibonacci ratios vs 0.85-1.23 at placebo ratios over about 39,000 legs,
  replicating Batchelor & Ramyar [study: price_action §0.1]. L2.
- **[PM1] Range choice.** Five range choices on three datasets (method and full table in §13):

| Range (spec §6.3 name) | Close strictly inside | Median W (ATR) | Median τ at H = 20 | pos slope at H = 20 (1.00 = calibrated) | F-34 slope at H = 20 |
|---|---|---|---|---|---|
| PIV5 (confirmed structural) | 63.6-69.6% | 3.9-4.9 | 0.32-0.51 | 1.09-1.11 | 0.94-1.02 |
| PIV10 (major swing) | 62.0-67.2% | 5.7-6.2 | 0.20-0.24 | 1.14-1.17 | 0.92-1.00 |
| PD (prior trading day) | 70.5-71.2% | 5.4-25.5 | 0.01-0.27 | 1.11-1.19 | 0.94-0.98 |
| SESS (running session) | 98.6-99.8% | 2.5-9.3 | 0.09-1.21 | 1.01-1.20 | 0.95-1.01 |
| ROLL20 (rolling 20 bars) | 99.3-99.9% | 4.3-5.0 | 0.31-0.42 | 1.08-1.12 | 0.96-1.01 |

  Readings: (1) no range choice gives direction: the mean outcome equals the mean pos within ±0.013 in all 30 cells
  (one interval excludes 0: NQ 1h session range at H = 60, +0.013, the 2023-25 up-drift); (2) pos is too timid
  whenever τ is small: its slope exceeds 1 with the interval excluding 1 in 24 of 30 cells, most at H = 20 (14 of 15);
  (3) the F-34 decided value is close to calibrated (slopes 0.92-1.03) and has a lower Brier score in 26 of 30 cells,
  by at most 0.0063; (4) the pivot and prior-day ranges leave 29-38% of closes outside the range, where pos is
  undefined (E7 S13 reports 69% containment for the last-pivot range and 99% for the ICT leg range); (5) the "neither"
  outcome is large at small τ (78% for the prior-day range on 5m at H = 20) and σ₁ = 0.625 misstates it by −9 to +6
  pp depending on dataset; the F-34 slope's departure from 1 follows that misstatement (correlation +0.80 over 30
  cells), and after an in-sample rescale of σ₁ a residual slope of 0.92-0.99 remains in 12 of 30 cells (decided races
  slightly less extreme than a single-σ Gaussian; a fat-tail reading is L4).

### H. Failure
Showing pos as "probability of reaching the top first" on short horizons and wide ranges (the KB08 I1 error);
choosing the range after the fact (forking paths); a range that does not contain the close; treating P/D, RSI, %b and
Fibonacci depth as separate confirmations (F7, rule R5).

### I. Validation
Out-of-sample check of the F-34 decided value with a per-chart σ scale learned prequentially (not fitted on the
outcomes as in PM1's diagnostic); ICT-E projects on IPDA position under the F-34 null [KB08 §11 Q3].

### J. APEX integration
M03 (dealing range), M25 (P/D display with the tooltip "location in the dealing range, not a forecast"), M18 (F-34
tilt, K3). No module uses pos as a probability or as a direction.

### K. Sources
KB08 §6; I1-chk, I2-chk; E7 Q5, S13, S14; atlas 00 §3.1, §6.1-§6.2; study: ict_struct B2, price_action §0.1
(as recorded); MATH F-28, F-34; ARCH R-80; LEDGER 31-32, 49, 84; [PM1].

---

## 6. T5 · The probe-and-reclaim family (sweep, stop run, Judas, turtle soup, spring, upthrust, failed breakout, failed auction, inducement)

### A. Concept
Price trades through a reference level and closes back inside. ICT calls it a liquidity sweep or Judas swing; SMC an
inducement taken or a liquidity grab; Wyckoff a spring, shakeout or upthrust; Brooks a failed breakout; AMT a
look-above-and-fail or failed auction; classical traders a turtle soup or a trap. All schools read it as a
**reversal** signal; the 80% rule reads a failed auction as a rotation to the other side of value.

### B. Foundation
Stop clustering beyond extremes is peer-reviewed (Osler 2003, 2005 [PR]), so trade-throughs of extremes are expected
and are often stop cascades. The reversal reading is [PH] in every school.

### C. Mechanism
A probe that triggers resting stops adds order flow in the probe's direction; whether price then reverses or
continues depends on what lies beyond, which the chart does not show. Under a martingale, the post-probe race is
the geometry of the new position inside the range.

### D. Mathematics
One event, four outcomes, defined by close counts: wick probe (≈ 35%), sweep and reclaim (≈ 35%), accepted beyond
(≈ 29%), gap-through (≈ 1%) on every instrument and timeframe tested; reclaim window N = 3 closes, acceptance K = 3,
failed-breakout window M = 11 bars [E6; LEDGER 63-65; agent 3 §0 rows 3-4]. Overlaps: 92-94% of upthrust proxies
are failed breakouts; 63-64% of ICT sweeps are failed 20-bar breakouts (76-79% within ±2 bars) [atlas 00 §6.1].

### E. Data
OHLC; the reclaim rules need closes, not wicks.

### F. Implementation
M06's 14 lifecycle states own the event; school names are labels; "Range H / Range L" names for range-edge pools are
OPTIONAL-OFF; destination and reaction are separate processes [LEDGER 120, 159; ARCH §3.1 row 6].

### G. Reliability
- Post-sweep race 0.497-0.510 [study: skeptic C4]; reclaim-and-reversal fails its pre-registered rule [E3 B.2];
  0 of 42 real-minus-placebo sweep-subtype tests [E6]. L2.
- The sign leans, if anything, to continuation: ICT rejects lean continuation +1.5 ± 0.7 pp [study: ict_liq §0.2];
  reversal-side sweeps continue more (+1.7 to +5.1 pp) [study: ict_liq §0.3]; absorbed sweeps lean continuation
  +4.7 ± 2.2 pp [atlas 00 §5]. Small, not robust.
- Springs +0.7 ± 3.2 pp (n 209), +1.8 ± 2.7 (n 301), BTC +2.2 ± 4.0 (n 137); UTAD −2.4, −4.9, BTC +7.9 pp. The
  practitioner spring win rate (20-40 pp above geometry) is excluded, but a small edge is not: equivalence within
  ±3 pp needs about 2,100-2,400 events for 80% power [KB09 §0 rows 1-2; W1-chk].
- Failed close breaks: +4.5 to +7.6 pp more failures than extensions, BTC only OOS [E7 S8]. Failed IB extensions go
  to the other IB extreme 8.3 ± 3.6 pp *less* than geometry; the 80% rule completes 9/36 and 9/32 vs base rates
  28.7% and 27.2% [KB05 §0 row 5].
- Mechanised: every sweep-reversal setup is DROP on every timeframe [E16 B.1]; after a target is reached, the "held"
  vs "rejected" split has no edge vs geometry-matched entries, except one negative cell [E16 B.9].
- One unresolved positive: E2's PDH/PDL sweep-and-reclaim with structure confirmation, BALANCED, has a pooled OOS
  gross +0.349 R [0.060, 0.644] and net +0.258 R [−0.030, 0.539] (n 325, descriptive); it passes on no dataset and
  fails the pre-registered "adds value" rule; its FAST twin is +0.054 R net [E2 summary]. L2, descriptive only.
- Inducement: −0.23 logit (5m) vs +0.11 (1H); the v2 density term sits at ≥ 2/3 on 86-98% of bars, a constant
  [atlas 00 §3.2].

### H. Failure
Hindsight ("displacement decides whether it was a sweep or a breakout") makes the event's label depend on the
outcome (K12); a wick-only definition triples the event count; a reversal rule hard-coded into target selection
mixes destination and reaction (R3).

### I. Validation
LIQ-E/WYK-X1 equivalence tests with n ≥ 2,400 [KB09 §12]; an E2-C2 replication on new data (§16).

### J. APEX integration
M06 (lifecycle), M03 (failed-break and MSS reason codes), M19 (reversal-family tag only), M24 (lifecycle alerts),
M25 (labels). No reversal weight anywhere; inducement and Wyckoff names EXCLUDE (LEDGER 86, 120).

### K. Sources
E6; E3 B.2; E7 S8; E16 B.1, B.9; E2 summary; KB09 §5; W1-chk; KB05 §6; atlas 00 §3.2, §6.1, K2, K4;
study: skeptic C4, ict_liq §0.2-§0.3 (as recorded); Osler (2003, 2005) [PR].

---

## 7. T6 · Time doctrines (killzones, sessions, macros, Silver Bullet, AMD/Power of 3, midnight open, IPDA)

### A. Concept
ICT assigns intent to clock windows: Asia builds the range, London manipulates, New York distributes (AMD / Power of
3); killzones are when "the algorithm" raids liquidity; macros are 20-minute windows of delivery; the Silver Bullet
is a one-hour window for a gap entry; the midnight New York open is a daily anchor; IPDA ranges (20/40/60 sessions)
frame the draw.

### B. Foundation
ICT [PH] [KB08 §8]. The intraday volatility pattern itself is peer-reviewed (Andersen & Bollerslev 1997, 1998 [PR];
Engle & Sokalska 2012 [PR]; Dacorogna et al. 1993 [PR]) [KB08 §12].

### C. Mechanism
Variance and volume follow the clock (opens, closes, macro releases). A larger variance raises every level's touch
probability together; it does not pick a side or re-rank levels. A window can only add direction if its variance
ratio departs from 1 or a drift appears; measured, it does not.

### D. Mathematics
The test is the clock-matched null: a session's take rate compared with the same clock slot's distance-matched touch
rate; the cash-open window under an exact two-barrier null [LEDGER 126].

### E. Data
Exact session membership needs bars at or below the window's resolution: bar-open membership is wrong on 80.2% of
764 NQL 1H New York AM days [E8 H2b; LEDGER 40].

### F. Implementation
M12: session templates in home IANA zones with daily DST evaluation (CORE, LEDGER 122), exactness test with a
lower-timeframe fallback and an "approximate" flag (CORE, LEDGER 123); killzone HUD label ≤ 1H OPTIONAL-OFF; the
cash-open window as a label "open volatility window" with no bias arrow (LEDGER 126).

### G. Reliability
- Session take rates within ±3 pp of a clock-matched null; the time of day moves every level's reach together (v2
  PoT hour bias 7.3-8.4 pp) and never re-ranks [KB08 §0 row 10]. L2.
- Macros +0.58 ± 0.48 pp (61k windows); Silver Bullet +0.19 ± 0.61; midnight open +0.27 ± 1.14 (1,412
  instrument-days); AMD 46.9% (N 484) and no information beyond the trend regime (Taylor 2026 [PRE]) [KB08 §0 row 9;
  LEDGER 51, 88; atlas 00 §5]. L2.
- US cash open (09:20-10:00 ET): pre-open range breaks +10.6 to +14.3 pp more than a clock-only null in each of
  2023-2025, holdout +13.4 [+2.8, +24.0]; +6 to +8 pp under an exact two-barrier null; variance ratio ≈ 1 [LEDGER
  126]. It is variance timing, not a drive; 40-55% of its published size was a specification artefact [KB08 §0].

### H. Failure
Hard-coded New York clock for London or Tokyo windows (an ET-fixed London window differs on 83.3% of US/UK mismatch
days, LEDGER 122); bar-open membership on 1H; a killzone multiplier and a clock surface counted together (K11).

### I. Validation
E15 D3.3 found the clock factor not deployable; any future clock term needs a frozen κ and its own gate [ARCH A-8].

### J. APEX integration
M12 (sessions, opens, exactness), M14 (event windows), M25 (labels). The clock term in the reach level is OFF
[ARCH A-8]. AMD, macros, Silver Bullet and killzone affinity are not built (LEDGER 88, 124).

### K. Sources
KB08 §8; E8 H2-H3; LEDGER 40, 51, 88, 122-126; ARCH A-8; Andersen & Bollerslev (1997, 1998) [PR], Engle & Sokalska
(2012) [PR], Dacorogna et al. (1993) [PR] (study-verified, via KB08 §12); Taylor (2026) arXiv 2610.35887 [PRE]
(paper-index abstract, as recorded in KB08 §12).

---

## 8. T7 · Wyckoff (laws, ranges, climaxes, springs, effort vs result, cause and effect)

### A. Concept
Three laws (supply and demand; cause and effect; effort vs result), accumulation and distribution schematics with
phases A-E and named events (PS, SC, AR, ST, spring, test, SOS, LPS, BU, and mirrors), a composite operator steering
the cycle, and point-and-figure counts projecting the move [KB09 §2].

### B. Foundation
Wyckoff's course and its modern educational codification (Pruden 2007 [EDU]); Bulkowski's pattern statistics [PH];
no peer-reviewed test of the method as a whole. Rectangles change the conditional return distribution (Lo, Mamaysky
& Wang 2000 [PR]) but are not stand-alone profitable [atlas 00 §3.3].

### C. Mechanism
A trading range is a period of balanced two-way trade; its edges are pools. The phase story (who accumulates) is L5.
A price-only climax (a wide bar with an opposite close after a run) is a volatility event (F8); a partial retrace
after it is plausible microstructure in thin hours.

### D. Mathematics
Range box (engine): NR7 seed, 10-bar box, extends with non-breaking bars within 7 bars of the latest NR7, then
freezes; break = close beyond; life 100 bars [E7 S15]. Spring = a probe below the box low with a close back inside
(given the box). Tests use race geometry to the opposite edge as the null [KB09 §5].

### E. Data
OHLC for everything computable; volume only on CME and one crypto venue, so effort-vs-result tests use partial volume.

### F. Implementation
None Wyckoff-specific: the box is M03's; edge pools are M04's; sweeps are M06's; breaks are M03's [KB09 §11].

### G. Reliability
- Springs/UTADs: no excess over geometry (T5). Range edges reached at random-level rates: +0.1 ± 1.9 pp (high),
  −1.2 ± 2.0 (low), n 479; ranges break with the prior trend 63.1% vs a 67.8% geometric null [KB09 §0 row 5].
- Climax: CME 5m selling climaxes +6.6 ± 2.5 pp (n 359), overnight +9.2 ± 3.1 (n 231), regular hours about −2 pp
  (n 102), one 3-month in-sample block; gone on 1H; continuation on BTC 1H; a mechanised exhaustion setup regressed
  from +0.156 R (development) to −0.051 R (test) [KB09 §0 row 3]. L2, not robust.
- Volume: E10 H1.1-H1.3 fail; H1.4 (a *low*-volume poke is re-taken, the opposite of "a low-volume test holds") is
  clock-confounded and failed the 21-instrument hold-out (−1.4 pp [−6.0, +3.2]) [KB09 §0 row 4].
- SOS −6.7, −11.1, +2.9 pp; SOW +10.1, +3.7, +2.3 (all ≤ 2 SE, mixed signs); measured move first 0.571 vs geometry
  0.565; Bulkowski's partial rise/decline rates are mostly geometry (0.71-0.81) [KB09 §0 row 6; atlas 00 §3.3].
- Retest of a broken level (LPS/BUEC style) on 1H: worse than a random entry, −0.132 R [−0.192, −0.070] in
  development and −0.116 R [−0.220, −0.010] on test, carried by BTC [E16 TC_RETEST].

### H. Failure
Phases repaint (a range is known only in hindsight); 1H and above for climaxes; BTC (continuation); tick volume on
FX/CFD feeds.

### I. Validation
WYK-X1 (spring/UTAD equivalence, n ≥ 2,400), WYK-X2/X3 (climax ≤ 5m, thin hours), WYK-X4 (volume terciles), all
RESEARCH [KB09 §11-§12].

### J. APEX integration
Not used, because no Wyckoff concept adds measured information beyond objects M03, M04 and M06 already carry
[LEDGER 120 EXCLUDE]. The NR7 range box is M03 (CONTEXT-ONLY, LEDGER 33); "Range H / Range L" names OPTIONAL-OFF;
coil and volume terms EXCLUDE (LEDGER 87, 110).

### K. Sources
KB09 §0-§13; W1-chk; E7 Q4, S15; E10 H1; E16 B.1; atlas 00 §3.3; Pruden (2007) [EDU]; Lo, Mamaysky & Wang (2000)
[PR]; Bulkowski [PH] (as recorded).

---

## 9. T8 · Auction Market Theory (auction process, value, acceptance, failed auctions, IB, open and day types)

### A. Concept
A market is a continuous two-way auction that advertises prices to find where trade is facilitated. **Balance** is
rotation around value; **imbalance** is directional search. **Acceptance** is time and volume building beyond a
reference; **rejection** is a quick return. **Initiative** activity trades away from value, **responsive** activity
toward it. A **failed auction** (a probe beyond a reference that is rejected) is said to send price to the other side
(the "80% rule" for value). **Value migration** (value areas moving up or down) gives a bias. The **initial balance**
(first hour) and its **range extension** classify **day types**; **open types** (open-drive, open-test-drive,
open-rejection-reverse, open-auction) classify the first period [KB05 §2-§9; atlas 07].

### B. Foundation
Steidlmayer's Market Profile work for the exchange (1985) and Dalton's books (1990) [PH], as recorded in KB05; the
two-way auction itself is exchange mechanism (E). The 80% rule's attribution is unverified [KB05 §6].

### C. Mechanism
Definitions are computable from bars at or below 30 minutes; mechanism claims are not, because the aggressor side
and the allocation of volume inside a bar are not in OHLCV [atlas 07 §1.2]. Intraday momentum from the first half
hour to the last is a peer-reviewed effect (Gao, Han, Li & Zhou 2018 [PR]) but small out of sample (R² 1.2%)
[atlas 00 §3.4].

### D. Mathematics
Day types under a sign-flip null that keeps every minute's absolute move and flips its sign [A1-chk]; acceptance by
N closes beyond a reference; value-migration tests by χ² on transition tables [KB05 §0 row 6].

### E. Data
NQ 1-minute RTH sessions 2022-2025 (735 sessions with ≥ 380 bars) for day types [A1-chk]; volume-at-price only as an
intrabar approximation.

### F. Implementation
M11 (OPTIONAL-OFF): session profile rows from chart bars ≤ 1h, an "estimate" VA/POC context row, no targets and no
path cost [ARCH §3.1 row 11]. The balance/imbalance name is M16's regime label; acceptance is M06's accepted state.

### G. Reliability
- Day types: trend days 12.9% observed vs 12.9% in the sign-flip null; IB broken on 97.4% of days vs 96.5%; only
  "normal variation" sits above the null (+5.6 pp, p 0.015, not multiplicity-corrected) [A1-chk]. Day types are
  what any random walk with the same volatility produces. L2.
- Acceptance: CME −4.3 pp, BTC +2.3 pp: the sign flips by asset class [atlas 00 K4].
- Failed auction and 80% rule: see T5; E16's value-rotation setup hit its target 11.4% of the time [KB05 §0 row 5].
- Value migration: χ² 1.05 (migration), 0.17 (close vs POC), 5.58 (close vs VA, with mean-reverting signs), n 1,273
  sessions [KB05 §0 row 6].
- Open types: one weak cell (open-drive takes its A-period extreme first +6.2 ± 2.2 pp, n 134, Bonferroni p 0.072),
  not replicated on CME-R (−5.4 ± 7.0, n 28); about 560 sessions are needed at that size [KB05 §0 row 7].
- Poor highs/lows +1.0 pp [−2.8, +4.8] [atlas 00 §3.4].

### H. Failure
Tick volume and fragmented venues; 24-hour markets without a natural session (crypto); ETH/RTH and DST boundaries;
unmatched clock baselines (−6 to −11 pp artefacts) [KB05 §0 row 10].

### I. Validation
AMT-X1 (open types with ≥ 560 sessions), AMT-X7 (rotation factor) as RESEARCH; AMT-2 (cohort-demeaned estimator)
for every AMT ledger feature [KB05 §0].

### J. APEX integration
M11 (OPTIONAL-OFF estimate and context row), M16 (regime label), M06 (accepted state). The 80% rule, value migration
as bias and every order-flow reading of initiative/responsive are not built (LEDGER 116, 117).

### K. Sources
KB05 §0-§9, §15; A1-chk; atlas 07 §1.2, §2, §7; atlas 00 §3.4, K4; Gao, Han, Li & Zhou (2018) [PR] (as
recorded); Steidlmayer (1985), Dalton (1990) [PH] (as recorded).

---

## 10. T9 · Market Profile and Volume Profile (TPO, POC, value area, naked POC, HVN/LVN, single prints, shapes)

### A. Concept
Market Profile counts **time at price** (TPO letters per 30-minute period): POC (the most-visited price), value area
(the 70% band around it), IB, single prints, tails and profile shapes. Volume Profile counts **volume at price**: POC,
VA, HVN (thick nodes) and LVN (thin nodes); a **naked POC** is a prior POC not yet revisited.

### B. Foundation
Exchange Market Profile documentation and Dalton [PH] (as recorded in KB05 and atlas 07); no peer-reviewed test.

### C. Mechanism
The claimed mechanism (value attracts, thin areas are crossed fast, thick areas slow price) is L4. On bars, a profile
is an approximation: TPO POC and volume POC differ by a median 0.15-1.00 hourly ranges, and moving the VA share from
70% to 80% moved the ES value-area high on 31 of 49 sessions [atlas 07 §1.2]. A volume profile from coarse intrabars
recovers the VA robustly but the POC only to ±1-3 rows [LEDGER 114].

### D. Mathematics
VA: expand from the POC row by the larger adjacent row pair until 70% of the session's count is covered; naked POC
test: touch during the next RTH session vs the empirical survival of the session's maximum excursion beyond |d| on
that side, within volatility terciles [E10 H3.1]; LVN crossing speed vs a band-matched baseline [E10 H3.2].

### E. Data
Chart bars ≤ 1h, intrabars where available; `request.footprint()` is plan-limited and not used in the core
[atlas 00 §5; KB05 §0].

### F. Implementation
M11 (OPTIONAL-OFF), labelled "estimate", VA as a zone and POC as a band, never a target or path cost
[LEDGER 114-115].

### G. Reliability
- Profile levels as magnets: prior POC 83.6% vs 84.7% (random level); naked POC 85% vs 84% (721 sessions)
  [atlas 00 §3.6]; pre-registered: naked POC −0.6 pp [−4.5, +3.1] (n 330, OOS), IS −0.9 [−4.2, +2.5]; VAH −2.7
  [−6.1, +0.7], VAL +1.6 [−2.1, +5.5]: FAIL [E10 H3.1]. L2.
- LVN speed: pre-registered −0.9 pp [−9.1, +6.6] (FAIL); the secondary statistic is −4.6 [−8.1, −1.2], the opposite
  of "fast through LVNs" [E10 H3.2]. The v2 path multipliers (×1.10 thin, ×0.85 thick) were wrong-signed or null, and
  63-86% of "thin" targets were clamp artefacts [LEDGER 115].
- Market Profile: IB broken on 96-98% of days (descriptive); profile shapes −2.4 / −1.9 pp [atlas 00 §3.5].
- The one value effect: a pull toward the prior value centre (settlement +3.45 pp, z 3.7; prior-day mid +3.96,
  z 3.6; prior-day VWAP +2.84, z 2.6; pivot point +2.27, z 2.2, at distance-matched baselines), and placebo levels
  near the pivot point pull the same: "a prior value centre effect, not a formula effect" [study: classic_levels §0.3;
  atlas 00 F11]. L2.

### H. Failure
Tick or fragmented volume; coarse bars (POC to ±1-3 rows); crypto sessions; ETH/RTH; visible-range profiles in any
computed output (they change with the user's zoom).

### I. Validation
CL-4 / PA-2: a prior-value-centre target (settlement or prior RTH close) as a pre-registered candidate source (§16).

### J. APEX integration
M11 (OPTIONAL-OFF estimate), M25 (display). No profile level is a target and no node is a path cost (LEDGER
114-116; conflict C-18).

### K. Sources
E10 H3.1-H3.2; atlas 07 §1.2; atlas 00 §3.5-§3.6, F11; study: classic_levels §0.3, amt_profile §0.7 (as recorded);
LEDGER 114-116; KB05 §3, §11-§13.

---

## 11. T10 · Classical price action (S/R, Dow, Brooks, Fibonacci, measured moves, patterns, Elliott, candlesticks)

### A. Concept
Support and resistance at prior extremes and round numbers; Dow trend sequences; Brooks's bar-by-bar reading (strong
trend bars, breakout and failed-breakout probabilities, the "Always-In" direction); Fibonacci retracements and
extensions; measured moves, AB=CD and harmonic patterns; chart patterns; Elliott wave counts; candlestick patterns.

### B. Foundation
S/R: Osler (2000) [PR] for FX levels published by firms; Kavajecz & Odders-White (2004) [PR] for support where the
limit-order book is deep. Patterns: Lo, Mamaysky & Wang (2000) [PR]; Zapranis & Tsinaslanidis (2012) [PR]. Dow:
Brown, Goetzmann & Kumar (1998) [PR]. Leg statistics: the directional-change overshoot law (Glattfelder, Dupuis &
Olsen 2011 [PR]). Brooks, Fibonacci, Elliott, harmonics, candlesticks: [PH]. All as recorded in atlas 00 §11.

### C. Mechanism
Resting orders at prior extremes and round numbers make S/R a real but small order-flow effect. Ratio-based targets
have no mechanism beyond the leg-length distribution, which the overshoot law already describes.

### D. Mathematics
Fibonacci bump index: the density of retracement depths at a ratio relative to its neighbourhood, compared with
placebo ratios and a shuffled null [study: price_action §0.1]; AB=CD: P(CD ≥ AB) vs a null [§0.2]; leg-reach
readout from the overshoot law (mean extension θ·δ) [§0.3-§0.4].

### E. Data
About 39,000 ATR-zigzag legs on 18 series (Fibonacci); 1h, 5m and daily (AB=CD); NQ 10:00 ET (prior RTH close).

### F. Implementation
Pivots and S/R levels through M03 and M04 pools; Brooks strength as a volatility event (F8) through M09. Nothing
else from this family is built.

### G. Reliability
- S/R: 60.8% vs 56.2% for 10,000 arbitrary level sets (Osler 2000, FX 1996-98); at bar resolution ≤ 3 pp and only on
  1-minute charts (+1.9 pp against a bar-mirroring null, ≈ 0 at 5m and 15m); about 90% of the raw "more holds, more
  likely to hold" pattern is survivorship; stale chart-swing pools are reached 8-14 pp *less* than random [atlas 00
  §3.7]. L2.
- Fibonacci: no ratio is special (0.85-1.11 vs placebo 0.85-1.23, shuffled null 0.88-1.13) [atlas 00 §3.7]. L2.
- AB=CD 0.490 / 0.498 / 0.496 vs null 0.491 / 0.498 / 0.492 (1h / 5m / daily). L2.
- Brooks: the "60% measured move after a strong breakout" reproduces only with a follow-through bar (0.66), which
  geometry also predicts (0.66); Always-In +0.2 ± 0.5 pp (n 10,169); "a failed breakout goes to the other side" is at
  the geometry rate; close-based breakouts come back inside within 5 bars 53-62% vs 48-53% in the null [atlas 00
  §3.7]. L2.
- Leg lengths follow the overshoot law (θ ≈ 1.05-1.10); real legs are 7-13% shorter than shuffled bars at the 2-ATR
  scale; the derived leg-reach readout is calibrated without tuning (0.151 vs 0.150) [atlas 00 §3.7]. L2. Against
  finely simulated Gaussian bars (θ ≈ 0.96 at 2 ATR) the same real legs are about 0.1δ *longer*, so the sign of any
  "leg-length reversion" depends on the null chosen [KB10 §3 G, check P1b, added in Phase 3b verification].
- Prior RTH close: +3.4 ± 1.3 pp over a clock-matched random level at 10:00 ET (n 968) [atlas 00 §3.7]. L2.
- Patterns change the conditional distribution but are not stand-alone profitable; Dow has long-horizon support only;
  Elliott has no controlled test; candlesticks were one family in an exposure-matched test in which no family was
  supported (Darmanin 2026 [PRE]); the team has not tested them itself [atlas 00 §3.7].

### H. Failure
Hindsight swing choice for Fibonacci and patterns; leg-end "signatures" that appear identically in random walks once
extremes are selected after the fact (Filimonov & Sornette 2012 [PR]); ties on coarse ticks.

### I. Validation
A candlestick test with the E16 harness if the user wants one (none planned); CL-4 for the prior value centre (§16).

### J. APEX integration
M03/M04 (pivots and pools), M09 (bar strength as volatility). Fibonacci, harmonics, Elliott, measured-move ratios and
candlestick votes are not used, because none beats its placebo (atlas 00 MTH-18). The leg-reach readout and the
prior-value target are not in ARCH (§16).

### K. Sources
Atlas 00 §3.7, §6.2; study: price_action §0.1-§0.12, academic_sr §0.3, §2.2, S1, S29-S30 (as recorded); Osler
(2000) [PR]; Kavajecz & Odders-White (2004) [PR]; Lo, Mamaysky & Wang (2000) [PR]; Zapranis & Tsinaslanidis (2012)
[PR]; Brown, Goetzmann & Kumar (1998) [PR]; Glattfelder, Dupuis & Olsen (2011) [PR]; Filimonov & Sornette (2012) [PR];
Batchelor & Ramyar (2006) [PRE, working paper] (details in the study); Darmanin (2026) arXiv 2607.20093 [PRE]; KB10 §0,
§4-§7, §14 (read after drafting; agrees).

---

## 12. T11 · Setups: the schools as trade bundles

### A. Concept
Each school sells a bundle: a context (structure, range, session), a trigger (sweep, break, retest, gap touch), a stop
and a target. Spec ∞ §19 asks for setups as states, and spec ∞ §6 step 7 asks to remove what adds no value.

### B. Foundation
E16 (20 setup types × 3 timeframe families, 229,587 primary-variant trades) and E2 (4 candidates × 2 modes × 8
datasets), both pre-registered.

### C. Mechanism
A setup's hit rate is set by its target/stop distance ratio D/S; its expectancy by costs and any drift. If the
trigger carries no direction, a matched random entry with the same D/S has the same gross result.

### D. Mathematics
Matched random entries per setup and timeframe; development/test split evaluated once; BH over cells; DSR for the
best variants [E16 A].

### E. Data
5m/15m/1h families across CME series and BTC [E16]; 8 datasets in E2.

### F. Implementation
M19 emits setup-family tags (continuation, reversal, range, expansion, destination) as reason codes, never BUY/SELL;
M23's signal machine defaults to NEUTRAL and emits on state transitions [ARCH §3.1 rows 19, 23; LEDGER 183].

### G. Reliability
- E16: 0 setups qualify as BUY/SELL, 0 as positive context, 1 as inverse context (TC_RETEST 1h), 58 dropped; 0 of 59
  cells pass BH in development; the largest development DSR is 0.0007 [E16 headline]. L2.
- Gross ≈ random: MFE and MAE are symmetric around 1.5-2.5 ATR in most cells; matched random entries with the same
  D/S have the same hit rate (within ±0.03 in 52 of 59 test cells) [E16 B.2].
- No abstention filter improves net R; the "poor RR" filter is inverse [E16 B.6]. BALANCED (confirm one bar later)
  selects better events but pays −0.38 to −0.41 R per trade for waiting [E16 B.7]. Of 605 regime/session cells, 5
  replicate, all negative [E16 B.10].
- E2: 0 of 64 PASS; no Holm/BH survivor; structure momentum and DOL direction FAST lose net (−0.080 R, −0.086 R,
  intervals below 0) [E2 summary].

### H. Failure
Setups defined as levels rather than transitions fire repeatedly (a 6-bar cooldown removes 13-48% of raw triggers)
[LEDGER 183]; development winners regress [E16].

### I. Validation
The marker/mirror/placebo ledgers in M23 make the honest statement "not better than random entries" possible on
each chart [LEDGER 172].

### J. APEX integration
M19 (tags), M23 (NEUTRAL default, transitions, ledgers), M22 (risk geometry, tradeability). Signals are OFF by
default [E16 Part D].

### K. Sources
E16 (headline, A, B.1-B.10, Part D); E2 summary; LEDGER 159, 172, 183; ARCH §3.1 rows 19, 22-23.

---

## 13. Checks run

### PM1 · Which dealing-range choice makes premium/discount an honest race probability?

- **Code:** `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/pm1_range_choice_race.py`.
- **Command:** `cd apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks && python3 pm1_range_choice_race.py > pm1_range_choice_race.out.txt`
  (output committed beside the script; run time about 15-20 minutes, most of it the closing diagnostic). Phase 3b
  verifier: re-run with `python3 -I` on 2026-12-12 (14 minutes); the output is byte-identical to the committed file,
  and every number in this section and in §0 row 6 and §5 G matches it.
- **Data:** NQ continuous back-adjusted 1h (17,488 bars) and 5m (209,752 bars, every 3rd bar sampled), 2022-12-26 to
  2025-12-12; BTC 1h 2016-01-01 to 2025-01-07 (79,076 bars), through `apexdata.py` (data git-ignored).
- **Method:** at each sampled bar, five ranges known at the close (PIV5 and PIV10: the last confirmed fractal swing
  high and low, p = 5 and p = 10, leftmost-wins; PD: the prior complete trading day's high and low; SESS: the current
  trading day's running high and low; ROLL20: the 20-bar high and low). Where the close is strictly inside, the range
  is frozen and the next H ∈ {20, 60} bars are scanned for top first, bottom first, neither, or a tie (both edges in
  one bar, dropped). Two predictors of P(top first | decided): pos, and the F-34 decided value with σ₁ = 0.625·ATR14
  per bar (a single-barrier reflection fallback when both F-34 hit probabilities fall below 10⁻⁹; used on ≤ 0.1% of
  decided races). Calibration-in-the-large (mean outcome − mean prediction), the OLS calibration slope of the 0/1
  outcome on the prediction, and Brier scores; 95% intervals from a trading-day cluster bootstrap (300 replicates,
  seed 20261211). A unit test reproduces KB08 I1's table entry (W = 8, pos = 0.25, H = 20 → 0.031 / 0.474 / 0.494)
  and the unbounded limit. A closing diagnostic (fitted on the outcomes, not a test) rescales σ₁ per cell until the
  mean F-34 P(neither) equals the observed share and re-reads the F-34 slope.
- **Results (H = 20; full output in the `.out.txt`, including H = 60):**

| Dataset | Range | Inside | Median τ | Neither obs / F-34 | CITL pos [95%] | Slope pos [95%] | Slope F-34 [95%] | Brier pos → F-34 |
|---|---|---|---|---|---|---|---|---|
| NQ 1h | PIV5 | 0.651 | 0.321 | 0.156 / 0.208 | +0.007 [−0.018, +0.030] | 1.102 [1.064, 1.149] | 0.945 [0.904, 0.986] | 0.1549 → 0.1545 |
| NQ 1h | PIV10 | 0.623 | 0.201 | 0.250 / 0.339 | −0.002 [−0.028, +0.027] | 1.142 [1.089, 1.188] | 0.924 [0.868, 0.967] | 0.1505 → 0.1488 |
| NQ 1h | PD | 0.705 | 0.244 | 0.174 / 0.247 | +0.008 [−0.014, +0.032] | 1.115 [1.064, 1.159] | 0.942 [0.892, 0.984] | 0.1426 → 0.1405 |
| NQ 1h | SESS | 0.998 | 1.205 | 0.045 / 0.036 | +0.010 [−0.002, +0.024] | 1.015 [0.996, 1.038] | 0.987 [0.969, 1.010] | 0.1546 → 0.1544 |
| NQ 1h | ROLL20 | 0.999 | 0.308 | 0.128 / 0.166 | +0.013 [−0.007, +0.031] | 1.084 [1.052, 1.110] | 0.961 [0.928, 0.986] | 0.1336 → 0.1320 |
| NQ 5m | PIV5 | 0.636 | 0.507 | 0.192 / 0.145 | +0.001 [−0.006, +0.008] | 1.112 [1.100, 1.126] | 1.020 [1.007, 1.032] | 0.1605 → 0.1585 |
| NQ 5m | PIV10 | 0.620 | 0.237 | 0.340 / 0.308 | −0.005 [−0.014, +0.003] | 1.173 [1.157, 1.186] | 0.995 [0.980, 1.007] | 0.1414 → 0.1373 |
| NQ 5m | PD | 0.712 | 0.012 | 0.783 / 0.806 | −0.007 [−0.019, +0.004] | 1.193 [1.181, 1.205] | 0.949 [0.931, 0.962] | 0.0507 → 0.0444 |
| NQ 5m | SESS | 0.998 | 0.090 | 0.430 / 0.447 | +0.001 [−0.007, +0.010] | 1.195 [1.185, 1.205] | 0.953 [0.944, 0.963] | 0.0961 → 0.0908 |
| NQ 5m | ROLL20 | 0.996 | 0.415 | 0.161 / 0.120 | +0.004 [−0.002, +0.010] | 1.103 [1.096, 1.111] | 1.013 [1.006, 1.021] | 0.1395 → 0.1378 |
| BTC 1h | PIV5 | 0.696 | 0.513 | 0.198 / 0.145 | +0.000 [−0.011, +0.011] | 1.089 [1.066, 1.109] | 0.986 [0.966, 1.006] | 0.1717 → 0.1698 |
| BTC 1h | PIV10 | 0.672 | 0.239 | 0.360 / 0.312 | +0.000 [−0.013, +0.014] | 1.159 [1.136, 1.180] | 0.955 [0.934, 0.977] | 0.1558 → 0.1533 |
| BTC 1h | PD | 0.706 | 0.273 | 0.312 / 0.258 | +0.002 [−0.010, +0.015] | 1.152 [1.127, 1.174] | 0.984 [0.961, 1.004] | 0.1510 → 0.1476 |
| BTC 1h | SESS | 0.986 | 0.776 | 0.109 / 0.072 | −0.005 [−0.015, +0.004] | 1.068 [1.052, 1.085] | 1.011 [0.996, 1.027] | 0.1655 → 0.1640 |
| BTC 1h | ROLL20 | 0.993 | 0.406 | 0.203 / 0.147 | +0.002 [−0.007, +0.011] | 1.123 [1.104, 1.142] | 1.002 [0.985, 1.018] | 0.1562 → 0.1535 |

- **Tallies over all 30 cells (both horizons):** pos CITL interval excludes 0 in 1 cell (NQ 1h SESS, H = 60, +0.013);
  pos slope interval excludes 1 in 24 cells (14 of 15 at H = 20, 10 of 15 at H = 60), range 0.989-1.216; F-34 slope
  0.916-1.025, interval excludes 1 in 15 cells; F-34 Brier lower in 26, higher in 3, equal in 1.
- **Diagnostic:** the σ₁ scale that matches the observed P(neither) is 1.10-1.23 on NQ 1h pivot/prior-day/rolling
  ranges, 0.77-0.93 on NQ 5m pivot/rolling ranges and 0.80-0.91 on BTC 1h, so one σ₁ does not fit every chart. The
  F-34 slope's departure from 1 correlates +0.80 with the P(neither) misstatement; after the rescale, 12 of 30 slope
  intervals still exclude 1, all below 1 (0.92-0.99).
- **Reading:** (1) no range choice makes premium/discount directional (consistent with E7 Q5); (2) pos comes close to
  calibration only where τ is large for nearly all bars (NQ 1h at H = 60 and the NQ 1h session range at H = 20, whose
  slope intervals include 1); everywhere else it is too timid (slopes 1.02-1.22), confirming KB08 I1 on real bars; (3) the F-34 decided value is the honest number at any τ, with a per-chart σ scale; (4) pivot
  and prior-day ranges need an "outside the range" state (29-38% of closes); session and rolling ranges contain the
  close by construction but are developing ranges whose edges move. L2 (measurement) on L4 (F-34 model).
- **Limits:** one instrument family plus BTC; the range is frozen at t although SESS and ROLL20 edges move; the σ₁
  rescale is in-sample; ties dropped (≤ 1.7%); bootstrap clusters are trading days, so multi-day overlap at H = 60 on
  1h is only partly covered.

---

## 14. Decisions for APEX

| # | Decision | Module | Evidence |
|---|---|---|---|
| D1 | No school-derived directional weight anywhere; every school feature enters the one direction model at weight 0 and M21 never learns its lift | M18, M21 | §0 rows 3-11; E2 0/64; E16 0/59; ARCH §10.6; atlas 00 R1/MTH-2 |
| D2 | Freeze one variant per concept as in the §1 register; a change of variant is a new pre-registered experiment | M03, M06, M07, M11, M12 | atlas 00 R9/MTH-12; K12 |
| D3 | School names are labels on one object; one price region counts once; confluence counts evidence types, not names | M04, M05, M07, M25 | atlas 00 R4-R5, F1-F18; §0 row 12 |
| D4 | Structure: close-rule BOS/CHoCH labels, protected/weak dealing range as geometry, MSS and failed break as reason codes; no wick rule, no quality score, no direction vote | M03, M18 | E7 Q2, Q6, S8, S10; LEDGER 20-35 |
| D5 | Premium/discount shown as location only ("location in the dealing range, not a forecast"); never as P(up) or a probability; any race probability shown is F-34's three-outcome race with its K-type; the dealing range needs an explicit "outside the range" state | M03, M18, M25 | E7 Q5; I1-chk; [PM1]; LEDGER 31-32; ARCH R-80 |
| D6 | FVG record CORE at weight 0 with void merge, CE attribute and mitigation; iFVG OPTIONAL-OFF (ON in Classic); OB and breaker OPTIONAL-OFF without "institutional" wording; BPR, mitigation/rejection blocks, OTE EXCLUDE | M07, M04, M25 | E3 H4a; KB08 §3-§4; LEDGER 45-47, 77-85 |
| D7 | The probe-and-reclaim family is one M06 event with four outcomes; no reversal or continuation weight; inducement, spring/UTAD and Judas names carry no weight | M06, M19, M25 | E6; E16 B.1, B.9; KB09 §5; LEDGER 86, 120, 159 |
| D8 | Exact sessions in home time zones with an exactness flag; ICT time doctrines (AMD, macros, Silver Bullet, killzone affinity) not built; the cash-open window is a label | M12, M25 | E8; KB08 §8; LEDGER 88, 122-126; ARCH A-8 |
| D9 | Wyckoff not built beyond M03's NR7 box and M04's range-edge pools; "Range H / Range L" names OPTIONAL-OFF | M03, M04 | KB09; LEDGER 33, 120 |
| D10 | AMT and profiles: M11 OPTIONAL-OFF session profile labelled "estimate", context row only; no profile target, no node path cost, no 80% rule, no value-migration bias | M11, M16, M25 | E10 H3.1-H3.2; A1-chk; KB05; LEDGER 114-116 |
| D11 | Classical price action enters only through pivots, pools and volatility events; Fibonacci, harmonics, Elliott, measured-move ratios and candlestick votes not built | M03, M04, M09 | atlas 00 §3.7, MTH-18 |
| D12 | Setups are tags; signals default to NEUTRAL and emit on transitions; marker, mirror and placebo ledgers report each marker family against random entries | M19, M23 | E16; E2; LEDGER 172, 183 |
| D13 | L5 vocabulary (smart money, institutional, manipulation, composite operator, accumulation, engineered liquidity) is excluded from labels, alerts and tooltips | M25, M26 | spec ∞ §1.3; atlas 00 R10/MTH-19; LEDGER 86-88, 120 |

---

## 15. Disagreements

| # | Item | This document / evidence | Other source | Which governs |
|---|---|---|---|---|
| C1 | LVN speed | E10 H3.2 FAIL (−0.9 pp [−9.1, +6.6]; secondary −4.6, opposite sign); LEDGER 115 EXCLUDE | Atlas 00 §3.6 and K7: "faster through LVN +7.9 pp [+0.5, +15.8] (n 794)", "path cost learned CORE" | The pre-registered E10 result and LEDGER 115 (ARCH). The atlas figure is a secondary study write-up graded D weak by its own R10 |
| C2 | IPDA premium momentum | +8.4 pp (z 2.1) under the F-34 null [I2-chk]; half of +15.2 pp is a baseline artefact | Atlas 00 K3 ("premium shows momentum +5 to +15 pp") and atlas 05 | KB08 I2 for the number; ARCH for the engine (names only, LEDGER 49) |
| C3 | P/D as a probability | Location only; F-34 for any probability; pos calibrated only at τ ≳ 0.4 [I1-chk; PM1] | Atlas 00 §3.1 and atlas 04 rec. 3 ("W1st geometric readout", INCLUDE-CORE) | ARCH: dealing range CORE (LEDGER 31), P/D display CONTEXT-ONLY (LEDGER 32), tilt by F-34 (R-80). PM1 supports ARCH's conditional form; atlas 04 itself says CAL must calibrate the readout before it is called a probability |
| C4 | Dealing-range choice | Pivot ranges contain the close on 62-70% of bars [PM1]; the ICT leg range 99% vs last pivot 69% [E7 S13] | Spec ∞ §6.3 lists five choices without preferring one; v2 used the last-pivot range | ARCH's [protected, weak] (LEDGER 31). This document adds that the display needs an "outside the range" state whichever range is used |
| C5 | Breakers | Reached 5-9 pp *less* than random; OFF [KB08 §0; LEDGER 83] | Atlas 00 suggests a breaker prior below 1 (a learned penalty) | ARCH §10.6: M21 never learns feature lift; breakers stay OPTIONAL-OFF with weight 0 |
| C6 | Per-chart school rates beside labels | Shown only for marker families through M23's ledgers | Atlas 00 MTH-14: each school label shows its measured per-chart rate vs geometry | ARCH: labels have weight 0 and no per-label rate; the marker/mirror/placebo ledgers (LEDGER 172) are the honest track record. Per-label rates would need their own placebo ledger per label (E16 D.2 R10 note) |
| C7 | ATR ZigZag leg engine | OPTIONAL-OFF display; raw-ATR density is session-dependent [LEDGER 22] | Atlas 04 "ATR ZigZag pivots" (INCLUDE-CORE as the STRUCT leg engine, k = 2) | ARCH (LEDGER 22, conflict C-16) |
| C8 | Profile engine, path cost and per-chart AMT lifts | M11 OPTIONAL-OFF estimate, no targets, no path cost [ARCH §3.1 row 11; LEDGER 114-115]; M21 never learns feature lift [ARCH §10.6]; LVN speed failed [E10 H3.2] | Atlas 07 §2, §7: profile engine INCLUDE-CORE in M10 with zero-prior ledger bits learned per chart through cohort-demeaned lifts (AMT-2, also listed for M21 in KB05 §0, §15); corrected path cost AMT-1 INCLUDE-CORE; an LVN tooltip saying price moves about 8% faster through LVNs (AMT-4) | ARCH. AMT-2 stays a research estimator for offline ledgers; no LVN speed statement is shown, because the pre-registered test failed |
| C9 | Wyckoff layer | Not built [LEDGER 120] | Atlas 06 and atlas 00 §3.3 (spring/UTAD/SOS labels INCLUDE-OPTIONAL; range box INCLUDE-CORE) | ARCH: range box CONTEXT-ONLY (LEDGER 33), names EXCLUDE except "Range H / Range L" |
| C10 | Time-of-day clock in the reach level | OFF [ARCH A-8] | Atlas 00 MTH-5 (clock INCLUDE-CORE); LEDGER 125 (CORE-provisional for the level) | ARCH A-8 (E15 D3.3 "not deployable"; no frozen κ) |
| C11 | Structural quality score | EXCLUDE as a score [LEDGER 29] | Spec ∞ §5.4 asks for one | ARCH. The spec's request is met as a set of attributes (displacement, break type, failed-break flag), not as a composite that would count one null several times |
| C12 | Sweep-and-reclaim reversal | One descriptive positive (E2 C2 BALANCED gross +0.349 R [0.060, 0.644], n 325) against a body of null and continuation-leaning results | E2's own pre-registered rule (fails) | E2's rule and ARCH (no reversal weight, LEDGER 159). The cell is listed in §16 for replication, not used |
| C13 | Bulkowski partial rise/decline range | 57-91% (atlas 00 §3.3, corrected by its R10) | KB09 §0 row 6 ("74-91%") | Atlas 00's corrected figure; it does not change any decision |
| C14 | Prior value centre target | RESEARCH; not in ARCH | Atlas 00 §3.7 (prior-session value target INCLUDE-OPTIONAL) and study classic_levels CL-4 | ARCH (not built). A pre-registered CL-4 test is the route in (§16) |
| C15 | Price-discovery projection fallback and leg-reach readout | Not in ARCH or the DOL specification | Atlas 00 §3.7 (projection fallback INCLUDE-CORE; leg-reach readout INCLUDE-OPTIONAL) | ARCH (not built); listed in §16 |

---

## 16. What remains unknown

1. **A small spring/sweep edge.** Current samples (n 137-301 per cell) cannot show equivalence within ±3 pp; about
   2,100-2,400 decided events are needed for 80% power [W1-chk]. WYK-X1 / LIQ equivalence tests.
2. **E2's sweep-and-reclaim cell.** Gross +0.349 R [0.060, 0.644] (n 325) is descriptive and fails the
   pre-registered rule; a replication on data not used in E2 would settle it.
3. **The thin-hour climax.** CME 5m overnight +9.2 ± 3.1 pp comes from one 3-month block; WYK-X2/X3.
4. **Open-drive.** +6.2 ± 2.2 pp (n 134) needs about 560 sessions [KB05 §0 row 7].
5. **The prior value centre as a target.** Settlement, prior RTH close and prior-day mid all pull by +2.3 to +4.0 pp
   at distance-matched baselines; whether a target built on them improves the engine's Brier score out of sample is
   untested (CL-4 / PA-2).
6. **F-34's per-chart σ scale.** PM1 shows σ₁ = 0.625 misstates P(neither) by −9 to +6 pp and that the needed scale
   differs by chart (0.77-1.23); a prequential per-chart scale is untested, and a residual slope of 0.92-0.99 remains
   in 12 of 30 cells after an in-sample rescale.
7. **The corrected protected/weak rule.** Its weak-first calibration has only exploratory checks (STR-X8)
   [atlas 04 §2].
8. **BTC-only structure effects.** Failed close breaks and k = 2.0 displacement continuation are BTC-only; whether
   they hold on new BTC data and other crypto is Phase 6 work [E7 S8, S12].
9. **Minute-scale FVG reaction.** One external study shows about +5 pp at minute scale; not tested here with costs
   [KB08 §0 row 3].
10. **Candlestick patterns.** Never tested by the team; the only evidence is one exposure-matched preprint.
11. **Everything that needs data the project does not have:** true volume at price, aggressor side, order-book depth,
   options and open interest. AMT's mechanism claims and every order-flow reading of the schools stay untestable here
   [atlas 07 §1.2].

---

## 17. Sources

**Internal (primary for this document).**
- Governing: `dev-notes/brief/APEX_INFINITY_SPEC.md` (§1.3, §4-§6, Part XXII §30); `apex/APEX_ARCHITECTURE.md` (§3.1,
  §7.1, §10.6, §20.2 R-6, R-10, R-12, R-80, A-8); `apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`
  (rows 20-51, 61-88, 108-126, 159, 172, 183); `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- Knowledge base: KB07 `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md`; KB08 `08_ICT_AND_SMC/ICT_AND_SMC.md` with checks
  I1, I2; KB09 `09_WYCKOFF/WYCKOFF.md` with check W1; KB05 `05_AUCTION_THEORY/AUCTION_THEORY.md` with check A1; KB06
  `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` with check S1 and KB10 `10_PRICE_ACTION/PRICE_ACTION.md` with check P1
  (read against the decisions after drafting); agent 3 `03_LIQUIDITY_DOL_RESEARCH.md`.
- Atlas (`apex/MARKET_KNOWLEDGE_BASE/`): `00_METHODOLOGY_OBJECTIVITY_MATRIX.md` (§0-§7, §11), `04_market_structure.md`
  (§2, §7), `07_auction_market_theory.md` (§1.2, §2, §7); `05_ict_smc.md` and `06_wyckoff.md` through KB08, KB09 and
  atlas 00.
- Experiments (`apex/research/experiments/`): E7 (Q1-Q6, B0, B1, S6-S17, A11.3, C2, R10); E10 (H1, H3.1-H3.2); E16
  (headline, A, B.1-B.10, Part D); E2 results `apex/validation/python/experiments/E2_signals/out/summary.md`; E3, E6,
  E8 as cited through KB07, KB08 and the ledger.
- Study lens reports (`dev-notes/study/`): price_action, amt_profile, classic_levels, ict_struct, ict_pd, ict_liq,
  ict_time, smc_impl, skeptic, academic_sr, wyckoff_sd, as cited through atlas 00 (as recorded).
- This document's check: `agents/checks/pm1_range_choice_race.py` and `pm1_range_choice_race.out.txt` [PM1].

**Peer-reviewed [PR]** (verification as given by the citing document).
- Osler, C. L. (2000). Support for resistance: technical analysis and intraday exchange rates. FRBNY Economic Policy
  Review 6(2). (study-verified, atlas 00 §11)
- Osler, C. L. (2003). Currency orders and exchange rate dynamics. Journal of Finance 58(5). (study-verified)
- Osler, C. L. (2005). Stop-loss orders and price cascades in currency markets. Journal of International Money and
  Finance 24(2). (study-verified)
- Kavajecz, K. A. & Odders-White, E. R. (2004). Technical analysis and liquidity provision. Review of Financial
  Studies 17(4). (study-verified)
- Lo, A. W., Mamaysky, H. & Wang, J. (2000). Foundations of technical analysis. Journal of Finance 55(4). (as recorded)
- Brown, S. J., Goetzmann, W. N. & Kumar, A. (1998). The Dow theory: William Peter Hamilton's track record
  reconsidered. Journal of Finance 53(4). (as recorded)
- Zapranis, A. & Tsinaslanidis, P. (2012). Identifying and evaluating horizontal support and resistance levels: an
  empirical study on US stock markets. Applied Financial Economics 22(19):1571-1585. (as recorded, via KB10 §17)
- Glattfelder, J. B., Dupuis, A. & Olsen, R. B. (2011). Patterns in high-frequency FX data: discovery of 12
  empirical scaling laws. Quantitative Finance. (study-verified, full text)
- Filimonov, V. & Sornette, D. (2012). Spurious trend switching phenomena in financial markets. European Physical
  Journal B 85:155; arXiv 1112.3868 (2011): leg-end signatures appear in random walks. (web-verified, Phase 3b)
- Gao, L., Han, Y., Li, S. & Zhou, G. (2018). Market intraday momentum. Journal of Financial Economics.
  (study-verified, via KB08 §12)
- Andersen, T. G. & Bollerslev, T. (1997, 1998); Engle, R. F. & Sokalska, M. E. (2012); Dacorogna, M. M. et al.
  (1993): intraday volatility patterns. (study-verified, via KB08 §12)

**Preprints [PRE].**
- Taylor, V. (2026). Evaluating the predictive validity of ICT's AMD model on CME E-mini NASDAQ-100 futures. arXiv
  2610.35887. (paper-index abstract, KB08 §12; title, 484 signal days and the "no information beyond the daily trend
  regime" finding web-verified, Phase 3b; arXiv record opened by the CR-6 pass, 2026-12-17)
- Mesfin, M. (2026). arXiv 2605.04004 (paper-index abstract); Tangirala (2026) SSRN 7483658 (44 open-source SMC
  detectors; study-verified abstract); Barot (2026) SSRN 7148099 (FVG trading test; study-verified). (KB08 §12) The
  CR-6 pass (2026-12-17) opened the arXiv record of Mesfin and the SSRN pages of Tangirala and Barot; titles, authors,
  dates and headline numbers are in KB08 §12.
- Darmanin, A. (2026). Retail Trader's Ruin: An Anatomy of Popular Signal Failure. arXiv 2607.20093: exposure-matched
  tests of trend, oscillator, candlestick, volume and calendar families. (study-verified; title web-verified, Phase 3b)
- Batchelor, R. & Ramyar, R. (2006). Magic numbers in the Dow. Cass Business School working paper (Fibonacci ratios
  in DJIA trends, 1914-2002). (as recorded; web search found the working paper only, no journal version; Phase 3b)

**Educational [EDU].**
- Pruden, H. O. (2007). The Three Skills of Top Trading (Wyckoff method). (search-verified KB09)

**Practitioner hypotheses [PH].**
- Huddleston, M. J. ("The Inner Circle Trader"): mentorship videos and posts defining FVG, OB, breaker, MSS, OTE,
  killzones, AMD, IPDA. Primary material not opened; definitions as frozen by atlas 05. (unverified, KB08 §12)
- Steidlmayer, J. P. (1985), Market Profile; Dalton, J. F. (1990), Mind Over Markets: AMT and Market Profile
  definitions; the 80% rule's attribution is unverified. (as recorded, KB05)
- Brooks, A.: bar-by-bar price action and breakout probabilities; Bulkowski, T.: pattern statistics; Seiden/OTA:
  supply/demand zones; Fibonacci, Elliott and harmonic practitioners. (as recorded, atlas 00 §3.3, §3.7)

**Official documentation [DOC].**
- TradingView Pine Script v6 reference: `ta.pivothigh` tie behaviour, `request.footprint()` plan limits, as recorded
  in atlas 00 §3.2 and §5 and LEDGER 20.

**Phase 3b verifier note (2026-12-12).** The writer ran no web search. The verifier checked these references with
generic web searches (bibliographic details only; findings stay as recorded): Filimonov & Sornette (EPJ B 85:155,
2012; year corrected from the arXiv year); Batchelor & Ramyar (2006), a working paper (moved from [PR] to [PRE]);
Taylor (2026) arXiv 2610.35887; Darmanin (2026) arXiv 2607.20093 (title added); Gao, Han, Li & Zhou (2018) JFE
129(2):394-414; Mesfin (2026) arXiv 2605.04004; Brown, Goetzmann & Kumar (1998) J. Finance 53(4):1311-1333; Kavajecz &
Odders-White (2004) RFS 17(4):1043-1071. The verifier also re-ran `checks/pm1_range_choice_race.py` (see the PM1
section) and the A1 check of KB05 (byte-identical output).
