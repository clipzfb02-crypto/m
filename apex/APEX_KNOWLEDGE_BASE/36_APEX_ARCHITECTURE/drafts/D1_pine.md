# D1 · APEX ∞ architecture draft, Pine-engineering lens (R9 + R2)

- **Role:** architect, Pine-engineering first (R9 senior Pine v6 engineer with R2 DOL engineer). Draft 1 of 3 for the Phase 4 judge panel.
- **Written:** 2026-12-03.
- **Binding inputs:**
  - `apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (cited below as "ledger row N" or "ledger C-NN");
  - APEX ∞ Parts I, IV (§7), XIII-XVIII, XXIV-XXVII and XXIX (`dev-notes/brief/APEX_INFINITY_SPEC.md`);
  - the three user decisions of 2026-12-01 (HANDOFF).
- **Production base:** `indicators/dol_engine.pine`, DOL Engine v2 after the 46-fix overhaul (2,682 lines; validator 0 errors / 2 warnings). Every "v2 Lnnn" below is a line in **that** file, not in the frozen pre-overhaul baseline that `WORKSPACE_INSPECTION.md` cites.
- **Pine evidence used:**
  - E14 (prototypes P1-P6, PineTS parity and prefix tests);
  - atlas 18 (Pine v6 implementation, R10-reviewed);
  - `OFFLINE_TOOLCHAIN.md` §4.4 (v2 repaint, reload and start-point measurements);
  - the docs mirror `scratchpad/docsrc/jabez4jc_pinescriptv6` (limits re-checked for this draft: `writing_scripts/limitations.md`, `reference/request.md`, `reference/chart.md`, `reference/core.md`).
- **What this draft does not claim:**
  - Nothing here has been compiled on TradingView. The compile, Bar Replay, the Profiler and realtime alert delivery are **NOT RUN** (no access).
  - Every operation count in §9 is a code-count estimate, not a measurement.

**Provisional flags used throughout.** **[P-E2]**, **[P-E8]**, **[P-E10]**, **[P-E11]**, **[P-E14]** and **[P-E17]** mark decisions that rest on an experiment whose R10 verification is still pending (ledger §0.5). **[NR-E13]** marks claims that need the 60-test stress suite, which has not been run. Ledger §5 lists what would change each one; §18 here lists what would make this design wrong.

---

## 0. Summary

APEX ∞ becomes **one Pine v6 file** of about 3,500-3,900 lines, organised as **18 file sections (§00-§17) that are a topological sort of the 26 modules**. No module reads a same-bar value from a module declared later. The four places where the spec's module graph *looks* circular are broken by explicit previous-bar state (§2.3).

The design keeps v2's strongest engineering:
- the `[1]` + `lookahead_on` HTF pattern;
- the single confirmed-bar engine gate;
- exact anchoring and the external registry;
- the strict-trade-through sweep rule;
- the zero-drift first-passage maths;
- the candle-colour ledger step;
- the Classic look.

It removes v2's evidence-free scoring layer: the five pillars, the D vector, the killzone affinity, the volume-profile path cost, `f_calMult`, `f_raceAdj` and the live drifting PoT (ledger rows 34, 58, 60, 68, 151-152, 161, 167-168, 224).

It adds the evidence-backed core that v2 lacks:
- ATR100, lvr and the blended unit;
- the volatility regime;
- the 14-state lifecycle;
- the zero-drift U3 cone;
- the compound label gate with a bounded learner;
- the cost/CRR gate with event windows;
- exact sessions;
- typed numbers;
- rare, qualified markers that state their record.

**Engineering headline numbers (design targets):**

| Budget | Platform limit | APEX default | APEX worst case (all options) | v2 today |
|---|---|---|---|---|
| Unique `request.*` calls | 40 (64 Ultimate) | **≤ 5** in code, 3-4 effective | 5 | 8 (v2 L975-977, 1004, 1019-1020, 1066-1067) |
| Tuple elements | 127 | 74 | 74 | ≈ 62 |
| Plot counts | 64 | ≈ 31 | 33 | 10 (6 plots, L2677-2682, + 4 alertconditions) |
| Lines / boxes / labels (script caps) | 500 each | Clean ≈ 2 / 0 / 54; Classic ≈ 8 / 4 / 54 | ≈ 80 / 45 / 110 | 500 declared; ≈ 150 / 163 / 108 worst (atlas 18 F15) |
| Polylines | 100 | 2 | 3 | 0 |
| Per-bar work, confirmed bar | 500 ms per loop | O(P log P), P ≤ 40, est. 5-7 k primitive ops | ≈ 9 k | not measured |
| State gated by `last_bar_index` | — | **none** | none | 4 sites (v2 L1647, 2091, 2095, 2251) |

---

## 1. Engineering principles (binding on Phase 5)

1. **One file, no libraries.** The deliverable is one script (atlas 18 R9-19), and imported libraries count against the request budget.
2. **Topological file order.** The style-guide order (constants → inputs → types → functions → calculations → visuals → alerts) is refined into §00-§17 (§3). A function that reads a global is declared after that global. Lint R5/R6 must report 0 forward references.
3. **One confirmed engine block.** Every state transition, ledger update, lifecycle event, ranking, signal and alert flag is written inside `if barstate.isconfirmed and dataOK` (v2 L1646 pattern; ledger row 2). Anything outside the block is either a global series computed unconditionally (`ta.*`, requests) or a provisional `…Live` readout that is never written back into `var` state.
4. **No `last_bar_index` in confirmed state.** v2's `inCalc` window (L1647, used at L2091, 2095, 2105, 2251) changed 186-779 past DOL Price bars on reload (OFFLINE_TOOLCHAIN §4.4b). APEX computes its engine on every bar. `last_bar_index` may scope only rendering and display statistics that are labelled "last N" (atlas 18 F19 (b)).
5. **Bounded memory for anything learned.** Every learned or cumulative quantity lives in a ring or a capped collection, so that charts loaded from different start points converge (start-point parity, EXP-P2). v2 fails this today: DOL Score agrees on 0% of the last 1,000 bars (§4.4c).
6. **Typed numbers by construction.** No function can format a percentage unless its number kind is K4 or R (§8.4). This makes "no fabricated probabilities" a property of the code, not of reviewer attention.
7. **Zero directional weight is structural, not configurable.** The removed levers (pillar weights, D vector, `ctrMult`, `kzHx`) are deleted from the file, not kept with default 0. That stops a user from re-enabling an evidence-free edge by accident.
8. **Persistent objects for fixed visuals, pools for variable visuals, polylines rebuilt only on a signature change** (atlas 18 F16; E14 P1).
9. **Every module has one owner for each feature.** ATR, TR, pivots, sessions, the volatility percentile and costs are computed once (spec §21 "avoid recalculating the same feature in several modules").
10. **Static gate before every integration:** validator + APX1-APX7 lints + parser + PineTS smoke, prefix (≥ 6 cuts) and start-point runs. The static layer misses undeclared identifiers and type errors (E14 B.2), so the user's TradingView compile is a required step, never optional.

---

## 2. The 26 modules

### 2.1 Module contracts

Notation:
- **In (same bar)** = values produced earlier on the same confirmed bar.
- **In (prev)** = `var` state written on an earlier bar.
- **Owns** = the state the module alone may write.
- **Ledger** = the evidence rows that bound what the module may do.
- **v2** = the source lines it evolves from.

| # | Module | Owns (state) | In (same bar) | In (prev) | Outputs | Ledger role | v2 source |
|---|---|---|---|---|---|---|---|
| 01 | Data Integrity | `dq*` flags; warm-up counters; segment-break flag | OHLCV, `time`, `syminfo.*`, `chart.is_standard` | — | `dataOK`, `stdChart`, per-module DQ state ∈ {VALID, NEUTRAL, MISSING, INSUFFICIENT, INVALID, UNAVAILABLE}; `gapBar`; `isCrypto24x7`; `delayedLive` (display only) | rows 2, 11, 15-19 | engine gate L1646; `tfWarn` L1100-1105 |
| 02 | Instrument Normalisation | — (pure series) | M01 | — | `tr`, `atr14`, `atr100`, `atr200`, `atrE` (geometry floor), `lvr`, `uBl` = √(ATR14·ATR100), `tick`, `pointValue`, helpers `f_dAtr`, `f_dTk` | rows 6-9 | L926-930 |
| 03 | Market Structure | chart-TF pivots (p = 3 internal, p = 5 swing), protected/weak refs, range box, EQ marks | M01, M02, M13 (HTF tuples) | own pivot state | pivot events stamped at **confirmation** bar; BOS/CHoCH close events; `protH/protL`; range box edges; MSS / failed-break reason codes (all weight 0) | rows 20-35 | `f_structure` L750-835; pivots L931-936; OB swing state L1131-1136 |
| 04 | Liquidity Database | `lqPool` (≤ 40), `lqReg` (≤ 60), `imPark` (≤ 30), id counter | M02, M03, M07 (via insert API), M12, M13 | own | the candidate set (spec §7.2 fields); insert, merge and anchor API | rows 36-56 | L1110-1119; L1177-1335; steps 9-12 L1914-2060 |
| 05 | Liquidity Clustering | `lqRegions` (rebuilt each bar) | M04 | — | bounded-span clusters and price-region objects: centre, width, members, independent formations, source mask, age and touch spread; `clusterId` on each member | rows 57-60 | `f_stackSide` L1337-1371; step 16 L2106-2122 |
| 06 | Liquidity Lifecycle | `st`/`stBar` on each candidate; `lqWatch` (post-sweep watch, ≤ 32) | M01 (gap flag), M02, M04 | own | the 14-state transitions of price events; one event per side per bar; terminal removals; reason codes | rows 61-76 | `touched` L653-654; `track` L680-690; step 3 L1686-1721; step 4 L1722-1728 |
| 07 | Imbalance Engine | `imFvg` (≤ 60), `imOb` (≤ 30), `imIfvg` (≤ 10) | M02, M03 | own | FVG records (bounds, CE, formation ATR, age, mitigation), void merge, iFVG and optional OB/breaker; inserts targets into M04 | rows 77-88 | L949-965; steps 5-8, 13 (L1729-1913, L2061-2084) |
| 08 | Trend Engine | ER20 hysteresis state | M02 | own | `trState` (descriptive; weight 0); `drift = 0` by definition; optional EMA200 | rows 89-96 | — (v2 `potMu` L969 removed) |
| 09 | Volatility Engine | Hys-B state and dwell; TR slot table (≤ 1h charts); shock clock | M02, M12 (slot index) | own | `vPct` (continuous), `vState` ∈ {COMPRESSED, NORMAL, EXPANDED}; `terc` (E1 tercile); `shockAge`; `lvr` re-exported | rows 97-107 | — (new; E14 P4) |
| 10 | Volume Engine | volume slot table (20 sessions) | M01, M12 | own | `wV` trust gate, `rvol` (readout), `thin` flag (feeds M22) | rows 12-13, 108-119 | — (v2 profile L1064-1098 removed) |
| 11 | Auction Engine | (optional) session profile rows | M02, M12, M13 (LTF arrays above 1H) | own | optional VA/POC *estimate* context row; no targets, no path cost | rows 114-116 | `f_profile` L1506-1537 (re-homed, OFF) |
| 12 | Session Engine | session trackers; calendar trackers (PD/PW/PM); exactness cache per day; clock slot profile | M01, M02, M13 (LTF arrays) | own | session H/L (final at the close of the bar containing the session end, flagged EXACT or APPROX); PD/PW/PM; OR15/30 (optional); `slotIdx`; `clockFactor` (provisional); scheduled-break times | rows 40-41, 122-130 | `f_rangeTrack` L859-885; `f_sessTrack` L887-915; trackers L1013-1044 |
| 13 | Higher-Timeframe Engine | TF ladder; new-period flags | inputs, M01 | `f_structure`/`f_htfFvg` code (§06) | R1-R4 tuples; row states `s_k`, quality `q_k`; HTF pivots and FVGs; prior-period H/L; LTF arrays | rows 3-5, 131-137 | L61-96; L975-1007; `f_tfSafe` L581-582 |
| 14 | Intermarket & Events | parsed event table (`evT`, `evTier`); optional reference cache | inputs (text area), M02, M13 (R5) | own | `evInWindow` (tier), `evInHorizon`; optional reference values with `q_ref`; optional sister-swept flag | rows 138-146 | — (new) |
| 15 | Feature Registry | `fxReg` (≈ 30 `Feat` records) | M01-M14 | — | one typed snapshot per bar: value, group, evidence level, DQ state, weight (directional weight 0 for every group); reason-code feed | rows 235-236 | — (new) |
| 16 | Regime Engine | — | M08, M09, M03 (range box) | — | descriptive market-state label (spec §13's ten states mapped); never switches logic | rows 97, 102-103, 106 | — |
| 17 | DOL Ranking | selection memory (`activeUp`, `activeDn`, challenger) | M02, M04-M07, M09, M12 (clock), M21 **read API** | M21 level shift; own selection | per candidate K3 `pReach(H)`, K2 rank per side; best buy-side and best sell-side; leading destination; Active↔Approaching (derived state 4↔5); race "which first / neither within H"; path-resistance reason codes | rows 147-160 | `evaluate` L696-738; steps 17-19 L2123-2249 |
| 18 | Directional Engine | — | M03, M13 | — | `dirState` ∈ {−1, 0, +1}, descriptive ("structure state, not a forecast"); no probability, no votes | rows 177, 34, 152 | D vector L2085-2093 (removed) |
| 19 | Setup Engine | (optional) per-setup context ledger | M03, M06, M09, M16, M17 | — | setup-family tag (continuation / reversal / range / expansion / destination) as a reason code; never BUY/SELL | rows 178-179, 184 | — |
| 20 | Forecast Engine | cone rings `fcRing` (anchors × terciles); coverage ring | M02, M09 (tercile) | own history `[k]` | per-anchor ring counts → `nEff`, gate {0, 1, 2}; on the last bar q10/q50/q90 per anchor; zero-drift Expected Path; coverage self-check over the last 200 cones | rows 189-202 | `f_reachD` L1447-1462 (replaced) |
| 21 | Calibration Engine | shipped prior tables (const); random-level survival surface (bounded); OE50 rings per bucket; probes; trials; gate stats | M17 (candidates), M22 (stops, costs), M23 (markers) | own | `f_pPrior(d, H)`, `f_levelShift(bucket)` (read API); gate state K3→K4 per outcome and H; scorecards; marker, mirror and placebo ledgers; zero-drift baseline | rows 161-176, 232 | surface L1152-1154, L1387-1423; ledger L1157-1172, L1548-1622 |
| 22 | Risk Assessment | — | M02, M03 (`protH/L`), M04 (opposing pools), M10 (`thin`), M12 (breaks), M14 (events), M17 (target), M20 (H) | — | structural stop S; cost c (ESTIMATED / MANUAL / INCOMPLETE); CRR, CMR, RR_net, BE_net; gap-risk L_real; `tradeState` ∈ {OK, MARGINAL, POOR, INCOMPLETE} with reason | rows 203-212 | `f_invalidation` L1465-1487 |
| 23 | Signal Engine | marker state machine; cooldown per side; `sgMarkers` (≤ 50) | M01, M09, M13 (`s_k`, `q_k`), M17, M20 (`nEff`), M22 | own | `sgState` (NEUTRAL / QUAL_BUY / QUAL_SELL); transition events; invalidation; marker records with tooltip text | rows 180-188 | — (new; E14 P5) |
| 24 | Alert Engine | dedup keys per class | M06, M17, M20, M23 event flags | own | `alert()` dispatch; 11 `alertcondition`s | rows 213-214 | L2290-2307 |
| 25 | Visual Engine | persistent objects; object pools; polylines | everything (read only) | own handles | Clean / Detailed / Debug views; Classic preset; markers; path and cone; target zone | rows 215-224 | L2310-2540 |
| 26 | Debug & Diagnostics | log ring | everything (read only) | — | dashboard table; data-window export (first 20 plots stable); gated `log.info` trail; scorecards | rows 170-174, 220, 229-230 | L2541-2682 |

### 2.2 Same-bar dependency graph (a DAG)

Edges point from a producer to its consumers within one confirmed bar:

```
M01 → M02 → {M03, M08, M09, M10, M12, M22}
M13(requests) → {M03, M12, M14, M11}      M12 → {M09, M10, M04, M22, M17(clock)}
M03 → {M07, M04, M18, M19, M16, M22}       M07 → M04 → M05 → M06
M06 → {M17, M19, M24}                      M08, M09 → M16 → {M19, M15}
M01..M14 → M15 (snapshot)                   M17 → {M18*, M19, M22, M23, M21(issue)}
M09 → M20 → M23                             M22 → M23 → {M21(issue), M24}
M24, M25, M26: sinks (read only)            (*M18 reads M03/M13 only; it takes no input from M17)
```

**Topological order used in the engine block:** M01 → M02 → M13 → M12 → M14 → M03 → M07 → M04 → M05 → M06 → M08 → M09 → M10 → M11 → M16 → M15 → M17 → M18 → M19 → M20 → M22 → M23 → M21(issue) → M24 → M25 → M26.

Spec numbers do not follow the dependency order. M07 must run before M04 because imbalance candidates are inserted through M04's API, and M13 must run before M03 because the HTF tuples feed structure.

### 2.3 Four apparent cycles, each broken by previous-bar state

| Apparent cycle | Why it looks circular | How it is broken | Causality argument |
|---|---|---|---|
| M17 ↔ M21 | Ranking reads the calibrated level; calibration learns from ranking's probes | M21 is split into a **read API** (`f_levelShift`, declared in §12, reads `var` rings) and two engine steps: **resolve** at the top of the bar and **issue** at the bottom. M17 reads the shift as resolved through bar t | A probe resolves only at t₀ + H (cohort-delayed, E4 §6.3), from bars ≤ t |
| M06 ↔ M17 | "Approaching" needs P_reach(H) ≥ 0.5 (E6 Part E.3), which M17 computes | M06 owns the price-event transitions (touch, sweep, reclaim, accept, consume, eject). M17 owns the **derived** state 4↔5 after it computes `pReach` | Both use bar-t data; M17 runs after M06 |
| M20 ↔ M25/M23 | The path's colour comes from the marker state; the marker gate needs the cone's n_eff | M20 outputs geometry and `nEff` only. The **colour** is applied in M25, which reads both | One-way: M20 → M23 → M25 |
| M23 → M23, M17 → M17 | Cooldown, persistence, challenger hysteresis | `var` state from earlier bars only | Memory is bounded: cooldown 6 bars, challenger 2 bars; selection memory dies with the active target |

There is no other back-edge. Phase 5's lint R5/R6 (forward references) plus a review of `var` reads enforce this.

---

## 3. One-file layout: section and declaration order

The order follows atlas 18 §7.4, refined so that each module's pieces land where Pine's rules require them. History-dependent calls stay at global scope (CW10003). Functions that read globals come after those globals, and nothing is referenced before its declaration.

| § | Section | Contents | Modules | Notes |
|---|---|---|---|---|
| §00 | Header | `//@version=6`; licence; description; honesty and non-repaint statement listing what is NOT RUN; `indicator(...)`; `max_bars_back(time, 5000)`; three comment ledgers (requests, plots, drawings) | — | `indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, max_bars_back = 500, max_lines_count = 500, max_boxes_count = 500, max_labels_count = 500, max_polylines_count = 10)` |
| §01 | Constants and enums | `G_*` groups; `TT_*` tooltips; `ST_*` (14 states); `SRC_*`; `KD_*` (kinds); `NK1..NK4, NKR`; `LV1..LV5`; `RC_*` reason bits; `DQ_*`; enums `Mode`, `Style`, `View`, `Look`, `MarkCol`, `Sizing`, `CostSrc`, `HysSet` | — | Enums must precede `input.enum` |
| §02 | Inputs and effective settings | 7 groups (§10); then **pure derivations of inputs only**: preset overrides (`eff*`), TF ladder (v2 L73-96 logic), H, cone anchors, horizon-range flags | 13, 25 | No series here, except `timeframe.*`, which is simple |
| §03 | Types | `Liq`, `Watch`, `Region`, `Zone`, `Ext`, `Trial`, `Probe`, `QBuf`, `Marker`, `Feat` (§4) | 04-07, 20-23 | Field defaults are const or `na` |
| §04 | Pure helpers | erfc/Φ/first passage/race (v2 L425-499); logit; overlap-aware interval; name/format helpers; `f_tag`, `f_fmtProb` (§8.4); `f_tfSafe`, `f_tfLabel`, `f_tfRatio`; session timestamp helper; cost presets | 02, 12, 17, 21, 25 | Read no globals |
| §05 | Methods | `Liq.nearEdge/distance/touched/tag`; `QBuf.add/quant/count`; `Zone` helpers | 04, 06, 20 | Mutate only `this` |
| §06 | Series functions (stateful, called unconditionally, also inside requests) | `f_structure` (M03 code), `f_htfFvg` (M07 code), **`f_ctx`** (M13 wrapper: structure + FVG + prior period), `f_rangeTrack`, `f_sessTrack` | 03, 07, 12, 13 | `[1]`-shifted outputs for request use |
| §07 | M01-M02 global series | `dataOK`, `stdChart`, gap flag, `tr`, `atr14`, `atr100`, `atr200`, `atrE`, `lvr`, `uBl`, `tick` | 01, 02 | All `ta.*` unconditional |
| §08 | All requests | R1-R5 (§6) with the budget comment; derived `s_k`, `q_k`, new-period flags, HTF pivots/FVG; LTF arrays; event-window parse on `barstate.isfirst` | 13, 14 | The only place `request.*` appears |
| §09 | Session engine | slot index; per-day session bounds via `timestamp(tz, …)`; exactness test; trackers; PD/PW/PM; OR; clock profile | 12 | Reads LTF arrays from §08 |
| §10 | Context series | M03 raw pivots `ta.pivothigh/low` (3 and 5); displacement attributes; raw FVG booleans (M07); ER20 (M08); TR slot ratio, `ta.percentrank` ×2, Hys-B inputs, tercile, shock (M09); volume gate and RVOL (M10); random-level window extremes `ta.highest/lowest(high/low, H)` (M21) | 03, 07-11, 21 | Global, unconditional |
| §11 | State | every `var` collection and scalar (§4.3) | 04-07, 17, 20-24 | — |
| §12 | State helpers and stateful global calls | M04 insert/merge/anchor (v2 L1177-1335); M05 cluster builder; M06 `stepLife`; M21 read API (`f_pPrior`, `f_levelShift`, `f_gate`); M22 cost helpers; M20 `f_coneAnchor` **called here at global scope** for each anchor | 04-06, 20-22 | Declared after the state they read |
| §13 | Engine (confirmed) | `if barstate.isconfirmed and dataOK`: steps E1-E16 (§3.1) | 03-24 | The only writer of confirmed state |
| §14 | Live | `…Live` readouts: UNC sweep tag, live distance; never written to `var` | 06, 25 | Display only |
| §15 | Alerts | `alert()` dispatch under the confirmed flags; 11 `alertcondition`s at global scope | 24 | — |
| §16 | Visuals | `if barstate.islast`: persistent objects through setters; pools; polyline rebuild on a signature change; Classic table | 25 | `tailBar` updates for iFVG right edges (v2 L1653, 1803) |
| §17 | Debug | dashboard table (Debug view); data-window plots (stable first 20); gated `log.info` | 26 | — |

