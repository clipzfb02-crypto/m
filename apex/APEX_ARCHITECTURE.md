# APEX ∞ · Architecture (canonical)

- **Status:** canonical Phase 4 architecture. It replaces the three drafts in `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/drafts/` (D1 Pine, D2 quant, D3 trader) and is the contract for Phase 5 (`APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`) and Phase 6.
- **Written:** 2026-12-03 by the lead architect, after the judge panel.
- **Governing specs:** APEX ∞ (`dev-notes/brief/APEX_INFINITY_SPEC.md`), Parts I, XIII-XVIII, XXV-XXVII and XXIX; APEX ULTIMATE where APEX ∞ does not override it. Control document: `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- **Evidence:** `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (cited as "row N" and "C-NN"), the experiment reports `apex/research/experiments/E1…E17` (cited as "E3 B.7" etc.), the knowledge atlas, `apex/research/OFFLINE_TOOLCHAIN.md` and `apex/research/WORKSPACE_INSPECTION.md` (WI).
- **Production base:** `indicators/dol_engine.pine`, DOL Engine v2 after the 46-fix overhaul (2,682 lines; validator 0 errors). "v2 Lnnn" means a line in that file.
- **Binding user decisions (2026-12-01):**
  1. BUY/SELL markers are "rare + qualified". They appear only when the liquidity-draw, volatility and cost checks all line up. The chart is NEUTRAL most of the time. Each marker states its tested track record. Nothing claims an edge that was not measured.
  2. The default chart is clean: one marker type, one forward path, minimal DOL information, bias table OFF. A one-click "Classic DOL look" preset restores the old look.
  3. Marker colours are green/red by default, with blue/red as a setting.
