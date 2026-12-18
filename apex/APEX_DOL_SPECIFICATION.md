# APEX ∞ · Draw-on-Liquidity Specification

- **Status:** Phase 4 specification of the DOL model. It is subordinate to `apex/APEX_ARCHITECTURE.md` (cited "ARCH §n") and to `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (cited "row N", "C-NN"). Where ARCH leaves a detail open, this document fills it and says so. Where it found an inconsistency, it does not diverge silently: the item is listed in §16 "Architecture issues" with the resolution used here.
- **REMOVED by R-106 (user decision 2026-12-16; ARCH §20.2 R-106):** M19, M22 and M23 are not built. Every reference below to M23's qualified states, markers, the live scenario, the stop or the marked-level set (the §1 table row on entries, §4 item 4, the Classic look's live-scenario branch, the marker wording of the alert notes, the M23 row of the interface table) and to M22's structural stop is kept for the record and binds nothing. The DOL model itself stands. The shown DOL is R-19's (`m17.czSide`; R-106 item 5), alert classes 8 and 9 become "New DOL target" and "DOL target reached" (default ON), and every message says "not a trade signal".
- **Written:** 2026-12-03 by the DOL specification writer (Phase 4).
- **Governing specs:** APEX ∞ Part IV §7-7.7 (`dev-notes/brief/APEX_INFINITY_SPEC.md`); APEX ULTIMATE §4.1-4.8 where not overridden. Control document: `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` (row "7.4 A 14-state liquidity machine").
- **Scope (modules):** M04 Liquidity Database, M05 Clustering, M06 Lifecycle, M07 (only as a target source), M17 DOL Ranking, and the DOL-facing parts of M21 (prior, level learner, K4 gate), M24 (DOL alert classes) and M25 (target displays). M22's structural stop and M23's marker are referenced, not specified.
- **Evidence:** experiments E1-E17 (`apex/research/experiments/`, cited "E6 D.2" etc.), the ledger, the atlas, `WORKSPACE_INSPECTION.md` (WI) and the production base `indicators/dol_engine.pine` (DOL v2 after the 46-fix overhaul; "v2 Lnnn").
- **Verification flags** (ARCH §1.3, reconciled 2026-12-05): E1, E3, E4, E5, E6, E7, **E8**, E9, E10, E11, E12, E15, E16, **E17** are R10-verified with corrections (VC; E10 and E11 on 2026-12-04; E17 by R10 + R10b on 2026-12-04, [P-E17] resolved 2026-12-05: the per-H surfaces stand and must be fitted per instrument (R10.5), the structural-stop geometry reproduces, invalidation = boundary only stands as absence of evidence). E14 is VC (R10 2026-12-04, PineTS only: every Pine mechanic stays unverified on TradingView until the user's compile and Bar Replay); E13 is VC on DOL v2 and not yet run on APEX: no "no repaint" wording before VALIDATION_PLAN AC-4/AC-7. Pending: **[P-E2]** (the E2 C3 citations only).
- **Nothing here is a new result.** Every number is quoted from a named report section or "computed here" from published coefficients.

---

## 0. Summary

1. **The DOL is geometry plus bookkeeping.** Across E3, E6, E8, E15 and E17 the only *detected* information about *which* level price reaches within H bars is its **distance in ATR14** (per-type effects up to about 5 pp are not excluded; E8 R10.5 #4). The volatility regime (lvr) and the time of day move the *level* of every candidate's reach probability together; they never reorder candidates (E3 B.6, R10.4; E8 D.1; E15 HEUR2). Level type, hierarchy, age, freshness, touches, EQ, stack, confluence, HTF alignment, momentum, prior sweeps and FVG type all have weight 0 (E3 D.2; E8 D.1; rows 36-60, 147-152). E17's GENERIC benchmark agrees (R10.4, descriptive, run after TEST): the selected pool is touched no more often than an arbitrary level at the same ATR distance, so a reach probability means "price reaches this distance within H", not evidence that liquidity attracts price. Its ±0.03 CITL tolerance cannot exclude a pool effect of about 2-3 pp, and the only consistent sign is a small barrier tendency on 15m at H ≥ 40 (pools touched 1.4-2.7 pp less on TEST, 0.6-2.1 pp less on WF-dev, one dataset).
2. **Candidate database (M04):** 12 source families, one immutable identity key per candidate, merge-at-creation within 0.10·A for same-side point levels, an external registry for far levels, HTF-FVG parking, ejection beyond 15·`atrE`, a 40-candidate budget trimmed farthest-first (§3).
3. **Clustering (M05):** bounded-span regions (span ≤ 0.75·A) with identifiable members. Regions are attributes and a display de-duplicator, never evidence (§4).
4. **Lifecycle (M06):** the 14 APEX ∞ states with E6's universal parameters N = 3, K = 3, M = 11, WP/SR boundary 0.33·A, no evidence-based expiry. Every transition is bookkeeping; none writes a score, rank, direction or probability (§5, E6 Part D-E).
5. **Sweep bookkeeping:** one sweep definition engine-wide (strict trade-through on the tick grid), subtypes as reason codes, one event per side per bar (§6).
6. **Attractiveness and path resistance are separate.** Attractiveness is the frozen reach prior; path resistance is a set of zero-weight counts in the route (§7).
7. **Ranking (M17):** within each side by the frozen prior (= distance order); a best target per side with a challenger rule; the leading destination is the side whose best target is nearer in reach terms; "Approaching" = prior ≥ 0.5 (§8).
8. **Draw Score:** a K2 temporal-percentile rank of the best target's logit-prior over the last 500 bars, printed "DS n (rank)", never with "%" (§9).
9. **Calibrated reach probability:** prior hierarchy (RESEARCH E3 B.7 5m-like curve on EQIDX/ENERGY ≤ 15m at H = 60, zero-drift p₀ elsewhere) + OE50 level learner; a "%" appears only as K4 after this chart's compound gate passes for that outcome and H (§10; ARCH §10).
10. **Destination and reversal are separate processes.** No sweep subtype earns reversal or continuation credit beyond geometry (E6 B.2 0/42; E3 H2) (§11).
11. **Each target outputs** price, direction, ticks, ATR, typed score/probability, reason codes, state, competing destination, invalidation, reliability and evidence tags (§12).

---

## 1. The five separate questions (APEX ∞ §7; ULTIMATE §4.8)

| Question | What APEX answers | Owner | Evidence |
|---|---|---|---|
| Where may price travel? | Reach estimate per candidate within H bars; best target per side; leading destination | M17 (+ M21 level) | E3 B.6-B.7; E17 T2 |
| Why would it travel there? | Not modelled. No "pull" or "force" is claimed (∞7.5). Reason codes describe the level, they do not explain the move | — | E3 H6; E8 D.1 |
| Will it continue after reaching the area? | Lifecycle labels (Accepted, Consumed) as bookkeeping; the post-event outlook is the same reach geometry recomputed from the new state | M06, M17 | E6 B.2; E3 H2 (ACC inconsistent across TFs) |
| Will it reverse after reaching the area? | Lifecycle labels (Rejected, Reclaimed, Failed breakout) as bookkeeping; no reversal credit | M06 | E6 B.2 (0/42); E3 H2; E16 B.9 |
| Does an entry exist now? | Not a DOL question. A liquidity destination is never an entry (row 159). Entries exist only as M23 qualified states with their own checks | M23 | E2 C3 [P-E2]; E15 (c) 0/12; E16 0/59 |

---

## 2. Units and notation

- TR, A = ATR14 (Wilder RMA 14 of TR, chart TF), Ā = RMA(TR, 100), lvr = ln(A/Ā), `atrE` = max(A, ATR200) (v2 L926-930; used only for ejection and re-entry distances). H = selected horizon in chart bars (ARCH §17.3). Ledger 3.1.
- For candidate i at confirmed bar t: P_i = level price (point level) or **near edge** (zone), on the tick grid. Side σ_i = +1 above price (buy-side), −1 below (sell-side), fixed at confirmation (ARCH §6.1).
- **Distance:** d_i = abs(P_i − C_t)/A_t (L2). **Ticks:** k_i = round(abs(P_i − C_t)/`syminfo.mintick`). **Points:** Δ_i = P_i − C_t (signed). **Clamped distance:** d̃_i = clamp(d_i, 0.25, 6).
- **Lifecycle ATR:** A′ = A_{t−1} (known at the bar open), as in E6 A.2 and ARCH §6.2. A post-sweep record freezes A_w = A_{ts−1}.
- **Trade-through (the one sweep definition, spec ∞7.4):** for side +1, `high > P`; for side −1, `low < P`; equality is not a hit (E3 A.0; row 62). On the tick grid this equals "≥ P + 1 tick", so it is the same event as O1 and the O7 target fill (ARCH §10.1, §12.8). It applies to every kind, zones included (§16 AI-17).
- **Touch:** `high ≥ P − tick and high ≤ P` (side +1; mirrored), ARCH §6.2.
- Typed numbers and levels follow ARCH §7: K1 score, K2 rank, K3 model estimate, K4 calibrated probability, R realised rate; L1-L5. Only `f_fmtProb` prints "%".
- Pine has no bitwise operators. Reason-code bits are tested arithmetically: `f_has(rc, b) => math.floor(rc / b) % 2 == 1` with b a power-of-two constant ≤ 2²⁴; set with `rc += b` only when not set.

---

## 3. The candidate database (M04)

### 3.1 Candidate types

Kinds and sources are ARCH §6.1's enums. Kind mapping to v2: **KD_FVG_UP = v2 kind 2 "BUFVG"** (bullish gap, below price, side −1, near edge = top); **KD_FVG_DN = v2 kind 3 "BEFVG"** (bearish gap, above price, side +1, near edge = bottom). E3 A.0 uses the same convention. Every type carries **weight 0**: type is a name and a reason code (E3 H6; E8 D.1 "0 of 33 Holm"; R10.6: per-type effects below ≈ 5-8 pp not excluded).

| # | Type (kind · src) | Spec | Rule (BSL shown; SSL mirrored) | Knowable, inserted at bar t | Route | Day-Trading default | Evidence |
|---|---|---|---|---|---|---|---|
| T1 | Chart swing · `SRC_SWING` | ∞7.1 structural; U4.1-4.2 | fractal pivot p = 5, leftmost wins: H_i > max(H_{i−5..i−1}) and H_i ≥ max(H_{i+1..i+5}); hand-coded (`ta.pivothigh` tie rule undocumented, E7 §E) | t = i + 5 | pool | ON | E7 S2; E3 SW; E6 A.2; row 42 |
| T2 | STF / HTF swing · `SRC_STF`, `SRC_HTF` | ∞7.1; U4.1 | pivot p = 3 on the context TF, from the `[1]`-shifted R2/R1 tuples (C-16) | the first chart bar of the HTF period after the confirming HTF bar (the only chart bar that can have traded it, so the insert-time check below suffices) | registry | ON | row 43; E3 H6 (hierarchy 0) |
| T3 | PDH/PDL, PWH/PWL, PMH/PML · `SRC_PD/PW/PM` | ∞7.1 daily, weekly, monthly | prior completed period's high/low from R4-R6 `[high[1], low[1], time[1]]`, `lookahead_on`; on charts ≥ D from the chart's own `high[1]/low[1]` (ARCH §16.1) | first chart bar of the new period (new-period flag from the request's own `time[1]`) | registry | PD, PW ON; PM in Swing | rows 36-38; E3 H1 (geometry only); E8 P1a-b |
| T4 | Session H/L · `SRC_ASIA/LDN/NYAM/NYPM/CUSTOM` | ∞7.1 sessions; ∞14 | M12 trackers in home IANA zones (Asia 09:00-13:00 Asia/Tokyo; London 07:00-10:00 Europe/London; NY AM 09:30-12:00, NY PM 13:30-16:00 America/New_York); exactness test per day; R7 intrabars when inexact; else flagged **APPROX** | close of the chart bar containing the session end (E8 D.2.3) | registry | ON on ≤ 1h | row 40; E8 B.2, D.2 (VC) |
| T5 | Opening range OR15/OR30 · `SRC_OR` | U4.1 | H/L of the first 15/30 min of NY cash, only from ≤ 15m data (chart or intrabars) | close of the bar containing the OR end | registry | OFF | row 41; E8 D.2.3 |
| T6 | Range edge · `KD_RNG_H/L`, `SRC_RANGE` | ∞7.1 range boundaries | E7 S15 box: starts on an NR7 bar, box = [min L, max H] of the last 10 bars, extends while within 7 bars of the latest NR7, then freezes | the freeze bar, if the box has not broken | pool | ON | E7 S15 (box edges are DOL levels, weight 0) |
| T7 | Equal highs/lows | ∞7.1; U4.1 | **not a kind:** a point pool whose merge count `eqCount` ≥ 1 (tolerance 0.10·A, = E7 S4's EQH/EQL tolerance) | at the merge | — | ON | row 44; C-19 (weight 0 pending LIQ-E3) |
| T8 | Clustered liquidity | ∞7.1; U4.4 | **not a kind:** an M05 region (§4) | rebuilt each bar | — | — | rows 57-59 |
| T9 | Chart FVG · `KD_FVG_UP/DN`, `SRC_IMB` | ∞6.1, ∞7.1 imbalance | bullish: `low_t > high_{t−2}`, gap ≥ 0.15·A_t (v2 `fvgMin`), v2 quality ≥ 0.45 as a **clutter filter** (row 78; formula MATH F-11b, kept by ARCH §20.2 R-10; HTF FVGs ungated); zone [high_{t−2}, low_t]; void merge of same-direction runs (M07, row 79) | t (third candle's close) | pool | ON | rows 45, 77-80; E3 H4a (= a random level at the same distance) |
| T10 | HTF FVG · `KD_FVG_*`, `SRC_HTF` | ∞6.1 | from the R1 tuple (5 FVG elements, v2 `f_htfFvg`) | first chart bar after the HTF FVG's third candle closes, if price is outside the gap | pool if `atrE` distance ≤ 15, else `imPark` | ON | row 46 |
| T11 | Order block / breaker · `KD_OB_*`, `SRC_IMB` (+ `RC_BREAKER`) | ∞6.2, ∞7.1 selected OB | v2 step 8 (OB) and step 7 (breaker; definition RESEARCH: the v2 rule reproduces 11-24% of template breakers) | as v2 | pool | OFF | rows 47, 82-83 |
| T12 | Opening gap NDOG/NWOG · `KD_GAP`, `SRC_IMB` | ∞6 | gap across the CME daily halt (NDOG) or the weekend (NWOG), size ≥ 0.10·PDR; candidate price = the pre-gap close (full fill); futures and equities only | first bar after the break | pool | OFF | row 50 (study +7.4 pp, z 2.2, n 188: not a weight) |
| — | Developing day/week/session H/L | ∞7.1 developing | state 1 "Discovered": running extreme of an open window (M12) | every bar | **never a candidate** | Detailed only, "provisional" | row 39 |
| — | Provisional pivot | — | state 2: a pivot with 1…p−1 right bars (M03) | every bar | **never a candidate** | Detailed, optional | E6 D.2 |
| — | Internal p = 3 pivot | ∞7.1, U4.3 | M03 structure label | — | **not a candidate in v1** (ARCH §8.1; §16 AI-15) | — | no reach test exists for p = 3 levels |

Swing and Scalping styles switch sources on/off per ARCH §17.2 (data, not code paths). Not built in v1 (ledger OPTIONAL-OFF items absent from ARCH §17.5): IRL/ERL (row 48), round numbers and IPDA names (row 49), midnight/session opens as anchors (row 51); see §13 and §16 AI-14.

### 3.2 The record (`Liq`, ARCH §6.1) against APEX ∞ §7.2

| ∞7.2 field | `Liq` field | Definition | Level |
|---|---|---|---|
| Candidate ID | `id` (run-local) + **key** (kind, `keyTk`, `formT`) | §3.3 | — |
| Source category | `src` (display source) + source bits in `rc` | merged sources each set a bit (§12.3) | L3 |
| Direction | `side` | +1 above / −1 below, fixed at confirmation | L1 |
| Price | `price` | point: the printed extreme; zone: the near edge (cropped in state 11) | L1 |
| Upper / lower boundary | `top`, `bottom` | zone: the live (cropped) bounds. Point level: `bottom = P`, `top = P + 0.20·A_conf` for BSL (`top = P`, `bottom = P − 0.20·A_conf` for SSL), v2 `zoneATR`; **display depth only**, never used in a distance or hit rule | L1/L2 |
| Original range | **`oTop`, `oBot`** (added, §16 AI-8) | zone: bounds at formation (fill is measured on them); point: as `top/bottom` at creation | L1 |
| Formation timestamp | `formT` | pivot: `time` of the pivot bar; window levels (PD/PW/PM, sessions, OR, range edges): the window's start time; FVG: `time` of the middle candle; HTF objects: the HTF bar time from the tuple. Deterministic on every reload | L1 |
| Confirmation timestamp | `confT` | `time_close` of the chart bar at which the candidate became knowable | L1 |
| Age | `bar_index − confBar` (bars); trading days from M12's day counter | display and the `RC_FRESH` code only | L2 |
| Number of touches | `touches` | touch episodes (§5.2); attribute, weight 0 (E3 H5) | L3 |
| Cluster membership | `regionId` | M05, rebuilt each bar | L3 |
| ATR-normalised distance | `dAtr` | d (M17 cache) | L2 |
| Tick-normalised distance | `dTk` | k (M17 cache) | L2 |
| HTF relevance | `tfSec` | source TF in seconds; `RC_SRC_STF/HTF` | L1 |
| Prior sweep count | per side, not per candidate: same-side first trade-throughs in the last 24 bars (E3 H6 definition) → `RC_PRIOR_SWEEP` | a live pool has never been swept (its first trade-through ends it) | L3 |
| Current state | `st`, `stBar` | §5 | L3 |
| Invalidation condition | rule, not stored | §12.1 field 13 | L3 |
| Expiration condition | rule, not stored | budget trim and ejection (§3.4); no age cap by default | L2 |
| — | `maxAway` | zones: max distance price has moved away from the near edge since creation, in A′ (origin lockout) | L2 |
| — | `fill` | zones: max penetration share of the original range | L2 |
| — | **`lastTouch`** (added) | bar of the last touch episode | L3 |
| — | `pPrior`, `rank` | M17 caches (K3, K2) | L4 |

Removed from v2 `Level` (ARCH §6.1): `prox`, `fresh`, `conf`, `dens`, `draw`, `mult`, `score`, `coil`, `induce`, `inner`, `hlMult`, `qual` (kept only on the M07 `Zone` tracker as a clutter filter).

### 3.3 Identity and de-duplication

- **Key.** key = (kind, `keyTk`, `formT`) with `keyTk = math.round(P₀/syminfo.mintick)` and P₀ the price at creation. The key is computed once, when the candidate is created (state 3), and is **immutable**: an outward merge or a zone crop moves `price`, never the key (§16 AI-7). Alerts, the marked-level set (ARCH §12.2), the dead-keys ring, ledgers and registry re-entry all use the key, never `id` (ARCH §6.1; atlas 18 F19 (c)).
- **Merge class.** Point levels on the same side form one class: {KD_BSL, KD_RNG_H} and {KD_SSL, KD_RNG_L}, whatever the source. Zones (FVG, OB, GAP) never merge with point levels (they are grouped by M05) (§16 AI-9).
- **Merge at creation** (v2 `f_findLiq` / `f_mergeAt` / `f_mergeLiq`, L1183-1230; E6 D.1; row 53). A new point candidate at price x, inserted at bar t:
  1. Find the live candidate j of the same class with the smallest gap g = abs(P_j − x), subject to g ≤ 0.10·A_t (an exact equal always qualifies).
  2. If none: create a new `Liq` (state 3).
  3. If found, merge into j and create nothing:
     - **Same print:** abs(x − P_j) ≤ 0.5 tick **and** the print's chart bar is j's own candle (or lies inside j's STF/HTF candle) → no EQ count (v2 L1202-1204).
     - **Equal print:** otherwise, for chart prints only (`countEq`: chart swings and range edges), `eqCount += 1`. Registry re-entries never count (v2 passes `countEq = false`; ARCH §20.2 R-11).
     - **Outer print:** if x is beyond P_j by more than 0.5 tick (above for BSL), shift `price`, `top`, `bottom`, `oTop`, `oBot` and `anchorBar` outward to the new print. The key does not change.
     - Set x's source bit in `rc`. The v2 tier upgrade becomes this attribute only (ARCH §6.1).
     - Ties: the earliest-created member wins; a re-merge that changes no field is not counted as a merge (ARCH §20.2 R-4).
     - Observed: 40.2 / 39.0 / 22.9% of candidates merge here (1h / 15m / 5m, E6 D.1). The 0.10 tolerance itself is not calibrated (row 53).
- **Validity at insertion** (a candidate must be untraded when it enters):
  - pivots and window levels: untraded by construction on their own window (ARCH edge E-5), checked by `high_t ≤ P` (BSL) on the insertion bar;
  - registry and HTF objects anchored in the past: v2 `f_anchorScan` must return `valid` (no chart bar since the end of the formation window, for HTF FVGs since `confT`, traded through; ≤ 300 bars, older bars are assumed untraded) and `high_t ≤ P` (ARCH §20.2 R-11);
  - a level whose formation window contains a HOLE bar is not inserted and pushes no dead key (ARCH §20.2 R-3);
  - the key must not be in the dead-keys ring (64 entries, FIFO, no duplicates; keys enter it at the first trade-through, state 7b or 8, at zone delivery, state 12, and on an arrival-guard rejection, never on 9, 10, 12 AH, 13, 14, a raid-drop or an eviction; one write path `f_pushDead`, ARCH §20.2 R-2).
- **Zone de-duplication:** consecutive same-direction chart FVGs from one impulse void-merge into one zone (`nMerged`; 15-22% of FVGs occur in runs, atlas 05 #6). A chart FVG and an HTF FVG remain two candidates (two candles, two events); M05 groups them and the display shows the region once.
- **Display source** of a merged pool: a fixed naming order, PM > PW > PD > session > OR > HTF > STF > range > swing. It is a name, not a tier: no number reads it.

### 3.4 Registry, parking, re-entry, ejection and budget

| Rule | Value | Owner, step | Source |
|---|---|---|---|
| Pool cap | 40 live candidates (`lqPool`) | M04, E6 | v2 `poolMax`; ARCH §6.4 |
| Registry | `lqReg` ≤ 60 `Ext` (+ `formT`): STF/HTF pivots, PD/PW/PM, sessions, OR. Pushed when untraded; each entry dropped on its own trade-through (checked every bar at E3, v2 step 4) | M04 push (E6), M06 raid-drop (E3) | v2 `f_pushExt` L1304-1336; row 43 |
| Registry eviction | over 60: evict the **farthest** in `atrE`; no lifecycle event, no dead key (ARCH §20.2 R-6) | M04 | ARCH §6.1 (replaces v2's tier-decay key, L1975-1984; row 128) |
| Re-entry | when τ mod 5 = 0 (τ = floor(`time`/tf_ms)) or a registry entry was pushed this bar: each entry with abs(px − C_t)/`atrE` ≤ 10 is inserted through the merge path (`countEq = false`), keeping its key, in registry order (oldest first), with `RC_REENTRY`. Registry sources reach `lqPool` **only** this way. If the pool is full, it enters only if it is **strictly** nearer than the farthest pool member other than T₊/T₋ (which is then trimmed, state 14), so trim and re-entry cannot churn (ARCH §20.2 R-4) | M04, E6 | ARCH §4.2 E6; principle 6 (v2 used `bar_index % 5`); §16 AI-10 |
| Ejection | a live candidate with abs(P − C_t)/`atrE` > 15 → state 13. HTF zones → `imPark`; registry-backed pools → removed (the registry entry survives and can re-enter); everything else → terminal | M04, E6 | v2 `ejectD` = 10 × 1.5; E6 D.2 state 13 (ejected 0.2-0.5% on 1h, 1.8-3.0% on 15m, 6.8-7.8% on 5m) |
| Parking | `imPark` ≤ 30 HTF zones (`st` 3, keeping `maxAway`, `fill` and key); price events continue (Z2-Z4 only: crop or delivery, §5.3); re-entry at `atrE` distance ≤ 10 is tested on every engine bar, with `RC_REENTRY`; over 30: evict the farthest, event 14 (ARCH §20.2 R-4, R-6) | M06 (events, E3), M04 (re-entry, E6) | v2 step 12 L2016-2060; §16 AI-16 |
| Budget trim | while `lqPool` > 40: remove the live candidate with the largest d, never the incumbents T₊/T₋ → state 14 Expired; ties: the larger key goes (ARCH §20.2 R-4) | M04, E6 | ARCH §6.2; E6 D.2 state 14 ("resource rule, not evidence") |
| Age cap | none by default (optional input in Advanced, off) | M04 | E6 B.6: no age 0-2,000 bars is reached differently from a random level at the same distance and hour; older levels (5m: beyond ≈ 2,000 bars, ≈ 7 trading days) were not tested, so there is no evidence for or against a cap. Because there is no cap, the target depends on the loaded history (ARCH §20.2 R-67, R-69) |
| Segment break | on a bar flagged HOLE by M01 (> 4 h gap net of the template's scheduled breaks, MATH F-06; ARCH §20.2 R-25): every pool, park and watch object confirmed before the hole → state 13, with an event and **no dead key**; every registry entry is dropped silently. Missing bars may hold a trade-through, so the level's status is unknown. An arriving level whose formation window contains the HOLE is not inserted (ARCH §20.2 R-3) | **M06, at the start of E3**, before any price event (§16 AI-19) | E6 D.2 state 13; E3 A.0 (no window may cross a segment) |

### 3.5 Per-bar order (inside `if barstate.isconfirmed and dataOK`; ARCH §4.2)

1. **E3 (M06):** segment-break invalidation → price events on `lqPool`, `imPark` and `lqWatch` **as they stood at the end of t−1** (edge E-5) → registry raid-drop → dead keys.
2. **E4 (M03):** pivots confirmed at t; range box; EQ marks.
3. **E5 (M07):** FVG detection, void merge, iFVG; zone targets handed to M04.
4. **E6 (M04):** inserts in a fixed order (chart swings, range edges, chart FVG, HTF FVG, registry pushes for STF/HTF/PD/PW/PM/sessions/OR, then re-entry and park re-entry); promotion 3 → 4 of candidates inserted on an earlier bar that pass the origin lockout; ejection; budget trim; registry and park caps.
5. **E7 (M05):** regions.
6. **E10 (M17):** distances, prior, ranks, best targets, leading destination, Approaching, Draw Score ring, path resistance, ETA50.

Fixed insert order and descending removal loops make the pool's content deterministic for a given bar sequence. This order governs ARCH §4.2 E6 (ARCH §20.2 R-4). Inside E3 the order is: segment break → `lqPool` → `imPark` → `lqWatch` as of t−1 → append this bar's new watches → `lqReg` raid-drop (ARCH §20.2 R-7).

---

## 4. Clustering (M05)

### 4.1 Tolerance choice (APEX ∞ §7.3 "investigate")

| Option | Decision | Reason |
|---|---|---|
| ATR-scaled tolerance | **adopted**: merge 0.10·A (at creation); region span 0.75·A (each bar) | every tested quantity is in ATR14 units (E3 A.0, E6 A.2); 0.10·A is E7's EQH/EQL tolerance; 0.75·A is v2 `clusATR` (BUILD_PLAN S7) |
| Fixed tick tolerance | as a floor only: equal prices always merge | not scale-free across instruments |
| Percentage tolerance | rejected | depends on price level, not volatility |
| Dynamic volatility tolerance | implicit: A is a 14-bar volatility; regions are recomputed every bar with A_t | merges are permanent, so they use A at creation |
| Hierarchical grouping | rejected | hierarchy carries no detected reach information (E3 H6; E8 0/33; per-type effects up to about 5 pp not excluded, E8 R10.5 #4) |
| Distance-based (single linkage) | rejected | chains drift without bound; the bounded span (LFP P14, WI) does not |
| Stability as volatility changes | **NOT RUN**; pre-registered as DOL-P1 (§14) | spec ∞7.3 asks for it; no experiment measured it |

Neither tolerance is calibrated (rows 53, 57). Both are bookkeeping: no number reads region membership.

### 4.2 Algorithm (per side, every confirmed bar; O(P log P))

1. Take the side's live candidates (states 3-6 and 11, pool only), sort by distance from C_t ascending.
2. Open region r at the nearest candidate: lo = hi = its price.
3. Walk outward. A candidate joins r while its price lies within 0.75·A_t of r's **first** member (bounded span, so no chaining); otherwise it opens a new region.
4. At most 40 regions in total, which the 40-entry pool already implies (no separate cap logic; ARCH §20.2 R-13).

### 4.3 Region attributes (`Region`, ARCH §6.1) and their use

| Attribute (spec ∞7.3 / U4.4) | Definition | Use |
|---|---|---|
| Centre, width | (lo + hi)/2; hi − lo (≤ 0.75·A) | display |
| Members | `nMembers`; primary member = the member with the highest `pPrior` (the nearest) | display de-duplication |
| Independent formations | `nIndep` = distinct `formT` among members; EQ prints reported separately as Σ`eqCount` | reason code `RC_REGION_MULTI` when nIndep ≥ 2 |
| Source diversity | `srcMask` = union of members' source bits; diversity = number of source families: structure {SWING, STF, HTF}, calendar {PD, PW, PM}, session {sessions, OR}, range, imbalance (any zone member) (ARCH §20.2 R-13); families are counted per member, and a zone member counts in the imbalance family only, so a lone HTF FVG is one family (ARCH §20.2 R-57) | reason code `RC_CONFLUENCE` when ≥ 2 families (a count, never a "strength") |
| Age distribution | min and max member age (bars) | tooltip |
| Touch distribution | Σ touches, max touches | tooltip |
| Distance to price | d of the primary member | display |
| Prior interactions | Σ touches + same-side trade-throughs inside [lo, hi] in the last 24 bars | tooltip |

- **Use:** reason codes and display only. The Detailed top-N list shows **one line per region** (its primary member, "+2 in region"), so one price area is never shown as several independent targets (∞7.3 "do not count correlated or duplicate levels as independent evidence"). Ranking, Draw Score, probes and markers work on candidates, never on regions, so a cluster never adds weight anywhere.
- **Removed:** v2 `f_stackSide`'s "outermost is the draw" demotion (inner × 0.70) and stack counts as weight (row 58: 1h −1.90 [−4.59, +0.86]; 5m +2.11, Holm 0.088; the 1h IS sign is BTC).
- **Known limit:** a chart FVG and an HTF FVG from one impulse have different `formT` and count as two formations in `nIndep`. Display only.

---

## 5. Lifecycle (M06): the 14 states

### 5.1 Parameters (universal on 5m-1h; E6 D.1, verified)

| Parameter | Value | E6 estimate (1h / 15m / 5m, IS [CI] {OOS}) | Status |
|---|---|---|---|
| Reclaim window N (closes incl. the sweep bar) | **3** | 3 [3,3] {3} / 3 [3,4] {3} / 3 [3,4] {3} | stable; per instrument 3-4 (4 on NQL 5m, 6B 5m; 3 vs 4 moves coverage ≈ 3 pp) |
| Acceptance K (consecutive closes beyond) | **3 (= N)** | plateau from 2-5; pre-registered estimand not identified | convention; acceptance is not level-specific (real J = placebo J) |
| Failed-breakout window M (bars after acceptance) | **11** | 11 [11,12] {12} / 11 [10,13] {11} / 11 [11,12] {11} | bookkeeping; K = 3 failure hazard 11.0-13.4% at the first bar after acceptance, falling to 2.9-4.5% by bar 10, = matched placebo (bar-1 excess +0.0 to +1.1 pp, every CI includes 0); q80 of the failure time 10 IS on every TF, 11 at 1h OOS (E6 R10, 12-04) |
| WP/SR boundary p | **0.33·A_w** | 0.319 / 0.333 / 0.343 | label only (WP = SR behaviourally) |
| Approaching | prior ≥ 0.5 (§8.5); guard d ≤ 0.33·H^0.57 | d50 ≈ 0.33·H^0.57 (pooled fit; β universal, per-TF d50/d80 universal in 6 of 8 (H, quantile) cells: not d50 at H = 5, which misses by 0.013 ATR and is universal in 0/30 bootstrap seeds, and not d80 at H = 20, which misses by 0.005 ATR, 7/30 seeds); √H rejected (β CIs 0.52-0.63) | ARCH §6.2, §8.3 |
| "Imminent" sub-flag | d ≤ 0.18 | d80(H = 3) ≈ 0.18 | reason code |
| Merge tolerance | 0.10·A | not calibrated | bookkeeping |
| Expiry | none (resource rules only) | no robust age effect. The pre-registered rule's 15m age-1-day hit is clock composition. 1h 5-9 days (side-specific S: IS −2.7 [−5.2, −0.00], OOS −5.6 [−9.2, −2.0]; 20/30 bootstrap seeds, 2/5 sampling phases; none with the pooled S) and 5m 1 day (14/30 seeds) are knife edges. None passes against the hour-matched baseline | E6 B.6 + R10.3 |

### 5.2 Representation

- **States 1-2** (Discovered, Provisional) are not pool objects: they are M12's running window extremes and M03's provisional pivots, shown only in Detailed, labelled "provisional", never ranked (ARCH §6.2).
- **States 3-6 and 11** live in `lqPool` (or `imPark` for parked HTF zones). **Live-target states** (eligible for ranking when in band, §8.1): **4, 5, 6, 11**. State 3 is live but not yet eligible.
- **States 7b and 10** live in `lqWatch` (`Watch`, ≤ 32 FIFO): the candidate has left the target set and only its post-sweep bookkeeping remains.
- **State 7a** is a `…Live` display flag, never written to `st` (§6.4).
- **Terminal states 8, 9, 12, 13, 14** remove the object. Each appends one lifecycle event; first trade-throughs (7b, 8) and zone delivery (12) push the key to the dead-keys ring; 9, 10, 12 AH, 13 and 14 never do (ARCH §20.2 R-2).
- **Touch episodes:** a touch increments `touches` only if `bar_index − lastTouch > 3` (E3 H5's episode separation); `lastTouch` is updated on every touch bar. Touch attributes update in states 4, 5 and 6 only; a touch never moves state 3 or 11 (ARCH §20.2 R-6).

### 5.3 Transitions (evaluated at a confirmed close; side +1 shown, side −1 mirrored with `low`/`<`)

**Point levels** (BSL, SSL, range edges, opening-gap fill level):

| # | From → to | Owner, step | Exact condition at bar t | Side effects |
|---|---|---|---|---|
| L1 | (1/2) → 3 Confirmed | M03 / M12 / M13 → M04, E6 | pivot gets its p-th right bar; window closes; HTF/STF tuple delivers a new pivot; validity checks of §3.3 pass | key, `formT`, `confT`, `confBar`; merge-or-create (§3.3) |
| L2 | 3 → 4 Active | M04, E6 of bar t ≥ insertion + 1 | candidate survived E3 of this bar | eligible for ranking when 0.25 ≤ d ≤ 6 |
| L3 | 4 ↔ 5 Approaching | **M17 (derived)**, E10 | `pPrior(d̃, H) ≥ 0.5` → 5, else 4; guard when `pPrior` is na: d ≤ 0.33·H^0.57 | `RC_APPROACH`; no number changes |
| L4 | 4/5 → 6 Touched | M06, E3 | `high_t ≥ P − tick and high_t ≤ P` | `touches`/`lastTouch` per §5.2 |
| L5 | 6 → 4/5 | M06 sets 4 at E3 when not touched again; M17 re-derives 5 at E10 | `high_t < P − tick` | — (E6 D.2: "d > d_app → 4") |
| L6 | 3/4/5/6 → **8 Rejected** | M06, E3 | `high_t > P` and `close_t ≤ P` (ts = t) | label **WP** if pen₀ = (high_t − P)/A′ < 0.33, else **SR**; flag **GAP** if `open_t > P`; remove; dead key; event |
| L7 | 3/4/5/6 → **7b Swept** | M06, E3 | `high_t > P` and `close_t > P` | remove from pool; dead key; `Watch` {key, side, P, ts = t, A_w = A′, pen = pen₀, gap}; event |
| L8 | 7b → **9 Reclaimed** | M06, E3 | at k = t − ts ∈ {1, 2}: `close_t ≤ P` (N = 3 closes incl. ts) | label WP/SR by pen = max(high_{ts..t} − P)/A_w vs 0.33; terminal; event |
| L9 | 7b → **10 Accepted beyond** | M06, E3 | k = 2 and `close > P` at k = 0, 1, 2 (K = 3) | `accBar = t` |
| L10 | 10 → **9 Reclaimed, label FB** | M06, E3 | j = t − accBar ∈ {1…11} and `close_t ≤ P` | terminal; event (failed breakout) |
| L11 | 10 → **12 Consumed, label AH** | M06, E3 | j = 11 and no close ≤ P for j = 1…11 | terminal; event (accepted and held) |
| L12 | any live → **13 Invalidated** | M04 E6 (ejection); M06 E3 (segment break) | `atrE` distance > 15; or a HOLE after `confT` (§3.4) | terminal for the object, no dead key; registry/park entries as in §3.4 |
| L13 | 3-6 → **14 Expired** | M04, E6 | budget trim (farthest first), or the optional age cap | terminal; registry-backed levels can re-enter |

**Counting and bookkeeping** (ARCH §20.2 R-7):
- k and j count **engine closes** after ts and accBar (k = 0 at ts). A bar on which the engine did not run does not advance them.
- A trade-through on a non-engine bar is tested on the next engine bar against the max high / min low over the bars since the last engine bar (history reads ≤ 500). The event is stamped on that engine bar, with its own close. These extremes replace high_t and low_t in every E3 price test (L4, L6-L7, Z2-Z4); open and close are the engine bar's own (ARCH §20.2 R-56).
- The GAP flag on L6/L7 is `open_t` beyond P. M01's 4·A `gapBar` is a separate integrity flag.
- While A′ is na or ≤ 0: pen is na, the label is NONE and `maxAway` is unchanged; transitions are unaffected.
- Shock = TR ≥ 3·A′, and displacement uses A′. MSS is M03's post-hoc label.
- A `Watch` evicted by the 32 FIFO has no event; it is counted, and its episode is "unresolved".
- `KD_GAP` (opening gap, OFF) follows the point rules L1-L13 and merges as a zone. Lifecycle zones (Z1-Z6, origin lockout) are KD 2-5 (FVG, OB); range edges (KD 8, 9) follow the point rules (ARCH §20.2 R-56).

**Zones** (FVG, OB; original range [oBot, oTop]; near edge P = `bottom` for side +1). The delivery setting is fixed at **CE**, δ = 0.5 (v2 default `delivIn` "CE 50%"; no input in ARCH §17.5, §16 AI-16):

| # | From → to | Exact condition at bar t | Side effects |
|---|---|---|---|
| Z1 | 3 → 4 Active (origin lockout) | survived E3, and **lockout clear**: (chart zone: `bar_index − confBar ≥ 3`) and `maxAway ≥ 1.0` (HTF zones: only the `maxAway` clause; on its arrival bar Z2 runs once at E6 with A′, floored at 0, and gives 0 when A′ is na; ARCH §20.2 R-1) | v2 L726-730; row 55. Lockout applies to zones only (§16 AI-3) |
| Z2 | each engine bar, any live zone (pool or park) | `maxAway = max(maxAway, (P − low_t)/A′)`; unchanged while A′ is na or ≤ 0 | before the events below |
| Z3 | 3/4/5/6/11 → **12 Consumed (delivered)** | `high_t > P` and fill ≥ δ, with fill = max(fill, min(1, (high_t − oBot)/(oTop − oBot))) (fill = 1 if oTop ≤ oBot) | terminal; dead key; event |
| Z4 | 3/4/5/6/11 → **11 Partially consumed** (a repeated crop is an 11 → 11 event, ARCH §20.2 R-6) | `high_t > P` and fill < δ | crop: `bottom = max(bottom, high_t)`, `P = bottom`; if `top ≤ bottom` → 12. The zone stays live with a new near edge; its key is unchanged, so a marker can still be issued on it only once (ARCH §12.2) |
| Z5 | 4/5 ↔ 6, 4 ↔ 5 | as L3-L5 | — |
| Z6 | → 13 / 14 | as L12-L13; an ejected HTF zone records event 13, then enters `imPark` with `st` 3, keeping `maxAway`, `fill` and its key, and takes Z2-Z4 there; a park eviction is event 14 (ARCH §20.2 R-6) | — |

A zone that **inverts** (a full close through its far edge) is consumed by Z3 on the way; the iFVG is an M07 display object for the Classic look, never a candidate (row 81: first retest holds 49.1-50.2%, n 25,244).

### 5.4 Events and aggregation

- **Per object:** every transition above is recorded for that object (bookkeeping, ghosts, ledgers).
- **Aggregates take one event per side per bar** (E6 D.3 (iii)): when several objects on one side change on a bar, the alert, status line and reason code use **one** event, chosen as follows (ARCH §20.2 R-5):
  - The candidates are the events whose destination is 7b, 8, 9, 10, 11, 12 or 13. Touch (6) and revert (4) are per-object records only.
  - The event of the object with the lowest `rank` at t−1 is taken. Unranked objects (state 3, out of band, watches, parked zones) come last.
  - Ties go to the smaller key, compared as (kind, keyTk, formT).
  - The code is 0 when there is no candidate. On 23.9 / 19.5 / 16.6% of raid bars ≥ 2 pools are swept together (E6 B.7).
- **Interfaces** (BUILD_PLAN S8): `evSweep` (L6 or L7, any first trade-through), `evReject` (L6), `evReclaim` (L8, L10), `evAccept` (L9), `evConsume` (L11, Z3), plus `evZonePartial` (Z4); these flags are the **selected** event's, while `evAny[σ]` keeps the any-object view; `tradedBest[σ]` is set on L6, L7, Z3 or Z4 of T_σ(t−1) (ARCH §20.2 R-5, R-7).
- **Alert classes** (ARCH §14): #9 leading target traded through (`tradedBest`), #10 confirmed sweep (L6 on a candidate that was ranked at t−1), #11 reclaim (L8, L10), #12 accepted (L9), #8 new leading target (§8.3). All OFF by default; all from confirmed flags.

### 5.5 Invariants (Debug asserts; E6 D.3; ARCH §6.2)

1. A pool produces at most one sweep event: its first trade-through ends its life as a target (L6/L7). It is never re-counted.
2. No two live point candidates of one merge class lie within 0.10·A_conf of each other at creation, and no two live candidates share a key. Checked on creation bars only; later pairs (A grew, an outward merge) are reported, not violations (ARCH §20.2 R-8).
3. Aggregates take one event per side per bar.
4. No transition writes a score, rank, direction or probability (`pPrior` and `rank` are written only by M17).
5. A dead key never re-enters (registry, park or insert).
6. Every live candidate in states 4-6 has `high ≤ P` on every bar since `confBar` (BSL; mirrored).

---

## 6. Sweep bookkeeping

### 6.1 Subtypes (labels on lifecycle events; E6 A.3, B.1, D.2)

| Label | Rule (ts = first trade-through bar, A_w = A_{ts−1}) | Decided at | Share of first trade-throughs, 1h / 15m / 5m | Directional content |
|---|---|---|---|---|
| GAP gap-through | `open[ts] > P` | ts | 1.2 / 1.3 / 1.1% | none: no sweep evidence; excluded from all E6 statistics; text "gap-through" |
| WP wick probe | rejected or reclaimed within N = 3 closes with max penetration < 0.33·A_w | ts or the reclaim bar | 35.0 / 34.7 / 34.7% | none |
| SR sweep and reclaim | as WP with penetration ≥ 0.33·A_w | as WP | 35.5 / 34.7 / 34.8% | none (WP = SR) |
| (same-bar close back inside) | L6 | ts | 50.9 / 48.9 / 48.5% | real − placebo +0.5 / +2.2 / +3.1 pp IS, +1.7 / +1.1 / +1.2 OOS |
| reclaimed at k = 1 / 2 | L8 | ts + 1 / ts + 2 | 13.9 / 14.6 / 14.7% and 5.7 / 5.9 / 6.3% | none |
| Accepted beyond | L9 | ts + 2 | 28.3 / 29.4 / 29.4% | none: J real = J placebo |
| FB failed breakout | L10 (absorbs E6's "late reclaim", since K = N removes the unresolved state) | failure bar | 12.9 / 14.8 / 15.1% | none: failure hazard = placebo hazard |
| AH accepted and held | L11 | ts + 13 | 15.4 / 14.6 / 14.3% | none |

Every subtype's P(continuation first) tracks the driftless race geometry of its classification close within about ±5 pp; 0 of 42 subtype × TF × split real-minus-placebo tests pass (nearest miss 15m WP OOS +4.6 pp, Holm 0.084, on the most favourable of 11 placebo draws; the 10 alternative draws give +2.3 to +4.0 pp, mean +3.4, best Holm 0.193; 0 passes in every draw) (E6 B.2 + R10.3; replicates E3 H2). The labels are therefore **reason codes and display only** (row 67).

### 6.2 What APEX ULTIMATE §4.6 asks the engine to "use", and what it does with each

| Input | Use in APEX | Evidence |
|---|---|---|
| Level penetration | pen in A_w; WP/SR label; the 7a tooltip | E6 T3 (p50x ≈ 0.38 A is a coin flip) |
| Close location | defines 8 vs 7b, reclaim, acceptance | E6 D.2 |
| Wick-to-body relationship | not used | subtypes = geometry (E6 B.2) |
| Volatility expansion | reason code `RC_SHOCK` on the event if TR ≥ 3·A′ | E17 B3 (I3: no evidence beyond geometry on TEST; it leans negative: at H = 120 unadjusted CIs exclude 0 on 1m/5m/15m, Holm n.s., E17 R10) |
| Displacement | reason code on the event (v2 rule, body ≥ 1.2·A, body/range ≥ 0.6) | E7 S12 (BTC only; the effect is the 1-bar return) |
| Subsequent BOS/CHoCH / MSS | reason code (E7 S10 MSS within 8 bars) | E3 H2 R3M = geometry (66.9% vs 68.7% baseline) |
| Follow-through | acceptance K = 3, M = 11 | E6 C9 |
| Volume context | not used | E10 null (VC) |
| SMT with a sister market | not used | E11 addendum C6 not supported (VC; still null with a true `[1]` sister read and without the corrupt GC 1h events, E11 R10) |

### 6.3 Post-event outcome labels (continuation vs reversal, ULTIMATE §4.6) — Detailed only

Continuation and reversal are **outcomes**, known only after the fact. They are recorded post hoc, causally, for the ghosts of swept leading targets (ARCH §13.1, pool of 12):
- From the classification bar c (ts for L6, the reclaim bar for L8/L10, ts + 2 for L9), with U = P + 1·A_w (beyond the level) and O = the nearest live opposite-side candidate at least 0.25·A_w beyond C_c (if none within 6·A_w, O = P − 3·A_w), E6 A.3:
  - **continuation** if U is traded first, **reversal** if O is traded first, "tie" if both on one bar, "unresolved" after H bars.
  - The geometry at c is printed beside it: g = clamp((C_c − O)/(U − O), 0, 1), "geometry ≈0.58 est. [K3]".
- Tooltip: "then: reversal (opposite liquidity first, 9 bars) · geometry said ≈0.42 · sweep types carried no information beyond geometry in testing (E6, 0 of 42 tests) [L3 · R outcome]".
- Cost: ≤ 12 O(1) trackers. It is the first thing to drop if the Profiler fails, before ARCH §16.6's ladder starts (§16 AI-20).

### 6.4 Unconfirmed sweep (7a)

- Opt-in (Advanced, OFF): on an unconfirmed bar, `high > P` against a level committed on an earlier bar, for the displayed targets only. Suffix `…Live`; never written to `var` state, never in confirmed alerts; its alert starts with "PROVISIONAL" (ARCH §14, §15 rule 8).
- Tooltip: "provisional: a live breach closes back inside about half the time (49-51% in testing; ≈ 54-70% when the breach is < 0.1 ATR) (E6 B.4)".

---

## 7. Target attractiveness and path resistance (kept separate)

### 7.1 Attraction hypotheses (APEX ∞ §7.5): what was tested and what APEX does

| Variable | Result | Decision |
|---|---|---|
| Distance | the ranking information: BASE vs climatology Brier skill +17.3% (1h), +14.5% (5m) (E3 B.6); E17 T2 per-H BSS 0.08-0.26, ECE ≤ 0.027 pooled per family (VC; per dataset L2 fails ECE ≤ 0.05 or abs(CITL) ≤ 0.03 in 29 of 136 TEST cells, mostly CME/CL 1h, R10.5; the skill is distance geometry, R10.4) | **backbone of the prior** |
| Relative distance to competing pools | the nearer level is traded first 66-70% of the time, within 2 pp of driftless geometry at H = 60 (E8 P1c; E3 H1a); "neither within H" 18-41% at H = 12 | first-touch geometry, K3, Detailed only (ARCH §8.5) |
| Structural significance (type, hierarchy) | no detected type effect: E3 H6, E8 0/33 (80% power at the Holm level needs 6.5-8.7 pp per type on 5m/15m and 8.1-13.2 pp on 60m, so effects up to about 5 pp are not excluded; E8 R10.5 #4); on 5m PD/PW are reached *less* than distance implies (PD 40.9% vs 46.3% NQL, 39.6% vs 48.5% CME, OOS) | weight 0; name and reason code |
| Independent formations (EQ) | conflicting study results (+0.29 logit vs null), not in E3 | weight 0 pending LIQ-E3 (C-19); `eqCount` attribute |
| Age | log age −1.19 [−2.14, −0.22] on 1h (slightly hurts); no effect hour-matched (E6 B.6) | weight 0; no expiry, no stale penalty (C-20) |
| Freshness | same-bar rejection +2-3 pp IS for age ≤ 1 day; OOS +1.7 pp, p 0.054 on the pipeline placebo draw but p < 0.05 in 6 of 10 alternative draws (mean +1.8 pp), so it may replicate; small and non-directional (E6 B.6 + R10.3) | weight 0; `RC_FRESH` |
| Session context / time of day | the only secondary effect that survives every R10 correction: 5m ΔBrier +55.7e-4; level only, never reorders (E3 B.6, R10.4; E15 D3.3 "not deployable") | not in the prior (clock term OFF, ARCH A-8); K4 gate clause (e′) guards it |
| Volatility | lvr coefficient −0.573 (5m), −1.341 (1h, ≈ 78% BTC); OOS gain on CME 1h n.s. (E3 B.6, R10.2 #2) | in the RESEARCH cell only; level only |
| Momentum | 12-bar momentum toward the target −0.15 / −0.17 (E3 H6); E9 0/38 | weight 0 |
| Range location (premium/discount) | 0/5 OOS (E7 S13) | weight 0; display |
| HTF context | H3 +0.26 / −1.87, CIs include 0 (E3 B.3); E11 | weight 0 |
| Existing barriers | opposing FVGs: BTC 1h only (CME 1h +0.053, p 0.36; 5m −0.028, p 0.32); stack n.s. (E3 H4b, H6, R10.2 #1) | path-resistance readout, weight 0 (§7.3) |
| Directional persistence | E9 no OOS value; E17 I5 not significant (VC) | weight 0 |
| Prior sweeps (24 bars) | opposite signs by TF (+1.53 / +0.10; IS −0.086 / +0.063) | weight 0; `RC_PRIOR_SWEEP` |

Wording rule (∞7.5): APEX never says liquidity "pulls", "attracts" or "is hunted". The Detailed tooltip says "reach estimate by distance and volatility regime".

### 7.2 Attractiveness

**Attractiveness of candidate i = its frozen reach prior `pPrior_i`** (K3, §10.1), displayed through its rank (K2) and Draw Score (K2), and through K4 only after the gate. Nothing else enters it.

### 7.3 Path resistance (APEX ∞ §7.6)

For a candidate i on side σ, the **route** is the open price interval between C_t and P_i. Path resistance is a record of counts, computed by M17 for the displayed targets only (T₊, T₋ and the Detailed top-N), **never combined with attractiveness** and with **weight 0** everywhere (rows 85, 156; C-17):

| Component | Definition (side +1 shown) | Evidence | Bit |
|---|---|---|---|
| `nOppFvg` | live opposing zones (bearish FVGs, chart or HTF, side +1) whose near edge lies inside the route; E3 H4b's barrier definition | E3 H4b + R10: BTC 1h only | `RC_ROUTE_FVG` |
| `nNearPool` | live same-side point candidates inside the route (including those < 0.25 ATR) | E3 H6 stack n.s. | `RC_ROUTE_POOL` |
| `nRange` | range-box edges (E7 S15) inside the route | E7 S15 (breaks = geometry) | `RC_ROUTE_RANGE` |
| `crossProt` | the protected swing reference of M03 (protH for side +1) lies inside the route | E7 S5, S11 (weight 0) | `RC_ROUTE_PROT` |
| `breakBefore` | a scheduled session break or weekend (M12 break calendar) falls within ETA50 bars | E12 C5 (a cost and gap risk, handled by M22) | `RC_ROUTE_BREAK` |
| VWAP zones, volume nodes | **UNAVAILABLE** in v1: M11 is OPTIONAL-OFF and volume carries no tested information | E10 (VC) | — |
| Volatility exhaustion | not per target: the chart-level regime (EXPANDED, shock) appears in the reliability field (§12.1) | E4 §6.2 | — |

**The ∞7.7 sentence, as APEX can honestly say it** (Detailed status tooltip, L4):
> "Upside liquidity is the leading destination (PDH, 1.8 ATR, nearer than the downside's 2.9 ATR). The route contains 2 opposing FVGs and crosses the protected high. In testing, targets with obstacles in the route were reached as often as clear targets at the same distance (E3 H4b, H6), so this does not change the estimate."

"Confidence is reduced" is printed **only** for reasons that have evidence (the reliability downgrades of §12.1: expanded volatility, warm-up, an unvalidated market, an approximate session level, a horizon outside the tested range), never because of route content. On crypto charts ≥ 1h the route tooltip adds: "on BTC 1h, routes with opposing FVGs were reached ≈ 0.1 logit less per FVG in testing (E3 H4b R10); not applied". The crypto weight itself (−0.1 logit per FVG, cap 2, ledger row 85) is not built in v1 (ARCH §21 RESEARCH LIQ-E12; §16 AI-13).

---

## 8. Ranking, selection, leading destination and Approaching (M17)

### 8.1 Eligibility

Candidate i is **eligible** at bar t when `st` ∈ {4, 5, 6, 11} (live target states, §16 AI-1) and 0.25 ≤ d_i ≤ 6 (the E3 candidate domain; ARCH §8.1). Candidates below 0.25 ATR are live but not ranked, except a retained incumbent (§8.3).

### 8.2 Within-side rank (K2 · L4)

- Compute `pPrior_i = f_pPrior(d̃_i, lvr_t, H)` (§10.1) for every eligible candidate and for the incumbents.
- Order each side by `pPrior` descending; ties by smaller d, then smaller key (deterministic). Because lvr is common to every candidate at a bar and both prior forms are monotone decreasing in d on [0.25, 6] (RESEARCH turning point d* = exp(−b1/(2·b2)) = 0.05 ATR, computed here), **rank order = distance order** (E3 B.6). BUILD_PLAN S10 asserts this on every bar.
- `rank_i` = position (1 = best); "rank r of N" is the K2 display for non-best candidates.

### 8.3 Best target per side T_σ (selection memory, ARCH §8.3, row 154)

Let c_σ be the side's rank-1 eligible candidate.
1. **Incumbent death.** If the incumbent T_σ was removed this bar (trade-through, delivery, ejection, segment break, trim) or is no longer retained, then T_σ := c_σ (or none) at once; the challenger counter resets. `tgtChgWhy` names the transition that took the incumbent out (ARCH §20.2 R-21, R-62): a state exit is 2 (trade-through 7b/8, delivery 12, segment break 13), 3 (ejection 13) or 4 (trim 14); 5 (band) only while `st` is still in {4, 5, 6, 11} and d leaves [0, 6.6] or is na; when both happen on one bar, the state exit's code is used, and a removal with a replacement on the same bar is coded by the removal.
2. **Retention band** (display stability, §16 AI-4): the incumbent stays T_σ while `st` ∈ {4, 5, 6, 11} and 0 ≤ d ≤ 6.6, d = 0 included (a level at d = 0 is touched, not traded; d na is not retained; ARCH §20.2 R-16) (v2 L2149's 1.1× band above; and **below 0.25 ATR**, so the target never swaps just before it is hit, the overhaul P1 defect). For a retained incumbent outside the band `pPrior` uses d̃ (the clamp), so it ties or beats any in-band candidate.
3. **Challenger** (the pure function MATH F-30b; ARCH §20.2 R-23). If c_σ ≠ T_σ and `pPrior(c_σ) > pPrior(T_σ) + 1e-6`: if c_σ's key equals the stored challenger key, `ch_σ += 1`, else store the key and set `ch_σ = 1`. When `ch_σ ≥ n_ch` (BALANCED 2, FAST 1; ARCH §12.4), T_σ := c_σ. Otherwise `ch_σ = 0`.
4. Only eligible candidates can become a new T_σ.

T_σ is the single "best target" every consumer reads: the leading destination, Approaching, the Draw Score, the role-1 probe (§10.3), M22's plan, M23's D check (which still requires 0.25 ≤ a ≤ 6), the Clean target lines and the Classic zone. Interfaces: `bestUp`, `bestDn` (BUILD_PLAN S10).

### 8.4 Leading destination (L4, categorical)

`leadSide` = +1 if T₊ exists and (T₋ is none or `pPrior(T₊) > pPrior(T₋) + 1e-6`); −1 symmetrically; 0 otherwise ("no leading side", N10). With one curve for both sides (side term e = 0, row 149) this is the side whose best target is nearer in ATR.
- Wording: "the nearer liquidity is above/below". Never "bullish", never a forecast: toward-nearest *travel* is 49.4-53.0% (E3 H1b), and the nearer level wins the first-touch race only as often as geometry says (66-70%, within 2 pp; E8 P1c, E3 H1a).
- The Classic zone uses its own **2-bar side challenger** whatever the mode (ARCH §13.2): another leading side takes over after 2 consecutive engine bars, at once when nothing is shown or the shown side has no T; with no leading side it keeps the shown side while its T exists, else it is hidden (ARCH §20.2 R-19).
- *Superseded 2026-12-18 by ARCH §20.2 R-142 (built at S17):* the shown DOL (Clean and Classic) is held until it is reached (first one-tick trade-through of its near price, zones included, R-144), removed, or out of 0-6.6 ATR, or until the best other candidate's prior leads it by ≥ 0.20 for N_CH engine bars (2 in BALANCED, 1 in FAST; revised after review the same day). A new hold starts on the candidate F-31 prefers (T of `leadSide` unless a T was already reached as a shown target: a reached target is never shown again, R-144). HTF bias, DS and K4 never enter (R-143, R-145, R-146).

### 8.5 Approaching (derived state 5) and the threshold distance

- T or any pool object in 4/5 is **Approaching** when `pPrior(d̃, H) ≥ 0.5` (ARCH §20.2 R-17) (ARCH §8.3; E6 Part E.3 "the approach band is a probability, not a distance"). Guard: when `pPrior` is na (A invalid), d ≤ 0.33·H^0.57 (§16 AI-12).
- The threshold distance d½ printed in reason code N11 ("needs ≤ 3.4") is the inverse of the active prior:
  - RESEARCH: with a = 1.548, b1 = −1.053, b2 = −0.174, c = −0.573, L½ = [−b1 − √(b1² − 4·b2·(a + c·lvr))]/(2·b2), d½ = clamp(e^{L½}, 0.25, 6). At H = 60: **3.81 / 3.40 / 3.02 ATR** at lvr = −0.3 / 0 / +0.3 (computed here).
  - NONE (p₀): d½ = Φ⁻¹(0.75)·0.625·√H = **0.42156·√H** (ARCH §20.2 R-37) → 1.89 / 2.67 / 3.27 / 3.77 / 4.22 / 4.62 ATR at H = 20 / 40 / 60 / 80 / 100 / 120.
  - For comparison, E6's measured d50 = 0.33·H^0.57: 1.82 / 2.70 / 3.40 / 4.01 / 4.56 / 5.05 (§16 AI-11; fitted on H ≤ 20, so H ≥ 40 is extrapolated; RT_math corrected 4.55).
- "Imminent" reason code: d ≤ 0.18.
- No hysteresis on 4 ↔ 5 (none was calibrated, E6 D.2). Approaching changes no number; it is a reason code and one clause of M23's D check.

---

## 9. The Draw Score (K2 · L4)

```
η_i      = logit(clamp(pPrior_i, 1e-6, 1 − 1e-6))                       frozen prior only (ARCH principle 10)
ring 𝓡   = per-bar slots (η_{T₊,u}, η_{T₋,u}) for bar_index u ∈ [t − 499, t] after warm-up (bar ≥ 513), bar t included;
           a side without a best target, or a bar without an engine run, leaves its slot empty (≤ 1,000 values; ARCH §20.2 R-18)