### 3.1 Engine-block step order (§13)

v2's 21 steps (L1655-2258) are re-sequenced by module. The one ordering rule kept from v2 is "grade the ledger before sweeps delete levels" (v2 step 2 before step 3).

| Step | Module | Work | Replaces v2 |
|---|---|---|---|
| E0 | 01, 02 | `dataOK`, `stdChart`, warm-up flags (bar_index ≥ 513 for the 500-bar percentile, E14 Addendum A) | gate L1646 |
| E1 | 21 resolve | step open trials and probes with bar t's OHLC (candle-colour rule, v2 L1556-1581); resolve probes whose t₀ + H = t; update the OE50 rings; update the random-level surface for the window that started at t − H | steps 0 and 2 (L1655-1661, 1677-1685) |
| E2 | 06 | lifecycle on `lqPool` and `lqWatch` (§5); drop raided registry entries | steps 3-4 (L1686-1728) |
| E3 | 03 | confirm pivots (p = 3, 5) at bar t = pivot + p; close-rule BOS/CHoCH events; protected/weak; NR7 range box; EQH/EQL marks | step 1 (L1662-1676) and `f_structure` on chart |
| E4 | 07 | FVG detect and void merge; mitigation crop; FVG → iFVG; optional OB/breaker; insert targets through M04 | steps 5-8, 13 |
| E5 | 04 | insert chart swings, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges into registry/pool; de-dup at creation within 0.10·A; registry → pool re-entry; HTF FVG parking; eject beyond 15 ATR (`atrE`); budget trim by a geometry key | steps 9-12, 18 |
| E6 | 05 | per-side price sort; bounded-span clusters; price regions; attributes only | step 16 |
| E7 | 08-11 | confirmed updates of the ER hysteresis, Hys-B state (P4 logic), shock clock, volume gate | — |
| E8 | 16, 15 | regime label; registry snapshot | — |
| E9 | 17 | `pReach` and rank per side; best up/down; leading destination; Approaching flags; challenger hysteresis; reason codes | steps 17, 19 |
| E10 | 18, 19 | descriptive direction; setup tags | step 14 (removed) |
| E11 | 20 | Expected-Path anchor values; scenario invalidation check (boundary traded through) | — |
| E12 | 22 | structural stop, costs, CRR, events, breaks → `tradeState` | `f_invalidation` |
| E13 | 23 | qualified-state test (§7.2); transitions; marker records and labels | — |
| E14 | 21 issue | issue sparse probes; open marker, mirror and DOL-target trials (entry at the next open) | step 20 |
| E15 | 24 | set event flags and dedup keys | `annNow` logic L2284-2288 |
| E16 | 26 | append to the log ring (Debug only) | — |