- **Not run, and not claimed:** TradingView compile, Bar Replay, realtime alert delivery and the Profiler (no TradingView access); the E13 60-test stress suite. Every operation count below is a code-count estimate. APEX makes no "non-repainting" claim until the Phase 6 repaint audit passes (row 228; ledger Part 4.2 #17).

---

## 0. Summary

APEX ∞ is one Pine v6 indicator (`apex/APEX_ULTIMATE.pine`, about 3,600-4,000 lines), evolved from DOL v2. It is honest by construction:

1. **Only four things carry measured information:**
   - distance to a liquidity level in ATR (target reach);
   - the volatility regime (the level of that reach probability);
   - time of day intraday (also the level only);
   - the horizon-specific spread of future moves (uncertainty).

   Everything else (structure, sweeps, momentum, volume, HTF agreement, setups, ML) has zero weight in every score, rank, direction, marker and probability (ledger Part 3; E1, E3, E6, E7, E9, E10, E11, E15, E16, E17).
2. **The engine runs on every confirmed bar.** No state depends on `last_bar_index`, every learned quantity lives in a bounded ring, and every stride is keyed on the bar's timestamp. Two charts that load the same window therefore agree.
3. **The 26 spec modules run in a fixed topological order.** Five declared previous-bar edges break every apparent cycle (§3).
4. **The DOL ranking uses a frozen prior only:** the E3 B.7 5m-like curve where it is research-calibrated, the zero-drift reflection prior p₀ elsewhere. On-chart learning (OE50) changes the displayed *level*, never the order or the selection (§8).
5. **Numbers are typed:** K1 score, K2 rank, K3 model estimate, K4 calibrated probability, R realised rate. Every output carries an evidence level L1-L4, and L5 never appears as fact. One formatter is the only code that can print "%" (§7).
6. **K4 appears only after this chart's compound calibration gate passes** for that outcome and horizon. Until then the Classic label reads "Draw Score n (rank)" (§10).
7. **The one forward path is flat at the last confirmed close.** It is the zero-drift Expected Path, the only path with evidence behind it (E1 0/99). It carries the 80% U3 cone, grey in NEUTRAL and in the marker colour while a scenario is live, labelled "no-drift scenario · not a forecast" (§9).
8. **Markers are rare, qualified states, not trade signals.** They appear only when every check passes: the leading destination is approaching, the structural stop is at least 0.5 ATR away, volatility is not expanded and there was no shock, the cost-to-risk ratio is OK (with break costs weighted by survival) in both modes, the decision and entry bars are clear of tier-A events, and the data is sound. There is one marker per (side, level). BALANCED adds the E16 A.6 confirmation (§12).
9. **Each marker prints its plan geometry, break-even rate, zero-edge cost drag and tested record.** The tested record cites E17 T6, E2 C3 and E16. Beside it the chart shows the live record next to a causal placebo ledger under the same E17 T6 fills (§12.8).
10. **Clean / Detailed / Debug views** are available, plus the "Classic DOL look" preset element by element; green/red or blue/red markers; one bundled alert per confirmed bar (§13-§14).

| Budget | Platform limit | APEX design | v2 today |
|---|---|---|---|
| Unique `request.*` calls | 40 (64 Ultimate) | **8** in code (7 carry data by default) | 8 (7 `security` + 1 `security_lower_tf`: v2 L975-977, 1004, 1019-1020, 1066-1067) |
| Tuple elements | 127 | **60** | ≈ 62 |
| Plot counts (incl. `alertcondition`) | 64 | **≈ 33** | 10 |
| Lines / boxes / labels (script caps ≤ 80% of 500) | 500 each | worst ≈ 140 / 40 / 160 | ≈ 150 / 163 / 108 worst |
| Polylines | 100 | 2 (cap declared 10) | 0 |
| Tables | 9 positions | ≤ 4 | 2 |
| Confirmed-bar work | 500 ms per loop | est. 6-9 k primitive ops per bar, no loop > 2,500 visits | not measured |
| State gated by `last_bar_index` | — | **none** | 4 sites (v2 L1647, 2091, 2095, 2251) |

---

## 1. How the drafts and judges were resolved

### 1.1 Ownership

| Layer | Owner draft | Taken from it | Corrected by the judges |
|---|---|---|---|
| Engineering spine | **D1** | module order, cycle breaks, file layout, every-bar engine, request merging, persistent objects, reload keys, the %-lint, the mitigation ladder, the v2 line map | horizon grid; BALANCED rule; per-level rarity; minimum stop; marker end rule; PD/PW/PM requests; fresh-read pair dropped; ring sizes derived; T6 record; E8 status |
| Mathematical spine | **D2** | outcome registry, prior hierarchy, export protocol, sparse probes resolved by `ta.highest/lowest(H)`, OE50 + PAV, compound gate with tercile (e) and session (e′) clauses, O7 fills, placebo ledger and three-way verdict, exact zero-drift Expected Path, CRR′ | no race threshold; no race on markers; no draw-state hysteresis; ECE veto dropped; lvr shipped at launch (C-03); probe window stored as block statistics, not 84k records |
| Product surface | **D3** | D/V/C/Q/M checks, status line with reason codes, outcome tags, Classic spec, bundled alerts, DQ chip, accessibility, two equal-weight targets | FAST strictness; break clause; break-even formula; strict-vs-touch stop rule; no "%" for distance or break-even; table positions; approaching on the frozen prior |

### 1.2 Binding resolutions adopted (judge panel, verbatim intent)

1. **Path** = one polyline at exactly C_t (not the rolling q50), coloured by the live scenario, grey in NEUTRAL; the U3 cone ON. The sloped "scenario bridge" is not built in v1 (§9.1).
2. **Marker gate** = all of: leading destination + approaching; target 0.25-6 ATR; structural stop ≥ 0.5 ATR; volatility not EXPANDED and no shock within H/4; cone available; cost OK in **both** modes using CRR′ with survival-weighted break costs; tier-A window checked on the decision bar and the entry bar; data checks without a delayed-feed gate; one marker per (side, level) plus a 6-bar cooldown; BALANCED = E16 A.6 confirmation emitted at t + 1; **no race threshold** (§12).
3. **Marker content** = target, stop, CRR′, R:R gross and net, BE = (1 + CRR)/(1 + D/S), the zero-edge drag, the tested record (E17 T6, E2 C3 with H = 12 and its dataset mix, E16 0/59), and the live record beside the placebo under O7 fills. **No race or first-touch probability** on markers or alerts (§12.7).
4. **Numbers:**
   - "%" only through `f_fmtProb` for K4/R; no "%" distance unit;
   - Draw Score = temporal percentile (K2 integer, "rank"), its ring keyed per prior source;
   - prior = E3 B.7 5m-like curve as RESEARCH K3 for EQIDX/ENERGY ≤ 15m (H = 60), p₀ elsewhere, OE50 ON wherever the prior is p₀ or RESEARCH;
   - K4 only from the chart gate;
   - no floor-subtracted ECE veto;
   - every ring and window size derived from gate clause (c) (§7, §8, §10).
5. **Requests:** D1's merged structure/FVG tuples plus separate D/W/M level requests; the unshifted fresh-read pair dropped (§16.1).
6. **Horizon:** the discrete E17 grid {20, 40, 60, 80, 100, 120} (plus 5 and 10 in Custom); Auto = 60, or 20 on 15m-30m; a live CMR_H > 0.10 check (§17.3).
7. **Phase 6 pre-registrations:** marker vs placebo with a kill rule; marker-rate acceptance; K4 availability and false-label rate; √k interpolation; Profiler (§19.2).
8. **Provisional until R10:** E2, E11, E17, E10, E14; no "no-repaint" claim before E13. Ledger errata: C-27, Part 3.12 clause 4, the break clause, and others (§20).
9. **Three questions for the user** (§22.1).

### 1.3 Verification register used (read 2026-12-03, about 22:00 UTC)

| Exp | R10 | Flag used below | What depends on it while pending |
|---|---|---|---|
| E1, E3, E4, E5, E6, E7, E9, E12, E15, E16 | VC | — | — |
| **E8** sessions, time, level types | **VC** (R10.6 "confirmed with corrections, no verdict changes"; landed after the ledger) | — | nothing; the ledger's E8 provisional flags (C-24, parts of C-02) are cleared |
| E2 BUY/SELL baselines | P (adversarial checks pass, no written verdict) | **[P-E2]** | the E2 C3 sentence in the marker record |
| E10 volume | P | **[P-E10]** | the volume-trust gate wording (volume has zero weight either way) |
| E11 MTF, intermarket | P | **[P-E11]** | BALANCED abstention at A_c = −1; ρ priors; sister-swept term (OFF) |
| E14 Pine prototypes | P; TradingView NOT RUN | **[P-E14]** | every Pine mechanic (rings, HTF read, alerts, polylines) |
| E17 horizons, targets | P (TEST evaluated twice, disclosed) | **[P-E17]** | per-H tables, Auto horizon, 15m restriction, invalidation = boundary only, the E17 T6 sentence |
| E13 stress suite | NR | **[NR-E13]** | release; any "no repaint" wording |

---

## 2. Principles (binding on Phase 5)

1. **One file, no libraries** (atlas 18 R9-19). Imported libraries would count against the request budget.
2. **Topological file order** (§5). Nothing is referenced before it is declared; functions that read globals come after those globals.
3. **One confirmed engine block.** Every state transition, ring update, lifecycle event, ranking, signal, ledger and alert flag is written inside `if barstate.isconfirmed and dataOK`. Outside it are only:
   - global series computed unconditionally (`ta.*`, requests);
   - `…Live` display readouts, never written back into `var` state.
4. **No `last_bar_index` or `calc_bars_count` in confirmed state.** v2's `inCalc` window changed 186-779 past DOL Price bars on reload (OFFLINE_TOOLCHAIN §4.4b). `last_bar_index` may scope only rendering and display statistics labelled "last N".
5. **Bounded memory for anything learned** (cone rings, OE50/gate blocks, Draw Score ring, ledgers), so state converges across chart start points (EXP-P2; E14 E.3).
6. **Timestamp-keyed strides.** Every periodic action (probe issue, coverage origins, placebo opens, calibration blocks) is keyed on τ = floor(`time` / tf_ms), never on `bar_index`, whose origin moves with the loaded history.
7. **Zero directional weight is structural.** The removed levers (pillar weights, D vector, `ctrMult`, `kzHx`, PoT drift) are deleted from the file, not kept with default 0.
8. **Typed numbers by construction.** Only `f_fmtProb` can print "%", and a grep lint enforces it (§7.3).
9. **One owner per feature.** ATR14, ATR100, lvr, TR, pivots, sessions, the volatility percentile and costs are computed once (spec §21).
10. **Ranking reads only frozen inputs.** Selection, the leading destination, the approaching state and the Draw Score use the frozen prior, never OE50 or K4. Learned state changes what a number reads, never which target is chosen or whether a marker fires.
11. **Permission is not evidence.** Cost, volatility, data and event checks can only remove a marker; nothing raises a score (E12 C1; E16 B.6).
12. **Static gate before every integration:** validator, APX1-APX7 lints, the APEX lints (§7.3), the pynescript diff parse, the PineTS smoke run, and prefix tests where a module emits signals or targets. The static layer misses undeclared identifiers and type errors (E14 B.2), so the user's TradingView compile remains a required step.

---

## 3. The 26 modules

### 3.1 Module contracts

Notation:
- **In (t)** = values produced earlier on the same confirmed bar.
- **In (t−1)** = `var` state written on an earlier bar.
- **Owns** = the state only that module may write.
- A = ATR14; Ā = ATR100; lvr = ln(A/Ā); H = horizon in chart bars.

| # | Module | Owns (state) | In (t) | In (t−1) | Outputs (consumers) | Evidence rows | v2 source |
|---|---|---|---|---|---|---|---|
| 01 | Data Integrity | `dq` per subsystem; warm-up counters; 120-bar integrity ring | OHLCV, `time`, `syminfo.*`, `chart.is_standard`; A from M02 | own ring | `dataOK`; `stdChart`; subsystem states {OK, DEGRADED, BLOCKED, WARMING}; feature states {VALID, NEUTRAL, MISSING, INSUFFICIENT, INVALID, UNAVAILABLE}; GAP (abs(O − C[1]) > 4·A[1]), HOLE (> 4 h break inside a session), `integInH`; `delayedLive` (display only) → all | 2, 11, 15-19 | gate L1646; `tfWarn` L1100-1105 |
| 02 | Instrument Normalisation | — (pure series) | OHLC, `syminfo.mintick/pointvalue/type/root` | — | TR, A, Ā, ATR200 geometry floor `atrE`, lvr, u = √(A·Ā), tick value TV, `f_dAtr`, `f_dTk`, asset class 𝒞, TF group 𝒢 → all | 6-9 | L926-930 |
| 03 | Market Structure | chart pivots p = 3 (internal) / p = 5 (swing), leftmost-wins; protected refs; range box; EQ marks | M02, M13 tuples | own pivots | pivot events at the confirmation bar (i + p); close-rule BOS/CHoCH; protH/protL; failed-break and MSS reason codes; structure state s_str ∈ {−1, 0, +1} (weight 0) → M04, M18, M19, M22, M25 | 20-35 | `f_structure` L750-835; pivots L931-936 |
| 04 | Liquidity Database | `lqPool` (≤ 40), `lqReg` (≤ 60), `imPark` (≤ 30), id counter, `tfOpenBar` map | M02, M03, M07, M12, M13 | pool after M06 (see §3.3 edge E-5) | candidates with every spec §7.2 field; insert / merge-at-creation (0.10·A) / anchor API; registry re-entry; ejection beyond 15·`atrE`; budget trim by distance → M05, M06, M17, M22 | 36-56 | L1110-1119, L1177-1335; steps 9-12 L1914-2060 |
| 05 | Liquidity Clustering | `lqRegions` (rebuilt each bar, ≤ 40) | M04 | — | bounded-span price regions: centre, span, members, independent formations, source mask (reason codes, weight 0) → M17, M25 | 57-60 | `f_stackSide` L1337-1371 |
| 06 | Liquidity Lifecycle | `Liq.st/stBar`; `lqWatch` (≤ 32); dead-keys ring (64) | OHLC, A[1], M01 GAP | **pool as of t−1** | 14-state price-event transitions (§6.2); one event per side per bar; terminal removals; lifecycle events → M04, M17, M24, M25 | 61-76 | `touched` L653-654; `track` L680-690; steps 3-4 L1686-1728 |
| 07 | Imbalance Engine | `imFvg` (≤ 60), `imOb` (≤ 30, OFF), `imIfvg` (≤ 10) | M02, M03, M13 FVG | own | FVG records (bounds, CE, formation A, mitigation 0-3, void merge); iFVG; OB/breaker OPTIONAL-OFF; targets inserted through M04's API → M04, M25 | 77-88 | L949-965; steps 5-8, 13 |
| 08 | Trend Engine | ER20 hysteresis state | M02 | own | `trState` (descriptive, weight 0); drift ≡ 0 → M16, M26 | 89-96 | `potMu` L969 removed |
| 09 | Volatility Engine | TR slot table (≤ 1h: 48 slots × 20 sessions); Hys-B state, dwell; shock clock | M02, M12 slot | own | pct_ds (≤ 1h) or pct_raw (> 1h); cone tercile g (pct of A/C over 500); `vState` ∈ {WARMUP, COMPRESSED, NORMAL, EXPANDED}; `shockAge` (TR ≥ 3·A[1]) → M16, M17, M20, M23 | 97-107 | new (E14 P4) |
| 10 | Volume Engine | volume slot table | M01, M12 | own | wV trust weight [P-E10]; RVOL; THIN (readouts only) → M22 (THIN multiplier context), M25 | 12-13, 108-119 | profile L1064-1098 removed |
| 11 | Auction Engine (OPTIONAL-OFF) | session profile rows from chart bars ≤ 1h | M02, M10, M12 | own | "estimate" VA/POC context row; no targets, no path cost → M25 | 114-116 | `f_profile` L1506-1537 re-homed |
| 12 | Session Engine | session trackers; calendar trackers; per-day exactness cache; break calendar | M01, M02, M13 (D/W/M tuples, LTF arrays) | own | session H/L final at the close of the bar containing the session end, flagged EXACT / APPROX; PD/PW/PM; OR15/30 (OFF); slot index; THIN_WINDOW; scheduled breaks in (t, t + H] with bar offsets → M04, M09, M10, M22 | 40-41, 122-130 | `f_rangeTrack` L859-885; `f_sessTrack` L887-915 |
| 13 | Higher-Timeframe Engine | TF ladder; last valid tuples; new-period flags | inputs, M01 | — | R1-R7 tuples (§16.1); row states s_k and quality q_k; HTF pivots and FVG; PD/PW/PM; new periods from the request's own `time[1]` → M03, M04, M07, M12, M18, M25 | 3-5, 131-137 | L61-96, L975-1007, `f_tfSafe` L581 |
| 14 | Intermarket & Events | parsed event array (≤ 200); optional reference cache | inputs, M12 | own | event state per bar (tier A-FOMC / A / B); `evDecision`, `evEntry`, `evInH`; list state {OK, EMPTY, STALE}; optional reference readout q_ref (OFF) → M22, M23, M24, M25 | 138-146 | new |
| 15 | Feature Registry | `fxReg` (≈ 30 `Feat`) | M01-M14, M16 | — | one typed snapshot per bar (value, group, L, dq, directional weight 0) → M25, M26 | 235-236 | new |
| 16 | Regime Engine | — | M08, M09, M10 | — | descriptive label "volatility · trend · abnormal"; regime-change event; Q_reg for FQS → M20, M23 (EXPANDED permission only), M25 | 97, 102-103, 106 | new |
| 17 | DOL Ranking | selection memory (best per side, challenger counters); Draw Score ring (500 × 2) | M02, M04-M07, M09, M21 constants | M21 read API (OE50 shift); own selection | per candidate: d, `pPrior` (K3), rank per side (K2); best target per side; leading destination; Approaching (derived state 5); Draw Score DS± (K2); first-touch geometry (K3, Detailed); ETA50; probe candidates → M18, M20, M21, M22, M23, M25 | 147-160 | `evaluate` L696-738; steps 17-19 L2123-2249 |
| 18 | Directional Engine | — | M03, M13, M17 | — | structure state (context, "not a forecast"); MTF consensus A_c (readout; BALANCED abstention input [P-E11]); first-touch tilt (K3, never called "directional score" in the UI) → M23, M25, M26 | 177, 34, 152 | D vector L2085-2093 removed |
| 19 | Setup Engine | setup-tag ring (64) | M03, M06, M07, M12, M17 | — | setup-family tags (continuation / reversal / range / expansion / destination) as reason codes; never BUY/SELL → M25, M26 | 178-179, 184 | new |
| 20 | Forecast Engine | cone rings (8 anchors × 3 terciles); sorted mirrors at k = H; coverage ring | M02, M09, M01 (`integInH`) | own history (`close[k]`, `atr[k]`, `g[k]`) | Expected Path ≡ C_t; q10/q50/q90 at anchors; cone status; M_{H,g}; EM_H; live coverage; FQS (K1) → M22, M23, M25 | 189-202 | `f_reachD` L1447-1462 replaced |
| 21 | Calibration Engine | prior constant tables; pending probes; calibration block ring; gate state; drift-audit state | M17 (probes, at issue), M09 (tercile), M12 (session bucket), `ta.highest/lowest(·, H)` | own rings | **read API** `f_pPrior`, `f_shift(bucket)`, `f_isK4`; resolve step (top of bar) and issue step (bottom of bar); gate state per (outcome, H); intervals; scorecards → M17 (t), M25, M26 | 161-176, 232 | surface L1152-1154, L1387-1423; ledger L1157-1172 |
| 22 | Risk Assessment | — (pure function per bar) | M02, M03, M04, M10, M12, M14, M17, M20 | — | structural stop I per side; c (ESTIMATED / MANUAL / INCOMPLETE); CRR, CRR′, CMR, CMR_H, RR gross/net, BE, drag, L_real; `tradeState` per side ∈ {INCOMPLETE, POOR, MARGINAL, OK} with reason → M23, M25 | 203-212 | `f_invalidation` L1465-1487 |
| 23 | Signal Engine | signal machine (§6.5); pending confirmation; live scenario; cooldowns; marked-level set (200 keys); marker, mirror and placebo ledgers | M01, M09, M13, M16, M17, M18, M20, M22 | own | Q± predicates; marker events; scenario state; first failing check (reason code); ledger records and verdicts (R, never fed to calibration) → M24, M25, M26 | 180-188 | new (E14 P5) |
| 24 | Alert Engine | last key per class | M06, M14, M17, M23, M01 | own | one bundled `alert()` per confirmed bar; 15 `alertcondition`s → user | 213-214 | L2290-2307 |
| 25 | Visual Engine | persistent handles; object pools; polyline signatures | everything (read only) | own handles | Clean / Detailed / Debug; Classic preset; markers; outcome tags; path; cone; target lines; status line; chips | 215-224 | L2310-2540 |
| 26 | Debug & Diagnostics | 64-entry log ring | everything (read only) | own | dashboard; data-window exports; invariant checks; resource counters → user | 170-174, 220, 229-230 | L2541-2682 |

### 3.2 Same-bar dependency graph (a DAG)

Edges run from producer to consumer within one confirmed bar:

```
M02 → M01 → {M13, M12, M14, M03, M09, M10, M20, M22, M23}
M13 → {M12, M03, M07, M04, M18}        M12 → {M09, M10, M04, M14, M22}
M21r(resolve) → M17                     M06 → {M04(removals already applied), M17, M24, M25}
M03 → {M07, M04, M18, M19, M22}         M07 → M04 → M05 → M17
M08, M09, M10 → M16 → {M15, M20, M23}   M01..M14, M16 → M15
M17 → {M18, M19, M21i, M22, M23}       (M20 takes no input from M17)
M09 → M20 → {M22, M23}                  M22 → M23 → M24
M21i(issue) reads M17, M09, M12 only     M24, M25, M26: sinks (read only)
```

**Topological order in the engine block:**

M02 → M01 → M13 → M12 → M14 → **M21 (resolve)** → **M06** → M03 → M07 → M04 → M05 → M08 → M09 → M10 → M11 → M16 → M15 → M17 → M18 → M19 → M20 → M22 → M23 → **M21 (issue)** → M24 → (last bar only) M25 → M26.

Spec numbers do not follow this order:
- M13 runs before M03 because the HTF tuples feed structure.
- M07 runs before M04 because imbalance targets are inserted through M04's API.
- M06 runs before the inserts of the same bar (edge E-5 below).

### 3.3 The five declared previous-bar edges (every apparent cycle is broken by one)

| Edge | Apparent cycle | How it is broken | Causality argument |
|---|---|---|---|
| E-1 | M17 ↔ M21 | M21 is split into a **read API** (declared in §12 of the file, reads `var` blocks), a **resolve** step at the top of the bar and an **issue** step at the bottom. M17 reads the shift as of the resolutions applied at the top of bar t | a probe resolves only at t₀ + H from bars ≤ t (cohort-delayed, E4 §6.3) |
| E-2 | M06 ↔ M17 | M06 owns the price-event states (touch, sweep, reject, reclaim, accept, consume, invalidate, expire). M17 owns only the **derived** state 4 ↔ 5 (Active ↔ Approaching) after it computes `pPrior` | both use bar-t data; M17 runs after M06 |
| E-3 | M20 ↔ M23 ↔ M25 | M20 outputs geometry and n_eff only. M23 reads n_eff and EM_H. M25 applies the colour from M23's scenario state | one-way: M20 → M23 → M25 |
| E-4 | M23 → M23, M17 → M17 | cooldowns, pending confirmation, challenger counters and the marked-level set read only `var` state from earlier bars | memory is bounded: cooldown 6 bars, challenger 1-2 bars, confirmation 1 bar |
| E-5 | M04 ↔ M06 | M06 steps the pool **as it stood at the end of bar t−1**. Candidates inserted by M04 at bar t enter the lifecycle at t + 1 | a pivot, session or HTF level confirmed at bar t cannot be traded through by bar t itself: the confirming bar lies inside the level's own window. This corrects D1, whose topological list put M06 after M04 while its step list ran M06 first |

No other back-edge exists. Phase 5 enforces this with the forward-reference lints and a review of every `var` read (BUILD_PLAN step gates).

---

## 4. Data flow

### 4.1 Global scope, every bar (Phase A)

Every history-dependent built-in is called here, unconditionally, so none is called conditionally (CW10003; E14 E.4):
- `ta.atr(14)`, `ta.rma(tr, 100)`, `ta.atr(200)`;
- `ta.percentrank(·, 500)` ×2 (pct_ds or pct_raw, and the tercile series);
- `ta.pivothigh/low` (3, 3) and (5, 5) with the leftmost-wins correction;
- `ta.highest(high, H)`, `ta.lowest(low, H)` (probe resolution);
- ER20 inputs; `ta.change`;
- all eight requests (§16.1).

Plain history reads (`close[k]`, `atr14[k]`, `g[k]`) are allowed inside the engine block.

### 4.2 The confirmed-bar engine (Phase B: `if barstate.isconfirmed and dataOK`)

| Step | Module | Work | Replaces v2 |
|---|---|---|---|
| E0 | 02, 01 | units; dq states; warm-up (bar count ≥ 513 for the 500-bar percentile, E14 Addendum A); integrity ring | gate L1646, `inCalc` L1647 removed |
| E1 | 13, 12, 14 | new-period flags from `time[1]`; q_k; session trackers finalise at the containing bar; D/W/M levels; event state for t, the entry bar and (t, t + H] | L975-1062 |
| E2 | 21 resolve | resolve probes with t₀ + H = t: y = 1{`ta.highest(high, H)` > P} (BSL) or 1{`ta.lowest(low, H)` < P} (SSL); add to the block of t₀; close and evict blocks; on resolution bars, recompute OE50 shifts (+ PAV) and the gate | steps 0 and 2 (L1655-1685) |
| E3 | 06 | lifecycle on `lqPool` and `lqWatch` as of t−1 (§6.2); dead-keys ring; drop raided registry entries | steps 3-4 (L1686-1728) |
| E4 | 03 | confirm pivots at t = i + p; close-rule events; protH/protL; range box; EQ marks | step 1; `f_structure` on chart |
| E5 | 07 | FVG detect and void merge; mitigation crop; FVG → iFVG; optional OB/breaker; targets via M04 | steps 5-8, 13 |
| E6 | 04 | insert chart swings, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges; merge at creation within 0.10·A; registry re-entry (every 5th bar or on a new entry); HTF FVG parking; ejection beyond 15·`atrE`; budget trim (farthest first) | steps 9-12, 18 |
| E7 | 05 | per-side sort; bounded-span regions; attributes | step 16 |
| E8 | 08, 09, 10, 11 | ER hysteresis; TR slot update; Hys-B; shock clock; tercile; volume trust and slot table; optional profile | — |
| E9 | 16, 15 | regime label; registry snapshot | — |
| E10 | 17 | d, `pPrior`, ranks; best per side with challenger (FAST 1 bar, BALANCED 2); leading destination; Approaching; DS ring push; first-touch geometry (only when Detailed or Debug is on); ETA50 | steps 17, 19 |
| E11 | 18, 19 | structure state; A_c; setup tags | step 14 removed |
| E12 | 20 | cone ring appends for 8 anchors; k = H sorted-mirror update; coverage origins and scoring; FQS; EM_H | — |
| E13 | 22 | stop per side; c; CRR; survival-weighted break cost → CRR′; CMR, CMR_H; RR, BE, drag; events → `tradeState` | `f_invalidation` |
| E14 | 23 | resolve live scenario and open ledger records (O7); BALANCED pending confirmation; Q± predicates; transitions; marker records; reason code; placebo and mirror opens | — |
| E15 | 21 issue | on τ mod S_p = 0: one probe per side per bucket (nearest candidate) with the frozen p^disp | step 20 |
| E16 | 24 | set event flags, dedupe keys, the bundled message | `annNow` L2284-2288 |
| E17 | 26 | log ring append; invariant asserts (Debug only) | — |

### 4.3 Last bar and realtime (Phase C)

| Step | Trigger | Work |
|---|---|---|
| V1 | `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` | sort the non-H cone anchors once (O(W log W) each); interpolate the cone; rebuild path and cone polylines **only if the signature changed** (x0, H, scenario state, cone status, rounded quantiles) |
| V2 | `barstate.islast` | move persistent objects with setters (targets, status label, path-end label, plan lines, Classic zone and glow, tether, label); hide with transparent colour or empty text, never delete |
| V3 | `barstate.islast` | overwrite table cells: Classic table, Detailed info table, DQ chip (only when not OK), Debug dashboard |
| V4 | marker/outcome events | label pools (markers ≤ 50, outcome tags ≤ 50) are created **in the engine block at the event bar** (so their x is the event bar) and deleted FIFO |
| V5 | realtime ticks | only V2-V3 rerun. Everything is anchored at the last confirmed bar; nothing on the default chart moves tick by tick. The opt-in "provisional sweep" tag is the only live element, suffixed `…Live` and never written to state |

### 4.4 Execution per bar, in words

On each confirmed bar the engine:
1. updates units and data quality;
2. reads HTF and session context;
3. resolves the probes that matured;
4. steps the lifecycle of yesterday's pool;
5. adds today's newly confirmed levels;
6. ranks both sides on the frozen prior;
7. updates the cone;
8. prices the plan for each side;
9. decides the signal state;
10. issues new probes;
11. queues alerts.

On the last bar it draws. Nothing reads the future: every request is `[1]` + `lookahead_on`, every pivot appears at i + p, and every probe resolves at t₀ + H.

---

## 5. File layout (one file, topological)

| § | Section | Contents | Modules |
|---|---|---|---|
| §00 | Header | `//@version=6`; licence; honesty statement with the NOT RUN list; `indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, max_bars_back = 500, max_lines_count = 500, max_boxes_count = 500, max_labels_count = 500, max_polylines_count = 10)`; `max_bars_back(time, 5000)`; comment ledgers of requests, plots and drawings | — |
| §01 | Constants | `ST_*` (14 states), `KD_*`, `SRC_*`, `NK1..NK4/NKR`, `LV1..LV5`, `RC_*` reason bits, `N_*` abstention codes, `DQ_*`, colour constants, prior coefficient tables | all |
| §02 | Inputs and effective settings | 11 groups (§17.5); preset resolution (`eff*`), TF ladder, H and its derived constants (S_p, W_g, W_cal, W_blk, anchors), style data | 13, 25 |
| §03 | Types | `Liq`, `Watch`, `Region`, `Zone`, `Ext`, `Probe`, `Trade`, `Scen`, `Marker`, `Feat` (§6.1) | 04-07, 20-23 |
| §04 | Pure helpers | erfc/Φ, p₀, first-passage race (v2 L425-499, μ = 0); logit; overlap-aware interval; normal-mixture CS bound u(v); `f_tag`, `f_fmtProb`, `f_fmtNum`; `f_tfSafe`, `f_tfLabel`; timestamp helpers; cost presets; asset class and TF group | 02, 17, 21, 22, 25 |
| §05 | Methods | `Liq.nearEdge/distance/touched/tradedThrough/key/sameAs`; `Zone` helpers; ring helpers | 04, 06, 20 |
| §06 | Series functions | `f_structure` (12 shifted outputs), `f_htfFvg`, `f_ctxH` (structure + FVG + `time[1]`), `f_ctxS` (structure + `time[1]`), `f_rangeTrack`, `f_sessTrack` | 03, 07, 12, 13 |
| §07 | M02/M01 series | TR, A, Ā, ATR200, `atrE`, lvr, u, TV, GAP, HOLE, `stdChart`, warm-up | 01, 02 |
| §08 | Requests | R1-R8 with the budget comment; derived s_k, q_k, new-period flags; event-list parse on `barstate.isfirst` | 13, 14 |
| §09 | Session series | slot index; per-day session bounds via `timestamp(tz, …)`; exactness test; trackers; PD/PW/PM; OR; break calendar | 12 |
| §10 | Context series | pivots; displacement; raw FVG booleans; ER20; TR slot ratio; percentranks; Hys-B inputs; tercile; shock; volume trust; `ta.highest/lowest(H)` | 03, 07-11, 21 |
| §11 | State | every `var` collection and scalar (§6.3) | 04-07, 17, 20-24 |
| §12 | State helpers | M04 insert/merge/anchor; M05 region builder; M06 `stepLife`; M21 read API; M22 cost and survival helpers; M23 ledger helpers | 04-06, 21-23 |
| §13 | Engine | `if barstate.isconfirmed and dataOK`: E0-E17 | 01-24, 26 |
| §14 | Live | `…Live` readouts (provisional sweep tag); never written to `var` | 06, 25 |
| §15 | Alerts | `alert()` dispatch from confirmed flags; 15 `alertcondition`s at global scope | 24 |
| §16 | Visuals | V1-V3 | 25 |
| §17 | Debug and data window | dashboard; ≈ 18 typed data-window plots; gated `log.info` | 26 |

---

## 6. UDTs and state models

### 6.1 Types

**`Liq`: one liquidity candidate** (replaces v2 `Level`, L334-365). It holds every spec §7.2 field. The v2 pillar fields (`prox`, `fresh`, `conf`, `dens`, `draw`, `mult`, `score`, `coil`, `induce`, `inner`, `hlMult`) are deleted.

```pine
type Liq
    int   id                 // run-local id (dedupe inside one run only)
    int   kind               // KD_BSL, KD_SSL, KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN, KD_RNG_H, KD_RNG_L, KD_GAP
    int   src                // SRC_SWING_INT, SRC_SWING, SRC_STF, SRC_HTF, SRC_PD, SRC_PW, SRC_PM, SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM, SRC_OR, SRC_RANGE, SRC_IMB
    int   side               // +1 above price (buy-side), -1 below (sell-side), fixed at confirmation
    int   tfSec              // source timeframe in seconds (HTF relevance: reason code)
    float price              // level price (pool) or near edge (zone), on the tick grid
    float top
    float bottom
    int   formT              // time of the printing candle
    int   confT              // time_close of the confirming chart bar
    int   anchorBar          // display anchor only
    int   confBar            // age = bar_index - confBar (differences are reload-stable)
    int   touches   = 0      // attribute, weight 0 (E3 H5)
    int   eqCount   = 0      // attribute, weight 0 (C-19)
    int   regionId  = -1     // M05
    int   st        = 3      // ST_CONFIRMED (§6.2)
    int   stBar     = na
    float maxAway   = 0.0    // origin lockout (v2 track L680-690)
    float fill      = 0.0    // zones: consumed share
    int   rc        = 0      // reason-code bits (attributes, weight 0)
    float dAtr      = na     // M17 cache
    int   dTk       = na     // M17 cache
    float pPrior    = na     // K3 frozen prior at the current H (M17)
    int   rank      = na     // K2 within side (M17)
```

- **Identity across runs:** the key triple (kind, `math.round(price / syminfo.mintick)`, `formT`), never `id`. Alerts, the marked-level set, the dead-keys ring and ledgers all use it (atlas 18 F19 (c)).
- **Duplicates:** merged at creation within 0.10·A of a live same-side level (E6 D.1, v2 `f_findLiq/f_mergeAt` L1183-1230). The merge keeps the outer price and counts `eqCount`. v2's tier upgrade becomes an attribute only.

**Other types:**

| Type | Purpose | Fields (abridged) | Cap, eviction |
|---|---|---|---|
| `Watch` | post-sweep bookkeeping, states 7b → 9/10/12, up to 2 + 11 bars | key triple, side, price, `ts`, `pen` (max penetration / A), `k` (closes since ts), `st`, `accBar`, `gap` | 32, FIFO |
| `Region` | M05 price region | side, lo, hi, centre, nMembers, nIndep (distinct formT), srcMask, touches, dAtr, primary member key | ≤ 40, rebuilt each bar |
| `Zone` | FVG / OB / iFVG tracker (v2 L368-379) | v2 fields + `ce`, `formAtr`, `mitig` (0 none / 1 touch / 2 CE / 3 full), `nMerged`, owned box handle | FVG 60, OB 30, iFVG ≤ 10 |
| `Ext` | external registry entry (v2 L382-389) | v2 fields + `formT` | 60; **evict the farthest in `atrE`** (replaces v2's evidence-free tier-decay key, L1975-1984) |
| `Probe` | calibration probe (§10.3) | side, bucket b, key, price P, d, `pDisp` (frozen displayed value), `pPrior`, τ₀ (issue timestamp index), issue `time`, tercile g, session bucket s, role (1 = that side's best target) | pending ≤ 14·(⌈H/S_p⌉ + 1) (182 at H = 60) |
| `Trade` | O7 ledger record (marker, mirror or placebo) | role, side, emit bar time, entry (set at the next open), T, I, c, S (R unit), status, exit, netR, bars | open ≤ 64; closed results in rings of 300 per role |
| `Scen` | the live scenario shown on the chart | side, key of T, T, I, C_emit, emit time, H, state | one |
| `Marker` | drawn marker and its outcome tag | side, emit time, label handle, tag handle, trade id | 50 FIFO (label deleted with its record) |
| `Feat` | registry row | name, group, L, dq, value, wDir (always 0.0) | ≈ 30, built on bar 0 |
| `QBuf` | one cone ring with an optional sorted mirror (E14 P2) | `ring`, `sorted`, `head`, `cap`, `mirrorOn` | 24 objects (8 anchors × 3 terciles), cap W_g = 33·H each |

- **Calibration blocks** are one flat `array<float>` with a fixed stride of 135 statistics per block (§10.4). Pine has no fixed-size struct arrays, and a flat array keeps memory predictable.
- **Cone rings** are separate `QBuf` objects, so no single array approaches the 100,000-element limit.

### 6.2 The 14-state liquidity lifecycle (spec §7.4; E6 Part D; C-15)

States: 1 Discovered, 2 Provisional, 3 Confirmed, 4 Active, 5 Approaching, 6 Touched, 7 Swept (7a unconfirmed intrabar tag, 7b confirmed), 8 Rejected, 9 Reclaimed, 10 Accepted beyond, 11 Partially consumed, 12 Consumed, 13 Invalidated, 14 Expired. APEX ULTIMATE's 10 names are aliases.

**Representation:**
- States 1-2 are not pool objects. They are the running extremes of open windows (developing day/week/session H/L in M12) and, optionally, provisional pivots with 1…p−1 right bars. They are display-only in Detailed, labelled "provisional", and never ranked.
- State 7a is a `…Live` display flag computed from committed pool state, never written to `st` (E6 B.4: closes back inside 49-51% of the time).
- Terminal states (8, 9, 12, 13, 14) remove the object from `lqPool`/`lqWatch`. They append one event (alerts, ghosts, reason codes) and push the key to the dead-keys ring (64), which stops a raided level from re-entering through the registry (v2 step 4 L1722-1728).

**Transitions** at a confirmed close. A = ATR14 at the previous close; P = level price; BSL shown, SSL mirrored; ts = the first bar with `high > P`.

| From → to | Owner | Condition | Side effect |
|---|---|---|---|
| 1/2 → 3 Confirmed | M03, M12, M13 | pivot gets p right bars; window/session/HTF bar closes | `confT = time_close`; merge if within 0.10·A of a live same-side level |
| 3 → 4 Active | M04 | the next confirmed bar, outside the origin lockout (3 bars and 1·A away, v2 L726-730) | eligible for ranking when 0.25 ≤ d ≤ 6 |
| 4 ↔ 5 Approaching | **M17 (derived)** | `pPrior(d, H) ≥ 0.5`; fallback d ≤ 0.33·H^0.57 during lvr warm-up; optional "imminent" d ≤ 0.18 | reason code only |
| 4/5 → 6 Touched | M06 | `high ≥ P − tick and high ≤ P` | `touches += 1` (attribute) |
| 4/5/6 → 7b Swept | M06 | `high > P and close > P` at ts; GAP flag if `open > P` (no sweep evidence) | leaves the target set; `Watch` created; one event per side per bar |
| 4/5/6 → 8 Rejected | M06 | `high > P and close ≤ P` at ts; label WP if pen < 0.33·A, else SR | terminal; event |
| 7b → 9 Reclaimed | M06 | first close ≤ P at k = 1 or 2 (N = 3 closes including ts) | terminal; event |
| 7b → 10 Accepted beyond | M06 | closes > P at k = 0, 1, 2 (K = 3) | `accBar = ts + 2` |
| 10 → 9 (label FB, failed breakout) | M06 | a close ≤ P within M = 11 bars after `accBar` | terminal; event |
| 10 → 12 Consumed | M06 | no such close for 11 bars | terminal |
| zone 4/5 → 11 Partially consumed | M06/M07 | touched but `fill` < the delivery setting (Touch / CE / Full; v2 L1693-1704 crop) | range cropped; zone stays live |
| any → 13 Invalidated | M04 | ejected beyond 15·`atrE`; segment break (M01 HOLE inside the level's window) | terminal, or parked (HTF FVG → `imPark`, v2 L1717-1719) |
| any → 14 Expired | M04 | budget trim beyond 40, farthest first; optional age cap (default none) | terminal (a resource rule, not evidence: E6 B.6) |

**Invariants** (asserted in Debug; E6 D.3):
1. A pool produces at most one sweep event, because its first trade-through ends its life as a target.
2. Candidates merge at creation within 0.10·A.
3. Aggregates (alerts, reason codes) take one event per side per bar.
4. No transition writes any score, rank, direction or probability.

**Universal parameters** (E6, verified on 5m-1h): N = 3, K = 3, M = 11, d_app(H) = 0.33·H^0.57 ATR (1.82 / 2.70 / 3.40 / 4.01 / 4.55 / 5.06 at H = 20 / 40 / 60 / 80 / 100 / 120), display boundary 0.33·A, no evidence-based expiry. v2's `liqEvt` is deleted (row 68).

**Cost:** `stepLife` is O(1) per candidate; the lifecycle is O(P + W) = O(40 + 32) per bar. Removals use descending loops guarded by `size() > 0`.

### 6.3 Other state machines

**Volatility regime, Hys-B (M09/M16; E4 §6.1; C-01).** π = pct_ds on charts ≤ 1h (TR divided by the mean TR of the same 30-minute slot over the last 20 sessions, RMA 14, percentile over 500 bars); π = percentrank(A, 500) above 1h.
- States WARMUP → {COMPRESSED, NORMAL, EXPANDED}.
- Enter COMPRESSED at π ≤ 15 and leave at π > 35. Enter EXPANDED at π ≥ 85 and leave at π < 65.
- Dwell 10: no transition is evaluated until the dwell counter reaches 10, so the minimum completed run is 11 bars (E14 P4).
- Hys-A (20/30, 80/70, dwell 5) is an input for 1h-like charts.
- pct_ds stays WARMUP until every slot used in the last 500 bars has ≥ 20 sessions of history.
- Quantitative consumers read the continuous percentile. The label gates exactly one thing: no marker in EXPANDED.

**Cone status (M20).** n_eff = count(R_{H,g_t})/H:
- n_eff ≥ 25 → NORMAL;
- 10 ≤ n_eff < 25 → PROVISIONAL (dashed, labelled);
- n_eff < 10 → NONE ("not enough history for a range");
- tercile WARMUP → U0 (pooled over terciles, "not regime-adjusted", same thresholds on the pooled count).

On 15m-30m with H > 20 the status is capped at PROVISIONAL [P-E17].

**Calibration gate per (outcome, H) (M21; §10.5):**
- OFF (K3) → ON (K4) when every clause holds.
- ON → OFF on the off-hysteresis.
- The gate is evaluated on resolution bars only.

**Signal machine (M23; §12):**

```
NEUTRAL ──Q_s,t ∧ ¬Q_s,t−1 ∧ persistence ok──► FAST:     EMIT(s) at t
                                              BALANCED: PENDING(s, T, I, C_t frozen) ──t+1 A.6 holds──► EMIT(s) at t+1
                                                                                     └─fails──────────► NEUTRAL (N18)
EMIT(s) ─► scenario LIVE(s) ─► TARGET | INVALIDATED | EXPIRED (O7 rules)   ─► NEUTRAL
                             └► REPLACED (an opposite marker emits; display only, the ledger record keeps resolving)
```

**Data-quality states (M01).** Two vocabularies:
- **Feature level** (spec §22.3): VALID, NEUTRAL, MISSING, INSUFFICIENT (warm-up), INVALID, UNAVAILABLE.
- **Subsystem level**, for the chip: OK, DEGRADED, BLOCKED, WARMING.

Mapping:
- MISSING / INVALID on a required input → BLOCKED;
- INSUFFICIENT → WARMING;
- UNAVAILABLE costs → BLOCKED (no markers);
- an UNAVAILABLE event list → DEGRADED ("event risk unknown");
- a delayed feed → DEGRADED (realtime only; never a gate).

No consumer maps a non-VALID value to 0 or to a score.

### 6.4 Collections and memory budget

| Collection | Owner | Elements (worst) | Notes |
|---|---|---|---|
| `lqPool` / `lqReg` / `imPark` | M04 | 40 / 60 / 30 | v2 caps |
| `lqWatch`; dead keys | M06 | 32; 64 | — |
| `lqRegions` | M05 | 40 | rebuilt each bar |
| `imFvg` / `imOb` / `imIfvg` | M07 | 60 / 30 / 10 | — |
| `tfOpenBar` map | M04 | ≤ 4,000 pairs | under the 50,000-pair map limit |
| TR and volume slot tables (≤ 1h) | M09, M10 | 48 slots × 20 sessions each = 960 floats | flat rings per slot (30-minute slots; 1h uses 60-minute) |
| cone rings | M20 | 8 anchors × 3 terciles × W_g = 33·H → 24 rings ≤ 3,960 floats each at H = 120 (≈ 95,000 total; each array ≤ 100,000) | 3 sorted mirrors at k = H |
| coverage ring | M20 | 25·H/S origins (≈ 300) | — |
| pending probes | M21 | ≤ 182 (H = 60), ≤ 182 (H = 120, S_p = 10) | — |
| calibration blocks | M21 | B_max × 135 stats (B_max ≤ 250) ≤ 33,750 floats | §10.4 |
| Draw Score ring | M17 | 2 × 500 | — |
| ledgers | M23 | 64 open + 3 roles × 300 closed | — |
| marked-level set | M23 | 200 keys | FIFO |
| markers / outcome tags | M25 | 50 / 50 | FIFO |
| events | M14 | ≤ 200 | parsed once |
| log ring | M26 | 64 | Debug only |

Every array stays under the 100,000-element collection limit (`limitations.md` "Collections").

---

## 7. Typed numbers and evidence levels (APEX ∞ §1.3, §17; ledger Part 0)

### 7.1 Number types and their display grammar

| Type | Meaning | Format | Allowed words and signs | Where it may appear |
|---|---|---|---|---|
| K1 | feature or heuristic score | integer + "score", or categorical "a/b" | no "%"; never "probability" or "chance" | Detailed tooltips, Debug |
| K2 | rank | "DS n" (integer 0-100, a temporal percentile rank) or "rank r of N" | no "%"; the word "rank" is visible on the Classic label and in every tooltip | Clean, Classic, Detailed, Debug |
| K3 | uncalibrated or research-calibrated model estimate | decimal with "≈" and "est.", e.g. "reach ≈0.62 est.", plus its source | "model", "estimate", "not calibrated on this chart"; **never "%"** | Detailed and Debug tooltips only |
| K4 | calibrated probability for a registered outcome and horizon, on this chart, after the gate | "PoT 60b 64% ±6" | "%" allowed, always with "±" and the horizon | Clean target labels, Classic label line 2, Detailed |
| R | realised rate | "k/n" or "51% [40-62] · n 80" | "%" allowed, always with n and an interval | tooltips, status line, alerts, Debug |
| L1/L2 measurement | observation or arithmetic | number + unit: "1.8 ATR", "+48.00 pts", "CRR 0.03", "break-even 0.55" | no "%" (distance, CRR and break-even are not probabilities) | everywhere |

The rule a trader learns in one sentence: **"A % sign means either a calibrated probability (it always shows ±) or a past record (it always shows n). Anything else is a rank or a measurement."** This removes D3's "%" distance unit and prints break-even as a decimal.

### 7.2 Evidence levels

| Level | Meaning | APEX outputs |
|---|---|---|
| L1 | directly observed | OHLC, level prices, session clock, event times entered by the user |
| L2 | mathematically derived | ATR, lvr, distance in ATR, CRR/CRR′/CMR, R:R, break-even, cone quantiles, range coverage |
| L3 | objectively defined event | confirmed pivot, strict trade-through, close-rule BOS/CHoCH, FVG, reclaim within N closes, stop touch |
| L4 | model-derived interpretation | Draw Score, reach estimate, regime label, structure state, first-touch geometry, qualified marker state, FQS |
| L5 | discretionary hypothesis | **never displayed as fact.** The words "smart money", "institutional", "manipulation", "stop hunt", "inducement" (as intent), "absorption", "accumulation/distribution" are banned from every string (row 223) |

Every label, tooltip, alert message and data-window title carries its tag, e.g. `[L4 · K2]`, `[L2]`, `[R]`.

### 7.3 Enforcement in code

```pine
f_tag(int k, int lvl) => (k == NKR ? "R" : k == 0 ? "" : "K" + str.tostring(k)) + (k == 0 ? "" : "·") + "L" + str.tostring(lvl)
// The ONLY function that may emit a percent sign. It returns "" for K1-K3 and for L1/L2 measurements,
// so a fabricated percentage cannot render.
f_fmtProb(float p, int k, float hw) =>
    (k == NK4 or k == NKR) and not na(p) ? str.tostring(100 * p, "0") + "% ±" + str.tostring(100 * hw, "0") : ""
```

Lints run at every Phase 5 step (`apex/APEX_TESTS/phase5/lint_apex.sh`, created in BUILD_PLAN S0):
1. **L-PCT:** the character `%` appears in no string literal except inside `f_fmtProb` (and the R interval formatter it calls).
2. **L-WORDS:** none of the L5 words, nor "accuracy", "win rate", "edge" outside the R-verdict builder, "high probability" or "strong".
3. **L-LBI:** no `last_bar_index` and no `calc_bars_count` inside §13 (the engine) or in any `var` assignment.
4. **L-TIME:** `timenow`, `barstate.isrealtime`, `barstate.isnew` and `varip` appear only in the delayed-feed display helper and the `…Live` section.
5. **L-REQ:** every `request.*` sits in §08 at global scope; none uses `lookahead_off`; every requested expression is `[1]`-shifted (APX3/APX7).
6. **L-TAG:** every `label.new`, `table.cell` tooltip, `alert()` message builder and `plot()` title contains a tag token `[L` or `[K` or `[R]`.

### 7.4 Output → type map (spec §33 required outputs included)

| Output | Module | Type · level | Visible in |
|---|---|---|---|
| BUY / SELL marker | M23 | categorical "qualified state" · L4, carrying R records | Clean |
| Forward path (flat Expected Path) | M20 | L4 scenario statement ("no drift detected") | Clean |
| 80% cone bounds | M20 | L2 (this chart's empirical quantiles) | Clean |
| Range coverage | M20 | R · L2 | Detailed, tooltip |
| Target level, distance | M04, M17 | L1, L2 | Clean |
| Draw Score | M17 | K2 · L4 | Clean, Classic |
| Reach estimate | M17 + M21 | K3 · L4 → K4 · L4 after the gate | K3 Detailed; K4 Clean |
| First-touch geometry ("directional score", spec §33 internal) | M17/M18 | K3 · L4 | Detailed tooltip, Debug; **never on markers or alerts** |
| Structure state ("structural bias", spec §33) | M03/M18 | categorical · L4, "structure state, not a forecast" | Classic table, Detailed |
| Market regime | M16 | categorical · L4 + percentile L2 | Detailed |
| Buy-side / sell-side target ranking | M17 | K2 · L4 | Detailed (top 3), Debug (all) |
| Setup score (spec §33) | M23 | K1 categorical "checks passed a/6" | Debug |
| Forecast score (spec §33) | M20 | FQS, K1 · L4 | Detailed tooltip, Debug |
| Data-quality status | M01 | states · L1/L2 | chip (Clean only when not OK) |
| Model uncertainty | M20, M21 | cone status, K4 interval, n with every learned number | Clean/Detailed |
| Invalidation conditions | M22, M23 | stop price · L3; scenario rules | Clean while live, Detailed |
| CRR′, R:R, break-even, drag | M22 | L2 arithmetic | marker tooltip, Detailed chip |
| Marker record, placebo record | M23 | R | tooltip, alerts, Debug |

### 7.5 Feature registry and group scores (spec §22; compact form, full form in `APEX_FEATURE_REGISTRY.md`)

Only features that carry measured information, or feed a permission, a mandated display or a reason code, are registered. **Every directional weight is 0**, so the weighted directional composite is identically zero and is not computed.

| Group | Representative features (owner) | Directional weight | Level role (reach) | Permission role | Evidence |
|---|---|---|---|---|---|
| LIQUIDITY | d in ATR (M17); registry (M04) | 0 (destination ≠ direction; toward-nearest travel 49.4-53.0%, E3 H1b) | backbone: β1·ln d + β2·(ln d)² | draw check; stop geometry | E3 B.6-B.7; E15; E17 |
| VOLATILITY | lvr (M02); pct, tercile, Hys-B, shock (M09) | 0 | β3·lvr (RESEARCH cell only at launch) | EXPANDED / shock block | E3; E4; E1 §8; E17 B3 |
| SESSION | slot, THIN window, breaks, event windows (M12, M14) | 0 | gate clause (e′) only; clock term OFF | cost multiplier, break cost, events | E3 B.6 + R10; E8 (VC); E12 C3/C5 |
| STRUCTURE | s_str, protected refs (M03) | 0 | none | stop geometry; Classic table | E7 (state 2.1-3.7 pp below drift baseline) |
| HTF | s_k, q_k, A_c (M13, M18) | 0 (λ = 0) | none | BALANCED abstention at A_c = −1 [P-E11] | E11 §9.2 |
| TREND / MOMENTUM | ER20 state (M08) | 0 | none | none | E9 (0/38; 2.6 effective dimensions) |
| VOLUME | wV, RVOL, THIN (M10) | 0 | none | gates volume readouts only [P-E10] | E10 (Q1-Q4 null) |
| AUCTION | VA/POC estimate (M11, OFF) | 0 | none | none | E10 Q3 |
| INTERMARKET | events (M14); reference (OFF) | 0 | sister-swept +0.05 logit OFF [P-E11] | events | E11 C2; E12 C5 |
| SETUP | tags (M19) | 0 | none | none | E16 (0/59) |

Missing data: a gate whose input is not VALID evaluates to NOT-PASSED with that input's reason; a display shows "n/a: <reason>" and never a number; no `na` is replaced by a value that creates confidence (spec §22.3). The one tested imputation (slot ratio 1.0 while a slot has < 5 occurrences, E4) keeps pct_ds in WARMUP until the slots are warm.

---

## 8. Liquidity, ranking and the Draw Score (M04-M07, M17)

### 8.1 Candidate set

- **Sources** (availability switches; type carries weight 0, E3 H5/H6, E8 VC):
  - chart swings p = 5 and internal p = 3 (labels only for p = 3);
  - HTF/STF swings from the R1/R2 tuples;
  - PDH/PDL, PWH/PWL, PMH/PML (R4-R6);
  - session H/L (Asia, London, NY AM, NY PM in their home IANA zones);
  - EQH/EQL regions;
  - range edges;
  - chart and HTF FVG edges;
  - OPTIONAL-OFF: OR15/30, order blocks, breakers (RESEARCH: v2 rule reproduces 11-24% of template breakers), opening gaps.
- **Distance** d = abs(P − C_t)/A_t in chart-TF ATR14 (never the blended unit inside E3 coefficients; C-22).
- **Ranking band:** Active candidates with 0.25 ≤ d ≤ 6 (E3 candidate domain). Ejection beyond 15·`atrE` is a resource rule. v2's `maxATR` 10 and the `minDistATR` taper are removed.

### 8.2 The prior hierarchy (C-03 resolution)

For candidate i at bar t and horizon H:

```
cell(𝒞, 𝒢, H) = RESEARCH  if 𝒞 ∈ {EQIDX, ENERGY} and chart TF ≤ 15 min and H = 60 and lvr is valid
               = NONE      otherwise                                   (no cell is VALIDATED at launch)

RESEARCH:  η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr,   d̃ = clamp(d, 0.25, 6),   p_prior = 1/(1 + e^(−η))   (E3 B.7 5m-like, side term 0)
NONE:      p_prior = p₀(d, H) = 2·Φ(−d / (0.625·√H))                                                                          (E4 §6.3; regime-blind)
```

- **Asset class 𝒞** from `syminfo`: EQIDX = futures roots {ES, MES, NQ, MNQ, YM, MYM, RTY, M2K}; ENERGY = {CL, MCL}; METALS = {GC, MGC, SI}; CRYPTO = `syminfo.type == "crypto"`; OTHER = everything else.
- **The RESEARCH curve** is monotone decreasing on [0.25, 6]: its turning point d* = exp(−β1/(2β2)) = 0.05 ATR (D2, recomputed). Its leave-one-instrument-out level was within ±4.3 pp on 6 of 6 held-out instruments (ECE 0.02-0.05; E3 B.7). It is a K3 "research-calibrated on CME index/energy futures 5m, 2025-26" estimate, never K4 by itself (C-05).
- **Not used at launch:**
  - The 1h-like curve. It is ≈ 78% BTC rows, and leave-one-out under-predicts CME 1h by 6.6-10.5 pp. The CME 1h lvr weight is "not established" (E3 R10.2 #2).
  - Any curve at H ≠ 60. Never rescale by √H: a 5-bar surface used at 60 bars under-predicts by 42-45 pp (E17 B2).
- **Adding a cell later** (VALIDATED, or more RESEARCH cells, e.g. per-H tables from E17 [P-E17]) goes only through the export protocol: logistic MLE with date-clustered SEs on the data lab, then on leave-one-instrument-out **and** a fresh period:
  - abs(CITL) ≤ 0.03, slope ∈ [0.8, 1.2], ECE ≤ 0.05;
  - per instrument, abs(CITL) ≤ 0.05;
  - block-CI BSS > 0;
  - d* < 0.25.

  SHA-256 of the data and code goes into `APEX_CHANGELOG.md` (D2 §5.1). This is an offline data task (BUILD_PLAN S10 builds the table structure; the exports are a Phase 6 task) and never blocks Phase 5.
- **OE50 is ON for every cell at launch**, because every cell is NONE or RESEARCH (§10.3). K4 comes only from the chart's own gate.
- **Never displayed:** v2's analytic PoT with σ50 and drift (calibration slope 0.51-0.73; in range on 0 of 12 datasets, E15 D3.1).

### 8.3 Ranking, leading destination and Approaching (frozen inputs only)

- **Within-side rank (K2):** Active candidates in the band, ordered by `pPrior` descending. lvr is common to all candidates at a bar and the curve is monotone, so this is the distance order: nearest first (E3 B.6). Rank 1 = the side's **best target** T_σ.
- **Display stability:** a challenger replaces the incumbent after leading for 2 confirmed bars in BALANCED (1 in FAST), or immediately when the incumbent dies (row 154; v2 L2204-2211 minus the killzone multiplier).
- **Leading destination:** side σ leads when T_σ exists and either the other side has no in-band target or pPrior(T_σ) > pPrior(T_−σ) + 1e-6. Equal priors mean no leading side. With the same curve on both sides this is the nearer target in ATR. It is described as "the nearer liquidity is above/below", never as a forecast: toward-nearest *travel* is 49.4-53.0% (E3 H1b), and the nearer level wins the first-touch race 66-70%, within 2 pp of geometry (E8 P1c; E3 H1a).
- **Approaching (derived state 5):** `pPrior(T, H) ≥ 0.5`. Under lvr warm-up the fallback is d ≤ 0.33·H^0.57. The forms agree: at H = 60 the RESEARCH curve crosses 0.5 at 3.40 ATR, p₀ at 3.27 ATR, and E6's d50 is 3.40 ATR.
- **No learned state enters selection** (principle 10). This fixes D1's ranking on OE50-shifted values and D3's approaching clause switching to K4.

### 8.4 The Draw Score (K2 · L4)

```
η*_σ,t = logit pPrior(T_σ) at bar t                       (best target per side, frozen prior)
𝓡     = ring of η*_{+1,u}, η*_{−1,u} for the last 500 confirmed bars after warm-up (≤ 1,000 values)
DS_σ   = round(100 · #{x ∈ 𝓡 : x ≤ η*_σ,t} / #𝓡)           "DS —, ranking warms up" while #𝓡 < 100
```

- **Meaning:** "this target is easier to reach within H bars (by distance and volatility regime) than DS of every 100 leading targets this chart showed over the last 500 bars". It is an order statistic, not an outcome frequency: a near target in a quiet regime can read DS 95 while its K3 estimate is ≈0.85.
- **Keyed per prior source:** values enter the ring only after warm-up (bar ≥ 513), when the source is fixed for the run. A change of H, asset class or TF recomputes the chart and empties the ring, so one ring never mixes θ-based and p₀-based logits.
- **Rejected alternative:** "Draw #r of N" (D1) always reads "#1" for the leading target, so it carries no information.
- **Cost:** the ECDF is computed on the last bar and at marker creation only (O(1,000)).

### 8.5 First-touch geometry and ETA (K3, Detailed/Debug only)

- **Zero-drift two-barrier race** for the best targets at distances a (up) and b (down), per-bar sd σ1 = 0.625 ATR (E4 R4), using v2 `f_raceH` with μ = 0:
  - Π(a, b; H) = probability of hitting +a before −b within H;
  - P↑ = Π(a, b)/(Π(a, b) + Π(b, a));
  - N = 1 − Π(a, b) − Π(b, a), "neither within H".
- **Display:** "▲ first ≈0.64 est. (distance race, zero drift); neither within 60 bars ≈0.22".
- **Never** on markers, never in alerts, never called "directional score" in the UI, never K4 in v1 (no race gate is built). E17 D.2 forbids first-passage numbers as win or direction probabilities: as a win probability, BSS −0.30 to −0.39 at H = 5.
- **ETA50** = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d, H′) ≥ 0.5}, else "> 120 bars". Labelled "model, unconditional". It replaces v2's survivor-biased ETA|hit (row 157).
- **Cost:** computed on the last bar only (≤ 400 series terms × 2).

---

## 9. Forecast and uncertainty (M20; E1 §11; E17 B1-B4, D.4-D.7)

### 9.1 The one path

- **Expected Path P^E_t(k) = C_t for k = 0…H**, exactly the last confirmed close. It is the zero-drift forecast and the only path that is scored (E1: 0 of 99 pre-registered tests beat it; regression, momentum, target-bent and state-drift paths are worse; E17 D.4 agrees at every horizon).
- **It is not the rolling q50.** E1 §8.1 shows the trailing q50 carried the development-period rally (CME 1h q50 exceedance 0.41-0.43 at k = 120), so a q50 line could slope while its label denies drift. This fixes D1 §12.4 and D3 §3.3.2.
- **Drawn** as one polyline, `xloc.bar_index`, from the last confirmed bar to x0 + H, dotted:
  - grey #8A8F98, width 2, when no scenario is live;
  - the marker colour, width 3, while a scenario is LIVE (§12.6).
- **Path-end label** (always visible, small, muted): "no-drift scenario · not a forecast". Its tooltip: "Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) · colour = live qualified state, not a predicted direction [L4]".
- **Not built in v1:** the sloped "scenario bridge" (D2 §7.2, D3 §3.3.7). Its slope encodes no measured information. It overshoots typical targets (M_{H,g} ≈ 3.2-3.6 ATR at H = 60 against targets of 1.6-2.4 ATR). It would sit on a class with negative tested expectancy (E2 C3 −0.086 R; E17 T6 net < 0 in 32/32). It is reopened only if the user asks after seeing the product (falsifier W2, §23).

**Spec §23.1 compliance:**
- it begins at the current relevant price (the last confirmed close);
- it extends a configurable distance (H);
- direction is identified by colour only while a qualified state is live, and stated as descriptive (C-31);
- it is visually prominent through its width and the cone;
- no zigzags; no separate projections;
- its update schedule is declared (every confirmed bar; rebuilt only when its signature changes);
- it is visibly invalidated (§9.5);
- default H 60, range 20-120;
- uncertainty is optional (cone toggle, ON by default);
- there is no fake target line.

### 9.2 The U3 cone

- **Anchors** K = {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, de-duplicated.
- **Rings** R_{k,g} for each anchor k and tercile g ∈ {0, 1, 2}, capacity W_g = 33·H (E1 §11.4):
  - On every confirmed bar and each k: s = t − k. Skip if A_s ≤ 0 or na, if g_s is na, or if a GAP/HOLE lies in (s, t]. Otherwise append z = (C_t − C_s)/A_s to R_{k,g_s}.
  - The values come from `close[k]`, `atr14[k]`, `g[k]`, so no origin queue is needed (E14 P2).
  - The ring grows by push up to W_g and then overwrites cyclically, with no na pre-fill.
- **Tercile** g = the percentile rank of A/C over the trailing 500 bars, cut at 1/3 and 2/3.
- **Quantiles** q10/q50/q90 use the Hazen estimator:
  - for k = H, an incrementally maintained sorted mirror per tercile gives O(1) quantiles every bar, feeding the coverage check, M_{H,g} and EM_H;
  - the other anchors are sorted once on the last bar (O(W log W) each).
- **Interpolation** between anchors is linear in √k: Q̃_k = Q̂_{k_a} + (Q̂_{k_b} − Q̂_{k_a})·(√k − √k_a)/(√k_b − √k_a). It is **NOT RUN in E1**; the exploratory check is within 0.6 pp (H = 60) and 1.0 pp (H = 120) (A12 R8-I); Phase 6 P6-F1.
- **Drawn cone:** lower(k) = C_t + A_t·Q̃_{k,g_t}(0.10), upper(k) = C_t + A_t·Q̃_{k,g_t}(0.90), as one closed polyline (upper k = 0…H, then lower k = H…0), fill at 90% transparency in the path colour, no outline. It is re-anchored every confirmed bar and is never a frozen fan (E17 B3: −10 to −25 pp coverage if frozen).
- **Status** (§6.3):
  - NORMAL: solid fill;
  - PROVISIONAL: dashed outline, labelled "range provisional (n_eff 14)" (expected coverage ≈ 0.74-0.80, E1 §11.5);
  - NONE: no band, "not enough history for a range (needs N more bars)";
  - U0: "not regime-adjusted".
- **Wording:** "80% of closes H bars ahead fell inside this range". Never "the path stays inside": only 17-59% of paths stay inside throughout (E17 D.5).
- **History needed in the current tercile** (≈ 75·H + 500 + H bars for NORMAL; ≈ 30·H + 500 + H for PROVISIONAL):

| H | 20 | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|---|
| NORMAL (n_eff ≥ 25) | ≈ 2,100 | ≈ 3,500 | ≈ 5,100 | ≈ 6,600 | ≈ 8,100 | ≈ 9,600 |
| PROVISIONAL (n_eff ≥ 10) | ≈ 1,100 | ≈ 1,700 | ≈ 2,400 | ≈ 3,000 | ≈ 3,600 | ≈ 4,200 |

### 9.3 Magnitude, self-check and Forecast Quality

- **M_{H,g}** = median abs(z) of R_{H,g}. **EM_H** = A_t·M_{H,g_t}. While the k = H ring has n_eff < 10, EM_H falls back to A_t·0.4216·√H, labelled "model" (the zero-drift median abs move with σ1 = 0.625). EM_H feeds CMR and the horizon cost check (§11). It replaces E12's per-hour EM_H, so one distribution serves both (D2 D-12).
- **Live coverage self-check** (R · L2):
  - Origins every S = max(1, round(H/12)) bars, keyed on τ: freeze (q10, q90) at k = H for g_t.
  - At t + H, score cover = 1{q10 ≤ z ≤ q90}, below and above.
  - Ring of the last 25·H/S origins (≈ 25 independent horizons). ĉ overall and per tercile, with a Wilson interval on n_eff = count·S/H.
  - Detailed shows "range check: 77% inside the 80% band (last 25 horizons)" once n_eff ≥ 25, else "range check: calibrating".
- **FQS** (spec "Forecast score", K1, Debug and tooltip): FQS = 100·Q_n·Q_cov·Q_data·Q_reg, where
  - Q_n = min(1, n_eff/25);
  - Q_cov = max(0, 1 − abs(ĉ_s − 0.80)/0.10) with ĉ_s = (n_eff·ĉ + 25·0.80)/(n_eff + 25);
  - Q_data = 1 − the share of the last H bars with an integrity flag;
  - Q_reg = 1 if the tercile is unchanged for ≥ H/6 bars, else 0.8.

  It never uses directional or MTF agreement (C-29).

### 9.4 Horizon identity

Every ring, prior cell, gate, record and Draw Score ring is keyed by the selected H. Changing H makes Pine recompute from history, so no state crosses horizons (E17 D.1; P3 of D2).

### 9.5 Scenario display lifecycle and visible invalidation (C-09; E17 B3, D.7 [P-E17])

A scenario exists only while a marker's record is LIVE. Its defining condition is its boundary I.

| Event on a confirmed bar | What the trader sees |
|---|---|
| marker emitted | marker; path and cone in the marker colour; target line solid; invalidation line "INVALIDATION 21,346.25 · 2.1 ATR"; status "▲ BUY STATE · not an edge" |
| stop touched (low ≤ I for BUY; a gap through I counts) | "✕" tag at I at this bar; path grey **dashed** for ⌈H/6⌉ bars; status "✕ BUY state invalidated at 21,346.25"; plan lines removed |
| target traded through by one tick | "✓" tag at T at this bar; path grey; target label "PDH ✓ swept" for 3 bars |
| H bars elapsed | "EXP" tag at the close; path grey |
| an opposite marker emits | "↺" tag; the new scenario takes over the display; the old ledger record keeps resolving under O7 |
| structure break, opposing sweep with displacement, shock, regime change (I1-I4) | **no withdrawal**: a reason code only. On TEST none carries information beyond geometry (O1 0/16 at H = 60; O2 0/48; E17 B3), and the cone re-anchors anyway |

---

## 10. Calibration (M21): from K3 to K4

### 10.1 Outcome registry (the only events any probability may refer to)

| ID | Event, decided at the close of t | Resolution | Hit rule | Used by |
|---|---|---|---|---|
| O1 | the displayed best target T is traded through within H | at t + H, cohort-delayed | strict trade-through: high > T (BSL) / low < T (SSL) on the tick grid; equality is not a hit (E3 A.0) | Clean/Classic K4 label |
| O5 | every probed candidate is traded through within H | at t + H | as O1 | OE50 and the gate |
| O2a | the up target is touched before the down target, given decided within H | first barrier or t + H | symmetric strict trade-through | first-touch geometry (K3 only in v1) |
| O6 | the close at t + k lies inside [q10, q90] | at t + k | — | cone self-check |
| O7 | the marker as a trade (net R) | target, stop or time | §12.8 | marker, mirror and placebo ledgers |

### 10.2 Probes (issue and O(1) resolution)

- **Stride** S_p = max(1, round(H/12)) (5 bars at H = 60, 10 at H = 120). A bar issues probes when τ mod S_p = 0, with τ = floor(`time`/tf_ms), never `bar_index`.
- **Buckets** b = 1…7 with edges {0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6} ATR. These are E4's edges with the first moved from 0.30 to 0.25 to cover the candidate domain.
- **Issue:** at most one probe per side per bucket, the nearest Active candidate in that bucket, so ≤ 14 per issue bar. The probe freezes (side, b, key, P, d, `pDisp` at issue, `pPrior`, τ₀, tercile g, session bucket s, role). Role 1 = that side's best target, which is always the nearest candidate in the lowest occupied bucket and therefore always probed.
- **Resolution** at exactly τ₀ + H bars later (counted in bars since issue), even after an early hit (E4 BB50c): y = 1{`ta.highest(high, H)` > P} for BSL or 1{`ta.lowest(low, H)` < P} for SSL. On that bar the built-in covers exactly (t₀, t₀ + H], so resolution is O(1) with no per-bar tracking (D2 §5.3).
- **Pending queue** ≤ 14·(⌈H/S_p⌉ + 1) = 182 at H = 60.
- No probes are issued before warm-up (bar ≥ 513), so one run never mixes prior sources.

### 10.3 OE50 level learner, with a monotone projection

Over the sliding window 𝒲, for each bucket b:

```
n_b, K_b = Σ y, E_b = Σ p_prior        (sums from the block ring, §10.4)
shift_b  = (K_b − E_b) / (50 + n_b)    (m = 50; E4 §5.4, §6.3)
p_disp   = clamp(p_prior + shift_{b(i)}, 0.01, 0.99)
```

- **Monotone projection** (D2 D-15, untested): evaluate p_disp at the 7 bucket midpoints and apply pool-adjacent-violators so the values never increase with distance; re-derive the shifts. This is a structural display constraint (a farther target never shows a higher value than a nearer one), not an isotonic recalibration: no map from p to y is fitted.
- **ON for every cell at launch** (all are NONE or RESEARCH). For a future VALIDATED cell it is ON only after the drift audit fires: on CME with a good prior the shift costs 0.3-1.3% log loss (E4 R4 #4).
- **Drift audit** (D1 Q7, now operational):
  - S₀ = Σ(y − p_prior) over 𝒲, with block variance V₀;
  - it fires when the confidence sequence of §10.5 on S₀ excludes 0 (abs(S₀)/n − u(V₀)/n > 0);
  - it clears when abs(S₀)/n < 0.01 (a product parameter);
  - in v1 it is a Debug readout, because OE50 is ON anyway.
- **Excluded learners:** online isotonic and 10-bin recalibration (worse than the prior in 48/48, E4 R4), Beta, temperature, SGD, naive-Bayes lifts, `f_calMult`, `f_raceAdj`, gated online Platt (the Phase 6 challenger only, C-06).

### 10.4 The bounded window as a block ring (replaces D1's 600-per-bucket rings and D2's 84,000-record window)

- **Blocks** are keyed by issue time: block index = floor(τ₀ / W_blk), with W_blk = max(2H, min(max(4H, barsPerDay), W_cal/25)) bars.
- **Each block stores ≈ 142 additive sufficient statistics** in a flat array:
  - n, k, S = Σ(y − p_disp), SV = Σ p_disp(1 − p_disp) (4);
  - per bucket: n_b, K_b, E_b (21);
  - per tercile: n, S, SV (9);
  - per session bucket {Asia, London, NY, other}: n, S, SV (12);
  - role-1 subset: n, S, SV (3);
  - 20 logit bins × (n, k, Σ logit) for the slope (60);
  - 10 fixed-width probability bins × (n, Σy, Σp) for the ECE readout (30);
  - distinct issue bars (1);
  - prior-only S₀, SV₀ for the drift audit (2).
- **The window 𝒲** = the closed blocks whose span lies in the last W_cal bars, plus the open blocks. Evicting a block subtracts nothing: sums are recomputed over the ring on resolution bars, O(B·10).
- **Ring capacity** B_max = ceil(W_cal / W_blk) + 2 ≤ 252 blocks (worst case H = 20 on a 1h chart) → ≤ 36,000 floats.
- **Why blocks:** the gate needs only additive statistics and a between-block variance, so no per-record storage is required. Two charts with ≥ W_cal + H + 513 bars loaded hold identical blocks (principle 6), which removes E14 E.3's start-point divergence.
- **Window size from clause (c)'s arithmetic:**
  - Calibrated displays with p(1 − p) ≈ 0.21 need n ≥ 790 / 5,180 / 8,950 resolved records at deff = 1 / 5 / 8 (D2 §5.5, re-checked here: at n = 5,180, deff 5, u/n = 0.0500).
  - With ≈ 7 occupied buckets per issue bar (a design assumption that Phase 6 measures), 8,950 records need ≈ 1,280 issue bars, so W_cal ≥ 1,280·S_p.
  - **W_cal = max(10,000, 1,300·S_p) bars** (10,000 for H ≤ 92, 10,400 at H = 100, 13,000 at H = 120). The input range is 5,000-20,000.
  - On shorter charts the window is all available bars, and every learned number prints its n.

### 10.5 The K3 → K4 gate (per outcome O5/O1 and per H; C-04, re-derived)

Statistics over 𝒲, on the **frozen displayed values** p̂ = p_disp at issue:
- n records, k = Σy, S = Σ(y − p̂);
- G closed blocks, E_g and N_g per block, ē = S/n;
- V = G/(G − 1)·Σ_g (E_g − N_g·ē)²;
- deff = V / Σ p̂(1 − p̂);
- u(v) = √((v + ρ)·ln((v + ρ)/(ρ·α²))) with ρ = 10, α = 0.05: the normal-mixture confidence sequence (Howard et al. 2021, via A13 §3.17).

**K4 switches ON** (in this chart, for O5/O1, at this H) only when **all** hold:
- **(a) Sample:** k/deff ≥ 100 and (n − k)/deff ≥ 100; G ≥ 20 closed blocks; resolved span ≥ 1,000 bars; ≥ 500 distinct issue bars (A13 (a); E4 §6.4 counted in bars).
- **(b) Frozen:** the graded number is the bar-close displayed value, uncapped.
- **(c) Calibration in the large, as an equivalence:** abs(S)/n + u(V)/n ≤ 0.05.
- **(d) Weak calibration:** slope b̂ ∈ [0.8, 1.25] from a logistic fit of y on logit p̂ over the 20 logit bins, refreshed every 50 bars (a point estimate, not anytime-valid; A13 R10).
- **(e) No proven volatility-tercile bias** for the current tercile: not (abs(CITL_g) − u(V_g)/n_g > 0.05).
- **(e′) No proven session bias** on charts ≤ 1h, for the current session bucket, by the same rule. This guards K4 against the time-of-day level effect, the only E3 secondary effect that survives every R10 correction (5m ΔBrier +55.7e-4), without adding an untested model term (the clock term stays OFF: E15 D3.3 "not deployable").
- **(f) The selected targets are not proven miscalibrated:** once N_sel/deff ≥ 30, not (abs(CITL_sel) − u(V_sel)/N_sel > 0.05).
- **(g) The displayed target's bucket is supported:** n_b/deff ≥ 150 (E4 §6.4; overall deff, a flagged simplification).

**K4 switches OFF** when (c) fails at 0.06, when b̂ ∉ [0.75, 1.33], or when (a), (e), (e′) or (f) fails. The hysteresis is untested (A13); Phase 6 P6-P1 measures it.

**No ECE veto in v1** (declared deviation A-6, §20):
- A fixed "ECE ≤ 6 pp" veto would reject a perfectly calibrated display under grid-like probing about half the time: E4 R10 shows a median ECE of 5.5-8.7 pp at 1,000 outcomes for a perfect forecast.
- D2's floor-subtracted version is near-vacuous: at n = 1,000 and deff 5 the floor is 7.6 pp, and it fires only near 9-10 pp of true miscalibration.
- ECE is therefore a Debug **readout**, with its expected noise floor printed beside it. It is shown only with ≥ 2,000 resolved records over ≥ 1,000 bars (E4 §6.4).
- A debiased ECE veto is pre-registered as P6-P1b and is adopted only if its simulated false-veto rate on calibrated streams is ≤ 2% and it lowers the false-label rate on miscalibrated streams.

**Interval next to a K4 number:** max(5 pp, 1.96·√(deff·p(1 − p)/n_b)). It is never narrower than the gate's certified tolerance.

**What availability to expect:** clause (c) alone needs the n above, and with a true CITL of 2 pp, 2,400 / 15,650 / 26,950. K4 is therefore reachable on long, well-calibrated charts, and a 2 pp bias keeps "Draw Score" on screen for a long time: the gate is doing its job. Phase 6 P6-P1 measures availability and the false-label rate of exactly this implementation.

### 10.6 What M21 never does

It never re-ranks targets. It never learns a direction or a feature lift (C-14). It never prints "%" before K4. It never reuses one H's table or gate at another H. It never counts probes as independent. It never gates the race (O2a) in v1.

---

## 11. Risk assessment and tradeability (M22; E12 C1-C5 + R10, VC)

### 11.1 Inputs per side σ at the decision bar t

- **Entry reference** C_t. **Target** T_σ (§8.3), D = abs(T_σ − C_t).
- **Structural stop** I = the nearest opposite-side Active pool (pool sources only; FVG zones excluded) with 0.5 ≤ b ≤ 8 ATR, where b = abs(C_t − I)/A_t. If the nearest opposite pool is inside 0.5 ATR, the next one is used and the tooltip says so.
  - This is E17 A3's nearest-pool geometry [P-E17] with A12 §3.14's 0.5-ATR floor: a 1-ATR touch within 60 bars has p ≈ 0.84.
  - With no qualifying pool, the state is INCOMPLETE ("no structural stop"). v2's 1.5-ATR fallback stop is removed (D1 D-8; prohibition 17).
  - S = abs(C_t − I).
- **Cost** c (round trip, price units). c_ticks = s_RT·m + 2·ε·m + 2·F/TV, with m = 1.5 in THIN_WINDOW (CME 16:00-18:00 ET), else 1.0. Percent-fee symbols use c = C·bp/10⁴.
  - **Presets by `syminfo.root`**, labelled ESTIMATED, BASE round trip in ticks: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60. Crypto: 12.5 bp. Scenarios LOW / BASE / STRESS follow E12 C3.
  - Any other symbol is INCOMPLETE until the user enters Manual costs.

### 11.2 Ratios

```
CRR      = c / S                                     the gate under risk-based sizing (default)
N(k)     = 1 − Π(a, b; k) − Π(b, a; k)               zero-drift survival: P(neither T nor I reached k bars after entry), a = D/A, b = S/A, σ1 = 0.625
g_j      = P_thr,j · E[excess_j]  in R               E12 C5 defaults: daily halt 0.02·1R = 0.02 R; weekend or holiday 0.15·1.5R = 0.225 R; RTH-only overnight 0.33·1R = 0.33 R
CRR′     = CRR + Σ_{breaks j in (t, t+H]} N(k_j)·g_j  survival-weighted break cost (k_j = bars from entry to break j; terms with N < 0.005 dropped; ≤ 3 terms)
drag_R   = −CRR′ / (1 + CRR′)                         zero-edge expected net R per trade
CMR      = c / EM_H                                   the gate under fixed-contract sizing (OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135; C-28)
CMR_H    = c / EM_H at the selected H                 horizon usability: "H too short for costs" when > 0.10 (E17 A7 (c), computed live)
RR_gross = D / S;   RR_net = (D − c)/(S + c)
BE       = (1 + CRR)/(1 + D/S) = 1/(1 + RR_net)       break-even hit rate (E12), printed as a decimal
L_real   = 1R + CRR + Σ N(k_j)·g_j                    expected worst-case loss readout
```

- **Why survival weighting.** E12 R10 states the gap and event rates **per position held**. A blanket "scheduled break inside the horizon → MARGINAL" (ledger 3.12, D1, D3) blocks every CME 1h marker at H ≥ 23 bars, because every such horizon crosses the daily halt, and ≈ 65% of 15m bars too. D2's unweighted sum over-counts breaks the position never reaches.
- **Example** (computed here): with a = b = 2 ATR, a position survives 24 bars with probability ≈ 0.07. A 1h daily halt then adds ≈ 0.01 R on average, while a weekend six bars after a Friday entry adds ≈ 0.13 R (POOR).
- **Status:** an untested design amendment; Phase 6 P6-B1 checks it against E12's realised gap losses.
- **Worked break-even example** (D3's was double-counted): CRR = 0.03, RR_net = 0.81 → D/S = 0.81·1.03 + 0.03 = 0.864 → BE = 1.03/1.864 = 0.553.
- **Cost of the survival term:** it is computed only when every earlier check has passed (§12.3 order), with ≤ 3 breaks × 2 series of ≤ 400 terms.

### 11.3 Tradeability state per side (worst reason wins; recomputed every confirmed bar)

1. **INCOMPLETE:** no cost model → "n/a: enter costs".
2. **POOR:** a tier-A event window [e − pre, e + 15 min] overlaps the decision bar or the entry bar (FAST: t + 1; BALANCED: checked at t for t + 1, and at emission for t + 2). The entry bar's interval is [`time_close`, `time_close` + tf) of the preceding bar; across a session gap this is approximate, and flagged.
3. **POOR:** CRR′ ≥ 0.10 (fixed contracts: CMR ≥ 0.135).
4. **INCOMPLETE:** no structural stop in [0.5, 8] ATR.
5. **MARGINAL** on any of:
   - 0.05 ≤ CRR′ < 0.10 (fixed: 0.07 ≤ CMR < 0.135);
   - a tier-B window on the decision or entry bar;
   - the remainder of a tier-A window;
   - a registered event inside (t, t + H];
   - CMR_H > 0.10.
6. **OK:** CRR′ < 0.05 (fixed: CMR < 0.07) and none of the above.

**Event windows** are a manual `input.text_area` (one line per event, "YYYY-MM-DD HH:MM T", America/New_York, tier A or B; FOMC flagged A-FOMC), **empty by default** and never pre-filled (C-25).
- A-FOMC: pre 5 / post 120 min. A (NFP, CPI, tier-1): pre 5 / post 45. B: pre 2 / post 15 (MARGINAL only).
- An empty or stale list means "event risk unknown": it is disclosed on every marker, alert and chip, and **does not block** (user question Q3, §22.1).

Good tradeability never raises any score. Under user decision 1, markers require OK in **both** modes (D2 D-7). The ledger's "FAST keeps POOR with a warning" (C-21) and D3's FAST-accepts-MARGINAL are overridden.

---

## 12. The signal pipeline (M23; spec §19.1, 8 stages)

### 12.1 Stages

| # | Spec stage | APEX implementation | Module | Evidence |
|---|---|---|---|---|
| 1 | Context eligibility | **Q** data checks; **V** volatility not EXPANDED/WARMUP, no shock within ⌈H/4⌉, cone available; horizon usable (CMR_H ≤ 0.10) | M01, M09, M16, M20, M22 | rows 11-19; E4 §6.1; E17 B3; E1 §11.5 |
| 2 | Directional hypothesis | the **leading destination** side s (nearer liquidity in ATR). Described, never forecast | M17, M18 | E3 H1a/H1b; E8 P1c |
| 3 | Setup identification | "liquidity destination approach" (the spec §19 "buy-side / sell-side target approach"): T_s Active in 0.25-6 ATR, outside origin lockout, Approaching (`pPrior ≥ 0.5`); a structural stop I at 0.5-8 ATR | M17, M22, M19 (tag) | E3; E6 d50; A12 §3.14; E17 A3 |
| 4 | Trigger | the first confirmed bar at which (s, key(T_s)) passes stages 1-3, the cost check C (tradeability OK) and the persistence rules | M22, M23 | E12; E16 B.8 |
| 5 | Confirmation | FAST: none. BALANCED: E16 A.6 at t + 1, plus A_c ≠ −1 [P-E11] | M23 | E16 A.6, B.7 |
| 6 | Emission | marker at the emission bar; trade, mirror and scenario records opened; bundled alert | M23, M24, M25 | E14 P5 |
| 7 | Invalidation | stop touched → INVALIDATED; 1-tick target trade-through → TARGET; time → EXPIRED; opposite marker → REPLACED (display) | M23 | E17 T6 conventions; C-09 [P-E17] |
| 8 | Outcome tracking | O7 marker ledger, mirror and placebo ledgers, outcome tags, three-way verdict | M23, M25, M26 | E17 T6; A13 §3.17 |

### 12.2 The qualified state Q_s,t (all must hold; none adds evidence)

| Check | Condition | Reason it exists (none is an edge claim) |
|---|---|---|
| **Q · Data** | `dataOK`; `chart.is_standard`; bar ≥ 513 with Ā and the percentile valid; no GAP/HOLE/roll flag in (t − H, t]; cost model not INCOMPLETE | every displayed number must be computable honestly (spec §22.3). **No delayed-feed gate:** `timenow` exists only in realtime, so a gate on it would make live markers differ from historical ones (spec §26.1; D1 D-1 = D3 D-T4). A delayed feed is a chip warning and an alert suffix |
| **V · Volatility** | Hys-B ∉ {EXPANDED, WARMUP}; no TR ≥ 3·A[1] within the last ⌈H/4⌉ bars; cone status NORMAL or PROVISIONAL (default; NORMAL-only is an input) | the reach level is worst-calibrated in expansion (E4 §6.2); cones under-cover after shocks for about H/4 bars (E17 B3); the range must be honestly showable |
| **C · Horizon** | CMR_H ≤ 0.10 | below this the round trip exceeds 10% of the typical H-bar move (E17 A7 (c), B4) |
| **D · Draw** | T_s exists, Active, 0.25 ≤ a ≤ 6, outside origin lockout; s is the leading destination; T_s is Approaching (`pPrior(T_s, H) ≥ 0.5`); a structural stop with 0.5 ≤ b ≤ 8 exists | E3 candidate band; user decision 1 ("the liquidity draw lines up"); E6 d50; A12 §3.14. **No race threshold:** D2's race ≥ 0.60 has no basis and selects R:R ≤ ≈0.67 by construction |
| **C · Cost** | tradeability(s) = OK (§11.3): CRR′ < 0.05, no tier-A window on the decision or entry bar, no tier-B window, no registered event inside the horizon | user decision 1 binds in **both** modes |

**Persistence (spec §19.2; E16 B.8: transition-defined signals need almost no cooldown):**
- **one marker per (side, level key)**, the main rarity rule;
- at least 6 confirmed bars since the last marker on that side, in both modes;
- no new marker on a side while that side's scenario is LIVE.

**Emission rule:** a marker fires on the first confirmed bar at which (s, key(T_s)) satisfies Q_s,t and every persistence rule; the key then joins the marked set (200 keys, FIFO). This is the transition into the "qualified and permitted" state for that level. It is deterministic and reload-stable.

### 12.3 Evaluation order and the abstention reason codes

The checks run in this order. The first failing one, for the leading side, is the NEUTRAL reason shown on the status line. Every check is also kept for the Detailed gate chip and the Debug dashboard. Expensive terms (CRR′ survival, DS percentile) are computed only when every earlier check passed.

| Code | Status-line text (line 2) | Tooltip | Check |
|---|---|---|---|
| N0 | warming up 412/513 | volatility percentile, ATR100 or session slots still warming | Q |
| N1 | non-standard chart | Heikin Ashi, Renko and similar change OHLC; markers and ledgers are off | Q |
| N2 | costs unknown: enter costs | no preset for this symbol; Settings → Costs | Q |
| N3 | data gap in horizon | a gap-through, roll or > 4 h hole lies inside the horizon | Q |
| N4 | event: FOMC +38 min (A) | inside a tier-A window on the decision or entry bar; release-minute ranges were 3.7× normal (E12) | C |
| N5 | volatility expanded (pct 91) | reach estimates are least reliable here (E4) | V |
| N6 | shock 7 bars ago | ranges under-cover for about H/4 bars after a ≥ 3 ATR bar (E17) | V |
| N7 | not enough history for a range (needs 1,240 more bars) | n_eff below the requirement in the current tercile | V |
| N8 | H too short for costs | the round trip exceeds 10% of the typical 60-bar move here | C |
| N9 | no target within 0.25-6 ATR | — | D |
| N10 | no leading side | both sides' best targets are equally near | D |
| N11 | target not yet approaching (4.2 ATR; needs ≤ 3.4) | within H bars it is less likely than not to trade, by distance | D |
| N12 | no structural stop 0.5-8 ATR | no opposite pool in range; the plan has no defined invalidation | D |
| N13 | cost POOR (CRR′ 0.14) | a zero-edge trade loses ≈ 0.12 R to costs alone | C |
| N14 | cost MARGINAL (CRR′ 0.07) / event in horizon / tier-B window | markers need OK in both modes | C |
| N15 | level already marked | one marker per level and side | persistence |
| N16 | cooldown 4 bars | markers on one side are ≥ 6 bars apart | persistence |
| N17 | HTF fully opposed | every context row shows the opposite structure; BALANCED abstains as a declared product choice, accuracy-neutral (E11) [P-E11] | mode |
| N18 | confirming (1 bar) / confirmation failed | BALANCED waits for the next close beyond the qualifying close without touching T or I | mode |
| N19 | scenario live on this side | — | persistence |

Wording rules: plain trader words; numbers with units; no moralising; no implication that NEUTRAL bars are "bad" or that a marker would have been "good". These codes renumber D3's N0-N18: the FAST-MARGINAL code is gone (FAST no longer accepts MARGINAL), and the weekend code is folded into CRR′.

### 12.4 FAST vs BALANCED

| | FAST | BALANCED (default) |
|---|---|---|
| Confirmation | none: emit at t, entry O_{t+1} | **E16 A.6:** at t + 1, s·(C_{t+1} − C_t) > 0 and the bar touched neither T nor I (BUY: high_{t+1} < T and low_{t+1} > I); Q and V checks and the tier-A test for the entry bar t + 2 still pass; emit at t + 1; entry O_{t+2}. T, I and the R unit stay frozen at t |
| HTF full opposition | ignored | NEUTRAL when A_c = −1 (removes 21-22% of chart-signal bars with unchanged accuracy; a declared product choice) [P-E11] |
| Leading-target challenger | 1 bar | 2 bars |
| Cost, data, volatility, draw, range | identical | identical |
| Cooldown, per-level rule | identical (6 bars; E16 B.8 gives no basis for different values) | identical |
| Honest description (mode tooltip) | "earlier markers" | "fewer, later markers with the same expected result per trade; in testing, waiting one bar cost about 0.4 R per confirmed trade (E16 B.7); neither mode is more accurate" |

E16 B.7: 40% / 40% / 35% of signals confirm at k = 1 on 5m / 15m / 1h, so BALANCED shows roughly 60-65% fewer markers. This replaces D1's "the qualification held on the previous bar", which was not the tested rule.

### 12.5 Marker appearance

- **Object:** a label from a pool of 50 (FIFO; deleted explicitly with its record), created in the engine block at the emission bar's `bar_index`, so it is never backdated. `yloc.belowbar` for BUY, `yloc.abovebar` for SELL. `size.small`, text "▲ BUY" / "▼ SELL" (glyph + word + position, for colour-vision safety).
- **Colours:** green #00C853 / red #FF1744 (default); "Blue / Red" setting #2962FF / #FF1744 (user decision 3). White text; on light backgrounds the body stays solid.
- **One marker per bar at most:** the leading side is unique.
- **Outcome tag** (grey, tiny) at the **resolution bar**: "✓" at T, "✕" at I, "EXP" at the close, "↺" when replaced. Misses are as visible as hits (row 221).
- **Phone-safe honesty:** whether TradingView mobile opens tooltips is unverified (D3 P9). The words "not an edge" therefore live in the always-visible status line ("▲ BUY STATE · not an edge" while live) and lead every alert.

### 12.6 The live scenario

On emission a `Scen` record holds (s, key(T), T, I, C_decision, emit time, H). The path, cone and target line take the marker colour; the invalidation line is drawn. It ends per §9.5. The ledger record (§12.8) resolves independently under O7, so a REPLACED display never truncates the tested-comparable trade.

### 12.7 What every marker states (tooltip frozen at creation; the alert carries the short form)

```
QUALIFIED BUY STATE · not a trade signal · not an edge            [L4 · K2 state]
Target   PDH 21,450.25   +1.8 ATR (+48.00 pts) · DS 74 (rank)     [K2·L4]
Stop     21,346.25   −2.1 ATR (structural: nearest sell-side pool ≥ 0.5 ATR)   [L3]
Costs    CRR′ 0.03 OK · MNQ preset ESTIMATED 6.14 ticks RT · breaks in horizon +0.004 · zero-edge drag −0.03 R   [L2]
Geometry R:R gross 0.86 · net 0.81 · break-even hit rate 0.55       [L2 arithmetic]
Range    80% of closes in 60 bars: 21,180 – 21,620 (provisional, n_eff 14)   [L2]
Tested   Rules of this kind showed no edge after costs:            [R, offline]
         • the same target/stop geometry: net R below 0 in 32 of 32 horizon × timeframe cells; on 1h worse than
           matched random entries (CI below 0 at H = 5, 20, 120) [E17 T6, provisional]
         • toward the nearer liquidity: −0.086 R per trade [−0.146, −0.029], H = 12 bars, n 9,932 over 8 datasets
           (53% NQ 5m, 20% BTC 1h) [E2 C3, provisional]
         • 0 of 59 setup variants qualified after costs [E16]
Here     last 300 markers: 6/14 target before stop [24–66%] · mean net −0.04 R [−0.31, +0.22]   [R]
Placebo  same geometry, deterministic random side: 7/15 · −0.06 R   [R] · verdict: none before 30 markers
Context  BALANCED · Day Trading · H 60 · events: unknown (no list) · confirmed at the 14:35 ET bar close
```

- **No race or first-touch probability, no K3, no "win" word** (E17 D.2; ledger 4.2 #1).
- **The "Tested" block** is static text, flagged provisional until E2's and E17's R10 verdicts are written. If either reverses, the sentence changes; a positive E2 record would also have to pass E16's A.10 gate on new data first.
- **The "Here" block** reads "record: collecting (n = k)" below 20 resolved markers and carries no verdict words until §12.8's conditions hold.
- **Prohibition 23 tension, stated openly:** the target, stop and R:R lines describe the geometry the user asked for (WI C8). They do not make a liquidity target into an entry (row 159). The first line of every marker says "not a trade signal".

### 12.8 Ledgers and the verdict (R)

- **O7 marker ledger** (one record per marker; ring of 300 closed records). The fill rules are E17 T6's exactly, so the live record is comparable with the quoted tested record:
  - entry at the open of the bar after emission (FAST O_{t+1}, BALANCED O_{t+2}); an open already beyond I or T is an invalid fill, skipped and counted;
  - stop by **touch** (low ≤ I for BUY), filled at I, or at the open on a gap through;
  - target needs a one-tick trade-through (high ≥ T + tick), filled at T, or at the open on a gap;
  - when both trade on one bar, stop first;
  - time exit at the close of the emission bar + H;
  - c is charged once; the R unit is S = abs(C_decision − I);
  - net R = (s·(exit − fill) − c)/S.

  This replaces D3's strict-trade-through stop and close-based entry, which flattered the live record.
- **Mirror record** per marker (E17 T6 mirror): the opposite direction, target = the I-side pool, stop = the T level, same engine.
- **Causal placebo ledger:**
  - Every H bars (τ mod H = 0), when the Q data check holds, one record opens in a deterministic pseudo-random direction (an integer hash of τ, so it is reload-stable).
  - Its geometry copies the median a/A and b/A of this chart's last 30 markers (until 30 exist: a = 2.0, b = 1.9, E12 medians).
  - Same costs and O7 engine; ring of 300.
  - This is what makes "compared with random entries" sayable at all (E16 R10 feasibility note).
- **Three-way verdict** (A13 §3.17; Debug and the tooltip's verdict line):
  - an anytime-valid confidence sequence on the difference of block-aggregated mean net R (marker − placebo);
  - BEATS if the CS lies above +0.02 R; WORSE if below −0.02 R; NO MATERIAL EDGE if inside ±0.02 R; otherwise INCONCLUSIVE, with the MDE printed;
  - no verdict words before ≥ 30 effective markers and ≥ 20 blocks;
  - the words "edge" and "no edge" appear only through this builder.
- **Static-text tension:** the "Tested" block already says "no edge". The live verdict can only report what this chart shows; it never upgrades the tested record.

---

## 13. Visual layer (M25)

### 13.1 Views

**Clean (default; user decision 2).** The chart answers three questions: is a qualified draw live (almost always: no); where is the nearest liquidity above and below; how far can price plausibly travel in H bars.

| Element | Object | Default | Style |
|---|---|---|---|
| Markers | label pool (50, FIFO) | ON | §12.5 |
| Outcome tags | label pool (50, FIFO) at resolution bars | ON | grey "✓" "✕" "EXP" "↺" |
| Forward path | 1 polyline | ON | §9.1: flat at C_t; grey dotted width 2, or marker colour width 3 while live |
| Path-end label | 1 persistent label | ON with the path | "no-drift scenario · not a forecast", muted |
| 80% cone | 1 closed polyline with fill | ON | path colour at 90% transparency (grey 92%); dashed outline when PROVISIONAL |
| Status line | 1 persistent label at x0 + 15 bars | ON | line 1: "NEUTRAL · 60 bars" or "▲ BUY STATE · not an edge"; line 2: the first failing check (§12.3), or "stop 21,346 · CRR′ 0.03 · 80% range 21,180-21,620" while live |
| Leading buy-side and sell-side targets | 2 lines + 2 labels (setters) | ON | thin dashed line from the current bar to x0 + H at the level, side tint at 55% transparency; label "PDH ▲ 1.8 ATR · DS 74", or "· PoT 60b 64% ±6" after K4; "▲ no target within 6 ATR" when none. Both sides get equal weight, so the chart carries no nearest-equals-direction cue |
| Plan lines (while live only) | the live side's target line turns solid in the marker colour; 1 invalidation line + label | auto | invalidation dashed grey, "INVALIDATION 21,346.25 · 2.1 ATR" |
| Data-quality chip | 1-cell table, bottom right | **only when a subsystem is not OK** | amber ◐ DEGRADED, red ● BLOCKED, grey ○ WARMING, with the worst reason ("◐ costs ESTIMATED", "● costs unknown: enter costs", "○ warming 412/513") |
| Bias table, iFVG, FVG/OB, sessions, structure labels | — | OFF | — |

The legend shows only "APEX": every input uses `display = display.none` and every exported plot uses `display = display.data_window`.

**Detailed** adds, each with its own toggle:
- an **info table** at top centre:
  - checks "D ✓ V ✓ C ✕ Q ✓ M ✓", with per-cell tooltips giving values and thresholds;
  - volatility ("VOL NORMAL (pct 54) · trend up, descriptive");
  - tradeability ("CRR′ 0.04 OK · MNQ ESTIMATED · drag −0.04 R");
  - events ("next: FOMC 14:00 ET (A) in 2 h 10" or "event risk unknown (list empty)");
  - range check "77% inside the 80% band (last 25 horizons)" [R];
- the top 3 targets per side with DS;
- the invalidation line for the leading side even in NEUTRAL;
- session levels (Asia, London, NY AM, NY PM; "approximate" flag when membership is inexact);
- HTF levels (PD/PW/PM);
- structure labels (OFF);
- FVG / OB / iFVG boxes (OFF);
- ghosts of swept, replaced and ejected leading targets (pool 12);
- dotted outcome traces from marker to tag;
- K3 estimates in tooltips (decimals with "≈ … est.");
- first-touch geometry in the status tooltip;
- volume context only when wV > 0, labelled "estimate" [P-E10];
- an "open volatility window" note on index futures 09:20-10:00 ET (descriptive);
- setup tags as reason codes.

**Debug** adds:
- a dashboard table at middle right:
  - gate clauses with values;
  - dq per subsystem, bars loaded, warm-up remaining, request count, q_k;
  - calibration: the seven K4 clauses ✓/✕, OE50 shifts, drift audit, slope, n, deff, ECE readout beside its noise floor;
  - range: n_eff and coverage per tercile, FQS factors;
  - ledgers: marker, mirror, placebo, verdict or "INCONCLUSIVE (MDE x R)";
  - resources: live objects per type against caps, pool and ring fill;
- candidate-pool lines;
- a 64-entry log trail;
- invariant checks;
- the OPTIONAL-OFF bounded random-level baseline (§18).

**Never shown in any view:** EV, Kelly, VaR, an "EDGE ✓" verdict (it fired on 13.5% of no-skill paths, row 171), ETA-given-hit (survivor-biased: 9 bars shown where the truth was 19-25, row 157), live PoT, killzone shading, oscillators or background fills.

### 13.2 The "Classic DOL look" preset (user decision 2)

**Mechanism.** One input, `Look = APEX | Classic DOL look`. Inputs cannot set other inputs, so the preset is a dominant switch resolved in §02 (`effTable = classic or (view != Clean and showTable)`, and so on). The toggles it overrides are greyed with `active = look != Classic`.

| Element | Specification | v2 source |
|---|---|---|
| "Timeframe \| Bias" table | top right; header "Timeframe" / "Bias" (#25272C header, #1B1F24 body, #3A3C43 grid, #303136 frame), `size.small` | v2 L2519-2540 (`f_cellC`, `f_biasCol`); table colours L309-314 |
| Table rows and values | the style's three context TFs after auto-fit (**D / 4H / 1H** in Day Trading); values BULLISH #00C864 / BEARISH #E63C3C / **NEUTRAL** grey / N/A, from the confirmed `[1]` + `lookahead_on` swing structure state (internal while the swing is undecided) | same |
| ONE dashed neon target zone | box from the target's printing candle (anchored left) to x0 + 20 bars; dashed border at 75% transparency, fill at 92%; #39FF14 above / #FF1744 below | L2438-2439 |
| Glow core | five co-linear lines at the level: widths 10 / 7 / 4 / 2 at transparency 90 / 80 / 60 / 30 in the side colour, plus a white core width 1 at transparency **10** (v2 used 15; ΔE 6.7 → 0.9 against the reference, WI P24) | L2437, L2440-2445 |
| Dashed tether | from the last confirmed close to the label, side colour at 30% | L2446 |
| Label | `style_label_left`, dark box, side-coloured text, `size.normal`, two lines: "Target: <type>" / "Draw Score 74 (rank)". After this chart's K4 gate passes for O1 at H: "PoT(60): 71% ±6". After a confirmed sweep: "Swept ✓" | L2447-2451; C-26 |
| Dark-green iFVG boxes | bullish #00B478 (border 50, fill 75), bearish #E63C3C; max 3 active; overlapping same-direction inversions merge; drawn behind candles | L1736-1745 |
| Light charts | darker ink for strokes, solid core (v2 `lightBg` logic) | L316, L2435-2437 |

- **Which target the single zone shows:**
  1. while a scenario is live, its target;
  2. otherwise the leading destination, with a 2-bar challenger whatever the mode, so the zone does not hop between sides.

  The other side is available on hover in the table's tooltip. This replaces v2's draw-vector side selection (row 152).
- **What the preset hides:** the two Clean target lines (the single zone replaces them).
- **What the preset keeps** (user question Q1): markers, outcome tags, path, cone and status line keep their own toggles, default ON. They are spec-required outputs (∞ §23, §33), and markers are rare.
- **Honesty inside the Classic look:**
  - Line 2 never shows an uncalibrated "%". The old "PoT: 70.1%" never returns.
  - Table tooltips: "Confirmed swing structure on 4H: BULLISH. Structure state, not a forecast. Structure states showed no directional skill in testing (E7) [L4]."
  - When the table and a marker disagree, the marker tooltip says "the table describes structure; the marker describes a qualified liquidity draw; neither predicts direction" (WI C6).

### 13.3 Colours, accessibility, phones

- **Marker palette** green #00C853 / red #FF1744, or blue #2962FF / red #FF1744. The tooltip of the setting recommends Blue/Red for colour-vision-deficient users (UX 1.8).
- **Target and zone colour = the target's side; marker and path colour = the live scenario.** The tooltip explains when they differ (WI C6).
- **Redundant encoding:** glyph + word + position (▲ BUY below the bar).
- **Options:**
  - theme "Up colour: green (Western) / red (East Asian)", which swaps colours only;
  - a "Text size" input (tiny / small / normal / large).
- **Light backgrounds:** darker ink for strokes, neon only on dark label and table bodies.
- **Collisions:** when two right-edge labels are closer than 0.5 ATR in price, the lower-priority one shifts 10 bars right (status line > live target > other target).
- **Right margin:** labels sit at x0 + 15 bars by default ("Label position: near price / path end").

### 13.4 Tables (≤ 4 of 9 positions; never two at one position)

| Table | Position | When |
|---|---|---|
| Classic "Timeframe \| Bias" | `position.top_right` | Classic look, or Detailed with the table toggle |
| Detailed info table | `position.top_center` | Detailed, Debug |
| Data-quality chip | `position.bottom_right` | Clean when not OK; always in Detailed/Debug |
| Debug dashboard | `position.middle_right` | Debug |

D3 put the Detailed checks chip and the Classic table both at top right, and Pine shows one table per position. That clash is resolved here.

### 13.5 Object lifecycle

- **Fixed-count visuals** are `var` objects created once (transparent). On `barstate.islast` they are moved and restyled with setters, and hidden by transparency or empty text, never deleted. This replaces v2's delete-and-recreate on every tick (v2 L2351-2363, 2433-2454; setters cost about half of `*.new`, atlas 18 F16).
- **Variable-count visuals** are owned by their domain object (`Zone.bx`, `Marker.lb`, `Marker.tag`) and deleted exactly when the record dies.
- **Polylines** have no setters, so they are rebuilt only when their signature changes, on `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` (E14 P1). They stay anchored at the last confirmed bar on unconfirmed ticks.
- **Coordinates:**
  - always `xloc.bar_index` (PineTS cannot test `bar_time` futures, R-11);
  - future x ≤ x0 + H + 20 ≤ x0 + 140 < 500;
  - past x is clamped by v2 `f_x` inside the 5,000-bar `time` buffer (v2 L39).
- **Script caps** keep each type at ≤ 80% of its declaration (400), so garbage collection never deletes the live target's objects (atlas 18 F15).

### 13.6 Data window (typed titles, `display.data_window`, stable order)

| # | Title | Why |
|---|---|---|
| 1 | `APEX state −1/0/+1 [L4]` | live scenario side; prefix-testable |
| 2 | `APEX marker event −1/0/+1 [L4]` | non-zero only on emission bars, so the prefix test sees markers (drawings are compared only as end state, OFFLINE_TOOLCHAIN §7 item 8) |
| 3-4 | `Target ▲ price [L1]`, `Target ▼ price [L1]` | target identity |
| 5-6 | `Dist ▲ ATR [L2]`, `Dist ▼ ATR [L2]` | — |
| 7-8 | `Draw Score ▲ [K2·L4]`, `Draw Score ▼ [K2·L4]` | per bar via a sorted mirror of the DS ring and `array.binary_search_leftmost` |
| 9-10 | `Reach ▲ H [K4·L4, na until calibrated]`, `Reach ▼ H [K4·L4, na until calibrated]` | K3 is never exported as a number |
| 11 | `Stop price [L3]` | — |
| 12 | `CRR′ [L2]` | — |
| 13-14 | `Range q10 at H [L2]`, `Range q90 at H [L2]` | — |
| 15 | `Range coverage [R]` | — |
| 16 | `Vol percentile [L2]` | — |
| 17 | `Reason code N [—]` | first failing check |
| 18 | `K4 gate on [—]` | — |

---

## 14. Alert layer (M24)

- **One bundled `alert()` per confirmed bar.** Every enabled event of the bar is joined into one message in priority order: invalidated, target reached, side changed, qualified BUY/SELL, expired, NEUTRAL, new leading target, sweep, reclaim, accepted, event ahead, data quality, new iFVG. It uses `alert.freq_once_per_bar_close` and is called from flags set inside the confirmed block. A user with one "Any alert() function call" alert gets at most one notification per bar (alert fatigue, UX 1.11; phones).
- **Fifteen `alertcondition()`s** sit at global scope, computed only from confirmed flags, with constant messages that use `{{plot("…")}}` placeholders. The user guide says, in its first lines:
  - use either the bundled alert or individual conditions, never both, because both fire on the same bar (atlas 18 F17);
  - an alert keeps the inputs it was created with, so re-create it after changing settings.
- **Dedupe:** a `var` key per class. The key is (class, side, level key) or (class, scenario id = emission time). An event fires only when its key differs from that class's last key.

| # | Class | Trigger (confirmed bar) | Default |
|---|---|---|---|
| 1 | Qualified BUY state | marker emitted, BUY | ON |
| 2 | Qualified SELL state | marker emitted, SELL | ON |
| 3 | Scenario invalidated | live stop touched | ON |
| 4 | Scenario target reached | live target traded through by one tick | ON |
| 5 | Scenario side changed | an opposite marker replaced the live scenario | ON |
| 6 | Scenario expired | H bars with neither | OFF |
| 7 | Back to NEUTRAL | any scenario end (reason included) | OFF (3, 4 and 6 cover it) |
| 8 | New leading target ▲ / ▼ | a side's best target changes after the challenger rule | OFF |
| 9 | Leading target traded through | any leading target, scenario or not | OFF |
| 10 | Liquidity sweep (confirmed) | lifecycle → 8 Rejected on a ranked candidate | OFF |
| 11 | Reclaim | lifecycle → 9 | OFF |
| 12 | Accepted beyond | lifecycle → 10 | OFF |
| 13 | Tier-A event ahead | first confirmed bar within 30 min of a registered tier-A event | OFF |
| 14 | Data quality BLOCKED | a subsystem changes to BLOCKED | OFF |
| 15 | New iFVG | v2 L2296, L2305 kept | OFF |
| — | Provisional sweep (intrabar) | `alert()` only, opt-in, `alert.freq_once_per_bar`; `high > P` against a level committed on an earlier bar, for the displayed target only; the message starts with "PROVISIONAL" | OFF |

- **Removed:**
  - STRONG BUY/SELL: no measured basis; the STRONG-minus-plain difference has a CI that includes 0 for every candidate and mode (E2 A10; row 181).
  - "Draw Direction Flip" (row 152).
  - The PoT number in v2's messages.
- **Message templates** (decisive words first, because phones truncate; prices via `format.mintick`; a dq suffix when not OK):

```
APEX ▲ QUALIFIED BUY STATE (not an edge) · MNQ1! 5m · 21,402.25
→ PDH 21,450.25 (+1.8 ATR) · stop 21,346.25 (−2.1 ATR) · CRR′ 0.03 OK (est.) · R:R 0.86 gross / 0.81 net · break-even 0.55
Tested: this geometry net R < 0 in 32/32 cells (E17); toward-nearer liquidity −0.09 R/trade (E2). Here: 6/14 target first, −0.04 R.
Range 60b: 21,180–21,620 (provisional). Events: unknown (no list). BALANCED H60.
```
```
APEX ✕ SCENARIO INVALIDATED · MNQ1! 5m · BUY state from 14:35 · stop 21,346.25 touched at the 15:20 bar · net −1.04 R (est.)
```
```
APEX ✓ TARGET REACHED · MNQ1! 5m · PDH 21,450.25 · BUY state from 14:35 · 23 bars · net +0.81 R (est.)
```

---

## 15. Repaint design (spec Part XVIII)

| # | Rule | Implementation | Evidence / test |
|---|---|---|---|
| 1 | Confirmed engine | every transition inside `if barstate.isconfirmed and dataOK` | v2 L1646; EXP-P1 prefix |
| 2 | HTF without leakage | `[1]`-shifted tuples + `lookahead_on`; `f_tfSafe`; a row is discarded (q_k = 0) when HTF ≤ chart TF; no `lookahead_off` | E14 P6 (275 checks, 0 mismatches); APX3/APX7; E11 (a leak inflates accuracy by 4.8-18.5 pp) |
| 3 | HTF period boundaries | change of the request's own `time[1]`, never `timeframe.change(tf)` | E14 P6: 0/1,634 vs 1,693/1,699 mismatches at 240 |
| 4 | No reload dependence | no `last_bar_index` / `calc_bars_count` in state; the only history limiter is an optional fixed-date engine start (`input.time`, default none) | OFFLINE_TOOLCHAIN §4.4b (v2: 186-779 bars changed) |
| 5 | Pivots at confirmation | events at i + p; the anchor is drawn left only as display, with `confT` in the tooltip; no negative plot offsets | E7 §E; APX6 |
| 6 | Sessions | final at the close of the chart bar containing the session end (fixes v2's one-bar lag, L898-902) | E8 D.2.3 (VC) |
| 7 | LTF arrays | read only inside the confirmed block | atlas 18 §7.2 Q3 |
| 8 | Live values | `…Live` suffix; never written to `var`; never in confirmed alerts; no live value decides visibility (v2 `dolShown` removed) | atlas 18 F18 |
| 9 | Forbidden in logic | no `varip`, `barstate.isnew`, `barstate.isrealtime`, `timenow` (only the delayed-feed display), `time_tradingday`, `session.isfirstbar/islastbar` (untestable offline, PineTS R-2/R-3) | lint L-TIME; atlas 18 R9-18 |
| 10 | Alerts | `freq_once_per_bar_close`; flags from the confirmed block; one opt-in intrabar class, monotone and announced | E14 P5 (gated: 0 intrabar alerts; ungated control: 10) |
| 11 | Forecast | rebuilt from confirmed state at the last confirmed bar; signature-gated; re-anchored each bar | E14 P1; E17 D.5 |
| 12 | Learned state | bounded rings (cone, calibration blocks, DS ring, ledgers); history-dependent displays print n | atlas 18 F19; EXP-P2 |
| 13 | Strides | keyed on τ = floor(`time`/tf_ms) | principle 6 |
| 14 | Non-standard charts | warning; no markers, no ledgers | row 16 |
| 15 | Reload identity | keys (kind, price in ticks, `formT`); scenario id = emission time | atlas 18 F19 (c) |
| 16 | Marker placement | at the emission bar (BALANCED: t + 1), never at the qualifying bar; outcome tags at the resolution bar; markers also exported as data-window plot 2 | spec §26 "use the actual confirmation time" |

**Tests:**
- every Phase 5 step runs T1 (static) and T2 (smoke);
- every step that adds a signal, target or state plot runs T4 (prefix, 6 cuts);
- the integration milestones (BUILD_PLAN S9, S14, S20) run T5 (start-point);
- Phase 6 runs T1-T10 and E13's 60 tests [NR-E13];
- the user runs the in-platform checklist: compile; Bar Replay Forward over 200 bars against a fresh load; one live alert compared with the chart after a reload; the Profiler.

**Claims policy:** "no repaint" may be stated only after the Phase 6 audit, together with its method (ledger 4.1 #13, 4.2 #17).

---

## 16. Resource budgets

### 16.1 Requests (M13/M14): 8 unique calls, 60 tuple elements

All calls sit in §08 at global scope and run unconditionally (whether an unexecuted conditional request loads its dataset is undocumented, atlas 18 §8 Q6). `calc_bars_count` is never set.

| # | Call | Expression (elements) | Default | Purpose | Replaces v2 |
|---|---|---|---|---|---|
| R1 | `request.security(syminfo.tickerid, f_tfSafe(tfH), f_ctxH(...), lookahead = barmerge.lookahead_on)` | 12 `[1]`-shifted structure outputs (v2 `f_structure` minus its unshifted trailing bias pair) + 5 FVG (`f_htfFvg`) + `time[1]` = **18** | ON | HTF row, HTF pivots → registry, HTF FVG targets, new HTF period | L975 + L1004 |
| R2 | same, `f_tfSafe(tfS)`, `f_ctxS(...)` | 12 + `time[1]` = **13** | ON | STF row and pivots | L976 |
| R3 | same, `f_tfSafe(tfE)`, `f_ctxS(...)` | **13** | ON (row discarded when EXE ≤ chart TF) | EXE row | L977 |
| R4 | `request.security(…, f_tfSafe("D"), [high[1], low[1], time[1]], lookahead_on)` | **3** | ON | PDH/PDL and the new day (charts below D) | L1019 |
| R5 | same for "W" | **3** | ON | PWH/PWL | L1020 |
| R6 | same for "M" | **3** | ON | PMH/PML (D1's chart-tracker design would read "insufficient history" on almost every intraday chart) | new |
| R7 | `request.security_lower_tf(syminfo.tickerid, ltfTf, [high, low, time], ignore_invalid_timeframe = true)` | **3** arrays | declared; data read only where the session exactness test fails | exact session H/L (E8 B.2); ltfTf = the largest TF dividing every session boundary in use (30 for :30 boundaries, 15 for OR15, else 60) and ≤ the chart TF | L1066 + L1067 |
| R8 | `request.security(refSym, timeframe.period, [close[1], high[1], low[1], time[1]], lookahead_on, ignore_invalid_symbol = true)` | **4** | OFF (requests the chart's own symbol, inert) | optional intermarket readout; sister-swept research term [P-E11] | new |

- **Totals:** 8 unique calls of 40, 60 tuple elements of 127.
- **Dropped:**
  - the unshifted "fresh" pair: a standing leak hazard, and the fresh read on the HTF-closing bar is untestable offline (R-11, R-12);
  - the 1H OHLCV profile feed;
  - the D/W partial-period fold logic.
- **On charts ≥ D:** R4 (and R5, R6 at or below the chart TF) is discarded by `f_tfSafe`, and the prior day comes from the chart's own `high[1]`/`low[1]`.

### 16.2 Plots

18 data-window plots (§13.6) + 15 `alertcondition`s = **33 of 64** plot counts (`alertcondition` counts toward the limit, `limitations.md`). There is no `plotshape` layer: markers are labels, because only labels carry a per-marker tooltip.

### 16.3 Drawings (script caps 400 each of the declared 500; polylines cap 8 of 10)

| Layer | Lines | Boxes | Labels | Polylines | View |
|---|---|---|---|---|---|
| Markers / outcome tags | — | — | 50 / 50 | — | all |
| Outcome traces | 50 | — | — | — | Detailed |
| Path, cone, path-end label | — | — | 1 | 2 | all |
| Status line | — | — | 1 | — | all |
| Leading targets (Clean) / top-3 extra (Detailed) | 2 / 4 | — | 2 / 4 | — | Clean / Detailed |
| Invalidation line | 1 | — | 1 | — | live or Detailed |
| Classic zone + glow + tether + label | 6 | 1 | 1 | — | Classic |
| iFVG (+ CE lines in Detailed) | ≤ 10 | ≤ 10 | — | — | Classic / toggle |
| FVG / OB boxes | — | ≤ 10 / ≤ 6 | — | — | Detailed toggles |
| Ghosts | — | 12 | 12 | — | Detailed |
| Session / HTF levels | ≤ 14 | — | ≤ 14 | — | Detailed |
| Structure labels | — | — | 20 | — | Detailed toggle |
| Candidate-pool lines | ≤ 40 | — | — | — | Debug |
| **Worst case** | **≈ 127** | **≈ 39** | **≈ 156** | **2** | |

Tables: ≤ 4 (§13.4).

### 16.4 Per-confirmed-bar work (code-count estimates, NOT measured)

| Work | Bound | Est. ops (average) |
|---|---|---|
| Lifecycle (`lqPool` + `lqWatch`) | O(40 + 32) | ≈ 900 |
| Registry re-entry (every 5th bar or on a new entry; largest single loop 60 × 40 = 2,400 visits) | O(R·P)/5 | ≈ 500 |
| Anchor scan on a new pivot (≤ 300, ≈ 1 in 5 bars) | O(300)/5 | ≈ 60 |
| FVG / iFVG / OB trackers | 60 / 10 / 30 | ≈ 400 |
| Regions (sort + sweep) | O(P log P) | ≈ 250 |
| Ranking (logit per candidate) | O(40) | ≈ 1,200 |
| DS ring (sorted mirror insert/remove, 2 binary searches) | native | ≈ 60 |
| Cone ring appends (8) + 3 sorted-mirror updates at k = H | O(1) + native shifts | ≈ 150 |
| Coverage origins | O(1) | ≈ 20 |
| Probe resolution + block adds; gate recompute on resolution bars (O(B·10) every S_p bars) | — | ≈ 600 |
| Probe issue (≤ 14 bucket searches over ≤ 40 candidates, every S_p bars) | — | ≈ 120 |
| Trades (≤ 64 open) + placebo | O(T) | ≈ 600 |
| Percentranks (builtin, 2 × 500) | — | ≈ 1,000 |
| Slot tables (20-value means) | — | ≈ 300 |
| Risk (stop search O(P); survival series only when every earlier check passes) | — | ≈ 300 |
| Signal, alerts, registry snapshot | — | ≈ 200 |
| **Total** | | **≈ 6.5 k average, ≈ 9-10 k worst bar** |

- **The 500 ms per-loop limit** is not at risk: the largest loop is ≈ 2,400 element visits.
- **The total-time limit** is plan-dependent and undocumented. At 40k bars the estimate is ≈ 3 × 10⁸ primitive operations, the top engineering risk (§23 R-1), gated by P6-R1 (Profiler).
- **Last bar:** sort the ≤ 7 non-H anchor rings of the current tercile (≤ 7 × W log W); the DS ECDF; the first-touch series (≤ 800 terms); the polyline rebuild (≤ 2·(H + 1) + 2 points).

### 16.5 Memory and compiled size

- **Memory:** collections per §6.4; every array is ≤ 100,000 elements, and the total is ≈ 150k floats.
- **Compiled size** is the second risk at ≈ 3,600-4,000 lines: the IL-token limit (100,256 per D1/D2's reading of `limitations.md`) and 1,000 variables per scope.
- **Mitigation:**
  - keep engine locals inside the confirmed block's scope;
  - the OPTIONAL-OFF research layers are the first to drop: M11 profile, OB/breaker, the reference request R8, the random-level baseline.

### 16.6 Mitigation ladder (applied in order if the Profiler fails; never by reintroducing `last_bar_index` gating)

1. raise the probe stride (S_p = round(H/8));
2. registry re-entry every 10 bars;
3. 60-minute slot tables on ≤ 1h charts;
4. cone anchors 8 → 6;
5. gate recompute only at block close;
6. a **fixed-date engine start** (`input.time`, default off): an absolute date is identical on every reload that covers it.

---

## 17. Modes, styles and inputs

### 17.1 Operating modes

FAST and BALANCED are specified in §12.4. Neither changes a probability, a Draw Score or a record, and neither is described as more accurate (ledger 4.2 #5).

### 17.2 Trading styles (spec §33: not cosmetic; a template is data, not a code path)

| | Scalping | **Day Trading** (default) | Swing | Custom |
|---|---|---|---|---|
| Typical chart | 1m-3m | 5m-30m | 1h-4h | any |
| Context rows (HTF / STF / EXE = Classic table rows) | 1H / 15m / 5m | **D / 4H / 1H** | W / D / 4H | user (default 4H / 1H / 15m) |
| Auto-fit | a row ≤ chart TF steps up the ladder (v2 L71-96) instead of printing a warning row (WI C9) | same | same | same |
| Liquidity sources ON | chart swings; session H/L; PDH/PDL; EQ regions; chart FVG edges (OR15/30 input, OFF) | chart, HTF and STF swings; PDH/PDL; PWH/PWL; session H/L; EQ; chart and HTF FVG edges; range edges | HTF swings; PDH/PDL; PWH/PWL; PMH/PML; EQ; HTF FVG edges; range edges; session H/L hidden above 1h | user |
| Sessions | home-zone templates with the exactness test | same | used for breaks and gap risk only | user |
| Horizon Auto | 60 | 60; **20 on 15m-30m** [P-E17] | 60 (4h labelled "TF not tested") | user, from the grid incl. 5 and 10 |
| E17 usable H (informational; enforced live by CMR_H) | 1m: 60-120 (H ≤ 40 fails the cost rule) | 5m: 10-120; 15m: 5-20 | 1h: 10-120 | — |
| Bars for a NORMAL range at the Auto H | ≈ 5,100 | ≈ 5,100 (5m); ≈ 2,100 (15m, H = 20) | ≈ 5,100 | §9.2 |
| Cost context | thin-window m = 1.5 matters most; MNQ 6.14, MES 3.46 ticks RT | as Scalping | weekend inside the horizon via CRR′ (0.225 R × survival) | user |
| MTF ρ priors for the n_eff readout [P-E11] | 0.25 / 0.36 / 0.08 | 0.22 / 0.31 / 0.06 | Day values (untested on Swing) | Day values |

**Timeframe roles** (spec §24.3):
- feature-calculation TF = the chart;
- context TFs = the three rows;
- confirmation = the chart-bar close (+1 bar in BALANCED);
- execution = the chart;
- forecast horizon = H chart bars.

### 17.3 Horizon

- **Input:** "Horizon" = Auto | 20 | 40 | 60 | 80 | 100 | 120 bars; Custom adds 5 and 10. These are E17's fitted grid. D1's 30 and 90 are not offered: each selectable H needs its own tables and rings (E17 D.1).
- **Derived per H:**
  - S_p = max(1, round(H/12));
  - W_g = 33·H;
  - W_cal = max(10,000, 1,300·S_p);
  - W_blk (§10.4);
  - the anchors;
  - d_app = 0.33·H^0.57;
  - shock window ⌈H/4⌉; invalidated display ⌈H/6⌉.
- **Live check:** CMR_H > 0.10 shows "H too short for costs" and makes the C check MARGINAL (E17 A7 (c), computed from this chart's own cone).
- **Outside the evidence:** manual values outside E17's usable ranges are allowed, with an amber note (e.g. 60 on 15m: "range provisional beyond 20 bars on 15m (E17)").

### 17.4 Universal parameters (not changed by style; E6, E7, E4, E1, E3 verified on 5m-1h)

| Parameter | Value | Evidence |
|---|---|---|
| Pivots | p = 3 internal / p = 5 swing, leftmost wins; HTF bias p = 3 | E7 §E; C-16, C-23 |
| Lifecycle | reclaim N = 3, acceptance K = 3, failed-break window M = 11, WP/SR boundary 0.33·A | E6 D.1 |
| Approach | d_app = 0.33·H^0.57 ATR (fallback to `pPrior ≥ 0.5`) | E6 T7 |
| Merge tolerance | 0.10·A | E6 D.1 |
| Volatility | ATR14 / ATR100; 500-bar percentile; Hys-B | E4 §6.1 |
| Cone window | W_g = 33·H | E1 §11.4 |
| Candidate band | 0.25-6 ATR | E3 |
| OE50 | m = 50, 7 buckets | E4 |
| Cooldown | 6 bars | E16 B.8 |
| Stop floor | b ≥ 0.5 ATR (≤ 8) | A12 §3.14 |

### 17.5 Inputs (≈ 86; v2 had 105)

**Hygiene:**
- `display = display.none` on every non-bool, non-colour input;
- `minval`/`maxval` on every number;
- an exact `active =` map;
- dropdowns as `input.string(options = …)` unless BUILD_PLAN S0's PineTS probe confirms `input.enum` support (both are valid v6; `input.string` is known to run offline).

| Group | Inputs (default) |
|---|---|
| ① Quick setup (8) | Operating mode (**BALANCED** / FAST); Trading style (**Day Trading** / Scalping / Swing / Custom); Display (**Clean** / Detailed / Debug); Look (**APEX** / Classic DOL look); Horizon (**Auto** / grid); Marker colours (**Green / Red** / Blue / Red); Sizing basis (**Risk-based** / Fixed contracts); Range needed for markers (**Provisional allowed** / Full) |
| ② Show (6) | markers; outcome tags; forward path; 80% range cone; buy- and sell-side targets (all ON); label position (**+15 bars** / path end) |
| ③ Costs (7) | cost source (**Auto preset** / Manual); scenario LOW / **BASE** / STRESS; spread RT (ticks); slippage per side (ticks); fees per side (cash); percent fee (bp); thin-window multiplier (1.5) |
| ④ Events (1) | event list (`input.text_area`, **empty**) |
| ⑤ Sessions (7) | template (**Auto** from `syminfo.type`: CME / FX / crypto / equity); Asia 0900-1300 Asia/Tokyo; London 0700-1000 Europe/London; NY AM 0930-1200 and NY PM 1330-1600 America/New_York; custom session and zone (OFF) |
| ⑥ Liquidity sources (14) | chart swings; HTF/STF swings; PD; PW; PM; sessions; EQ regions; range edges; chart FVG; HTF FVG (style defaults); OB, breakers, OR15/30, opening gaps (OFF). All weight 0 |
| ⑦ Custom timeframes (4) | HTF / STF / EXE (4H / 1H / 15m), `active` only in Custom; auto-fit (ON) |
| ⑧ Detailed layers (10) | top-N per side (3); invalidation line; info table; session levels; HTF levels; structure labels (OFF); FVG/OB/iFVG boxes (OFF); ghosts; outcome traces; volume context |
| ⑨ Alerts (16) | one toggle per class (§14 defaults) |
| ⑩ Theme and accessibility (4) | up-colour convention; text size; custom bullish/bearish colours |
| ⑪ Advanced / research (9) | provisional sweep tag and alert (OFF); level learner (**Auto** / On / Off); volatility hysteresis (**Hys-B** / Hys-A); calibration window W_cal (Auto, 5,000-20,000); sister-swept shift (OFF [P-E11]); reference symbol (OFF); auction context (OFF); random-level baseline (OFF, Debug); engine start date (none) |

**Removed inputs:** `calcBars`, `atrLen` (fixed 14), all weights and `minScore`, the PoT model inputs, the order-flow inputs, killzones, volume-profile path cost, Terminal HUD, the Neon/Matrix/Ice/Mono themes.

---

## 18. What was removed or demoted, and why

| Removed or demoted (v2 lines) | Evidence | What replaces it |
|---|---|---|
| Five-pillar scoring (`evaluate`, weights, `minScore`, `f_tierW`; L696-738, 151-159, 523-533) | E3 D.2, H5/H6 (type, age, touches, stack carry no reach information); E8 (VC); E15 ablation (no group helps on ≥ 7 of 12 datasets); rows 150-151, 128 | frozen-prior rank by distance (§8.3) |
| Order-flow D vector (`drawD`, `ctrMult`, `kzHx`; L168-176, 2085-2093) | row 152: the draw-vector side was right 47.4-52.7% and cost 3.8-8.3 pp of first-touch accuracy; E1 R10 (bias colour wrong-way on CME 1h, MZ slope −0.90) | leading destination by geometry (§8.3) |
| Killzone affinity and logic (`f_kzAff`; L627-633, 1053-1062) | row 124 | descriptive "open volatility window" note (Detailed) |
| Live drifting PoT, `potMu`, σ50 `potSig`, `f_potModel`, `dolShown`, the PoT inputs (L194-200, 968-969, 1425-1434, 2276-2281) | rows 96, 161, 224; E1 0/99 drift tests; E15 D3.1 slope 0.51-0.73, in range on 0/12; C-22 | p₀ / RESEARCH prior + OE50 + K4 gate (§8, §10) |
| `f_calMult`, `f_raceAdj` (L1489-1504) | rows 167-168; E4 R4 (isotonic/binned recalibration lost 48/48) | OE50 (§10.3) |
| Volume-profile path cost (`f_pathVol`, VP cache; L1539-1547, 2094-2104) | row 115; C-18; E10 Q3 [P-E10] | nothing; the profile is OPTIONAL-OFF context (M11) |
| Coiling and inducement scores (L938-946) | rows 86-87; E4 R3 (no compression bonus); "inducement" as intent is L5 | nothing |
| `liqEvt` reversal/continuation mapping (L1139-1141, 1662-1676, 1704-1706) | row 68; E6 B.2 (0/42); E16 B.9 | lifecycle bookkeeping (§6.2) |
| Tier-decay registry eviction (L1975-1984) | row 128 | eviction by distance |
| 1.5-ATR fallback stop (`f_invalidation` L1465-1487) | prohibition 17 (arbitrary value) | INCOMPLETE "no structural stop" |
| `last_bar_index` calculation window and pre-calc trim (L99, 1647, 2091, 2095, 2105, 2251, 2259-2268) | OFFLINE_TOOLCHAIN §4.4b | every-bar engine; optional fixed-date start |
| Fresh HTF read as the default; the unshifted tuple pair (L984-996, `f_tfClosed` L592-595) | row 5; R-11/R-12 untestable; leak hazard | `[1]` reads only; fresh read not built in v1 |
| 1H OHLCV + LTF volume feed for the profile (L1064-1098) | C-27; row 115 | R7 `[high, low, time]` for session exactness |
| Analytic reach bands (`f_reachD`, `f_reachClass`; L1447-1462, 2411-2419) | row 192 | U3 cone (§9.2) |
| Terminal HUD and panel with "✓ EDGE / ✕ NO EDGE", EV, ETA\|hit, WIN≤H (L2455-2474, 2541-2668) | rows 157, 171 (the verdict fired on 13.5% of no-skill paths), 210; C-30 C3 | Detailed info table; Debug dashboard; three-way verdict |
| HTF objective (L1127-1128, 2378-2388) | row 222 | nothing |
| STRONG BUY/SELL tiers (U §13.3, §18) | E2 A10; row 181 | not provided |
| "Draw Direction Flip" alert (L2300-2302, 2307) | row 152 | nothing |
| Hit-only ghost trail (L1373-1385) | row 221 (outcome asymmetry) | ghosts of every outcome; outcome tags |
| `minDistATR` taper; `maxATR` 10; `testATR` 0.30; `atrLen` input (L147, 143, 111, 101) | overhaul P1 (the taper swapped the target just before the hit); E3 band; touches are attributes; row 7 (coefficients valid in ATR14 only) | 0.25-6 ATR band; Approaching from the prior; ATR14 fixed |
| Neon / Matrix / Ice / Mono themes (L243-316) | WI R34 | Classic + Custom + light-background ink |
| LVN zones (L2475-2512) | row 115 | not in v1 (M11 optional context) |
| `f_step` candle-colour intrabar order in the ledgers (L1556-1581) | better than open-first (88.1% vs 80.6%, WI P08), but not the tested rule | E17 T6's stop-first rule, for comparability with the quoted record |
| Per-chart cumulative survival surface as a K3 source (L1152-1154, 1387-1423) | D2 D-4 (one K3 producer per outcome); start-point divergence; E3 (VC): its distance-matched lookup is within −0.0035/+0.0076 Brier of the fitted model, but with ≈ 83 effective windows at H = 60 it is noisy | demoted to an OPTIONAL-OFF **bounded** Debug baseline (ring of 5,000 H-bar excursions per side + 61 survival bins, in the blended unit u) |
| `f_changed` (dead code) | WI X01 | — |
| Never built from the drafts | D2's race ≥ 0.60 gate and draw-state hysteresis (no basis; selects R:R ≤ ≈0.67); D2's sloped scenario path; D3's FAST MARGINAL/PROVISIONAL leniency and intrabar "BUY?" preview; D3's "%" distance unit; D1's "Draw #r of N"; D1's H = 30/90 | §8-§12 |

**Duplicates consolidated:**
- `liqEvt` and the lifecycle become one lifecycle;
- the two PoT engines become one prior;
- the HTF FVG request is merged into R1;
- the D/W fold and its requests become clean `[1]` requests;
- reach bands and PoT become the cone and the prior;
- the Terminal and Clean renderers become one Visual Engine with three views.

---

## 19. Provisional items and Phase 6 pre-registrations

### 19.1 Provisional (each isolated behind one constant, one input or one text block)

| Item | Rests on | If it fails |
|---|---|---|
| E2 C3 sentence in the marker record | [P-E2] | the sentence changes; a positive record must first pass E16 A.10 on new data |
| E17 T6 sentence; invalidation = boundary only; structural stop = E17 A3 geometry; Auto H = 20 on 15m-30m; 15m cone capped PROVISIONAL beyond 20 | [P-E17] | edit the sentence; reinstate I1-I4 withdrawal if R10 finds information; change Auto H; lift the cap |
| BALANCED abstention at A_c = −1; ρ priors; sister-swept term (OFF) | [P-E11] | BALANCED = confirmation only; drop the term |
| Volume-trust gate (readouts only) | [P-E10] | wording only (volume has zero weight) |
| Pine mechanics: P1 polylines, P2 rings, P4 Hys-B, P5 alerts, P6 HTF read | [P-E14]; TradingView NOT RUN | fixed after the user's compile and Bar Replay |
| Any "non-repainting" wording | [NR-E13] | not stated until the audit passes |
| CME 1h lvr weight | E3 R10.2 #2 | not used at launch (all 1h on p₀) |
| √k cone interpolation | NOT RUN in E1 | P6-F1 |
| Gate parameters and the block-window approximation of the anytime guarantee | A13 R8-G; D2 Q3 | P6-P1 |
| Survival-weighted break cost (CRR′) | design amendment | P6-B1 |
| PAV monotone projection of OE50 shifts | untested | P6-P1 reports its effect |
| W_cal sizing (≈ 7 probes per issue bar assumed) | arithmetic | P6-P1 measures the real rate |
| Entry-bar event test for BALANCED (t + 2) | E12 R10 amendment, untested | — |
| Provisional range allowed for markers | E1 §11.5 coverage 0.74-0.80 | P6-M3 |

### 19.2 Phase 6 pre-registrations (frozen before any Phase 6 run)

| ID | Question | Data and method | Pass / consequence |
|---|---|---|---|
| **P6-M1** | Do APEX markers do worse than random entries? (**kill rule**) | the exact §12 definition and O7 fills, BALANCED and FAST, on CME NQ/ES/YM/RTY/GC/CL 5m/15m/1h and BTC 1h, walk-forward OOS; an anytime CS on the block-aggregated difference (marker − placebo) in net R | **if the CS lies entirely below −0.02 R on CME for a TF group, markers default OFF for that TF group**, the status line says "markers off: worse than random entries in testing", and the user is told before release. NO MATERIAL EDGE or INCONCLUSIVE: markers stay with the "no edge" record. BEATS changes no wording until it replicates on a fresh period |
| **P6-M2** | Are markers rare but alive? | same data, default inputs | ≤ 10 markers per side per 1,000 bars and ≥ 1 per side per 2,000 bars on 5m-1h CME in BALANCED; report 1m separately (costs may legitimately keep it below the floor); report the share of bars with a live scenario (soft target ≤ 1/3). Failure → adjust only persistence or the range requirement, never the cost check, and re-measure on a fresh period |
| P6-M3 | Range requirement | P6-M1/M2 with "Provisional allowed" vs "Full" | report both; keep the default unless M1 differs between them |
| **P6-P1** | K4 availability and false-label rate of this exact gate | simulated probe streams through the block-window gate: calibrated, and miscalibrated by 2/5/10 pp uniformly, by tercile and by session; plus the data-lab series | "ever" false-label rate ≤ 2% on miscalibrated streams; availability reported at 5k/10k/20k bars; W_cal and the off-hysteresis re-tuned only inside this pre-registered test |
| P6-P1b | Debiased ECE veto | as P1 | adopt only if its false-veto rate on calibrated streams is ≤ 2% and it lowers P1's false-label rate |
| **P6-F1** | √k cone interpolation | E1 data; coverage at interpolated k | within 2 pp of nominal, else draw anchors only |
| P6-B1 | Survival-weighted break cost | E12 per-position gap and halt losses | CRR′ mean within the CI of the realised extra loss |
| **P6-R1** | Every-bar engine within time limits (user, EXP-P4 Profiler) | 3 runs on 20k-40k-bar 1m/5m charts | median ≤ 50% of the failure point; else the §16.6 ladder in order |
| P6-S1 | Start-point parity | harness T5 with ≥ W_cal + H + 513 bars | signal plots ≥ 98% agreement over the last 1,000 bars; DS and K4 identical |
| — | Harness T1-T10; E13's 60 tests; ledger tests VOL-X11, LIQ-E3, LIQ-E12, LIQ-E13, P3/P4, STR-X7/X12b, E15 D3.3 | as pre-registered | as pre-registered |

---

## 20. Deviations from the evidence ledger (errata; the ledger is not edited, this list supersedes it)

| # | Ledger position | This architecture | Evidence / reason |
|---|---|---|---|
| A-1 | C-27: "v2 already uses 5 requests" | v2 makes **8** (7 `request.security` + 1 `request.security_lower_tf`: L975-977, 1004, 1019-1020, 1066-1067). APEX uses 8 calls / 60 elements; the platform limit is 40 / 127 | source; `limitations.md` |
| A-2 | 3.12 clause 4: delayed-feed guard gates markers | not a gate: a chip warning and an alert suffix | `timenow` is realtime-only; a gate breaks historical/live equivalence (spec §26.1) |
| A-3 | 3.8 / 3.12 clause 3: a scheduled break inside the horizon → MARGINAL | survival-weighted break cost folded into CRR′ | E12 R10 (rates are per position held); the blanket rule blocks every CME 1h marker at H ≥ 23 and ≈ 65% of 15m bars |
| A-4 | 3.12 clause 2: cone n_eff ≥ 25 | PROVISIONAL (n_eff ≥ 10) allowed by default in both modes, labelled; "Full" as an input | at H = 60 NORMAL needs ≈ 5,100 bars in the current tercile; provisional coverage ≈ 0.74-0.80 (E1 §11.5); a data-sufficiency choice, not a cost relaxation; P6-M3 |
| A-5 | C-21 / 3.8: FAST keeps POOR markers with a warning | cost OK required in both modes | user decision 1 |
| A-6 | C-04: ECE ≤ 6 pp veto | dropped from the gate; readout only; debiased veto pre-registered (P6-P1b) | E4 R10 (a perfect grid forecast has a median ECE of 5.5-8.7 pp at 1,000 outcomes); D2's floor version is near-vacuous |
| A-7 | C-04 sample clauses on cumulative sums | a block ring over W_cal derived from clause (c), plus clauses (e′) session and (f) selected targets | E14 E.3 start-point divergence; E3 session effect |
| A-8 | C-02: clock factor CORE-provisional | OFF; gate clause (e′) guards the label | E15 D3.3 "not deployable"; no frozen κ exists |
| A-9 | C-03: ship E3 B.7 for H = 60 (both groups) | the 5m-like curve as a RESEARCH K3 prior for EQIDX/ENERGY ≤ 15m at H = 60 only; p₀ elsewhere; OE50 ON everywhere at launch | the 1h-like curve is BTC-dominated and under-predicts CME 1h by 6.6-10.5 pp; the CME 1h lvr weight is not established |
| A-10 | row 162: per-chart survival surface = CORE K3 | an OPTIONAL-OFF bounded Debug baseline | one K3 producer per outcome; start-point divergence |
| A-11 | C-08: the sloped Scenario Path | the flat Expected Path at C_t, coloured by the live scenario; the sloped line is not built | E1 §11.2 R10; E1 §8.1 (q50 drift); spec §23.1 |
| A-12 | C-11: default 60, range ≈ 20-120 | the discrete E17 grid; Auto = 60 or 20 on 15m-30m; live CMR_H check | E17 D.1, B4 [P-E17] |
| A-13 | 3.12 clause 1: a best target in band | plus leading destination, Approaching (frozen prior ≥ 0.5) and a structural stop 0.5-8 ATR | user decision 1; E6; A12 §3.14 |
| A-14 | 3.12 clause 6: a 6-bar cooldown; invalidated when the stop is traded through | plus one marker per (side, level); the stop is resolved by **touch** under O7 | E16 B.8; E17 T6 conventions |
| A-15 | C-24, parts of C-02: provisional on E8 | E8 flags cleared | E8 R10.6 (VC) |
| A-16 | C-26: "Draw Score: n" (unspecified) | "Draw Score n (rank)" = temporal percentile (K2) | a within-side rank always reads #1 |
| A-17 | row 222: secondary targets OPTIONAL-OFF | both sides' leading targets in Clean, equal weight | avoids a nearest-equals-direction cue; spec §33 requires both rankings |
| A-18 | E12: EM_H = A·m_h (per-hour median) | EM_H = A·M_{H,g} from the cone ring | one distribution, no duplicate state |
| A-19 | row 192: P2 every-bar sorted mirrors for all anchors | mirrors at k = H only; other anchors sorted on the last bar | per-bar cost; same Hazen estimator; parity re-test in BUILD_PLAN S11 |
| A-20 | E4 bucket edges start at 0.30 | 0.25 | covers the candidate domain (negligible) |

---

## 21. DOL v2 → APEX (summary; the line-by-line map is D1 §14, adopted with the corrections below, and becomes `DOL_V2_MIGRATION.md`)

| Decision | v2 components |
|---|---|
| **KEEP** | `[1]` + `lookahead_on` HTF pattern; the confirmed engine gate; `max_bars_back(time, 5000)` and the `f_x` clamp; the auto-fit TF ladder; exact anchoring (`f_anchorScan`, `tfOpenBar`, `f_barAtTime`); merge-at-creation (`f_findLiq/f_mergeAt`); the external registry (`f_pushExt`) and re-entry; the strict trade-through sweep; zero-drift maths (`f_erfc`, `f_phi`, `f_pot`, `f_race`, `f_raceH` with μ = 0); `f_structure`/`f_htfFvg` cores; calendar trackers; HTF FVG parking; iFVG; the Classic look elements; `tfWarn` row logic |
| **IMPROVE** | `f_structure` fixes (CHoCH lag, `hValid` ties, leftmost wins, protH/L used, events stamped); `f_sessTrack` (home zones, exactness, containing-bar finalisation); `Zone` (CE, mitigation, void merge); `Ext` (+`formT`, distance eviction); `Trial` → `Trade` (O7, roles, cost); `f_wilson` → the overlap-aware deff interval; ghosts of every outcome; data-window titles typed; alerts |
| **REPLACE** | `Level` → `Liq`; pillar `evaluate` → frozen-prior rank; `f_stackSide` → bounded regions; `f_reachD` → U3 cone; the selection step → both sides + leading destination; the delete/recreate renderer → setters and pools; the Terminal panel → Debug dashboard; the D/W fold → R4-R6; the `uiStyle` input → View + Look |
| **REMOVE** | §18 |
| **RESEARCH** (each tied to a pre-registered test) | breaker definition (ICT-E9-type); EQ strength (LIQ-E3); opposing FVG beyond crypto (LIQ-E12); γ expected-reach objective (LIQ-E13); VOL-X11; gated Platt challenger (P3/P4); the fresh HTF read (V-F11b); profile/LVN (E10 R10); sister-swept shift (E11 R10); clock term (E15 D3.3); √k (P6-F1); race calibration (O2a gate) |

**Corrections to D1 §14:**
- PD/PW/PM come from the R4-R6 requests, not from first-partial discard plus R1 `high[1]/low[1]`;
- `f_step` becomes O7 stop-first;
- eviction is by distance;
- the fresh-read pair is dropped;
- the horizon list follows E17's grid;
- M06 runs before the inserts (edge E-5).

---

## 22. Open questions

### 22.1 For the user (three; defaults chosen so the build can proceed)

1. **Classic preset scope.** Should "Classic DOL look" keep the markers, path, cone and status line ON (default here: they are spec-required outputs and markers are rare), or restore the old look exactly (markers and path OFF, the status in the table's last row)?
2. **Default sizing basis.** Should the cost check assume risk-based sizing (CRR = costs ÷ stop, default here) or a fixed number of contracts (CMR = costs ÷ typical move)? This matters for prop traders on fixed-contract micros. It changes which bars are blocked for costs (E12 R10).
3. **Empty event list.** With no events pasted, should markers carry "events: unknown" and still appear (default here), or be blocked until a current list is entered?

### 22.2 For Phase 6 or a later version

- Trade management (sizing, daily loss limits, one trade at a time) stays out of the indicator (WI C8); the user's one-line confirmation is still open.
- Distance unit: ATR (default) or points (futures traders think in points; the evidence uses ATR).
- A pre-registered on-chart race calibrator (O2a) before first-touch geometry may ever become K4.
- The clock term (E15 D3.3 on fresh data) before any intraday cell adds κ·clk.
- Mobile tooltips: someone with TradingView mobile must check whether label and table tooltips open on tap.

---

## 23. Risks and falsifiers

### 23.1 Risks

| # | Risk | Likelihood | Impact | Mitigation | Detector |
|---|---|---|---|---|---|
| R-1 | Total execution time exceeds the plan limit on 20k-40k-bar 1m charts (the engine now runs on every bar) | medium | the script does not load | the §16.6 ladder; never `last_bar_index` | P6-R1 (user Profiler) |
| R-2 | Compiled size or 1,000 variables per scope exceeded | medium | compile failure | locals inside the engine scope; drop research layers first | user compile |
| R-3 | Over-gating, the "dead indicator": costs block 1m-5m; NORMAL needs ≈ 5,100 bars; most non-preset symbols are INCOMPLETE; the per-level rule | high | the user sees a grey chart | PROVISIONAL default; the status line always says why; the first-run chip says how to enable costs | P6-M2 |
| R-4 | Under-gating on 1h, where costs rarely bind (POOR on 2-14% of bars) | medium | not "rare" | per-level rule, Approaching, cooldown | P6-M2 |
| R-5 | Nearest-pool geometry is worse than random (E17 T6 1h; E16 R10 X3 on BTC) | medium | markers subtract value | the placebo ledger shows it on the chart; the kill rule | P6-M1 |
| R-6 | Green still reads as "buy" | inherent to user decision 1 | users trade a negative-expectancy class | "not an edge" in visible text and alerts; outcome tags; the record beside the placebo | user feedback |
| R-7 | "DS 74" read as 74% | medium | misplaced confidence | the word "rank" is visible; no "%"; tooltip | UX review |
| R-8 | TradingView differs from PineTS (`time_close(htf)`, negative `bars_back`, the 4h anchor, `alertcondition` gating, rollback) | medium | wrong boundaries or repaint | no logic depends on R-11/R-12 constructs; periods from `time[1]` | Bar Replay (user) |
| R-9 | Garbage collection deletes active objects | low | the target vanishes | caps ≤ 80%; owner-held handles; Debug counters | T10 |
| R-10 | The validator passes code that does not compile | high per build | wasted compiles (3 warnings → a 1-hour ban) | PineTS transpile; small steps; desk review for types | user compile |
| R-11 | A pending R10 verdict reverses a dependency | low | text or defaults change | §19.1 isolation | ledger §5 |
| R-12 | The Classic table contradicts a marker | medium | confusion | tooltips on both | UX |
| R-13 | Tooltips not reachable on mobile | unknown | phone users miss the record | status line and alerts carry the honesty words | Q (mobile check) |
| R-14 | Users with different loaded history see different learned numbers | medium | disagreement | bounded windows; n printed | P6-S1 |
| R-15 | Universality unproven (no FX, equity or options data) | certain | unvalidated markets | the OTHER class stays on p₀ + OE50 with "unvalidated market" in K3 tooltips | DATA_CATALOG |

### 23.2 What would make this design wrong (pre-stated falsifiers)

| # | If Phase 6 or the user shows … | then … |
|---|---|---|
| W1 | the marker ledger is worse than the placebo beyond −0.02 R on CME (P6-M1) | markers default OFF on that TF group, and the user is told before release |
| W2 | users read the flat path as broken, or ask for a slope | reopen the sloped bridge as an opt-in, never the default, with its realised record on the line |
| W3 | BALANCED emits ≈ 0 markers per 2,000 bars on 5m-15m CME with typical history | adjust the range requirement or persistence (never the cost check), then re-measure on a fresh period |
| W4 | the K4 gate false-labels > 2% (P6-P1), or never opens on calibrated 1h streams with ≥ 10,000 bars | re-tune the gate inside the pre-registered P1, never by eye |
| W5 | live cone coverage < 0.74 at n_eff ≥ 25 on fresh data | label that pool "≈ x% observed", or widen by a documented factor |
| W6 | E2's or E17's R10 reverses a finding | the tested-record text and the horizon rules change |
| W7 | the Profiler fails even after the ladder | trade reach for speed only through the fixed-date start; principle 4 stays |
| W8 | the TradingView compile or Bar Replay shows a confirmed value changing later | fix before release; no "no repaint" claim |
| W9 | two users with ≥ W_cal + H + 513 bars see different K4 or DS values | the bounded-window implementation is wrong (P6-S1) |
| W10 | the session clause (e′) is almost always the failing clause | the time-of-day level effect is too large to leave out of the model; promote the clock term through E15 D3.3 |

*End of APEX_ARCHITECTURE.md. Every number is quoted from the cited report sections or recomputed from published coefficients ("computed here"). No new experimental result is claimed.*