DS(i)    = round(100 · #{x ∈ 𝓡 : x ≤ η_i} / #𝓡)                        "DS —, ranking warms up" while #𝓡 < 100
```

- **Meaning:** "this target is easier to reach within H bars, by distance and volatility regime, than DS of every 100 leading targets this chart showed over the last 500 bars" (ARCH §8.4). It is an order statistic, not an outcome frequency: a near target in a quiet regime can read DS 95 while its K3 estimate is ≈ 0.85.
- **Which candidates get a DS:** T₊ and T₋ (the ring's own population), and any Detailed top-N candidate, evaluated against the same ring.
- **Keyed per prior source and H:** values enter the ring only after warm-up. A change of H, asset class or TF recomputes the chart and empties the ring. A RESEARCH chart whose lvr is na on a bar uses p₀ on that bar; the flip is counted and the ring is not emptied (ARCH §20.2 R-22).
- **Computation (per bar):** a sorted mirror of the ring; insert the new values and remove the evicted bar's values by binary search. The count #{x ≤ η} uses `array.binary_search_rightmost`, because `binary_search_leftmost` returns (count of smaller values − 1) when η is absent (docs mirror, `Functions.md`):
  ```
  r = array.binary_search_rightmost(mirror, η)
  c = (r < n and array.get(mirror, r) <= η) ? r + 1 : r        // #{x ≤ η}; covers absent, present and η > max
  ```
  This corrects BUILD_PLAN S10's `binary_search_leftmost` (§16 AI-6). Verify with a PineTS unit test in S10 (PineTS only; TradingView NOT RUN).
- **Display:** "DS 74 (rank)", the word "rank" always visible; Classic label line 2 "Draw Score 74 (rank)"; never "%" (ARCH §7.1; risk R-7).
- **Rejected:** v2's five-pillar score (rows 150-151); "Draw #r of N" (always reads #1 for the leading target; ARCH §8.4); the γ expected-reach objective d·PoT(d) (row 158, LIQ-E13, not built in v1).

---

## 10. The reach probability: from K3 prior to K4 (M17 + M21; ARCH §8.2, §10)

### 10.1 The prior (K3 · L4), frozen

```
cell(𝒞, 𝒢, H) = RESEARCH  if 𝒞 ∈ {EQIDX, ENERGY} and chart TF ≤ 15 min and H = 60 and lvr is VALID
               = NONE      otherwise                                     (no VALIDATED cell exists at launch)

RESEARCH:  η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr,   pPrior = 1/(1 + e^(−η))       (E3 B.7 5m-like; side term e = 0)
NONE:      pPrior = p₀(d̃, H) = 2·Φ(−d̃ / (0.625·√H))                                             (E4 §6.3, R4; regime-blind)
```

- 𝒞 from `syminfo` (root sets only when `syminfo.type == "futures"`; MATH F-05): EQIDX = futures roots {ES, MES, NQ, MNQ, YM, MYM, RTY, M2K}; ENERGY = {CL, MCL}; METALS = {GC, MGC, SI}; CRYPTO = `syminfo.type == "crypto"`; OTHER = everything else (ARCH §8.2).
- **Reference values (computed here from the published coefficients):**

| d (ATR) | 0.25 | 0.5 | 1 | 2 | 3 | 3.4 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|---|---|
| RESEARCH, lvr −0.3 | 0.945 | 0.914 | 0.848 | 0.712 | 0.587 | 0.543 | 0.481 | 0.395 | 0.326 |
| RESEARCH, lvr 0 | 0.935 | 0.900 | 0.825 | 0.676 | 0.545 | 0.500 | 0.439 | 0.355 | 0.290 |
| RESEARCH, lvr +0.3 | 0.924 | 0.883 | 0.798 | 0.637 | 0.502 | 0.457 | 0.397 | 0.317 | 0.256 |
| p₀, H = 20 | 0.929 | 0.858 | 0.721 | 0.474 | 0.283 | 0.224 | 0.152 | 0.074 | 0.032 |
| p₀, H = 60 | 0.959 | 0.918 | 0.836 | 0.680 | 0.535 | 0.482 | 0.409 | 0.302 | 0.215 |
| p₀, H = 120 | 0.971 | 0.942 | 0.884 | 0.770 | 0.661 | 0.619 | 0.559 | 0.465 | 0.381 |

  The RESEARCH row at lvr 0 reproduces E3 B.7's illustrative 0.90 / 0.83 / 0.68 / 0.44 at d = 0.5 / 1 / 2 / 4.
- **Honest source labels (Detailed/Debug K3 tooltips):**
  - RESEARCH: "model estimate, research-calibrated on CME index/energy futures 5m (2025-26), level within ±4.3 pp on 6 of 6 held-out instruments (E3 B.7); fitted on 5m bars, applied to 1m-15m; not yet calibrated on this chart".
  - NONE: "zero-drift model estimate, regime-blind, within 1-6 pp of the truth before learning (E4 R4); the √H-scaled Brownian form over-predicts by 4-6 pp at H ≤ 20 and was never calibrated on 1h in testing (E17 T2 L1); not yet calibrated on this chart".
  - OTHER asset class: "+ unvalidated market (no data for this asset class; ARCH R-15)".
- **Not used at launch:** the 1h-like curve (≈ 78% BTC rows; under-predicts CME 1h by 6.6-10.5 pp; CME 1h lvr weight not established, E3 R10.2 #2); any curve at H ≠ 60, rescaled or not (E17 B2: a 5-bar surface used unrescaled at 60 bars under-predicts by 42-45 pp; √H-rescaled 5-bar bands still cover only 0.71-0.78 and fail the tercile rule, and the √H touch form is 4-6 pp high at H ≤ 20, E17 R10; never rescale by √H); the clock term (A-8); the side term (row 149); the sister-swept term (RESEARCH, not built in v1: C2 is not an independent confirmation, E11 R10); the crypto opposing-FVG term (§7.3); v2's PoT in any form (E15 D3.1 tested only its analytic driftless core, μ = 0: slope 0.51-0.73, in range on 0 of 12 datasets; v2's default "Empirical" blend, drift weight 0.5, PoT horizon 30, was not tested, E15 R10.7).
- **Adding a cell** goes only through ARCH §8.2's export protocol (leave-one-instrument-out and a fresh period: abs(CITL) ≤ 0.03, slope ∈ [0.8, 1.2], ECE ≤ 0.05; per instrument abs(CITL) ≤ 0.05; block-CI BSS > 0; d* < 0.25; SHA-256 in `APEX_CHANGELOG.md`). E15 confirms the family (HEUR2: distance spline + lvr + side; 7 fitted coefficients, i.e. 6 slopes and an intercept, plus 5 knots at Dev quantiles of ln(d/ATR), E15 R10.7) and that a frozen pooled surface matches per-dataset fits (−0.02% median log loss time-clean, +0.25% in a full-period refit) (C-03). HEUR2's coefficients are horizon-specific and were fitted at H = 20 and 60 only, so every H needs its own exported cell.

### 10.2 The displayed value and the level learner (OE50; ARCH §10.3)

```
buckets b = 1…7, edges {0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6} ATR                (E4 edges, first moved 0.30 → 0.25, ARCH A-20)
shift_b   = (K_b − E_b) / (50 + n_b)          over the window 𝒲 (block ring, ARCH §10.4), m = 50 (E4 §5.4, §6.3)
p_disp,i  = clamp(pPrior_i + shift_{b(d̃_i)}, 0.01, 0.99), with the shifts made non-increasing in b by the weighted PAV (weights 50 + n_b) over the seven buckets, so p_disp never rises with distance (ARCH §10.3; ARCH §20.2 R-89)
```
- OE50 is ON for every cell at launch (all are NONE or RESEARCH). It changes the **displayed level**, never the rank, the selection, the Draw Score, Approaching or any marker (ARCH principle 10).
- Excluded learners: online isotonic and 10-bin recalibration (worse than the prior in 48/48, E4 R4), Beta, temperature, SGD, naive-Bayes lifts, v2 `f_calMult` and `f_raceAdj` (rows 166-168).

### 10.3 Probes (ARCH §10.2) and the role-1 probe

- On bars with τ mod S_p = 0 (S_p = max(1, round(H/12))), after warm-up, M21 issues at most one probe per side per bucket: the nearest eligible candidate in that bucket, freezing (side, b, key, P, d, `pDisp`, `pPrior`, τ₀, tercile, session bucket, role).
- **Role 1** = the side's displayed T_σ. In T_σ's bucket the probe is T_σ itself, even when another candidate in that bucket is nearer (challenger periods). If T_σ is a retained incumbent outside [0.25, 6] ATR (below 0.25 or in (6, 6.6]), that side has no role-1 probe on that bar (§16 AI-5; ARCH §20.2 R-20).
- Resolution at exactly τ₀ + H bars, even after an early hit: y = 1{`ta.highest(high, H)` > P} (side +1) or 1{`ta.lowest(low, H)` < P} (side −1). Outcomes O5 (all probes) and O1 (role 1) (ARCH §10.1).

### 10.4 The K3 → K4 gate (ARCH §10.5, unchanged here)

K4 switches ON, in this chart, for O5/O1 at this H, only when all hold over 𝒲 on the frozen displayed values: (a) k/deff ≥ 100 and (n − k)/deff ≥ 100, ≥ 20 closed blocks, resolved span ≥ 1,000 bars, ≥ 500 distinct issue bars; (b) the graded number is the bar-close displayed value; (c) abs(S)/n + u(V)/n ≤ 0.05 (normal-mixture confidence sequence, ρ = 10, α = 0.05); (d) slope b̂ ∈ [0.8, 1.25]; (e) calibration in the current volatility tercile as an equivalence, abs(S_g)/n_g + u(V_g)/n_g ≤ 0.05; (e′) on charts ≤ 1h, the same in the current session bucket (RT_math, ARCH A-22: the "no proven bias" form fails open); (f) the selected (role-1) targets are not proven miscalibrated once N_sel/deff ≥ 30; (g) the displayed target's bucket has n_b/deff ≥ 150. OFF when (c), (e) or (e′) fails at 0.06, b̂ ∉ [0.75, 1.33], or (a) or (f) fails. No ECE veto (ARCH A-6).

- A K4 number is shown for candidate i only when the gate is ON and clause (g) holds for b(d̃_i). Interval: ± max(5 pp, 1.96·√(deff·p(1 − p)/n_b)).
- Expected availability: clause (c) alone needs n ≥ 790 / 5,180 / 8,950 resolved records at deff 1 / 5 / 8, and with a true 2-pp bias 2,400 / 15,650 / 26,950 (ARCH §10.5). On most charts the target therefore reads "Draw Score" for a long time. That is the gate working.

### 10.5 Display grammar of the reach number

| State | Clean target label | Classic label line 2 | Detailed / Debug tooltip | Data window (plots 9-10) |
|---|---|---|---|---|
| warm-up (bar < 513 or #𝓡 < 100) | "PDH ▲ 1.8 ATR · DS —" | "Draw Score — (rank)" | "ranking warms up 412/513" | na |
| K3 (gate OFF) | "PDH ▲ 1.8 ATR · DS 74" | "Draw Score 74 (rank)" | "reach ≈0.63 est. within 60 bars · prior ≈0.68 + learned shift −0.05 (n 412) · <source label> [K3·L4]" (RT_math: the earlier "prior ≈0.59" is not reachable at 1.8 ATR and H = 60, where the RESEARCH curve gives 0.68-0.71 for lvr 0.19-0 and p₀ gives 0.71) (never "%") | na |
| K4 (gate ON, (g) holds) | "PDH ▲ 1.8 ATR · PoT 60b 64% ±6" | "PoT(60): 64% ±6" | "calibrated on this chart: 64% ±6 within 60 bars, n 1,240 in this bucket [K4·L4]" | 0.64 |
| target traded through | "PDH ✓ swept" for 3 bars | "Swept ✓" for 3 bars | event label (§6.1) | — |

`f_fmtProb` is the only formatter that can print "%" (ARCH §7.3). "PoT" means probability of trade-through within H bars, the registered outcome O1/O5; it is never a win, direction or "first" probability (E17 D.2).

### 10.6 Expected time (ETA50, K3 · L4, "model, unconditional")

ETA50 = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d̃, H′) ≥ 0.5}, else "> 120 bars" (ARCH §8.5). In closed form p₀ ≥ 0.5 ⟺ H′ ≥ 5.627·d̃², so:

| d̃ (ATR) ≤ | 0.94 | 1.33 | 1.89 | 2.67 | 3.27 | 3.77 | 4.22 | 4.62 | > 4.62 |
|---|---|---|---|---|---|---|---|---|---|
| ETA50 | 5 | 10 | 20 | 40 | 60 | 80 | 100 | 120 | "> 120" |

**Coding** (ARCH §20.2 R-63): the grid int; **999** for "> 120 bars" (right-censored: a label, never averaged or plotted as bars, displayed as "> 120 bars"); na with no target. d and d̃ give the same code. `RC_ROUTE_BREAK` (§7.3) may compare 999 as a number, because every listed break has k ≤ H − 1 ≤ 119 (ARCH §20.2 R-66). Parity compares the code exactly, and summaries count 999 as its own category.

It replaces v2's ETA-given-hit, which is survivor-biased (9 bars shown where the truth was 19-25; row 157). E6's measured law (the smallest H′ with d ≤ 0.33·H′^0.57) differs by one grid step inside narrow bands: one step longer for d in (0.83, 0.94], (1.23, 1.33] and (1.82, 1.89], one step shorter for d in (2.67, 2.70], (3.27, 3.41], (3.77, 4.01], (4.22, 4.56] and (4.62, 5.05] (computed here; §16 AI-11).

### 10.7 What the DOL probability layer never does

It never re-ranks targets, never learns a direction or a feature lift (C-14), never prints "%" before K4, never reuses one H's prior, table, ring or gate at another H (E17 D.1), never counts probes as independent, never shows the first-touch race as K4 in v1, and never puts a reach number on a marker or alert (ARCH §12.7).

---

## 11. Destination and reversal: two separate processes (ULTIMATE §4.8)

| | Process D: destination | Process R: reaction at the level |
|---|---|---|
| Question | which liquidity is reachable within H, and which side's is nearer | what happened when a level was first traded through |
| When | every confirmed bar, before any event | from the first trade-through ts to a terminal state (≤ ts + 13 bars), plus the post-hoc outcome label (§6.3) |
| Inputs | d, lvr (RESEARCH cell), H; frozen prior | OHLC around the level, A_w |
| Outputs | `pPrior` (K3), rank and DS (K2), T_σ, `leadSide`, Approaching, first-touch geometry (K3, Detailed), K4 after the gate | lifecycle state and label (GAP, WP, SR, Accepted, FB, AH) as L3 reason codes and alerts; ghosts |
| Owner | M17 (+ M21 level) | M06 (+ M25 ghosts) |
| Evidence | E3 B.6-B.7; E17 T2 (VC; distance geometry, R10.4; pooled calibration, per-instrument caveat R10.5) | E6 B.2 (0/42); E3 H2 (R3 − W +0.55 / −0.10 pp; the raw reversal gradient 19 → 26 → 30 → 67% is geometry); E16 B.9 (fading a held raid negative in 5 of 6 cells) |
| Directional content | none: the leading destination is "nearer", not "next" (H1b 49.4-53.0%) | none: no subtype earns reversal or continuation credit |

**Rules that keep them separate:**
1. No reaction label feeds the destination process. After a reaction, the destination process simply restarts on the remaining pool: new T₊/T₋ and their geometry. That geometry is the only "reversal odds" APEX shows: P(opposite target first) = Π(b, a), zero drift, σ1 = 0.625 ATR, shown as K3 in Detailed inside the joint triple (Π(a, b), Π(b, a), neither within H). The conditional Π(b, a)/(Π(a, b) + Π(b, a)) is a Debug value labelled "of races decided within H" (RT_math pass 2) (ARCH §8.5; E3 D.3 "compute post-sweep reversal odds from that geometry, not from a pattern bonus").
2. No destination quantity feeds the reaction labels. They depend only on closes, penetration and fixed counts (N, K, M).
3. A reached target is never read as a turning point. Ledger row 160 (REACT) stays CONTEXT-ONLY; per-chart REACT lifts are not built in v1 (ARCH §10.6 "never learns … a feature lift"; §16 AI-14).
4. Neither process emits BUY/SELL. M23's marker uses the destination (T_s Approaching) plus its own volatility, cost and data checks, and states that it is not an edge (ARCH §12).
5. v2's `liqEvt` reversal/continuation mapping, the draw vector D and the "Draw Direction Flip" alert are deleted (rows 68, 152; E6 B.7: the sum flips sign on ≈ 25% of raid bars).

---

## 12. Outputs per target

### 12.1 The target record (for T₊, T₋ and each Detailed top-N candidate)

| # | Field | Content | Type · level | Where |
|---|---|---|---|---|
| 1 | Identity | key; name from the display source and kind: "PDH", "PWL", "PMH", "Asia H", "London L", "NY AM H", "OR15 H", "4H swing H", "Swing L", "Range H", "BEFVG", "4H BUFVG", "BEOB", "NDOG"; suffixes " · EQx3" (eqCount + 1), " · approx" (APPROX session) | L1/L3 | all views; Classic "Target: <name>" |
| 2 | Direction | ▲ buy-side (above) / ▼ sell-side (below): where the level is, not a forecast | L1 | all |
| 3 | Price | P, `format.mintick` | L1 | all |
| 4 | Distance | d in ATR ("1.8 ATR"), points ("+48.00 pts"), ticks ("192 ticks") | L2 measurement, no "%" | ATR on the label; points and ticks in the tooltip |
| 5 | Draw Score | "DS 74 (rank)" (§9); non-best: "rank 2 of 5" | K2 · L4 | Clean, Classic, Detailed |
| 6 | Reach | K3 decimal (Detailed/Debug only) or K4 "PoT 60b 64% ±6" after the gate (§10.5) | K3 · L4 → K4 · L4 | per §10.5 |
| 7 | Expected time | ETA50 "≈ 20 bars (model, unconditional)" | K3 · L4 | tooltip |
| 8 | Reason codes | text list of the set bits (§12.3) | L3 attributes, weight 0 | Detailed tooltip, Debug |
| 9 | Lifecycle state | "Active", "Approaching", "Touched (2 episodes)", "Partially consumed (CE 50%)", "provisional (lockout: 1 bar)" | L3 (Approaching: L4) | tooltip; Debug |
| 10 | Path resistance | §7.3 counts, with the tested-null sentence | L3 counts, weight 0 | Detailed tooltip |
| 11 | Competing destination | the opposite side's best target (name, price, d, DS); the same side's runner-up from a different region; first-touch geometry as the joint triple "▲ first ≈0.50 · ▼ first ≈0.28 · neither within 60 bars ≈0.22 est. (distance race, zero drift)" (RT_math pass 2, ARCH §8.5: the conditional 0.64 beside the unconditional 0.22 implied ▼ first 0.14) | L1/L2; K2; K3 · L4 | Detailed (geometry never on markers or alerts) |
| 12 | Leading destination | "the nearer liquidity is above" / "no leading side" | L4 categorical | status line, Detailed |
| 13 | Invalidation | (a) **target-life:** ends when traded through by 1 tick, delivered (zones), ejected beyond 15·`atrE` (registry levels can return), invalidated by a data hole or trimmed by the budget; (b) **destination boundary:** M22's structural stop for that side, I_σ = the nearest opposite-side candidate in {4, 5, 6, 11} of a point kind (not KD 2-5 or 10) with 0.5 ≤ b ≤ 8 ATR, ties by key (ARCH §20.2 R-88), "if price trades to 21,346.25 first, this destination is invalidated" (E17 A3 geometry, VC); INCOMPLETE "no structural boundary" when none. Structure breaks, opposing sweeps, shocks and regime changes do not withdraw a destination (E17 B3: none passes the pre-registered withdraw test on TEST, absence of evidence rather than proof, I3 leans negative, E17 R10; C-09) | L3 | Detailed tooltip; plan lines only while a scenario is live (ARCH §9.5) |
| 14 | Reliability (∞7.7 "feature reliability") | "calibrated on this chart (K4)" / "research-calibrated model (K3)" / "zero-drift model (K3)", plus each applicable downgrade: volatility EXPANDED (E4 §6.2: worst-calibrated there), shock within ⌈H/4⌉ bars (E17 B3), lvr or percentile warming, unvalidated market (OTHER), approximate session level (E8 B.2), H outside E17's usable range (VC; 1h usable 20-120 on TEST, E17 R10) | L4 categorical | Detailed tooltip |
| 15 | Raw and normalised inputs (∞7.7) | raw: P, C_t, A_t, Ā_t, H; normalised: d, d̃, ticks, lvr, bucket b | L1/L2 | Debug |
| 16 | Evidence tag | every label, tooltip and data-window title carries `[L… · K…]` (ARCH §7.1-7.3) | — | everywhere |

### 12.2 Views (ARCH §13)

- **Clean:** two thin dashed lines and labels, one per side, for T₊ and T₋ with equal weight ("PDH ▲ 1.8 ATR · DS 74"; "▲ no target within 6 ATR" when none). No region, no reason codes, no K3.
- **Classic DOL look:** one dashed neon zone for the leading destination (or the live scenario's target), anchored at the target's printing candle, glow core, dashed tether, label "Target: <name>" / "Draw Score 74 (rank)" → "PoT(60): 71% ±6" after K4 → "Swept ✓". Table tooltip and marker disagreement text per ARCH §13.2.
- **Detailed:** the top 3 per side, one per region (§4.3); developing and provisional levels labelled "provisional"; ghosts of swept, replaced and ejected leading targets with the §6.3 outcome label; full tooltips (§12.1).
- **Debug:** every candidate as a line; pool, registry, park and watch fill against caps; invariant counters (§5.5); per-bucket OE50 shifts and the gate clauses (ARCH §13.1).

### 12.3 Reason-code bits (`rc`; attributes, weight 0)

Static bits (written at creation or merge by M04, M06 and M07):

| Bit | Name | Meaning |
|---|---|---|
| 2⁰-2⁸ | `RC_SRC_SWING`, `_STF`, `_HTF`, `_PD`, `_PW`, `_PM`, `_SESS`, `_RANGE`, `_OR` | sources merged into this pool |
| 2⁹ | `RC_EQ` | eqCount ≥ 1 |
| 2¹⁰ | `RC_APPROX` | session level with inexact membership |
| 2¹¹ | `RC_REENTRY` | entered from the registry or park |
| 2¹² | `RC_VOID` | zone made of merged consecutive FVGs |
| 2¹³ | `RC_BREAKER` | OB kind created by the breaker rule |
| 2¹⁴ | `RC_TOUCHED` | touches ≥ 1 |

Dynamic bits (cleared and rewritten every engine bar; owners per ARCH §20.2 R-14: M05 writes `RC_REGION_MULTI` and `RC_CONFLUENCE`, M17 writes the others):

| Bit | Name | Meaning |
|---|---|---|
| 2¹⁵ | `RC_FRESH` | `confT` − 1 ms (the confirming bar's trading day; ARCH §20.2 R-84) in the current or previous trading day of M12's trading-day index `tdIdx` (UTC date with no template; E6 B.6) |
| 2¹⁶ | `RC_REGION_MULTI` | region nIndep ≥ 2 |
| 2¹⁷ | `RC_CONFLUENCE` | region has ≥ 2 source families (a count only) |
| 2¹⁸ | `RC_APPROACH` | prior ≥ 0.5 |
| 2¹⁹ | `RC_IMMINENT` | d ≤ 0.18 |
| 2²⁰ | `RC_PRIOR_SWEEP` | a same-side 7b or 8 event (any object) in the last 24 engine bars |
| 2²¹-2²⁴ | `RC_ROUTE_FVG`, `_POOL`, `_RANGE`, `_PROT` | path resistance (§7.3), on T_σ only; `RC_ROUTE_BREAK` is carried in the M12 break-calendar readout |

Event-level codes (on lifecycle events, not on `Liq`): GAP, WP, SR, FB, AH, `RC_SHOCK`, displacement, MSS. Numeric kind and source codes are the S3 constants listed in ARCH §20.2 R-50.

Ownership is by bit range, so each module writes only its own bits.

### 12.4 Data window and alerts (ARCH §13.6, §14)

- Plots 3-4 `Target ▲/▼ price [L1]`, 5-6 `Dist ▲/▼ ATR [L2]`, 7-8 `Draw Score ▲/▼ [K2·L4]`, 9-10 `Reach ▲/▼ H [K4·L4, na until calibrated]`. K3 is never exported as a number.
- Alert classes 8-12 (§5.4). Messages carry the name, price, distance and DS; never a K3 number, never a reach number on marker alerts.

### 12.5 Interfaces to other modules

| Consumer | Reads |
|---|---|
| M21 | eligible candidates per bucket, T_σ keys (role 1), `pPrior` and `pDisp` at issue |
| M22 | T_σ, D = abs(T_σ − C_t); the pool (for the structural stop I) |
| M23 | `leadSide`, T_s, Approaching, d, origin-lockout state, DS at emission, keys (marked-level set) |
| M24, M25, M26 | everything in §12.1, read only |

---

## 13. What was dropped or demoted, and why (DOL scope; ARCH §18 is the master list)

| v2 element (lines) | Evidence | Replacement |
|---|---|---|
| Five-pillar Draw Score: proximity, freshness, confluence, density, draw; weights, `minScore`, `f_tierW` (L696-738, 151-159, 523-533) | E3 H5/H6 (type, age, touches, stack add nothing OOS); E8 (VC); E15 ablation (no group helps on ≥ 7 of 12 datasets); rows 150-151 | frozen-prior rank (§8), DS (§9) |
| Draw vector D (structure 0.5, displacement 0.2, `liqEvt` 0.3), `ctrMult`, `dGate`, draw-aligned selection, "Draw Direction Flip" alert (L168-176, 2085-2093, 2170-2249, 2300-2302) | row 152: the D side was right 47.4-52.7% and cost 3.8-8.3 pp of first-touch accuracy; E2 C3/C4 0 PASS [P-E2] | both sides always; leading destination by geometry (§8.4) |
| `liqEvt` raid reversal/continuation lean (L1139-1141, 1662-1676) | E6 B.2 (0/42), B.7 (flips sign on ≈ 25% of raid bars, over-counts 1.10-1.15×); E3 H2; E16 B.9 | lifecycle labels (§5-6) |
| Killzone affinity and its hysteresis multiplier (L627-633, 1053-1062, 2204-2211) | row 124 (macro windows +0.6 ± 0.5 pp, 61k windows) | none; the session clock only guards K4 via (e′) |
| Live drifting PoT, `potMu`, σ50 `potSig`, `f_potModel`, `dolShown`, "PoT: 70.1%" (L194-200, 968-969, 1425-1434, 2276-2281, 2449) | E1 0/99 drift tests; E15 D3.1 slope 0.51-0.73, in range on 0/12 (the analytic driftless core only; the default Empirical blend was not tested, E15 R10.7); C-22 | p₀ / RESEARCH prior + OE50 + K4 gate (§10) |
| `f_calMult`, `f_raceAdj` (L1489-1504) | rows 167-168; E4 R4 (isotonic/binned lost 48/48) | OE50 |
| Volume-profile path multipliers `f_pathVol` (L1539-1547, 2094-2104) | row 115; C-18; E10 Q3 (VC) | none |
| Coiling and inducement density terms (L938-946) | rows 86-87; "inducement" as intent is L5 | none |
| Stack "outermost is the draw", inner × 0.70 (L1337-1371, 2106-2122) | row 58 | region attribute (§4) |
| Confluence pillar with anchors (L157, 1045-1050) | row 60 | `RC_CONFLUENCE` count |
| Touch tests as strength, `testATR` 0.30 (L111, 674-690) | row 71; E3 H5 (flat break-after-touch, signs flip) | `touches` attribute (1-tick touch rule) |
| Freshness half-life, stale penalty (L150-156) | row 72; C-20; E6 B.6 (no hour-matched age effect) | `RC_FRESH`; no expiry |
| Tier weights, tier upgrade on merge, tier-decay registry eviction (L1975-1984) | row 128; E8 0/33 | source bits; eviction by distance |
| `maxATR` 10 as a score cap, `minDistATR` near taper (L143, 147) | overhaul P1 (the taper swapped the target just before the hit); E3 band | band 0.25-6 ATR; incumbent retention (§8.3); 10·`atrE` survives only as the re-entry distance |
| HTF objective ranked without proximity (L1127-1128, 2378-2388) | row 222; WI X07 | T₊ and T₋ |
| Side term e = +0.110 (1h) | row 149 (sample drift) | e = 0 |
| Per-chart cumulative survival surface as a K3 source (L1152-1154, 1387-1423) | ARCH A-10 (one K3 producer per outcome; start-point divergence) | OPTIONAL-OFF bounded Debug baseline (ARCH §18) |
| ETA-given-hit (Terminal HUD) | row 157 (survivor-biased) | ETA50 (§10.6) |
| Hit-only ghost trail (L1373-1385) | row 221 (outcome asymmetry) | ghosts of every outcome (§6.3) |
| Touch rule for arrays (`hi >= bottom`, L653-655) | one sweep definition engine-wide (spec ∞7.4) | strict re-entry for every kind (§16 AI-17) |
| Opposing-FVG path cost (WI R02) | E3 H4b + R10 (BTC 1h only); C-17 | path-resistance count (§7.3); crypto term not built |
| Expected-reach objective d·PoT(d) (WI R02, study calib_ml) | row 158; LIQ-E13 untested | not built in v1 |
| Fractal −2 pp offset at ≤ 10 bars | E7 S2 R10 (BTC 1h only; CME below its own null mean) | not applied |
| 5m PD/PW level deficit (5-9 pp below the curve OOS) | E3 R10.4 ("a candidate for a later pre-registered test, not a weight now") | not applied; DOL-P4 (§14) |
| Developing day/week H/L as targets | row 39 | state 1, Detailed only |
| Internal p = 3 pivots as targets | no reach test; ARCH §8.1 | M03 labels only |
| Round numbers, IPDA names, midnight/session opens as anchors | rows 49, 51 (±0.8, +0.3 ± 1.1 pp; study) | not built in v1 |
| Unconfirmed sweep in scoring or confirmed alerts (L1624-1643, 2299) | E6 B.4 (coin flip) | opt-in `…Live` tag (§6.4) |

**Duplicates consolidated:** `liqEvt` and the lifecycle → one lifecycle; three probability engines (`f_pot`/`f_potModel`, the empirical surface, `f_potBase`) → one frozen prior plus one learner; `touched()`'s pool and array rules → one trade-through rule; stack, EQ merge and confluence anchors → merge-at-creation plus M05 regions; the HTF FVG request → R1; the D/W fold and its requests → R4-R6; `activeId`/`activeLv` → `bestUp`/`bestDn`/`leadSide`.

---

## 14. Provisional items and pre-registrations (DOL scope)

| Item | Rests on | If it fails |
|---|---|---|
| Structural boundary I = nearest opposite pool 0.5-8 ATR; "invalidation = boundary only" | E17 VC (resolved 2026-12-05) | stands: R10/R10b found no withdrawal rule passing the pre-registered test (I3 leans negative); reinstate I1-I4 withdrawal only after a pre-registered test on fresh data |
| Per-H reach behaviour (T2 skill by H); RESEARCH cell only at H = 60 | E17 VC (resolved 2026-12-05) | stands; per-H tables arrive only through the export protocol, fitted and checked per instrument (E17 R10.5: L2 fails in 29 of 136 per-dataset TEST cells) |
| Ring, sorted-mirror, request and alert mechanics | E14 VC in PineTS (R10 2026-12-04); TradingView compile and Bar Replay NOT RUN | fixed after the user's compile and Bar Replay |
| Sister-swept shift (RESEARCH, not built in v1; ARCH §21) | E11 C2 re-run unchanged on bars after 2026-04-15 (E11 R10) | built only if it passes; if it fails, the term and ledger row 142 are dropped |
| Merge tolerance 0.10·A, region span 0.75·A | uncalibrated (rows 53, 57) | DOL-P1 |
| PAV projection of the OE50 shifts | untested (ARCH §19.1) | P6-P1 reports its effect |
| Any "non-repainting" wording about levels | VALIDATION_PLAN AC-4 and AC-7 on APEX (E13 is VC on DOL v2 only; its repeated-sweep scenarios S43/S48 plant no level, see VALIDATION_PLAN Deviations) | not stated until the Phase 6 audit |

**Proposed Phase 6 pre-registrations for the DOL** (to be frozen by the validation-plan owner; they add to ARCH §19.2 and the ledger tests LIQ-E3, LIQ-E12, LIQ-E13):
- **DOL-P1 · Cluster stability (spec ∞7.3).** On the data lab series: region-membership churn per 1,000 bars and merge share, split by lvr tercile. Report only; any tolerance change needs its own pre-registered rule.
- **DOL-P2 · Approaching rule at H ≠ 60.** For flagged-Approaching candidates, the realised reach rate within H under p₀ ≥ 0.5 vs E6's d ≤ 0.33·H^0.57, at H = 20 and 120, CME 5m/15m/1h. Adopt E6's law on NONE cells only if its realised rate is closer to 0.5 at both H (§16 AI-11). *Restated by ARCH §20.2 R-118 (2026-12-17): the realised rate is read at each threshold (candidates within ±0.10 ATR of each rule's boundary, as agent 03's LD3), not over the flagged set, which favours the larger threshold by construction. The restatement came after LD3 had seen six series, so Phase 6 runs it outside LD3's series and period, or labels it "not blind".*
- **DOL-P3 · Retention below 0.25 ATR.** On replay: the number of T_σ swaps in the 3 bars before T_σ is traded through must be 0 (behavioural acceptance of §8.3).
- **DOL-P4 · 5m PD/PW deficit.** The E3 R10.4 candidate on fresh data, before any type term is considered.
- **DOL-P5 · Lifecycle shares.** Per TF, the shares of §6.1 fall inside E6's ranges (BUILD_PLAN S8 acceptance); differences from the candidate set are explained.

---

## 15. Phase 5 acceptance hooks (DOL modules; add to BUILD_PLAN S7, S8, S10)

1. Debug counters stay 0 for invariants 1-6 (§5.5) on NQ 1h, ES 5m, GC 1h and BTC 1h.
2. Pool ≤ 40, registry ≤ 60, park ≤ 30, watch ≤ 32, dead keys ≤ 64, regions ≤ 40 in total, on every bar (ARCH §20.2 R-13).
3. Within-side rank order = distance order on every bar (0 violations); DS ∈ [0, 100].
4. `pPrior` equals the §10.1 formulas to ≤ 1e-9 on exported candidates; the RESEARCH curve crosses 0.5 at 3.397 ATR at lvr = 0; p₀ crosses at 0.42156·√H (ARCH §20.2 R-37).
5. The DS count formula of §9 matches a brute-force count on 1,000 random rings (PineTS).
6. G5 IDENTICAL on the target, distance and DS plots across the prefix cuts; T5 start-point parity of DS after 513 + 500 bars (NONE charts; on RESEARCH charts the ES 5m run uses skip ≥ 1,000 **and** compares from bar 1,349 of the later run, ARCH §20.2 R-24, R-61).
7. No string literal outside `f_fmtProb` and `f_fmtR` contains "%" (ARCH §20.2 R-41); no L5 word in any DOL string (lints L-PCT, L-WORDS).

---

## 16. Architecture issues

Each item names where ARCH (or a companion document) is silent or inconsistent, what this specification does, and who should confirm. None changes a number or a decision in ARCH §1.2.

| # | Where | Issue | Resolution used here | Severity |
|---|---|---|---|---|
| AI-1 | ARCH §8.1, §8.3, §12.2 | "Active candidates" are ranked, but Touched (6) and Partially consumed (11) are also untraded live targets, and Approaching (5) is Active by definition | eligibility = `st` ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6 | clarification |
| AI-2 | ARCH §6.2 | no exit from state 6 is defined | E6 D.2: 6 → 7/8 on a trade-through, otherwise back to 4 on the next bar (M06), and M17 re-derives 5 | clarification |
| AI-3 | ARCH §6.2 row "3 → 4" | the origin lockout (3 bars, 1·A) is written as if it applied to every candidate; v2 L729 and ledger row 55 apply it to imbalances only | zones only; point pools are "left" by construction (p right bars or a closed window) and by the 0.25-ATR band floor | clarification; **confirmed by ARCH §20.2 R-1** |
| AI-4 | ARCH §8.3 | if leaving the band counts as incumbent death, the displayed target is replaced the moment price comes within 0.25 ATR of it: the overhaul P1 defect ("the taper swaps the target just before the hit") returns | retain the incumbent for 0 ≤ d < 0.25 and up to 6.6 ATR (v2 1.1×, row 154), with `pPrior` at d̃ (also applied to p₀, which ARCH writes with unclamped d); new selections only from the band; M23's D check still needs 0.25 ≤ a ≤ 6 | behavioural; **confirmed by ARCH §20.2 R-16** (d = 0 included) |
| AI-5 | ARCH §10.2 | "Role 1 = that side's best target, which is always the nearest candidate in the lowest occupied bucket" fails during challenger periods (T_σ ≠ rank 1) and for a retained incumbent below 0.25 ATR | in T_σ's bucket the probe is T_σ itself; no role-1 probe while T_σ lies outside [0.25, 6] ATR; still ≤ 1 probe per side per bucket | clarification of M21; **confirmed by ARCH §20.2 R-20** |
| AI-6 | ARCH §8.4 vs §13.6, §16.4; BUILD_PLAN S10 | §8.4 computes the DS ECDF only on the last bar and at marker creation; §13.6 and §16.4 need it every bar (data-window plots 7-8). BUILD_PLAN S10 names `array.binary_search_leftmost`, which per the docs mirror returns (count of smaller values − 1) when the value is absent, so DS would be off by one or more | every-bar sorted mirror; count with `binary_search_rightmost` and an equality fix (§9) | **implementation defect in BUILD_PLAN** |
| AI-7 | ARCH §6.1 | the key triple includes the price, but merges move the price outward and zones are cropped; the key's mutability is not stated | key frozen at creation (`keyTk`); merges and crops never change identity | clarification; adds a field |
| AI-8 | ARCH §6.1 `Liq` | spec ∞7.2 needs the original range, zone fill needs the original bounds, and touch episodes need the last touch bar | add `keyTk`, `oTop`, `oBot`, `lastTouch` (additive) | additive |
| AI-9 | ARCH §6.1 merge rule | KD_RNG_H/L are separate kinds and v2 `f_findLiq` matches on kind, so a range edge at a swing-high price would be a duplicate candidate for one print (∞7.2 "no duplicate candidates for the same event") | merge class = same-side point levels; zones never merge with points | clarification |
| AI-10 | ARCH §4.2 E6, principle 6, §18 | re-entry "every 5th bar" (v2 `bar_index % 5`) conflicts with τ-keyed strides; the re-entry distance is unspecified once `maxATR` 10 is removed | τ mod 5 = 0; re-entry at ≤ 10·`atrE` (resource hysteresis against 15·`atrE`, not a ranking rule); no trim/re-entry churn | clarification |
| AI-11 | ARCH §6.2, §8.3, §8.5 | ARCH says the Approaching forms "agree" (true at H = 60: 3.27 vs 3.40 ATR). Under p₀, which serves almost every chart, the threshold is 0.4216·√H, while E6 measured 0.33·H^0.57 and rejected the √H law (β CIs 0.52-0.63, E6 R10, 12-04): p₀ minus E6 = +0.07 / −0.04 / −0.14 / −0.24 / −0.34 / −0.44 ATR at H = 20 / 40 / 60 / 80 / 100 / 120 (computed here). ETA50 differs by one grid step inside narrow distance bands (§10.6). (ARCH prints 5.06 for H = 120; 0.33·120^0.57 = 5.054.) | ARCH's rule kept (prior ≥ 0.5); DOL-P2 decides | evidence tension; **architect to decide** |
| AI-12 | ARCH §6.2, §8.3 | the "d ≤ 0.33·H^0.57 during lvr warm-up" fallback never fires: §8.2 makes a chart without valid lvr a NONE cell, and p₀ needs no lvr | kept as a guard for na `pPrior` (A invalid) only | dead clause |
| AI-13 | ARCH (no section) vs spec ∞7.6, ledger rows 85, 156, C-17 | path resistance is not specified. The ledger's crypto ≥ 1h opposing-FVG term (OPTIONAL-OFF) is absent from ARCH §8.2 and §17.5, and ARCH §20 does not list it as a deviation | §7.3 counts with weight 0; the crypto term not built in v1 (ARCH §21 RESEARCH LIQ-E12) | gap; errata entry suggested |
| AI-14 | ARCH §17.5 ⑥, §10.6 vs ledger rows 48, 49, 51, 158, 160 | IRL/ERL, round numbers/IPDA, midnight-open anchors, the γ objective and per-chart REACT lifts are OPTIONAL-OFF in the ledger but have no input or code path in ARCH, and §20 does not list them | not built in v1 (§13) | errata entry suggested |
| AI-15 | ARCH §6.1 vs §8.1, BUILD_PLAN S7 | `SRC_SWING_INT` exists in the source enum, but §8.1 and S7 make p = 3 pivots labels only; spec ∞7.1 lists internal swings as candidates | enum value reserved, unused in v1; internal swings are structure labels (no reach test exists for them) | spec coverage note |
| AI-16 | ARCH §6.2, §17.5 | (a) the zone delivery setting (Touch / CE / Full) is referenced but has no input; (b) price events on parked HTF zones (v2 step 12) have no owner; (c) `imPark` eviction is unspecified | (a) fixed CE (δ = 0.5, the v2 default); (b) M06 at E3; (c) farthest first | clarification |
| AI-17 | ARCH §10.1 vs WI P12 (PRESERVE: touch rule for arrays) | O1's strict rule and v2's array touch rule (`>=`) differ for zone targets | strict re-entry for every kind (spec ∞7.4 "one consistent definition"; E3's "re-enters the near edge") | resolved here |
| AI-18 | ARCH §16.1 R4-R6 vs E3 A.0 | PD/PW/PM appear on the first bar of the new period, one bar after E3's `avail`; a first-bar trade-through of the new period is never a recorded sweep | accepted (conservative) | note |
| AI-19 | ARCH §6.2 row "any → 13" | segment-break invalidation is assigned to M04 (step E6), after M06's price events, so the first bar after a hole could record a sweep that happened inside the hole | the segment-break check runs at the start of E3, before any price event | **ordering correction** |
| AI-20 | ARCH §13.1 ghosts | ULTIMATE §4.6 asks to distinguish "sweep followed by continuation / reversal"; ARCH has ghosts but no outcome rule | post-hoc E6 A.3 outcome labels on the ≤ 12 ghosts, Detailed only; first item to drop under time pressure | additive; architect to confirm |
| AI-21 | ARCH §8.2 RESEARCH cell | the curve was fitted on 5m bars only (E3 B.7) but is applied to 1m-15m charts | stated in the K3 source label (§10.1) | labelling |
| AI-22 | ARCH §6.2 touch rule vs E3 H5 | the touch attribute uses a 1-tick rule; E3 H5's null was measured with a 0.10-ATR rule. Neither carries information | ARCH's rule kept; the tooltip cites H5 without implying the same definition | note |

*End of APEX_DOL_SPECIFICATION.md. Every number is quoted from the cited report sections or computed here from published coefficients (§8.5, §10.1, §10.6). No new experimental result is claimed.*