---

## 4. Types, collections and the liquidity candidate database (spec §7.2)

### 4.1 `Liq`: one candidate (replaces `Level`, v2 L334-365)

Every spec §7.2 field is present. The v2 pillar fields (`prox`, `fresh`, `conf`, `dens`, `draw`, `mult`, `score`, `coil`, `induce`, `inner`, `hlMult`) are deleted.

```pine
type Liq
    int   id                 // run-local id (dedup inside one run only)
    int   kind               // KD_BSL, KD_SSL, KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN, KD_BRK_UP, KD_BRK_DN, KD_RNG_H, KD_RNG_L, KD_GAP
    int   src                // source category: SRC_SWING_INT, SRC_SWING, SRC_STF, SRC_HTF, SRC_PD, SRC_PW, SRC_PM, SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM, SRC_OR, SRC_RANGE, SRC_IMB
    int   side               // direction: +1 above price (buy-side), -1 below (sell-side), fixed at confirmation
    int   tfSec              // HTF relevance: seconds of the source timeframe
    float price              // level price (pool) or near edge (zone)
    float top
    float bottom
    float oTop               // original range
    float oBot
    int   formT              // formation timestamp (time of the printing candle)
    int   confT              // confirmation timestamp (time_close of the confirming chart bar)
    int   anchorBar          // printing candle (display anchor only)
    int   confBar            // age = bar_index - confBar
    int   touches     = 0    // attribute (E3 H5: weight 0)
    int   eqCount     = 0    // attribute (C-19: weight 0)
    int   clusterId   = -1   // M05
    int   sweepsPrior = 0    // same-side sweeps in the 24 bars before confirmation (attribute)
    int   st          = 3    // ST_CONFIRMED (§5)
    int   stBar       = na
    float maxAway     = 0.0  // origin lockout (v2 track L680-690)
    float fill        = 0.0  // partial consumption (zones)
    float invPx       = na   // invalidation condition: the price whose trade-through ends the candidate
    int   expBar      = na   // expiration condition: na = none (E6 B.6: resource rule only)
    int   rc          = 0    // reason-code bitmask (zero-weight attributes)
    float prom        = 0.0  // attribute
    float qual        = na   // attribute (FVG/OB clutter filter only)
    float dAtr        = na   // cached by M17: ATR-normalised distance
    int   dTk         = na   // cached by M17: tick-normalised distance
    float pReach      = na   // K3, H-specific (M17)
    int   rank        = na   // K2 within side (M17)
```

- **Identity across runs** uses (kind, `math.round(price / syminfo.mintick)`, `formT`), never `id` (atlas 18 F19 (c)). `method sameAs(Liq a, Liq b)` compares the three fields. Alerts and ledgers dedupe on this triple, so a reload or a server-side alert names the same level.
- **"Do not create duplicate candidates for the same event"** is enforced at creation by v2's merge path (`f_findLiq`/`f_mergeAt`, L1183-1230), within 0.10·A (E6 D.1). The registry adds a second exact-price dedupe (`f_pushExt`, L1304-1335). The merge keeps the outer price and counts `eqCount`. v2's tier upgrade becomes an attribute: the higher-tier source is recorded, but it carries no weight.

### 4.2 Other types

| Type | Purpose | Fields (abridged) | Cap and eviction |
|---|---|---|---|
| `Watch` | Post-sweep bookkeeping for states 7b → 9/10/12, which runs for up to 2 + 11 bars after the first trade-through `ts` | `liqKind`, `side`, `price`, key triple, `ts`, `pen` (max penetration / A), `k` (closes since ts), `st`, `accBar`, `gap`, `src` | 32, FIFO; most entries resolve within 13 bars |
| `Region` | M05 cluster / price region | `side`, `lo`, `hi`, `center`, `nMembers`, `nIndep` (distinct `formT`), `srcMask`, `oldestT`, `newestT`, `touches`, `dAtr` | rebuilt each confirmed bar, ≤ 40 |
| `Zone` | FVG/OB tracker and iFVG (kept from v2 L368-379) | v2 fields plus `ce`, `formAtr`, `mitig` (0 none, 1 touch, 2 CE, 3 full), `nMerged` (void merge) | FVG 60, OB 30, iFVG `ifvgMax` ≤ 10 (v2 L1779-1782, L2082-2083) |
| `Ext` | External registry entry (kept from v2 L382-389) | v2 fields plus `formT` | 60; **eviction key = distance in `atrE`, farthest first** (replaces v2's tier-decay key, L1975-1984, which ranked on an evidence-free tier) |
| `Trial` | Ledger record (reworks v2 L392-412) | `role` (MARKER, MIRROR, DOL, PLACEBO), `side`, `bar0`, `entry` (set at the next open), `tgt`, `stop`, `costPx`, `atr0`, `risk`, `bars`, `race`, `status`, `rNet` | open ≤ 64; closed outcomes go into rings of the last 200 per role |
| `Probe` | Calibration probe (E14 P3 design, made sparse) | `side`, `bucket`, `lvl`, `bar0`, `pPrior`, `hit` | pending ≤ 2 sides × 7 buckets × (H / s + 1) with stride s = max(1, round(H / 10)); ≈ 154 at H = 60 |
| `QBuf` | Ring with an optional sorted mirror (E14 P2) | `ring`, `sorted`, `head`, `cap`, `mirrorOn` | cap = 33·k per anchor and tercile (E1 §11.4) |
| `Marker` | Signal record | `side`, `bar0`, key of the target, `tgtPx`, `invPx`, `crr`, `rr`, `state`, `lb` (label) | 50, FIFO; the label is deleted with its record |
| `Feat` | Registry row | `name`, `grp`, `lvl`, `dq`, `v`, `wDir` (always 0.0) | ≈ 30, built on bar 0 |

### 4.3 State collections (§11), with memory budget

| Collection | Owner | Elements (worst) | Notes |
|---|---|---|---|
| `lqPool` array<Liq> | M04 | 40 | v2 `poolMax` (L141) |
| `lqReg` array<Ext> | M04 | 60 | v2 L1975 |
| `imPark` array<Liq> | M04 | 30 | v2 `hfReg` L1117, L2058 |
| `lqWatch` array<Watch> | M06 | 32 | new |
| `lqRegions` array<Region> | M05 | 40 | rebuilt each bar |
| `imFvg` / `imOb` / `imIfvg` | M07 | 60 / 30 / 10 | v2 |
| `tfOpenBar` map<int,int> + queue | M04 | 4,000 pairs | v2 L1258-1266 (well under the 50,000-pair map limit) |
| `fcRing` array<QBuf> | M20 | 8 anchors × 3 terciles × 33·k: Σk = 424 at H = 120 → 41,976 floats (rings) | each ring ≤ 3,960 < 100,000 per array; sorted mirrors only in the display window (§9.2) |
| `caSurf` 2 × (ring 5,000 + 61-bin survival counts) | M21 | 10,122 | bounded replacement of v2 `sUp/sDn` (L1153-1154) |
| `caOe50` 7 buckets × N = 600 (y, e) | M21 | 8,400 | bounded OE50 |
| `caProbes` array<Probe> | M21 | ≈ 154 at H = 60 (≈ 300 at H = 120) | sparse probing |
| `caTrials` + result rings | M21 | 64 open + 4 roles × 200 | — |
| TR / volume slot tables (≤ 1h charts) | M09, M10 | slotsPerDay × 20 sessions: 1m → 28,800 floats each | flat arrays, ring index per slot |
| `sgMarkers` array<Marker> | M23 | 50 | — |
| `evT`, `evTier` | M14 | ≤ 200 lines | parsed once on bar 0 |

Total memory stays two orders of magnitude below the collection limits (100,000 elements per collection, `limitations.md` "Collections").

---

## 5. The 14-state lifecycle (spec §7.4; E6 Part D) as Pine code

### 5.1 Representation

- States are `const int ST_DISCOVERED = 1 … ST_EXPIRED = 14`, stored in `Liq.st` (pool members) or `Watch.st` (post-sweep).
- **States 1-2** (Discovered, Provisional) are not pool objects. They are represented by:
  - the running extremes of open windows (developing day/week/session H/L, kept as scalars in the M12 trackers);
  - optionally, provisional pivots with 1…p−1 right bars.

  Both are display-only in Detailed view, labelled "provisional", and never scored. That costs no allocation per bar.
- **State 7a** (Swept, unconfirmed) is a `…Live` flag computed in §14 from committed pool state. It is never written to `st` (E6 B.4: closes back inside 49-51% of the time).
- **Terminal states** (8, 9, 12, 13, 14) remove the object from `lqPool`/`lqWatch`. They append one event to the event stream (alerts, ghost trail, ledger) and the key triple to a "dead keys" ring (cap 64). The dead-keys ring stops a raided level from re-entering through the registry, which repeats v2 step 4 (L1722-1728).

### 5.2 Transition table (owner, condition at a confirmed close, side effect)

A = ATR14 at the previous close; P = level price; BSL shown, SSL mirrored; `ts` = the first bar with `high > P`.

| From → to | Owner | Condition | Event / side effect |
|---|---|---|---|
| 1/2 → 3 Confirmed | M03, M12, M13 | pivot gets p right bars; window/session/HTF bar closes | `confT = time_close`; merge if within 0.10·A of a live same-side level (no new id) |
| 3 → 4 Active | M04 | next confirmed bar | eligible for ranking once 0.25 ≤ d ≤ 6 ATR and the origin lockout is cleared (v2 L726-730: 3 bars and 1 ATR) |
| 4 ↔ 5 Approaching | **M17 (derived)** | `pReach(H) ≥ 0.5`; fallback d ≤ 0.33·H^0.57 when no K3 is available; optional "imminent" d ≤ 0.18 | reason code only |
| 4/5 → 6 Touched | M06 | `high ≥ P − tick and high ≤ P` | `touches += 1` (attribute) |
| 4/5/6 → 7b Swept | M06 | `high > P and close > P` at ts; GAP if `open > P` | leaves the target set; `Watch` created; one event per side per bar |
| 4/5/6 → 8 Rejected | M06 | `high > P and close ≤ P` at ts; WP if pen < 0.33·A, else SR (label only) | terminal; event |
| 7b → 9 Reclaimed | M06 | first close ≤ P at k = 1 or 2 (N = 3 closes including ts) | terminal; event |
| 7b → 10 Accepted beyond | M06 | closes > P at k = 0, 1, 2 (K = 3) | `accBar = ts + 2` |
| 10 → 9 (label FB) | M06 | a close ≤ P within M = 11 bars after `accBar` | terminal; event |
| 10 → 12 Consumed | M06 | no such close for 11 bars | terminal |
| zone → 11 Partially consumed | M06 / M07 | touched but `fill < delivAt` (Touch / CE / Full; v2 L1693-1704 crop) | the range is cropped; the zone stays live |
| any → 13 Invalidated | M04 | ejected beyond 15·`atrE` (v2 L1706); segment break (M01); merged at creation | terminal or parked (HTF FVG → `imPark`, v2 L1717-1719) |
| any → 14 Expired | M04 | budget trim beyond 40, farthest first; optional age cap (default none) | terminal (a resource rule, not evidence) |

**Invariants**, asserted in Debug (E6 D.3):
1. A pool produces at most one sweep event, because its first trade-through ends its life as a target.
2. Candidates merge at creation within 0.10·A.
3. Every aggregate (alerts, reason codes) takes one event per side per bar, keeping the highest-tier event for the label.
4. No transition writes any score, rank, direction or probability.

v2's `liqEvt` (L1704-1706, L1663) is deleted (ledger row 68).

### 5.3 Per-bar cost

`stepLife` is a method on `Liq` with O(1) work. The lifecycle loop is O(P + W) = O(40 + 32) per confirmed bar. Removals use descending loops guarded by `size() > 0` (atlas 18 F8).

---

## 6. `request.*` plan (Module 13/14)

### 6.1 The calls

All calls follow one pattern: `request.security(syminfo.tickerid, f_tfSafe(tf), f_ctx(...), lookahead = barmerge.lookahead_on)`. Every element inside `f_ctx` is `[1]`-shifted, except an unshifted trailing bias pair kept only for the optional fresh read (v2 L832-834 design).

| # | Call | Expression (elements) | Default | Purpose | Replaces v2 |
|---|---|---|---|---|---|
| R1 | `request.security`, HTF (D in Day mode) | `f_ctx(3)` = 14 structure (v2 `f_structure` tuple, incl. `protH/protL`, which v2 never used) + 5 FVG (`f_htfFvg`) + `high[1]`, `low[1]`, `time[1]` = **22** | ON | HTF structure row, HTF pivots → registry, HTF FVG targets, confirmed prior-period H/L (PDH/PDL when HTF = D, PWH/PWL when HTF = W), new-period detection from `time[1]` | L975 + L1004 + L1019 (3 calls → 1) |
| R2 | `request.security`, STF (4H) | `f_ctx(3)` = **22** (FVG fields unused) | ON | STF row; STF pivots | L976 + L1020 |
| R3 | `request.security`, EXE (1H) | `f_ctx(3)` = **22**; **skipped** when EXE = chart TF (the chart-TF `f_ctx` is then used directly) | ON when EXE > chart | EXE row; structural invalidation fallback (`protH/L`) | L977 |
| R4 | `request.security_lower_tf` | `[high, low, time, volume]` = **4** arrays, at `ltfTf` = the largest TF dividing every session boundary in use (30 for :30 boundaries, 15 for OR15, 60 otherwise) and ≤ chart TF; `ignore_invalid_timeframe = true` | declared always; real data only where the exactness test fails or the optional profile is on above 1H | exact session H/L (E8 B.2 A5); optional auction profile | L1066 + L1067 (2 calls → 1) |
| R5 | `request.security`, reference symbol | `[close[1], high[1], low[1], time[1]]` = **4**; `ignore_invalid_symbol = true` | OFF (input) | optional intermarket readout; sister-swept research term | — |

- **Unique calls:** 5 in code. With defaults, 3 carry HTF data (R1-R3) and R4 returns one element per bar on charts where sessions are exact. That meets the "≤ 5 by default" target (ledger row 137, C-27) and keeps 35+ calls of headroom under the 40-call limit (`limitations.md` "Number of calls").
- **Tuple elements:** 22 + 22 + 22 + 4 + 4 = **74 ≤ 100** (atlas 18 F12 target), against a limit of 127.
- **Why not separate D/W/M requests for PD/PW/PM?** v2's L1019-1020 calls exist only to fix the first partial period. APEX instead:
  - discards the first partial period of each calendar tracker (LFP P15, WI P15);
  - reads the confirmed prior period of the HTF from R1's `high[1]/low[1]`.

  This saves 2 calls. PMH/PML come from the chart-TF tracker. When history is too short, they are "insufficient history", never a partial print presented as final.

### 6.2 Rules applied to every request

1. **`[1]` + `lookahead_on`, never `lookahead_off`** (APX3 and APX7 lints; E11 §6: a leak lifts no-skill accuracy by 4.8-18.5 pp).
2. **Guard:** if `timeframe.in_seconds(tf) ≤ timeframe.in_seconds()`:
   - `f_tfSafe` returns the chart TF;
   - the row's outputs are discarded: `q_k = 0`, row "N/A" (v2 L1100-1105 kept);
   - auto-fit steps up the ladder (v2 L85-96).
3. **New HTF period = `time[1]` from the tuple changes,** never `timeframe.change(tf)`: 1,693/1,699 mismatches at 240 versus 0/1,634 (E14 P6, R-13). `timeframe.change("D"/"W"/"M")` stays only for the **chart-TF** calendar trackers, which never mix with request data.
4. **Fresh read on the HTF-closing chart bar:** OPTIONAL-OFF (ledger row 5). v2 uses it by default for the bias table (L984-996 via `f_tfClosed` L592-595). It depends on `time_close(tf)` and `time(tf, bars_back = -1)`, both untestable offline (R-11, R-12). APEX shows the `[1]` value by default. With the option on, it shows the fresh value labelled "provisional until TradingView-verified".
5. **Dynamic requests:** every call sits at global scope and runs unconditionally. Whether a never-executed conditional request loads its dataset is undocumented (atlas 18 §8 Q6), so APEX does not rely on conditional requests to save budget.
6. **`calc_bars_count`** is not set on requests or in `indicator()`. It moves the history start like `last_bar_index` does (atlas 18 F19 (b)).
7. **Reference symbol:** `ignore_invalid_symbol = true` and the last valid value is held through a single-bar na (E14 P6 lesson). `q_ref = 0` means "n/a (weight 0)". The indicator works without it.

### 6.3 Row states for M13 (E11 §9.2)

```pine
int   sH = q_H == 0 ? 0 : (htfBias1 != 0 ? htfBias1 : htfIBias1)   // swing state, internal while the swing is undecided (v2 L2525-2527 rule)
// equal row weights (E11 §9.2); declared after q_H..q_E and sH..sE, so it reads them without a forward reference
f_Ac(int c) => c * (q_H * sH + q_S * sS + q_E * sE) / math.max(q_H + q_S + q_E, 1e-9)   // λ = 0: readout and BALANCED abstention only
```

`q_k = 0` while warming up, when HTF ≤ chart, when the read is na, or when the value is older than one HTF bar (the `time[1]` age check). n_eff uses the ρ priors from E11 §9.2 and is shown as "consensus over about 2 effective timeframes", never as a % **[P-E11]**.

---

## 7. Signal engine and markers (user decision 1)

### 7.1 States

`sgState ∈ {NEUTRAL, QUAL_BUY, QUAL_SELL}`, a `var int` written only in E13. A marker is emitted **only on a transition** into QUAL_*. A marker ends on any of:
- invalidation (the structural stop traded through, confirmed);
- the target traded through;
- H bars elapsed;
- the leading destination switching side.

The end is a transition to NEUTRAL and fires the NEUTRAL alert.

### 7.2 Qualification (ledger Part 3.12, implemented as gates; none adds evidence)

```pine
bool gDraw  = bestSide != 0 and lead.st <= ST_APPROACHING and lead.dAtr >= 0.25 and lead.dAtr <= 6.0 and reachWarm
bool gVol   = vState != VS_EXPANDED and shockAge > H / 4 and fcNeffNow >= 25            // cone gate 2 at H
bool gCost  = tradeState == TS_OK and not evInWindowA and not evInHorizon and not breakInHorizon
bool gData  = costSrc != CS_INCOMPLETE and stdChart and dataOK
bool gMode  = modeIn == Mode.fast or (confirmed1 and f_Ac(bestSide) > -1.0)              // BALANCED: 1-bar confirmation, abstain on full opposition
bool gCool  = bar_index - (bestSide == 1 ? lastMarkUp : lastMarkDn) >= 6                    // var ints, per side
bool qual   = gDraw and gVol and gCost and gData and gMode and gCool
```

- `bestSide` is the side of the **leading destination**: the higher K3 `pReach`, which under e = 0 means the nearer target. When the two are equal within 1e-6, no side leads and the state stays NEUTRAL.
- **BALANCED `confirmed1`:** the same qualification held on the previous confirmed bar. That is the E16 B.7 one-bar confirmation: same expectancy per trade, fewer and later markers.
- **Deviation D-1 (from ledger 3.12 clause 4):** the delayed-feed check is **not** a marker gate. It needs `timenow`, which exists only in realtime, so a gate on it would make live markers differ from historical ones (spec §26.1; atlas 18 R9-18 bars `timenow` from decision logic). It becomes a header warning and an alert-message suffix.

### 7.3 Marker rendering and record text

- **Object:** a label from the `sgMarkers` pool (cap 50, FIFO, deleted explicitly with `label.delete(shift())` below `max_labels_count`; E14 P5).
  - Labels, not `plotshape`: user decision 1 requires each marker to state its record, and only labels carry a per-marker tooltip.
  - An optional `plotshape` full-history layer (2 plot counts) is OFF by default, so the two layers never draw duplicate shapes.
- **Placement:** at the confirmation bar only, `bar_index` (no offset); `style_label_up` under the low for BUY, `style_label_down` above the high for SELL; size small.
- **Colours:** green #00C853 / red #FF1744 by default; `MarkCol.blueRed` → blue #2962FF / red (user decision 3). The marker and path colour come from the **state**. The target-zone colour comes from the **target side** (WI C6). The tooltip explains when they differ.
- **Tooltip** (built at creation from bar-t state, so it never changes later):
  > "Qualified draw state [K2·L4]: not a trade signal. ▲ toward PDH 21,450.25 (1.8 ATR, Draw #1 of 7). Invalidation 21,310.00 (structural, 2.1 ATR). CRR 0.03 OK (estimated costs). Tested record: rules of this kind showed no edge after costs (E2 C3 FAST −0.09 R/trade, n 9,932; E16 0 of 59 setups) [P-E2]. This chart, last 200 markers [R·L4]: n 37, target before stop 41% [28, 55], mean net −0.06 R [−0.31, +0.19]; mirror ledger 44%, −0.02 R."
- The chart record uses M21's bounded ring (last 200) with the overlap-aware interval (§8.3) and is labelled "last 200 markers". Below 20 resolved markers it reads "record: collecting (n = k)".

---

## 8. Calibration engine, typed numbers and the label gate (Module 21)

### 8.1 The K3 chain

1. **Prior (shipped const tables):**
   - E3 B.7 coefficients for H = 60 (1h-like and 5m-like groups, side e = 0; C-03);
   - per-H tables for the other options, exported in Phase 5 from E15/E17 code **[P-E17]**;
   - fallback p₀(d) = 2Φ(−d / (0.625·√H)) with d in ATR14 (E4 §6.3).

   The table is selected by (asset class from `syminfo.type`/root, TF group, H). All of these are simple at load time, so the selection costs nothing per bar.
2. **Level shift (OE50):** p = p_prior + (K_b − E_b)/(50 + n_b) over a **ring of the last 600 resolved outcomes per bucket** (seven buckets: 0.3 / 0.75 / 1.25 / 1.75 / 2.5 / 3.5 / 5 / 6 ATR).
   - Each outcome is applied only at t₀ + H (cohort-delayed).
   - The ring bounds memory (F19), which v2's cumulative learners do not (§4.4c).
   - Default ON only where no validated table exists, or after the drift audit fires (E4 §6.3). The "drift audit" has no operational definition in the evidence; §17 Q7 asks for one.
3. **Clock factor** (M12, level only, provisional C-02):
   - ON only on charts ≤ 1h with H × TF < 1 session and ≥ 20 sessions of slot history.
   - Future slots are mapped with `time + k·tfSec·1000`, because `time(tf, bars_back = -k)` is untestable offline (R-11). This ignores session gaps, which the H × TF < 1-session restriction limits **[P-E8]**.
4. **Random-level survival surface:**
   - Keeps v2's idea (L1655-1661, `f_bump`/`f_surv`, L1387-1404), re-keyed in the blended unit u (E4 §6.2) and made **bounded**: a ring of the last 5,000 H-bar excursions per side plus 61 survival bins, with increments on insert and decrements on eviction. This is deviation D-5.
   - Used as the zero-drift distance-matched baseline (placebo and "random level", ledger rows 170 and 172) and as the per-chart prior for asset classes without a shipped table.
   - v2's HTF-bias regime rows (L1658-1660) are dropped: they keyed the surface on a direction state with no skill.

### 8.2 Gate from K3 to K4 (C-04, compound)

`f_gate(outcome, H)` returns true only if every clause holds:
- n_eff counted in bars: at least 100 effective events and 100 effective non-events;
- the anytime-valid CITL interval lies inside ±5 pp;
- the calibration slope is in [0.8, 1.25];
- at least 20 closed blocks and 1,000 bars;
- at least 500 distinct issue bars, and n_b ≥ 150 effective outcomes in each displayed bucket;
- the ECE ≤ 6 pp veto over at least 1,000 resolved outcomes.

Only outcomes O-touch and O-first-passage are eligible (E17 D.2). Gate statistics live in the same bounded rings, so the gate converges across reloads. Where the window cannot hold enough data, the display says "history-dependent" (atlas 18 F19 R10).

### 8.3 Intervals

Every displayed rate R and every K4 carries ±1.96·√(deff·p(1−p)/n), floored at ±5 pp:
- deff = 2 for sparse probes;
- deff ≈ 8 (H = 20) or 12 (H = 60) for fixed-level ledgers.

This replaces `f_wilson` on raw counts (v2 L509-521; E14 P3: the naive gate opened on 73.8% of bars versus 2.1% with n_eff).

### 8.4 Typed-number enforcement

```pine
f_tag(int k, int lvl) => (k == NKR ? "R" : "K" + str.tostring(k)) + "·L" + str.tostring(lvl)
// The ONLY function that may print a percent sign. It returns "" for K1-K3, so a fabricated % cannot render.
f_fmtProb(float p, int k, float hw) => (k == NK4 or k == NKR) and not na(p) ? str.tostring(100 * p, "0") + "% ±" + str.tostring(100 * hw, "0") : ""
```

Phase 5 rule, enforced by a grep lint: the literal `"%"` appears in no other string builder. Every label, table cell, tooltip, alert message and data-window title carries `f_tag(...)`. Data-window plot titles are const strings that end in the tag, e.g. `"APEX draw rank [K2·L4]"`.

**Draw Score display (deviation D-10, open):** Clean and Classic show **"Draw #r of N"** (K2), not a 0-100 number, which would read as a percentage. After the gate opens, the Classic label's line 2 becomes "PoT(60): 71% ±6 · calibrated on this chart (n 1,240)" [K4·L4], and "Swept ✓" after a confirmed sweep (v2 L2449 state kept).

---

## 9. Loop and time budgets

### 9.1 Per confirmed bar (estimates from code counts, NOT measured)

| Work | Bound | Complexity | Est. primitive ops | Notes |
|---|---|---|---|---|
| Lifecycle (`lqPool` + `lqWatch`) | P ≤ 40, W ≤ 32 | O(P + W) | ≈ 900 | descending removal loops |
| Registry re-entry | 60 × 40 every 5th bar, or on a new entry | O(R·P)/5 | ≈ 500 avg | v2 L1986-2015 rule kept |
| Anchor scan on a new pivot | ≤ `anchorMax` 300, ≈ 1 in 5 bars | O(300)/5 | ≈ 60 avg | `high[i]` has a 10,000-bar buffer |
| FVG / iFVG / OB trackers | 60 / 10 / 30 | O(n) | ≈ 400 | OB detection loops (v2 L1834-1906) only when OB is ON |
| Clustering | 2 sides × ≤ 20 | sort + sweep, O(P log P) | ≈ 250 | `array.sort_indices` as in v2 L1340 |
| Ranking (K3 per candidate: logs, exp) | P ≤ 40 | O(P) | ≈ 1,200 | no anchor loops (v2's confluence loop L714-717 removed) |
| Cone ring inserts | 8 anchors | O(1) each (ring overwrite) | ≈ 100 | no sorted mirror outside the display window (§9.2) |
| Survival surface | 2 inserts + 2 evictions × ≤ 61 bins | O(bins) | ≈ 250 | — |
| Probes | ≈ 154 pending at H = 60 | O(pending) | ≈ 650 | stride s = round(H/10) |
| Trials | ≤ 64 open | O(T) | ≈ 1,300 | `f_step` kept |
| Percent ranks | `ta.percentrank(·, 500)` × 2 | builtin | ≈ 1,000 | global scope |
| Slot tables (≤ 1h) | 20-value medians for TR, volume, clock | O(20 log 20) | ≈ 300 | — |
| Risk + signal | structural-stop search O(P) | O(P) | ≈ 300 | — |
| **Total** | | | **≈ 5-7 k (≈ 9 k worst)** | v2 had no Profiler measurement either (atlas 18 F20) |

**The 500 ms loop limit** (`limitations.md` "Loop execution") is not at risk: the largest single loop is ≈ 2,400 element visits (registry re-entry).

**The total-time limit** is undocumented and plan-dependent. At 40k bars the estimate is 2-3 × 10⁸ primitive operations. That is the top engineering risk (§13 R-1). It is gated by EXP-P4 (Profiler, 3 runs, median ≤ 50% of the failure point).

**Mitigation ladder,** if the Profiler fails, applied in this order and never by reintroducing `last_bar_index` gating of state:
1. raise the probe stride;
2. registry re-entry every 10 bars;
3. narrow the TR/volume slot tables to 30-minute slots;
4. reduce cone anchors from 8 to 6;
5. a **fixed-date engine start** (`input.time`, default off). An absolute date is identical on every reload that covers it, unlike a `last_bar_index` window.

### 9.2 Last-bar and realtime work

- **Cone quantiles.** Sorted mirrors are built at bar `last_bar_index − (200 + H)`: copy the ring, sort once, O(W log W) per anchor. They are then maintained incrementally as in E14 P2, so the "last 200 cones" coverage self-check scores each realised z against the band that was in force at its origin.
  - This is **deviation D-4** from P2's every-bar mirror. It uses the same Hazen estimator and needs a parity re-test in Phase 5.
  - Using `last_bar_index` here is legitimate: the window scopes a *display statistic* labelled "last 200 cones" (atlas 18 F19 (b)).
- **Rendering** runs on every realtime tick:
  - setters on ≤ 15 persistent objects;
  - polyline delete and recreate only when the signature (anchor bar, state colour, H, invalidated flag, rounded q-values) changes (E14 P1);
  - table cells overwritten, not cleared (PENG-5).
- **Race readout** (`f_raceH`, up to 400 terms, v2 L483-499): computed only on `barstate.islast` and at marker creation, never per bar per candidate.

---

## 10. Inputs plan

### 10.1 Groups and defaults

Hygiene applies to every input:
- `display = display.none` on every non-bool, non-colour input;
- `minval`/`maxval` on every numeric input;
- an exact `active =` map;
- enums for dropdowns;
- CW10026-safe inline rows (atlas 18 F21).

v2 has 105 inputs. The target here is ≤ 90, of which the 10 in Quick setup suffice for first use.

| Group | Inputs (default) | Notes |
|---|---|---|
| ① Quick setup | Operating mode `Mode` (**BALANCED**); Trading style `Style` (**Day Trading**); Display `View` (**Clean**); Look `Look` (**APEX** / Classic DOL look); Marker colours `MarkCol` (**Green / Red** / Blue / Red); Forecast horizon (**60**; options 20, 30, 40, 60, 90, 120); Show markers (ON); Show forward path (ON); Show uncertainty cone (ON); Auto-fit timeframes (ON) | The horizon is a discrete list of the fitted H values (E17 D.1: each selectable H uses its own tables; a free integer would force untested interpolation) |
| ② Custom timeframes | HTF / STF / EXE (240 / 60 / 15), `active = style == Custom`; HTF pivot strength (3) | v2 L63-67 |
| ③ Liquidity sources | chart swings, HTF/STF swings, PDH/PDL, PWH/PWL, PMH/PML, sessions, equal-H/L clusters, range edges, chart FVG, HTF FVG (all ON); order blocks, breakers, OR15/30, opening gaps (OFF) | Every source has weight 0; these are availability switches |
| ④ Sessions (home zones) | Asia 0900-1300 `Asia/Tokyo`; London 0700-1000 `Europe/London`; NY AM 0930-1200 and NY PM 1330-1600 `America/New_York`; custom session + zone (OFF); crypto 24×7 template (Auto) | E8 D.2 templates **[P-E8]**; replace v2 L117-121, L234-241 |
| ⑤ Costs, sizing, events | Cost source (Auto preset by root, labelled ESTIMATED / Manual); spread RT ticks; slippage per side; fees per side (cash); crypto bp; Sizing (Risk-based / Fixed contracts → CRR vs CMR); event windows (`input.text_area`, **empty**); weekend/halt gap defaults | E12 C3-C5 and R10 qualifiers |
| ⑥ Optional layers | bias table; second-side target; invalidation line; session levels; HTF levels; FVG boxes; OB boxes; structure labels; iFVG zones (+ max active 3); ghost trail; regime label; volume context; auction context; reference symbol (`input.symbol`, OFF); right extension (20) | Default OFF in Clean; several are forced ON by the Classic preset |
| ⑦ Alerts (for "Any alert() function call") | one bool per alert class (§11) | Defaults: qualified BUY/SELL, NEUTRAL, new leading target, target reached ON; others OFF |
| ⑧ Advanced / research | provisional live sweep tag and alert (OFF); fresh HTF read (OFF); clock level term (Auto); level learner (Auto / On / Off); sister-swept shift (OFF); crypto opposing-FVG term (OFF); volatility hysteresis (Hys-B / Hys-A); lock target until hit (OFF); pool size 40; registry 60; anchor scan 300; marker cap 50; debug log trail (OFF); engine start date (none) | Everything here is OPTIONAL-OFF or a resource cap |
| ⑨ Theme | Classic / Custom; custom colours | v2's Neon, Matrix, Ice and Mono themes (L243-316) are dropped (WI R34); the light-background ink (v2 L316, L2436-2437) is kept |

### 10.2 Preset mechanics (user decision 2)

Inputs cannot set other inputs, so the preset is a **dominant switch** resolved in §02:

```pine
bool classicLook = lookIn == Look.classic
bool effTable    = classicLook or (viewIn != View.clean and showTableIn)
bool effIfvg     = classicLook or showIfvgIn
bool effNeonZone = classicLook                                  // dashed zone + 5-line glow + dashed tether + "Target:" label
color ifvgCol    = classicLook ? #00B478 : cIBull               // the v2 Classic dark-green iFVG (L1738-1739)
```

- The individual toggles stay visible and are greyed with `active = lookIn != Look.classic`.
- **What the Classic preset restores:** the "Timeframe | Bias" table (rows follow the style: D/4H/1H in Day mode; v2 L2519-2540); ONE dashed neon zone with a glow core (v2 L2433-2446, core transparency 10 instead of 15, WI P24 ΔE 6.7 → 0.9); the dashed tether to the label "Target: <type> / Draw #r of N | calibrated PoT | Swept ✓"; dark-green iFVG boxes.
- **What it does not change:** markers, path and cone keep their own toggles (default ON). Whether "restore the old look" should also hide them is open question Q2.
- **Bias table semantics:** confirmed `[1]` structure state; tooltip "structure state, not a forecast [K2·L4]"; it may read NEUTRAL (WI C14).

### 10.3 Style is not cosmetic (spec §33)

| Style | Context TFs (v2 ladder) | Sessions | Calendar levels | Horizon note (E17 D.8) | Pivots |
|---|---|---|---|---|---|
| Scalping | 1H / 15m / 5m | ON | PD | 1m: 60-120 | p = 3 / 5 (universal, E7) |
| Day Trading | D / 4H / 1H | ON | PD, PW | 5m: 10-120; 15m: 5-20 (cone "provisional" beyond 20) | p = 3 / 5 |
| Swing | W / D / 4H | OFF (above 1H the levels are hidden or computed from intrabars) | PW, PM | 1h: 10-120 | p = 3 / 5 |
| Custom | user | user | user | warn outside the E17 ranges | p = 3 / 5 |

Spec §24.3 asks for the timeframe roles to be separated:
- **feature-calculation TF** = the chart;
- **context TFs** = HTF and STF;
- **execution TF** = EXE (≥ chart);
- **confirmation** = the chart-bar close (+1 bar in BALANCED);
- **forecast horizon** = H chart bars.

---

## 11. Alert plan (Module 24)

- **Event model** (atlas 18 F17): event = (class, entity key triple, bar time). It fires only from flags set in the confirmed block, and only if `lastKey[class] != key` or the state changed.
- **Frequency:** `alert.freq_once_per_bar_close` for every confirmed class. `alert.freq_all` is never used.
- **One live class only:** "provisional sweep", opt-in, intrabar-monotone (`high > P` against a level committed on an earlier bar), and only for an **announced** target (v2 L1636 gate kept). It uses `alert.freq_once_per_bar` and its message says "provisional".
- **Messages** include:
  - `syminfo.tickerid` and `timeframe.period`;
  - the class and side;
  - prices via `str.tostring(x, format.mintick)`;
  - the typed number with its `f_tag`;
  - the data-quality suffix (delayed feed, INCOMPLETE costs);
  - for markers, the record text of §7.3.

| # | `alertcondition` title (const message with `{{plot("…")}}`) | Class trigger | Default in `alert()` |
|---|---|---|---|
| 1 | APEX qualified BUY state | NEUTRAL → QUAL_BUY | ON |
| 2 | APEX qualified SELL state | NEUTRAL → QUAL_SELL | ON |
| 3 | APEX back to NEUTRAL | QUAL_* → NEUTRAL (with the reason: invalidated / reached / expired / side switch) | ON |
| 4 | APEX new leading target | key of the leading destination changes (2-bar challenger passed) | ON |
| 5 | APEX target reached | confirmed trade-through of the leading target | ON |
| 6 | APEX sweep confirmed | lifecycle → 7b or 8 on a ranked candidate (one per side per bar) | OFF |
| 7 | APEX reclaim | → 9 | OFF |
| 8 | APEX accepted beyond | → 10 | OFF |
| 9 | APEX scenario invalidated | boundary traded through | ON |
| 10 | APEX new iFVG | v2 L2296, L2305 kept | OFF (ON in Classic) |
| 11 | APEX provisional sweep (intrabar) | opt-in live class | OFF |

- **Removed:** "Draw Direction Flip" (v2 L2300-2302, L2307; ledger row 152) and STRONG tiers (row 181).
- **The user guide must say:** create either one "Any alert() function call" alert *or* individual alertconditions, never both, because both would fire on the same bar (atlas 18 F17). An alert keeps the inputs it was created with (server mirror), so it must be recreated after any settings change.
- **Plot budget:** 11 alertconditions + ≤ 20 data-window plots + 2 optional `plotshape` = ≤ 33 of 64 plot counts.

---

## 12. Drawing-object budget and object pools (Module 25)

### 12.1 Declared vs script caps

`max_lines_count = 500`, `max_boxes_count = 500`, `max_labels_count = 500`, `max_polylines_count = 10`. Script caps keep each type ≤ 80% of its declaration, so garbage collection never runs and never deletes the active target's objects (atlas 18 F15).

| Layer | Kind of object | Lines | Boxes | Labels | Polylines | View |
|---|---|---|---|---|---|---|
| Markers | pool, FIFO 50 | — | — | 50 | — | all (toggle) |
| Forward path (zero-drift q50 curve) + label | polyline, rebuilt on signature change | — | — | 1 | 1 | all (toggle) |
| Uncertainty cone (closed, filled, 2(H+1) ≤ 242 points) | polyline | — | — | — | 1 | all (toggle) |
| Leading target, APEX look: thin dashed line + compact label | persistent (setters) | 1 | — | 1 | — | Clean |
| Leading target, Classic look: dashed zone + 5 glow + tether + label | persistent (setters) | 6 | 1 | 1 | — | Classic |
| Second-side target | persistent | 1 (6 Classic) | 0 (1) | 1 | — | Detailed |
| Invalidation line + label | persistent | 1 | — | 1 | — | Detailed, or while a marker is live |
| Status label ("NEUTRAL · no qualified draw" / warnings) | persistent | — | — | 1 | — | all |
| iFVG zones | pool owned by `Zone.bx` | 0-10 (CE lines in Detailed) | ≤ 10 | — | — | Classic / toggle |
| Ghost trail (every outcome, including replaced targets) | pool 12 | — | 12 | 12 | — | toggle |
| Session / HTF levels | pool, last N per side | ≤ 14 | — | ≤ 14 | — | Detailed |
| FVG / OB boxes | pools | — | ≤ 10 / ≤ 6 | — | — | Detailed toggles |
| Structure labels (BOS/CHoCH, EQ, provisional pivots) | pool 20 | — | — | 20 | — | Detailed toggle |
| Candidate pool lines | rebuilt on islast | ≤ 40 | — | — | — | Debug |
| **Worst case** | | **≈ 80** | **≈ 45** | **≈ 110** | **2-3** | |

### 12.2 Lifecycle rules

- **Fixed-count visuals** are `var` objects created once with transparent colours. On `barstate.islast` they are moved and restyled with setters, and hidden with transparent colours or empty text, never deleted.
  - This replaces v2's delete-and-recreate of all Clean objects on every tick (v2 L2351-2363 deletes, L2433-2454 recreates; atlas 18 F16: setters cost about half of `*.new`).
- **Variable-count visuals:** the domain object owns its handle (v2 `Zone.bx`/`Zone.ce`, L377-378). The object is deleted exactly when the domain object dies.
- **Polylines** have no setters, so they are rebuilt only when the signature changes, on `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` (E14 P1). They are therefore anchored at the last **confirmed** bar and stay unchanged on unconfirmed ticks.
- **Coordinates:**
  - past x is clamped by `f_x` (v2 L421-422) inside the 5,000-bar `time` buffer (v2 L39);
  - future x = `bar_index + k` with k ≤ H + `extBars` ≤ 140 < 500 (the forward limit);
  - x is always `xloc.bar_index`, because PineTS cannot test `bar_time` futures (R-11).
- **Anchoring vs confirmation:** zones are drawn from their printing candle (the user's reference look: "anchored left"). Each object is created only once its event is confirmed, and its tooltip states `confT`. Markers are placed at the confirmation bar. APX6 (no negative plot offsets) keeps plots honest (spec §26: no backdated signals).

### 12.3 Views

- **Clean** (default, user decision 2): markers; one path; the cone; one leading-target line with the compact label "PDH ▲ · Draw #1 of 7"; the status label. No table and no iFVG.
- **Detailed:** adds both best targets, the invalidation line, sessions, HTF levels, FVG/OB/structure layers (each a toggle), the regime label and reason-code tooltips.
- **Debug:** adds the dashboard table, candidate-pool lines, the scorecard panel and the log trail. The dashboard shows no EV, no "✓ EDGE" verdict, no ETA|hit and no heat (ledger rows 157, 171, 210).

### 12.4 The forward path (ledger C-08, architect decision; deviation D-6)

- **Recommendation: draw the zero-drift q50 curve** through the cone anchors as the one path. It is the scored Expected Path; empirically it sits almost exactly at the last close (E1 §11.1). It is colour-coded by the **marker state**: green or blue for QUAL_BUY, red for QUAL_SELL, grey for NEUTRAL.
- **Label:** "Scenario path (zero-drift median): not a forecast · drift: none detected (E1, 0/99) [K3·L4] · 80% of closes at H inside the band; last 200 cones: 77% [R·L2]".
- **Why not the sloped atlas-12 scenario line:**
  - its slope encodes no measured information;
  - spec §23.1 forbids a "fake target-perfect straight line";
  - E1 R10 found that on CME 1h the structure-bias colour pointed the wrong way more often than not (MZ slope −0.90 [−1.48, −0.31]), so a bias-sloped line would be actively misleading.
- **Within spec:** the q50 curve is a "controlled and documented method" for a non-linear most-likely path (spec §23.1). The Pine cost is the same: one polyline.
- **Gates:**
  - when the cone gate is 0 (n_eff < 10), the path is drawn flat at the close and the cone is hidden, with "not enough history for a range" shown;
  - at gate 1 the cone is dashed and labelled "provisional".
- **Invalidation:** when the defining boundary is traded through, the path turns grey and dashed, labelled "invalidated", until the next state. The cone is re-anchored every bar (E17 D.7) **[P-E17]**.

---

## 13. Repaint plan (spec Part XVIII)

| # | Rule | Implementation | Evidence / test |
|---|---|---|---|
| 1 | Confirmed engine | every transition inside `if barstate.isconfirmed and dataOK` | v2 L1646; atlas 18 §7.2 Q1; EXP-P1 |
| 2 | HTF without leakage | `f_ctx` `[1]`-shifted + `lookahead_on`; `f_tfSafe`; discard when HTF ≤ chart | E14 P6 (275 checks, 0 mismatches); APX3/APX7 lints |
| 3 | HTF period boundaries | `time[1]` change from the tuple | E14 R-13 |
| 4 | No `last_bar_index` in state | `inCalc` removed (v2 L1647, 2091, 2095, 2105, 2251); `last_bar_index` only in rendering and "last N" displays | OFFLINE_TOOLCHAIN §4.4b (186-779 changed bars on v2) |
| 5 | Pivots at confirmation | events at bar = pivot + p; anchor shown, `confT` in the tooltip; no negative offsets | E7 §E; APX6 |
| 6 | Sessions | final at the close of the chart bar containing the session end (fixes v2's one-bar lag: v2 emits on the first bar after the session, L898-902) | E8 D.2.3 **[P-E8]** |
| 7 | LTF arrays | read only inside the confirmed block | atlas 18 §7.2 Q3 |
| 8 | Live values | `…Live` suffix; never written to `var`; never in confirmed alerts; no live metric decides visibility (v2 `dolShown` from the live PoT, L2276-2281, removed) | atlas 18 F18; PENG-4 |
| 9 | Forbidden constructs in logic | no `varip`, `barstate.isnew`, `barstate.isrealtime` or `timenow` in decision logic; `timenow` only for the delayed-feed display warning (D-1) | APX4 info list; atlas 18 R9-18 |
| 10 | Alerts | `freq_once_per_bar_close`; `alertcondition` flags only from the confirmed block; the one live class is monotone and announced | E14 P5 (gated: 0 intrabar alerts; ungated control: 10) |
| 11 | Forecast | rebuilt from confirmed state at the last confirmed bar; signature-gated; re-anchored each bar | E14 P1 live test; E17 D.5 |
| 12 | Learned state | bounded rings (cone, surface, OE50, ledgers, gate statistics); converges across start points; non-converged displays say "history-dependent" | atlas 18 F19; EXP-P2 |
| 13 | Non-standard charts | `chart.is_standard` false → warning, no markers, no ledger | ledger row 16 |
| 14 | Reload identity | keys are (kind, price ticks, `formT`), never run-local ids | atlas 18 F19 (c) |

**Tests:**
- **Phase 5 (every module integration):** EXP-P1 prefix with ≥ 6 cuts; EXP-P2 start-point (+250 / +1,000); the live tick-replay approximation with carry/stable/provisional classes.
- **Phase 6:** E13's 60 tests **[NR-E13]**.
- **User steps (NOT RUN by us):** EXP-P3 Bar Replay, EXP-P4 Profiler, EXP-P10 compile.
- **"No repaint"** may be claimed only with the test method stated (ledger §4.1 #13).

---

## 14. DOL v2 → APEX map (KEEP / IMPROVE / REPLACE / REMOVE / RESEARCH)

Lines refer to the post-overhaul `indicators/dol_engine.pine`. The module is the APEX module that receives the item.

### 14.1 Platform, inputs and types

| v2 component | Lines | Decision | Module | Reason (ledger row / evidence) |
|---|---|---|---|---|
| Header and non-repaint statement | 1-31 | IMPROVE | 00 | rewrite with typed numbers, evidence levels and the NOT RUN list |
| `indicator()` 500/500/500, `max_bars_back = 500` | 33-34 | IMPROVE | 00 | add `max_polylines_count`; keep the rest |
| `max_bars_back(time, 5000)`; `f_x` clamp | 39; 421-422 | KEEP | 25 | WI P10; atlas 18 F7 |
| Trading mode + auto-fit ladder | 61-96 | KEEP / IMPROVE | 13 | WI P23; becomes the `Style` enum; the style also sets sessions, levels and horizon notes (§10.3) |
| `biasLen` 3 | 67 | KEEP | 13 | C-16 |
| `calcBars` window | 99 (used 1647, 2091, 2095, 2105, 2251) | REPLACE | 01 | reload dependence (§4.4b); optional fixed-date start only |
| `atrLen` input | 101 | REPLACE (fixed 14) | 02 | the coefficients are valid only in ATR14 units (row 7) |
| `pivLen` 5 | 104 | KEEP + add p = 3 internal | 03 | E7 §E |
| `useLiq`, `useMTFLiq` | 105-106 | KEEP | 04 | rows 42-43 |
| `zoneATR` 0.20 | 107 | KEEP (display depth only) | 25 | no weight |
| `eqTol` 0.10 | 108 | KEEP | 04 | E6 D.1 merge tolerance |
| `clusATR` 0.75 | 110 | IMPROVE | 05 | bounded-span cluster width; attribute only |
| `testATR` 0.30 | 111 | REPLACE | 06, 17 | touches are an attribute; Approaching via P_reach ≥ 0.5 |
| `anchorMax` 300 | 113 | KEEP | 04 | — |
| Key-level toggles | 117-119 | KEEP + add PM | 04, 12 | rows 36-38 |
| Session inputs (NY-time Asia/London/NY AM) | 120-122; 234-241 | REPLACE | 12 | E8 home-zone templates **[P-E8]**; killzones and session opens become OPTIONAL-OFF labels (rows 51, 124) |
| `useFVG`, `useHTFFVG`, `fvgMin` | 125-127 | KEEP | 07 | rows 45-46, 77 (weight 0) |
| `fvgQMin`, `obQMin` | 128, 132 | IMPROVE | 07 | clutter filters only (row 78) |
| `useOB` (ON), `obLook` | 130-131 | REPLACE default → OFF | 07 | row 82 |
| `useBRK` (ON) | 134 | REPLACE → OFF + RESEARCH | 07 | row 83 (the v2 rule reproduces 11-24% of template breakers) |
| `delivIn`, `dispMult` | 136, 138 | KEEP | 07 | row 80; displacement is an attribute (row 28) |
| `poolMax` 40, `ejectMult` 1.5 | 141, 145 | KEEP | 04 | resource rules (row 56) |
| `maxATR` 10 | 143 | REPLACE | 17 | ranking band 0.25-6 ATR (E3); eject at 15 ATR kept |
| `minDistATR` taper | 147 | REMOVE | 17 | replaced by the 0.25 ATR floor of the band |
| `originBars`, `awayATR` | 148-149 | KEEP | 04 | row 55 |
| `halfLife`, `confATR`, `densLen`, weights, `minScore` | 151-159 | REMOVE | — | rows 60, 72, 87, 151 |
| `hyst` 4 pts | 160 | IMPROVE | 17 | re-expressed in reach units; no killzone multiplier (row 154) |
| `useCal`, `usePathVP` | 162, 164 | REMOVE | — | rows 115, 167 |
| Order-flow D inputs (`wS`, `wM`, `wL`, half-lives, `dGate`, `ctrMult`, `kzHx`) | 168-176 | REMOVE | — | rows 34, 68, 124, 152 |
| `uiStyle` Clean/Terminal | 179 | REPLACE | 25 | View Clean/Detailed/Debug + Look preset |
| `showDOL`, `showPool`, `extBars` | 181, 187, 189 | KEEP | 25 | — |
| `secN` | 182 | REPLACE | 17, 25 | second-side best target (row 153) |
| `showObj` (HTF objective) | 183 | REMOVE | — | row 222 |
| `showInv` | 185 | KEEP | 22, 25 | row 208 |
| `showReach` | 186 | REPLACE | 20 | U3 cone (row 192) |
| `hudSize` | 190 | REMOVE | — | Terminal HUD removed |
| PoT inputs (`minPoT`, `potModel`, `potLen`, `driftW`) | 194-200 | REMOVE | — | rows 96, 161, 224 |
| `potH` 30 | 198 | REPLACE | 20 | horizon options 20-120, default 60 |
| `priorM` 30 | 201 | REPLACE | 21 | OE50, m = 50 |
| `accView`, `warmup` | 204-206 | REPLACE | 26 | Debug scorecards; warm-up counted from bar 0 |
| iFVG inputs | 209-214 | KEEP | 07, 25 | OPTIONAL-OFF; ON in Classic (row 81) |
| Volume-profile inputs | 217-221 | REMOVE from default | 11 | profile and LVN are OPTIONAL-OFF research (rows 114-115) |
| Ghost inputs | 224-226 | IMPROVE | 25 | ghost every outcome (row 221) |
| Table inputs | 229-231 | IMPROVE | 25 | Classic / Detailed |
| `tz` single zone | 234 | REPLACE | 12 | per-session IANA zones |
| Themes (6) | 243-316 | IMPROVE | 25 | Classic + Custom + light ink (WI R34) |
| Derived constants | 319-326 | IMPROVE | 02 | `NB` kept for the bounded survival bins |
| `Level` type | 334-365 | REPLACE | 04 | `Liq` (§4.1) |
| `Zone` type | 368-379 | KEEP / IMPROVE | 07 | plus CE, mitigation state, void merge |
| `Ext` type | 382-389 | KEEP | 04 | plus `formT` |
| `Trial` type | 392-412 | IMPROVE | 21 | roles; next-open entry; cost; net R |

### 14.2 Helpers, methods and series functions

| v2 component | Lines | Decision | Module | Reason |
|---|---|---|---|---|
| `f_erfcLog`, `f_erfc`, `f_phi`, `f_expPhi` | 425-446 | KEEP | 21 | WI P04 |
| `f_pot` | 451-462 | KEEP (zero drift, uncapped; fallback prior and baseline only) | 21 | rows 161, 164 |
| `f_race`, `f_raceH` | 464-499 | KEEP (zero drift) | 17 | row 155 |
| `f_logit`, `f_sigm` | 501-506 | KEEP | 21 | — |
| `f_wilson` | 509-521 | IMPROVE | 21 | overlap-aware deff interval, ±5 pp floor (row 174) |
| `f_tierW` | 523-533 | REMOVE (as a weight and an eviction key) | — | row 128 |
| `f_levelName`, `f_shortName`, `f_tgtName`, `f_tfLabel`, `f_tfSafe`, `f_tfRatio`, `f_row`, `f_pos`, `f_cell*` | 535-639 | KEEP | 25, 13 | — |
| `f_grpName`, `f_meter`, `f_signed`, `f_biasTxt`, `f_kzName` | 560-625 | REMOVE / IMPROVE | 26 | Terminal-only helpers |
| `f_tfClosed` | 592-595 | RESEARCH | 13 | fresh read OPTIONAL-OFF; untestable offline (R-11, R-12) |
| `f_kzAff` | 627-632 | REMOVE | — | row 124 |
| `nearEdge`, `distance`, `touched` | 645-654 | KEEP | 06 | strict trade-through for pools, touch for arrays (row 62) |
| `isLiquidity` … `tag` | 656-675 | KEEP | 04, 25 | the tag shows attributes |
| `track` | 680-690 | IMPROVE | 06 | `maxAway` and touches kept; `mult` reset removed |
| `evaluate` (five pillars) | 696-738 | REPLACE | 17 | K3 reach + K2 rank; raw pillar inputs survive as reason codes (rows 150-151) |
| `f_structure` | 750-835 | KEEP core / IMPROVE | 03, 13 | fixes: CHoCH lag, `hValid` on equal pivots (L830-831), leftmost-wins ties, `protH/L` used, events stamped (WI R01, C-16, C-23) |
| `f_htfFvg` | 837-848 | KEEP | 07, 13 | folded into `f_ctx` |
| `f_sessOpen` | 850-856 | IMPROVE | 12 | display anchors only (row 51) |
| `f_rangeTrack` | 859-885 | KEEP + first-partial discard + PM | 12 | WI P15 |
| `f_sessTrack` | 887-915 | IMPROVE | 12 | exactness test, LTF fallback, emit at the containing bar's close, home zones (rows 122-123, 129) |
| `f_changed` | 917-918 | REMOVE (dead) | — | WI X01 |
| `f_changedT` | 920-921 | KEEP | 13 | new-pivot detection |

### 14.3 Global series and requests

| v2 component | Lines | Decision | Module | Reason |
|---|---|---|---|---|
| `atr`, `atrSlow` (200), `atrE` | 926-930 | KEEP; add ATR100, `lvr`, `uBl` | 02 | rows 7-9 (`atrE` for geometry only) |
| `ph`/`pl`, `hhR`/`llR`, `ll20`/`hh20` | 931-936 | KEEP | 03 | — |
| Coiling and inducement (`coilScore`, `indScore`) | 938-946 | REMOVE | — | rows 86-87 |
| Displacement | 949-957 | KEEP (attribute) | 03 | row 28 |
| Chart FVG + `fvgQBase` | 960-965 | KEEP | 07 | — |
| `potSig`, `potMu` | 968-969 | REMOVE | — | rows 96, 104 |
| `fwdHi`, `fwdLo` | 971-972 | KEEP | 21 | random-level surface |
| MTF requests ×3 | 975-977 | KEEP pattern / IMPROVE | 13 | merged into `f_ctx` tuples; EXE skipped when it equals the chart TF |
| Bias-table fresh copies | 984-996 | REPLACE default (`[1]`) | 13 | row 5 |
| New-pivot detection by time | 998-1001 | KEEP | 13 | — |
| HTF FVG request | 1004-1007 | REPLACE (merged into R1) | 13 | budget (C-27) |
| Calendar trackers | 1013-1014 | KEEP | 12 | — |
| D/W partial-period requests + fold | 1019-1028 | REPLACE | 12, 13 | first-partial discard + R1 prior period (saves 2 calls) |
| Session trackers | 1029-1032 | IMPROVE | 12 | E8 |
| `aPDH`/`aPDL`/`aPWH`/`aPWL` | 1034-1044 | KEEP | 12 | — |
| Confluence anchors | 1046-1050 | REMOVE as a score input | — | row 60 (anchors OPTIONAL-OFF display) |
| Killzones | 1053-1062 | REMOVE (logic) | — | row 124 (optional label ≤ 1H) |
| 1H OHLCV feed + LTF + arrays | 1064-1098 | REPLACE | 11, 13 | one R4 tuple shared with sessions; the profile is computed from chart bars ≤ 1H |
| `tfWarn`, `tfNaH`, `tfNaS` | 1100-1105 | KEEP | 13 | — |

### 14.4 State, helpers, engine steps

| v2 component | Lines | Decision | Module | Reason |
|---|---|---|---|---|
| `pool`, `extReg`, `fvgTrk`, `obTrk`, `ifvgs`, `hfReg`, ghost arrays | 1110-1119 | KEEP (retyped) | 04, 07, 25 | — |
| `nextId`, `activeId`, `challId`/`challN`, `activeSince`, `activeLv` | 1121-1127, 1129 | KEEP | 17 | — |
| `lastAnnId`, `annPend` | 1122-1123 | IMPROVE | 24 | confirmed announcement; no PoT filter |
| `objId`, `activeCtr` | 1127-1128 | REMOVE | — | rows 152, 222 |
| OB swing state, BOS bars, displacement | 1130-1138 | KEEP | 03, 07 | attributes, OB optional |
| `liqEvt`, `drawD`, `lastDirSide` | 1139-1141 | REMOVE | — | rows 68, 152 |
| VP cache | 1145-1149 | REMOVE | — | row 115 |
| `sUp`/`sDn` surface | 1152-1154 | IMPROVE (bounded, in u units, no bias rows) | 21 | row 162; D-5 |
| Ledger arrays (`stN`, `stK`, …, `cluSt`, `raceSt`) | 1157-1172 | REPLACE | 21 | bounded rings by role; cluster-robust block variance kept; EV/PF removed (rows 170-172, 210) |
| `f_newLevel` | 1177-1180 | IMPROVE | 04 | `f_newLiq` with the §7.2 fields |
| `f_findLiq`, `f_mergeAt`, `f_mergeLiq` | 1183-1230 | KEEP / IMPROVE | 04 | merge at creation; two-sided EQ (WI R06); the tier upgrade becomes an attribute |
| `f_anchorScan` | 1234-1254 | KEEP | 04 | WI P10 |
| `tfOpenBar`, `f_recOpen`, `hOpenB/sOpenB`, `f_barAtTime` | 1258-1302 | KEEP | 04, 13 | WI P10 |
| `f_pushExt` | 1304-1335 | KEEP (+ `formT`) | 04 | WI P11 |
| `f_stackSide` | 1337-1371 | REPLACE | 05 | bounded-span clustering; inner ×0.70 removed (row 58) |
| `f_ghost` | 1373-1385 | IMPROVE | 25 | every outcome |
| `f_bump`, `f_surv`, `f_empPoT` | 1387-1423 | REPLACE | 21 | bounded survival bins |
| `f_potModel` | 1425-1434 | REMOVE | — | rows 96, 161 |
| `f_potBase` | 1436-1445 | IMPROVE | 21 | zero-drift baseline from the bounded surface |
| `f_reachD`, `f_reachClass` | 1447-1462 | REPLACE | 20 | U3 cone |
| `f_invalidation` | 1465-1487 | IMPROVE | 22 | structural stop; **no 1.5 ATR fallback** (→ INCOMPLETE, D-8); zero-drift race |
| `f_raceAdj` | 1489-1496 | REMOVE | — | row 168 |
| `f_calMult` | 1498-1504 | REMOVE | — | row 167 |
| `f_profile`, `f_pathVol` | 1506-1546 | REMOVE path cost; profile RESEARCH | 11 | rows 114-115 |
| `f_openTrial` | 1548-1553 | IMPROVE | 21 | roles, next-open entry, cost |
| `f_step` (candle-colour order) | 1556-1581 | KEEP | 21 | WI P08: 88.1% vs 80.6% |
| `f_book` | 1583-1622 | IMPROVE | 21 | bounded memory; verdict and EV removed |
| Live sweep, `sweepAlert` | 1626-1639 | KEEP (display UNC tag; opt-in provisional alert) | 06, 24 | rows 69, 76 |
| Engine gate | 1646 | KEEP | 01 | row 2 |
| `tailBar` | 1653 | KEEP (drawing updates only) | 25 | — |
| Step 0 surface | 1655-1661 | IMPROVE | 21 | E1 in §3.1 |
| Step 1 order-flow events | 1662-1676 | REMOVE `liqEvt`; KEEP BOS bars | 03 | row 68 |
| Step 2 grade ledger first | 1677-1685 | KEEP (ordering) | 21 | — |
| Step 3 track/sweep/partial/eject | 1686-1721 | IMPROVE | 06 | 14 states; crop kept; ghost every outcome |
| Step 4 registry drop raided | 1722-1728 | KEEP | 04 | — |
| Steps 5-6 iFVG | 1729-1807 | KEEP | 07 | Classic |
| Steps 7-8 OB / breaker | 1808-1913 | OPTIONAL-OFF; breaker RESEARCH | 07 | rows 82-83 |
| Step 9 chart swings | 1914-1939 | KEEP + internal p = 3 | 03, 04 | — |
| Step 10 registry push + eviction | 1940-1985 | KEEP push; REPLACE eviction key | 04 | tier decay was an evidence-free key |
| Step 11 re-entry | 1986-2015 | KEEP | 04 | — |
| Step 12 HTF FVG parking | 2016-2060 | KEEP | 04, 07 | — |
| Step 13 chart FVG | 2061-2084 | KEEP + void merge | 07 | row 79 |
| Step 14 D vector | 2085-2093 | REMOVE | — | row 152 |
| Step 15 VP cache | 2094-2104 | REMOVE | — | row 115 |
| Step 16 stacks | 2106-2122 | REPLACE | 05 | row 58 |
| Step 17 score + out-of-range zero | 2123-2151 | REPLACE | 17 | rows 150-151 |
| Step 18 trim | 2152-2169 | IMPROVE | 04 | geometry key; protect the counter side (WI R31) |
| Step 19 selection | 2170-2249 | REPLACE (both sides; leading destination); KEEP the 2-bar challenger | 17 | rows 153-154 |
| Step 20 ledger open | 2250-2258 | IMPROVE | 21 | no `last_bar_index` |
| Pre-calc trim branch | 2259-2268 | REMOVE | — | no pre-calc phase |
| Live PoT, `dolShown` | 2276-2281 | REMOVE | — | rows 161, 224 |
| `annNow` | 2284-2288 | IMPROVE | 24 | — |
| Alerts | 2290-2307 | IMPROVE / REPLACE | 24 | §11 |
| Rendering: delete/recreate per tick | 2351-2363 | REPLACE | 25 | persistent setters |
| Reach / ETA / invalidation readouts | 2316-2349 | REMOVE ETA\|hit; REPLACE reach | 20, 22 | row 157 |
| Candidate pool lines | 2370-2376 | KEEP | 26 | Debug |
| HTF objective | 2378-2388 | REMOVE | — | row 222 |
| Secondary targets | 2389-2410 | REPLACE | 25 | second side only |
| Reach bands | 2411-2419 | REPLACE | 20 | cone |
| Clean neon zone + label | 2433-2454 | KEEP look (Classic preset) / IMPROVE | 25 | setters; core transparency 10; line 2 typed (C-26) |
| Terminal HUD | 2455-2474 | REMOVE | — | biased readouts (rows 157, 171, 210) |
| LVN zones | 2475-2512 | OPTIONAL-OFF / RESEARCH | 11 | row 115 |
| Clean bias table | 2519-2540 | KEEP (Classic preset) | 25 | row 132 |
| Terminal panel | 2541-2668 | REPLACE | 26 | Debug dashboard without verdict, EV or heat |
| Data window plots | 2669-2682 | IMPROVE | 26 | typed titles; stable contract |

**RESEARCH queue,** each tied to its pre-registered experiment:
- breaker definition (ICT-E9-type);
- EQ strength (LIQ-E3, C-19);
- opposing FVG beyond crypto (LIQ-E12, C-17);
- γ expected-reach objective (LIQ-E13, C-07);
- VOL-X11 (C-01);
- gated Platt challenger (P3/P4, C-06);
- fresh HTF read (V-F11b);
- profile/LVN (E10 R10);
- sister-swept shift (E11 R10, C-13);
- clock factor (E15 D3.3, C-02);
- √k cone interpolation (F1).

---

## 15. Deviations from the evidence ledger (each justified)

| ID | Ledger position | This draft | Evidence |
|---|---|---|---|
| D-1 | 3.12 clause 4: the delayed-feed guard gates markers | display warning and alert suffix only | `timenow` is realtime-only; a gate on it breaks historical/live equivalence (spec §26.1); atlas 18 R9-18 |
| D-2 | C-11: default H 60, range ≈ 20-120 | same default; the input is a **discrete list** of fitted H values | E17 D.1 forbids reusing a table at another H; a free integer forces untested interpolation |
| D-3 | row 123 (E8 membership) | follows E8; **rejects** atlas 18 F22's arithmetic-overlap membership | E8 B.2: A2 overlap makes OR15 wrong on 91.9% and 4h NY PM on 97.3%; "never use overlap rules" **[P-E8]** |
| D-4 | row 192: P2 every-bar sorted mirror | O(1) ring per bar; mirrors only in the "last 200 cones" display window | per-bar cost (§9.1); same Hazen estimator; parity re-test required |
| D-5 | row 162: cumulative per-chart surface | bounded ring plus survival bins | start-point parity (atlas 18 F19; §4.4c) |
| D-6 | C-08 (architect decision) | zero-drift q50 path coloured by marker state, grey in NEUTRAL | E1 §11.1-11.2 and R10 (bias colour wrong-way on CME 1h); spec §23.1 |
| D-7 | row 165: OE50 counts | bounded ring of the last 600 per bucket | atlas 18 F19 R10 |
| D-8 | row 208: structural stop | v2's 1.5 ATR fallback stop removed → INCOMPLETE | E12 C1 state order; spec §35.17 (no arbitrary values) |
| D-9 | C-27: request merge | v2's D/W partial-fix requests replaced by first-partial discard + R1 prior period | budget; WI P15 |
| D-10 | C-26: "Draw Score: n" | "Draw #r of N" (K2) | a 0-100 number reads as a % (honesty rules); open to the user (Q1) |

---

## 16. Risks

| # | Risk | Likelihood | Impact | Mitigation | Detector |
|---|---|---|---|---|---|
| R-1 | Total execution time exceeds the plan limit on 20-40k-bar 1m charts, because the engine now runs on every bar (v2 scored only the last 5,000) | medium | the script does not load | mitigation ladder in §9.1; never reintroduce `last_bar_index` state gating | EXP-P4 Profiler (user) |
| R-2 | Compiled size (100,256 IL tokens) or 1,000 variables per scope exceeded at ≈ 3,700 lines | medium | compile failure | keep engine locals inside the confirmed block's scope; drop optional research layers first (profile, OB/breaker, sister shift, ZigZag, divergence) | user compile (EXP-P10) |
| R-3 | TradingView behaviour differs from PineTS on `time_close(htf)`, `time(…, bars_back < 0)`, the 4h anchor, `alertcondition` gating or rollback (R-6, R-11-R-13) | medium | wrong boundaries, repaint, a stale table | no logic depends on R-11/R-12 constructs; period starts from `time[1]` | Bar Replay (EXP-P3), user |
| R-4 | Markers almost never appear on 1m-5m charts: CRR is POOR at the stop on 51-80% of 1m bars, cone n_eff ≥ 25 needs ≈ 4,500 bars at H = 60, and Basic plans hold 5,000 bars | high | the user reads "it doesn't work" | the status label says *why* it is NEUTRAL (cost / history / regime); the user guide; the Debug gate panel | user feedback |
| R-5 | Per-H tables cannot be exported in Phase 5 (E15/E17 code paths) **[P-E17]** | low-medium | only H = 60 has a shipped prior | the p₀ fallback + OE50 ON + label gate stay honest | Phase 5 task |
| R-6 | Start-point parity still fails: levels formed before the first loaded bar are unknown; the challenger hysteresis | medium | alerts and chart disagree | keys by triple; bounded rings; EXP-P2 isolates each rule | EXP-P2 |
| R-7 | Pending R10 verdicts reverse a dependency (E2 record text, E8 sessions, E11 abstention, E17 horizons) | low | text and defaults change | each is isolated behind one constant or one input | ledger §5 (pending verifications) |
| R-8 | Session LTF fallback exceeds the intrabar history (100k-200k intrabars) | medium on 4h charts | older session levels approximate | the A1 "approximate" flag or a hidden level (E8 B.2 item 3) | E13 DST/holiday tests |
| R-9 | Garbage collection deletes the target box because of an object leak | low | the target vanishes | caps ≤ 80%; owner-held handles; Debug object counters | EXP-P9 |
| R-10 | The validator passes code that does not compile (undeclared identifiers, type errors; E14 B.2) | high (per build) | wasted compile attempts (3 warnings → 1-hour ban) | PineTS transpile catches undeclared identifiers; a desk review for types; small integration steps | user compile |

---

## 17. Open questions (for the judge panel and the user)

1. **Draw Score format:** "Draw #r of N" (D-10) or a 0-100 K2 rank score in the Classic label? The user's reference showed a number.
2. **Classic preset scope:** should "Classic DOL look" also hide markers, path and cone, to restore the old look exactly, or add the old look on top of the new outputs?
3. **Default operating mode:** BALANCED (matches "rare + qualified") or FAST? The evidence says equal expectancy per trade (E16 B.7).
4. **C-08:** do the judges accept the q50 path (D-6), or require the sloped scenario line?
5. **Leading destination in Clean:** show only the leading side's target (this draft), or both sides?
6. **Cooldown in BALANCED:** the same 6 bars as FAST (this draft), or longer? Any number is a display-stability choice, not evidence.
7. **"Drift audit" definition** (E4 §6.3, ledger 3.4): no operational rule exists. Proposal: an anytime-valid CITL confidence sequence on the shipped prior that excludes ±5 pp.
8. **Clock factor default** (C-02): ON under the ledger's conditions, or OFF until E8's R10 and the E15 D3.3 follow-up land?
9. **The "Timeframe | Bias" rows outside Day mode:** they follow the style (W/D/4H in Swing). Does the user want D/4H/1H fixed?

## 18. What would make this design wrong

- **The Profiler shows the every-bar engine cannot fit the plan's time budget** even after the mitigation ladder (R-1). APEX would then have to trade reload parity for speed. The architecture's principle 4 would fall, and with it the reload-identity claims.
- **A TradingView compile shows the tuple-from-UDF-with-`var` pattern behaves differently in the merged `f_ctx`** than in v2's separate calls (e.g. the trailing unshifted pair). The request plan would then need splitting, which still fits the budget.
- **E8's R10 overturns the exactness/LTF session method,** or TradingView's `time()` membership differs from A1. §6 R4 and §12 would need rework.
- **E17's R10 rejects per-H calibration,** or the TEST double-evaluation turns out to matter. The discrete H list and the per-H tables would collapse to H = 60 only.
- **E2's R10 finds a positive edge for the nearer-liquidity rule.** The marker text and possibly the K-type of the marker would change (unlikely: E15 and E16 agree with the null).
- **Users report the q50 path as useless** and the user overrules D-6. That is a product decision, not an evidence one. The cone and the honesty labels would stay either way.
- **TradingView garbage-collects or rolls back objects differently** from the documented behaviour (the "approximate" limits in `reference/core.md`). The persistent-object design would then need delete/recreate again, at a known cost.
- **A judge shows a same-bar dependency missed in §2.2** (for example, M22 needing M23's side before M23 runs). The fix is a reordering inside E12-E13, not a redesign. The four declared previous-bar edges would still hold.
