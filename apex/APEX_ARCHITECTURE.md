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
- **Not run, and not claimed:** TradingView compile, Bar Replay, realtime alert delivery and the Profiler (no TradingView access); the E13 stress suite on APEX (E13 itself ran on DOL v2 and is R10-verified with corrections, 2026-12-04: 50 scenarios covering 56 of the 60 Part XXI tests; APEX runs it in Phase 6). Every operation count below is a code-count estimate. APEX makes no "non-repainting" claim until the Phase 6 repaint audit passes (row 228; ledger Part 4.2 #17).

---

## 0. Summary

APEX ∞ is one Pine v6 indicator (`apex/APEX_ULTIMATE.pine`, about 3,600-4,000 lines), evolved from DOL v2. It is honest by construction:

1. **Only four things carry measured information:**
   - distance to a liquidity level in ATR (target reach);
   - the volatility regime (the level of that reach probability);
   - time of day intraday (also the level only);
   - the horizon-specific spread of future moves (uncertainty).

   Everything else (structure, sweeps, momentum, volume, HTF agreement, setups, ML) has zero weight in every score, rank, direction, marker and probability (ledger Part 3; E1, E3, E6, E7, E9, E10, E11, E15, E16, E17).
2. **The engine runs on every confirmed bar.** No state depends on `last_bar_index`, every learned quantity lives in a bounded ring, and every stride is keyed on the bar's timestamp. Two charts that load the same window therefore agree, once their liquidity pools agree (pool memory is bounded by distance, not by time; §10.4, P6-S1).
3. **The 26 spec modules run in a fixed topological order.** Seven declared previous-bar edges break every apparent cycle (§3; E-7 added by §20.2 R-71).
4. **The DOL ranking uses a frozen prior only:** the E3 B.7 5m-like curve where it is research-calibrated, the zero-drift reflection prior p₀ elsewhere. On-chart learning (OE50) changes the displayed *level*, never the order or the selection (§8).
5. **Numbers are typed:** K1 score, K2 rank, K3 model estimate, K4 calibrated probability, R realised rate. Every output carries an evidence level L1-L4, and L5 never appears as fact. One formatter is the only code that can print "%" (§7).
6. **K4 appears only after this chart's compound calibration gate passes** for that outcome and horizon. Until then the Classic label reads "Draw Score n (rank)" (§10).
7. **The one forward path is flat at the last confirmed close.** It is the zero-drift Expected Path, the only path with evidence behind it (E1 0/99). It carries the 80% U3 cone, grey in NEUTRAL and in the marker colour while a scenario is live, labelled "no-drift scenario · not a forecast" (§9).
8. **Markers are rare, qualified states, not trade signals.** They appear only when every check passes: the leading destination is approaching, the structural stop is at least 0.5 ATR away, volatility is not expanded and there was no shock, the cost-to-risk ratio is OK (with break costs weighted by survival) in both modes, the decision and entry bars are clear of tier-A events, and the data is sound. There is one marker per (side, level). BALANCED adds the E16 A.6 confirmation (§12).
9. **Each marker prints its plan geometry, break-even rate, zero-edge cost drag and tested record.** The tested record cites E17 T6, E2 C3 and E16. Beside it the chart shows the live record next to a causal placebo ledger under the same E17 T6 fills (§12.8).
10. **Clean / Detailed / Debug views** are available, plus the "Classic DOL look" preset element by element; green/red or blue/red markers; one bundled alert per confirmed bar (§13-§14).

| Budget | Platform limit | APEX design | v2 today |
|---|---|---|---|
| Unique `request.*` calls | 40 (64 Ultimate) | **8** in code (7 `security` calls, R8 inert by default; R7 is one `security_lower_tf` call in the object form, §20.2 R-29; 10 only with R-29's three-scalar fallback) | 8 (7 `security` + 1 `security_lower_tf`: v2 L975-977, 1004, 1019-1020, 1066-1067) |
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
8. **Provisional until R10:** E2 only (E10, E11 and E17 were verified with corrections on 2026-12-04, §1.3); E14 verified with corrections (R10 2026-12-04; offline evidence only, TradingView compile, Bar Replay and realtime alerts NOT RUN); no "no-repaint" claim before VALIDATION_PLAN AC-4 and AC-7 pass (E13 is R10-verified on DOL v2 only, and its C7 replay cannot see commit-vs-reload divergence). Ledger errata: C-27, Part 3.12 clause 4, the break clause, and others (§20).
9. **Three questions for the user** (§22.1).

### 1.3 Verification register used (read 2026-12-03, about 22:00 UTC; reconciled 2026-12-05 with every R10 verdict landed by then, §20.1)

| Exp | R10 | Flag used below | What depends on it while pending |
|---|---|---|---|
| E1, E3, E4, E5 | VC (as read 2026-12-03) | — | — |
| E6, E7, E9, E12, E15, E16 | VC. Last R10 passes: E7, E9 and E16 on 2026-12-03; E6 (final pass, commit 4942c5a), E12 (passes 2 and 3) and E15 (third pass) on 2026-12-04, after this register was first read. No verdict changed. Corrections folded in: E6 and E7 in §6.2, §17.4, §22.2 and §20.1 A-23 to A-29 (E7: the fractal-level hold and "breaks fail" are BTC-only out of sample); E9 (its block bootstrap is anti-conservative on short segments, and the 24 H = 60 P-ICs fall to 0-13 depending on the null) in §20.1 A-32; E12 (presets by `syminfo.type` and exchange prefix, the `time_close` break boundary, early closes not modelled, malformed event lines counted) in §8.2, §11 and §20.1 A-42; E15's raw-PoT over-confidence covers only the analytic driftless PoT, §8.2; E16: 1 INVERSE_CONTEXT (TC_RETEST 1h, a BTC 1h nearest-pool-target effect, worse than random) + 58 DROP, with EX_STRUCT 15m a knife-edge DROP | — | — |
| **E8** sessions, time, level types | **VC** (R10.6 "confirmed with corrections, no verdict changes", 2026-12-03; landed after the ledger; its holdout is a replication and its power limits are in §20.1 A-30, A-31) | — | nothing; the ledger's E8 provisional flags (C-24, parts of C-02) are cleared |
| E2 BUY/SELL baselines | P (adversarial checks pass; no written R10 verdict as of 2026-12-05) | **[P-E2]** | the E2 C3 sentence in the marker record |
| E10 volume | **VC** (R5 "confirmed with corrections", 2026-12-04: every pre-registered verdict stands; H1.4 passes Holm within Q1 (0.033) but is not significant over all 9 primaries (Holm 0.075); the E5 HOLD base rate −4.8 pp is a tick-grid artefact (−0.95 pp [−2.34, +0.38] on the grid); HF3 is +3.4 pp [−1.5, +8.0], Holm 0.573, its lean FX-only and post hoc; the G1 type strings are corrected) | — | nothing; the E10 flag is cleared. Kept: the volume-trust gate (readouts only, weight 0) with the corrected type strings (MATH F-22). The COLLAPSE gate and the interleave detector are not built in v1 (§20.1 A-34) |
| E11 MTF, intermarket | **VC** (R6 "confirmed with corrections", 2026-12-04: the nulls A1-A4, C1, C3, C6 and the leak measurement reproduce; λ = 0, `[1]` + `lookahead_on`, SMT weight 0 and the reference defaults stand; C2's OOS rows are 40.4% of the sample that discovered the effect, so C2 is not an independent confirmation and its grade stays weak; A3's wrong sign is p 0.086 with 1-week blocks) | — | nothing for v1; the E11 flag is cleared. Kept: BALANCED abstention at A_c = −1 (an accuracy-neutral product choice, which R10 confirms) and the §5.4 ρ priors (not corrected). The sister-swept term is RESEARCH and not built in v1 (§21, §22.2) |
| E14 Pine prototypes | **VC** (R10 2026-12-04: every verdict reproduces in PineTS; corrections: P2's h = 10 CI [0.736, 0.806] includes 0.80, the register IDs are OT §5 R-13 (a)-(c), P3's last-bar label was an unlabelled live preview, the P6 240 leak control was exercised at 2 of 3 prefix cuts); TradingView compile, Bar Replay and realtime alerts NOT RUN | — (Pine mechanics read "PineTS only; TradingView NOT RUN") | every Pine mechanic stays unverified on TradingView until the user's compile and Bar Replay (§19.1) |
| E17 horizons, targets | **VC** (R10 + independent second pass R10b, 2026-12-04: confirmed with corrections; TEST evaluated twice (C2), the C1 SE p-values and the C4 invalidation choice post-TEST, and Swing "H = 60 acceptable" a post-TEST judgement, all disclosed) | — ([P-E17] resolved 2026-12-05) | nothing pending. Corrections folded in: the T6 sentence (net R CI below 0 in 22 of 32 cells; 1h vs matched random also at H = 40; §12.7); per-instrument cone coverage (CME 5m-1h cone capped at H ≥ 40, §6.3); I1-I4 "no evidence beyond geometry", not "no information" (§9.5); Swing usable H 20-120 on TEST (§17.2) |
| E13 stress suite | **VC on DOL v2** (R10 2026-12-04: all 50 scenarios and every check reproduce bit for bit; corrections: S43/S48 plant no level at 20,000.00, so they do not exercise repeated sweeps of one level; C7 cannot see commit-vs-reload divergence; C8's shortfall from 1.0 is tick-grid rounding); **not yet run on APEX** | — | release; any "no repaint" wording waits for VALIDATION_PLAN AC-4 and AC-7, the static lints (§7.3 L-TIME, L-REQ) and the user's Bar Replay |
| Atlas red-teams and data lab (R5 atlas 11, R6 atlas 09, R7 atlas 14/15, R9b offline toolchain, D1) | red-teamed with corrections; the toolchain's third pass added H-17 (offset plots compared at their computing bar) and H-18 (lint severities) on 2026-12-04 (commit 1ffeb99) | — | no on-chart constant rests on the atlas 11, 09 or 14/15 tables: they are design rationale only (MATH A2; §6.3 Hys-B note; DATA_LIMITATIONS N19, N20). D1: one vendor for every CME root, roll tables complete for five roots only, the M2K window post hoc (DATA_LIMITATIONS §4). The harness and data changes reach Phase 6 through VALIDATION_PLAN Deviations DEV-1 to DEV-12 and BUILD_PLAN G1 and the milestone gate |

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
| 09 | Volatility Engine | TR slot table (≤ 1h: 48 slots × 20 sessions); Hys-B state, dwell; shock clock | M02, M12 slot | own | pct_ds (≤ 1h) or pct_raw (> 1h); cone tercile g (pct of A/C over 500); `vState` ∈ {WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2} (§20.2 R-73); `shockAge` (TR ≥ 3·A[1]) → M16, M17, M20, M23 | 97-107 | new (E14 P4) |
| 10 | Volume Engine | volume slot table | M01, M12 | own | wV trust weight (E10 VC; type strings per MATH F-22); RVOL; THIN (readouts only) → M22 (THIN multiplier context), M25 | 12-13, 108-119 | profile L1064-1098 removed |
| 11 | Auction Engine (OPTIONAL-OFF) | session profile rows from chart bars ≤ 1h | M02, M10, M12 | own | "estimate" VA/POC context row; no targets, no path cost → M25 | 114-116 | `f_profile` L1506-1537 re-homed |
| 12 | Session Engine | session trackers; calendar trackers; per-day exactness cache; break calendar | M01, M02, M13 (D/W/M tuples, LTF arrays) | own | session H/L final at the close of the bar containing the session end, flagged EXACT / APPROX; PD/PW/PM; OR15/30 (OFF); slot index; THIN_WINDOW; scheduled breaks in the plan horizon with bar offsets (a break that starts exactly at the decision bar's `time_close`, e.g. the 17:00 ET halt after the 16:55 5m bar, belongs to this plan, never to the next day's; MATH F-24) → M04, M09, M10, M22 | 40-41, 122-130 | `f_rangeTrack` L859-885; `f_sessTrack` L887-915 |
| 13 | Higher-Timeframe Engine | TF ladder; last valid tuples; new-period flags | inputs, M01 | — | R1-R7 tuples (§16.1); row states s_k and quality q_k; HTF pivots and FVG; PD/PW/PM; new periods from the request's own `time[1]` → M03, M04, M07, M12, M18, M25 | 3-5, 131-137 | L61-96, L975-1007, `f_tfSafe` L581 |
| 14 | Intermarket & Events | parsed event array (≤ 200); optional reference cache | inputs, M12 | own | event state per bar (tier A-FOMC / A / B); `evDecision`, `evEntry`, `evInH`; list state {OK, EMPTY, STALE} with the parse count (n read, m rejected; §11.3); optional reference readout q_ref (OFF) → M22, M23, M24, M25 | 138-146 | new |
| 15 | Feature Registry | `fxReg` (≈ 30 `Feat`) | M01-M14, M16 | — | one typed snapshot per bar (value, group, L, dq, directional weight 0) → M25, M26 | 235-236 | new |
| 16 | Regime Engine | — | M08, M09, M10 | — | descriptive label "volatility · trend · abnormal"; regime-change event; Q_reg for FQS → M20, M23 (EXPANDED permission only), M25 | 97, 102-103, 106 | new |
| 17 | DOL Ranking | selection memory (best per side, challenger counters); Draw Score ring (500 × 2) | M02, M04-M07, M09, M21 constants | M21 read API (OE50 shift); own selection | per candidate: d, `pPrior` (K3), rank per side (K2); best target per side; leading destination; Approaching (derived state 5); Draw Score DS± (K2); first-touch geometry (K3, Detailed); ETA50; probe candidates → M18, M20, M21, M22, M23, M25 | 147-160 | `evaluate` L696-738; steps 17-19 L2123-2249 |
| 18 | Directional Engine | — | M03, M13, M17 | — | structure state (context, "not a forecast"); MTF consensus A_c (readout; BALANCED abstention input (E11 VC)); first-touch tilt tiltUp = P_up/(P_up + P_dn) from MATH F-34 (K3, never called "directional score" in the UI; §20.2 R-80) → M23, M25, M26 | 177, 34, 152 | D vector L2085-2093 removed |
| 19 | Setup Engine | setup-tag ring (64) | M03, M06, M07, M12, M17 | — | setup-family tags (continuation / reversal / range / expansion / destination) as reason codes; never BUY/SELL → M25, M26 | 178-179, 184 | new |
| 20 | Forecast Engine | cone rings (8 anchors × 3 terciles); sorted mirrors at k = H; coverage ring | M02, M09, M01 (`integInH`) | own history (`close[k]`, `atr[k]`, `g[k]`) | Expected Path ≡ C_t; q10/q50/q90 at anchors; cone status; M_{H,g}; EM_H; live coverage; FQS (K1) → M22, M23, M25 | 189-202 | `f_reachD` L1447-1462 replaced |
| 21 | Calibration Engine | prior constant tables; pending probes; calibration block ring; gate state; drift-audit state | M17 (probes, at issue), M09 (tercile), M12 (session bucket), `ta.highest/lowest(·, H)` | own rings | **read API** `f_pPrior`, `f_shift(bucket)`, `f_isK4`; resolve step (top of bar) and issue step (bottom of bar); gate state per (outcome, H); intervals; scorecards → M17 (t), M25, M26 | 161-176, 232 | surface L1152-1154, L1387-1423; ledger L1157-1172 |
| 22 | Risk Assessment | — (pure function per bar) | M02, M03, M04, M10, M12, M14, M17, M20 | — | structural stop I per side; c (ESTIMATED / MANUAL / INCOMPLETE); CRR, CRR′, CMR, CMR_H, RR gross/net, BE, drag, L_real; `tradeState` per side ∈ {INCOMPLETE, POOR, MARGINAL, OK} with reason → M23, M25 | 203-212 | `f_invalidation` L1465-1487 |
| 23 | Signal Engine | signal machine (§6.5); pending confirmation; live scenario; cooldowns; marked-level set (200 keys); marker, mirror and placebo ledgers | M01, M09, M13, M14 (§20.2 R-92), M16, M17, M18, M20, M22 | own | Q± predicates; marker events; scenario state; first failing check (reason code); ledger records and verdicts (R, never fed to calibration) → M24, M25, M26 | 180-188 | new (E14 P5) |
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

M02 → M01 → M13 → M12 → M14 → **M21 (resolve)** → **M06** → M03 → M07 → M04 → M05 → M08 → M09 → M10 → M11 → M16 → M15 → M17 → M18 → M19 → M20 → M22 → M23 → **M21 (issue)** → M24 → (last bar only) M25 → M26. Exception: M25's label pools (markers, outcome tags, ghosts, outcome traces) are created inside the engine at the event bar (§4.3 V4), so their x is the event bar; everything else in M25 runs on the last bar (RT_pine).

Spec numbers do not follow this order:
- M13 runs before M03 because the HTF tuples feed structure.
- M07 runs before M04 because imbalance targets are inserted through M04's API.
- M06 runs before the inserts of the same bar (edge E-5 below).

### 3.3 The seven declared previous-bar edges (every apparent cycle is broken by one; E-6 added by RT_pine, E-7 by §20.2 R-71)

| Edge | Apparent cycle | How it is broken | Causality argument |
|---|---|---|---|
| E-1 | M17 ↔ M21 | M21 is split into a **read API** (declared in §12 of the file, reads `var` blocks), a **resolve** step at the top of the bar and an **issue** step at the bottom. M17 reads the shift as of the resolutions applied at the top of bar t | a probe resolves only at t₀ + H from bars ≤ t (cohort-delayed, E4 §6.3) |
| E-2 | M06 ↔ M17 | M06 owns the price-event states (touch, sweep, reject, reclaim, accept, consume, invalidate, expire). M17 owns only the **derived** state 4 ↔ 5 (Active ↔ Approaching) after it computes `pPrior` | both use bar-t data; M17 runs after M06 |
| E-3 | M20 ↔ M23 ↔ M25 | M20 outputs geometry and n_eff only. M23 reads n_eff and EM_H. M25 applies the colour from M23's scenario state | one-way: M20 → M23 → M25 |
| E-4 | M23 → M23, M17 → M17 | cooldowns, pending confirmation, challenger counters and the marked-level set read only `var` state from earlier bars | memory is bounded: cooldown 6 bars, challenger 1-2 bars, confirmation 1 bar |
| E-5 | M04 ↔ M06 | M06 steps the pool **as it stood at the end of bar t−1**. Candidates inserted by M04 at bar t enter the lifecycle at t + 1 | for chart pivots and sessions the confirming bar lies inside the level's own window, so it cannot trade through the level. **This does not hold for levels that arrive with a new period** (R4-R6 PD/PW/PM, R1/R2 HTF/STF pivots and HTF FVGs appear on the first chart bar of the new period, outside their window). Those are **guarded at insertion** (v2 `f_pushExt` `high <= px` L1305, `f_anchorScan` validity L1243-1246, HTF FVG `hOk` L2044): a level whose arrival bar already traded through it (BSL `high > P`, SSL `low < P`, zone re-entered) is not inserted and its key goes to the dead-keys ring (RT_pine; DOL_V2_MIGRATION AI-1). This corrects D1, whose topological list put M06 after M04 while its step list ran M06 first |
| E-6 | M09/M10 slot tables ↔ §10 global series | the TR and volume slot tables are `var` arrays written by M09/M10 in engine step E8; the deseasonalised ratio, its RMA14 and `ta.percentrank` (and RVOL) are global series (§4.1) evaluated **before** the engine on the next bar, so they read the tables as of t−1 | the slot mean must exclude the current bar's session anyway (F-17: "previous sessions"); the tables are therefore declared in §10 of the file, before the series that read them (RT_pine) |
| E-7 | M04 ↔ M17 | M04's budget trim (E6) never removes the incumbents T₊/T₋; it reads them from M17's `var` selection state as M17 left it at the end of the previous engine bar (§20.2 R-71) | M17 runs at E10, after M04, so t − 1's selection is the only causal value; a replaced target stays protected for at most one more bar |

No other back-edge exists. Phase 5 enforces this with the forward-reference lints and a review of every `var` read (BUILD_PLAN step gates).

---

## 4. Data flow

### 4.1 Global scope, every bar (Phase A)

Every history-dependent built-in is called here, unconditionally, so none is called conditionally (CW10003; E14 E.4):
- `ta.atr(14)`, `ta.rma(tr, 100)`, `ta.atr(200)`;
- `ta.percentrank(·, 500)` ×2 (pct_ds or pct_raw, and the tercile series);
- the p = 3 and p = 5 fractal pivots in MATH F-08's form (`ta.highest/lowest(·, p)` and their `[p + 1]` reads; leftmost wins by construction, so no post-filter on `ta.pivothigh`'s undocumented tie rule is needed);
- hiH = `ta.highest(high, H)`, loH = `ta.lowest(low, H)` (probe resolution; read as hiH[j] after a skipped engine bar);
- ER20 inputs; `ta.change`;
- all eight requests (§16.1).

Plain history reads (`close[k]`, `atr14[k]`, `g[k]`) are allowed inside the engine block.

### 4.2 The confirmed-bar engine (Phase B: `if barstate.isconfirmed and dataOK`)

| Step | Module | Work | Replaces v2 |
|---|---|---|---|
| E0 | 02, 01 | units; dq states; warm-up (bar count ≥ 513 for the 500-bar percentile, E14 Addendum A); integrity ring. **`dataOK` does not contain the warm-up** (RT_pine): it is "required inputs valid" (OHLC and `time` non-na, A computable). Warm-up is the separate flag `warm` that gates probes, the DS ring, the placebo and the Q check (N0), so the lifecycle, cone rings and slot tables run from the first bars | gate L1646, `inCalc` L1647 removed |
| E1 | 13, 12, 14 | new-period flags from `time[1]`; q_k; session trackers finalise at the containing bar; D/W/M levels; event state for t, the entry bar and (t, t + H] | L975-1062 |
| E2 | 21 resolve | resolve every pending probe whose bars since issue j′ = `bar_index` − bar₀ ≥ H: y = 1{hiH[j′ − H] > P} (BSL) or 1{loH[j′ − H] < P} (SSL), with hiH = `ta.highest(high, H)` and loH = `ta.lowest(low, H)` computed at global scope; j′ = H is the normal case, j′ > H happens only after bars on which the engine did not run; a probe whose window holds a HOLE flag is discarded and counted (MATH F-46, AI-8; GAP windows are kept, FORECAST FI-1, RT_math); add to the block of t₀; close and evict blocks; on resolution bars, update OE50 shifts (+ PAV) and the gate from running sums (§10.4) | steps 0 and 2 (L1655-1685) |
| E3 | 06 | **first** the segment-break check (a HOLE on this bar invalidates levels whose window it cuts, before any price event, DOL AI-19: every `lqPool`, `imPark` and `lqWatch` object → 13 with no dead key, `lqReg` dropped silently; §20.2 R-3); then lifecycle on `lqPool`, `imPark` and `lqWatch` as of t−1 (§6.2), new watches appended after the old ones are processed, then the `lqReg` raid-drop (order §20.2 R-7); dead-keys ring (§20.2 R-2) | steps 3-4 (L1686-1728) |
| E4 | 03 | confirm pivots at t = i + p; close-rule events; protH/protL; range box; EQ marks | step 1; `f_structure` on chart |
| E5 | 07 | FVG detect and void merge; mitigation crop; FVG → iFVG; optional OB/breaker; targets via M04 | steps 5-8, 13 |
| E6 | 04 | inserts in the DOL §3.5 order (§20.2 R-4): chart swings, range edges, chart FVG, HTF FVG, registry pushes (STF/HTF pivots, PD/PW/PM, sessions, OR; registry sources reach `lqPool` only through re-entry), registry re-entry then park re-entry, promotion 3 → 4, ejection, budget trim, registry and park caps; merge at creation within 0.10·A; arrival guards (edge E-5); registry re-entry within 10·`atrE` (on τ mod 5 = 0 or on a new entry; never `bar_index % 5`, principle 6); HTF FVG parking; ejection beyond 15·`atrE`; budget trim (farthest first) | steps 9-12, 18 |
| E7 | 05 | per-side sort; bounded-span regions; attributes | step 16 |
| E8 | 08, 09, 10, 11 | ER hysteresis; TR slot update; Hys-B; shock clock; tercile; volume trust and slot table; optional profile | — |
| E9 | 16, 15 | regime label; registry snapshot | — |
| E10 | 17 | d, `pPrior`, ranks; best per side with challenger (FAST 1 bar, BALANCED 2); leading destination; Approaching; DS ring push; first-touch geometry (only when Detailed or Debug is on); ETA50 | steps 17, 19 |
| E11 | 18, 19 | structure state; A_c; setup tags | step 14 removed |
| E12 | 20 | cone ring appends for 8 anchors; k = H sorted-mirror update; coverage origins and scoring; FQS; EM_H | — |
| E13 | 22 | stop per side; c; CRR; survival-weighted break cost → CRR′; CMR, CMR_H; RR, BE, drag; events → `tradeState` | `f_invalidation` |
| E14 | 23 | resolve live scenario and open ledger records (O7); BALANCED pending confirmation; Q± predicates; transitions; marker records; reason code; placebo and mirror opens | — |
| E15 | 21 issue | on τ mod S_p = 0: one probe per side per bucket (nearest eligible candidate; role 1 = T_σ, §20.2 R-20) with the frozen p^disp | step 20 |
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
| §00 | Header | `//@version=6`; licence; honesty statement with the NOT RUN list; `indicator("APEX ULTIMATE", shorttitle = "APEX", overlay = true, behind_chart = true, max_bars_back = 500, max_lines_count = 500, max_boxes_count = 500, max_labels_count = 500, max_polylines_count = 10)`; `max_bars_back(time, 5000)`; comment ledgers of requests, plots and drawings | — |
| §01 | Constants | `ST_*` (14 states), `KD_*`, `SRC_*`, `NK1..NK4/NKR`, `LV1..LV5`, `RC_*` reason bits, `N_*` abstention codes, `DQ_*`, colour constants, prior coefficient tables | all |
| §02 | Inputs and effective settings | 11 groups (§17.5); preset resolution (`eff*`), TF ladder, H and its derived constants (S_p, W_g, W_cal, W_blk, anchors), style data | 13, 25 |
| §03 | Types | `Liq`, `Watch`, `Region`, `Zone`, `Ext`, `Probe`, `Trade`, `Scen`, `Marker`, `Feat` (§6.1) | 04-07, 20-23 |
| §04 | Pure helpers | erfc/Φ, p₀, first-passage race (v2 L425-499, μ = 0); logit; overlap-aware interval; normal-mixture CS bound u(v); `f_tag`, `f_fmtProb`, `f_fmtNum`; `f_tfSafe`, `f_tfLabel`; timestamp helpers; cost presets; asset class and TF group | 02, 17, 21, 22, 25 |
| §05 | Methods | `Liq.nearEdge/distance/touched/tradedThrough/key/sameAs`; `Zone` helpers; ring helpers | 04, 06, 20 |
| §06 | Series functions | `f_structure` (12 shifted outputs), `f_htfFvg`, `f_ctxH` (structure + FVG + `time[1]`), `f_ctxS` (structure + `time[1]`), `f_rangeTrack`, `f_sessTrack` | 03, 07, 12, 13 |
| §07 | M02/M01 series | TR, A, Ā, ATR200, `atrE`, lvr, u, TV, GAP, HOLE, `stdChart`, warm-up | 01, 02 |
| §08 | Requests | R1-R8 with the budget comment; derived s_k, q_k, new-period flags; event-list parse on `barstate.isfirst` into `var` arrays **declared here** (§11 comes later, and Pine has no forward references; RT_pine) | 13, 14 |
| §09 | Session series | slot index; per-day session bounds via `timestamp(tz, …)`; exactness test; trackers; PD/PW/PM; OR; break calendar | 12 |
| §10 | Context series | pivots (F-08 form: `high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)`, no reliance on `ta.pivothigh`'s tie rule, MATH AI-14); displacement; raw FVG booleans; ER20; **the M09/M10 slot-table `var` arrays, declared here** (edge E-6), then the TR slot ratio and RVOL; percentranks; Hys-B inputs; tercile; shock; volume trust; hiH/loH = `ta.highest/lowest(H)` | 03, 07-11, 21 |
| §11 | State | every other `var` collection and scalar (§6.3) | 04-07, 17, 20-24 |
| §12 | State helpers | M04 insert/merge/anchor; M05 region builder; M06 `stepLife`; M21 read API; M22 cost and survival helpers; M23 ledger helpers | 04-06, 21-23 |
| §13 | Engine | `if barstate.isconfirmed and dataOK`: E0-E17 | 01-24, 26 |
| §14 | Live | `…Live` readouts (provisional sweep tag); never written to `var` | 06, 25 |
| §15 | Alerts | `alert()` dispatch from confirmed flags; 15 `alertcondition`s at global scope | 24 |
| §16 | Visuals | V1-V3 | 25 |
| §17 | Debug and data window | dashboard; ≈ 18 typed data-window plots; gated `log.info` | 26 |

**Pine scoping rules this layout must respect (RT_pine; docs `writing_scripts/debugging.md`, `limitations.md`):**
- **A function or method cannot reassign a global variable** of a fundamental type (`int`, `float`, `bool`, `string`, `color`); it can only mutate collections and UDT fields through their references. The §12 state helpers therefore mutate arrays and UDT objects only. Module scalars that a helper must change (id counter, cooldowns, challenger counters, scenario state, gate state) live as fields of one `var` UDT object per module (e.g. `var M17State s17 = M17State.new()`), or are assigned inline in §13. A helper that "sets `leadSide`" compiles only in that form.
- **No forward references.** §04-§06 helpers and methods come before the §07 series and the §11 state, so they read no global declared later: A, C, the tick size and any state they need are arguments (`Liq.distance(c, a)`, not a read of `atr14`). The exceptions in this table (slot tables in §10, event arrays in §08) exist for the same reason.
- **1,000 variables per scope.** The confirmed block of §13 is one scope; nested `if` blocks and functions are their own scopes. Each engine step E0-E17 is a function or method call (or its own nested block), so no single scope collects the locals of all eighteen steps (§16.5).
- **History-dependent built-ins** (`ta.*`, `[]` on a function's own locals) stay at global scope (§4.1); inside §13 only history reads of global series (`close[k]`, `atr14[k]`, `g[k]`, `hiH[j]`) appear. Any offset that can grow after load stays ≤ 500 (`max_bars_back = 500`): k ≤ H ≤ 120, the anchor scan ≤ 300, late probe resolution j′ − H ≤ 400 (else the probe is discarded).
- **Z-order is script-wide:** `behind_chart` (default `true`, stated explicitly in the `indicator()` call) puts every drawing behind the candles, which is what the iFVG row of §13.2 asks; Pine has no per-object z-order.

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

- **Identity across runs:** the key triple (kind, `math.round(price / syminfo.mintick)`, `formT`), never `id`. Alerts, the marked-level set, the dead-keys ring and ledgers all use it (atlas 18 F19 (c)). **The key is frozen at creation** in an added field `int keyTk` (the price in ticks at insertion): an outward merge or a zone crop moves `price`/`top`/`bottom` but never the key, so a merged pool cannot earn a second marker or a second alert (RT_pine; DOL AI-7, DOL_V2_MIGRATION AI-3). The DOL specification's other additive fields (`oTop`, `oBot`, `lastTouch`, DOL AI-8) are adopted with it.
- **Duplicates:** merged at creation within 0.10·A of a live same-side level (E6 D.1, v2 `f_findLiq/f_mergeAt` L1183-1230). The merge keeps the outer price and counts `eqCount`. v2's tier upgrade becomes an attribute only.
- **Formation window** (§20.2 R-93): two added fields, `int wT0` and `int wT1`, hold the window [wT0, wT1) of a range edge and of a registry, session, prior-period, STF or HTF level (wT0 = `formT`). They are set at creation, carried by the registry `Ext` into re-entry, and never changed by a merge. R-11's same print and R-67's window start wS read them.

**Other types:**

| Type | Purpose | Fields (abridged) | Cap, eviction |
|---|---|---|---|
| `Watch` | post-sweep bookkeeping, states 7b → 9/10/12, up to 2 + 11 bars | key triple, side, price, `ts`, `pen` (max penetration / A), `k` (closes since ts), `st`, `accBar`, `gap` | 32, FIFO |
| `Region` | M05 price region | side, lo, hi, centre, nMembers, nIndep (distinct formT), srcMask, touches, dAtr, primary member key | ≤ 40, rebuilt each bar |
| `Zone` | FVG / OB / iFVG tracker (v2 L368-379) | v2 fields + `ce`, `formAtr`, `mitig` (0 none / 1 touch / 2 CE / 3 full), `nMerged`, owned box handle | FVG 60, OB 30, iFVG ≤ 10 |
| `Ext` | external registry entry (v2 L382-389) | v2 fields + `formT` | 60; **evict the farthest in `atrE`** (replaces v2's evidence-free tier-decay key, L1975-1984) |
| `Probe` | calibration probe (§10.3) | side, bucket b, key, price P, d, `pDisp` (frozen displayed value), `pPrior`, τ₀ (issue timestamp index), bar₀ (issue `bar_index`; differences are reload-stable, so resolution counts bars, not τ), issue `time`, tercile g, session bucket s, role (1 = that side's best target) | pending ≤ 14·(⌈H/S_p⌉ + 1): 182 at H = 60, worst 210 at H = 40 |
| `Trade` | O7 ledger record (marker, mirror or placebo) | role, side, emit bar time, entry (set at the next open), T, I, c, S (R unit), status, exit, netR, bars | open ≤ 64; closed results in rings of 300 per role |
| `Scen` | the live scenario shown on the chart | side, key of T, T, I, C_emit, emit time, H, state | one |
| `Marker` | drawn marker and its outcome tag | side, emit time, label handle, tag handle, trade id | 50 FIFO (label deleted with its record) |
| `Feat` | registry row | name, group, L, dq, value, wDir (always 0.0) | ≈ 30, built on bar 0 |
| `QBuf` | one cone ring with an optional sorted mirror (E14 P2) | `ring`, `sorted`, `head`, `cap`, `mirrorOn` | 24 objects (8 anchors × 3 terciles), cap W_g = 33·H each |

- **Calibration blocks** are one flat `array<float>` with a fixed stride of 144 values per block: the 142 statistics of §10.4 plus the `bar_index` of the block's first and last issue bar (MATH F-49). Pine has no fixed-size struct arrays, and a flat array keeps memory predictable.
- **Cone rings** are separate `QBuf` objects, so no single array approaches the 100,000-element limit.

### 6.2 The 14-state liquidity lifecycle (spec §7.4; E6 Part D; C-15)

States: 1 Discovered, 2 Provisional, 3 Confirmed, 4 Active, 5 Approaching, 6 Touched, 7 Swept (7a unconfirmed intrabar tag, 7b confirmed), 8 Rejected, 9 Reclaimed, 10 Accepted beyond, 11 Partially consumed, 12 Consumed, 13 Invalidated, 14 Expired. APEX ULTIMATE's 10 names are aliases.

**Representation:**
- States 1-2 are not pool objects. They are the running extremes of open windows (developing day/week/session H/L in M12) and, optionally, provisional pivots with 1…p−1 right bars. They are display-only in Detailed, labelled "provisional", and never ranked.
- State 7a is a `…Live` display flag computed from committed pool state, never written to `st` (E6 B.4: closes back inside 49-51% of the time).
- Terminal states (8, 9, 12, 13, 14) remove the object from `lqPool`/`lqWatch` and append one event (alerts, ghosts, reason codes). **The dead key** (§20.2 R-2; DOL §5.2):
  - It is pushed only on a first trade-through (7b, 8), on zone delivery (12 by Z3) and on an arrival-guard rejection (edge E-5).
  - It is never pushed at 9, at 10, at 12 after acceptance (AH), at 13 or 14, on a registry raid-drop or on an eviction.
  - The ring holds 64 keys, FIFO, never the same key twice. Its one write path is `f_pushDead`.
  - It stops a traded level from re-entering through the registry (v2 step 4 L1722-1728). Ejected or trimmed registry-backed levels re-enter under their key.

**Transitions** at a confirmed close. A = ATR14 at the previous close; P = level price; BSL shown, SSL mirrored; ts = the first bar with `high > P`.

| From → to | Owner | Condition | Side effect |
|---|---|---|---|
| 1/2 → 3 Confirmed | M03, M12, M13 | pivot gets p right bars; window/session/HTF bar closes | `confT = time_close`; merge if within 0.10·A of a live same-side level |
| 3 → 4 Active | M04 | point levels: the first engine bar after insertion that survives E3. Zones (FVG, OB) also need the origin lockout clear (zones only, §20.2 R-1; DOL Z1-Z2, v2 L726-730): chart zones `bar_index − confBar ≥ 3` and `maxAway ≥ 1`; HTF zones `maxAway ≥ 1` | eligible for ranking in states 4, 5, 6, 11 when 0.25 ≤ d ≤ 6 (§20.2 R-15) |
| 4 ↔ 5 Approaching | **M17 (derived)** | `pPrior(d̃, H) ≥ 0.5`, for every pool object in 4/5; d ≤ 0.33·H^0.57 only as a guard while `pPrior` is na (never binds; counted; §20.2 R-17); optional "imminent" d ≤ 0.18 | reason code only |
| 4/5 → 6 Touched | M06 | `high ≥ P − tick and high ≤ P` | `touches`, `lastTouch` (attributes, DOL §5.2); a touch moves and updates only states 4, 5 and 6, never 3 or 11 (§20.2 R-6) |
| 3/4/5/6 → 7b Swept | M06 | `high > P and close > P` at ts (state 3 included: a level inserted on the previous engine bar and traded through at this E3 leaves the target set like any other, DOL L7; §20.2 R-56); GAP flag if `open > P` (no sweep evidence) | leaves the target set; `Watch` created; one event per side per bar |
| 3/4/5/6 → 8 Rejected | M06 | `high > P and close ≤ P` at ts (state 3 included, DOL L6; §20.2 R-56); label WP if pen < 0.33·A, else SR | terminal; event |
| 7b → 9 Reclaimed | M06 | first close ≤ P at k = 1 or 2 (N = 3 closes including ts) | terminal; event |
| 7b → 10 Accepted beyond | M06 | closes > P at k = 0, 1, 2 (K = 3) | `accBar` = the engine bar of k = 2 (= ts + 2 when no bar was skipped; k and j count engine closes, §20.2 R-7) |
| 10 → 9 (label FB, failed breakout) | M06 | a close ≤ P within M = 11 bars after `accBar` | terminal; event |
| 10 → 12 Consumed | M06 | no such close for 11 bars | terminal |
| zone → 11 Partially consumed / 12 Consumed | M06/M07 | DOL Z1-Z6 govern (§20.2 R-6): from 3, 4, 5, 6 or 11 on `high > P` (BSL side), fill ≥ δ = 0.5 (CE, fixed; no input) → 12 Consumed (delivered); else → 11 with the crop (v2 L1693-1704). Each repeated crop is an 11 → 11 event; parked zones take Z2-Z4 only | 11: range cropped, zone stays live; 12: terminal, dead key |
| any → 13 Invalidated | M04 (ejection, E6); **M06 (segment break, start of E3; §20.2 R-3)** | ejected beyond 15·`atrE`; segment break: a HOLE bar (M01) sends every `lqPool`, `imPark` and `lqWatch` object to 13 and drops `lqReg` silently, with no dead key | terminal, or parked: an ejected HTF zone records 13, then enters `imPark` with `st` 3, keeping `maxAway`, `fill` and its key (v2 L1717-1719; §20.2 R-6) |
| any → 14 Expired | M04 | budget trim beyond 40, farthest first, never T₊/T₋, ties: the larger key goes (§20.2 R-4); a park eviction beyond 30 (a registry eviction has no event, §20.2 R-6); optional age cap (default none) | terminal (a resource rule, not evidence: E6 B.6); registry-backed levels can re-enter |

**Invariants** (asserted in Debug; E6 D.3):
1. A pool produces at most one sweep event, because its first trade-through ends its life as a target.
2. Candidates merge at creation within 0.10·A. On a creation bar no new point candidate lies within 0.10·A_t of a live candidate of its merge class, and no two live objects ever share a key. Later pairs within 0.10·A (A grew, or an outward merge moved a price) are reported, not violations (§20.2 R-8).
3. Aggregates (alerts, reason codes) take one event per side per bar: the event of the object with the lowest rank at t−1, by DOL §5.4 (§20.2 R-5).
4. No transition writes any score, rank, direction or probability.

**Universal parameters** (E6, verified on 5m-1h): N = 3, K = 3, M = 11, d_app(H) = 0.33·H^0.57 ATR, a pooled fit (β universal; the per-TF d50/d80 are universal in 6 of 8 (H, quantile) cells, not d50 at H = 5 or d80 at H = 20; E6 R10, 12-04) (1.82 / 2.70 / 3.40 / 4.01 / 4.56 / 5.05 at H = 20 / 40 / 60 / 80 / 100 / 120; RT_math corrected 4.55 / 5.06; E6 fitted it on H ≤ 20, so H ≥ 40 is extrapolated, MATH AI-7), display boundary 0.33·A, no evidence-based expiry. v2's `liqEvt` is deleted (row 68).

**Cost:** `stepLife` is O(1) per candidate; the lifecycle is O(P + W) = O(40 + 32) per bar. Removals use descending loops guarded by `size() > 0`.

### 6.3 Other state machines

**Volatility regime, Hys-B (M09/M16; E4 §6.1; C-01).** π = pct_ds on charts ≤ 1h (TR divided by the mean TR of the same 30-minute slot over the last 20 sessions, RMA 14, percentile over 500 bars); π = percentrank(A, 500) above 1h, and on a ≤ 1h chart with no session template, where `slotIdx` is na and RVOL and THIN are na too (§20.2 R-28).
- States WARMUP → {COMPRESSED, NORMAL, EXPANDED}.
- Enter COMPRESSED at π ≤ 15 and leave at π > 35. Enter EXPANDED at π ≥ 85 and leave at π < 65.
- Dwell 10: no transition is evaluated until the dwell counter reaches 10, so the minimum completed run is 11 bars (E14 P4).
- Hys-A (20/30, 80/70, dwell 5) is an input for 1h-like charts.
- pct_ds stays WARMUP until every slot used in the last 500 bars has ≥ 5 sessions of history (E4's tested imputation: ratio 1.0 below 5; the slot mean uses min(n_j, 20) previous sessions; MATH F-17, AI-5). RT_pine changed this from "≥ 20 sessions", which contradicted BUILD_PLAN S9 and needs ≈ 28,100 bars on CME 1m and ≈ 6,000 on 5m, more than a 5,000-bar (Basic) or 10,000-bar chart loads (`limitations.md` "Chart bars"). Even at 5 sessions 1m needs ≈ 7,400 bars, so Scalping markers on 1m need a ≥ 10,000-bar plan (`APEX_DATA_LIMITATIONS.md` §6). N0 prints the binding counter ("volatility slots 3/5 sessions"), not only the 513-bar count. The condition is read per bar as "every one of the last 500 engine bars read a slot with ≥ 5 sessions", and once met it is **latched**. Hys-B is fed π masked to na until then, and π is read only once its 500-bar window holds no na (§20.2 R-32).
- Quantitative consumers read the continuous percentile. The label gates exactly one thing: no marker in EXPANDED.
- **Why Hys-B and not atlas 09's z-hysteresis axis (C-01, decided):**
  - Hys-B is pre-registered and R10-verified in E4: states last 1.6-3.9× as long as on shuffled data, with 17-22 switches per 1,000 bars (ledger row 97). It is also parity-tested in Pine (E14 P4, 0 mismatches in PineTS; E14 VC, TradingView NOT RUN).
  - The z-hysteresis axis (deseasonalised z of ln L_f/L_s, ±0.43 / ±0.30, dwell 3) is a study-level design (atlas 09 #4, R6) that was never compared with Hys-B. Its R10 review found that the tested code had no minimum dwell. It also found that ±0.43 are terciles only under normality, which holds only approximately: on 7 series, skew −0.18 to +0.51, excess kurtosis +0.24 to +0.80, state shares 0.26-0.40. Hys-B's percentile thresholds are distribution-free.
  - Neither state carries forecasting weight, and Hys-B's only effect is the marker block above, so the choice carries little risk.
  - VOL-X11 (VALIDATION_PLAN RT-1) compares the two; v1 changes only if Hys-B is dominated.

**Cone status (M20).** n_eff = count(R_{H,g_t})/H:
- n_eff ≥ 25 → NORMAL;
- 10 ≤ n_eff < 25 → PROVISIONAL (dashed, labelled);
- n_eff < 10 → NONE ("not enough history for a range");
- U0 (pooled over terciles, "not regime-adjusted", same thresholds on the pooled count) when the current tercile's ring has n_eff < 10 but the pooled count reaches 10. While g itself is warming up no ring receives appends, so there is no band at all (MATH AI-6; FORECASTING F-40).

On 15m-30m with H > 20 the status is capped at PROVISIONAL (E17 B1 T5: NQL_15m fails the band rule at H ≥ 40 on TEST, also per dataset, R10.5). **On EQIDX and ENERGY charts from 5m to 1h with H ≥ 40 the status is also capped at PROVISIONAL**, labelled "range provisional beyond 40 bars on CME 5m-1h (E17)" (decision 2026-12-05). Evidence: E17 R10.5/R10b found per-dataset DEV-fitted bands outside the ±5/±8 pp rule on TEST in every CME 5m set at H ≥ 40-60 (0.69-0.75 at H = 120, tercile minima 0.57) and on CME 1h (YM_1h at every H, 0.70-0.76; ES_1h at H = 10-80; CL_1h at H ≥ 40), and E17 Part D item 5 [R10b] says to treat the CME 5m/1h cone beyond about 40 bars as provisional. E1's trailing-window coverage (0.776-0.799 at c ≥ 25) is pooled and post hoc, so APEX's own window is not established per instrument either. The cap lifts per root and TF only when VP-D4 shows live coverage within ±5 pp pooled and ±8 pp per tercile at n_eff ≥ 25 on fresh data. With "Range needed for markers = Full", no CME 5m-1h marker appears at H ≥ 40.

**Calibration gate per H (M21; §10.5; one gate on the O5 window, §20.2 R-89):**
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
- **Subsystem level**, for the chip: OK 0, DEGRADED 1, BLOCKED 2, WARMING 3, for the subsystems price, volatility, costs, events, volume and feed (§20.2 R-73, R-74).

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
| coverage ring | M20 | ⌈25·H/S⌉ origins (≤ 334) | — |
| pending probes | M21 | ≤ 182 (H = 60, 80, 120), 196 (H = 100), worst 210 (H = 40) | — |
| calibration blocks | M21 | B_max × 144 (142 stats + 2 bar stamps); B_max ≤ 253 by the W_blk floor of §10.4 → ≤ 36,432 floats | §10.4 (RT_pine: without the floor, Custom H = 5 with W_cal = 20,000 on a 4h or daily chart needs 1,002 blocks = 144,288 floats, over the 100,000-element limit) |
| Draw Score ring | M17 | 2 × 500 + a sorted mirror of ≤ 1,000 | — |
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
// The ONLY functions that may emit a percent sign (§20.2 R-41). f_fmtProb formats K4 only ("64% ±6");
// it returns "" for K1-K3, for R and for L1/L2 measurements, so a fabricated percentage cannot render.
f_fmtProb(float p, int k, float hw) =>
    k == NK4 and not na(p) and not na(hw) ? str.tostring(100 * p, "0") + "% ±" + str.tostring(100 * hw, "0") : ""
// R values always carry their interval and n (§7.1): "51% [40–62] · n 80".
f_fmtR(float p, float lo, float hi, int n) =>
    not na(p) and not na(lo) and not na(hi) ? str.tostring(100 * p, "0") + "% [" + str.tostring(100 * lo, "0") + "–" + str.tostring(100 * hi, "0") + "] · n " + str.tostring(n) : ""
```

Lints run at every Phase 5 step (`apex/APEX_TESTS/phase5/lint_apex.sh`, created in BUILD_PLAN S0):
1. **L-PCT:** the character `%` appears in no string literal except inside `f_fmtProb` and the R formatter `f_fmtR` (§20.2 R-41) and **one whitelisted `const string` in §01 that names the cone band** (e.g. `BAND_TXT = "80% range"`, used by the input title, the status line and the cone tooltip "80% of closes H bars ahead fell inside this range"). The band level is a quantile definition, not a probability; without this exception the lint blocks text that §9.2, §13.1 and §17.5 require (RT_pine; FORECASTING FI-10). Format strings such as `"#.##%"` and `format.percent` count as `%`.
2. **L-WORDS:** none of the L5 words, nor "accuracy", "win rate", "edge" outside the R-verdict builder, "high probability" or "strong".
3. **L-LBI:** no `last_bar_index` and no `calc_bars_count` inside §13 (the engine) or in any `var` assignment.
4. **L-TIME:** `timenow`, `barstate.isrealtime`, `barstate.isnew`, `barstate.ishistory` and `varip` appear only in the delayed-feed display helper and the `…Live` section (E13 R10.3: the offline tick replay cannot see commit-vs-reload divergence, so this lint is its offline check).
5. **L-REQ:** every `request.*` sits in §08 at global scope; none uses `lookahead_off`; every `request.security` expression is `[1]`-shifted (APX3/APX7). **Exception:** R7 `request.security_lower_tf` returns the chart bar's own intrabars unshifted by design; the lint instead checks that its arrays are read only inside the §13 confirmed block and that its timeframe argument is **not** wrapped in `f_tfSafe` (which would turn a lower TF into the chart TF). The lint also counts ≤ 8 calls and ≤ 60 tuple elements (§20.2 R-29: R7 is one call in the object form; ≤ 10 calls only if R-29's three-scalar fallback is recorded in the STEP_LOG).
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
| HTF | s_k, q_k, A_c (M13, M18) | 0 (λ = 0) | none | BALANCED abstention at A_c = −1 (product choice, accuracy-neutral) | E11 §9.2 (VC) |
| TREND / MOMENTUM | ER20 state (M08) | 0 | none | none | E9 (0/38; 2.6 effective dimensions) |
| VOLUME | wV, RVOL, THIN (M10) | 0 | none | gates volume readouts only | E10 (Q1-Q4 null; VC) |
| AUCTION | VA/POC estimate (M11, OFF) | 0 | none | none | E10 Q3 |
| INTERMARKET | events (M14); reference (OFF) | 0 | none in v1 (the sister-swept shift is RESEARCH, §21) | events | E11 C2 + R10 (weak, not an independent confirmation); E12 C5 |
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
- **Ranking band:** candidates in states 4, 5, 6 or 11 with 0.25 ≤ d ≤ 6 (E3 candidate domain; §20.2 R-15; DOL §8.1). A retained out-of-band incumbent (§8.3) is ranked at d̃ and listed. Ejection beyond 15·`atrE` is a resource rule. v2's `maxATR` 10 and the `minDistATR` taper are removed.

### 8.2 The prior hierarchy (C-03 resolution)

For candidate i at bar t and horizon H:

```
cell(𝒞, 𝒢, H) = RESEARCH  if 𝒞 ∈ {EQIDX, ENERGY} and chart TF ≤ 15 min and H = 60 and lvr is valid
               = NONE      otherwise                                   (no cell is VALIDATED at launch)

RESEARCH:  η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr,   d̃ = clamp(d, 0.25, 6),   p_prior = 1/(1 + e^(−η))   (E3 B.7 5m-like, side term 0)
NONE:      p_prior = p₀(d̃, H) = 2·Φ(−d̃ / (0.625·√H)), the same d̃                                                             (E4 §6.3; regime-blind)

(RT_math, with DOL §16 AI-4: both cells read the clamped d̃. With unclamped d a target retained at d < 0.25 would give p₀ → 1 as d → 0 and an infinite logit in the Draw Score ring; with d̃ the largest p₀ is 0.971 at H = 120. Candidates in the 0.25-6 band are unaffected.)
```

- **Asset class 𝒞** from `syminfo`: the root sets apply only when `syminfo.type == "futures"` (a stock whose root is CL or ES is OTHER; E12 R10 pass 2, NYSE:CL). EQIDX = futures roots {ES, MES, NQ, MNQ, YM, MYM, RTY, M2K}; ENERGY = {CL, MCL}; METALS = {GC, MGC, SI}; CRYPTO = `syminfo.type == "crypto"`; OTHER = everything else.
- **The RESEARCH curve** is monotone decreasing on [0.25, 6]: its turning point d* = exp(−β1/(2β2)) = 0.05 ATR (D2, recomputed). Its leave-one-instrument-out level was within ±4.3 pp on 6 of 6 held-out instruments (ECE 0.02-0.05; E3 B.7). It is a K3 "research-calibrated on CME index/energy futures 5m, 2025-26" estimate, never K4 by itself (C-05).
- **Not used at launch:**
  - The 1h-like curve. It is ≈ 78% BTC rows, and leave-one-out under-predicts CME 1h by 6.6-10.5 pp. The CME 1h lvr weight is "not established" (E3 R10.2 #2).
  - Any curve at H ≠ 60, rescaled by √H or not. Used unrescaled, a 5-bar surface under-predicts at 60 bars by 42-45 pp (E17 B2); √H rescaling is less bad but still fails: rescaled 5-bar bands cover 0.71-0.78 and fail the tercile criterion on 5m/15m/1h, and the √H touch formula L1 over-predicts by 4-6 pp at H ≤ 20 (E17 Part D item 1 [R10]). Every H gets its own fitted cell.
- **Adding a cell later** (VALIDATED, or more RESEARCH cells, e.g. per-H tables from E17, VC; fitted and checked per instrument, because E17's pooled calibration hides per-dataset failures on TEST: L2 in 29 and F3 in 24 of 136 dataset × H cells, mostly CME/CL 1h, R10.5) goes only through the export protocol: logistic MLE with date-clustered SEs on the data lab, then on leave-one-instrument-out **and** a fresh period:
  - abs(CITL) ≤ 0.03, slope ∈ [0.8, 1.2], ECE ≤ 0.05;
  - per instrument, abs(CITL) ≤ 0.05;
  - block-CI BSS > 0;
  - d* < 0.25.

  SHA-256 of the data and code goes into `APEX_CHANGELOG.md` (D2 §5.1). This is an offline data task (BUILD_PLAN S10 builds the table structure; the exports are a Phase 6 task) and never blocks Phase 5.
- **OE50 is ON for every cell at launch**, because every cell is NONE or RESEARCH (§10.3). K4 comes only from the chart's own gate.
- **Implementation of p₀ (RT_pine; MATH AI-4, DOL_V2_MIGRATION AI-8):** a dedicated uncapped `f_p0(d, H) = 2·f_phi(−d / (0.625·math.sqrt(H)))`. v2 `f_pot` must **not** be reused for the prior: it caps at 0.95 (L461), which ties every candidate within ≈ 0.30 ATR at H = 60 in the rank and clips the DS logits, and its `sig` argument is the per-bar σ (it multiplies by √h itself), so passing 0.625·√H would scale by √H twice. `f_raceH` (first touch, survival N(k)) takes the per-bar σ₁ = 0.625.
- **Never displayed:** v2's PoT in any form. Its default is the "Empirical" blend: the analytic PoT with drift weight 0.5 blended with this symbol's empirical hit rate (prior strength 30), PoT horizon 30, cap 0.95 (v2 L194-200, 1425-1433). E15 D3.1 tested only the analytic driftless core (HEUR0, μ = 0): calibration slope 0.51-0.73, in range on 0 of 12 datasets. The default blend itself was never tested (E15 R10.7), so its removal rests on E1's 0 of 99 drift tests and rows 96, 161, 224, with E15 as evidence for the analytic core only.

### 8.3 Ranking, leading destination and Approaching (frozen inputs only)

- **Within-side rank (K2):** eligible candidates (states 4, 5, 6, 11) in the band, ordered by `pPrior` descending, ties by smaller d, then smaller key (§20.2 R-15, R-17). lvr is common to all candidates at a bar and the curve is monotone, so this is the distance order: nearest first (E3 B.6). Rank 1 = the side's **best target** T_σ.
- **Display stability:** a challenger replaces the incumbent after leading for 2 confirmed bars in BALANCED (1 in FAST), or immediately when the incumbent dies (row 154; v2 L2204-2211 minus the killzone multiplier). The update is the pure function MATH F-30b (§20.2 R-23).
- **Retention** (DOL §8.3, AI-4; §20.2 R-16): the incumbent stays T_σ while `st` ∈ {4, 5, 6, 11} and 0 ≤ d ≤ 6.6, d = 0 included (a level at d = 0 is touched, not traded). Leaving the d band while `st` stays in {4, 5, 6, 11} is a "band" death (`tgtChgWhy` 5). A state exit takes the code of its transition: 2 lifecycle (7b, 8, 12, or 13 by segment break), 3 ejected (13), 4 trimmed (14). When both happen on one bar, the state exit's code is used (§20.2 R-21, R-62).
- **Leading destination:** side σ leads when T_σ exists and either T_−σ does not exist or pPrior(T_σ) > pPrior(T_−σ) + 1e-6 (MATH F-31; §20.2 R-17). Equal priors mean no leading side. With the same curve on both sides this is the nearer target in ATR. It is described as "the nearer liquidity is above/below", never as a forecast: toward-nearest *travel* is 49.4-53.0% (E3 H1b), and the nearer level wins the first-touch race 66-70%, within 2 pp of geometry (E8 P1c; E3 H1a).
- **Approaching (derived state 5):** `pPrior(T, H) ≥ 0.5`. The d ≤ 0.33·H^0.57 clause is only a guard for an na `pPrior` (§20.2 R-17). The forms agree: at H = 60 the RESEARCH curve crosses 0.5 at 3.40 ATR (at lvr = 0; 3.02-3.81 for lvr from +0.3 to −0.3), p₀ at 3.27 ATR, and E6's d50 is 3.40 ATR, an extrapolation, since E6 fitted d50 = c·H^β on H ≤ 20 only. The fallback never binds: without a valid lvr the cell is NONE and p₀ exists whenever d does (MATH AI-7, RT_math).
- **No learned state enters selection** (principle 10). This fixes D1's ranking on OE50-shifted values and D3's approaching clause switching to K4.

### 8.4 The Draw Score (K2 · L4)

```
η*_σ,t = logit pPrior(T_σ) at bar t                       (best target per side, frozen prior)
𝓡     = ring of η*_{+1,u}, η*_{−1,u} for the last 500 confirmed bars after warm-up (≤ 1,000 values)
DS_σ   = round(100 · #{x ∈ 𝓡 : x ≤ η*_σ,t} / #𝓡)           "DS —, ranking warms up" while #𝓡 < 100
```

- **Meaning:** "this target is easier to reach within H bars (by distance and volatility regime) than DS of every 100 leading targets this chart showed over the last 500 bars". It is an order statistic, not an outcome frequency: a near target in a quiet regime can read DS 95 while its K3 estimate is ≈0.85.
- **Keyed per prior source:** values enter the ring only after warm-up (bar ≥ 513). A change of H, asset class or TF recomputes the chart and empties the ring. The prior cell is evaluated per bar: a RESEARCH chart whose lvr is na on a bar (an invalid A or ATR100) uses p₀ on that bar, the flip is counted (Debug), and the ring is **not** emptied (§20.2 R-22).
- **Ring window and logit** (§20.2 R-18): one slot per `bar_index` in [t − 499, t]. A bar without an engine run, or a side without T, leaves its slot empty. Bar t is included. DS is computed on warm engine bars only. η* = logit(clamp(pPrior, 1e-6, 1 − 1e-6)) in both cells, and DS is rounded half up (`math.round`).
- **Rejected alternative:** "Draw #r of N" (D1) always reads "#1" for the leading target, so it carries no information.
- **Cost and Pine form (RT_pine; DOL AI-6):** DS is needed on every confirmed bar (data-window plots 7-8, §13.6), so the ring keeps a sorted mirror: each bar removes the two values leaving the ring (`array.binary_search_leftmost` finds an equal element, then `array.remove`) and inserts the two new ones (`array.insert` at `array.binary_search_rightmost`), O(log n) searches plus native shifts of ≤ 1,000 elements. The count #{x ≤ v} is i + 1 when i = `array.binary_search_rightmost(sorted, v)` lands on an element equal to v, else i. **`array.binary_search_leftmost` alone is wrong here:** it returns "the last element less than v, or 0 if v is below the first element", so it is off by one and ambiguous at the bottom of the ring (docs `reference/array.md`).

### 8.5 First-touch geometry and ETA (K3, Detailed/Debug only)

- **Zero-drift two-barrier race** for the best targets at distances a (up) and b (down), per-bar sd σ1 = 0.625 ATR (E4 R4), using v2 `f_raceH` with μ = 0:
  - Π(a, b; H) = probability of hitting +a before −b within H;
  - P↑ = Π(a, b)/(Π(a, b) + Π(b, a));
  - N = 1 − Π(a, b) − Π(b, a), "neither within H".
- **Display:** the joint triple, which sums to 1: "▲ first ≈0.50 · ▼ first ≈0.28 · neither within 60 bars ≈0.22 est. (distance race, zero drift)" (a = 3.23, b = 5.03 ATR). P↑ is a Debug value, labelled "▲ first, of races decided within 60 bars ≈0.64". (RT_math pass 2: the earlier line put the conditional P↑ = 0.64 beside the unconditional N = 0.22, so a reader would infer ▼ first = 1 − 0.64 − 0.22 = 0.14, while Π(b, a) = 0.28.)
- **Never** on markers, never in alerts, never called "directional score" in the UI, never K4 in v1 (no race gate is built). E17 D.2 forbids first-passage numbers as win or direction probabilities: as a win probability, BSS −0.30 to −0.39 at H = 5.
- **ETA50** = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d, H′) ≥ 0.5}, else "> 120 bars". It is coded as the grid int, 999 for "> 120 bars" (a censored label, never averaged or plotted as bars), and na with no target (§20.2 R-63). Labelled "model, unconditional". It replaces v2's survivor-biased ETA|hit (row 157).
- **Cost:** the first-touch race is computed on the last confirmed engine bar only (≤ 400 series terms × 2), on the raw d of both T, na without both. ETA50 (8 p₀ evaluations) is computed on every engine bar and shown in Detailed and Debug only (§20.2 R-19).

---

## 9. Forecast and uncertainty (M20; E1 §11; E17 B1-B4, D.4-D.7)

### 9.1 The one path

- **Expected Path P^E_t(k) = C_t for k = 0…H**, exactly the last confirmed close. It is the zero-drift forecast and the only path that is scored (E1: 0 of 99 pre-registered tests beat it; regression, momentum, target-bent and state-drift paths are worse; E17 D.4 agrees at every horizon).
- **It is not the rolling q50.** E1 §8.1 shows the trailing q50 carried the development-period rally (CME 1h q50 exceedance 0.41-0.43 at k = 120), so a q50 line could slope while its label denies drift. This fixes D1 §12.4 and D3 §3.3.2.
- **Drawn** as one polyline, `xloc.bar_index`, from the last confirmed bar to x0 + H, dotted:
  - grey #8A8F98, width 2, when no scenario is live;
  - the marker colour, width 3, while a scenario is LIVE (§12.6).
- **Path-end label** (always visible, small, muted): "no-drift scenario · not a forecast". Its tooltip: "Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) · colour = live qualified state, not a predicted direction [L4]".
- **Not built in v1:** the sloped "scenario bridge" (D2 §7.2, D3 §3.3.7). Its slope encodes no measured information. It overshoots typical targets (M_{H,g} ≈ 3.2-3.6 ATR at H = 60 against targets of 1.6-2.4 ATR). It would sit on a class with negative tested expectancy (E2 C3 −0.086 R; E17 T6: no positive net R in any of 32 horizon × timeframe cells, CI below 0 in 22). It is reopened only if the user asks after seeing the product (falsifier W2, §23).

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
  - On every confirmed bar and each k: s = t − k. Skip if A_s ≤ 0 or na, if g_s is na, or if a HOLE lies in (s, t] (GAP windows are kept: the tested U3 and the E4 probes kept them, and E17 cut segments only at data holes and rolls, so dropping the largest genuine moves would make the band and the calibration sample unlike the tested ones; FORECAST FI-1, RT_math). GAP stays a marker data check (N3). Otherwise append z = (C_t − C_s)/A_s to R_{k,g_s}.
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
  - PROVISIONAL: dashed outline, labelled "range provisional (n_eff 14)" (expected coverage ≈ 0.74-0.80, E1 §11.5), or under a §6.3 cap "range provisional beyond 20 bars on 15m (E17)" / "range provisional beyond 40 bars on CME 5m-1h (E17)" (no expected coverage is claimed for capped cones: E17's per-dataset out-of-sample coverage there fell as low as 0.69 on CME 5m-1h and reached 0.85 on NQL_15m, R10.5);
  - NONE: no band, "not enough history for a range (needs ≈ N more bars)", with N = 10·H − Σ_g size(R_{H,g}): each bar appends one origin, and the U0 band appears when the pooled count reaches 10·H. The per-tercile count 3·(10·H − size(R_{H,g_t})) is the N7 marker reason, because the V check needs the current tercile itself at PROVISIONAL (RT_math pass 2; at H = 60 with 500 pooled and 170 in the tercile, these are 100 vs 1,290 bars);
  - U0: "not regime-adjusted".
- **Wording:** "80% of closes H bars ahead fell inside this range": a statement about this chart's past (the band is the q10-q90 of past H-bar moves), not a promise. The cone tooltip adds "past coverage on this chart, not a promise: out of sample, coverage ran lower on some markets in testing (CME 5m beyond 40 bars, CME 1h: as low as 0.69; E17)", with no "%" outside the whitelisted phrase (L-PCT). Never "the path stays inside": only 17-59% of paths stay inside throughout (E17 D.5). Calibration rests on E1's and E17's pooled results; per dataset, E17's DEV-fitted bands failed the ±5/±8 pp rule on TEST in 49 of 136 dataset × H cells (R10.5), hence the CME cap in §6.3.
- **History needed in the current tercile** (≈ 75·H + 500 + H bars for NORMAL; ≈ 30·H + 500 + H for PROVISIONAL):

| H | 20 | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|---|
| NORMAL (n_eff ≥ 25) | ≈ 2,000 | ≈ 3,500 | ≈ 5,100 | ≈ 6,600 | ≈ 8,100 | ≈ 9,600 |
| PROVISIONAL (n_eff ≥ 10) | ≈ 1,100 | ≈ 1,700 | ≈ 2,400 | ≈ 3,000 | ≈ 3,600 | ≈ 4,200 |

### 9.3 Magnitude, self-check and Forecast Quality

- **M_{H,g}** = median abs(z) of R_{H,g}. **EM_H** = A_t·M_{H,g_t}. While the k = H ring has n_eff < 10, EM_H falls back to A_t·0.42156·√H, labelled "model" (§20.2 R-37) (the zero-drift median abs move with σ1 = 0.625). EM_H feeds CMR and the horizon cost check (§11). It replaces E12's per-hour EM_H, so one distribution serves both (D2 D-12).
- **Live coverage self-check** (R · L2):
  - Origins every S = max(1, round(H/12)) bars, keyed on τ: freeze (q10, q90) at k = H for g_t.
  - At t + H, score cover = 1{q10 ≤ z ≤ q90}, below and above.
  - Ring of the last ⌈25·H/S⌉ origins (≈ 25 independent horizons; rounded **up**: at H = 40, S = 3, rounding to nearest gives 333 origins and n_eff 24.975, so the readout would never leave "calibrating"; FORECAST FI-2, RT_math). ĉ overall and per tercile, with a Wilson interval on n_eff = count·S/H.
  - Detailed shows "range check: 77% [58-89%] inside the 80% band (last 25 horizons)" (the Wilson interval inline, produced by the R interval formatter that `f_fmtProb` calls, so §7.3 L-PCT holds) once n_eff ≥ 25, else "range check: calibrating". Its tooltip says what the readout cannot do: at n_eff 25 only ĉ ≤ 0.643 or ≥ 0.957 is distinguishable from 0.80 (at 50: ≤ 0.689 / ≥ 0.911), so a reading near 80% does not confirm calibration, and the 0.69-0.75 out-of-sample coverage E17 found on CME 5m beyond 40 bars would usually go undetected (FORECAST §4.2; E17 R10.5).
- **FQS** (spec "Forecast score", K1, Debug and tooltip): FQS = 100·Q_n·Q_cov·Q_data·Q_reg, where
  - Q_n = min(1, n_eff,cone/25), with the cone's n_eff = size(R_{H,g_t})/H;
  - Q_cov = max(0, 1 − abs(ĉ_s − 0.80)/0.10) with ĉ_s = (n_eff,cov·ĉ + 25·0.80)/(n_eff,cov + 25), with the coverage n_eff = count·S/H (two different samples; FORECAST FI-3, RT_math);
  - Q_data = 1 − the share of the last H bars with an integrity flag;
  - Q_reg = 1 if the tercile is unchanged for ≥ H/6 bars, else 0.8.

  It never uses directional or MTF agreement (C-29).

### 9.4 Horizon identity

Every ring, prior cell, gate, record and Draw Score ring is keyed by the selected H. Changing H makes Pine recompute from history, so no state crosses horizons (E17 D.1; P3 of D2).

### 9.5 Scenario display lifecycle and visible invalidation (C-09; E17 B3, D.7; VC)

A scenario exists only while a marker's record is LIVE. Its defining condition is its boundary I.

| Event on a confirmed bar | What the trader sees |
|---|---|
| marker emitted | marker; path and cone in the marker colour; target line solid; invalidation line "INVALIDATION 21,346.25 · 2.1 ATR"; status "▲ BUY STATE · not an edge" |
| stop touched (low ≤ I for BUY; a gap through I counts) | "✕" tag at I at this bar; path grey **dashed** for ⌈H/6⌉ bars; status "✕ BUY state invalidated at 21,346.25"; plan lines removed |
| target traded through by one tick | "✓" tag at T at this bar; path grey; target label "PDH ✓ swept" for 3 bars |
| H bars elapsed | "EXP" tag at the close; path grey |
| an opposite marker emits | "↺" tag; the new scenario takes over the display; the old ledger record keeps resolving under O7 |
| structure break, opposing sweep with displacement, shock, regime change (I1-I4) | **no withdrawal**: a reason code only. On TEST none passes the pre-registered withdraw test (O1 0/16 at H = 60; O2 0/48; E17 B3). That is absence of evidence, not proof of none: I3 (shock) leans negative (negative in all four families at H = 60, n.s.; at H = 120 unadjusted CIs exclude 0 on 1m/5m/15m, Holm n.s.; WF-dev 10 of 48 O1 tests significant vs 1 of 48 on TEST; E17 R10). The cone re-anchors anyway, and the shock window blocks new markers |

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
- **Issue:** at most one probe per side per bucket, the nearest **eligible** candidate (states 4, 5, 6, 11; §8.1) in that bucket, so ≤ 14 per issue bar (§20.2 R-20). The probe freezes (side, b, key, P, d, `pDisp` at issue, `pPrior`, τ₀, tercile g, session bucket s, role). Role 1 = T_σ while T_σ is eligible: in T_σ's bucket the probe is T_σ itself, also during a challenger period and when a nearer candidate is in that bucket (§20.2 R-64). There is no role-1 probe while T_σ is none or lies outside [0.25, 6] (retained incumbent). `pDisp` uses the O5 shift of bucket b(d̃) (§20.2 R-20; DOL AI-5).
- **Resolution** exactly H **bars** after issue (`bar_index` − bar₀ = H; τ is calendar time and must not be used to count bars, because it advances across session breaks), even after an early hit (E4 BB50c): y = 1{`ta.highest(high, H)` > P} for BSL or 1{`ta.lowest(low, H)` < P} for SSL. On that bar the built-in covers exactly (t₀, t₀ + H], so resolution is O(1) with no per-bar tracking (D2 §5.3). If the engine did not run on that bar (`dataOK` false), the first later engine bar resolves it with the shifted read hiH[j′ − H] / loH[j′ − H] (§4.2 E2; j′ − H ≤ 400, else discarded); a probe whose window holds a HOLE flag is discarded and counted (MATH F-46) (GAP windows are kept: the tested U3 and the E4 probes kept them, and E17 cut segments only at data holes and rolls, so dropping the largest genuine moves would make the band and the calibration sample unlike the tested ones; FORECAST FI-1, RT_math).
- **Pending queue** ≤ 14·(⌈H/S_p⌉ + 1): 182 at H = 60, worst 210 at H = 40. The queue is FIFO by issue bar, so each bar checks only its head.
- No probes are issued before warm-up (bar ≥ 513), so one run never mixes prior sources.

### 10.3 OE50 level learner, with a monotone projection

Over the sliding window 𝒲, for each bucket b:

```
n_b, K_b = Σ y, E_b = Σ p_prior        (sums from the block ring, §10.4)
shift_b  = (K_b − E_b) / (50 + n_b)    (m = 50; E4 §5.4, §6.3)
p_disp   = clamp(p_prior + shift_{b(i)}, 0.01, 0.99)
```

- **Monotone projection** (D2 D-15, untested): apply weighted pool-adjacent-violators (weights 50 + n_b) to the seven **shifts** so they never increase with b. Because p_prior decreases with d, this guarantees that a farther target never shows a higher value than a nearer one for every lvr. (The earlier text applied PAV to p_disp at the bucket midpoints; that leaves jumps at bucket edges, e.g. p_disp(1.7499) = 0.712 < p_disp(1.7501) = 0.782, MATH AI-2, EX-18, so the Debug monotonicity invariant would fire. Adopted by RT_pine.) This is a structural display constraint, not an isotonic recalibration: no map from p to y is fitted.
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
- **The window 𝒲** = the closed blocks whose span lies in the last W_cal bars, plus the open blocks. Each block also stores the `bar_index` of its first and last issue bar (stride 144), because τ is calendar time and advances across weekends, halts and holidays without bars, so window membership is decided by bar_index_t − lastIssueBar ≤ W_cal (bar differences are reload-stable; MATH F-49).
- **Units of the block length (RT_pine).** Block index = floor(τ₀ / W_blkτ) with W_blkτ = ⌈W_blk / ρ_tpl⌉ τ-units, where ρ_tpl is the session template's share of calendar time that carries bars (crypto 1.0; CME futures 0.68; FX 0.71; RTH-only equities intraday 0.19; daily charts of 5-day markets 0.71; weekly and above 1.0). Keyed on τ alone (as first written), a block on CME 1h holds ≈ 0.68·W_blk bars and on a 1h RTH equity chart ≈ 0.2·W_blk, so up to 5× more blocks fall inside W_cal than B_max allows.
- **Ring capacity** B_max = ceil(W_cal / W_blk) + 3, with the floor **W_blk ≥ ⌈W_cal / 250⌉** (added by RT_pine), so B_max ≤ 253 → ≤ 36,432 floats in one array. Without the floor, Custom H = 5 on a 4h or daily chart with W_cal = 20,000 needs 1,002 blocks = 144,288 floats, which exceeds the 100,000-element collection limit and halts the script. The floor only lengthens blocks (≥ 40 bars at W_cal = 10,000), which keeps G ≥ 25 and is conservative for the between-block variance. **Hard guard:** if the ring is full when a block opens (an unlisted session type, holidays), the oldest block is evicted and a Debug counter records the shortened window; the array never grows past B_max.
- **Running sums, not recomputation (RT_pine).** The window keeps one accumulator vector of the 142 statistics: a resolved probe adds to its block and to the accumulator; an evicted block's vector is subtracted (142 operations); the between-block variance uses running Σ S_g², Σ S_g·N_g and Σ N_g² over closed blocks (V = G/(G − 1)·(Σ S_g² − 2ē·Σ S_g N_g + ē²·Σ N_g²)), kept per group (overall, terciles, sessions, role-1, prior-only). The gate is then O(142) per resolution bar. The text first said "recomputed over the ring, O(B·10)": a full pass is B × 142 reads (≈ 18,000 at H = 20 on 1h every 2 bars; ≈ 36,000 every bar at H = 10), which would dominate §16.4. An optional full recompute at each block close (amortised ≤ 450 reads per bar) bounds floating drift.
- **Why blocks:** the gate needs only additive statistics and a between-block variance, so no per-record storage is required. Two charts with ≥ W_cal + H + 513 bars loaded hold identical blocks (principle 6) **provided their candidate pools agree**, which removes E14 E.3's start-point divergence from the learner itself. Caveat (RT_pine): probes are the nearest pool candidates, and the pool's memory is not bounded in time (an unswept HTF pivot or PMH from long before W_cal stays while it is within 15·`atrE`), so parity is measured by P6-S1, not guaranteed by construction. For the target plots, P6-S1 attributes pre-start and unit-straddle disagreements under §20.2 R-67 (VALIDATION_PLAN DEV-50), and the user is told where the chart's history starts (R-69).
- **Window size from clause (c)'s arithmetic:**
  - Calibrated displays with p(1 − p) ≈ 0.21 need n ≥ 790 / 5,180 / 8,950 resolved records at deff = 1 / 5 / 8 (D2 §5.5, re-checked here: at n = 5,180, deff 5, u/n = 0.0500).
  - With ≈ 7 occupied buckets per issue bar (a design assumption that Phase 6 measures), 8,950 records need ≈ 1,280 issue bars, so W_cal ≥ 1,280·S_p.
  - **Per-cell arithmetic (RT_math, computed here; it binds since §10.5 (e)/(e′) are equivalences):** a tercile holds ≈ 1/3 of the records, so at ≈ 7 occupied buckets per issue bar and H = 60 the default W_cal = 10,000 (≈ 14,000 records, ≈ 4,700 per tercile) supports K4 only while deff ≲ 4.6. deff 5 / 8 need W_cal ≈ 11,100 / 19,200 for S = 0 exactly, and ≈ 16,200 / 27,500 for an even chance under sampling noise. W_cal = 20,000 supports deff ≲ 8.3. Session cells on ≤ 1h charts are thinner still (a bucket with 20% of records needs 5/3 of the tercile figure). The default stays 10,000: P6-P1 chooses among 5,000 / 10,000 / 20,000 on its pre-registered grid (W4), and the zero-drift simulation measured deff 2.2-3.8 for the probe layout alone, before volatility regimes.
  - **W_cal = max(10,000, 1,300·S_p) bars** (10,000 for H < 90, i.e. every grid H ≤ 80; 10,400 at H = 100, 13,000 at H = 120; MATH AI-3). The input range is 5,000-20,000.
  - On shorter charts the window is all available bars, and every learned number prints its n. TradingView loads at least 5,000 / 10,000 / 20,000 / 25,000 / 40,000 bars on Basic / Essential-Plus / Premium / Expert / Ultimate plans (`limitations.md` "Chart bars"), so the full window (W_cal + H + 513 ≈ 10,600 bars at H = 60) needs Premium or above; `APEX_DATA_LIMITATIONS.md` §6 lists what each plan can show.

### 10.5 The K3 → K4 gate (one gate per H on the O5 window: clause (f) grades the role-1 subset and O1 reads the O5 shift, §20.2 R-89; C-04, re-derived)

Statistics over 𝒲, on the **frozen displayed values** p̂ = p_disp at issue:
- n records, k = Σy, S = Σ(y − p̂);
- G closed blocks, E_g and N_g per block, ē = S/n, where E_g = Σ(y − p̂) over block g is the **residual** sum (the S_g of §10.4's running sums; MATH §A8). It is not §10.3's E_b = Σ p_prior: read as expected hits, V would measure the spread of block sizes, not of calibration errors (RT_math pass 2);
- V = G/(G − 1)·Σ_g (E_g − N_g·ē)²;
- deff = max(1, V / Σ p̂(1 − p̂)) (the floor keeps few or negatively correlated blocks from loosening clauses (a), (g) and the K4 interval below iid; MATH AI-11, RT_math);
- u(v) = √((v + ρ)·ln((v + ρ)/(ρ·α²))) with ρ = 10, α = 0.05: the two-sided normal-mixture confidence sequence (Howard et al. 2021, via A13 §3.17; re-derived by RT_math from the mixture martingale √(ρ/(V + ρ))·exp(S²/(2(V + ρ))) and Ville's inequality).

**K4 switches ON** (in this chart, for O5/O1, at this H) only when **all** hold:
- **(a) Sample:** k/deff ≥ 100 and (n − k)/deff ≥ 100; G ≥ 20 closed blocks; resolved span ≥ 1,000 bars; ≥ 500 distinct issue bars (A13 (a); E4 §6.4 counted in bars).
- **(b) Frozen:** the graded number is the bar-close displayed value, uncapped.
- **(c) Calibration in the large, as an equivalence:** abs(S)/n + u(V)/n ≤ 0.05.
- **(d) Weak calibration:** slope b̂ ∈ [0.8, 1.25] from a logistic fit of y on logit p̂ over the 20 logit bins, refreshed every 50 bars (a point estimate, not anytime-valid; A13 R10).
- **(e) Calibrated in the current volatility tercile, as an equivalence** (RT_math): abs(S_g)/n_g + u(V_g)/n_g ≤ 0.05 for g = g_t, with S_g, n_g, V_g from that tercile's records (the per-tercile block sums of §10.4).
- **(e′) Calibrated in the current session bucket**, on charts ≤ 1h, by the same equivalence rule. This guards K4 against the time-of-day level effect, the only E3 secondary effect that survives every R10 correction (5m ΔBrier +55.7e-4), without adding an untested model term (the clock term stays OFF: E15 D3.3 "not deployable").
- *Why equivalence and not "no proven bias" (RT_math).* (e)/(e′) were first written as not (abs(CITL_g) − u(V_g)/n_g > 0.05), which fails open. OE50 corrects only the bucket average, so a prior that is off by ±0.10 in one tercile stays ≈ ±0.067 off in that tercile while clause (c) passes overall. In a zero-drift simulation through this gate (computed here: 150 streams each at 10,000 and 20,000 bars, H = 60, 14 probe slots per issue bar), K4 was ON with the current cell off by > 0.05 in 72-86% of one-tercile ±0.10 streams and 96-99% of one-session ±0.10 streams. That fails P6-P1 by construction, and no W_cal or hysteresis setting repairs it. The equivalence form blocked every one of those streams and was ON at the end of 95% (10k bars) and 100% (20k bars) of calibrated streams. Its cost: each cell needs its own n (≈ 790 / 5,170 / 8,950 at deff 1 / 5 / 8), so K4 appears later and is OFF in thin cells (e.g. the "other" session bucket). That is the honest reading of "calibrated on this chart" for the bar the user is looking at.
- **(f) The selected targets are not proven miscalibrated:** once N_sel/deff ≥ 30, not (abs(CITL_sel) − u(V_sel)/N_sel > 0.05).
- **(g) The displayed target's bucket is supported:** n_b/deff ≥ 150 (E4 §6.4; overall deff, a flagged simplification).

**K4 switches OFF** when (c), (e) or (e′) fails at 0.06, when b̂ ∉ [0.75, 1.33], or when (a) or (f) fails. The hysteresis is untested (A13); Phase 6 P6-P1 measures it.

**No ECE veto in v1** (declared deviation A-6, §20):
- A fixed "ECE ≤ 6 pp" veto would reject a perfectly calibrated display under grid-like probing about half the time: E4 R10 shows a median ECE of 5.5-8.7 pp at 1,000 outcomes for a perfect forecast.
- D2's floor-subtracted version is near-vacuous: at n = 1,000 and deff 5 the floor is 7.6 pp, and it fires only near 9-10 pp of true miscalibration.
- ECE is therefore a Debug **readout**, with its expected noise floor printed beside it. It is shown only with ≥ 2,000 resolved records over ≥ 1,000 bars (E4 §6.4).
- A debiased ECE veto is pre-registered as P6-P1b and is adopted only if its simulated false-veto rate on calibrated streams is ≤ 2% and it lowers the false-label rate on miscalibrated streams.

**Interval next to a K4 number:** max(5 pp, 1.96·√(deff·p(1 − p)/n_b)). It is never narrower than the gate's certified tolerance.

**What availability to expect:** clause (c) alone needs the n above, and with a true CITL of 2 pp, 2,400 / 15,650 / 26,950. K4 is therefore reachable on long, well-calibrated charts, and a 2 pp bias keeps "Draw Score" on screen for a long time: the gate is doing its job. Phase 6 P6-P1 measures availability and the false-label rate of exactly this implementation.
- *Arithmetic notes (RT_math, computed here).* The n above assume S = 0 exactly; a perfectly calibrated display, with its sampling noise, passes (c) with probability ½ only at n ≈ 1,200 / 7,500 / 12,800 (deff 1 / 5 / 8). Clauses (e)/(e′) apply the same numbers to the current cell. Two simulation facts bear on the deff assumption: (i) with zero drift and constant volatility, 14 probe slots per issue bar at S_p = 5 gave deff 3.8 for S over a 10,000-bar window (2.2 with 8 slots), because up- and down-side residuals of one path cancel; a persistent tercile-level bias raised it to 8.6-8.9; (ii) the block variance V under-states Var(S) by 5-9% at W_blk = 120-400 bars when several probes share each issue bar (adjacent blocks share outcome windows), so the CS is ≈ 3-5% narrow; (iii) (RT_math pass 2) the mixture CS is anytime-valid for a cumulative sum, but 𝒲 slides, and a sliding-window statistic is a new sum after each W_cal of bars. Under H₀ with iid residuals, looking every 280 records with a 14,000-record window (`rt_math2_checks.py` R2-8, 2,000 streams), the chance of ever crossing rose from 1.8% over one window to 3.5% over four, against 1.8% for the cumulative sum. This is still below α = 0.05 for the chart lengths TradingView loads (≤ 40,000 bars ≈ 4 windows at W_cal 10,000), but it grows with chart length and in realtime. This is the "block-window approximation of the anytime guarantee" of §19.1. P6-P1's simulator, with regime-switching volatility, measures all three on this implementation and reports the "ever" false-label rate against the number of windows elapsed.

### 10.6 What M21 never does

It never re-ranks targets. It never learns a direction or a feature lift (C-14). It never prints "%" before K4. It never reuses one H's table or gate at another H. It never counts probes as independent. It never gates the race (O2a) in v1.

---

## 11. Risk assessment and tradeability (M22; E12 C1-C5 + R10, VC)

### 11.1 Inputs per side σ at the decision bar t

- **Entry reference** C_t. **Target** T_σ (§8.3), D = abs(T_σ − C_t).
- **Structural stop** I = the nearest opposite-side Active pool (pool sources only; FVG zones excluded) with 0.5 ≤ b ≤ 8 ATR, where b = abs(C_t − I)/A_t. If the nearest opposite pool is inside 0.5 ATR, the next one is used and the tooltip says so.
  - This is E17 A3's nearest-pool geometry (VC: R10b brute-force check, 0 mismatches in 11,695 labels) with A12 §3.14's 0.5-ATR floor: a 1-ATR touch within 60 bars has p ≈ 0.84.
  - With no qualifying pool, the state is INCOMPLETE ("no structural stop"). v2's 1.5-ATR fallback stop is removed (D1 D-8; prohibition 17).
  - S = abs(C_t − I).
- **Cost** c (round trip, price units). c_ticks = s_RT·m + 2·ε·m + 2·F/TV, with m = 1.5 in THIN_WINDOW (16:00-18:00 ET, CME Group futures only: `syminfo.type == "futures"` and a CME, CBOT, COMEX or NYMEX prefix), else 1.0. Percent-fee symbols use c = C·bp/10⁴. The cash-fee term 2·F/TV applies only to futures; in Manual mode every other symbol type uses the percent fee (E12 R10 pass 2: dividing a cash fee by an FX tick value gave EURUSD a cost of 5.76 price units, ≈ 500% of price; the thin multiplier on every symbol gave BTC 13.75 bp instead of 12.5 bp).
  - **Presets by `syminfo.root`, only when `syminfo.type == "futures"`** (E12 R10 pass 2: by root alone, a stock such as NYSE:CL got CL futures costs, 7.8-9.9% of price), labelled ESTIMATED, BASE round trip in ticks: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60. Crypto (only when `syminfo.type == "crypto"`): 12.5 bp; its 5 bp taker fee per side fits perpetual-futures base tiers and understates spot base tiers (≈ 10 bp per side at the largest venue, unverified; E12 C3 R10 note). Scenarios LOW / BASE / STRESS follow E12 C3.
  - Any other symbol is INCOMPLETE until the user enters Manual costs. The four Manual inputs default to 0; Manual c = (s_RT·m + 2·ε·m)·mintick plus 2·F/TV·mintick on futures or 2·bp/10⁴·C_t (bp per side) on every other type, and Manual stays INCOMPLETE while that c is 0 (§20.2 R-75).

### 11.2 Ratios

```
CRR      = c / S                                     the gate under risk-based sizing (default)
N(k)     = 1 − Π(a, b; k) − Π(b, a; k)               zero-drift survival: P(neither T nor I reached k bars after entry), a = D/A, b = S/A, σ1 = 0.625
g_j      = P_thr,j · E[excess_j]  in R               E12 C5 defaults: daily halt 0.02·1R = 0.02 R; weekend or holiday 0.15·1.5R = 0.225 R; RTH-only overnight 0.33·1R = 0.33 R
CRR′     = CRR + Σ_{breaks j in (t, t+H]} N(k_j)·g_j  survival-weighted break cost (k_j = bars from entry to break j; terms with N < 0.005 dropped; ≤ 3 terms)
drag_R   = −CRR                                       zero-edge expected net R per trade in the O7 unit R = S (the unit of the
                                                      live record, the placebo and the quoted E16/E17 records; E12's unit
                                                      R = S + c gives −CRR/(1 + CRR), 0.017 R smaller at 0.14; MATH AI-17).
                                                      RT_math pass 2: not −CRR′. O7 fills a gap through T at the open as it
                                                      does a gap through I, so under zero drift E[gross R] = 0 for any geometry
                                                      and any breaks (optional stopping, MATH §A3; simulated −0.002 ± 0.003 R
                                                      with a 1.5-ATR gap, R2-2). The break term Σ N·g is the expected loss
                                                      beyond the stop: a loss tail, offset on average by gaps through T. E12
                                                      T3d validated the drag without it (RSK-03). It stays in the CRR′ gate as a
                                                      deliberate tail-risk permission (E12 C5), never in an expectation.
gap_R    = Σ_j N(k_j)·g_j = CRR′ − CRR                gap-risk readout: expected loss beyond the stop from scheduled breaks
CRR′_fix = (c + S·Σ_j N(k_j)·g_j) / (1.9·A_t)         the gate under fixed-contract sizing, with the CRR bands (OK < 0.05, MARGINAL
                                                      0.05-0.10, POOR ≥ 0.10). E12 C2 derived its CMR bands 0.07 / 0.135 as exactly
                                                      this translation (median structural stop 1.9 ATR, E12's EM = 1.4 ATR ≈ the
                                                      H = 12 move). Applied to APEX's EM_H at H = 60 (≈ 3.3 ATR) the same bands would
                                                      be ≈ 2.4× more lenient (MATH AI-1; RT_math). With risk-based sizing the same
                                                      numerator over S is CRR′
CMR      = c / EM_H                                   readout only ("costs are x of the typical H-bar move"); C-28's bands are not used
CMR_H    = c / EM_H at the selected H                 horizon usability: "H too short for costs" when > 0.10 (E17 A7 (c), computed live)
RR_gross = D / S;   RR_net = (D − c)/(S + c)
BE       = (1 + CRR)/(1 + D/S) = 1/(1 + RR_net)       break-even hit rate (E12), printed as a decimal
L_real   = 1R + CRR + Σ N(k_j)·g_j                    expected worst-case loss readout
```

- **Why survival weighting.** E12 R10 states the gap and event rates **per position held**. A blanket "scheduled break inside the horizon → MARGINAL" (ledger 3.12, D1, D3) blocks every CME 1h marker at H ≥ 23 bars, because every such horizon crosses the daily halt, and ≈ 65% of 15m bars too. D2's unweighted sum over-counts breaks the position never reaches.
- **Example** (computed here): with a = b = 2 ATR, a position survives 24 bars with probability ≈ 0.07. A 1h daily halt then adds ≈ 0.01 R to CRR′ on average, while a weekend six bars after a Friday entry adds ≈ 0.14 R (0.139; POOR). These are gap-risk amounts beyond the stop, not expected costs (drag_R above).
- **Status:** an untested design amendment; Phase 6 P6-B1 checks it against E12's realised gap losses.
- **Break boundary** (E12 R10.4c): a break belongs to the plan when it starts at or after the decision bar's `time_close` (inclusive) and before the horizon end (completed by the in-progress rule below, §20.2 R-26). The halt that starts exactly when the decision bar closes (the 16:55 bar on 5m, the 16:00 bar on 1h) is this plan's break, never the next day's: the plan is entered at the 18:00 reopen with I and T frozen at the decision bar, so the reopen gap acts on them. A break before the entry bar gets k = 0 (N = 1). E12's Pine sketch missed exactly this case (`time_close >= haltToday`: 60 of 720 NQ 5m bars unflagged; fixed with `>`). MATH F-24, F-58; BUILD_PLAN S6 boundary fixture. **Breaks in progress** (§20.2 R-26): a break also belongs when it is in progress at the decision bar's close (B_s < `time_close` ≤ B_e), as with a CME 4h bar whose close falls in the 17:00-18:00 ET halt; it gets k = 0 (N = 1). The membership test is therefore B_e ≥ `time_close`_t and B_s < the horizon end. k_b counts trading time, excluding the template's earlier breaks (§20.2 R-27; MATH F-24). **Horizon end** (§20.2 R-66): a break belongs only if its reopen bar is a held bar, so k_b ≤ H − 1 counted from the entry bar. Equivalently, B_s is at or before the open of the time-exit bar (the emission bar + H) in trading time. A break that starts inside the time-exit bar, or at its close, is not listed, because the O7 time exit closes the position at that bar's close (§20.2 R-44).
- **Worked break-even example** (D3's was double-counted): CRR = 0.03, RR_net = 0.81 → D/S = 0.81·1.03 + 0.03 = 0.864 → BE = 1.03/1.864 = 0.553.
- **Cost of the survival term:** it is computed on every engine bar where its inputs exist (plot 12 and the placebo permission need CRR′ every bar), with ≤ 3 breaks × 2 series of ≤ 400 terms (§20.2 R-43 D7).

### 11.3 Tradeability state per side (worst reason wins; recomputed every confirmed bar)

1. **INCOMPLETE:** no cost model → "n/a: enter costs"; or no session template → "gap risk unknown: no session template" (N2, second text), with CRR′, CRR′_fix and gap_R na and CRR still a readout (§20.2 R-42; MATH F-24, E12 C4.7).
2. **POOR:** a tier-A event window's POOR part [e − pre, e + 15 min) (half-open like every window, §20.2 R-85) overlaps the decision bar or the entry bar (FAST: t + 1; BALANCED: checked at t for t + 1, and at emission for t + 2). The entry bar's interval is [`time_close`, `time_close` + tf) of the preceding bar; across a session gap this is approximate, and flagged.
3. **POOR:** CRR′ ≥ 0.10 (fixed contracts: CRR′_fix ≥ 0.10).
4. **INCOMPLETE:** no structural stop in [0.5, 8] ATR.
5. **MARGINAL** on any of:
   - 0.05 ≤ CRR′ < 0.10 (fixed: 0.05 ≤ CRR′_fix < 0.10);
   - a tier-B window on the decision or entry bar;
   - the remainder of a tier-A window;
   - a registered event inside (t, t + H];
   - CMR_H > 0.10.
6. **OK:** CRR′ < 0.05 (fixed: CRR′_fix < 0.05) and none of the above.

**Event windows** are a manual `input.text_area` (one line per event, "YYYY-MM-DD HH:MM T", America/New_York, tier A or B; FOMC flagged A-FOMC), **empty by default** and never pre-filled (C-25). A line whose date, time or tier does not parse, including an unknown tier letter, is rejected and counted, never read as a default tier. The parse count "events: n read, m rejected" is shown in the event tooltip and, when m > 0, in the DQ chip. A list with n = 0 is EMPTY (E12 R10.4: the sketch silently read an unknown tier as A and skipped malformed lines; "showing a parse count would make both visible").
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
| 5 | Confirmation | FAST: none. BALANCED: E16 A.6 at t + 1, plus A_c ≠ −1 | M23 | E16 A.6, B.7 |
| 6 | Emission | marker at the emission bar; trade, mirror and scenario records opened; bundled alert | M23, M24, M25 | E14 P5 |
| 7 | Invalidation | stop touched → INVALIDATED; 1-tick target trade-through → TARGET; time → EXPIRED; opposite marker → REPLACED (display) | M23 | E17 T6 conventions (VC); C-09 |
| 8 | Outcome tracking | O7 marker ledger, mirror and placebo ledgers, outcome tags, three-way verdict | M23, M25, M26 | E17 T6; A13 §3.17 |

### 12.2 The qualified state Q_s,t (all must hold; none adds evidence)

| Check | Condition | Reason it exists (none is an edge claim) |
|---|---|---|
| **Q · Data** | `dataOK`; `chart.is_standard`; bar ≥ 513 with Ā and the percentile valid; no GAP/HOLE flag in (t − H, t] (v1 has no separate roll detector: Pine exposes no historical roll marker, so a roll counts only when it opens beyond 4·A as a GAP; DOL_V2_MIGRATION AI-10, REGISTRY RI-2; RT_pine); cost model not INCOMPLETE | every displayed number must be computable honestly (spec §22.3). **No delayed-feed gate:** `timenow` exists only in realtime, so a gate on it would make live markers differ from historical ones (spec §26.1; D1 D-1 = D3 D-T4). A delayed feed is a chip warning and an alert suffix |
| **V · Volatility** | Hys-B ∉ {EXPANDED, WARMUP}; no TR ≥ 3·A[1] within the last ⌈H/4⌉ bars; cone status NORMAL or PROVISIONAL (default; NORMAL-only is an input) | the reach level is worst-calibrated in expansion (E4 §6.2); even a re-anchored cone under-covers after a shock (E17 B3, descriptive: −11 pp on 15m and −3 pp on 5m at H = 60, −17 to −1 pp at H = 20); the ⌈H/4⌉ window is E17 B4 rule 4's suggested minimum, not a measured duration; the range must be honestly showable |
| **C · Horizon** | CMR_H ≤ 0.10 | below this the round trip exceeds 10% of the typical H-bar move (E17 A7 (c), B4) |
| **D · Draw** | T_s exists, eligible (`st` ∈ {4, 5, 6, 11}, §20.2 R-15), 0.25 ≤ a ≤ 6, outside origin lockout (zones only, §20.2 R-1); s is the leading destination; T_s is Approaching (`pPrior(T_s, H) ≥ 0.5`); a structural stop with 0.5 ≤ b ≤ 8 exists | E3 candidate band; user decision 1 ("the liquidity draw lines up"); E6 d50; A12 §3.14. **No race threshold:** D2's race ≥ 0.60 has no basis and selects R:R ≤ ≈0.67 by construction |
| **C · Cost** | tradeability(s) = OK (§11.3): CRR′ < 0.05 (CRR′_fix < 0.05 under fixed contracts), no tier-A window on the decision or entry bar, no tier-B window, no registered event inside the horizon | user decision 1 binds in **both** modes |

**Persistence (spec §19.2; E16 B.8: transition-defined signals need almost no cooldown):**
- **one marker per (side, level key)**, the main rarity rule;
- at least 6 confirmed bars since the last marker on that side, in both modes;
- no new marker on a side while that side's scenario is LIVE.

**Emission rule:** a marker fires on the first confirmed bar at which (s, key(T_s)) satisfies Q_s,t and every persistence rule; the key then joins the marked set (200 keys, FIFO). This is the transition into the "qualified and permitted" state for that level. It is deterministic and reload-stable.

### 12.3 Evaluation order and the abstention reason codes

The checks run in this order. The first failing one, for the leading side, is the NEUTRAL reason shown on the status line. Every check is also kept for the Detailed gate chip and the Debug dashboard. CRR′ (with its survival term) and the DS percentile are computed on every engine bar, because data-window plots 7-8 and 12 and the placebo permission need them (§20.2 R-43 D7, R-18).

| Code | Status-line text (line 2) | Tooltip | Check |
|---|---|---|---|
| N0 | warming up 412/513, or "volatility slots 3/5 sessions" (whichever binds) | volatility percentile, ATR100 or session slots still warming; on 1m the slot rule binds for ≈ 7,400 bars (§6.3) | Q |
| N1 | non-standard chart | Heikin Ashi, Renko and similar change OHLC; markers and ledgers are off | Q |
| N2 | costs unknown: enter costs | no preset for this symbol; Settings → Costs | Q |
| N3 | data gap in horizon | a gap-through (> 4 ATR open gap, which catches large contract rolls) or a > 4 h hole lies inside the horizon; smaller roll steps are not detected (use back-adjusted continuous charts) | Q |
| N4 | event: FOMC +38 min (A) | inside a tier-A window on the decision or entry bar; release-minute ranges were 3.7× normal (E12) | C |
| N5 | volatility expanded (pct 91) | reach estimates are least reliable here (E4) | V |
| N6 | shock 7 bars ago | ranges under-covered after ≥ 3 ATR bars in testing (E17); markers wait ⌈H/4⌉ bars | V |
| N7 | not enough history for a range (needs 1,240 more bars) | n_eff below the requirement in the current tercile | V |
| N8 | H too short for costs | the round trip exceeds 10% of the typical 60-bar move here | C |
| N9 | no target within 0.25-6 ATR | — | D |
| N10 | no leading side | both sides' best targets are equally near | D |
| N11 | target not yet approaching (4.2 ATR; needs ≤ 3.4, computed live from the active prior and lvr; MATH AI-16) | within H bars it is less likely than not to trade, by distance | D |
| N12 | no structural stop 0.5-8 ATR | no opposite pool in range; the plan has no defined invalidation | D |
| N13 | cost POOR (CRR′ 0.14) | costs take ≈ {CRR} R of a zero-edge trade on average; breaks in the horizon add ≈ {gap_R} R of gap risk beyond the stop (a tail, not an average cost). With no break, both lines read 0.14 and 0.00 (RT_math pass 2: the earlier "loses ≈ 0.14 R to costs alone" counted the gap term as a cost) | C |
| N14 | cost MARGINAL (CRR′ 0.07) / event in horizon / tier-B window | markers need OK in both modes | C |
| N15 | level already marked | one marker per level and side | persistence |
| N16 | cooldown 4 bars | markers on one side are ≥ 6 bars apart | persistence |
| N17 | HTF fully opposed | every context row shows the opposite structure; BALANCED abstains as a declared product choice, accuracy-neutral (E11, VC) | mode |
| N18 | confirming (1 bar) / confirmation failed | BALANCED waits for the next close beyond the qualifying close without touching T or I | mode |
| N19 | scenario live on this side | — | persistence |

Wording rules: plain trader words; numbers with units; no moralising; no implication that NEUTRAL bars are "bad" or that a marker would have been "good". These codes renumber D3's N0-N18: the FAST-MARGINAL code is gone (FAST no longer accepts MARGINAL), and the weekend code is folded into CRR′.

### 12.4 FAST vs BALANCED

| | FAST | BALANCED (default) |
|---|---|---|
| Confirmation | none: emit at t, entry O_{t+1} | **E16 A.6:** at t + 1, s·(C_{t+1} − C_t) > 0 and the bar touched neither T nor I (BUY: high_{t+1} < T and low_{t+1} > I); Q and V checks and the tier-A test for the entry bar t + 2 still pass; emit at t + 1; entry O_{t+2}. T, I and the R unit stay frozen at t |
| HTF full opposition | ignored | NEUTRAL when A_c = −1 (removes 21-22% of chart-signal bars with unchanged accuracy; a declared product choice; E11 VC) |
| Leading-target challenger | 1 bar | 2 bars |
| Cost, data, volatility, draw, range | identical | identical |
| Cooldown, per-level rule | identical (6 bars; E16 B.8 gives no basis for different values) | identical |
| Honest description (mode tooltip) | "earlier markers" | "fewer, later markers; in testing the net result per trade was about the same as FAST on average (E16 B.7): the later entry gives back what the confirmation selects; neither mode is more accurate". (RT_math: the earlier text "waiting one bar cost about 0.4 R per confirmed trade" quoted E16's paired, mechanical comparison, which E16 R10 says is not evidence, and read as a 0.4 R loss per BALANCED trade, contradicting "the same expected result") |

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
         • the same target/stop geometry: no positive net R in any of 32 horizon × timeframe cells; below 0 with a CI
           excluding 0 in 22 (the other 10 indistinguishable from 0); on 1h worse than matched random entries
           (CI below 0 at H = 5, 20, 40, 120) [E17 T6]
         • toward the nearer liquidity: −0.086 R per trade [−0.146, −0.029] (trade-level CI), H = 12 bars, n 9,932
           over 8 datasets (mostly NQ 5m and BTC 1h) [E2 C3, provisional]
         • 0 of 59 setup variants qualified after costs [E16]
Here     last 300 markers: 11/26 target before stop [26–61%] · mean net −0.07 R [−0.64, +0.50] · n 26   [R]
Placebo  same geometry, deterministic random side: 12/31 · −0.05 R · n 31   [R] · verdict: none before 30 markers
Context  BALANCED · Day Trading · H 60 · events: unknown (no list) · confirmed at the 14:35 ET bar close
```

- **No race or first-touch probability, no K3, no "win" word** (E17 D.2; ledger 4.2 #1). No "%" except K4 and R (§20.2 R-46: the dataset shares are words, not percentages).
- **Price format:** prices print via `format.mintick` with no thousands separator; the commas in the mock-ups of §12-§14 are illustrative (§20.2 R-51).
- **The "Tested" block** is static text. The E2 sentence is flagged provisional until E2's R10 verdict is written; E17's verdict is written (VC, 2026-12-04), so the E17 sentence carries no flag and states the CI count (22 of 32), never "32 of 32" or "all 32" alone. If E2's verdict reverses, its sentence changes; a positive E2 record would also have to pass E16's A.10 gate on new data first.
- **The "Here" block** reads "record: collecting (n = k)" below 20 resolved markers and carries no verdict words until §12.8's conditions hold.
- **Prohibition 23 tension, stated openly:** the target, stop and R:R lines describe the geometry the user asked for (WI C8). They do not make a liquidity target into an entry (row 159). The first line of every marker says "not a trade signal".

### 12.8 Ledgers and the verdict (R)

- **O7 marker ledger** (one record per marker; ring of 300 closed records). The fill rules are E17 T6's exactly, so the live record is comparable with the quoted tested record:
  - entry at the open of the bar after emission (FAST O_{t+1}, BALANCED O_{t+2}); an open **at** or beyond I or T is an invalid fill, skipped and counted (E17 code; §20.2 R-44);
  - stop by **touch** (low ≤ I for BUY), filled at I, or at the open on a gap through;
  - target needs a one-tick trade-through (high ≥ T + tick), filled at T, or at the open on a gap (an open at or beyond T);
  - gap exits are tested only on bars after the entry bar; touch exits count from the entry bar (§20.2 R-44);
  - when both trade on one bar, stop first;
  - time exit at the close of the emission bar + H;
  - c is charged once; the R unit is S = abs(C_decision − I);
  - net R = (s·(exit − fill) − c)/S;
  - no cut at data holes; a trade still open at the end of the data is PENDING; placebo levels are not tick-rounded; the median of an even count is the mean of the two middle values (§20.2 R-44).

  This replaces D3's strict-trade-through stop and close-based entry, which flattered the live record.
- **Mirror record** per marker (E17 T6 mirror): the opposite direction, target = the I-side pool, stop = the T level, same engine.
- **Causal placebo ledger:**
  - Every H bars (τ mod H = 0), when the Q data check holds **and the non-directional permissions hold for the placebo's own side and geometry** (V; C horizon; C cost OK: CRR′ < 0.05, or CRR′_fix under fixed contracts, and no tier-A/B window or registered event in its horizon), one record opens in a deterministic pseudo-random direction (an integer hash of τ, so it is reload-stable). If a permission fails the slot is skipped and counted.
  - *Why the same permissions (RT_math pass 2).* Under zero drift each record's expected net R is −CRR_i, so E[marker − placebo] = E_P[CRR] − E_M[CRR]. Markers must pass CRR′ < 0.05, so a placebo that opens on every data-clean slot pays more on average and the comparison leans toward BEATS (and away from KILL) with no directional information at all. A reduced model (`rt_math2_checks.py` R2-10) gives +0.012 R (identity +0.017 R) against the 0.02 R margin.
  - Its geometry copies the median a/A and b/A of this chart's last 30 markers (until 30 exist: a = 2.0, b = 1.9, E12 medians).
  - **Default-geometry records are shown but excluded from the verdict** (RT_math). Markers have b > a by construction whenever the stop pool is itself a rankable candidate (MATH F-60), while the default has a > b. Under zero drift both ledgers have gross expectation 0, but their zero-edge drags −c/S differ with S, so mixing geometries biases marker − placebo under the null. (With the gross statistic below the drag no longer enters, but the default's a > b still changes the R distribution and the size of the same-bar stop-first bias, so the exclusion stays; RT_math pass 2.)
  - Same costs and O7 engine; ring of 300.
  - This is what makes "compared with random entries" sayable at all (E16 R10 feasibility note).
- **Three-way verdict** (A13 §3.17; Debug and the tooltip's verdict line):
  - an anytime-valid confidence sequence on the difference of block-aggregated mean **R before costs** (gross R = net R + CRR_i, marker − placebo): Δ̂ ± u(n_M²·V̂_Δ)/n_M, with V̂_Δ the cluster variance of the difference over common time blocks (MATH F-67; the same statistic as P6-M1, RT_math). It is gross because each record's cost is known at entry and differs between ledgers only through the cost mix inside the OK band, which carries no directional information. Each ledger's net R stays on its own line ("Here", "Placebo"), and the cost-mix offset CRR̄_P − CRR̄_M is a Debug readout (RT_math pass 2);
  - BEATS if the CS lies above +0.02 R; WORSE if below −0.02 R; NO MATERIAL EDGE if inside ±0.02 R; otherwise INCONCLUSIVE, with the MDE printed (0.02 + h + 0.84·√V̂_Δ, the margin included);
  - the ring of 300 slides, so the anytime guarantee holds within one ring's span and is approximate across it (§10.5 note (iii));
  - no verdict words before ≥ 30 effective markers (tested as n_eff,M ≥ 30 − 1e-9, because singleton blocks give n − 1 in floats; §20.2 R-45) and ≥ 20 blocks;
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
  - range check "77% [58-89%] inside the 80% band (last 25 horizons)" [R] (Wilson interval inline; §9.3);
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
- volume context only when wV > 0, labelled "estimate";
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
  2. otherwise the leading destination, with a 2-bar challenger whatever the mode, so the zone does not hop between sides. This challenger is **state**: its counter is a field of M17's state object, updated in the confirmed engine (E10), not in the last-bar renderer, which has no history to count bars with (RT_pine).

  The other side is available on hover in the table's tooltip. This replaces v2's draw-vector side selection (row 152).
- **What the preset hides:** the two Clean target lines (the single zone replaces them).
- **What the preset keeps** (user question Q1): markers, outcome tags, path, cone and status line keep their own toggles, default ON. They are spec-required outputs (∞ §23, §33), and markers are rare.
- **Honesty inside the Classic look:**
  - Line 2 never shows an uncalibrated "%". The old "PoT: 70.1%" never returns.
  - Table tooltips: "Confirmed swing structure on 4H as of the last completed 4H bar before the current one: BULLISH. Structure state, not a forecast. Structure states showed no directional skill in testing (E7) [L4]." The "as of" clause discloses a regression against v2: with the unshifted fresh read dropped (§16.1), after the market closes (evenings, weekends) the D and 4H rows still show the previous completed HTF bar until the next one opens (RT_pine; DOL_V2_MIGRATION AI-2; the overhaul's P1 fix rp-bias-done/struct-F2 is not carried).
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
  - always `xloc.bar_index` (PineTS cannot test `bar_time` futures: OT §5 R-13 (a), a negative `bars_back` returns na; E14 first proposed this as "R-11", which is the plot-offset entry in the register);
  - future x ≤ x0 + H + 20 ≤ x0 + 140 < 500 (the documented future limit; the collision shift of §13.3 adds ≤ 10 bars, still < 500);
  - past x is clamped by v2 `f_x` (`math.max(x, bar_index − 4999)`) inside the 5,000-bar `time` buffer (v2 L39). This also keeps every left edge inside the documented 10,000-bar limit for `xloc.bar_index` drawings, which a Classic zone anchored at a PMH printing candle on a 1m chart (≈ 30,000 bars back) would otherwise break. **Every** past x goes through `f_x`, including outcome traces, ghosts, session/HTF level lines and the Classic zone (RT_pine).
- **Script caps** keep each type at ≤ 80% of its declaration (400), so garbage collection never deletes the live target's objects (atlas 18 F15).

### 13.6 Data window (typed titles, `display.data_window`, stable order)

| # | Title | Why |
|---|---|---|
| 1 | `APEX state −1/0/+1 [L4]` | live scenario side; prefix-testable |
| 2 | `APEX marker event −1/0/+1 [L4]` | non-zero only on emission bars, so the prefix test sees markers (drawings are compared only as end state, OFFLINE_TOOLCHAIN §7 item 8) |
| 3-4 | `Target ▲ price [L1]`, `Target ▼ price [L1]` | target identity |
| 5-6 | `Dist ▲ ATR [L2]`, `Dist ▼ ATR [L2]` | — |
| 7-8 | `Draw Score ▲ [K2·L4]`, `Draw Score ▼ [K2·L4]` | per bar via a sorted mirror of the DS ring and `array.binary_search_rightmost` with the equality fix of §8.4 (not `…_leftmost`) |
| 9-10 | `Reach ▲ H [K4·L4, na until calibrated]`, `Reach ▼ H [K4·L4, na until calibrated]` | K3 is never exported as a number |
| 11 | `Stop price [L3]` | while a scenario is LIVE its frozen I; else the leading side's current plan stop; else na (§20.2 R-49) |
| 12 | `CRR′ [L2]` | the LIVE scenario's decision-bar CRR′; else the leading side's current CRR′; else na (§20.2 R-49) |
| 13-14 | `Range q10 at H [L2]`, `Range q90 at H [L2]` | NORMAL/PROVISIONAL: the current tercile's band; U0: the pooled band, equal to the drawn polygon; NONE: na (§20.2 R-36) |
| 15 | `Range coverage [R]` | — |
| 16 | `Vol percentile [L2]` | the engine value, held on the unconfirmed bar (§4.3 V5; §20.2 R-49) |
| 17 | `Reason code N [—]` | first failing check; na on emission bars, N18 while BALANCED is pending, N19 while the leading side's scenario is live (§20.2 R-47) |
| 18 | `K4 gate on [—]` | the O1 gate at the selected H, the outcome behind Reach (§20.2 R-49) |

---

## 14. Alert layer (M24)

- **One bundled `alert()` per confirmed bar.** Every enabled event of the bar is joined into one message in priority order: invalidated, target reached, side changed, qualified BUY/SELL, expired, NEUTRAL, new leading target, leading target traded through, sweep, reclaim, accepted, event ahead, data quality, new iFVG (class 9 directly after class 8; §20.2 R-51). It uses `alert.freq_once_per_bar_close` and is called from flags set inside the confirmed block. A user with one "Any alert() function call" alert gets at most one notification per bar (alert fatigue, UX 1.11; phones).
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
| 10 | Liquidity sweep (confirmed) | lifecycle → 8 Rejected on a candidate ranked at t−1 (DOL §5.4) | OFF |
| 11 | Reclaim | lifecycle → 9 | OFF |
| 12 | Accepted beyond | lifecycle → 10 | OFF |
| 13 | Tier-A event ahead | first engine bar with 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per tier-A event (§20.2 R-85) | OFF |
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
Tested: this geometry no positive net R in 32 cells, CI below 0 in 22 (E17); toward-nearer liquidity −0.09 R/trade (E2). Here: 6/14 target first, −0.04 R.
Range 60b: 21,180–21,620 (provisional). Events: unknown (no list). BALANCED H60.
```
```
APEX ✕ SCENARIO INVALIDATED · MNQ1! 5m · BUY state from 14:35 · stop 21,346.25 touched at the 15:20 bar · net −1.04 R (est.)
```
```
APEX ✓ TARGET REACHED · MNQ1! 5m · PDH 21,450.25 · BUY state from 14:35 · 23 bars · net +0.81 R (est.)
```

- **Formatting and honesty** (§20.2 R-51; §12.5 and §7.2 govern over the templates above):
  - Prices use `format.mintick` with no thousands separator (the commas above are illustrative), and negative numbers use the U+2212 minus.
  - ATR prints to 1 decimal; R, CRR′, R:R and break-even print to 2 decimals. Times are on the New York clock.
  - Every message that names a side or a level (classes 1-12) carries "(not an edge)" and its type tag.
  - The E2 sentence keeps "[provisional]" while [P-E2] is pending.
  - Under fixed-contract sizing the cost label reads "CRR′fix".
  - Message and snapshot values are the decision bar's frozen values.
  - The alert toggles gate only the bundled `alert()`.
  - Alert titles stay provisional until S16 and S20.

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
| 7 | LTF arrays | read only inside the confirmed block. R7 is the one unshifted request (lint L-REQ exception): it is used only where a session boundary falls inside a chart bar, and only the intrabars **before** that boundary enter the session H/L; those intrabars are complete before the containing chart bar closes, so the realtime and historical values agree (RT_pine) | atlas 18 §7.2 Q3 |
| 7b | Levels that arrive with a new period | PD/PW/PM and HTF/STF pivots and HTF FVGs are inserted only if the arrival bar has not already traded through them (edge E-5 guards) | DOL_V2_MIGRATION AI-1; VALIDATION_PLAN X-ARRIVE |
| 8 | Live values | `…Live` suffix; never written to `var`; never in confirmed alerts; no live value decides visibility (v2 `dolShown` removed); every label, tooltip and table text is built from the last confirmed bar's state (§4.3 V2-V5), and any live value that is shown carries a visible "live · provisional" tag | atlas 18 F18; E14 R10 (P3's unlabelled last-bar label changed its text within the bar on 11 of 12 bars, switched between "P(touch)" and "Draw Score" on 4, and moved 48.4% → 72.7% within one bar) |
| 9 | Forbidden in logic | no `varip`, `barstate.isnew`, `barstate.isrealtime`, `barstate.ishistory`, `timenow` (only the delayed-feed display), `time_tradingday`, `session.isfirstbar/islastbar` (untestable offline, PineTS R-2/R-3). These and developing HTF values (rule 2) are commit-vs-reload constructs that the offline tick replay (E13 C7, OT T7) cannot see, so the static lints are their only offline check | lint L-TIME, L-REQ, validator APX5/APX7; atlas 18 R9-18; E13 R10.3 (a planted developing HTF value gave 0 C7 mismatches) |
| 10 | Alerts | `freq_once_per_bar_close`; flags from the confirmed block; one opt-in intrabar class, monotone and announced | E14 P5 (gated: 0 intrabar alerts; ungated control: 10) |
| 11 | Forecast | rebuilt from confirmed state at the last confirmed bar; signature-gated; re-anchored each bar | E14 P1; E17 D.5 |
| 12 | Learned state | bounded rings (cone, calibration blocks, DS ring, ledgers); history-dependent displays print n | atlas 18 F19; EXP-P2 |
| 13 | Strides | keyed on τ = floor(`time`/tf_ms) | principle 6 |
| 14 | Non-standard charts | warning; no markers, no ledgers | row 16 |
| 15 | Reload identity | keys (kind, price in ticks, `formT`); scenario id = emission time | atlas 18 F19 (c) |
| 16 | Marker placement | at the emission bar (BALANCED: t + 1), never at the qualifying bar; outcome tags at the resolution bar; markers also exported as data-window plot 2 | spec §26 "use the actual confirmation time" |

**Tests:**
- every Phase 5 step runs T1 (static) and T2 (smoke);
- every step that adds a signal, target or state plot runs T4 (prefix, 6 cuts; steps that add or read an HTF request pick the cuts with `--cuts` so that at least 2 fall strictly inside a bucket of every requested HTF, never on a bucket boundary, and confirm them with a planted per-HTF leak control that FAILS there: in E14 a cut ending on a 240 bucket left the 240 leak control IDENTICAL);
- the integration milestones (BUILD_PLAN S9, S14, S20) run T5 (start-point; targets per §20.2 R-67, ATR-unit float plots per R-68);
- Phase 6 runs T1-T10 and E13's 60 tests (E13: VC on DOL v2, not yet run on APEX; S43/S48 plant no level, so tests 24, 25, 27, 40 and 41 use generator 1.2.0 constructions or S06/S11, VALIDATION_PLAN Deviations);
- the user runs the in-platform checklist: compile; Bar Replay Forward over 200 bars against a fresh load; one live alert compared with the chart after a reload; the Profiler.

**Claims policy:** "no repaint" may be stated only after the Phase 6 audit, together with its method (ledger 4.1 #13, 4.2 #17).

---

## 16. Resource budgets

### 16.1 Requests (M13/M14): 8 unique calls, 60 tuple elements (§20.2 R-29)

All calls sit in §08 at global scope and run unconditionally (whether an unexecuted conditional request loads its dataset is undocumented, atlas 18 §8 Q6). `calc_bars_count` is never set.

| # | Call | Expression (elements) | Default | Purpose | Replaces v2 |
|---|---|---|---|---|---|
| R1 | `request.security(syminfo.tickerid, f_tfSafe(tfH), f_ctxH(...), lookahead = barmerge.lookahead_on)` | 12 `[1]`-shifted structure outputs (v2 `f_structure` minus its unshifted trailing bias pair) + 5 FVG (`f_htfFvg`) + `time[1]` = **18** | ON | HTF row, HTF pivots → registry, HTF FVG targets, new HTF period | L975 + L1004 |
| R2 | same, `f_tfSafe(tfS)`, `f_ctxS(...)` | 12 + `time[1]` = **13** | ON | STF row and pivots | L976 |
| R3 | same, `f_tfSafe(tfE)`, `f_ctxS(...)` | **13** | ON (row discarded when EXE ≤ chart TF) | EXE row | L977 |
| R4 | `request.security(…, f_tfSafe("D"), [high[1], low[1], time[1]], lookahead_on)` | **3** | ON | PDH/PDL and the new day (charts below D) | L1019 |
| R5 | same for "W" | **3** | ON | PWH/PWL | L1020 |
| R6 | same for "M" | **3** | ON | PMH/PML (D1's chart-tracker design would read "insufficient history" on almost every intraday chart) | new |
| R7 | one call in the object form, `request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low, time), ignore_invalid_timeframe = true)`, which returns an array of a user-defined type with the fields h, l, t (never the tuple form, which aborts PineTS 0.13.1 on bars without intrabars; fallback: three scalar calls for `high`, `low` and `time`; §20.2 R-29) | **3** fields (1 call; 3 calls in the fallback) | declared; data read only where the session exactness test fails | exact session H/L (E8 B.2); ltfTf = the largest TF, in minutes, dividing every session boundary in use **and** the chart TF (the grid is 30 for :30 boundaries, 15 for OR15, else 60, reduced to its gcd with the chart TF); `timeframe.period` where no session is read or on a seconds chart. When ltfTf equals the chart TF, R7 returns one intrabar per bar and is unused | L1066 + L1067 |
| R8 | `request.security(refSym, timeframe.period, [close[1], high[1], low[1], time[1]], lookahead_on, ignore_invalid_symbol = true)` | **4** | OFF (requests the chart's own symbol, inert) | optional intermarket readout (INT-03); the sister-swept term is RESEARCH and not built in v1 (E11 R10) | new |

- **Totals:** 8 unique calls of 40 (10 with R-29's scalar fallback), 60 tuple elements of 127 (§20.2 R-29).
- **Dropped:**
  - the unshifted "fresh" pair: a standing leak hazard, and the fresh read on the HTF-closing bar is untestable offline (OT §5 R-13 (a), (b): a negative `bars_back` returns na and `time_close(htf)` returns the HTF bar's open; E14 first proposed these as R-11, R-12, which are other register entries);
  - the 1H OHLCV profile feed;
  - the D/W partial-period fold logic.
- **On charts ≥ D:** `f_tfSafe` does **not** discard a request; it substitutes the chart TF when the requested TF is lower (v2 L583-584). Unguarded, R4 on a weekly chart would return the **previous week's** high labelled PDH. Each of R4-R6 therefore carries a validity flag: used only when its TF is strictly above the chart TF; when equal, the level comes from the chart's own `high[1]`/`low[1]` (identical values); when below, the source is off (n/a, no candidate). The same flag sets q_k = 0 for R1-R3 (RT_pine).

### 16.2 Plots

18 data-window plots (§13.6) + 15 `alertcondition`s = **33 of 64** plot counts (`alertcondition` counts toward the limit, `limitations.md`). There is no `plotshape` layer: markers are labels, because only labels carry a per-marker tooltip.

**Plot-count rules (RT_pine):**
- Every exported plot uses a **constant** colour: a series colour adds a second plot count per call (`limitations.md` "Plot limits").
- A `plot()` counts even when its display is off, so input toggles do not save plot counts.
- **Transient parity plots** that BUILD_PLAN gates use (S2, S3, S7, S10, S12 and others) count too. At most **31** may exist at any step (33 + 31 = 64), and S20 removes all of them; a parity plot that must survive goes into the 18 or replaces one.
- The VALIDATION_PLAN probe (`apex_probe.pine`, appended at run time) has the same 31-count budget whenever the probed file is meant to compile on TradingView; it packs flags into bitmask plots. PineTS does not enforce the limit (unverified), so a probe that passes offline can still exceed 64 on TradingView.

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
| Registry re-entry (τ mod 5 = 0 or on a new entry; largest single loop 60 × 40 = 2,400 visits) | O(R·P)/5 | ≈ 500 |
| Anchor scan on a new pivot (≤ 300, ≈ 1 in 5 bars) | O(300)/5 | ≈ 60 |
| FVG / iFVG / OB trackers | 60 / 10 / 30 | ≈ 400 |
| Regions (sort + sweep) | O(P log P) | ≈ 250 |
| Ranking (logit per candidate) | O(40) | ≈ 1,200 |
| DS ring (sorted mirror insert/remove, 2 binary searches) | native | ≈ 60 |
| Cone ring appends (8) + 3 sorted-mirror updates at k = H | O(1) + native shifts | ≈ 150 |
| U0 only: pooled k = H band for plots 13-14 (merge of the 3 tercile mirrors at q10/q90; §20.2 R-36) | O(log W) per quantile by a 3-way rank search, or O(W) by a merge | ≤ 600 on U0 bars |
| CRR′ survival term, every engine bar (§20.2 R-43 D7) | ≤ 3 breaks × 2 series × ≤ 400 terms | ≈ 300 typical (2,400 worst) |
| ETA50, every engine bar (§20.2 R-19) | 8 p₀ evaluations per side | ≈ 30 |
| Coverage origins | O(1) | ≈ 20 |
| Probe resolution + block adds; gate update from running sums on resolution bars (O(142) every S_p bars; a block eviction subtracts 142; IRLS slope every 50 bars ≤ 25 × 20; §10.4). A full ring pass instead would cost B × 142 ≈ 5,300 (H = 60, 5m) to 36,000 (H = 10, 1h) reads per resolution bar | — | ≈ 600 |
| Probe issue (≤ 14 bucket searches over ≤ 40 candidates, every S_p bars) | — | ≈ 120 |
| Trades (≤ 64 open) + placebo | O(T) | ≈ 600 |
| Percentranks (builtin, 2 × 500) | — | ≈ 1,000 |
| Slot tables (20-value means) | — | ≈ 300 |
| Risk (stop search O(P); the survival term is its own row above, §20.2 R-43 D7) | — | ≈ 300 |
| MSS raid pools (M03, built in S5): full scan of the unswept swing-5 extremes per side on every engine bar (an early exit is exact only when the engine ran on every bar; §20.2 R-58) | ≤ 2 × `UNSW_CAP` = 2,000 | ≈ 120 (58 per side on NQ/ES); ≈ 1,100 on BTC 1h full history (557 per side) |
| Signal, alerts, registry snapshot | — | ≈ 200 |
| **Total** | | **≈ 7 k average, ≈ 13-15 k worst bar** (the rows added by §20.2 R-19, R-36, R-43 D7 and R-58 included) |

- **The 500 ms per-loop limit** is not at risk: the largest loop is ≈ 2,400 element visits.
- **The total-time limit** is plan-dependent and undocumented. At 40k bars the estimate is ≈ 3 × 10⁸ primitive operations, the top engineering risk (§23 R-1), gated by P6-R1 (Profiler).
- **Last bar:** sort the ≤ 7 non-H anchor rings of the current tercile (≤ 7 × W log W); the DS ECDF; the first-touch series (≤ 800 terms); the polyline rebuild (≤ 2·(H + 1) + 2 points).

### 16.5 Memory and compiled size

- **Memory:** collections per §6.4; every array is ≤ 100,000 elements, and the total is ≈ 150k floats.
- **Compiled size** is the second risk at ≈ 3,600-4,000 lines: the IL-token limit (100,256 tokens, confirmed in the docs mirror `limitations.md` "Compiled tokens") and 1,000 variables per scope. The compiler discards only code that cannot affect an output; code behind an input toggle is still compiled, so an OPTIONAL-OFF layer costs tokens until it is deleted.
- **Mitigation:**
  - keep engine locals out of the global scope, and split the confirmed block: one function/method or nested block per engine step, module scalars as fields of one `var` state object per module (§5 scoping rules). "Locals inside the confirmed block's scope" alone would put the locals of all eighteen steps into one scope with the same 1,000 limit;
  - long constant strings (marker "Tested" block, tooltips) are built once as `const string`s, not repeated;
  - the OPTIONAL-OFF research layers are the first to drop: M11 profile, OB/breaker, the reference request R8, the random-level baseline.

### 16.6 Mitigation ladder (applied in order if the Profiler fails; never by reintroducing `last_bar_index` gating)

1. raise the probe stride (S_p = round(H/8));
2. registry re-entry on τ mod 10 = 0;
3. 60-minute slot tables on ≤ 1h charts;
4. cone anchors 8 → 6;
5. gate clauses re-evaluated only at block close (the running sums of §10.4 are already O(142));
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
| Auto-fit | a row ≤ chart TF steps up the ladder 5, 15, 60, 240, D, W, M (rungs and rule: §20.2 R-81; v2 L71-96) instead of printing a warning row (WI C9) | same | same | same |
| Liquidity sources ON | chart swings; session H/L; PDH/PDL; EQ regions; chart FVG edges (OR15/30 input, OFF) | chart, HTF and STF swings; PDH/PDL; PWH/PWL; session H/L; EQ; chart and HTF FVG edges; range edges | HTF swings; PDH/PDL; PWH/PWL; PMH/PML; EQ; HTF FVG edges; range edges; session H/L hidden above 1h | user |
| Sessions | home-zone templates with the exactness test | same | used for breaks and gap risk only | user |
| Horizon Auto | 60 | 60; **20 on 15m-30m** (E17 B4: 15m usable 5-20) | 60 (4h labelled "TF not tested"; on 1h, H = 60 lies outside E17's frozen WF-dev Swing set by a knife-edge L2 CITL −0.0303 vs ±0.03 and passes on TEST: a post-TEST judgement, E17 R10; APEX does not use E17's L2 surface) | user, from the grid incl. 5 and 10 |
| E17 usable H (informational; enforced live by CMR_H) | 1m: 60-120 (H ≤ 40 fails the cost rule) | 5m: 10-120 pooled (per instrument the CME 5m bands fail at H ≥ 40-60: §6.3 cap); 15m: 5-20 | 1h: 20-120 on TEST (H = 10 fails the cost rule on BTC_1h, 0.154; frozen WF-dev set {10, 20, 40, 80, 100, 120}; E17 R10) | — |
| Bars for a NORMAL range at the Auto H | ≈ 5,100 | ≈ 5,100 (5m); ≈ 2,100 (15m, H = 20) | ≈ 5,100 | §9.2 |
| Cost context | thin-window m = 1.5 matters most; MNQ 6.14, MES 3.46 ticks RT | as Scalping | weekend inside the horizon via CRR′ (0.225 R × survival) | user |
| MTF ρ priors for the n_eff readout (E11 §5.4, VC); keyed by the rung of the rows after auto-fit, not by the style name, so a Scalping chart auto-fitted to D / 4H / 1H reads the Day values (§20.2 R-54) | 0.25 / 0.36 / 0.08 | 0.22 / 0.31 / 0.06 | Day values (untested on Swing) | Day values |

**Timeframe roles** (spec §24.3):
- feature-calculation TF = the chart;
- context TFs = the three rows;
- confirmation = the chart-bar close (+1 bar in BALANCED);
- execution = the chart;
- forecast horizon = H chart bars.

### 17.3 Horizon

- **Input:** "Horizon" = Auto | 20 | 40 | 60 | 80 | 100 | 120 bars; Custom adds 5 and 10. These are E17's fitted grid. D1's 30 and 90 are not offered: each selectable H needs its own tables and rings (E17 D.1). **Pine form (RT_pine):** an input's `options` list is a constant and cannot depend on another input, so the one dropdown lists all eight values, with 5 and 10 labelled "(Custom style)". They take effect only with Style = Custom; with any other style the chart uses 20 and the amber note says why. H is an "input int" after resolution (simple), which `ta.highest(high, H)`, `ta.lowest(low, H)` and the ring sizes require.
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
| Approach | d_app = 0.33·H^0.57 ATR (fallback to `pPrior ≥ 0.5`); a pooled fit: per-TF d50/d80 universal in 6 of 8 (H, quantile) cells, not d50 at H = 5 or d80 at H = 20 | E6 T7; E6 R10, 12-04 |
| Merge tolerance | 0.10·A | E6 D.1 |
| Volatility | ATR14 / ATR100; 500-bar percentile; Hys-B | E4 §6.1 |
| Cone window | W_g = 33·H | E1 §11.4. The window rule (coverage depends on W/H: c = W/H ≥ 25, with 33 as margin) comes from E1 §8.3, a post-hoc analysis of an already-seen holdout, not a pre-registered test, and it leaves 1-2 pp under-coverage at k = 120 (atlas 11 R10; FORECASTING 'Why 33·H', FI-14; MATH 'VC (post-hoc rule)'). P6-F1 tests it on fresh data |
| Candidate band | 0.25-6 ATR | E3 |
| OE50 | m = 50, 7 buckets | E4 |
| Cooldown | 6 bars | E16 B.8 |
| Stop floor | b ≥ 0.5 ATR (≤ 8) | A12 §3.14 |
| Fixed v2 constants whose inputs are removed (RT_pine; DOL_V2_MIGRATION AI-5) | pool zone depth `zoneATR` 0.20 (Classic zone height; display only); FVG quality gate `fvgQMin` 0.45 (clutter filter, row 78; chart FVGs only; formula MATH F-11b with `dispMult` 1.2, §20.2 R-10); registry and parked-HTF-FVG **re-entry within 10·`atrE`**, below the 15·`atrE` ejection so a level cannot oscillate in and out. None enters d, a rank or a score | v2 L106-107, L128, L1996, L2038 |

### 17.5 Inputs (≈ 85; v2 had 105)

**Hygiene:**
- `display = display.none` on every non-bool, non-colour input;
- `minval`/`maxval` on every number;
- an exact `active =` map;
- dropdowns as `input.string(options = …)` unless BUILD_PLAN S0's PineTS probe confirms `input.enum` support (both are valid v6; `input.string` is known to run offline).

| Group | Inputs (default) |
|---|---|
| ① Quick setup (8) | Operating mode (**BALANCED** / FAST); Trading style (**Day Trading** / Scalping / Swing / Custom); Display (**Clean** / Detailed / Debug); Look (**APEX** / Classic DOL look); Horizon (**Auto** / grid); Marker colours (**Green / Red** / Blue / Red); Sizing basis (**Risk-based** / Fixed contracts); Range needed for markers (**Provisional allowed** / Full) |
| ② Show (6) | markers; outcome tags; forward path; 80% range cone; buy- and sell-side targets (all ON); label position (**+15 bars** / path end) |
| ③ Costs (7) | cost source (**Auto preset** / Manual); scenario LOW / **BASE** / STRESS; spread RT (ticks); slippage per side (ticks); fees per side (cash); percent fee (bp per side); the four Manual inputs default to 0 (§20.2 R-75); thin-window multiplier (1.5) |
| ④ Events (1) | event list (`input.text_area`, **empty**) |
| ⑤ Sessions (7) | template (**Auto** from `syminfo.type` and `syminfo.prefix`: CME only for futures on a CME, CBOT, COMEX or NYMEX prefix; FX / crypto / equity by type; other futures get no template, so the thin multiplier is off and gap risk is INCOMPLETE, E12 C4 rule 7; E12 R10 pass 2: the 17:00 ET halt on every futures symbol flagged 712 of 1,500 bars of a EUREX test symbol); Asia 0900-1300 Asia/Tokyo; London 0700-1000 Europe/London; NY AM 0930-1200 and NY PM 1330-1600 America/New_York; custom session and zone (OFF) |
| ⑥ Liquidity sources (14) | chart swings; HTF/STF swings; PD; PW; PM; sessions; EQ regions; range edges; chart FVG; HTF FVG (style defaults); OB, breakers, OR15/30, opening gaps (OFF). All weight 0 |
| ⑦ Custom timeframes (4) | HTF / STF / EXE (4H / 1H / 15m), `active` only in Custom; auto-fit (ON) |
| ⑧ Detailed layers (10) | top-N per side (3); invalidation line; info table; session levels; HTF levels; structure labels (OFF); FVG/OB/iFVG boxes (OFF); ghosts; outcome traces; volume context |
| ⑨ Alerts (16) | one toggle per class (§14 defaults) |
| ⑩ Theme and accessibility (4) | up-colour convention; text size; custom bullish/bearish colours |
| ⑪ Advanced / research (8) | provisional sweep tag and alert (OFF); level learner (**Auto** / On / Off); volatility hysteresis (**Hys-B** / Hys-A); calibration window W_cal (Auto, 5,000-20,000); reference symbol (OFF); auction context (OFF); random-level baseline (OFF, Debug); engine start date (none) |

**Removed inputs:** `calcBars`, `atrLen` (fixed 14), all weights and `minScore`, the PoT model inputs, the order-flow inputs, killzones, volume-profile path cost, Terminal HUD, the Neon/Matrix/Ice/Mono themes.

---

## 18. What was removed or demoted, and why

| Removed or demoted (v2 lines) | Evidence | What replaces it |
|---|---|---|
| Five-pillar scoring (`evaluate`, weights, `minScore`, `f_tierW`; L696-738, 151-159, 523-533) | E3 D.2, H5/H6 (type, age, touches, stack carry no reach information); E8 (VC); E15 ablation (no group helps on ≥ 7 of 12 datasets); rows 150-151, 128 | frozen-prior rank by distance (§8.3) |
| Order-flow D vector (`drawD`, `ctrMult`, `kzHx`; L168-176, 2085-2093) | row 152: the draw-vector side was right 47.4-52.7% and cost 3.8-8.3 pp of first-touch accuracy; E1 R10 (bias colour wrong-way on CME 1h, MZ slope −0.90) | leading destination by geometry (§8.3) |
| Killzone affinity and logic (`f_kzAff`; L627-633, 1053-1062) | row 124 | descriptive "open volatility window" note (Detailed) |
| Live drifting PoT, `potMu`, σ50 `potSig`, `f_potModel`, `dolShown`, the PoT inputs (L194-200, 968-969, 1425-1434, 2276-2281) | rows 96, 161, 224; E1 0/99 drift tests; E15 D3.1 slope 0.51-0.73, in range on 0/12 (the analytic driftless core only; the default Empirical blend was not tested, E15 R10.7); C-22 | p₀ / RESEARCH prior + OE50 + K4 gate (§8, §10) |
| `f_calMult`, `f_raceAdj` (L1489-1504) | rows 167-168; E4 R4 (isotonic/binned recalibration lost 48/48) | OE50 (§10.3) |
| Volume-profile path cost (`f_pathVol`, VP cache; L1539-1547, 2094-2104) | row 115; C-18; E10 Q3 (VC) | nothing; the profile is OPTIONAL-OFF context (M11) |
| Coiling and inducement scores (L938-946) | rows 86-87; E4 R3 (no compression bonus); "inducement" as intent is L5 | nothing |
| `liqEvt` reversal/continuation mapping (L1139-1141, 1662-1676, 1704-1706) | row 68; E6 B.2 (0/42); E16 B.9 | lifecycle bookkeeping (§6.2) |
| Tier-decay registry eviction (L1975-1984) | row 128 | eviction by distance |
| 1.5-ATR fallback stop (`f_invalidation` L1465-1487) | prohibition 17 (arbitrary value) | INCOMPLETE "no structural stop" |
| `last_bar_index` calculation window and pre-calc trim (L99, 1647, 2091, 2095, 2105, 2251, 2259-2268) | OFFLINE_TOOLCHAIN §4.4b | every-bar engine; optional fixed-date start |
| Fresh HTF read as the default; the unshifted tuple pair (L984-996, `f_tfClosed` L592-595) | row 5; OT §5 R-13 (a)/(b) untestable offline; leak hazard | `[1]` reads only; fresh read not built in v1 |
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
| E17 T6 sentence; invalidation = boundary only; structural stop = E17 A3 geometry; Auto H = 20 on 15m-30m; 15m cone capped PROVISIONAL beyond 20 | E17 VC (R10 + R10b, 2026-12-04; [P-E17] resolved 2026-12-05): all stand; the T6 sentence was corrected (22 of 32; H = 40 added) | I1-I4 withdrawal only after a pre-registered test on fresh data (I3 leans negative, E17 R10); the T6 sentence changes only with a new verified result |
| CME cone capped PROVISIONAL at H ≥ 40 on EQIDX/ENERGY 5m-1h (§6.3) | E17 R10.5 (per-dataset TEST coverage; descriptive, no multiplicity control; static DEV fits on short TEST windows, not APEX's trailing window) | lift per root and TF when VP-D4 shows live coverage within ±5 pp pooled and ±8 pp per tercile at n_eff ≥ 25 on fresh data |
| Pine mechanics: P1 polylines, P2 rings, P4 Hys-B, P5 alerts, P6 HTF read | E14 VC in PineTS (R10 2026-12-04); TradingView compile, Bar Replay and realtime alerts NOT RUN | fixed after the user's compile and Bar Replay |
| Any "non-repainting" wording | VALIDATION_PLAN AC-4 and AC-7 on APEX (E13 is VC on DOL v2 only; its C7 replay cannot see commit-vs-reload divergence, which rests on the static lints and the user's Bar Replay) | not stated until the audit passes |
| CME 1h lvr weight | E3 R10.2 #2 | not used at launch (all 1h on p₀) |
| √k cone interpolation | NOT RUN in E1 | P6-F1 |
| Gate parameters and the block-window approximation of the anytime guarantee | A13 R8-G; D2 Q3 | P6-P1 |
| Survival-weighted break cost (CRR′) | design amendment | P6-B1 |
| PAV monotone projection of OE50 shifts | untested | P6-P1 reports its effect |
| W_cal sizing (≈ 7 probes per issue bar assumed) | arithmetic | P6-P1 measures the real rate |
| Entry-bar event test for BALANCED (t + 2) | E12 R10 amendment, untested | — |
| Provisional range allowed for markers | E1 §11.5 coverage 0.74-0.80 (n_eff-provisional cones); capped CME 5m-1h cones at H ≥ 40 rest on less: E17 R10.5 per-dataset out-of-sample coverage as low as 0.69 (CME 5m at H = 120: 0.69-0.75; YM_1h: 0.70-0.76) | P6-M3, reporting capped cells separately |

Reconciliation, 2026-12-05 (§1.3, §20.1). Resolved and removed from this table: BALANCED abstention at A_c = −1 and the ρ priors (E11 VC: kept, the abstention is an accuracy-neutral product choice); the sister-swept term (no longer built: RESEARCH, §21, its fresh-data re-run in §22.2); the volume-trust gate (E10 VC: kept as readouts with weight 0, type strings corrected in MATH F-22). Kept with a new evidence column: the E17 row (E17 VC), the Pine mechanics row (E14 VC in PineTS only; TradingView NOT RUN) and the "non-repainting" row (E13 VC on DOL v2 only). Added: the CME cone cap. Still pending: [P-E2]. The other rows rest on untested design choices that no landed verification touched, so they stay as written.

### 19.2 Phase 6 pre-registrations (frozen before any Phase 6 run)

| ID | Question | Data and method | Pass / consequence |
|---|---|---|---|
| **P6-M1** | Do APEX markers do worse than random entries? (**kill rule**) | the exact §12 definition and O7 fills, BALANCED and FAST, on CME NQ/ES/YM/RTY/GC/CL 5m/15m/1h and BTC 1h, walk-forward OOS; the block-aggregated difference (marker − placebo) in R before costs, with the permission-matched placebo of §12.8 and its cluster variance V̂_Δ (MATH F-67; net R per ledger reported beside it; RT_math pass 2). **KILL is decided on the fixed-sample 95% interval Δ̂ ± 1.96·√V̂_Δ**: Phase 6 looks once, so the anytime boundary (the chart's, which looks every bar) would only cost power, being 1.6-1.8× wider. BEATS and NO MATERIAL EDGE need the anytime CS (RT_math) | **if the fixed-sample interval lies entirely below −0.02 R on CME for a TF group, markers default OFF for that TF group**, the status line says "markers off: worse than random entries in testing", and the user is told before release. NO MATERIAL EDGE or INCONCLUSIVE: markers stay with the "no edge" record. BEATS changes no wording until it replicates on a fresh period |
| **P6-M2** | Are markers rare but alive? | same data, default inputs | ≤ 10 markers per side per 1,000 bars and ≥ 1 per side per 2,000 bars on 5m-1h CME in BALANCED; report 1m separately (costs may legitimately keep it below the floor); report the share of bars with a live scenario (soft target ≤ 1/3). Failure → adjust only persistence or the range requirement, never the cost check, and re-measure on a fresh period |
| P6-M3 | Range requirement | P6-M1/M2 with "Provisional allowed" vs "Full" | report both; keep the default unless M1 differs between them |
| **P6-P1** | K4 availability and false-label rate of this exact gate | simulated probe streams through the block-window gate: calibrated, and miscalibrated by 2/5/10 pp uniformly, by tercile and by session; plus the data-lab series | "ever" false-label rate ≤ 2% on miscalibrated streams; availability reported at 5k/10k/20k bars; W_cal and the off-hysteresis re-tuned only inside this pre-registered test |
| P6-P1b | Debiased ECE veto | as P1 | adopt only if its false-veto rate on calibrated streams is ≤ 2% and it lowers P1's false-label rate |
| **P6-F1** | √k cone interpolation | E1 data; coverage at interpolated k | within 2 pp of nominal **and** within 1 pp of the anchor coverage on the same origins, else draw anchors only. If the anchors miss nominal by as much as the interpolated points, the failure is the window's, not the interpolation's: it goes to W5, and "anchors only" would not fix it (RT_math) |
| P6-B1 | Survival-weighted break cost | E12 per-position gap and halt losses | CRR′ mean within the CI of the realised extra loss, **and** that CI's half-width ≤ 0.05 R per break class; a wider CI is INCONCLUSIVE, not a pass (a non-rejection test passes trivially on few positions; RT_math) |
| **P6-R1** | Every-bar engine within time limits (user, EXP-P4 Profiler) | 3 runs on 20k-40k-bar 1m/5m charts | median ≤ 50% of the failure point; else the §16.6 ladder in order |
| P6-S1 | Start-point parity | harness T5 with ≥ W_cal + H + 513 bars; skips 250, 1,000 and 1,009 | signal plots ≥ 98% agreement over the last 1,000 bars; disagreements within 2·H bars of the later start, counting only those not attributed (targets: by the typed causes of §20.2 R-67, with its planted controls and 2% cap; ATR-unit float plots: by the seed law, R-68; marker event, state, stop and CRR′: to a history-dependent check); DS identical; K4 identical only with ≥ 2·W_cal + H + 513 bars before the window, else NOT RUN (VP DEV-3, DEV-48, DEV-49, DEV-50; §20.2 R-39, R-65, R-67, R-68) |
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
| A-12 | C-11: default 60, range ≈ 20-120 | the discrete E17 grid; Auto = 60 or 20 on 15m-30m; live CMR_H check | E17 D.1, B4 (VC; the 1h usable set on TEST is 20-120, and Auto 60 on 1h is a post-TEST judgement against the frozen WF-dev set, E17 R10) |
| A-13 | 3.12 clause 1: a best target in band | plus leading destination, Approaching (frozen prior ≥ 0.5) and a structural stop 0.5-8 ATR | user decision 1; E6; A12 §3.14 |
| A-14 | 3.12 clause 6: a 6-bar cooldown; invalidated when the stop is traded through | plus one marker per (side, level); the stop is resolved by **touch** under O7 | E16 B.8; E17 T6 conventions |
| A-15 | C-24, parts of C-02: provisional on E8 | E8 flags cleared | E8 R10.6 (VC) |
| A-16 | C-26: "Draw Score: n" (unspecified) | "Draw Score n (rank)" = temporal percentile (K2) | a within-side rank always reads #1 |
| A-17 | row 222: secondary targets OPTIONAL-OFF | both sides' leading targets in Clean, equal weight | avoids a nearest-equals-direction cue; spec §33 requires both rankings |
| A-18 | E12: EM_H = A·m_h (per-hour median) | EM_H = A·M_{H,g} from the cone ring | one distribution, no duplicate state |
| A-19 | row 192: P2 every-bar sorted mirrors for all anchors | mirrors at k = H only; other anchors sorted on the last bar | per-bar cost; same Hazen estimator; parity re-test in BUILD_PLAN S11 |
| A-20 | E4 bucket edges start at 0.30 | 0.25 | covers the candidate domain (negligible) |
| A-21 | C-28: fixed-contract bands CMR 0.07 / 0.135 | CRR′_fix = (c + S·Σ N·g)/(1.9·A) with the CRR bands; CMR is a readout (RT_math) | E12 C2 derived 0.07 / 0.135 at E12's EM = 1.4 ATR; A-18 changed EM_H to the H-bar median (≈ 3.3 ATR at H = 60), which would make the same bands ≈ 2.4× more lenient (MATH AI-1, EX-11) |
| A-22 | C-04 (e): "no proven tercile bias" | (e)/(e′) as equivalence clauses for the current cell (RT_math) | the "not proven" form leaves K4 ON with the current cell off by > 0.05 in 72-99% of simulated one-cell ±0.10 streams (§10.5) |

### 20.1 Verification reconciliation, 2026-12-04

The R10 verdicts that landed between the 2026-12-03 read of §1.3 and 2026-12-05 (E6-E17 and the atlas red-teams) correct the ledger positions below. Reconciled on 2026-12-05; the ledger is still not edited, and these rows supersede it. Atlas red-team corrections that touch no ledger position are carried where they apply (MATH A2, §6.3, DATA_LIMITATIONS N19-N20, VALIDATION_PLAN Deviations DEV-1 to DEV-12). Each row quotes the verification that supports it; no row states a number with more confidence than its R10 section gives.

| # | Ledger position | This architecture | Evidence / reason |
|---|---|---|---|
| A-23 | row 65: "hazard 5-7% → 2-3% per bar" | M = 11 unchanged. For the adopted K = 3 the failure hazard is 11.0-13.4% at the first bar after acceptance, falling to 2.9-4.5% by bar 10, and equals the matched placebo (bar-1 excess +0.0 to +1.1 pp, every CI includes 0). The q80 of the failure time is 10 on every TF IS and 11 at 1h OOS | E6 R10.2 (8d, 8e), 12-04: "5-7% → 2-3%" was the K = 6 curve |
| A-24 | row 70 and the §3.5 heading: "universal across 5m-1h"; "β CIs 0.52-0.62"; "2-5 pp less under 1 ATR" | d_app(H) = 0.33·H^0.57 kept as a pooled fit. β is universal, but the per-TF d50/d80 are universal in 6 of 8 (H, quantile) cells: d50(H = 5) misses by 0.013 ATR (universal in 0/30 bootstrap seeds) and d80(H = 20) by 0.005 ATR (7/30). β CIs 0.52-0.63. Levels under 1 ATR are reached 2-6 pp less at H ≤ 5 (1h 0-0.5 ATR at H = 3: −5.8) | E6 R10.2 (8b, 8c, 8g), R10.3; 1h values after the BTC daylight-saving fix: c 0.308, β 0.591 [0.561, 0.628] |
| A-25 | rows 56, 72 and C-20: "no age at which a level behaves differently"; "the one 15m hit was clock composition" | no robust age effect. Besides the 15m age-1-day hit (clock composition), the pre-registered rule returns 1h 5-9 days with the side-specific S (IS −2.7 [−5.2, −0.00], OOS −5.6 [−9.2, −2.0]; 20/30 seeds, 2/5 sampling phases; none with the pooled S) and 5m 1 day in 14/30 seeds. None passes against the hour-matched baseline. Expiry stays a resource rule | E6 R10.2 (8a), R10.3, R10.5 (i) |
| A-26 | row 72: freshness "n.s. OOS p 0.054" | OOS +1.7 pp, p 0.054 on the pipeline placebo draw but p < 0.05 in 6 of 10 alternative draws (mean +1.8 pp). Small, non-directional, weight 0 | E6 R10.3 |
| A-27 | row 67: "nearest miss 15m WP OOS +4.6 pp, Holm 0.084" | the pipeline draw is the most favourable of 11. The 10 alternative draws give +2.3 to +4.0 pp (mean +3.4), best Holm 0.193. A.8 passes 0 of 42 cells in every draw | E6 R10.3 |
| A-28 | row 20: "carried by BTC (71% of pivots); each CME market lies inside its own null band" | established on BTC 1h only. The CME-only pool fails the registered rule (F3 −2.2 pp vs null −1.2 [−3.0, +0.1]; CME null means −0.4 to −5.1 pp), and on NQ 5m F3 is absorbed by tick ties | E7 R10 R3.1 |
| A-29 | row 27: "mostly BTC" | BTC-only out of sample: BTC +8.2 to +12.0 pp (Q2) and +10.6 / +10.9 (Q4), above its band; CME pool −1.7 to −4.0 pp, inside its null; CME F3 IS +4.5 [−0.5, +9.8], n.s. | E7 R10 R3.3 |
| A-30 | row 126: "holdout +13.4 [+2.8, +24.0]; +6 to +8 pp under an exact two-barrier null" | the holdout is fresh data, but its clock and null are fitted on that data: a replication, not an out-of-sample forecast test. The +6 to +8 pp two-barrier residual has an unidentified cause (it cannot be variance timing inside the window) | E8 R10.3, R10.5 #10, R10.6 |
| A-31 | rows 40, 128: "0 errors in 148 such cells"; "level type 0/33 Holm" | the 148 on-grid cells are exact by construction (they check E8's code; the empirical content is the off-grid error rate). 0/33 means no detected effect: per-type effects up to about 5 pp are not excluded (80% power at the Holm level needs 6.5-8.7 pp per type on 5m/15m, 8.1-13.2 pp on 60m) | E8 R10.5 #4, #7, R10.6 |
| A-32 | Part 1 E9 status and Part 5 E9 line: "the CME 1h H = 60 reversion P-ICs fall to 0 under a calibrated null"; row 91: "4.6% at abs z > 1.96 = null rate" | the 24 H = 60 P-ICs (19 as registered) fall to 0 under the simulated null, the NQ placebo and the mean of both placebos, and to 13 under the BTC placebo alone (YM_1h 12, RTY_1h 1), all in the one CME 1h Dec 2025-Apr 2026 episode; 0/38 useful at both H is unchanged. 4.6% is "the null rate" only against a test whose real null rejection rate is 7-18% on these segments; the H = 60 OOS share is 12.8% (IS 16.8%). Momentum weight stays 0 | E9 R10.2-R10.4: the block bootstrap with 9-55 blocks is anti-conservative (true SD 5-26% above the median bootstrap SE; HAC does not fix it) |
| A-33 | row 12 and Part 3.10: wFeed 0.4 for "cfd"; 0.6 for every non-index type | 0.4 for `volumetype` "tick" or type "forex"; 0 for "index", "economic", "fundamental"; 0.6 for every other type (MATH F-22). No "cfd" test: the v6 reference list has none, and CFD tick volume is caught by `volumetype`. What broker CFDs and spot metals report is the REG RI-4 user check | E10 R10 R3.6; volume has weight 0 either way |
| A-34 | rows 13-14: COLLAPSE gate and interleave / roll-bar detector (OPTIONAL-OFF, Debug) | neither is built in v1 (integInH = GAP ∨ HOLE, REG RI-2). If built later: COLLAPSE needs ≥ 10 prior sessions, so it cannot see a series that starts on a non-front contract, and it does not clean the next 20 sessions' RVOL baselines (leave flagged sessions out; median effect 0-8% on RVOL); the post-roll median RVOL is 0.80 on the 8 normal switches, on the ≤ 0.8 boundary, so excluding post-roll sessions is not robust; the interleave detector reads C_{t+1} and fires one bar late | E10 R10 R3.4, R3.5, R3.6; R2 (E4a) |
| A-35 | row 108: "the one pass (H1.4, Holm 0.045)" | Holm within Q1 (the registered rule) 0.033, 0.077 with ISO-week blocks; Holm over all 9 primaries 0.075 (0.071-0.085 across seeds), not significant; 0.045 was a lucky seed. It failed the hold-out; CONTEXT-ONLY unchanged | E10 R10 R3.1 |
| A-36 | row 110: HF3 "+4.2 pp [−0.4, +8.6]" | +3.4 pp [−1.5, +8.0], Holm 0.573, 15/21 (tick-grid geometry and a clean RVOL baseline); the lean is in FX (+10.1 pp [+0.4, +19.3] on 6/7 FX contracts vs +1.4 pp [−4.0, +7.0] on the 14 others; a post-hoc slice). The E5 HOLD base rate −4.8 pp is a tick-discreteness artefact: −0.95 pp [−2.34, +0.38] on the tick grid. EXCLUDE unchanged | E10 R10 R3.2, R3.3 |
| A-37 | row 117: "vs true Binance aggressor flow, 1-minute intrabars agree 55-64%" | the intrabars are Bitstamp's, a linked venue, scored against Binance truth: a cross-venue test. A same-venue test is open (E10 G4). EXCLUDE unchanged | E10 R10 R3.7 |
| A-38 | Part 1 and Part 5 E10 status "P"; rows citing E10 with status P; C-18 "(E10 pending …)"; Part 3.10 "provisional" | VC (2026-12-04); no decision changes | E10 R10 R5 |
| A-39 | row 35: "1H/15m on 5m −1.3 pp [−2.6, −0.0] (wrong sign)" | with 1-week blocks −1.3 pp [−2.7, +0.2], p 0.086 (4-week blocks p 0.10): the wrong sign is not significant OOS; IS stays negative (−1.8 [−2.6, −1.1]). λ = 0 unchanged | E11 R10 R3 (A3) |
| A-40 | row 142, C-13, Part 3.2 ("optional, provisional" sister-swept shift), Part 5 E11 line: "OOS refit +0.138 …", "the IS value whose OOS gain was validated" | not an independent confirmation: E11's OOS rows are 40.4% of the sample on which smt_inter found the effect and chose its 2-31 age bucket (37.8% of state rows). That sample pools to +0.0777 [+0.023, +0.133]: a null earlier 60% (+0.047 [−0.030, +0.125]) and a later 40% (+0.138 [+0.058, +0.218]). Grade weak. v1 does not build the term (RESEARCH, §21); it is built only if C2, re-run unchanged on bars after 2026-04-15, passes; if it fails, row 142 is dropped | E11 R10 R3 pass 2 (C2), R6 |
| A-41 | Part 1 and Part 5 E11 status "P"; C-12 "provisional"; Part 3.9 "provisional"; rows 35, 133-134, 138, 140-144 status P (E11) | VC (2026-12-04): λ = 0, `[1]` + `lookahead_on`, BALANCED abstention (accuracy-neutral product choice), SMT weight 0, reference defaults and the §5.4 ρ priors stand; the C6 null holds with a true `[1]` sister read and without the corrupt GC 1h events | E11 R10 R3, R6 |
| A-42 | row 203: presets by `syminfo.root`; the thin window and daily halt "on CME symbols" (undefined) | presets only when `syminfo.type == "futures"` (crypto preset only when `"crypto"`); the CME template, thin multiplier and halt/weekend calendar only for futures on CME, CBOT, COMEX or NYMEX prefixes; Manual cash fee ÷ tick value only for futures, the percent fee otherwise; a break that starts at the decision bar's `time_close` belongs to the plan; malformed event lines and unknown tiers are rejected and counted | E12 R10 pass 2 (NYSE:CL got CL futures costs at 7.8-9.9% of price; EURUSD Manual cost 5.76 price units; BTC 13.75 bp in the thin window; a EUREX symbol flagged on 712 of 1,500 bars) and pass 3 R10.4c (the 17:00 ET boundary: 60 of 720 NQ 5m bars unflagged), all reproduced in PineTS on E12's sketch |
| A-43 | provisional flags [P-E14], [NR-E13] | cleared: E14 VC (PineTS only; the TradingView NOT RUN status stays in §19.1); E13 VC on DOL v2, not yet run on APEX; "non-repainting" wording still waits for VALIDATION_PLAN AC-4/AC-7 | E14 R10 and E13 R10 (2026-12-04), as A-15 did for E8 |
| A-44 | 3.12 clause 2: cone n_eff ≥ 25 (as amended by A-4) | on EQIDX/ENERGY charts from 5m to 1h with H ≥ 40 the cone status is capped at PROVISIONAL even at n_eff ≥ 25 (§6.3), with no coverage claim; lifted per root and TF only on VP-D4 fresh-data evidence | E17 R10.5 / R10b: per-dataset TEST coverage fails in every CME 5m set at H ≥ 40-60 (0.69-0.75 at H = 120) and on CME 1h (YM_1h at every H, ES_1h at H = 10-80, CL_1h at H ≥ 40); E17 Part D item 5 [R10b] |
| A-45 | Part 1 and Part 5 E17 status "P (TEST evaluated twice)"; C-11 and the rows citing E17 as provisional | VC (R10 + R10b, 2026-12-04; [P-E17] resolved 2026-12-05). The T6 tested-record sentence is corrected: net R is negative as a point estimate in 32 of 32 cells, but its CI lies below 0 in only 22 of 32 (5m at H ≥ 20 and 15m at H = 20-80 are indistinguishable from 0), and the 1h edge vs matched random also excludes 0 at H = 40. The 1h usable H is 20-120 on TEST; Swing "H = 60 acceptable" is a disclosed post-TEST judgement. The horizon grid, Auto H, invalidation = boundary only (absence of evidence) and the stop geometry stand | E17 R10 (P1, P2), R10.5, R10b |

### 20.2 Design rulings 2026-12-06

The open design points below come from the Phase 5 build (the S0-S5 step logs and reviews in `apex/APEX_TESTS/phase5/STEP_LOG.md`), from section 5 of the Phase 5 reference cards (`apex/APEX_TESTS/phase5/ref/ref_s*.md`) and from the Phase 6 SUT-R scaffold (`apex/APEX_TESTS/phase6/ref/README.md` "Open items"; AI-S1…AI-S24 in `sutr_signal.py`).

**How each ruling was chosen.** Each ruling takes the reading that:
- the evidence supports;
- ARCH, MATH, DOL, FORECASTING and the REGISTRY can all state without contradiction;
- Pine v6 can implement;
- an offline test can check.

Where the evidence is silent, the ruling takes the more conservative and more honest reading.

**Where the changes are recorded.**
- The governing text is fixed in place, and each fix cites its ruling id.
- Changes to built steps (S0-S5) are FOLLOW-UP notes in STEP_LOG.
- S6 had started when these rulings were written (STEP_LOG orchestrator note, 2026-12-06 15:49 UTC), so the S6 card is unchanged and S6 items are a FOLLOW-UP note for the S6 reviewer.
- Rows A-23…A-45 stay settled. No ruling below contradicts them.
- The map from every SUT-R item to its ruling is in `apex/APEX_TESTS/phase6/ref/README.md` "Design rulings".
- Code changes are listed as follow-ups. No `.py` or `.pine` file was edited with these rulings.
- **Citation:** other documents cite these rulings as "ARCH §20.2 R-n", and this document cites them as "§20.2 R-n". The risks R-1…R-15 of §23.1 and the RT/OT register ids are different lists.
- **Precedence:** where a ruling and older text in any APEX document disagree, the ruling governs until that text is corrected.
- **R-56…R-59** were added by the independent rulings check (2026-12-06) for open points the first pass left unruled; the same rules apply to them.
- **R-60…R-66** (residual rulings, 2026-12-10) answer the points that the parity-reference follow-ups, their verifier and the rulings check left open. The same rules apply to them, with these additions:
  - S0-S6 are built and S7 had started (STEP_LOG orchestrator note, 2026-12-10 13:10 UTC). Changes to those steps are STEP_LOG FOLLOW-UP notes, and only the cards S8-S20 are edited. No R-60…R-66 item changes S7.
  - Where one of these rulings corrects or completes an earlier row (R-16, R-21, R-24, R-25, R-26), that row now cites it.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-49 (R-65). The frozen prefix is untouched.
- **R-67…R-69** (the S9 milestone T5 ruling, 2026-12-11) set the start-point rule for the target plots, the class of ATR-normalised float plots and the user disclosure of history-dependent targets. The same rules apply, with these additions:
  - S0-S8 are built. S9's code is written but the step is not recorded: its fixer was stopped for this ruling (STEP_LOG orchestrator note, 2026-12-11 01:21 UTC). So the S9 card is clarified, the cards S10-S20 are edited, and the S9 fixer applies the rulings from the dated STEP_LOG FOLLOW-UP.
  - Rows R-31, R-53 and R-65 now cite them.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-50 (R-67, R-68). The frozen prefix is untouched.
  - The analyses and the planted-control runs behind them are in `apex/APEX_TESTS/phase5/t5_analysis/` (`attribution.md`, `adversarial.md`, `lead/`).
- **R-70…R-92** (the SUT-R integration rulings, 2026-12-11) rule every open row of the SUT-R integration (`apex/APEX_TESTS/phase6/ref/notes/integration.md` §3, A-1…A-83), its verifier's residual (the M17 → M04 read) and the README items still open after the integration (AI-R6, AI-L18, AI-K23, AI-K27 and the R-1 arrival window). The same rules apply, with these additions:
  - S0-S8 are built, and S9's code is written while its fixer applies the S9 milestone ruling. Changes to S0-S9 are a STEP_LOG FOLLOW-UP for the later step writers and the S20 reviewer, not for the S9 fixer; only the cards S10-S20 are edited.
  - Where one of these rulings corrects or completes an earlier row (R-1, R-8, R-14, R-40, R-43, R-48, R-54, R-56), that row now cites it.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-51 (class (c) names the nine-digit comparison; X-MERGE, X-PATH, X-BAND and the drawing comparison read as these rulings say). The frozen prefix is untouched.
  - Every code follow-up, for SUT-R (file:function) and for Phase 5, is listed in `apex/APEX_TESTS/phase6/ref/notes/rulings.md`. No `.py` or `.pine` file was edited with these rulings.
- **R-93** (the R-67 export definitions, 2026-12-11) defines what R-67 and DEV-50 name but did not define (SUT-R `notes/followups.md` §4 item 2): the near set, the window `wT0`/`wT1` and wS per kind, the nearest in-band candidate, the challenger export and the decision records. The same rules apply. It codifies the definitions the S9 probe already uses (STEP_LOG S9 FOLLOW-UP item 3, as corrected by the S9 T5 ruling check). R-67 cites it, and §6.1 lists the two window fields. No pre-registered definition changes, the frozen prefix is untouched, and no `.py` or `.pine` file was edited with it.
- **R-94** (the S10 Draw Score start-point ruling, 2026-12-11) answers the S10 gate's B6 conflict (STEP_LOG "S10 step writer notes", 2026-12-11). The same rules apply, with these additions:
  - S0-S9 are built. S10's code is written but its gate has not passed, so the S10 fixer applies the ruling from the dated STEP_LOG entry "ARCHITECT RULING R-94 (2026-12-11)". The S10 and S20 cards cite it.
  - Rows R-24, R-61 and R-68 cite it.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-53 (P6-S1's Draw Score identity). The frozen prefix is untouched.
  - No `.py` or `.pine` file was edited with it.
- **R-95…R-101** (the SUT-R round-2 rulings, 2026-12-11) rule the seven architecture issues of the SUT-R round-2 completeness critic (commit `e6de41f`; tools README SP-31, SP-34 and CR-4): the binding start-point pairs and K4 NOT RUN (R-95), the S20 probe export (R-96), the Pine's same-print windows (R-97), first touch (R-98), ETA50's identity clause (R-99), the prior cell's static clause (R-100) and the DS count identity (R-101). The same rules apply, with these additions:
  - S0-S9 are built. S10's code is written and its fixer is applying R-94; no S10 item changes. The build work these rulings create (R-96, R-97, R-100) belongs to S20, the next step that owns M04 and the probe, and the S20 card cites them.
  - Rows R-11, R-19, R-22, R-39, R-67, R-72, R-93 and R-94 cite them.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-54 (R-95's binding pairs and K4 status, and R-100's C2 static clause). R-98, R-99 and R-101 confirm DEV-53 without change. The frozen prefix is untouched.
  - The tools follow-ups (`apex/APEX_TESTS/phase6/tools/`) are named in the rows. No `.py` or `.pine` file was edited with these rulings.
- **R-102…R-105** (the S10 re-review rulings, 2026-12-12) rule the four issues of the independent re-review of S10 (commit `49b3ec5`; verdict pass_with_issues: no defect in the evaluator, the controls or the Pine, and every number reproduced): the control dataset (R-102), where R-67's tail and cap are read (R-103), the ring-class hardening (R-104) and what PC-DS5 detects (R-105). The same rules apply, with these additions:
  - S0-S10 are built and S11 is in progress (its writer is the single `.pine` writer). No item goes to S11. The tools work (R-103, R-104, R-105) belongs to S12, the next card not yet started, so it lands before S14's milestone, the next reader of the ring class. The S14 and S20 cards name the control files (R-102) and require the hardened class.
  - Rows R-67, R-94 and R-95 cite them.
  - One pre-registered definition changes: VALIDATION_PLAN DEV-55 (where DEV-50's tail and cap are read; the controls' files; C1's presence check; b derived; the ring window statement as a consequence). The frozen prefix is untouched.
  - No `.py` or `.pine` file was edited with these rulings. The re-review's evidence is scratch (not committed); the numbers these rows use were re-derived from it.

**Notation.** In the table:
- A′_t is ATR14 at the previous close (A_{t−1});
- the key is the creation triple (kind, keyTk, formT);
- "engine bar" means a bar on which `barstate.isconfirmed and dataOK` held.

| # | Question | Ruling | Reason | Affects |
|---|---|---|---|---|
| R-1 | Origin lockout: does it apply to every candidate (§6.2 row 3 → 4, MATH F-12) or to zones only (DOL AI-3, REG LIQ-05)? Which ATR does `maxAway` use, and where does an HTF zone start? | **Zones only** (FVG, OB).<br>**Lockout clearance (3 → 4):**<br>• chart zone: `bar_index − confBar ≥ 3` and `maxAway ≥ 1`;<br>• HTF zone: `maxAway ≥ 1` only;<br>• point levels: 3 → 4 on the first engine bar after insertion that survives E3.<br>**`maxAway`:**<br>• kept on zones only;<br>• updated at E3 before the price events: maxAway = max(maxAway, (P − low_t)/A′_t) for side +1, mirrored for side −1;<br>• unchanged while A′ is na or ≤ 0.<br>**HTF zone on its arrival bar:** the same update runs once at E6 on arrival, floored at 0, with the arrival bar's own high and low (R-79). | v2 L729 and ledger row 55 lock out imbalances only. Point levels are "left" by construction (p right bars, or a closed window) and by the 0.25-ATR band floor. One formula (DOL Z2) avoids a second arrival rule. | M04, M06; S7, S8; MATH F-12; REG LIQ-05; DOL Z1-Z2 |
| R-2 | Which transitions push the dead key: every terminal state (§6.2) or only first trade-throughs (DOL §3.3/§5.2)? May ejected or trimmed levels re-enter? | The key is pushed **only** at:<br>• 7b;<br>• 8;<br>• zone delivery 12;<br>• an arrival-guard rejection (E-5).<br>It is never pushed at 9, 10, 12 (AH), 13, 14, a registry raid-drop or a registry eviction.<br>Registry-backed levels that were ejected (13) or trimmed (14) re-enter from `lqReg` under their old key. Ejected HTF zones re-enter from `imPark`.<br>**The ring:**<br>• holds 64 keys, FIFO;<br>• never holds a key twice;<br>• has one write path, `f_pushDead(key)`, used by M06 and by M04's arrival guards. | A dead key exists to stop a **traded** level from returning (v2 L1722-1728). A segment break (13) leaves the level's status unknown, not traded. Ejection and trim are resource rules (E6 B.6). | M04, M06; S7, S8; §6.2; REG LIQ-13 |
| R-3 | Who owns the segment break (§6.2 gives it to M04 at E6; §4.2 E3 and DOL AI-19 give it to M06 at E3), and what does it reach? | **Owner:** M06, at the start of E3, before any price event.<br>**On a HOLE bar (R-25):**<br>• every object in `lqPool`, `imPark` and `lqWatch` → 13, with an event and no dead key;<br>• every `lqReg` entry is dropped, with no event.<br>**Arrivals:** a level whose formation window (first window bar → its confirmation bar) contains a HOLE bar is not inserted and pushes no key. | A trade-through may hide inside the hole, so no window may cross a segment (E3 A.0). Unknown status means no dead key. | M01, M04, M06; S7, S8; §6.2 |
| R-4 | Insert order at E6 (§4.2 list vs DOL §3.5). The registry path, `RC_REENTRY`, re-entry into a full pool, and ties. | **Order:** DOL §3.5 governs:<br>1. chart swings;<br>2. range edges;<br>3. chart FVG;<br>4. HTF FVG;<br>5. registry pushes (STF/HTF pivots, PD/PW/PM, sessions, OR);<br>6. registry re-entry, then park re-entry;<br>7. promotion 3 → 4;<br>8. ejection;<br>9. budget trim;<br>10. registry and park caps.<br>**Registry path:**<br>• registry sources enter `lqPool` **only** by re-entry, through the merge path with `countEq = false`;<br>• re-entry runs when τ mod 5 = 0 or when an entry was pushed this bar, in registry order (oldest first);<br>• park re-entry is tested on every engine bar;<br>• `RC_REENTRY` is set on every registry or park entrant.<br>**Full pool:** an entrant enters only if its d is strictly smaller than the farthest non-incumbent's, which is then trimmed (14).<br>**Ties:**<br>• for "farthest", the larger key goes;<br>• a merge goes to the earliest-created member;<br>• a re-merge that changes no field is not counted as a merge. | Fixed order plus descending removals make the pool deterministic (DOL §3.5). This is v2's registry design (DOL §3.4). Strict "nearer" prevents trim/re-entry churn (DOL AI-10). | M04; S7; §4.2 E6 |
| R-5 | One lifecycle event per side per bar: which object does the aggregate take, and whose flags are exported? | DOL §5.4.<br>**Candidates:** events whose destination is 7b, 8, 9, 10, 11, 12 or 13. Touch (6) and revert (4) are per-object records only.<br>**Selection:**<br>• the object with the lowest `rank` at t−1 is taken;<br>• unranked objects (state 3, out of band, watches, parked zones) come last;<br>• ties go to the smaller key, compared lexicographically as (kind, keyTk, formT);<br>• the code is 0 when no candidate exists.<br>**Exports:**<br>• `evSweep`, `evReject`, `evReclaim`, `evAccept`, `evConsume` and `evZonePartial` are the **selected** event's;<br>• `evAny[σ]` keeps the any-object view;<br>• the probe's "lifecycle event code per side" is the selected destination state. | E6 D.3 (iii). The earlier priority-list proposal (README AI-R3) is withdrawn. | M06, M24; S8, S16; DOL §5.4; VP §1.3 probe |
| R-6 | Zone lifecycle (§6.2 has only "zone 4/5 → 11"); touch on states 3 and 11; parked zones; KD_GAP; repeated crops | **DOL Z1-Z6 govern** (delivery fixed at CE, δ = 0.5):<br>• 3/4/5/6/11 → 12 when fill ≥ δ;<br>• otherwise → 11, with the crop.<br>**Touch:** L4 moves only 4/5 → 6. Touch attributes (`touches`, `lastTouch`) update on states 4, 5 and 6 only; states 3 and 11 are not moved by a touch.<br>**Repeated crops:** each is an 11 → 11 event.<br>**Ejected HTF zone:**<br>• it records event 13, then enters `imPark` with `st = 3`, keeping `maxAway`, `fill` and its key;<br>• parked zones take Z2-Z4 only;<br>• a park eviction is event 14;<br>• a registry eviction has no event.<br>**`KD_GAP`:** a point level for the lifecycle (L-rules at the pre-gap close), a zone for merging (it never merges with points). | DOL AI-16; E6 D.2. One delivery rule, no input (§17.5). | M06, M07; S8; §6.2 |
| R-7 | Lifecycle bookkeeping | **GAP flag:** the event flag GAP = `open_t` beyond P. M01's `gapBar` (4·A rule) is a separate integrity flag.<br>**Counters:** k and j count **engine closes** after ts (k = 0 at ts).<br>**Watch FIFO:** an eviction beyond 32 has no event; it is counted, and the episode is "unresolved".<br>**E3 order:**<br>1. segment break;<br>2. `lqPool`;<br>3. `imPark`;<br>4. `lqWatch` as of t−1;<br>5. append this bar's new watches;<br>6. `lqReg` raid-drop.<br>**A′ na or ≤ 0:** pen na, label NONE, `maxAway` unchanged; transitions are unaffected.<br>**Shock and displacement:** shock = TR ≥ 3·A′. Displacement uses A′. MSS is M03's post-hoc label, not M06's.<br>**Trade-through on a non-engine bar:** the next engine bar tests the max high / min low over the bars since the last engine bar (history reads ≤ 500) and stamps the event on itself. The close used is its own.<br>**`tradedBest[σ]`:** counts L6, L7, Z3 and Z4 of T_σ(t−1). | A non-engine bar has invalid data (`dataOK` false), so its close decides nothing. Reading its high or low keeps invariant 6 (no live target is traded through) true. | M06; S8; DOL §5.3, §5.4 |
| R-8 | Invariant 2 and VP X-MERGE: "no same-side pair within 0.10·A" on every bar, or at creation? | **At creation only** (a pair made by an outward merge on the creation bar: R-70). On each creation bar, a new point candidate must not lie within 0.10·A_t of a live candidate of its merge class.<br>Pairs that later fall within 0.10·A_u (A grew, or an outward merge moved a price) are reported, not violations.<br>Duplicate live keys are always violations. | DOL §5.5 and E6 D.1 define merging at creation. A growth makes later pairs on 361 of 1,987 NQ 1h bars (SUT-R smoke), with no defect. | M04; S7, S19; VP X-MERGE (DEV-44) |
| R-9 | Lifecycle test definitions: VP test 6 says "levels jumped over are terminal next bar", while ARCH/DOL put them in 8 or 7b on the gap bar. S8's "inside E6's reported ranges" | **Test 6:** a level jumped over by the open leaves the target set **on the gap bar**: 8 if the bar closes back at or through P, else 7b with the GAP flag (no sweep evidence). It becomes terminal later by L8-L11.<br>**S8 ranges:** each per-TF share is compared with E6's per-TF value and with the cross-TF min-max (GAP inside the denominator). Every difference is explained. | The trade-through happens on the gap bar, and E3 records it at that bar's close. 7b is not terminal. | M06; S8; VP test 6 (DEV-43) |
| R-10 | FVG quality gate: `fvgQMin` 0.45 (§17.4, DOL T9) has no formula in ARCH or MATH, so SUT-R cannot apply it (R-L1) | **Kept, with its formula stated** (MATH F-11b = v2 L958-965, L2061-2083, with `dispMult` fixed at 1.2, DOL_V2_MIGRATION M026):<br>• **Bullish chart FVG confirmed at t** (middle candle t−1):<br>&nbsp;&nbsp;q = 0.40·min(1, Body_{t−1}/(1.2·A″)) + 0.20·ρ_{t−1} + 0.20·min(1, (lo_t − hi_{t−2})/(0.75·A″)) + 0.20·𝟙[t − bosUpBar ≤ 3];<br>&nbsp;&nbsp;A″ = nz(ATR14_{t−2}, ATR14_t); ρ = Body/range, 0 when the range is 0;<br>&nbsp;&nbsp;q is halved unless C_{t−1} > O_{t−1}.<br>• **Bearish:** mirrored.<br>• **Gate:** a chart FVG is a candidate iff q ≥ 0.45. It is tracked (`imFvg`) either way.<br>• **BOS tracker** (M129, kept): `obSwingH` = the latest chart swing-5 pivot high (M03); BOS_up_t = C_t > `obSwingH`. On a BOS the tracker is set to na, and `bosUpBar` = t. The BOS test reads the tracker before this bar's pivot update. Mirrored for lows.<br>• **HTF FVGs** have no gate; their quality is an attribute only.<br>• Quality never enters d, rank, pPrior or any probability. | This is the v2 behaviour that ARCH §17.4, DOL_V2_MIGRATION M022/M105/M129/M177 and AI-5 keep (ledger row 78: CONTEXT-ONLY clutter filter). Removing it would change v2's candidate set with no evidence (S7's G5 is a prefix test of the script against itself, so it would not detect the change). Stating the formula makes it testable offline. | M03, M07; S7, S8; §17.4; MATH F-11b; DOL T9; REG IMB-02; SUT-R `sutr_liquidity` |
| R-11 | Source interfaces and styles | **PD/PW/PM:** formT = the R4-R6 `time[1]` (the completed period's open). M13 exports `pdT`/`pwT`/`pmT` (built in S4).<br>**M13 pivots:** carry their row (HTF/STF), and `src` comes from the row, not from `tfSec`.<br>**Swing style** "HTF swings" = HTF row pivots only.<br>**Sessions** are OFF above 1h.<br>**Custom style** = the Day Trading column.<br>**EQ regions OFF** keeps merge de-duplication.<br>**OB, breaker and opening gap:** OFF by default and outside Phase 6 parity scope.<br>**Same print:** within 0.5 tick, and on j's own candle or inside j's STF/HTF window (R-93; the Pine's pivot and HTF FVG wT1: R-97).<br>**`countEq`:** true for chart swings and range edges only.<br>**Anchor scan:** covers chart bars from the end of the formation window (HTF FVG: `confT`) to t, at most 300. A window level is untraded inside its own window by construction.<br>**`tfOpenBar`:** a display-anchoring helper only. | DOL §3.1, §3.3 (SUT-R R-L7…R-L11). Each reading is the one DOL states or implies. | M04, M13; S7; S4 follow-up (none in code) |
| R-12 | FVG trackers, void merge, iFVG | **Void merge:** same kind; the earlier FVG extended at t−1, untouched (mitigation 0) and live (3-6); union of bounds; the first FVG's key kept; `nMerged` += 1; `RC_VOID`.<br>**Inversion:** a strict close beyond the far edge. It wins over mitigation.<br>**Tracker age cap:** 500 bars.<br>**iFVG** is dropped on:<br>• a close back through;<br>• more than 2 closes inside;<br>• age 500 (DOL_V2_MIGRATION M050).<br>HTF FVGs are `Liq` only, never in `imFvg`. | SUT-R R-L16…R-L18 match DOL §5.3 and the migration map. | M07; S8 |
| R-13 | Regions (M05) | **Centre:** (lo + hi)/2 (DOL §4.3 governs; MATH F-14b fixed).<br>**Primary member:** the nearest by d_t.<br>**Cap:** ≤ 40 regions in total. The pool cap implies it, so no per-side cap logic is needed.<br>**Source families:**<br>• structure {SWING, STF, HTF};<br>• calendar {PD, PW, PM};<br>• session {sessions, OR};<br>• range {RANGE};<br>• imbalance (any zone member; a zone member counts in this family only, R-57).<br>`RC_CONFLUENCE` is set at ≥ 2 families. | Display only, weight 0. Every pool member is in exactly one region. `SRC_IMB` has no `RC_SRC` bit, so zones need a family of their own. | M05; S7; MATH F-14b; DOL §4.2-§4.3 |
| R-14 | Owners and units of the dynamic RC bits (`RC_FRESH`, `RC_PRIOR_SWEEP`, `RC_ROUTE_*`) | **M05 writes:** `RC_REGION_MULTI`, `RC_CONFLUENCE`.<br>**M17 writes:**<br>• `RC_APPROACH`, `RC_IMMINENT`;<br>• `RC_FRESH`: `confT` in the current or previous trading day of M12's trading-day index `tdIdx` (no template: the UTC date); a level's day is that of `confT` − 1 ms (R-84);<br>• `RC_PRIOR_SWEEP`: a 7b or 8 event on that side in the last 24 engine bars, any object;<br>• `RC_ROUTE_*`: on T_σ only, from DOL §7.3's counts.<br>Every bit is cleared and rewritten every engine bar. | DOL §12.3 assigns dynamic bits to M05 and M17 but names no owner per bit. A trading-day index exists only in M12. | M05, M12, M17; S6 (follow-up), S10 |
| R-15 | Eligible states (§8.1 "Active", MATH F-12 {4, 5}, DOL AI-1 {4, 5, 6, 11}) | `st` ∈ {4, 5, 6, 11} **and** 0.25 ≤ d ≤ 6.<br>A retained out-of-band incumbent (R-16) is ranked at d̃ and listed. | 6 and 11 are untraded live targets (DOL AI-1). | M17; S10; §8.1; MATH F-12 |
| R-16 | Retention of the incumbent: DOL §8.3 keeps it while 0 < d ≤ 6.6, so an exact equal close (d = 0) drops it (S2 residual: 6 BTC bars) | Retained while `st` ∈ {4, 5, 6, 11} and **0 ≤ d ≤ 6.6** (d = 0 included).<br>d na is not retained.<br>Leaving the d band while `st` stays in {4, 5, 6, 11} is a "band" death (`tgtChgWhy` 5). A state exit takes its R-21 code 2, 3 or 4 (R-62). | A live level at d = 0 is touched, not traded. Dropping it swaps the target at the touch, which is the overhaul P1 defect that DOL AI-4 exists to prevent. | M17; S10; S2 follow-up; §8.3; DOL §8.3 |
| R-17 | Ties, leading side, Approaching | **Rank order:** `pPrior` descending, then smaller d, then smaller key.<br>**Leading side:** per MATH F-31: +1 iff T₊ exists and (T₋ is none or pPrior(T₊) > pPrior(T₋) + 1e-6); mirrored for −1; else 0.<br>**Approaching:**<br>• 4 ↔ 5 is derived for every pool object in 4/5;<br>• `RC_APPROACH` is set on every live object with pPrior ≥ 0.5;<br>• `approachingUp/Dn` is T's predicate;<br>• the d ≤ 0.33·H^0.57 clause is a guard for na `pPrior` only. It never binds; bound cases are counted. | Deterministic order. §8.3's "the other side has no in-band target" lets both sides lead when both incumbents sit outside the band. | M17; S10; §6.2, §8.3 |
| R-18 | Draw Score: ring window, η*, the count, rounding | **Ring:** one slot per bar, `bar_index` ∈ [t − 499, t]. A bar without an engine run, or a side without T, leaves an empty slot. The ring includes bar t (pushed at E10 before DS is read).<br>**DS:** only on warm engine bars (≥ 513); "DS —" below 100 values.<br>**η\*:** logit(clamp(pPrior, 1e-6, 1 − 1e-6)) in **both** cells.<br>**Count:** `array.binary_search_rightmost` plus the equality fix (MATH F-33's "leftmost" is wrong).<br>**Rounding:** `math.round` (ties up).<br>**S10 PineTS unit test** of `binary_search_rightmost`: value absent, duplicates, below the first element, above the last. | One code path for both cells (≤ 1e-12 apart, ref_s10 D4). "Last 500 confirmed bars" counts bars, not engine runs (ref_s10 D8). | M17; S10; §8.4; MATH F-33 |
| R-19 | ETA50, first touch, dTk, imPark, Classic zone | **ETA50:** computed every engine bar, shown only in Detailed/Debug; its start-point identity clause is gated (R-99).<br>**First touch (`f_raceH`):** on the last confirmed engine bar only, on the raw d of both T; na without both. P6-S1 compares no first-touch field (R-98).<br>**dTk** = round(abs(P − C)/mintick).<br>**`imPark`** is never ranked.<br>**Classic zone:**<br>• it shows T of the shown side;<br>• another leading side takes over after 2 consecutive engine bars (immediately when nothing is shown or the shown side has no T);<br>• with no leading side, the shown side is kept while its T exists. | ETA50 is 8 p₀ evaluations, cheap, and VP-C3 compares it per bar. The race series is the expensive part. | M17; S10, S18; §8.5 |
| R-20 | Probe population and role 1 (§10.2 "nearest Active … always probed") | **Population:** per side and bucket, the nearest **eligible** candidate (R-15).<br>**Role 1:** T_σ when T_σ is eligible. No role-1 probe while T_σ is outside [0.25, 6].<br>**`pDisp`:** uses the O5 shift of bucket b(d̃). | During challenger periods, and for a retained incumbent, T_σ is not the nearest candidate (DOL AI-5). | M21; S12; §10.2 |
| R-21 | `tgtChgWhy` codes | 1 = first target;<br>2 = lifecycle (trade-through, delivery, segment break);<br>3 = ejected;<br>4 = trimmed;<br>5 = band (the d clause of R-16 only; R-62);<br>6 = challenger;<br>7 = unexplained (VP X-WHY requires 0). | ARCH named causes but no numbers. | M17; S10, S19; probe |
| R-22 | The prior cell flips when lvr turns na after warm-up (§8.4 says the source is fixed); asset class | **Cell:** evaluated per bar. A RESEARCH chart whose lvr is na on a bar uses p₀ on that bar. The flip is counted (Debug), and the ring is not emptied.<br>**Asset class:** §8.2 governs (root sets only when `syminfo.type == "futures"`). In a start-point check the static clause is a declared run input, never an engine export (R-100). | lvr is na only on invalid A or ATR100. p₀ is the honest fallback, and emptying the ring would erase 500 bars for one data fault. | M02, M17; S10; §8.4 |
| R-23 | SUT-R needs the challenger as a pure function; the S10 gate never checks it (`check` accepts any exported target) | MATH F-30b states the update as a pure function of (incumbent, rank-1 candidate, stored challenger key, counter, n_ch). S10 exports the rank-1 candidate's key and `pPrior` per side. The S10 acceptance adds a replay: the exported T sequence equals the pure-function replay with 0 mismatches. | Makes the challenger testable offline. Without it, the rule that decides the displayed target is never checked. | M17; S10; MATH F-30b |
| R-24 | S10 T5 on RESEARCH charts: lvr's ATR100 seed still moves η* about 1e-5 at bar 1,013 (ES 5m skip 250: 10 DS bars differ, last 1,348) | **NONE charts:** DS is identical after 513 + 500 bars.<br>**RESEARCH charts:** DS is identical from bar 1,349 of the later run, so the ES 5m milestone run uses skip ≥ 1,000 **and** compares from bar 1,349 (R-61: "or" does not hold on every stream).<br>**Target differences in the ring:** a DS difference that an R-67-attributed target difference causes through the ring is attributed, not a failure (see R-94).<br>**VP W9** ("identical on the last 1,000 bars") is unchanged by this row; R-94 (DEV-53) adds the bars it attributes. | The ATR100 RMA seed decays as 0.99ⁿ. This is a property of the formula, not of the code. | M17; S10 |
| R-25 | HOLE versus scheduled breaks (S3 flags every > 4 h gap until S6) | HOLE_t iff the gap [`time_close`_{t−1}, `time`_t), minus its overlap with the template's scheduled breaks, exceeds 4 h.<br>With no template, every > 4 h gap is a HOLE (REG DQ-02).<br>Holidays and early closes are unpredicted. Their gap is a HOLE only when its unscheduled part exceeds 4 h: a full-day closure is a HOLE, while the CME holiday halt (exactly 4.0 h) is not (R-60).<br>S6 narrows M01's flag. | F-06 defines HOLE as "not a scheduled break". Overlap arithmetic is exact and testable. | M01, M12; S6 (follow-up), S3 follow-up; MATH F-06 |
| R-26 | A bar that straddles a break start (CME 4h 14:00-18:00; RTH 1h 15:30 bar): ARCH's "starts at or after `time_close`" skips the break in progress | A break belongs to the plan iff **B_e ≥ `time_close`_t** and B_s < the horizon end.<br>If B_s < `time_close`_t (in progress at the close), then k = 0 and N = 1.<br>The NQ 5m 16:55 and NQ 1h 16:00 cases are unchanged (k = 0).<br>ref_s6 `ahead_rule` "end" governs.<br>The horizon end is the open of the time-exit bar in trading time, so k_b ≤ H − 1 (R-66). | The reopen gap acts on the frozen I and T at the entry open whether the break began before or after the close (F-58). This is the conservative reading. | M12, M22; S6 (follow-up), S13; §11.2; MATH F-24, F-58 |
| R-27 | k_b in calendar time (F-24 literal) or in trading time (its gloss "bars held") | **Trading time:** k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉), with D_b the summed length of the template's scheduled breaks inside [T_e, T_b). ref_s6 `k_rule` "trading" governs. | N(k) counts bars at risk. Calendar time counts the earlier breaks' closed hours as bars. | M12, M22; S6 (follow-up), S13; MATH F-24 |
| R-28 | `slotIdx` on a ≤ 1h chart with no session template (REG SES-01 says UTC; the S9 probe uses New York) | **`slotIdx` = na.**<br>• π = pctRaw = percentrank(A, 500);<br>• no TR or volume slot tables;<br>• RVOL and THIN are na (readouts hidden).<br>Crypto keeps its UTC template. | With no home zone, any clock deseasonalises with wrong slots. pctRaw is the tested above-1h form (E4 §6.1). | M09, M10, M12; S6 (follow-up), S9; §6.3; REG SES-01 |
| R-29 | R7 tuple form aborts PineTS 0.13.1 on bars without intrabars (ref_s6 §2.7 finding) | **Form:** never the tuple form.<br>• **Preferred:** one call in the object form, `request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low, time), ignore_invalid_timeframe = true)`, with `type R7Bar` holding h, l, t. The §16.1 budget is unchanged: 8 calls, 60 elements. The S6 writer uses this form.<br>• **Fallback:** three scalar calls (`high`, `low`, `time`), each with `ignore_invalid_timeframe = true`, only if the object form fails the S6 gate or the TradingView compile. It is then recorded in the STEP_LOG as a deviation (10 calls of 40), and L-REQ is raised to ≤ 10.<br>**`ltfTf`:** the §16.1 rule read strictly: the largest TF, in minutes, that divides every session boundary in use **and** the chart TF (grid 30 for :30 boundaries, 15 for OR15, else 60, reduced to its gcd with the chart TF), so that no intrabar straddles a chart-bar boundary. Where no session is read, or on a seconds chart, `ltfTf` = `timeframe.period`. This equals "30 / 15 / 60, or the chart TF when smaller" on every chart TF that is a multiple of the grid. S4 built only the "else 60" branch; S6 completes it. | The object form carries the same three values per intrabar in one call. The tuple form cannot be tested offline without patching a third-party runtime. The TradingView compile is user checkpoint 1. | M13; S4 follow-up, S6 (follow-up), S20; §16.1, §7.3 |
| R-30 | S6 DESIGN-SILENT items | **Sessions:**<br>• an instance with no value finalises nothing (the previous level stays);<br>• two instances finalising on one bar both finalise;<br>• exactness is per bar (F-23), not E8's grid test.<br>**Template map:**<br>• futures with a CME/CBOT/COMEX/NYMEX prefix → CME;<br>• other futures → none;<br>• forex → FX;<br>• crypto → CRYPTO;<br>• stock, fund, dr, index → EQUITY;<br>• any other type → none.<br>**Event parser:**<br>• trims lines and collapses inner spaces;<br>• tier is case-insensitive;<br>• **valid lines beyond 200 count as rejected** ("over the 200 cap").<br>**STALE:** iff every listed e < the bar's open time. | A dropped line must be visible to the user (E12 R10.4's reason for the parse count). The other items follow §11.3 and F-23-F-25. | M12, M14; S6 (follow-up); ref_s6 |
| R-31 | S9 milestone T5 on `vState`: the strict convergence clause fails by design (NQ 1h 840/696 bars, ES 5m 5,501/5,989, against 2·H = 120) | `vState` and `Vol percentile` are **declared history-dependent** (the warm-up latch, 20-session slot rings and Hys-B memory). They are gated on tail agreement only (≥ 98% over the last 1,000 bars), with `bars_to_converge` and episodes reported. The target plots stay strict: the 2·H rule binds their unattributed disagreements (as amended by R-67; "DOL Dist ATR [L2]" per R-68). | BUILD_PLAN: "declared history-dependent displays are reported, not gated". The probe reproduces the numbers exactly. | M09, M16; S9; VP §1.3 (DEV-47) |
| R-32 | M09 acceptance and design-silent details | **Acceptance:** "pct_ds matches E4's `tod_deseason_atr`" is replaced by parity with ref_s9_vol (1e-9·max(1, abs(x))). E4 agreement is reported where ARCH = E4 (1h).<br>**Slot tables:** written from the first engine bar (13).<br>**WARMUP:**<br>• every one of the last 500 engine bars read a slot with ≥ 5 sessions;<br>• latched;<br>• Hys-B is fed π masked to na until then;<br>• π is read only once its 500-bar window holds no na.<br>**Edge cases:**<br>• slotM ≤ 0 → ratio 1.0;<br>• the occurrence key is (home-zone date, slot);<br>• `gAge` counts bars since the tercile changed (0 on the change bar) and restarts at 0 after an na;<br>• `shockWin` is 0 before the first shock. | ARCH §6.3 wins over E4 (5m per-session means; table from bar 13). The latch avoids 455 WARMUP bars after one halt-slot print (ref_s9 D7). | M09, M16; S9; MATH B2/F-17 |
| R-33 | RVOL slot storage | Each session's slot stores that occurrence's **mean volume per bar**. RVOL_t = volume_t / median of the slot's last 20 stored means (≥ 10). | A per-slot sum makes RVOL ≈ 1/6 on 5m (ref_s9 D4). | M10; S9; MATH F-22; REG VLM-02, VLM-04 |
| R-34 | wV before its windows fill, and on an na volume bar (REG VLM-01 "bar 100", "volume na → wV 0") | wV = 0 (INSUFFICIENT, readouts hidden) until bar 99, when both the 50- and 100-bar windows are full. On a bar whose `volume` is na, wV_t = 0. The windows use nz(volume). | The conservative reading of VLM-01. Readouts never show on an unchecked feed. | M10; S9; MATH F-22; REG VLM-01 |
| R-35 | S11 acceptance "full-history NQ 1h coverage within 3 pp of 0.80" (reference 0.736 at H = 60) | The bullet becomes:<br>• Pine coverage = ref_s11_cone exactly;<br>• NQ 1h at **H = 20** (uncapped) within 3 pp of 0.80 (reference 0.780), reported with Wilson on n_eff;<br>• NQ 1h at H = 60 (0.736; a cell A-44 caps with no coverage claim) and NQL_1h at H = 60 (0.789) are reported, not gated. | NQ 1h H = 60 is capped PROVISIONAL with no coverage claim (A-44). A 3-pp gate there would contradict the cap. 0.736 lies inside its Wilson interval [0.616, 0.830]. | M20; S11; FORECAST §9.2 |
| R-36 | Plots 13-14 in U0: the pooled band (drawn) or the current tercile (FORECAST §8.3 literal) | **Pooled**, equal to the drawn U0 polygon. It is taken from the three k = H mirrors by a merge on U0 bars only. NORMAL/PROVISIONAL use Q_{H,g_t}; NONE gives na. | A data-window value must equal the drawn band. Showing the tercile band would print an unshown, less-supported number (n_eff < 10). | M20; S11, S17; FORECAST §3.4, §8.3; §16.4 |
| R-37 | The fallback constant 0.4216 (ARCH prose) or 0.42156 (MATH F-41, FORECAST §3.7) | **0.42156** = Φ⁻¹(0.75)·0.625, everywhere: the EM_H fallback, p₀'s 0.5 crossing (d½) and the S10/S11 asserts. | 0.4216 is a rounded print; the difference is 4e-5·√H ATR, above the 1e-9 parity gate. | M17, M20; S10, S11; §9.3; DOL §8.5, §15 |
| R-38 | S11 DESIGN-SILENT items | **Adopted:**<br>• `hole_rule` "template" (R-25);<br>• `cov_status` "band" (FI-13);<br>• when both caps apply, the 15m cap text wins;<br>• `noneWait` is clipped at 0;<br>• the status is NONE and EM_H uses the fallback while g is na;<br>• Q_data's denominator is H from the start of the data;<br>• with no scored origin, ĉ_s = 0.80 (its shrinkage formula);<br>• non-engine bars hold the last engine outputs. | Each follows the nearest ARCH/FORECAST text (ref_s11 §5). | M20; S11 |
| R-39 | S12 T5: is `k4On` identical once both runs hold ≥ W_cal + H + 513 bars? | **`pDisp`:** yes (plus ≤ one block of alignment; NQL_1h H = 20: from bar 10,565).<br>**`k4On`:** **no**. S, V and the logit bins sum the `pDisp` frozen at issue, so they converge about W_cal bars later. `k4On`, S, V and the bins are declared history-dependent:<br>• reported;<br>• identity required only where both runs hold ≥ 2·W_cal + H + 513 bars before the compared window (which pairs bind, and what NOT RUN does to a verdict: R-95). | Measured on the reference (276 differing bars, last at 15,728 of 16,488). VP line 50 already lists "K4 gate" as history-dependent. | M21; S12; VP P6-S1 (DEV-48, DEV-54) |
| R-40 | Block-ring constants and the S12 DESIGN-SILENT items | **Block ring:** B_max = ⌈W_cal/W_blk⌉ + **3**, with W_blk ≥ ⌈W_cal/250⌉ (MATH F-48 formula fixed; `apex_math_reference` follow-up).<br>**OFF slope bound:** the literal 1.33.<br>**ref_s12 D1-D13** are adopted as written:<br>• block creation and closure;<br>• window exit;<br>• ē and V;<br>• update on bars with ≥ 1 record;<br>• slope refresh on τ mod 50;<br>• span;<br>• late before HOLE;<br>• the bin formulas;<br>• the (e)/(e′)/(f) edge cases;<br>• raw comparisons (superseded by R-72: operators compare nine-digit rounded operands);<br>• ρ_tpl = 1.0 with no template;<br>• B_d rounding.<br>Ring saturation (NQL H = 20: 128/128) and `k4On` flicker are reported. | ARCH §10.4 (RT_pine P-1) already states +3 and the floor. The D-items fill silences without changing a number ARCH states. | M21; S12; §10.4; MATH F-48 |
| R-41 | R display grammar: §7.3's `f_fmtProb` prints R as "x% ±y", §7.1 as "51% [40-62] · n 80" | **§7.1 governs.**<br>• `f_fmtProb(p, k, hw)` formats **K4 only** ("64% ±6").<br>• R uses `f_fmtR(p, lo, hi, n)` → "51% [40–62] · n 80".<br>• L-PCT whitelists both. | An R value always shows n and an interval (§7.1). "±" is reserved for K4. | M23, M25; S15, S17; S3 follow-up; §7.3 |
| R-42 | Risk with no session template (ref_s13 D5: crrP = crr, gapR na, "ARCH's ladder has no rung for gap risk INCOMPLETE") | **CRR′, CRR′_fix and gap_R are na; tradeState is INCOMPLETE** with the text "gap risk unknown: no session template" (reason N2, second text variant). A new §11.3 rung sits directly after "costs unknown". CRR stays a readout. With no template, every > 4 h gap is a HOLE (R-25), and N3 applies as before. | E12 C4.7 makes gap risk INCOMPLETE without a template. Using CRR as CRR′ would silently assume no breaks, which is the unsafe reading. | M22, M23; S13, S14; §11.3; ref_s13 |
| R-43 | S13 open parameters (ref_s13 D1-D4, D6-D8) | **Presets:** D1 components (MATH F-56's s_RT, ε, F/TV per root); the EX-08 table is their 2-dp rounding.<br>**Manual costs:**<br>• D2: used as entered; the scenario input is inactive in Manual;<br>• D6: the Manual percent fee is **per side**, in bp (c adds 2·bp/10⁴·C; corrected by R-75).<br>**Ratios:**<br>• D3: BALANCED k = max(0, k_FAST − 1);<br>• D4: no target → INCOMPLETE (N9);<br>• D7: the survival term is computed on every engine bar where its inputs exist (the "only when every earlier check passed" cost note is withdrawn);<br>• D8: RR_g and gap_R are computed with cost INCOMPLETE.<br>**No template (D5):** R-42.<br>**Report only:** CME 1h gap_R > 0.05 on ≈ 20% of bars (A-3 stands). | A per-side fee is the conservative reading of the per-side fee input. Plot 12 needs CRR′ every bar. | M22; S13; §11.2, §11.3; MATH F-56, F-58 |
| R-44 | O7 conventions and the scenario display (§12.8 "already beyond"; ref_s15 D1-D3, D5-D7; AI-S7, AI-S8, AI-S10) | **Fills and exits:**<br>• invalid fill = an entry open **at** or beyond I or T (E17 code);<br>• gap exits are tested only on bars after the entry bar, while touch exits count from the entry bar;<br>• target gap = an open at or beyond T;<br>• time exit at the close of the emission bar + H.<br>**Data:** no cut at holes; a trade open at data end is PENDING.<br>**Placebo:** levels are not tick-rounded; an even median is the mean of the two middle values.<br>**Mirror** per MATH F-64 (side −s, target = I, stop = T, R unit abs(C − T)).<br>**Records:** each record reads its bars from history, so a record whose bars include non-engine bars resolves at the next engine bar with the same result. Open records are never dropped; more than 64 open records are counted.<br>**Scenario display** (§9.5) resolves separately from the ledger:<br>• stop touch, where a gap counts;<br>• one-tick target trade-through;<br>• stop first when both trade on one bar;<br>• EXPIRED at emission + H;<br>• REPLACED when the opposite side emits.<br>An invalid ledger fill does not end the scenario. | "E17 T6's exactly" means E17's code. The live record stays comparable with the quoted record. | M23; S15; §12.8 |
| R-45 | The verdict statistic, the n_eff guard, and S15's "max difference 0" | **Verdict:** gross R (RT_math M-25); BUILD_PLAN S15's "net R" is fixed.<br>**Word gate:** n_eff,M ≥ 30 − 1e-9.<br>**S15 parity:**<br>• statuses, bars, counts and fills exact;<br>• net R and exit prices 1e-9·max(1, abs(x));<br>• per-bar Δ̂, h and n_eff,M 1e-7. | Singleton blocks give n_eff = n − 1 exactly in floats (29.999999999999996). PineTS stores 10 decimals (ref_s15 B1, D18). | M23; S15; §12.8; MATH F-67 |
| R-46 | §12.7's mock-up prints "(53% NQ 5m, 20% BTC 1h)", a "%" that is neither K4 nor R (L-PCT) | Replaced by "mostly NQ 5m and BTC 1h". | §7.1 grammar. | M23; S15; §12.7 |
| R-47 | Signal checks and persistence (AI-S1…S6, S22-S24, AI-R4) | **SUT-R's readings are adopted:**<br>• QP transition: FAST emits on each bar QP holds, and the marked set keeps it to one; BALANCED arms only on a QP rise.<br>• BALANCED confirmation at t + 1: close beyond C_t; BUY high < T and low > I (mirrored); Q-Data and V re-checked; tier A from the entry interval of t + 2; A_c ≠ −1; t + 1 must be an engine bar.<br>• A_c is the raw consensus; na never abstains.<br>• Cooldown: `bar_index` t − last emission ≥ 6 at the qualifying bar.<br>• N0 covers warm and Hys-B WARMUP. M01Out exports `stdChart`. M14 exports POOR vs MARGINAL per §11.3.<br>• U0 fails N7 in both "Range needed" settings.<br>• `sm` is PENDING > LIVE > NEUTRAL.<br>• `checkBits` are evaluated completely.<br>• Arming and confirmation may share a bar.<br>**Plot 17:** na on emission bars, N18 while pending, N19 while live. | Each reading follows §12.2-§12.4 where they are explicit. U0 is not regime-adjusted, so it is not "provisional". | M14, M23; S14 |
| R-48 | The placebo permission needs CRR′ for its own side and stop (AI-S9) | **Read API:** M22 exposes `f_crrP(side, S, D)` (D added by R-88): CRR′ (CRR′_fix under fixed contracts) of this bar's cost and breaks for stop distance S and target distance D. M23 reads it at E14 (same bar, later step).<br>**Placebo slots:** warm engine bars with τ mod H = 0.<br>**Q-Data** = warm, standard chart, no GAP/HOLE in the horizon, cost model known, and Hys-B not WARMUP.<br>**Permissions:**<br>• V;<br>• C horizon;<br>• no tier-A/B window on the decision or entry bar;<br>• no tier-A remainder;<br>• no registered event in the horizon;<br>• CRR′ < 0.05 from `f_crrP`.<br>A failed slot is skipped and counted (SUT-R AI-S9). | §12.8 requires the placebo's own permission. No other module can compute it. | M22, M23; S13, S15; §3.3 |
| R-49 | Data-window plots 11-12, 16, 18 (AI-R1, AI-S11, AI-R7, AI-R8) | **Plots 11-12:**<br>• while a scenario is LIVE: its frozen I and its decision-bar CRR′;<br>• else: the leading side's current plan stop and CRR′;<br>• else: na.<br>**Plot 16:** the engine value (held on the unconfirmed bar).<br>**Plot 18:** the gate of O1 at the selected H (the outcome behind Reach). | One value per plot, chosen by what the chart shows (§4.3 V5). | M23, M25; S14, S17; §13.6 |
| R-50 | Numeric codes and the `key0` hash (AI-R2) | **The built S3 constants govern:**<br>• KD: BSL 0, SSL 1, FVG_UP 2, FVG_DN 3, OB_UP 4, OB_DN 5, (6-7 reserved), RNG_H 8, RNG_L 9, GAP 10;<br>• SRC: SWING 0, STF 1, HTF 2, ASIA 3, LDN 4, NYAM 5, PD 6, PW 7, PM 8, NYPM 9, CUSTOM 10, OR 11, RANGE 12, IMB 13, SWING_INT 14;<br>• ST 1-14 (7a is never stored);<br>• N0-N19;<br>• alert classes 1-15.<br>SUT-R renumbers to them.<br>**`key0`:** the creation key triple, exported as three probe plots (keyTk, kind, formT). There is **no hash**. | Built, reviewed and keeps v2's stored codes. A hash could collide; the triple is exact. | all; §6.1; VP §1.3 (DEV-46) |
| R-51 | Alerts (AI-R5, AI-R6, AI-S12…S19) | **Priority:** class 9 comes directly after class 8 in the bundled order.<br>**Message and snapshot:** the decision bar's frozen values.<br>**Formatting:**<br>• `format.mintick` with **no thousands separator** (the mock-ups' commas are illustrative);<br>• U+2212 minus;<br>• ATR to 1 decimal;<br>• R, CRR′, R:R and break-even to 2 decimals;<br>• New York clock.<br>**Honesty text:**<br>• every alert that names a side or a level (classes 1-12) carries "(not an edge)" (§12.5 governs over the §14 templates);<br>• every message carries its type tag (§7.2; VP-H5);<br>• the E2 sentence keeps "[provisional]" while [P-E2] is pending (§12.7);<br>• under fixed sizing the label reads "CRR′fix".<br>**Mechanics:**<br>• dedupe keys and class triggers per SUT-R (class 10 needs a rank at t−1);<br>• the toggles gate only the bundled `alert()`;<br>• the provisional sweep needs its input and toggle 16.<br>**Titles** are provisional until S16/S20. | The phone-safe honesty rule (§12.5) and the tag rule (§7.2) are explicit. The templates predate them. | M24; S16, S17; §12.5, §14 |
| R-52 | L-WORDS: blocking from S15 (S15 card) or from S17 (S0 card)? | **S15** for "edge", "win rate" and "accuracy" outside the verdict builder; the rest at S17. L-TAG at S17. `lint_apex.sh` already does this. | The stricter, earlier date is the specific card's. | S0 follow-up, S15 |
| R-53 | `atrE` before ATR200 exists (bar < 199): v2's fallback max(nz(A), nz(ATR200, nz(A))) or a strict max (na) | **The fallback:** atrE = max(A, ATR200), or A while ATR200 is na (built S3).<br>**Start-point effect:** a later run can eject at 15·A a zone that the full run keeps. That effect is admitted only as R-67's recorded unit straddle (U), and it is disclosed (R-69). | A strict na disables ejection and re-entry until bar 199, and na comparisons silently fail. The fallback is v2's kept behaviour (L926-930). | M02, M04; S3 (no change); MATH B1; SUT-R and ref_s3 follow-ups |
| R-54 | Other S2-S5 residuals | **Confirmed:**<br>• S2 D3: ejection and re-entry pulled forward to S2.<br>• S2 `inLockout` live-bar display: S17 reads the last confirmed engine state (§4.3 V5).<br>• S4 D5: §16.1 R3 governs; an EXE row ≤ chart TF is discarded (N/A), equality included.<br>• S4 D6: v2 `aPDH`/`aPDL`/`aPWH`/`aPWL` are replaced by R4/R5's `pdH`… (S18 reads those).<br>• S4 `HTF_AGE` = 2.0 (the age is trading time: R-82).<br>• S5: ρ priors keyed by **rung** (the TF row), not by style (an erratum to §17.2 under auto-fit); `EQ_ATR` = 0.10 constant (the `eqTol` input retires at S7; 0.10·A is universal, §17.4); `UNSW_CAP` = 1,000; pivot visibility "prev"; earliest R^H; W_H; MSS raid pools against registered swings.<br>• KB04's acceptance precedence is not adopted. | Each was recorded and accepted by its reviewer, and none contradicts ARCH's numbers. Rung keying matches what E11 §5.4 measured. | S2-S5 follow-ups; S7, S17, S18; §17.2 |
| R-55 | H-S4-2: the harness gives a CME holiday session its own D bar, while the exchange trade date folds it into the next business day | APEX follows the exchange's D bar (R4). Offline PDH parity on the trade date after a holiday is **NOT RUN** (a harness limit). VP test 11 states this limit. | The harness cannot reproduce the exchange's trade-date fold. A false PASS would be worse than a stated gap. | M13; VP test 11 (DEV-45) |
| R-56 | A point level in state 3 traded through at E3 (§6.2 listed only 4/5/6 → 7b/8; DOL L6/L7 list 3/4/5/6); which kinds are zones; the price inputs of E3 after skipped bars | **DOL L6/L7 govern:** 3/4/5/6 → 8 or 7b, with the dead key, as for any first trade-through. A level inserted at E6 of bar t−1 is still in state 3 at E3 of bar t (R-1).<br>**Kinds:** lifecycle zones (Z1-Z6, origin lockout) are KD 2-5 (FVG, OB). Range edges (KD 8, 9) and `KD_GAP` (10) follow the point rules. The merge class "zone" is KD 2-5 and 10 (R-6). The built S2 `isArray()` (kind ≥ 2) must not be reused as the zone test once KD 8-10 exist.<br>**After skipped bars** (R-7): the max high and min low since the last engine bar replace high_t and low_t in every E3 price test (L4, L6-L7, Z2-Z4); open and close are the engine bar's own. An arrival on the first engine bar after skipped bars uses its own high and low (R-79). | DOL L6-L7 and MATH F-15 already apply to any live point. Without this row a level traded through in state 3 would be promoted at E6, against invariant 6. The kind sets follow R-6 and R-50. | M04, M06; S7, S8; §6.2 |
| R-57 | R-13's families: an HTF FVG carries `RC_SRC_HTF` and is a zone, so a lone HTF FVG would count two families and set `RC_CONFLUENCE` from one object | **Families are counted per member.** A zone member (KD 2-5, 10) counts in the imbalance family only; its `RC_SRC_*` bits are not read for the family count. A point member counts the families of its `RC_SRC_*` bits (a merged point pool can span families). `RC_CONFLUENCE` at ≥ 2 families, as R-13. | A count of source families must not count one object twice. Display only, weight 0. | M05; S7; DOL §4.3 |
| R-58 | S5 residual: the MSS raid-pool scan (M03) runs every engine bar and has no §16.4 row | **Row added to §16.4:** ≤ 2 × `UNSW_CAP` = 2,000 visits; the full scan is kept because it stays exact after skipped bars. An early exit is an S20 / P6-R1 option only if the Profiler limit binds, and only with a parity check against the full scan. | §16.4 must list every per-bar loop. | M03; S5 follow-up, S20 |
| R-59 | `ref_s15_o7` §5 D4, D8, D9, D11-D15, which R-44 and R-45 do not name | **Adopted as written** in `ref_s15_o7.md` §5 (D4 the record's cost c from M22 at the decision bar; D8 placebo slots from bar 513; D9 rings of 300 closed valid records per role, closed in (exit bar, open order); D11 W_blk as S12; D12 n_eff,M; D13 number gates; D14 "collecting" below 20; D15 tick = `syminfo.mintick`). D16 concerns the reference's surrogate only. | Each follows §12.7-§12.8, VP P6-M1 or EX-28. D9's closing order is the one tie rule ARCH leaves open, and S15's exact ring parity needs one. | M23; S15 |
| R-60 | R-25 says early closes are HOLEs, but its own test is "> 4 h". The CME holiday halt (trading stops at 12:00 CT and resumes at the usual 17:00 CT reopen) leaves exactly 4.0 h of unscheduled gap, so it is not flagged: 7 reopens on NQ 1h and ES 1h (2025-05 to 2026-02), 1 each on NQ 5m, ES 5m, YM 1h and RTY 1h (ref_s6 §2.3b) | **The strict "> 4 h" test stays; the text changes.** HOLE measures the unscheduled part of a gap; it is not a holiday rule.<br>• A full-day closure is a HOLE, because its unscheduled part exceeds 4 h.<br>• A gap whose unscheduled part is 4 h or less is not a HOLE. Examples: the CME holiday halt (exactly 4.0 h) and a 13:00 ET early close on the equity template (3.0 h).<br>• Holidays and early closes stay unpredicted: they get no break-plan entry (DATA_LIMITATIONS N22).<br>MATH F-06, REG DQ-02 and R-25 now say this. | No prints are hidden: the market is halted, and the reopen is the template's own reopen, which the break plan already counts (F-24, F-58). The research segment rule cut CME only above 80 h (REG DQ-02). "≥" would not make the old sentence true (the equity early close nets 3 h), would change the built S3 and S6 code (ref_s6 §2.3b pins "> 4 h"), and would add N3 for H bars after every halt (about 420 of 6,271 NQ 1h bars at H = 60). Built S3/S6, ref_s3, ref_s6, ref_s11 and SUT-R all test "> 4 h", so no code changes. | M01, M12; S3, S6 (FOLLOW-UP); MATH F-06; REG DQ-02; R-25 |
| R-61 | R-24's T5 bound for RESEARCH charts depends on the stream. On the ref_s10 surrogate, "from bar 1,349" fails BALANCED at skip 250 (last DS difference at bar 1,446), and "skip ≥ 1,000" fails FAST (differences at bars 1,021 and 1,044). Only the two together hold on all three streams (ref_s10 D9) | **RESEARCH charts:** the ES 5m milestone run uses skip ≥ 1,000 **and** compares DS from bar 1,349 of the later run, in every mode. Both conditions are required.<br>• The bound is empirical (three surrogate streams), not a proof.<br>• A DS difference before bar 1,349 is reported, not gated. A difference at or after bar 1,349 fails T5 unless R-94's ring class attributes it (see R-94).<br>• Any other RESEARCH chart (EQIDX or ENERGY at ≤ 15m) needs a ref_s10 run on that file to state its own bound before its DS identity is gated.<br>**NONE charts:** unchanged (DS identical after 513 + 500 bars; 0 differences in every mode on NQ 1h).<br>**VP W9:** unchanged here (see R-94, DEV-53). | With the challenger, T itself depends on the start, so the ATR100 residue (0.99ⁿ) can move DS later than on the memoryless stream that R-24 measured. The conjunction is the only setting the evidence supports on every stream. | M17; S10, S14, S20; R-24; DOL §15 item 6 |
| R-62 | R-16 calls leaving the retained set a "band" death (`tgtChgWhy` 5), while R-21 codes lifecycle 2, ejected 3 and trimmed 4 (ref_s10 D11) | **The code names the transition that took the incumbent out of the retained set.**<br>• A state exit is 2 (lifecycle: 7b, 8, 12, or 13 by segment break), 3 (13 by ejection) or 4 (14, trim).<br>• 5 (band) applies only when `st` is still in {4, 5, 6, 11} and d is outside [0, 6.6] or na.<br>• When a state exit and a d exit fall on the same bar, the state exit's code is used.<br>• When the incumbent is removed and replaced on the same bar, the removal's code is used.<br>R-16's "band death" means the d clause only. | Every exit from {4, 5, 6, 11} is an R-21 event (§6.2), and the code should say which one. This is ref_s10 D11's reading and SUT-R's `_death_cause`, so neither changes. | M17; S10, S19; R-16, R-21; §8.3; DOL §8.3 |
| R-63 | AI-K13: how a censored ETA50 "> 120" is coded. F-35 gives a grid value or "> 120 bars"; ref_s10 packs it as 999, and SUT-R uses `ETA50_GT120 = 999` | **Coding:** an int in the grid {5, 10, 20, 40, 60, 80, 100, 120}; **999** = "> 120 bars" (right-censored); na = no target.<br>• 999 is a label, not a bar count. It is never averaged or plotted as bars, and it is displayed as "> 120 bars".<br>• `RC_ROUTE_BREAK` (DOL §7.3) may compare 999 as a number. Every listed break has k ≤ H − 1 ≤ 119 (H ≤ 120; R-66), so the result equals the censored reading.<br>• Parity compares the code exactly. Summaries count 999 as its own category.<br>• R-15's d̃ does not change the code: d and d̃ both give 5 below 0.25 and 999 above 6. | One integer series that parity can compare exactly and Pine can plot, while the label keeps the censoring visible. | M17; S10, S18; §8.5; MATH F-35; REG DOL-09; DOL §10.6 |
| R-64 | §10.2 says there is no role-1 probe "during a challenger period unless T_σ is the bucket's probe", while R-20, MATH F-45 and DOL §10.3 make the role-1 probe T_σ itself | **The clause is deleted.**<br>• The role-1 probe is T_σ in its own bucket whenever T_σ is eligible (`st` ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6). This includes challenger periods, and holds even when a nearer candidate is in that bucket: that bucket's probe is then T_σ, not the nearest.<br>• There is no role-1 probe while T_σ is none or its d is outside [0.25, 6]. | O1 and K4 clause (f) grade the displayed target. Dropping role 1 during challenger periods would leave the target ungraded exactly when it is contested, and would bias O1 toward settled targets. | M21; S12; §10.2; R-20; MATH F-45; DOL §10.3 |
| R-65 | VALIDATION_PLAN P6-S1 (DEV-3) requires every state, marker, target, stop and CRR′ disagreement to vanish within 2·H bars of the later start. But VP §1.3 and DEV-47 declare markers history-dependent (cone status, the EXPANDED/WARMUP block and the volatility state; ref_s9's `vState` converged only after 696-5,989 bars) | **VALIDATION_PLAN DEV-49** sets the rule.<br>• **Tail gate:** ≥ 98% agreement over the last 1,000 bars stays gated for all five outputs.<br>• **Targets:** unchanged by this row; R-67 (DEV-50) later sets their rule (the 2·H rule on unattributed disagreements).<br>• **Marker event, state, stop and CRR′:** the strict rule (`bars_to_converge` ≤ 2·H) applies to unattributed disagreements only.<br>**Which disagreements are attributed:**<br>• A marker disagreement at emission bar e (qualifying bar q = e in FAST, e − 1 in BALANCED) is attributed when, on q or e, the run without that marker shows plot 17 = N0, N5, N7, N8, N15, N16 or N19. It is also attributed when the two runs differ on the V check's history-dependent parts, read from the probe: Hys-B outside {EXPANDED, WARMUP}, and the cone status that "Range needed" allows.<br>• A state disagreement on t is attributed when a marker disagreement lies in [t − H − 1, t].<br>• A stop or CRR′ disagreement on t is attributed when either run is LIVE on t and a marker disagreement lies in [t − H − 1, t].<br>• For these windows, bars before the later run's first bar count as marker disagreements.<br>• N18 never attributes.<br>**Reporting and scope:** attributed disagreements are reported (count, their `bars_to_converge`, episodes). The same rule binds SUT-R, VP-R3, AC-5 and the milestone gate after S9, S14 and S20. §19.2 P6-S1 cites DEV-48 and DEV-49. | Each listed code reads a ring, a latch, a FIFO or a previous emission (§12.3), so a later start can change it for more than 2·H bars by design. The later run's own 513-bar warm-up (N0) already exceeds 2·H = 120. A plain tail gate for these outputs would hide defects, so every disagreement not traced to a history-dependent check keeps the strict rule. N18 is excluded because it can mask a cost or target difference on the qualifying bar. | M14, M23; S14, S20; §12.3, §19.2; VP §1.3, P6-S1 (DEV-3, DEV-47, DEV-48, DEV-49) |
| R-66 | BUILD_PLAN S6 still says a break belongs when it "starts at or after" `time_close` (the pre-R-26 wording), and R-26 leaves "the horizon end" open for a break that starts inside a bar (S6 review residual [S13]) | **S6 card:** not edited, because S6 is built. R-26 and R-27 govern it through a STEP_LOG FOLLOW-UP for the S6 reviewer and S20. The S13 card states R-26, R-27 and this row.<br>**Horizon end:** a break belongs only if its reopen bar is a held bar.<br>• That means k_b ≤ H − 1, with k_b counted from the entry bar in trading time (R-27).<br>• Equivalently, B_s is at or before the open of the time-exit bar (the emission bar + H) in trading time.<br>• A break that starts inside the time-exit bar, or at its close, is not listed. | The position is closed at the close of the emission bar + H (R-44), so it never holds through that break's reopen and the break adds no gap risk to the plan. This is what the built S6 and ref_s6 compute (k ≤ `hPlan` − 1). | M12, M22; S6 (FOLLOW-UP), S13, S20; §11.2; R-26, R-27; MATH F-24, F-58; REG SES-04 |
| R-67 | BUILD_PLAN's milestone gate, R-31 and R-65 keep the target plots strict (`bars_to_converge` ≤ 2·H = 120). S9's milestone fails that rule on ES 5m: "DOL Price" 188 at skip 250 and 2,289 at skip 1,000, "Swept DOL Price" 2,290, with 100% tail agreement. NQ 1h passes, and S8 already failed the same way. DOL §3.4 (no age cap) and §5.1 (no expiry) keep an untraded level formed before the later start for thousands of bars. R-53's fallback makes the later run eject zones that the full run keeps. Which target disagreements may be attributed, and what stops the rule from hiding a defect? (Analyst A's T-ATTR and analyst B's TPA, `apex/APEX_TESTS/phase5/t5_analysis/`.) | **Typed provenance attribution.** VALIDATION_PLAN DEV-50 sets it for P6-S1, VP-R3, AC-5 and the milestone gate.<br>• **Tail gate:** ≥ 98% agreement over the last 1,000 bars, on all disagreements, unchanged.<br>• **2·H rule:** applies to the **unattributed** disagreements of "DOL Price" and "Swept DOL Price".<br>**Terms:**<br>• T0 is the later run's first bar, and j is a later-run bar index.<br>• The **selection inputs** of a run on a bar are its displayed target, its nearest in-band live candidate and its 2-bar challenger (each defined in §20.2 R-93).<br>• An object's **window start** wS is the open time of the first chart bar its detection reads: formT − SW_P bars for a chart swing; formT − 1 bar for a chart FVG; `wT0` for NR7 range edges and for registry, session, prior-period, STF and HTF levels (`wT0` per kind: §20.2 R-93).<br>**A disagreement on bar j is attributed only by one of these causes:**<br>• **W:** j < 13 (the later run's ATR14 is na).<br>• **P (pre-start provenance):** a selection input of either run, on j or j − 1, with wS < T0 that meets both conditions:<br>&nbsp;&nbsp;(i) it differs between the runs: it is absent from the other run's near-set export, or present there in another state or at another price. Presence is matched on (src, kind, price), never on the key: the same registry level can carry another formT in each run (NQ 1h skip 1,000: a prior-week high, formT 2 h apart), and key matching let a defect that drops pre-start levels from the later run's selection pass as P. A chart-sourced object with wS < T0 can exist only in the full run; in the later run it is a defect, never P;<br>&nbsp;&nbsp;(ii) it is live by the holding run's own bars: no trade-through of a point level and no delivery at CE of a zone between its arrival (or that run's first bar, if later) and j.<br>• **U (unit straddle):** a recorded threshold decision on one object at one bar. Both runs evaluated it on the same raw quantity, and the outcomes differ only because the seeded units differ.<br>&nbsp;&nbsp;– Admitted: R-53 ejection (abs(P − C) > 15·atrE) and re-entry (≤ 10·atrE, on a bar where both runs ran re-entry).<br>&nbsp;&nbsp;– Admitted only once recorded the same way: other decisions (the chart FVG size and quality gates; the band edges 0.25, 6 and RETAIN_HI).<br>&nbsp;&nbsp;– Unit check: the evaluator recomputes each run's ATR14, ATR200 and atrE from OHLC, starting at that run's first bar. The engine's exported unit must equal the recomputed one (1e-9 relative).<br>&nbsp;&nbsp;– The object then counts as a cause on every later bar where it is a selection input of either run, for as long as the run that kept it still holds it.<br>• **S (selection release):** a disagreement ≤ 2 bars after a bar of the same episode attributed by W, P or U (the 2-bar challenger). S does not chain from an S bar: a chain would be the episode reading.<br>• "Swept DOL Price" on j is attributed if and only if "DOL Price" on j − 1 is.<br>**Not causes:** a blanket window after T0, a tenure clause, eviction, trim or merge chains, the episode reading, an age cap. Disagreements from these stay unattributed until a later ruling admits them with recorded evidence.<br>**Safeguards:**<br>• **Fail-closed:** an unrecorded decision or a near-set overflow leaves the disagreement unattributed.<br>• **Cap:** attributed disagreements other than W are ≤ 2% of the compared bars (j ≥ 13), per plot and run pair, on the full milestone files. The tail and the cap are read only there (in Phase 6, on R-95's binding pairs); on any other pair they are NOT APPLICABLE, which never passes (see R-103).<br>• **Skips:** 250, 1,000 and the prime 1,009, plus lint L-BIX (blocking): §13 has no `bar_index` modulus and no absolute `bar_index` test, apart from the listed exceptions.<br>• **Planted controls:** PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 (BUILD_PLAN S9) must each FAIL, and the unmodified copy must PASS, on the same files, before S9, S14 or S20 is read. A control FAILS when its verdict fails, or when it leaves an unattributed disagreement (j ≥ 13) on a bar where the unmodified copy has none at the same skip; the 2·H allowance never passes a control. A control that never reaches a selection input is made live (PC-HD7 runs on NQ 1h with the pool cap lowered in the control and its twin alike: at 40 the pool first fills at bar 3,893, and no selection input changes), or it blocks as NOT EXERCISED. If a control passes, stop and return to the architect; the rule is not widened.<br>**Markers (from S14):** a marker-event disagreement is also attributed when, on its qualifying bar q or on its emission bar e, the target of its side disagrees and that disagreement is attributed by P, U or S. DEV-49's other clauses are unchanged.<br>**Probe:** appended at test time (VP §1.3) and never shipped. Until S20's milestone the engine may hold transient record hooks for it (arrays, no plots), and they must not change any output. It exports (membership, caps K and M, fields and ran flags: §20.2 R-93; the S20 probe's titles: R-96):<br>• the selection inputs (key, wS, kind, state, price);<br>• a near-set export per side (src, kind, state and price of each member);<br>• the decision records (object key, rule, raw quantity, the engine's unit, ran flags);<br>• ATR14, ATR200 and atrE.<br>**Reporting:** attributed bars by cause, their episodes and `bars_to_converge`, and the cap share.<br>**SUT-R** applies the same rule (W = 13 and the same causes, cap and tail; offsets 0, 5,000 and 20,000 plus the prime 5,003; which of them bind on which dataset: R-95). It exports the same fields natively. | **Option (ii), "park instead of eject during the R-53 fallback", is rejected by arithmetic.** Before later bar 199, the later run's atrE is A, while the full run's is max(A, ATR200) ≥ A. Any irreversible decision taken before the later run has ATR200 therefore depends on the start. Parking only reverses the direction (the later run would keep zones that the full run ejected). It also adds PARK_CAP effects, and it is a design change chosen after a result was seen. Only reversible ejection everywhere removes the dependence (§22.2).<br>**Option (i) is adopted:** M2 is admitted only as a recorded, recomputed straddle, and the user is told (R-69).<br>**Evidence** (scratch runs on the first 3,400 bars of ES 5m, skips 250, 1,000 and 1,009):<br>• A's W = 199 window excuses any object formed in the first 199 later bars, at any j, so only its 2% post-W cap remains. It PASSES PC-3 (at 250 and 1,000), PC-5 (at 1,009) and PC-1 (at 1,000), and catches PC-HD8 only through its cap, at 1,000.<br>• This rule FAILS PC-1 (all three skips), PC-3 (250), PC-5 (1,009), PC-HD5 (250, 1,000) and PC-HD8 (250, 1,000). The unmodified copy passes at all three skips.<br>• Erratum (S9 T5 ruling check): the lead's evaluator had no U, so PC-3's run also kept the unmodified copy's straddle (185-187) unattributed. With U, PC-3's own disagreements (skip 250, later bars 36-37) stay unattributed but end before 2·H, so PC-3 fails only by the control criterion above. The check's corrections (S, P's presence match, the numerator identity, the control criterion) are recorded in VALIDATION_PLAN DEV-52.<br>• On A's eight full-length runs (ES 5m, NQ 1h, GC 5m and BTC 1h; skips 250 and 1,000), every disagreement after j = 13 is P or S, except ES skip 250 bars 185-187. That episode is B's M2 straddle (later bar 151; ratios 15.391 and 5.802).<br>• Tenure and eviction chains were never needed, so they are left out. Attributed bars are ≤ 0.5% of compared bars in those runs.<br>**Adopted from B:**<br>• unknown = FAIL;<br>• two-way membership;<br>• the OHLC liveness check;<br>• controls before the re-read;<br>• the prime skip and L-BIX;<br>• no episode reading and no age cap;<br>• pool parity as a diagnostic only;<br>• the D2 seed law (R-68).<br>**Adopted from A:** the selection-input key with lag 1, the "Swept" lag, the 2% cap, and N_A as the D2 ceiling.<br>**Rejected:**<br>• from A: the W = 199 window, the tenure clause, and the shipped "PARITY S9 selFormT [L1]" plot (the probe belongs to the test);<br>• from B: the separate straddle and eviction types (the first is folded into wS; the second is not needed) and the "targets N/A" fallback (this rule can be built now). | M04, M06, M17 (probe only); S9, S10, S14, S20; §10.4, §19.2 P6-S1, §22.2, residual concern 3; R-31, R-53, R-65; VP P6-S1, VP-R3, AC-5 (DEV-50); SUT-R start-point check |
| R-68 | The S9 writer classed "DOL Dist ATR [L2]" (abs(P − C)/ATR14) as "reported". ATR14's RMA seed residue keeps it apart after "DOL Price" agrees: NQ 1h 282 and 273 bars; ES 5m 287, and 2,289 where "DOL Price" differs. Which class and tolerance hold for it and for other ATR-normalised float plots? | **Seed-law class (gated).** "Reported" is rejected.<br>Let X = N/U, where N is a price distance and U is an RMA-seeded unit (ATR14, ATR200 or atrE). A disagreement of X on later bar j is attributed if and only if all four hold:<br>• **The target agrees on j.** Otherwise X takes the target's verdict: it is attributed exactly when "DOL Price" on j is (R-67).<br>• **Numerator identity:** X_F·U_F = X_L·U_L, checked on each run as X = abs(P − C)/U within the harness tolerance 1e-9·max(1, abs(X)), with P the agreed target and C the close. Plot exports carry 10 decimals, so a product test at 1e-9 relative fails on small N (ES 5m skip 1,009, later bar 26: N = 0.25, 1.3e-9). U is recomputed from OHLC for each run and must equal the exported unit (1e-9).<br>• **Seed law:** Δ_j = U_L,j − U_F,j follows its RMA recursion, Δ_j = α·Δ_{j−1}, within 1e-9·U_F,j. α = 13/14 for ATR14 from later bar 14, and 0.995 for ATR200 from bar 200; atrE follows its active branch (R-53).<br>• **j < n\***, where n\* is the first later bar with abs(Δ_j) ≤ 1e-9·U_F,j. From n\* on, X is strict.<br>**Ceiling on n\*:** 13 + ⌈ln(10/10⁻⁹)/ln(14/13)⌉ = 324 for ATR14 (A's N_A), and 199 + ⌈ln(10/10⁻⁹)/ln(1/0.995)⌉ = 4,793 for ATR200. A larger n\* leaves the disagreement unattributed.<br>The tail gate and the 2·H rule on unattributed bars apply. n\*, α and the count are reported.<br>**Scope:** every gated float plot of that form gets this class:<br>• S9's "DOL Dist ATR [L2]";<br>• later, the ATR-unit distances of S10, the ATR-unit cone and range values of S11, and the stop distance and CRR′ of S13 where their unit is ATR14.<br>Percentile and ring plots keep their own rulings (R-24, R-31, R-61; the ring plots also R-94). | The disagreement is exact arithmetic. With the target and the close equal, only U differs, and an RMA's seed error decays by exactly α per bar. Checking that law, rather than a fixed bar count, makes the class self-verifying:<br>• a numerator defect breaks the identity;<br>• a unit defect breaks the recomputation.<br>Both leave the disagreement unattributed. The class "reported" would leave a numerator defect ungated. A's fixed N_A = 324 assumes a seed error of at most 10×, so it is kept only as a ceiling. | M09, M17 (probe only); S9, S10, S11, S13, S14, S20; VP P6-S1 (DEV-50) |
| R-69 | Targets depend on the loaded history (R-67's P and U). TradingView loads 5,000-40,000 bars depending on the plan, and it moves the first bar as time passes: 1-14 min charts align to a week, 15-29 min charts to a month, 30-1,439 min charts to a year (Pine docs; `MARKET_KNOWLEDGE_BASE/14_multi_timeframe.md` FM9). Two users can therefore see different targets. DOL §3.4's evidence cell and EVIDENCE_LEDGER row 72 also state an age range that 5m did not test. What does the user see, and who builds it? | **The disclosure is owned by the unbuilt steps.**<br>• **S17 (Clean view):**<br>&nbsp;&nbsp;– The target tooltip reads, for example, "formed Wed 21 Jan 13:45 NY [L1] · age 2,978 bars [L2]". The age is `bar_index` − `confBar`, which is equal in two runs that confirmed the level on the same chart bar (a registry level inserted at a run's first bar is not).<br>&nbsp;&nbsp;– When formT is before the chart's first bar, the tooltip adds "Formed before this chart's first bar (Tue 20 Jan 10:55 NY): trades before that bar are not checked [L1]".<br>&nbsp;&nbsp;– The Detailed panel shows once: "History starts Tue 20 Jan 10:55 NY [L1]. Levels that formed before it are not known; a chart with more history can show an older untraded level as the target [L1]."<br>&nbsp;&nbsp;– No "%", no L5 word, and no "stale" or "fresh" wording (C-20).<br>• **S16 (alerts):** the target alert text carries the formation date, for example "DOL SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2]" (prices per R-51).<br>• **`firstBarTime`** (`var int firstBarTime = time`) is the one sanctioned start-dependent value. Only the display and tooltip code may read it; it is never read in §13 and never passed to `plot()`. It is not a `bar_index` test; L-BIX also flags any read of it in §13 or in a `plot()`.<br>• **S20 and Phase 7:**<br>&nbsp;&nbsp;– the USER_GUIDE Limitations paragraph;<br>&nbsp;&nbsp;– the in-platform checklist step "note the first-bar time in the tooltip; reload; a target formed before the first bar may change";<br>&nbsp;&nbsp;– the Advanced age-cap input (off) stays. Its tooltip calls it a reproducibility switch that makes two charts more alike at the cost of older levels, not an evidence-based setting.<br>• **APEX_DATA_LIMITATIONS §6.1** carries the text now.<br>**Errata:**<br>• DOL §3.4's age-cap evidence cell adds: "older levels (5m: beyond ≈ 2,000 bars, ≈ 7 trading days) were not tested; there is no evidence for or against a cap". It is edited in place.<br>• EVIDENCE_LEDGER row 72's "0 to ≥ 10 trading days" reads "0 to ≥ 10 trading days (1h, 15m); 5m to 5-9 days". This erratum governs; the ledger row is not rewritten (the §20 convention). | R-67 admits a start dependence that a user can meet on any reload, so the product has to say so where the target is shown, in the user's units (dates and bars).<br>An age cap is not the fix:<br>• E6 B.6 found no age effect up to ≈ 2,000 bars;<br>• a cap short enough for 2·H would delete session and prior-period levels (adversarial.md §3(a)).<br>The date and age are display-only, so they add no start dependence to any gated plot. | M24, M25; S16, S17, S20; DOL §3.4; EVIDENCE_LEDGER row 72; APEX_DATA_LIMITATIONS §6.1 |
| R-70 | Invariant 2 at creation (R-8, DOL §5.5, VALIDATION_PLAN DEV-44): an outward merge on the creation bar (a same-bar print merged into the new candidate) can move a member within 0.10·A of an older live member after the creation-time test has passed (SUT-R integration A-1: `m06_inv2_mergeTol` non-zero on NQ 1h, ES 5m, BTC 1h and CL 1h windows before its fix) | **The creation-time test judges the prices at insertion.**<br>• A creation-bar pair is a violation only when neither member's price moved on that bar: the new candidate at its insertion price, the older member at its price at the end of the previous engine bar.<br>• A pair that an outward merge on the creation bar brings within 0.10·A is a later pair: reported (`mergePairsLater`), never re-merged, never a violation.<br>• M26's invariant-2 counter and X-MERGE apply this rule (VALIDATION_PLAN DEV-51). | DOL §5.5 already reports pairs made by an outward merge, and R-8 merges at creation only. The outward merge is a second movement of a price that has passed the test, so re-merging would bring back the every-bar rule R-8 rejected, and counting it would fail a correct engine (as the pre-fix SUT-R runs did). | M04, M06, M26; S19, S20; §6.2 invariant 2; R-8; DOL §5.5; VP X-MERGE (DEV-44, DEV-51) |
| R-71 | M04's budget trim (E6) never removes the incumbents T₊/T₋ (DOL §3.4 trim row, R-4), but T± are M17's outputs (E10). §3.3 says that no back-edge exists beyond E-1…E-6 (SUT-R integration verification residual) | **A seventh declared edge, E-7 (M17 → M04).** The trim reads T₊/T₋ as M17 left them at the end of the previous engine bar (M17's `var` selection state).<br>• A target that M17 replaces at E10 of bar t is still protected at E6 of t; its successor is protected from t + 1.<br>• §3.3 lists E-7, and principle 3 counts seven edges. | The trim runs four steps before M17, so t − 1's selection is the only causal value. The protection lags by at most one bar, the same bounded memory as E-4. Without the row, the forward-reference review of the step gate would flag the read as an undeclared cycle. | M04, M17; S10, S20 (S7 FOLLOW-UP); §3.3, principle 3; DOL §3.4 |
| R-72 | Float comparisons (AI-L18, AI-K23; SUT-R A-12, A-13): TradingView's comparison operators round both float operands to nine fractional digits (Pine docs, type system; ref_s3 "TYPE line 414"), while PineTS 0.13.1 compares raw doubles. The SUT-R modules differ (raw in most, tv9 in M01, M03 and M13), and R-40 adopted ref_s12 D11's raw gate comparisons | **APEX means TradingView's rule (MATH §0.3).**<br>• Every comparison written with an operator (`<`, `<=`, `>`, `>=`, `==`, `!=`) on floats compares both operands rounded to nine fractional digits ("tv9").<br>• Built-in internals (`ta.*`, `array.binary_search_*`, `array.sort`, `math.max/min`) compare raw doubles; the documented rule names the operators only.<br>• No Pine code changes: TradingView applies the rule itself.<br>**References:** SUT-R and the Phase 5 refs default to tv9 in every module; raw stays as the PineTS diagnostic. DS's equality fix (the `==` after `binary_search_rightmost`) is an operator, so `m17_ds_count` = `tv9_fix` (it equals raw whenever the ranked value is in the ring, as DS's own slot always is: R-101). This supersedes R-40's D11 "raw comparisons" item.<br>**Parity:** a SUT-R (tv9) ↔ SUT-P difference is class (c), named "nine-digit comparison", when SUT-R re-run in raw mode reproduces SUT-P's value on that bar; it is counted per module. Any other difference stays (a), (b) or (d) (VALIDATION_PLAN DEV-51; OT §5 register entry for the toolchain owner). | The documented language rule defines what the shipped script computes, so a reference that compares raw models PineTS, not APEX. The rule decides only near-ties (operands within 5e-10 after rounding): ref_s3 found none in five runs, ref_s5 five NR7 decisions on BTC 2012 prices, SUT-R's dataOK switch 59 bars on S02. Built-ins are DOCS-SILENT, and raw is what an internal double comparison does. The raw re-run makes the attribution mechanical instead of a judgement. | M01, M03, M06, M09, M10, M13, M17, M20, M21, M22; S20; MATH §0.3; R-40; VP §1.2 class (c) (DEV-51); OT §5 |
| R-73 | Parity outputs that ARCH names but does not number (A-4, A-22, A-42, AI-R6): the `vState` codes (row 09 names only; ref_s9 and the S9 probe use −1…2, SUT-R exports 0…3), the dq states and their packing, the new-period mask, the M21 gate-clause bits, M03's reason bits, and the provisional `_p …` titles | **The built constants govern (R-50).**<br>• `vState`: WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2 (ref_s9 and the S9 probe). SUT-R exports the same.<br>• dq subsystem state: OK 0, DEGRADED 1, BLOCKED 2, WARMING 3 (the §6.3 order). `dqCode` = Σ_j dq_j·4^j over (price, volatility, costs, events, volume, feed), j = 0…5.<br>• `newMask` = newD + 2·newW + 4·newM + 8·newHTF + 16·newSTF + 32·newEXE.<br>• `gateBits` = a + 2c + 4d + 8e + 16e′ + 32f (ref_s12).<br>• M03 reason bits: FB_UP 1, FB_DN 2, MSS_BULL 4, MSS_BEAR 8, EQH 16, EQL 32.<br>**Probe:** S20 exports these packings, or the unpacked values, under titles fixed in `contracts/apex.json`. Until then the titles stay provisional (R-51); the comparison layer maps titles, never values. | One numbering on both sides removes a mapping step from every comparison. Only `vState` has a built counterpart (S9), and changing built code for a label gains nothing; the other packings have none, and SUT-R's are complete and documented. | M01, M03, M09, M13, M21, M26; S20; §3.1 row 09, §6.3; VP-C3; R-50, R-51 |
| R-74 | The dq subsystem states at E0 and on the chip (A-5…A-11, A-17): which subsystems exist (§6.3 names no `volume`), price on a bar that is not an engine bar, volatility before the slot latch clears, events with an EMPTY list against BUILD_PLAN S17's "chip absent on ES 5m with Manual costs", feed offline, alert class 14 on the first bar, the N0 counter, the standard-chart flag | **Subsystems**, in this order: price, volatility, costs, events, volume, feed.<br>• **price:** OK on every engine bar (M01 runs only there). A confirmed bar that fails `dataOK` is not an engine bar; the chip shows the last engine bar's states (as R-54 for `inLockout`), and class 14 is never raised for price.<br>• **volatility:** WARMING before bar 513 (REG DQ-05), else OK. After bar 513 the slot latch is M09's `vState` = WARMUP (E8), shown by N0's slot counter; the chip shows WARMING while either holds.<br>• **costs:** MANUAL → OK, ESTIMATED → DEGRADED, INCOMPLETE → BLOCKED (§11.1, R-75).<br>• **events:** OK with a current list; EMPTY or STALE → DEGRADED, "event risk unknown" (§6.3, §11.3). S17's chip test needs Manual costs entered **and** a current event list.<br>• **volume:** M01's availability: DEGRADED when volume is unavailable (feed weight 0, na volume, or Σ₅₀ nz(volume) = 0), WARMING before bar 99, else OK. M10's wV = 0 is a feature state of the volume readout, not of the chip. Volume never reaches BLOCKED.<br>• **feed:** OK on historical bars; `delayedLive` is a realtime display flag outside parity (REG DQ-07).<br>**Class 14:** on an engine bar where a subsystem is BLOCKED and was not BLOCKED on the previous engine bar. Before the first engine bar every subsystem counts as OK, so a symbol that is BLOCKED from the start alerts once.<br>**N0 text:** composed by M23 (E14) from M01's bar counter and M09's slot counter: the bar counter while `bar_index` < 513, else the slot counter.<br>**Standard chart:** offline runs read `chart.is_standard` = true (the harness feeds standard bars; R-47). | §6.3's mapping names costs, events and feed; price and volatility follow from its MISSING and INSUFFICIENT rows, volume from REG VLM availability and X-VOLINV ("DEGRADED, not BLOCKED"). The chip is a display (V3 tables are not compared), so what parity sees is `dqCode`, class 14 and plot 17, and engine-bar evaluation (§4.2) fixes those. S17's sentence assumed events were entered; an empty list must be disclosed (§11.3). | M01, M09, M10, M23, M24, M25; S14, S16, S17, S20 (S3 FOLLOW-UP); §6.3, §12.3 N0; REG DQ-06, DQ-07 |
| R-75 | Manual costs with nothing entered (A-2; foundation RF-6 against risk AR-4): a Pine input always holds a value, while §11.1 says INCOMPLETE "until the user enters Manual costs" and F-56 "zero cost is never assumed". The unit of the percent fee: §17.5 "percent fee (bp)", R-43 D6 "2·pct/100·C", ref_s13 "% per side" | **Defaults:** the four Manual inputs default to 0 (minval 0): spread RT (ticks), slippage per side (ticks), fee per side (cash), percent fee (bp per side).<br>**Manual cost:** c = (s_RT·m + 2·ε·m)·mintick + the fee term: 2·F/TV·mintick on futures, 2·bp/10⁴·C_t on every other type (the cash fee is ignored there).<br>**INCOMPLETE** ("n/a: enter costs", N2, dq costs BLOCKED) iff the Manual c is 0 on this symbol, i.e. nothing that applies to it was entered. Otherwise MANUAL.<br>**R-43 D6 corrected:** the percent fee is in bp per side, so c adds 2·bp/10⁴·C_t; ref_s13's `pct` (% of price per side) = bp/100.<br>The scenario stays inactive in Manual (R-43 D2). | Pine cannot tell "not entered" from 0, and a cost of exactly 0 is the one value F-56 forbids assuming, so c = 0 is the only testable form of "not entered". A cash fee on a non-futures symbol does not enter c (§11.1), so typing only that leaves the cost unknown. §17.5 labels the input in bp; "pct/100" would make a typed 1 bp cost 100 times its value. | M01, M22; S13, S17, S20; §11.1, §17.5; R-43; MATH F-56; REG RSK-02; ref_s13 |
| R-76 | Which `time_close` and template HOLE and break membership read (A-14, VFR-5): SUT-R's M01 reads the feed's close time, while M12 and M22 use `time` + tf | **One `time_close` everywhere:** Pine's `time_close`, i.e. the feed's close time (offline: the candle's close time; where a dataset has none, `time` + the chart TF, a calendar month on M charts).<br>• M01 (HOLE, F-06), M12 (break membership, R-26), M14 (F-25 windows) and M22 (R-26, R-66) all read it.<br>• The template is the session-template input (Auto = R-30). Holidays and early closes stay unpredicted (R-60). | Pine has one `time_close`, and R-25, R-26 and F-25 all name it. Two definitions would let HOLE and break membership disagree on bars where a session ends inside the chart bar (CME 2h and 4h). | M01, M12, M14, M22; S20 (S3, S6 FOLLOW-UP); MATH F-06, F-24, F-25 |
| R-77 | M01's integrity window (A-15): §3.1 row 01 keeps a 120-bar ring as engine state, while F-06 counts every bar of (t − H, t] | **F-06 governs:** `integInH` counts every chart bar of (t − H, t], engine bar or not.<br>• Pine evaluates it in Phase A (for example `bar_index` − the last flagged bar < H) and M01 reads it at E0. A ring written on engine bars only must catch up from the Phase A flags, as SUT-R does.<br>• The flags themselves are Phase A series (GAP from A[1]; HOLE from the template, R-76). | A GAP or HOLE on a skipped bar is still a break in the data the next H bars depend on, so skipping it would let a marker through N3. Phase A is the only place every bar is seen (§4.1). | M01; S20 (S3 FOLLOW-UP); §3.1 row 01; MATH F-06; REG DQ-03 |
| R-78 | `engineStart` (§16.6 rung 6, A-16): does the fixed start gate only the engine block, or also the ATR seeds and the warm-up counters? | **Phase B only.** An engine bar needs `barstate.isconfirmed and dataOK and time ≥ start`.<br>• Phase A series (ATR seeds, percentiles, `bar_index` warm-up counters, HTF requests) run from the first loaded bar, as without the rung.<br>• Engine rings fill from the first engine bar and warm on their own counts.<br>• Default off. The rung is a resource fallback outside parity scope; SUT-R may implement it in `sutr_foundation.series_m01`. | The rung exists to cut engine cost on long charts. Phase A is cheap and unchanged by it, so a warm-up state keeps meaning "history loaded". Gating the seeds would change every ATR-unit quantity after the start, which the rung was never meant to do. | M01; S20; §16.6 |
| R-79 | Events delivered on a bar that is not an engine bar (A-18, A-19, A-33, A-35); and the price window of an HTF zone, or any new-period level, that arrives on the first engine bar after skipped bars: its own high and low, or R-56's max high / min low since the last engine bar (R-1 arrival residual) | **Engine state changes on engine bars only (§4.2, §15 rule 1).**<br>• A pivot confirmed on a non-engine bar is not registered; an HTF or new-period event delivered on a non-engine bar is not inserted. Both are counted (Debug).<br>• Session trackers take engine bars only and finalise on the first engine bar with `time_close` ≥ the session end.<br>• C-16 / F-09 FIX-span extremes: running min/max over the span, each engine bar contributing R-56's window (max high / min low since the last engine bar, na skipped), seeded with `ta.lowest/highest(6)`; an na seed stays na.<br>**Arrival** (R-1's `maxAway` update and the E-5 insertion guard): the arrival bar's **own** high and low, with A′ = its ATR14[1]. R-56's window is not used. | Every bar before the arrival bar lies inside the level's own formation window or on a pivot's right side (HTF bar c of an FVG; HTF bars i+1…i+3 of a pivot; the completed day of a PDH), so it cannot have traded through the level; that is §3.3 E-5's argument. R-56's window serves objects already in the pool, whose skipped bars come after their confirmation. An arrival on a non-engine bar never reaches the pool (first bullet). Skipped bars are rare (dataOK fails only while A is na or 0), so the losses are counted, not repaired. | M03, M04, M12, M13; S20 (S4, S5, S6, S7 FOLLOW-UP); §4.2, §3.3 E-5; R-1, R-56; MATH F-09 |
| R-80 | M03, M08 and M18 silences (A-20…A-29): event order within a bar, which machine feeds which output, the failed-break machine (F-09 and REG STR-04 word it against S(5)'s protected reference; ref_s5 and SUT-R use I(3)), M03 reason bits, the MSS level, the range box, ER20 details, the sign and na of A_c, F-27 prior keys, the first-touch tilt (row 18 names it, MATH gives no formula), the EQ reference | **SUT-R's readings are adopted:**<br>• Within a bar the break, raid and fire tests run first; then the bar's pivot registers.<br>• S(5) feeds `bos`, `choch` and `sStr` (M18's structure state is M03's S(5)); I(3) feeds `brkI3`.<br>• **Failed break:** on I(3) breaks, a strict re-close back through the broken level within 5 engine bars (`bar_index` windows) sets FB_UP/FB_DN; a close at the level is not a failure; S(5) breaks set none. MATH F-09 and REG STR-04 now say so.<br>• MSS: the level is the latest registered internal (p = 3) swing of the other side at the raid; fire in [s, s + 8] with a strict close; a full raid pool drops its oldest entry (`UNSW_CAP`).<br>• Range box: emitted on the first non-breaking engine bar after the start without NR7, suppressed on an expiry bar; formT = `time`[t0 − 9]; min/max over t − 9…t (na inside → na); from bar 10.<br>• ER20 (F-21): 0 when the denominator is 0; erPct na until bar 520 (no label, TRD-01); `percentrank` counts ties.<br>• A_c is raw (M23 applies the side) and na when Σ q_k = 0 (REG HTF-03 "undefined").<br>• F-27 ρ is keyed by the rows after auto-fit (R-54): top = HTF, mid = STF, chart = EXE; Scalping values when the rows are 1H/15m/5m, Day values otherwise (Custom included).<br>• **First-touch tilt:** tiltUp = P_up/(P_up + P_dn) from F-34 on T₊ and T₋; na when a target is missing or the sum is 0; Detailed/Debug only (K3).<br>• EQH/EQL: against the previously registered swing of the same side, abs(x − x_prev) ≤ 0.10·A_t. | Each reading fills a silence without changing a number ARCH states, and the built S5 follows ref_s5 on the failed-break plot, the box and ER20. The F-09 wording named a reference the built code and ref_s5 never used. The tilt is the conditional form because P(neither) carries no direction. | M03, M08, M18; S20 (S5 FOLLOW-UP); §3.1 row 18; MATH F-09, F-21, F-27, F-34; REG STR-04, TRD-01, HTF-03 |
| R-81 | HTF rows (A-30, A-31, A-34): §17.2 auto-fit cites v2 L71-96 for a ladder ARCH never writes; the row state s_k while the swing machine is undecided; a TF the feed cannot supply | **Ladder:** 5, 15, 60, 240, D, W, M. Rung r = (HTF, STF, EXE) = (L[r+2], L[r+1], L[r]): 0 = 1H/15m/5m, 1 = 4H/1H/15m, 2 = D/4H/1H, 3 = W/D/4H, 4 = M/W/D.<br>• Auto-fit: when the style's HTF or STF row is ≤ the chart TF, the rows move to the lowest rung whose HTF and STF are both above the chart TF, else to the top rung. An EXE row ≤ the chart TF is discarded (N/A), never stepped (R-54 D5).<br>**s_k:** S(3) on the HTF bars, I(3) while S(3) = 0, both read with `[1]`.<br>**Missing TF:** a row the feed cannot supply is missing (q_k = 0, levels na). Offline this is M on a W chart (harness aggregation, OT R-1); its TradingView behaviour is NOT RUN. | §17.2 relied on a v2 table that ARCH does not reproduce. This ladder is the one SUT-R implements and that the style rows of §17.2 are rungs of. REG HTF-01 already reads "internal state while the swing is undecided". | M13, M18; S20 (S4 FOLLOW-UP); §17.2; REG HTF-01 |
| R-82 | HTF staleness (A-32): REG HTF-01 sets q_k = 0 "when older than one HTF bar", and the built S4 test (R-54, `HTF_AGE` = 2.0) is `time − t1 > 2·tf` in calendar time. The CME D row is then stale on every Monday (NQ 1h: 17% of engine bars), a 4H row on Sunday's first bars, and an M row at the end of two 31-day months | **The age is trading time:** age = (`time` − t1) minus its overlap with the template's scheduled breaks (the daily halt and the weekend; the same overlap arithmetic as HOLE, R-25, a pure function of the template). The row is stale iff age > `HTF_AGE`·tf, `HTF_AGE` = 2.0 unchanged.<br>• No template: calendar time, as for HOLE.<br>• Holidays stay unpredicted (R-60): the day after a full-day closure can read stale, and that is disclosed as "N/A". | "One HTF bar" is a bar of the market, not 24 calendar hours; the weekend and the daily halt are scheduled, so a row that is one bar old across them is current. M13 computes the overlap from the template input itself, so no back-edge to M12 arises. | M13, M18, M25; S20 (S4 FOLLOW-UP); MATH F-26; REG HTF-01; R-54 |
| R-83 | Sessions (A-36, A-37, A-39, AI-M2): the R7 lower TF in SUT-R (gcd(30, chart TF)) against R-29; more than three breaks in the horizon; session bucket and `sessIn` on charts ≥ 1 D; sessions above 1h | **`ltfTf`:** R-29 as written: the grid is 15 while OR15 is on, 30 while a boundary on :30 is in use (NY AM), else 60, reduced to its gcd with the chart TF.<br>**Breaks:** the first three in time order; `brkN` counts all (§11.2 "≤ 3 terms").<br>**Bucket and `sessIn`:** by the bar's open on every chart TF (F-23), also on ≥ 1 D (a BTC D bar at 00:00 UTC reads Asia).<br>**Above 1h:** session levels are not candidates (R-11) and are delivered only up to 7 h. | R-29 already fixed the grid; SUT-R's 30 is its default case. The first three breaks carry the largest survival terms (N decreases with k). F-23 is stated without a TF exception, and the built S6 follows it (ref_s6 parity); the bucket on daily charts is harmless because all bars share it. | M12, M22; S20 (S6 FOLLOW-UP); R-11, R-29; MATH F-23, F-58 |
| R-84 | `RC_FRESH` and the trading day of a level confirmed exactly at a day roll (A-38 = AI-K27 = AI-M5): `trading_day_index(confT)` at the instant (SUT-R: the new day) or at `time_close` − 1 ms | **A level's trading day is that of its confirming bar:** `tdIdx(confT − 1 ms)`. `RC_FRESH` iff tdIdx(confT − 1 ms) ≥ M12's `tdIdx` − 1.<br>• M12's `tdIdx` stays the trading day of the bar's open.<br>• For a bar that does not straddle a roll both readings agree except at the roll instant, where the level belongs to the day that is ending. | `confT` is a `time_close` (DOL §3.2, ARCH §6.1), and ARCH's bars are [open, close): the close instant is the next bar's first instant, not part of the confirming bar. With − 1 ms, `RC_FRESH` compares like with like (both M12 indices are of a bar's interior). It never makes a level fresher than its confirming bar; the instant reading kept a crypto level confirmed by the 23:00 UTC bar fresh one extra day. | M12, M17; S10, S20; R-14; DOL §12.3 |
| R-85 | Events (A-40, A-41, A-54, A-75; IG-1): the POOR part is closed "[e − pre, e + 15 min]" in §11.3 and F-25 but half-open in EX-26; which tier an interval takes; M14 exports no tier-B flag for §11.3's MARGINAL reason; alert class 13 "within 30 min" can never fire on charts whose closes are more than 30 min apart; N4's scope and its text "event: FOMC +38 min (A)" | **POOR part** = [e − pre, e + 15 min), half-open like every window; an interval [a, b) is POOR iff a < e + 15 min and b > e − pre. §11.3 and F-25 now say so (EX-26 unchanged).<br>**Tier:** each interval takes the highest tier whose window overlaps it (A-FOMC > A > B).<br>**M14 exports**, per interval (decision, t + 1, t + 2): the highest tier, the POOR / tier-A remainder split (R-47), a tier-B flag `evTierB`, and the name, tier and signed minutes to e of the tier-A window that decides N4 (the earliest-starting one). M22's MARGINAL reason is the first item of §11.3 rung 5 that holds.<br>**N4:** any part of a tier-A window on the decision or entry bar.<br>**Class 13:** on the first engine bar with 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per event. | EX-26 is the worked case and matches every other window rule ([e − pre, e + post)). A remainder-plus-B overlap otherwise gets a guessed reason. The alert's purpose is a warning before the event; with max(30 min, Δ) the last close before the event warns on every chart TF, and on charts of 30 min or less nothing changes. | M14, M22, M23, M24, M25; S13, S14, S16, S17, S20 (S6 FOLLOW-UP); §11.3, §12.3, §14; MATH F-25; REG INT-02, RSK-09 |
| R-86 | Volatility (A-3, A-43…A-48): N6 while the shock flag is na (`shockAge` None means both "none on record" and "na"); slot source and occurrence key; the latch on non-engine bars; what plot 16 shows; the ds-ratio fallback; THIN while RVOL is na; the regime label and change event | **N6:** fails while the shock test is not evaluable (TR or A[1] na; REG VOL-05 INSUFFICIENT); "no shock on record" passes. M09 exports the two apart (a validity flag beside `shockAge`).<br>**Adopted as SUT-R reads them:** M12's `slotIdx`; occurrence key (home-zone date, slot), a repeated DST hour one occurrence, pushed when the next occurrence opens on an engine bar; the warm-up latch caught up at the next engine bar from the Phase A π; dwell 0 while undefined; plot 16 = π unmasked by WARMUP, the engine value held on the unconfirmed bar (R-49); ratio TR/slotM when slotN ≥ 5 and slotM > 0, else 1.0; gAge 0 on the change bar, Q_reg = 1 iff gAge ≥ ⌈H/6⌉; THIN false while RVOL is na (`thinValid` false); label "<state> · <trend> · abnormal", a change event that ignores WARMUP, M10 not in the label. | §7.5 and MATH §0.3: a gate whose input is not VALID is NOT-PASSED, while an evaluable test that never fired is VALID. On real data the na case falls inside N0's warm-up, so no marker changes; the split matters for plot 17 and the Debug chips. The other readings fill silences of §6.3, F-17 and F-20 without changing a number. | M09, M10, M16, M23; S14, S20 (S9 FOLLOW-UP for the S14 writer and S20, not the S9 fixer); REG VOL-05 |
| R-87 | Forecast (A-49…A-52): the origin's tercile g_s; both caps on one chart; the status codes; what `q10H/q50H/q90H` mean; the coverage warm-up, the Wilson z and the quantile form | **Adopted:** g_s = M09's Phase A tercile series at the origin; on a chart where both caps apply the 15m-30m cap and its text win; status codes 0 NORMAL … 5 NONE with "needs ~N more bars"; `q10H/q50H/q90H` are the displayed band (na in NONE), the tercile ring's quantiles are separate; coverage scored from `bar_index` ≥ 513; Wilson z = 1.959964 (F-42 states it); Hazen per F-38, parity within 1e-10. | Each follows F-38, F-40 and F-42 where they speak and fills only what they leave silent; the band, not the ring, is what plots 13-14 show (R-36). | M20; S11; MATH F-38, F-42 |
| R-88 | Risk (A-53, A-55, A-56): the stop's pool (DOL §12.1 row 13 "nearest opposite-side live point pool", §11.1 "Active pool"); R-48's `f_crrP(side, S)` has no target distance, but the survival term needs one and F-65 asks for the placebo's own geometry; no template with a futures cost preset | **Stop:** the nearest opposite-side candidate in {4, 5, 6, 11} (R-15) of a point kind (not KD 2-5 or 10; parked zones are not in the pool), with 0.5 ≤ b ≤ 8; ties by key. DOL §12.1 now says so.<br>**`f_crrP(side, S, D)`** (R-48 corrected): CRR′ of this bar's cost and breaks for stop distance S and target distance D. The placebo passes its own geometry, S = b·A and D = a·A (F-65 medians or the 2.0 / 1.9 defaults), so every placebo slot has a value.<br>**No template with a preset:** the preset applies; CRR′, CRR′_fix and gap_R are na and the state is INCOMPLETE "gap risk unknown" (R-42). | §11.1's "Active pool" is the eligible set R-15 defines, and "pool sources only" excludes the imbalance kinds. F-58's survival term uses a = D/A and b = S/A, so a signature without D cannot compute CRR′; borrowing this bar's plan target (SUT-R's stopgap) mixes the placebo with the live plan, which F-65 forbids. | M22, M23; S13, S15; §11.1, §12.8; R-15, R-42, R-48; MATH F-65; DOL §12.1 |
| R-89 | Calibration (A-57…A-62, A-83): §10.5 says "per outcome O5/O1" while §10.4 accumulates one window; n_b and deff between resolution bars; the HOLE window and the hit window; the tercile at E2; the probe population; readout refresh; DOL §10.2's "PAV over the 7 bucket midpoints" against ARCH §10.3's weighted PAV | **One gate per H** on the O5 window; clause (f) grades the role-1 subset; O1 reads the O5 shift. §10.5's heading says so.<br>**Adopted:** n_b and deff of the last gate evaluation; a probe's window is bars bar₀ + 1…bar₀ + H (late probes tested first), y from the Phase A hiH/loH; clause (e) at E2 reads M09's Phase A tercile of bar t and M12's session bucket; M17 selects the probes and M21 checks and counts them; an na pPrior issues nothing; frozen pDisp = clamp(pPrior + shift), d unclamped, P = the candidate's price; drift, ECE and its floor refresh on update bars only.<br>**PAV:** the weighted PAV (weights 50 + n_b) over the seven shifts (ARCH §10.3); DOL §10.2 now says so. | §10.4 keeps one block ring and one set of window sums per H, so two gates would need two rings that ARCH never sized. The PAV text in DOL predates ARCH §10.3's fix (MATH AI-2: PAV at the midpoints does not keep a farther target from showing a higher value). | M21; S12; §10.4, §10.5; DOL §10.2 |
| R-90 | Visual (A-63, A-66…A-68, A-70, A-71; IG-1, IG-2): the outcome-tag pool; path style and signature; target and invalidation lines; "✓ swept"; label text and the PoT replacement; tags on labels and price format; collisions; the status texts N4 and N11 quote numbers no module exports | **Adopted as SUT-R reads them** (tags belong to their marker record, FIFO 50; "↺" at the replacing bar's close; §9.1 styles; signature (x0, H, style, cone status, tick-rounded points); lines x0 → x0 + H, the frozen T while LIVE; the invalidation line at the frozen I, or the leading side's stop in Detailed NEUTRAL; "✓ swept" for 3 bars after T traded through and left {4, 5, 6, 11}, or a TARGET end; "<name> ▲ 1.8 ATR · DS 74", PoT only under K4 (gate ON and clause (g)); "no target within 6 ATR" at C ± 6·A; glyph texts exact, every other label tagged; `format.mintick` without separators (R-51); one move to x0 + 25 under 0.5·A).<br>**Status numbers:** N4 reads M14's name and minutes (R-85); N11 reads M17's d of T and the live approach distance (the d at which pPrior = 0.5; MATH AI-16). Display only; never compared as numbers. | These fill §9.1, §12.5 and §13 silences without changing a rule. The two exports close the only gaps where a specified text could not be produced. | M14, M17, M25; S17, S18 |
| R-91 | M26 and the X-assertions (A-64, A-65, A-69, A-72…A-74; visual_debug R-4, R-5, ECR-V1, ECR-V2): the path anchor when the last confirmed bar fails `dataOK` (X-PATH "last confirmed close"); R-16's retention band [0, 6.6] against X-BAND's [0.25, 6]; X-RARE / X-CONF / X-GAP / X-SCEN / cone-status oracles; which checks M26 counts; the aggregate flags on code 13; hidden objects and belowbar/abovebar labels in the drawing comparison | **Path anchor:** the last engine bar (§4.3 V5); X-PATH's "last confirmed close" reads "last engine-bar close".<br>**X-BAND:** a retained incumbent (R-16: d in [0, 0.25) or (6, 6.6]) is reported, not a violation; anything else outside [0.25, 6] is.<br>**Oracles:** SUT-R's (A-72, A-73) are adopted.<br>**Scope:** `check_apex.py` computes every X-assertion from the exports (VP §4.2), X-ALERT and X-WARM included; M26's counters are Debug aids and need not cover them.<br>**Code 13:** the aggregate flags carry the selected event's flag (DOL §5.4); code 13 has none, so every flag is false on a bar whose selected event is 13 (strict).<br>**Drawings (VP §1.2):** objects hidden by a fixed-count pool are dropped before the set comparison; labels with yloc belowbar/abovebar are compared on (x, yloc, text). All in VALIDATION_PLAN DEV-51. | The engine never runs on a bar that fails `dataOK`, so no path can end there. R-16's band is a deliberate hysteresis around X-BAND's display band. A label's y under belowbar/abovebar is set by the renderer, not by the script, and a hidden pool object is not on the chart. | M25, M26; S17, S19, S20; §4.3; VP §1.2, §4.2 (DEV-51) |
| R-92 | Signal, ranking and liquidity readings added after the rulings (A-76…A-82; AI-S26…S34, AI-K24…K26, R-L23): N2 on "gap risk unknown"; alert classes 9-12; type tags and clock times; M23 reads M14 although §3.1 row 23 lists no M14; ring order of records closing on one bar; plot 12 under fixed sizing; dTk; `RC_PRIOR_SWEEP` and `RC_ROUTE_*` scopes; a chart FVG gated out by F-11b | **Adopted as SUT-R reads them:** R-42's "gap risk unknown" fails N2; classes 9-12 take the one selected event per side (DOL §5.4) and name the object as shown at the previous engine bar; the type tag follows "(not an edge)"; clock times are the bar's open, New York; records closing on one bar enter the rings by (exit bar, open order); plot 12 shows CRR′ (not CRR′_fix); dTk = round(abs(P − C)/mintick); `RC_PRIOR_SWEEP` per side over 24 engine bars; `RC_ROUTE_*` on T only over the open interval (C, P); a gated chart FVG is tracked without a candidate, and the next FVG opens its own zone.<br>**§3.1 row 23** adds M14 to M23's inputs (N4, N14 and the placebo permission read it at E14). | Each reading follows the rulings it extends (R-5, R-14, R-19, R-42, R-47, R-49, R-51, R-59) and changes no number. M23 already needs the event windows by §12.3, so row 23 was incomplete. | M07, M17, M23, M24; S14, S15, S16; §3.1 row 23 |
| R-93 | R-67 names the probe's exports and DEV-50 names `wT0`, but neither is defined (SUT-R `notes/followups.md` §4 item 2; the S9 FOLLOW-UP item 3 in STEP_LOG works with its own wording): the per-side **near set** (membership, cap K); the **window** `wT0`/`wT1` of NR7 range edges and of registry, session, prior-period, STF and HTF levels, from which wS is read; the **nearest in-band live candidate**; the **2-bar challenger** export; the **decision records** (fields, cap M, ran flags) | **Codified as the S9 probe reads them** (STEP_LOG S9 FOLLOW-UP item 3, as corrected by the S9 T5 ruling check), with the open points fixed below. R-67's causes and safeguards, DEV-50 and DEV-52 are unchanged.<br>**Export time:** each export describes engine bar t as it leaves E10 (the pool after E6, states and selection after M17; no later step changes them). On a bar that is not an engine bar, the selection inputs and the near sets repeat the last engine bar's export, there are no records, and both ran flags are false. The units are exported on every bar.<br>**Selection inputs** per side σ (`Liq.side`). Each is exported as its key (kind, keyTk, formT), wS, kind, state, price and src, or as none:<br>• **displayed target:** T_σ after F-30b's update on t;<br>• **nearest in-band live candidate** c_σ: among the `lqPool` objects of side σ with `st` ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6 (R-15), the one with the smallest d; ties go to the smaller key, compared as (kind, keyTk, formT). Both priors fall strictly with d on the band (F-30), so c_σ is R-17's rank 1 and F-30b's input c (R-23). A retained out-of-band incumbent (R-16) is never c_σ. `imPark`, `lqReg` and `lqWatch` hold no candidates;<br>• **2-bar challenger:** F-30b's stored pair after the update on t: the key κ_σ (none, or key(c_σ)) and the count ch_σ (BALANCED: 0 or 1; FAST: always none and 0). When κ_σ is not none, its other fields are c_σ's.<br>**Near set** of side σ: every `lqPool` object of side σ with `st` ∈ {4, 5, 6, 11} and d ≤ RETAIN_HI = 6.6 (M17's d on t, §8.1; d na means no member), each as (src, kind, state, price), plus the count n_σ.<br>&nbsp;&nbsp;– src is the display source (DOL §3.2-§3.3), state is `st` after E10, and price is `price` as held.<br>&nbsp;&nbsp;– K ≥ 32 slots per side (the S9 probe uses 32). The pool cap of 40 bounds n_σ, so K = 40 cannot overflow. Slot order carries no meaning: the slots are read as a set.<br>&nbsp;&nbsp;– n_σ > K is an overflow. That side's near set on t is then unrecorded, and a P(i) test that reads it fails closed.<br>**Decision records** of engine bar t, in execution order (DOL §3.5), one for each decision that takes effect:<br>• rule 1, registry re-entry: an `lqReg` entry with q ≤ 10·u enters `lqPool` (inserted, or merged with a field change);<br>• rule 2, park re-entry: an `imPark` zone with q ≤ 10·u moves to `lqPool`;<br>• rule 3, ejection: an `lqPool` object with q > 15·u leaves the pool (state 13, `imPark` or removal, DOL §3.4).<br>A test that changes nothing pushes no record: an entrant refused by the full-pool rule (R-4) or by the dead-keys ring, and a re-merge that changes no field (R-4).<br>• **Fields:** the decided object's own key (kind, keyTk, formT; for a registry re-entry, the entry's key, also when it merges into another object), the rule code, q = abs(P − C_t) in price units, with P the price the rule reads, and u = the engine's `atrE` on t.<br>• **Cap:** M ≥ 16 slots per bar (the S9 probe uses 16), plus the count m of all decisions on t. m > M is an overflow: no decision on t counts as recorded.<br>• **Ran flags** of t: `reRan`, the registry re-entry pass ran (τ mod 5 = 0, or an entry was pushed on t); `ejRan`, the ejection pass ran (every engine bar; park re-entry runs on the same bars).<br>• No other decision is recorded, so R-67's "other decisions" stay unadmitted.<br>**Units:** ATR14, ATR200 (na until its first value) and `atrE`, on every bar.<br>**Window [wT0, wT1)**, added to `Liq` and to the registry `Ext` (§6.1). It is set at creation with the key, copied on re-entry, and never changed by a merge, an outer print or a crop. For every kind below, wT0 is DOL §3.2's formT. It is never taken from the first chart bar a run saw:<br>• **NR7 range edge** (T6): wT0 = `time` of chart bar t0 − 9 (t0 = the NR7 bar that starts the box, R-80); wT1 = `time_close` of the emission (freeze) bar.<br>• **STF or HTF pivot** (T2): wT0 = the open time of the row bar i that holds the pivot; wT1 = the open time of row bar i + 1. Both are row-bar open times from the request (R1/R2), never formT + tfSec (a calendar month is not 2,628,003 s). The built Pine still uses formT + tfSec; S20 fixes it (R-97).<br>• **HTF FVG** (T10): wT0 = the open time of the middle candle; wT1 = the open time of the third candle (the built Pine uses the arrival bar's close; S20 fixes it, R-97). R-11's anchor scan still starts at `confT`.<br>• **PD, PW, PM** (T3): wT0 = the completed period's open, R4-R6 `time[1]` (on a chart at or above the period, the chart's `time[1]`); wT1 = the `time` of the arrival bar, the new period's first chart bar.<br>• **Session** (T4: Asia, London, NY AM, NY PM, Custom): wT0 = the instance's start instant S in its home IANA zone (09:00 Asia/Tokyo, 07:00 Europe/London, 09:30 and 13:30 America/New_York; Custom: its input); wT1 = the instance's end E.<br>• **OR15/OR30** (T5): wT0 = 09:30 America/New_York; wT1 = 09:45 or 10:00.<br>A time x lies in the window when wT0 ≤ x < wT1 (R-11's same print).<br>**Window start wS** (R-67), frozen at creation from the creating source, like the key:<br>• chart swing (T1): the open time of chart bar i − 5, with i the pivot bar (p = 5);<br>• chart FVG (T9): the open time of chart bar t − 2, the first candle;<br>• every windowed kind above: wS = wT0. A session's S need not be a bar open, but T0 always is, so wS < T0 reads the same as with the open of the bar that contains S;<br>• OB, breaker and opening gap (OFF, outside parity scope, R-11): no wS, so never P. | The definitions are the ones the S9 T5 ruling check used and measured (near set up to 16 on ES 5m and 22 on NQ 1h, both sides together; records up to 14 and 13 per bar), written down so that SUT-R can export the same fields natively.<br>**wT0 = formT:** DOL §3.2 already defines formT as the window start, and both come from the source's own data. The harness keeps the HTF history before a later start (`run_pinets.mjs --skip`), so an HTF or registry level depends on the start only through its window on the chart (arrival, the anchor scan, a session or period cut by the start), and wT0 bounds that. Taking the first chart bar a run saw would make every window cut by the start look post-start, which is the very case P exists for.<br>**Records are effectual decisions:** one record per evaluated object (up to 40 per bar) would overflow M on every bar.<br>No pre-registered definition changes: DEV-50 already reads `wT0`, and DEV-52's presence match is unchanged. | M04, M17 (probe hooks and exports only; no output changes); §6.1 (`wT0`, `wT1`); S9 probe, S10, S14, S20; R-3, R-11, R-67 (cites this row), R-97 (the Pine's windows); VP P6-S1, VP-R3, AC-5 (DEV-50, DEV-52; no change); SUT-R start-point export (`notes/followups.md` §4 item 2) |
| R-94 | S10 gate B6 (STEP_LOG "S10 step writer notes", 2026-12-11): R-24 and R-61 require DS ▲ / ▼ to be identical from later bar 1,349 on RESEARCH charts. On ES 5m at skip 1,000, DS differs on 485-517 later bars at or after 1,349 (the last at 2,796), in both modes. NQ 1h (NONE) passes. With T held equal, the brute force leaves 0 differences, so lvr's ATR100 residue is inside R-61's bound. The cause is T₋: a pre-start level (the NY PM low 6,853.50 formed 2026-01-21, R-69's example) exists only in the full run, so T₋ differs on 47-53 warm later bars (the last at 2,302), and R-67 attributes those disagreements as P ("Target ▼ price [L1]": 87, W 13, P 74, 0 unattributed). The ring holds η* of both sides (§8.4), so each such slot moves DS ▲ and DS ▼ for up to 500 bars. R-68 leaves the ring plots to R-24 and R-61, and neither has attribution. May DS take T's attribution through the ring, and how is that checked? | **Ring class (gated): DS takes T's R-67 verdict through the ring, and an exact counterfactual proves it.** This is the writer's option (a), tightened. Option (b), a tail-only class as in R-31, is rejected. S10 is not split.<br>**Terms.** One pair is a full run F and a later run L; j and u are later-run bars. The bound b is 513 + 500 = 1,013 on NONE charts, and 1,349 on RESEARCH charts with skip ≥ 1,000 (R-24, R-61).<br>• **Slot** (u, σ): the η*_σ,u that a run exports (§8.4; at S10, "PARITY S10 logitUp / logitDn [K3·L4]"). It is present when u ≥ 513 by the run's own count, u is an engine bar, and side σ has T. For j ≥ 1,012, every slot in the ring of j is warm in both runs.<br>• **Σ, the substituted slots:** every (u, σ) with u ≥ 513 on which "Target σ price [L1]" disagrees between the runs (the harness comparison; na equals na only) **and** R-67 attributes that disagreement (P, U or S; W ends at j = 13). A key that differs at an equal price is not in Σ, because η* reads the price, not the key.<br>• **T held equal (the hybrid ring):** each slot in Σ takes F's exported η* and F's presence (an na is an empty slot). Every other slot keeps L's. The values are copied from the exports, never recomputed.<br>**Clauses** (each is gated on every pair):<br>• **C1 ring parity:** on every bar of each run, the exported DS ▲ / ▼ equals the brute force over that run's own exported η*: one slot per `bar_index` in [t − 499, t], warm from 513, "DS —" below 100 values, rounded half up (R-18). 0 mismatches are allowed.<br>• **C2 η\* parity:** each run's exported η* equals ref_s10_prior's formula at that run's own d of T. lvr is recomputed from OHLC from that run's own first bar; it is never read from the export. Nor is the prior cell's static clause: it is a declared run input (R-100).<br>• **C3 T verdict:** R-67's verdict on "Target ▲ price [L1]" and "Target ▼ price [L1]" passes for the pair (the tail, the 2·H rule on unattributed bars, and the 2% cap).<br>• **C4 counterfactual identity:** on **every** later bar j ≥ b, the brute force over the hybrid ring equals F's exported DS ▲ and DS ▼. It uses the whole ring of j, both sides, and side σ's hybrid η*_σ,j as the ranked value. The comparison is exact, because DS is an integer and every operand is a copied export. The count mode is B2's (raw on PineTS). A raw / nine-digit split (R-72) is reported as class (c) and never attributes; in C1 and C4 it cannot arise, because the ranked value is always in the ring (R-101).<br>**Verdict:** the pair passes if and only if C1-C4 hold. Every DS difference at j ≥ b is then attributed, and the ring [j − 499, j] holds a Σ slot. So the last attributed bar is at most the last Σ slot + 499, and the evaluator asserts this. That follows from C1 and C4, so the assert is a checker sentinel, and PC-DS5 is named for C1 (see R-105). C1 also gates η* presence against the target, and b is derived, never passed (see R-104). If any clause fails, T5 fails, and nothing on that pair is attributed (fail-closed). A difference before b is reported, as before.<br>**Cap:** DS has none of its own; the cause carries R-67's 2% cap (C3). Reported: Σ per side, the last Σ slot, the attributed DS bars per side with their share of the compared bars, and the last attributed bar.<br>**Scope:** general, not RESEARCH-only. On NQ 1h at skip 250 (NONE), the target disagreements end at later bar 55, before the warm-up. So Σ is empty, and the rule is R-24's strict identity from bar 1,013: 0 differences, Σ 0, attributed 0.<br>**S10 runs:** NQ 1h at skip 250, and ES 5m at skips 1,000 and the prime 1,009, each in BALANCED and FAST.<br>**Planted controls** come first, and each is a scratch copy. They run on the whole NQ 1h and ES 5m files and on no other dataset (see R-102). Each must be detected, by the clause named, while its twin passes on the same file and skip. A control is detected when the pair fails, or when it leaves an unattributed DS difference at j ≥ b on a bar where its twin has none. If a control passes, or never changes DS or η* from its twin at j ≥ b, the step stops for the architect. The rule is not widened.<br>• PC-DS1 (ring order): the sorted mirror inserts at `array.binary_search_leftmost` (C1).<br>• PC-DS2 (rank): the count drops the equality fix (C1).<br>• PC-DS3 (window): the ring keeps `bar_index` ∈ [t − 500, t] (C1).<br>• PC-DS4 (seed): lvr's ATR100 is `ta.rma(ta.tr(true), 1000)`, whose residue decays as 0.999ⁿ (C4). It runs on ES 5m only, because NQ 1h does not read lvr.<br>• PC-DS5 (no target in the ring): no push on engine bars with `bar_index % 7 == 0`. It must be detected on a bar whose ring holds no Σ slot.<br>• PC-DS6 (unattributed target): BALANCED's challenger count advances only when `bar_index % 7 != 0` (C4, through target slots that R-67 leaves unattributed).<br>**ETA50 and first touch:** they have no ring, so nothing is carried.<br>• ETA50 of side σ on j takes the verdict of "Target σ price [L1]" where that plot disagrees on j. Otherwise it takes the verdict of "Dist σ ATR [L2]" (R-68). Otherwise it must be identical (its code, exactly; R-63), and a breach fails even inside 2·H (R-99).<br>• First touch exists on the last bar only. It takes the verdicts of both targets and both distances there; no first-touch field is compared (R-98).<br>**Milestones and Phase 6:** the same class binds the S14 and S20 milestone gates, P6-S1, VP-R3 and AC-5 (VALIDATION_PLAN DEV-53; the binding pairs and K4: R-95).<br>• DS is identical on the last 1,000 bars, except bars attributed here. Those are reported as W9's pool-driven differences.<br>• When S20 removes the PARITY S10 plots, the T5 probe exports η*₊, η*₋, the engine-bar flag and ETA50 per side, under R-96's titles. SUT-R exports them natively.<br>**Disclosure** (R-69's owners: S17's Detailed panel and DS tooltip; S20's USER_GUIDE and APEX_DATA_LIMITATIONS §6.1): "Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1]." | **A DS difference here is a consequence of T, not a new cause.** DS is a rank over η* (§8.4), and η* reads only T's price, the close, ATR14 and lvr. So a difference comes from T (R-67's domain), from the seed residue (bounded by R-24 and R-61), or from a ring or η* defect.<br>• C1 and C2 tie each run's DS to its own exports, and C3 takes T's verdict.<br>• C4 removes exactly the attributed T slots and requires the residue alone to leave DS identical from b. That is R-24 and R-61's own bound, now tested on the real stream instead of a surrogate.<br>• Each attributed bar is thus proven to be caused by attributed T slots, and nothing else is excused. This is R-68's "X takes the target's verdict", carried through the ring. The writer's diagnostic already gives 0 / 0 differences with T held equal.<br>**Not (b):** a tail-only class drops the bound. A seed residue that outlives bar 1,349 (PC-DS4), or a start-dependent push (PC-DS5), can converge before the last 1,000 bars and pass.<br>**Not a code change:**<br>• Per-side rings would still carry a T₋ difference on DS ▼ for 500 bars, and they would change what §8.4's rank means.<br>• R-67 and R-69 rejected an age cap.<br>• No Pine change makes DS identical while T₋ legitimately differs until bar 2,302.<br>**No split:** the failure is a rule conflict, not an S10 code defect, and S10b would meet the same rule. The split stays the fallback for a code defect found under this rule.<br>**Not fitted to ES 5m:**<br>• No number is new. b, the skips and the 500 bars come from R-24, R-61 and §8.4, and the cause and its cap from R-67.<br>• The check is exact, and the prime skip 1,009 is added before it is run.<br>• A DS share cap set now would be fitted to ES 5m's 3.6-3.8%.<br>**W9** already sets pool-driven DS differences apart ("unless their candidate pools differ"; RT_pine, before the freeze). This row makes that split mechanical. | M17 (no code change); S10 (B6: `t5/t5_eval.py`, `behavioural/S10.sh`, `t5/mk_controls.py`), S14, S20; §8.4; §23.2 W9; R-24, R-61, R-68 (cite this row); R-95…R-105 (complete it); VP P6-S1, VP-R3, AC-5 (DEV-53); SUT-R start-point check; S17, S20 (disclosure) |
| R-95 | SUT-R round-2 critic, issue 1: R-67's SUT-R offset 20,000 cannot run on ES 5m (16,786 bars) or NQL 1h (17,488 bars). At 5,000 and 5,003 those files meet W_cal + H + 513 = 10,573, but DEV-48's "K4 gate on" identity needs 2·W_cal + H + 513 = 20,573 bars before the 1,000-bar tail, so the checker ends those pairs INCOMPLETE. Only BTC 1h from 2017 (86,469 bars) runs every offset with K4, and no SUT-P file reaches the K4 length. Which offsets bind on which dataset, and what does K4 NOT RUN do to a verdict? | **Binding is a length test, fixed before any P6-S1 run** (VALIDATION_PLAN DEV-54). On a file of N chart bars, the pair (full run, later start d):<br>• **binds** iff N − d ≥ W_cal + H + 513 (10,573 at H = 60, W_cal = 10,000; the frozen P6-S1 length), with the 1,000-bar tail inside it;<br>• **binds K4** iff N − d ≥ 2·W_cal + H + 513 + 1,000 = 21,573 (DEV-48);<br>• a pair that does not bind is **not applicable**: it is listed with N and d, never run as a result, and never counted. R-67's tail and cap are read only on binding pairs (in Phase 5, only on the whole milestone files: see R-103).<br>**Binding table** (later-run bars N − d in brackets):<br>• SUT-R, ES 5m (16,786): 5,000 (11,786) and 5,003 (11,783) bind, K4 NOT RUN; 20,000 is not applicable.<br>• SUT-R, NQL 1h (17,488): 5,000 (12,488) and 5,003 (12,485) bind, K4 NOT RUN; 20,000 is not applicable.<br>• SUT-R, BTC 1h from 2017 (86,469): 5,000 (81,469), 5,003 (81,466) and 20,000 (66,469) bind, and **K4 binds on all three**.<br>• SUT-P, skips 250, 1,000 and 1,009: ES 5m (16,536 / 15,786 / 15,777), NQL 1h (17,238 / 16,488 / 16,479) and BTC 1h last 20,000 (19,750 / 19,000 / 18,991) all bind; K4 is NOT RUN on every one.<br>**Pair verdict:** FAIL if a gated item fails; else INCOMPLETE if the pair's own length or tail precondition or an input is missing; else PASS where K4 ran and passed, and **PASS (K4 NOT RUN)** where K4 does not bind. That status has its own exit code (never 0 or 3) and reports K4's agreement share and last differing bar (DEV-48).<br>**P6-S1, VP-R3 and AC-5 pass** iff every binding pair of both SUTs passes its gated items **and** the K4 identity passes on the three SUT-R BTC 1h pairs. If any of the three is missing, not run or failed, P6-S1 does not pass (fail-closed). SUT-P's own K4 identity stays NOT RUN and is reported; P6-S1's K4 clause is carried by SUT-R's BTC 1h pairs together with AC-3's per-bar parity of `k4On` (VP-C3, M21), and the report says so.<br>**Tools follow-up:** the checker's K4 status and exit code, and the tools README procedure step 2 ("those pairs end INCOMPLETE"). | The frozen text names the offsets without testing the lengths: 20,000 ≥ N on ES 5m and NQL 1h, so those runs never existed and no result is dropped. DEV-48 says K4 NOT RUN is "never counted as passed"; it does not void the rest of the pair. Reading it as INCOMPLETE would make P6-S1 unpassable on every SUT-P file. Counting it as passed would leave K4 untested everywhere. Requiring it where it binds (BTC 1h, three offsets) keeps it tested and fail-closed.<br>**No new number:** 10,573 is the frozen length, 2·W_cal + H + 513 is DEV-48's, the offsets are R-67's and DEV-50's, and N is the row count of the D2-D4 files (ES_5m 16,786; NQL_1h 17,488; BTC_1h 86,469 from 2017-01-01, VP §2.1 D4).<br>**Rejected:** a substitute SUT-R offset for ES 5m and NQL 1h, or a longer SUT-P window on BTC 1h. Each would be a number chosen now. | VP P6-S1, VP-R3, AC-5 (DEV-54); DEV-48; R-39, R-67, R-94 (cite this row); SUT-R start-point runs; `phase6/tools/start_point_check.py` and its README (follow-up) |
| R-96 | Issue 2 (tools README CR-4): the S20 probe (`apex_probe.pine`, `contracts/apex.json`) must export η*₊, η*₋, the engine flag and ETA50 per side under titles the checker reads (`etaStarUp`, `etaStarDn`, `engine`, `eta50Up`, `eta50Dn`, or a `--title-map`), and R-93's tuples flattened as the tools README "Probe export contract" says. Is that the S20 contract? | **Confirmed. It is the S20 probe contract.** When S20 removes the PARITY S10 plots (R-94), the T5 probe exports, under exactly these plot titles (no `--title-map` for the probe; `contracts/apex.json` lists them):<br>• `etaStarUp`, `etaStarDn` (η* of the engine bar, §8.4), `engine` (the engine-bar flag), `eta50Up`, `eta50Dn` (R-63's code);<br>• R-93's selection inputs, near sets and decision records, flattened under the README contract's names (`r67TUp.kind` … `r67Dec.<k>.u`), with the counts (`r67NearNUp`, `r67NearNDn`, `r67DecN`), the overflow flags (`r67NearOvfUp`, `r67NearOvfDn`, `r67DecOvf`) and the ran flags (`r67ReRan`, `r67EjRan`);<br>• the units ATR14, ATR200 and `atrE` (R-67);<br>• **no `priorCell`** (R-100).<br>This probe file runs on PineTS only. VP §1.3's ≤ 31-plot condition applies only if the probed file is compiled on TradingView, and this one never is. The shipped script's 33 plots are unchanged.<br>Without these fields, `--ring on` and R-67's P and U clauses are an input error on SUT-P (fail-closed). | R-67's Probe bullet, R-93 and R-94's Milestones bullet name the fields but not the titles. Fixed titles remove a per-run mapping that could silently map a wrong plot. SUT-R exports the same fields natively (`sutr_engine.R67_*_FIELDS`, whose order a tools test asserts against the reader). | M04, M17 (probe only); S20 (BUILD_PLAN card cites this row); `contracts/apex.json`; R-67, R-93, R-94 (cite this row); tools README CR-4 |
| R-97 | Issue 3: R-93 sets the same-print window [wT0, wT1) of STF and HTF pivots and of HTF FVGs from row-bar open times. Does the built Pine follow it, and if not, what must the build change and in which step? (Read-only check of `apex/APEX_ULTIMATE.pine`, 2026-12-11.) | **It does not. The Pine changes at S20.**<br>**Findings** (line numbers as of 2026-12-11):<br>• STF and HTF pivots (`f_pushExt`, lines 4873-4882) set wT1 = formT + tfSec (`stfPvHT + sSecR * 1000`, `htfPvHT + hSecR * 1000`), which R-93 forbids.<br>• HTF FVG (`f_insZone`, line 4855) sets wT0 = `htfFT`, the middle candle's open (correct), but wT1 = `tcB`, the arrival chart bar's close, not the third candle's open.<br>• PD, PW and PM (`time`), sessions (E) and NR7 (`tcB` of the freeze bar) follow R-93.<br>• The only reader is the same-print test of `f_mergeInto` (line 3505), which sets `eqCount`, RC_EQ and the "EQx N" text.<br>**Build change (S20):**<br>• `f_structure` also holds `time[len - 1]` (the open of row bar i + 1) when a pivot fires, held and [1]-shifted like `pivHT` / `pivLT`, and returns it for each side. That adds 2 tuple elements to each request that calls it (R1, R2 and R3 through the shared `f_ctxS`), so the §16.1 total goes from 60 to at most 66 of 127 (R-29), and the element ledgers are re-counted. The pivot pushes pass it as wT1.<br>• wT1 is never formed from formT + tfSec, and never from a chart-side history of row opens, which would depend on the chart's first bar.<br>• HTF FVG: wT1 = R1's trailing `time[1]` on the arrival bar, which is the third candle's open.<br>**Expected effect, checked by the step:**<br>• The FVG change alters no output, because FVG zones are not a merge class in `f_mClass`, so their wT1 is never read.<br>• The pivot change can alter `eqCount`, RC_EQ and "EQx" labels only on bars whose row bar's next open is not formT + tfSec (calendar months, DST days, buckets cut by a session break).<br>• S20 lists every changed bar on its datasets with that cause; any other change is a defect.<br>**Until it is fixed**, the deviation is a class (a) SUT-P defect against SUT-R (`sutr_liquidity.row_open_after`), not class (d): R-93 is unambiguous. It must be gone before AC-3 is read. | R-93 takes the window from the source's own data, so that it depends neither on a bar's length nor on the chart's start. formT + tfSec is wrong for every row bar whose next open is not tfSec later.<br>**Why S20:** it owns every module and closes the built-step items (S3-S9). The deviation does not depend on the start (both runs of a T5 pair compute it alike), so the S11-S19 milestones are unaffected.<br>**No new number:** the change uses only times the requests already compute. | M04, M13 (`f_structure`, the R1-R3 tuples); S20 (BUILD_PLAN card cites this row); §16.1 element ledger; R-11, R-93 (cite this row); VP §1.2 class (a); AC-3 |
| R-98 | Issue 4: SUT-R does not export first touch. Must P6-S1 compare a first-touch field? | **No. Neither system exports or compares one for P6-S1.**<br>• First touch (`f_raceH`, R-19) is a pure function of (d↑, d↓, H). It is computed on the last confirmed engine bar only, and only when Detailed or Debug is on (§4.2 E10), so a start-point series has at most one bar, and none under default inputs.<br>• Its P6-S1 verdict is derived, as DEV-53 says: it passes iff "Target ▲ / ▼ price [L1]" and "Dist ▲ / ▼ ATR [L2]" pass on that bar.<br>• R-96 adds no first-touch plot.<br>• Its formula is tested elsewhere: S10's unit assert Π(1, 2; 20) = 0.659 ± 0.002, and VP-D12 reports its calibration.<br>**Optional tools follow-up:** the checker prints the derived `firstTouch` line, with no new gate. | A one-bar series cannot carry the 98% tail or the 2·H rule. A pure function of verdict-carrying inputs adds no start-point channel of its own. | M17 (no change); VP P6-S1 (DEV-53, no change; DEV-54 records the confirmation); R-19, R-94 (cite this row) |
| R-99 | Issue 5: the tools reading SP-31 gates ETA50's "otherwise identical" clause (R-94). A disagreement on a bar where neither Target σ nor Dist σ disagrees is an identity breach, and it fails the series even inside 2·H. Confirm or correct. | **Confirmed.**<br>• ETA50 is g(d) = min{H′ ∈ {5, 10, 20, 40, 60, 80, 100, 120} : p₀(d, H′) ≥ 0.5}, else 999 (R-63), with d = abs(P − C)/ATR14, the same d as "Dist σ ATR [L2]" (§8.5, R-68).<br>• Where Target σ and Dist σ agree on a bar, no history channel is left, so a difference there is a defect, not convergence.<br>• The 2·H allowance exists for history convergence and never applies to a breach. A breach fails the series wherever it falls, also before 2·H.<br>• A straddle of p₀'s 0.5 crossing d½(H′) = 0.42156·√H′ (R-37) inside the distance's comparison tolerance is also a breach. No exception is made in advance. The report shows both runs' d and the crossing, and only an architect ruling on that evidence can class it. | R-94 and DEV-53 write "otherwise it must be identical", which is a gated identity, not a series rule. A straddle needs d within the distance tolerance of one of eight crossings on the same bar. An exception written now would cover a case nobody has seen, and a defect in g could use it. | M17 (no change); VP P6-S1 (DEV-53, no change; DEV-54 records the confirmation); R-19, R-94 (cite this row); tools README SP-31 |
| R-100 | Issue 6: R-94's C2 needs the prior cell's static clause (§8.2: RESEARCH iff the asset class is EQIDX or ENERGY, the chart TF is ≤ 900 s and H = 60). The checker takes it from `--prior-static`, else `meta.priorStatic`, else any exported `priorCell` = 1. Should the SUT-P probe export `priorCell`? | **No. The static clause is a declared run input, never an export of the system under test.**<br>• The Phase 6 runner derives it from the dataset's declared symbol information, the chart TF and H, and passes it as `--prior-static`. The asset class follows §8.2 and R-22: the root counts only when `syminfo.type == "futures"`, and crypto is CRYPTO. The derivation is `ref_s10_prior.prior_cell_static`, as Phase 5's C2 already does it.<br>• On the P6-S1 datasets: ES 5m RESEARCH, NQL 1h NONE, BTC 1h NONE.<br>• An unknown symbol or class is an input error (fail-closed).<br>• Neither `priorCell` nor a `meta` field written by the engine is a source. An exported per-bar cell is a cross-check only: it must equal the static clause ∧ lvr valid, with lvr recomputed from OHLC (R-22), and C2 fails otherwise.<br>• The SUT-P probe exports no `priorCell` (R-96). A wrong cell already fails C2, because RESEARCH and NONE give different η* at the same d where lvr is valid.<br>**Tools follow-up:** `_prior_static` drops its `meta.priorStatic` and `priorCell` fallbacks. | Reading the clause from the engine's own export is circular. An engine that never sets RESEARCH on ES 5m would make the checker read NONE and pass C2 on the wrong cell. Phase 5's C2 (`ref_s10_prior.py check --params`) already takes the clause from the harness preset, TF and H. The derivation is offline and needs no new export and no number. | M17 (no code change); S20 probe (no `priorCell`; BUILD_PLAN card); VP P6-S1 C2 (DEV-54); R-22, R-94 (cite this row); `start_point_check.py` `_prior_static` (follow-up) |
| R-101 | Issue 7: the tools reading SP-34 says that DOL §9's tv9_fix count differs from raw only when the ranked value is not in the ring. Should R-94 state it? | **Yes. R-94's C1 and C4 read with this identity.**<br>• With the ranked value v present in the ring, the rightmost search lands on v's last copy, and the equality fix compares v with itself, so tv9_fix = raw.<br>• In C1 the own slot is present by definition (DS is computed only then). In C4, side σ's hybrid η*_σ,j is the value in slot (j, σ). So a raw / nine-digit split cannot arise in C1 or C4, and no DS ▲ / ▼ difference there is ever class (c) through the count.<br>• The checker's `raw_tv9_split` must be 0. A non-zero value is a checker defect, and it fails the run.<br>• A presence difference is not a split: it shows as "DS —" in one run and a value in the other, and C4 judges it.<br>• The count form still matters for a value that is not in the ring (the Detailed top-N candidates), which P6-S1 does not compare.<br>**Tools follow-up:** SP-34's "can arise only from a slot whose presence differs" is corrected, and `raw_tv9_split` becomes a sentinel. | The argument above is the proof. A scratch check (2026-12-11, not committed) confirms the implementation: `ref_s10_prior.count_le` on 200,000 random rings with planted nine-digit near ties gave raw ≠ tv9_fix on 0 rings with v present, and on 17,375 of 30,277 rings with v absent. Stating the identity removes a class (c) path that could otherwise excuse a ring defect. | M17 (no change); VP P6-S1 C1, C4 (DEV-53, no change; DEV-54 records the confirmation); R-72, R-94 (cite this row); tools README SP-34 |
| R-102 | S10 re-review, issue A (a dataset chosen after a result). R-94's work list (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)", item 3) runs the DS controls on ES 5m "(the full file or its first 4,000 bars)". An interrupted fixer attempt ran the 4,000-bar option first. There the unmodified copy fails C3 on "Target ▼ price [L1]": at skip 1,000, tail 96.9% (< 98%) and cap 2.4774% (74 / 2,987 compared bars), the last disagreement at later bar 2,302; at skip 1,009, cap 2.1827% (65 / 2,978), the last at 2,293. C1 and C4 have 0 mismatches there, and every control is detected. R-94's first stop condition ("the unmodified copy fails C1-C4 on any pair": record and return to the architect) was met. The successful fixer used the full file, the other listed option, and disclosed the 4,000-bar failure (STEP_LOG "S10 fix · 2026-12-11"; the `t5/mk_controls.py` docstring), but did not address the stop condition. Is the S10 result valid, and what happens to the option? | **Ratified after the fact; the 4,000-bar option is struck; the irregularity stays on the record.**<br>• **Valid in substance.** DEV-50 (R-67) defines the cap "on the full files" and requires the controls' FAIL and the unmodified PASS "on the full milestone files". On a 4,000-bar cut, C3's tail and cap are not readings the rule defines. Under R-103 they are NOT APPLICABLE there, so the cut's C3 result is no result: neither a FAIL nor a PASS of the unmodified copy. Listing the cut in R-94 was the architect's error, because it offered a dataset on which a gated clause is not read.<br>• **Nothing applicable was dropped.** On the 4,000-bar runs C1 and C4 have 0 mismatches, Σ ▼ is 53 with the last slot at 2,302, no target slot is unattributed, and every control is detected by its named clause, as on the full file. The full file was listed before any run, and no skip, bound or cap was added.<br>• **Irregular in procedure.** The stop condition was met as written, so the step should have stopped and returned. The switch is ratified only because the reading it stopped on is not applicable. It is not a precedent.<br>• **Process rule, from now on:**<br>&nbsp;&nbsp;(1) the options a ruling lists are alternatives fixed in advance, not fallbacks. The first option a stage runs fixes its dataset, and a stop condition met on it stops the step, even where another listed option remains;<br>&nbsp;&nbsp;(2) a ruling lists only datasets on which every clause it gates is defined.<br>• **Struck:** item 3's "the full file or its first 4,000 bars". PC-DS1…PC-DS6, their twins and the unmodified copy run in BALANCED, with the probe, on the whole `NQ_1h.csv.gz` (skips 0 and 250) and the whole `ES_5m.csv.gz` (skips 0, 1,000 and 1,009). These are the files the milestone gate names, and their SHA-256 is recorded. The docstring's mention of the cut is superseded (no edit here).<br>• **S14 and S20:** "the planted controls re-run first" (R-67's PC-1…PC-HD8 and R-94's PC-DS1…PC-DS6) runs on those two whole files and on no other dataset. The S14 and S20 cards name them. | R-67's cap is a share of the run, and DEV-50 had already fixed where it is read. A control stage on a cut can only fail or pass the unmodified copy on a reading the rule never defined. Ratifying the result that the existing rule requires, and striking the option that should not have been offered, removes the fork without choosing between results: on every clause defined on both datasets, the two agree. The re-reviewer reproduced every number (C1, C3, C4, Σ and the controls). | S10 (record only; no re-run); R-94 (cites this row; its STEP_LOG item 3 is corrected); S14, S20 (BUILD_PLAN cards); `t5/mk_controls.py` docstring (superseded); VP DEV-55 |
| R-103 | Issue B: R-67's tail (≥ 98% agreement over the last 1,000 bars) and cap (non-W attributed bars ≤ 2% of the compared bars) are shares of the run. The number and position of legitimate P disagreements are set by the chart's history, not by the run length: a pre-start level lives until it is traded (DOL §3.4, §5.1). So a later run shorter than a break-even length fails C3 on a correct engine. R-67's own evidence used 3,400-bar scratch runs, and R-94 offered a 3,000-bar later run. Should Phase 5 add a minimum later-run length wherever R-67 is read, as R-95 does for SUT-R, or restrict R-67's readings to the full milestone files? | **No minimum length. In Phase 5, R-67's tail and cap are read only on the full milestone files. Elsewhere they are NOT APPLICABLE, and NOT APPLICABLE never passes.**<br>• **Where they are read.** A pair (F, L) reads R-67's tail and cap, and every class that carries them (R-68's seed-law class, R-94's C3, DEV-49's markers through their target), only when:<br>&nbsp;&nbsp;– F reads the whole milestone file the gate names (`NQ_1h.csv.gz` or `ES_5m.csv.gz`): F's bar count equals the file's row count, and the file's SHA-256 is recorded;<br>&nbsp;&nbsp;– L is F's suffix at a declared skip.<br>This is DEV-50's "on the full files", now stated for the tail too and for every Phase 5 reading: S10's B6 pairs and B6c, and the S14 and S20 milestones with their control stages. Phase 6 is unchanged: R-67 is read on R-95's binding pairs (N − d ≥ 10,573 on the declared D2-D4 files).<br>• **NOT APPLICABLE.** On any other pair (a prefix or cut of a file, a scratch run, a file no gate names), the tail and the cap are computed and reported, with the break-evens below, and read NOT APPLICABLE.<br>&nbsp;&nbsp;– Such a pair can still FAIL by any other clause: C1, C2, C4, the 2·H rule on unattributed bars, or an unattributed disagreement.<br>&nbsp;&nbsp;– It never PASSES. It cannot be a passing twin or the unmodified copy's PASS, a control stage cannot be read on it, and no gate reads it as a result.<br>• **Fail-closed on the full files.** Where a full file is shorter than a plot's break-even, C3 fails on that pair, even for a correct engine. That stops the step for the architect. The file, the skip, the cap and the tail are never changed to make it pass.<br>• **The cap stays exercised.** Every S14 and S20 milestone pair and every control-stage pair is on a full file. On ES 5m at skips 1,000 and 1,009 the cap reads a non-zero numerator: "Target ▼ price [L1]" has 74 / 65 non-W bars (0.47% / 0.41% of 15,773 / 15,764), and "DOL Price" 56 / 48. P6-S1's binding pairs read it at ≥ 10,573 later bars, which allows ⌊0.02 × 10,560⌋ = 211 non-W bars.<br>• **Reported beside every R-67 reading** (not gated): per plot and pair, the non-W count, the later run's length n_L and both break-evens:<br>&nbsp;&nbsp;– cap: n_L ≥ ⌈nonW / 0.02⌉ + 13;<br>&nbsp;&nbsp;– tail: at most 20 disagreements in the last 1,000 bars, so n_L ≥ 1,000 + (the later bar after the 21st-latest disagreement).<br>• **Tools follow-up (S12):** `t5/t5_eval.py` (`pair`, `milestone`, `dscontrols`) takes the declared data file and compares F's bar count with its row count. On a cut it returns NOT APPLICABLE for the tail and the cap, under an exit status of its own (never PASS's), and prints the break-evens. | **The break-evens, re-derived** from the re-reviewer's 4,000-bar ring outputs. The full-file runs have the same disagreement bars (STEP_LOG S10 fix; checked here on the full file at skip 1,009).<br>• "Target ▼ price [L1]", skip 1,000: nonW 74, so the cap needs n_L ≥ 74/0.02 + 13 = 3,713. The 21st-latest disagreement is at later bar 2,276, so the tail needs n_L ≥ 3,277. The cut gives 3,000.<br>• Skip 1,009: nonW 65 → 3,263; tail 3,268. The cut gives 2,991.<br>• "DOL Price": nonW 56 → 2,813, tail 2,370 (skip 1,000); 48 → 2,413, tail 2,361 (skip 1,009).<br>These match the re-reviewer's figures.<br>**Why no length.** The non-W count and the episode positions are properties of the chart's history, and there is no age cap (R-67 and R-69 rejected one). For any fixed length L, a chart whose P episodes hold more than 0.02·(L − 13) bars defeats it.<br>• A length taken from the rule's own constants guarantees nothing: 0.02·(n − 13) ≥ 20 gives n ≥ 1,013, which every tail run already meets.<br>• A length that clears ES 5m (≥ 3,713) would be fitted to ES 5m's 74 bars.<br>• P6-S1's 10,573 exists for W_cal, not for the cap, and it would remove NQ 1h (6,271 bars) from every Phase 5 milestone.<br>**Why the full files.** The fork came from a dataset chosen after a result (R-102). The full files are fixed before any run, so no choice is left, and they hold all the history the gate has. DEV-50 already names them for the cap; this row adds the tail, the carrying classes and NOT APPLICABLE.<br>**Not a relaxation.** A reading is removed only where DEV-50 never defined it, and NOT APPLICABLE cannot pass. R-67's own 3,400-bar runs and S10's 4,000-bar runs stay design evidence: their control outcomes rest on unattributed disagreements, not on the tail or the cap, and they bind nothing. | R-67, R-94 (C3), R-95 (cite this row); R-68 and DEV-49's markers (carry it); S12 (tools), S14, S20 (BUILD_PLAN cards); `t5/t5_eval.py`; VP DEV-55 |
| R-104 | Issue C (1)-(3), hardening of the ring class: (1) `t5_eval.ring_eval` takes b from its caller (`--ring-from`); (2) nothing checks η* presence against target presence, although Σ is built from the target plot and the ring from η*; (3) `behavioural/S10.sh` (line 359) prints "last attributed bar ≤ last Σ slot + 499" with no class. | **All three are adopted, as tools work owned by S12 (no `.pine` change).**<br>• **(1) b is derived, never passed.** The ring class derives b from the pair's declared prior-cell static clause (R-100: `ref_s10_prior.prior_cell_static` on the declared symbol, TF and H) and its skip:<br>&nbsp;&nbsp;– NONE: b = 1,013 at any skip;<br>&nbsp;&nbsp;– RESEARCH: b = 1,349, only with skip ≥ 1,000 and on a file whose R-61 bound is stated (ES 5m).<br>A RESEARCH pair with skip < 1,000, or on a file with no stated bound, is refused as an input error (never PASS; R-61). A `--ring-from` that is given must equal the derived b, or it is an input error.<br>• **(2) A presence check, gated inside C1.** On every warm engine bar of each run (u ≥ 513 by the run's own count, engine flag set), for each side σ, η*_σ,u is present if and only if "Target σ price [L1]" is not na. Any bar with η* and no target, or a target and no η*, fails the pair, and the bars are reported. Measured on S10's unmodified runs (the re-review's scratch runs, both sides): 0 / 0 on NQ 1h at skips 0 and 250 and on the full ES 5m file at skips 0 and 1,009 (5,758, 5,508, 16,273 and 15,264 warm engine bars).<br>• **(3)** The printed "last attributed bar ≤ last Σ slot + 499" follows from C1 and C4 (R-105). Every ring report from S12 on labels it "reported (implied by C1 and C4)". `behavioural/S10.sh` is not edited again: its recorded SHA-256 stands, and the line never fed its exit status.<br>• **Unit tests (S12):** b derived for NONE and for RESEARCH at skips 1,000 and 1,009; refused for RESEARCH at 250 and for a mismatched `--ring-from`; η* without a target fails; a target without η* fails; R-105's sentinel cases.<br>• From S14 on, the ring class runs only in this hardened form. SUT-R and `start_point_check.py` apply (2) to R-96's exports. (1) is Phase 5's alone: P6-S1 compares the last 1,000 bars (DEV-53). | (1) A caller-passed b lets a wrong bound pass silently (1,013 on ES 5m, for example). b is fixed by R-24, R-61 and R-100's declared input, so the tool can derive it and refuse what R-61 does not cover.<br>(2) Σ reads the target plot and the ring reads η*. C2 ties η* to the exported distance (its na check), but nothing tied either one to the target plot. An export that dropped η* and the distance while it still showed the target would pass C1 and C2, and Σ would no longer describe the ring. The check is exact, and it holds on every S10 run measured.<br>(3) A consequence printed like a check reads as a second gate. | `t5/t5_eval.py` (`ring_eval`, `evaluate_pair`), `t5/test_t5_eval.py`; S12 (BUILD_PLAN card), S14, S20; R-94 (cites this row); VP DEV-53 C1 and b (DEV-55); `phase6/tools/start_point_check.py` (follow-up, (2) only) |
| R-105 | Issue C (4), what PC-DS5 detects: PC-DS5 is named for the clause "no-sigma" (an unattributed DS bar whose ring holds no Σ slot). That clause can fire only on a pair that already fails: PC-DS5 also fails C1, and PC-DS1, PC-DS4 and PC-DS6 also show no-sigma bars. So the clause is not specific to PC-DS5's defect, and the window assert ("every DS difference at j ≥ b has a Σ slot in [j − 499, j]") cannot be reached by a planted Pine defect while C1 and C4 hold. Does this need a better control or a changed clause, or is it acceptable as stated? | **A changed clause, and no new control.**<br>• **The window property is a theorem of C1 and C4.** Take j ≥ b with DS_F(j) ≠ DS_L(j) on side σ.<br>&nbsp;&nbsp;– C4 gives DS_F(j) = the brute force over the hybrid ring of j. C1 on L gives DS_L(j) = the brute force over L's ring of j. The ranked value is slot (j, σ), which is inside the ring (R-101).<br>&nbsp;&nbsp;– So the two rings differ in some slot of [j − 499, j] (either side, in value or presence).<br>&nbsp;&nbsp;– The hybrid ring differs from L's only on Σ slots, so a Σ slot lies in [j − 499, j]. ∎<br>No Pine defect can break the window assert, or leave a no-sigma bar, while C1 and C4 hold, so no planted control can be specific to it.<br>• **Reclassified.** The window assert and the no-sigma count are checker sentinels, like R-101's raw / nine-digit split. They still fail the pair. If one fires while C1 and C4 hold, the report names a checker defect. Their tests are unit tests with a faulty checker (a substitution set that differs from Σ), not planted controls.<br>• **PC-DS5 is named for C1.** It already fails C1 on all three pairs, because η* is exported on bars whose slot the ring never received. Its no-sigma bars are reported. It is kept: it is the only C1 control that plants a missing push (PC-DS1…PC-DS3 plant order, rank and window).<br>• **No better control is needed.** Every form of "DS moved with no target in the ring" meets a gated clause:<br>&nbsp;&nbsp;– an exported η* that the ring lacks fails C1;<br>&nbsp;&nbsp;– η* exported na while the distance is shown fails C2's na check;<br>&nbsp;&nbsp;– η* and the distance both na while the target is shown fail R-104's presence check;<br>&nbsp;&nbsp;– a start-dependent push also fails C4.<br>• **Control stage.** A control is detected when its pair fails with its named clause (C1, C2, C3, C4 or R-104's presence check) among the failing ones. R-94's other branch ("an unattributed DS difference at j ≥ b where the twin has none") stays as a report: unattributed differences exist only on a failing pair, so the branch adds no detection.<br>• **Tools follow-up (S12):** `t5/mk_controls.py` gives PC-DS5 the clause "C1", and `t5_eval` labels the sentinels. | The re-reviewer's reading is right, and the proof makes it exact. A clause that fires only on a pair that already fails cannot be what detects a control, so naming it for PC-DS5 overstated what the control stage covers. Naming C1 states what the control proves. A Pine control aimed at a theorem would test nothing. The specificity that matters is per clause, and each clause has its own control: C1 (PC-DS1…PC-DS3 and PC-DS5), C4 alone with C1 at 0 (PC-DS4), and C4 through unattributed targets (PC-DS6). | `t5/t5_eval.py` (sentinel labels, `dscontrols`), `t5/mk_controls.py` (PC-DS5's clause), `t5/test_t5_eval.py`; S12 (BUILD_PLAN card), S14, S20; R-94 (cites this row); R-101 (the same sentinel class); VP DEV-53 (DEV-55) |

---

## 21. DOL v2 → APEX (summary; the line-by-line map is D1 §14, adopted with the corrections below, and becomes `DOL_V2_MIGRATION.md`)

| Decision | v2 components |
|---|---|
| **KEEP** | `[1]` + `lookahead_on` HTF pattern; the confirmed engine gate; `max_bars_back(time, 5000)` and the `f_x` clamp; the auto-fit TF ladder; exact anchoring (`f_anchorScan`, `tfOpenBar`, `f_barAtTime`); merge-at-creation (`f_findLiq/f_mergeAt`); the external registry (`f_pushExt`) and re-entry; the strict trade-through sweep; zero-drift maths (`f_erfc`, `f_phi`, `f_pot`, `f_race`, `f_raceH` with μ = 0); `f_structure`/`f_htfFvg` cores; calendar trackers; HTF FVG parking; iFVG; the Classic look elements; `tfWarn` row logic |
| **IMPROVE** | `f_structure` fixes (CHoCH lag, `hValid` ties, leftmost wins, protH/L used, events stamped); `f_sessTrack` (home zones, exactness, containing-bar finalisation); `Zone` (CE, mitigation, void merge); `Ext` (+`formT`, distance eviction); `Trial` → `Trade` (O7, roles, cost); `f_wilson` → the overlap-aware deff interval; ghosts of every outcome; data-window titles typed; alerts |
| **REPLACE** | `Level` → `Liq`; pillar `evaluate` → frozen-prior rank; `f_stackSide` → bounded regions; `f_reachD` → U3 cone; the selection step → both sides + leading destination; the delete/recreate renderer → setters and pools; the Terminal panel → Debug dashboard; the D/W fold → R4-R6; the `uiStyle` input → View + Look |
| **REMOVE** | §18 |
| **RESEARCH** (each tied to a pre-registered test) | breaker definition (ICT-E9-type); EQ strength (LIQ-E3); opposing FVG beyond crypto (LIQ-E12); γ expected-reach objective (LIQ-E13); VOL-X11; gated Platt challenger (P3/P4); the fresh HTF read (V-F11b); profile/LVN (E10 Q3 null stands after R10; profile parity VX-08-2/3/4a, E10 G4); sister-swept shift (E11 C2 re-run unchanged on bars after 2026-04-15, E11 R10); clock term (E15 D3.3); √k (P6-F1); race calibration (O2a gate) |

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
2. **Default sizing basis.** Should the cost check assume risk-based sizing (CRR = costs ÷ stop, default here) or a fixed number of contracts (CRR′_fix = costs ÷ a typical 1.9-ATR stop, E12 C2's translation; §11.2)? This matters for prop traders on fixed-contract micros. It changes which bars are blocked for costs (E12 R10).
3. **Empty event list.** With no events pasted, should markers carry "events: unknown" and still appear (default here), or be blocked until a current list is entered?

### 22.2 For Phase 6 or a later version

- Reversible chart-zone ejection (an ejected chart zone parked and re-entered like an HTF zone, R-2/R-6) would remove the start dependence of R-53's fallback, which §20.2 R-67 now admits as a unit straddle. It is not in this version: it changes DOL §5's resource rules, and it would be chosen after the S9 start-point result was seen.
- Trade management (sizing, daily loss limits, one trade at a time) stays out of the indicator (WI C8); the user's one-line confirmation is still open.
- Distance unit: ATR (default) or points (futures traders think in points; the evidence uses ATR).
- A pre-registered on-chart race calibrator (O2a) before first-touch geometry may ever become K4.
- The clock term (E15 D3.3 on fresh data) before any intraday cell adds κ·clk.
- The sister-swept term: E11's C2 re-run unchanged on bars after 2026-04-15 before it is built (E11 R10). The offline data end on 2026-04-15 apart from 12 MNQ RTH sessions (E10 G4), so this needs new data.
- Mobile tooltips: someone with TradingView mobile must check whether label and table tooltips open on tap.
- E7 R10 leads, weight 0 until tested. The CME HTF structure state as a contrarian 20-bar call (Q6_HTF OOS −0.311 [−0.550, −0.065] ATR, IS −0.235; one of about 234 post-hoc comparisons) needs a fresh pre-registration on CME data not yet seen; none is available offline. Any crypto continuation term after a displacement bar must be keyed on the signed 1-bar return, not on the label (E7 R10 R3.2, R3.5).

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
| R-8 | TradingView differs from PineTS (`time_close(htf)`, negative `bars_back`, the 4h anchor, `alertcondition` gating, rollback) | medium | wrong boundaries or repaint | no logic depends on OT §5 R-13 constructs (negative `bars_back`, `time_close(htf)`, `time(tf)`/`timeframe.change(tf)` on intraday HTFs); periods from `time[1]` | Bar Replay (user) |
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
| W4 | the K4 gate false-labels > 2% (P6-P1), or never opens on calibrated 1h streams with ≥ 10,000 bars | re-tune the gate inside the pre-registered P1, never by eye. (RT_math: the gate as first written, with "no proven bias" cell clauses, false-labelled 72-99% of one-tercile/one-session ±0.10 streams in a zero-drift simulation; no W_cal or hysteresis value can repair that, which is why §10.5 (e)/(e′) are now equivalence clauses) |
| W5 | live cone coverage < 0.74 at n_eff ≥ 25 on fresh data | label that pool "≈ x% observed", or widen by a documented factor |
| W6 | E2's or E17's R10 reverses a finding | the tested-record text and the horizon rules change |
| W7 | the Profiler fails even after the ladder | trade reach for speed only through the fixed-date start; principle 4 stays |
| W8 | the TradingView compile or Bar Replay shows a confirmed value changing later | fix before release; no "no repaint" claim |
| W9 | two users with ≥ W_cal + H + 513 bars see different K4 or DS values | the bounded-window implementation is wrong (P6-S1), unless their candidate pools differ: pool memory is not bounded in time (§10.4 caveat), so P6-S1 first compares the pools and reports pool-driven differences separately (RT_pine) |
| W10 | the session clause (e′) is almost always the failing clause | the time-of-day level effect is too large to leave out of the model; promote the clock term through E15 D3.3 |

*End of APEX_ARCHITECTURE.md. Every number is quoted from the cited report sections or recomputed from published coefficients ("computed here"). No new experimental result is claimed.*

---

## Red-team review (RT_pine)

- **Role:** Pine v6 feasibility and consistency red team (not an author of this document, BUILD_PLAN or the companion specifications).
- **Date:** 2026-12-03, about 23:45-24:00 UTC. The math red team (RT_math) edited §10.5, §19.2 and §23 in parallel; RT_pine did not touch the gate clauses.
- **Method:**
  - Read this document and BUILD_PLAN in full, and the "Architecture issues" sections of the seven companion specifications.
  - Checked every budget against the Pine v6 docs mirror (`writing_scripts/limitations.md`, `reference/array.md`, `concepts/inputs.md`, `writing_scripts/debugging.md`, `visuals/overview.md`).
  - Checked the reused v2 functions against `indicators/dol_engine.pine` (`f_x` L421, `f_tfSafe` L583, `f_pot` L451-461, `f_raceH` L483-500, `f_structure` L750-835, `f_htfFvg` L837-848, the requests at L975-1067).
  - Counted the test datasets in `apex/validation/data/`.
- **Not run:** TradingView compile, Profiler and Bar Replay (no access). No Pine code exists yet, so every finding is a design or desk check.

### What holds (checked, no change)

| Budget or rule | Platform limit (docs) | Design | Verdict |
|---|---|---|---|
| Unique `request.*` calls | 40 (64 Ultimate) | 8 | OK |
| Tuple elements, all requests together | 127 | 60: R1 12 + 5 + 1, R2/R3 13 each, R4-R6 3 each, R7 3, R8 4 (v2's `f_structure` returns 14, minus the unshifted pair = 12; `f_htfFvg` returns 5, all shifted) | OK |
| Plot counts | 64 | 33 (18 data-window plots + 15 `alertcondition`s) | OK, with the transient-plot rule added in §16.2 |
| Lines / boxes / labels | 500 each (declared) | worst ≈ 127 / 39 / 156; script caps 400 | OK |
| Polylines | 100 IDs; 10,000 points each | 2 objects, ≤ 242 points | OK |
| Future `xloc.bar_index` | 500 bars | ≤ x0 + 150 | OK |
| Past `xloc.bar_index` | 10,000 bars | `f_x` clamps to 4,999 | OK once every past x uses `f_x` (§13.5) |
| History buffer | 5,000 (10,000 for OHLC/time) | `max_bars_back = 500`, `max_bars_back(time, 5000)`; offsets ≤ 500 | OK |
| Loop time | 500 ms per loop | largest loop ≈ 2,400 visits | OK |
| Collections | 100,000 elements; maps 50,000 pairs | cone rings ≤ 3,960 each; `tfOpenBar` ≤ 4,000 pairs | OK; the calibration block ring was the exception, fixed below |
| Strings | 40,960 characters | event list ≤ 200 lines; tooltips ≈ 1-2 k | OK |
| `input(…, active = …)`, `input.text_area`, `display`, `chart.is_standard`, `polyline.new` with series style and colour | v6 | as used | OK |
| `alertcondition` | global scope, constant message | as specified | OK |

Repaint checks:
- **HTF reads:** R1-R6 and R8 are `[1]` + `lookahead_on`, and new periods come from the request's own `time[1]`.
- **Pivots:** confirmed at i + p.
- **Sessions:** final at the containing bar.
- **Polylines:** rebuilt at the last confirmed bar only.
- **`timenow`:** display only.
- **Strides:** keyed on τ.
- **Probes:** resolve cohort-delayed.

The R7 lower-TF request is the only unshifted read. It is safe because only intrabars before the session boundary enter the session high and low, and those are complete before the containing chart bar closes (§15 rule 7).

User decisions:
- **Markers:** rare and qualified, with cost OK in both modes and the tested record printed (§12).
- **Default chart:** clean, with the bias table OFF.
- **Classic DOL look:** one-click, with the D/4H/1H table, one dashed neon zone with a glow core, a dashed tether to "Target: <type> / Draw Score n (rank)" or the calibrated PoT, and dark-green iFVG boxes (§13.2).
- **Marker colours:** green/red by default, blue/red as a setting (§12.5).

All three decisions are honoured. Module ids M01-M26 match across this document, BUILD_PLAN (S0-S20 cover every module) and DOL_V2_MIGRATION.

### Errors found and fixed in place

| # | Severity | Finding | Fix (where) |
|---|---|---|---|
| P-1 | **H: runtime halt** | The calibration block ring can exceed Pine's 100,000-element collection limit. Custom H = 5 with the allowed W_cal = 20,000 on a 4h or daily chart gives W_blk = 20 and B_max = 1,002 blocks, which is 144,288 floats in one array. §6.1/§6.4 also said 135 statistics per block and B_max ≤ 250; §10.4 said 142 and "≤ 252 (H = 20 on 1h)", but H = 20 actually gives 127. | Stride 144 (142 statistics + 2 bar stamps); floor W_blk ≥ ⌈W_cal/250⌉, so B_max ≤ 253 and ≤ 36,432 floats; a full ring evicts its oldest block (§6.1, §6.4, §10.4; BUILD_PLAN S12; MATH F-48; REGISTRY CAL-02; VALIDATION_PLAN AC-8 and test 51) |
| P-2 | **H: wrong statistics** | Blocks were keyed on τ (calendar time) but sized in bars. On CME a τ-block holds about 0.68 of W_blk bars, and on RTH-only equities about 0.2, so up to 5× more blocks fall inside W_cal than B_max holds. Window membership in bars also needs a bar stamp. | W_blkτ = ⌈W_blk/ρ_tpl⌉ by session template; first and last issue `bar_index` stored per block (as MATH F-49 proposed) (§10.4) |
| P-3 | **H: execution time** | "Sums are recomputed over the ring on resolution bars, O(B·10)" understates the cost: a full pass reads B × 142 values. That is ≈ 18,000 reads every 2 bars at H = 20 on 1h, and ≈ 36,000 every bar at H = 10, which would dominate §16.4's 6.5k-ops-per-bar budget. | Running accumulators: add on resolution, subtract on eviction, and between-block variance from three running sums. The gate costs O(142) (§10.4, §16.4, §16.6 rung 5; BUILD_PLAN S12; MATH F-49) |
| P-4 | **H: wrong prior** | BUILD_PLAN S10 told the writer to build p₀ from v2 `f_pot` with σ = 0.625·√H. `f_pot` caps at 0.95, and its `sig` is the per-bar σ (it multiplies by √h itself), so the prior would be scaled by √H twice and tied for near targets. | A dedicated uncapped `f_p0`, plus an assert that p₀(0.25, 60) = 0.959 (§8.2; BUILD_PLAN S10; MATH AI-4, DOL_V2_MIGRATION AI-8) |
| P-5 | **H: wrong DS** | `array.binary_search_leftmost` returns "the last element less than v, or 0", so DS was off by one and ambiguous at the bottom of the ring. §8.4 also computed DS only on the last bar, while the data window needs it every bar. | Every-bar sorted mirror; count via `binary_search_rightmost` with the equality fix; a brute-force assert (§8.4, §13.6; BUILD_PLAN S10; DOL AI-6) |
| P-6 | **H: compile failure** | Forward references in the file layout. The §10 slot-ratio series read slot tables declared in §11, and the §08 event parse wrote arrays declared in §11. The resulting undeclared back-edge (tables written in E8, read by global series on the next bar) was not in §3.3. | Tables declared in §10 and event arrays declared in §08; edge **E-6** declared (§3.3, §5; BUILD_PLAN S9) |
| P-7 | **H: compile failure** | Pine functions cannot reassign global variables of fundamental types (docs `debugging.md`). §5 §12 "state helpers" set module scalars (ids, cooldowns, challenger counters, scenario state). | Per-module `var` state objects whose fields helpers may mutate; one function or nested block per engine step, which also keeps each scope under 1,000 variables (§5 scoping rules, §16.5; BUILD_PLAN common checks, S3) |
| P-8 | **H: availability** | Warm-up was inconsistent: §6.3 said ≥ 20 sessions per slot, BUILD_PLAN S9 said 5. Under 20 sessions, Hys-B stays WARMUP for ≈ 28,100 bars on CME 1m and ≈ 6,000 on 5m, more than a 5,000- or 10,000-bar plan loads, so V would block every Scalping marker. | 5 sessions (E4's tested imputation), with the true counter shown in N0 (§6.3, N0; BUILD_PLAN S9; MATH F-17 note) |
| P-9 | M: repaint | Edge E-5's argument ("the confirming bar lies inside the level's window") is false for levels that arrive with a new period (PD/PW/PM, HTF/STF pivots, HTF FVGs). | Arrival guards kept from v2, plus rule 7b (§3.3, §4.2 E6, §15; BUILD_PLAN S7; DOL_V2_MIGRATION AI-1) |
| P-10 | M: wrong outcomes | Probe resolution "at τ₀ + H" mixed τ with bar counts. If the engine skips the resolution bar (`dataOK` false), `ta.highest(high, H)` covers a shifted window. | Count bars via a stored bar₀; late resolution with hiH[j′ − H] ≤ 400, else discard; GAP/HOLE windows discarded (§4.2 E2, §6.1 `Probe`, §10.2; BUILD_PLAN S12; MATH F-46) |
| P-11 | M: silent mislabel | "R4-R6 are discarded by `f_tfSafe` on charts ≥ D" is false. `f_tfSafe` substitutes the chart TF, so on a weekly chart R4 returns last week's high as "PDH". | A validity flag per request (§16.1; BUILD_PLAN S4) |
| P-12 | M: lint blocks required text | L-PCT forbids every "%" outside `f_fmtProb`, yet §9.2, §13.1 and §17.5 require "80% range". L-REQ requires every request to be `[1]`-shifted, which R7 is by design not. | `BAND_TXT` whitelist; R7 exemption with confirmed-block-only reads and no `f_tfSafe` around its TF (§7.3) |
| P-13 | M: reload identity | The key triple used the live price, which outward merges and crops change, so a merged pool could earn a second marker. | Frozen creation key `keyTk` (§6.1; BUILD_PLAN S7; DOL AI-7, DOL_V2_MIGRATION AI-3) |
| P-14 | M: principle 6 | Registry re-entry "every 5th bar" (v2 `bar_index % 5`), and the re-entry distance was left undefined once `maxATR` was removed. | τ mod 5; 10·`atrE`; three v2 constants made explicit (§4.2 E6, §16.4, §16.6, §17.4; BUILD_PLAN S7; DOL_V2_MIGRATION AI-5/AI-9) |
| P-15 | M: undefined identifier | The Q·Data check and N3 used a "roll flag" that no module defines. Pine has no historical roll marker. | integInH = GAP ∨ HOLE; the residual is disclosed (§12.2, N3; MATH F-06) |
| P-16 | M: dead state | U0 ("tercile WARMUP") could never show a band, because rings get no appends while g is na. | U0 when the current tercile's n_eff < 10 but the pooled count is ≥ 10 (§6.3; BUILD_PLAN S11; MATH AI-6) |
| P-17 | M: false invariant | PAV on p_disp at the bucket midpoints leaves jumps at bucket edges, so "a farther target never shows a higher value" fails and the Debug invariant would fire. | Weighted PAV on the shifts (§10.3; BUILD_PLAN S12; MATH AI-2) |
| P-18 | M: test cannot run | The S12 start-point test named `NQ_1h` (6,271 bars), which is fewer than W_cal + H + 513 + 1,000 = 11,533 at any grid H. | `NQL_1h` (17,488 bars) (BUILD_PLAN S12) |
| P-19 | M: input options | Pine `options` lists are constants, so "Custom adds 5 and 10" cannot be a dynamic dropdown. | One list of eight values; 5 and 10 effective only in Custom (§17.3; BUILD_PLAN S10) |
| P-20 | L | `dataOK` and the warm-up were conflated (if `dataOK` contained the warm-up, the lifecycle, rings and slot tables would not run before bar 513). DOL AI-19's segment-break check came after the sweep events. The Classic 2-bar challenger had no owner with history. `behind_chart` (script-wide z-order) was unstated. The plot-count rules (series colour = 2 counts, toggles save nothing, transient parity plots, a 31-count probe budget) were unstated. Pending-probe worst case is 210, not 182. "H ≤ 92" should read "H < 90". The 10,000-bar past limit and the 500-bar future limit were not cited. The Classic table hid the AI-2 staleness regression. The §0, §10.4 and W9 parity claims ignored that pool memory is not bounded in time. | §0, §3.2, §4.1, §4.2 E0/E3, §5, §6.4, §10.2, §10.4, §13.2, §13.5, §16.2, §16.5, §23 W9; BUILD_PLAN common checks, S3, S8, S15, S16, S20; VALIDATION_PLAN §1.3 |

### Residual concerns (not fixed here; owner in brackets)

1. **Total execution time is the top risk and is unmeasured.** The every-bar engine is estimated at ≈ 6.5-10k primitive operations per bar, ≈ 2.6-4 × 10⁸ at 40k bars. The plan time limit is undocumented. Only the user's Profiler (P6-R1) can settle it [user, Phase 6].
2. **Compiled size (100,256 IL tokens) cannot be measured offline.** Only an overflow is reported. At 3,600-4,000 lines plus long tooltip strings, compile checkpoints 1-3 are the only test [user].
3. **Start-point parity is not guaranteed by construction.** The liquidity pool's memory (unswept HTF/registry levels within 15·`atrE`) is not time-bounded, so DS, probes and K4 can differ between loads until the pools agree. The target itself can differ for thousands of bars (S9, ES 5m: 2,289 bars after a 1,000-bar skip), and R-53's fallback can make a shorter chart drop a zone a longer chart keeps. §20.2 R-67 gates the targets on their unattributed disagreements, with planted controls and a cap; R-69 tells the user where the chart's history starts. P6-S1 reports pool parity as a diagnostic, not a gate [Phase 6; S16, S17, S20].
4. **Plan-dependent availability.** The full W_cal window needs ≈ 10,600 bars (a Premium plan). On 1m, the 5-session slot warm-up still needs ≈ 7,400 bars, so a Basic plan never leaves WARMUP. This is stated in `APEX_DATA_LIMITATIONS.md` §6 and should lead the user guide [Phase 7].
5. **Mathematical items left to RT_math or the lead architect** (cross-document inconsistencies that are not Pine questions):
   - MATH AI-1: the CMR bands were derived at H = 12 but are applied at the selected H.
   - MATH AI-17: drag_R = −CRR′/(1 + CRR′) is in E12's R unit, while the O7 ledger uses R = S, so one tooltip mixes two units.
   - MATH AI-11: deff floor at 1.
   - MATH AI-10: the on-chart verdict will almost always read INCONCLUSIVE.
   - FORECASTING FI-1: GAP windows are dropped from cone rings that were calibrated with them.
   - DOL AI-4: incumbent retention below 0.25 ATR.
   - DOL AI-11: the Approaching threshold under p₀ versus E6's d50.
   - REGISTRY RI-4: `syminfo.type` values for crypto spot/perpetuals.
6. **TradingView-only behaviours stay unverified (E14 is R10-verified in PineTS only):**
   - `alertcondition` `{{plot("…")}}` placeholders whose titles contain non-ASCII characters ("▲", "′"). If they fail, use ASCII aliases.
   - The CW10003 warning on `time()` in loops (lower risk after E14 R10: the Pine docs themselves call `time(…, bars_back = -i)` in a `for` loop under `barstate.islast`, faq/times_dates_and_sessions.md:300-317 and concepts/sessions.md:130-137).
   - PineTS not enforcing the 64-plot limit.
   - Mobile tooltips.
7. **The probe plot budget is unverified.** The VALIDATION_PLAN probe lists ≈ 33-37 single-value exports. It must pack flags to stay ≤ 31 if it is ever compiled with the script on TradingView.

**Verdict: PASS WITH FIXES.**
- The architecture and build plan can be implemented in one Pine v6 file within the documented limits, once the fixes above are applied.
- No offline tool would have caught these:
  - P-1 halts the script at the collection limit.
  - P-2, P-4 and P-5 produce wrong statistics, priors or Draw Scores.
  - P-3 blows the per-bar time budget.
  - P-6 and P-7 fail to compile.
  - P-8 keeps markers off on typical plans.
- None needs a change to a user decision or to the evidence-based design.

---

## Red-team review (RT_math)

- **Role:** mathematics and statistics red team, not an author of this document or its companions.
- **Date:** 2026-12-03/04, about 23:15-00:30 UTC.
- **Scope:** this document, BUILD_PLAN, APEX_MATHEMATICS, APEX_DOL_SPECIFICATION, APEX_FORECASTING_SPECIFICATION, APEX_FEATURE_REGISTRY, APEX_DATA_LIMITATIONS, DOL_V2_MIGRATION (read for maths only) and VALIDATION_PLAN.
- **Coordination:** RT_pine edited in parallel and had already applied MATH AI-2, AI-3, AI-5, AI-8 and AI-14 (§10.2-§10.4, §6.3, §6.4). Those are not repeated here. Every edit below is tagged "RT_math" where it was made.
- **Method:**
  - Re-ran `apex/APEX_TESTS/math/apex_math_reference.py`. The output was byte-identical before any change.
  - Recomputed every formula, worked example and threshold below in Python (scipy 1.18, numpy 2.5).
  - Checked the quoted numbers against the experiment reports and, for E2 (no written results yet), against `apex/validation/python/experiments/E2_signals/out/summary.md`.
  - Wrote and ran a gate simulation, kept as `apex/APEX_TESTS/math/rt_math_gate_sim.py` with its output in `rt_math_gate_sim.out.txt`. It uses fixed seeds and reproduces exactly.
  - Extended the reference script: EX-19 gains the half-pass n; EX-28 and EX-30 gain the paired-block verdict. The new SHA-256 prefixes are in MATH's header.
- **Not run:** no experiment was re-run, and no TradingView or PineTS run was made. The simulations are reduced models, stated as such, not evidence about markets.

### Checked and consistent (recomputed, no change)

- **Priors:**
  - The RESEARCH coefficients 1.548 / −1.053 / −0.174 / −0.573 and their SEs equal the E3 B.7 5m row. The 1h-like row (1.494 / −1.019 / −0.259 / −1.341) is correctly left unused.
  - d* = 0.0485 ATR. The 0.5-crossings are 3.397 ATR (lvr 0), 3.81 (lvr −0.3) and 3.02 (lvr +0.3).
  - p₀ tables are correct. σ₁ = 1/√(8/π) = 0.6267 ≈ 0.625 (E4 line 134), and 0.42156 = Φ⁻¹(0.75)·0.625.
- **Two-barrier race series** (v2 `f_raceH`, μ = 0), checked against a Brownian-bridge-corrected Monte Carlo (200,000 paths, 10 sub-steps, exact crossing probabilities):
  - Π(1, 2; 20): 0.6591 vs 0.6585 ± 0.0011;
  - Π(1.8, 2.1; 60): 0.5381 vs 0.5395;
  - Π(2, 2; 6): 0.1913 vs 0.1922 / 0.1901.
  - The series is the continuous-monitoring answer, so the BUILD_PLAN S10 assert 0.659 ± 0.002 holds.
  - Survival: N(6) = 0.617, N(24) = 0.0707, N(15; 1.8, 2.1) = 0.189.
- **The §12.7 marker arithmetic:** CRR 0.0274, CRR′ 0.0312, RR 0.857 / 0.808, BE 0.553, the BE identity (S + c)/(D + S) = 1/(1 + RR_net), and the worked example 0.553.
- **The CS boundary:** u(v) re-derived from the two-sided normal-mixture martingale.
- **Clause (c) sample sizes:** 789 / 5,172 / 8,949, and 2,361 / 15,638 / 26,901 at a true CITL of 2 pp.
- **Sizes and bounds:** W_cal floor (H < 90), B_max, the pending bound (worst 210), cone anchors, the history needed for NORMAL and PROVISIONAL, ETA50, Wilson(0.77, n_eff 25) = [0.576, 0.892], and the FQS example 50.0.
- **E12:**
  - the CRR bands equal E12 C2;
  - E12's CMR bands are the CRR bands at a 1.9-ATR stop and EM = 1.4 ATR (CRR = 0.737·CMR).
- **E16 B.7:** confirmation shares 0.40 / 0.40 / 0.35.
- **E17 T6:** net R < 0 in all 32 cells by point estimate, with the CI below 0 in 22 (5m at H ≥ 20 and 15m at H = 20-80 indistinguishable from 0; E17 R10b); on 1h, edge vs matched random has a CI below 0 at H = 5, 20, 40 and 120 (R10b added H = 40; upper limits +0.0003 at H = 10 and 60). E17 B2: 42-45 pp (unrescaled transfer). E17 D.5: 0.17-0.59.
- **E2 C3:** −0.086 R [−0.146, −0.029], n 9,932 (53% NQ 5m, 20% BTC 1h), matches the E2 summary line 481.
- **Other quoted results:** E1 0/99 and coverage 0.776-0.799 at c ≥ 25; E15 slope 0.51-0.73; E4 R10 perfect-forecast ECE 5.5-8.7 pp; E8 66-70%; E3 H1b 49.4-53.0%; Hys-B parameters.

### Errors found and fixed in place

| # | Sev. | Finding (with the arithmetic) | Fix (where) |
|---|---|---|---|
| M-1 | **H** | **K4 gate clauses (e)/(e′) failed open.** "No proven tercile/session bias" lets K4 show while the current cell is miscalibrated. OE50 corrects only bucket averages, so a prior off by ±0.10 in one tercile stays ≈ ±0.067 off there while (c) passes overall. In a zero-drift simulation (150 streams each at 10k and 20k bars), K4 was ON with the current cell off by > 0.05 in **72-86%** of one-tercile and **96-99%** of one-session ±0.10 streams. That guarantees a P6-P1 failure that W4's re-tune of W_cal and the hysteresis cannot repair. The equivalence form blocked every such stream and was ON at the end of 95% / 100% of calibrated streams. | (e)/(e′) are now equivalences for the current cell; the OFF rule is updated (§10.5, A-22, W4). Also MATH B12.3, DOL §10, REGISTRY CAL-04, and the VALIDATION P6-P1 prediction plus a reported role-1 pattern |
| M-2 | **H** (fixed-contract mode) | **CMR bands applied to the wrong unit.** C-28's 0.07 / 0.135 are E12's CRR bands translated at E12's EM = 1.4 ATR (≈ the H = 12 move). A-18 redefined EM_H as the H-bar median (≈ 3.3 ATR at H = 60), so the same bands would be ≈ 2.4× more lenient (MATH AI-1, EX-11). | CRR′_fix = (c + S·Σ N·g)/(1.9·A) with the CRR bands. This is E12's own translation, and it needs no cone ring (§11.2, §11.3, §12.2, §22.1 Q2, A-21). Also MATH F-57/F-59/Part C, REGISTRY RSK-05/09 and BUILD_PLAN S13 |
| M-3 | **H** | **Gap windows were dropped from the cone rings and the probes.** The U3 evidence kept them: E1 has no gap filter (its roll gaps of 3.5-8 ATR were inside), E17 cut segments only at holes and rolls, and E4 excluded whole files. Skipping every window with abs(O − C[1]) > 4·A[1] removes the largest genuine moves (halt and weekend reopens on 1m-5m), so the band would be narrower than tested and the calibration sample unlike E4's (FORECAST FI-1). | Rings, probes and coverage now skip only HOLE windows. GAP stays the N3 marker data check (§9.2, §10.2, E2 step). Also MATH F-37/F-46, BUILD_PLAN S11/S12 and FORECAST §3.2, FI-1 |
| M-4 | M | **Two R units in one tooltip.** drag_R = −CRR′/(1 + CRR′) is in E12's unit S + c, while the ledgers, the placebo and the quoted records use R = S. N13 said "≈ 0.12 R" where the O7 drag is 0.14 R (MATH AI-17). | drag_R = −CRR′; N13 reads 0.14 R (§11.2, §12.3). Also MATH F-57, REGISTRY RSK-07, VALIDATION VP-D8 and BUILD_PLAN |
| M-5 | M | **The verdict statistic was inconsistent across documents.** §12.8 and P6-M1 name one CS on the block-aggregated difference; MATH F-67 used two one-ledger CS with a union bound (valid but wider), yet VALIDATION called them "one statistic". | F-67 is now the paired-block form Δ̂ ± u(n_M²·V̂_Δ)/n_M (§12.8). EX-28 now gives CS [−0.25, +0.29]. EX-30 gives ±0.26 R at 300 records per ledger, and NO MATERIAL EDGE needs ≈ 78,000 records per ledger (union bound: ±0.39 R, ≈ 171,000). Script and MATH AI-10 are updated |
| M-6 | M | **The placebo mixed geometries.** Until 30 markers exist the placebo uses a = 2.0, b = 1.9 (a > b), while markers have b > a (MATH F-60). The zero-edge drag −c/S differs with S, so marker − placebo is biased under the null. Those records stay in the 300-record ring. | Default-geometry records are shown but excluded from the verdict (§12.8; MATH F-65) |
| M-7 | M | **The BALANCED tooltip was misleading.** "Waiting one bar cost about 0.4 R per confirmed trade" quotes E16 B.7's paired comparison, which E16 R10 calls mechanical and not evidence. It reads as a 0.4 R loss per BALANCED trade, contradicting "the same expected result" (per-trade net R within 0.05 R on family averages). | Tooltip rewritten (§12.4) |
| M-8 | M | **The marker mock-up broke the rules it illustrates.** "Here 6/14 … [24–66%]" shows a record below the 20-marker minimum (§12.7 says "collecting" there), and Wilson(6/14) is [21–67%]. The E2 C3 interval is a trade-level bootstrap that ignores overlap, but was quoted unqualified. | Mock-up now "11/26 [26–61%] · −0.07 R [−0.64, +0.50] · n 26" (CS half-width u(26·0.81)/26 = 0.57); placebo "12/31 · n 31"; E2 C3 labelled "(trade-level CI)" (§12.7) |
| M-9 | M | **The P6-M1 kill rule lacked power and used the wrong boundary.** It uses the anytime boundary although Phase 6 looks once. Its sensitivity numbers ignored the placebo's variance, though the placebo (≈ 17 records per 1,000 bars at H = 60) is about as large as the marker ledger. With n_P = n_M the anytime half-width is 0.26 / 0.15 / 0.09 R at n_M = 300 / 1,000 / 3,000. Detecting E17's measured −0.05 R with 80% power would need ≈ 50,000 markers (anytime) or ≈ 17,400 (fixed). | KILL is decided on the fixed-sample cluster-robust interval (1.6-1.8× narrower). BEATS and NO MATERIAL EDGE keep the anytime CS. The power statement is added: P6-M1 protects only against harm ≳ 0.1 R, and INCONCLUSIVE is reported with its MDE, never as "no harm" (§19.2; VALIDATION §3.4, §5.5) |
| M-10 | M | **P6-F1's decision mixed two error sources.** It judged interpolated coverage against nominal only, so a window error (E1: −1 to −2 pp at k = 120) could trigger "anchors only", which would not fix it. | Pass also requires the interpolated coverage within 1 pp of the anchor coverage on the same origins. A window failure goes to W5 (§19.2; VALIDATION P6-F1) |
| M-11 | M | **P6-B1 passed by non-rejection.** "π̄ inside the CI of X̄" passes trivially on few break-crossing positions. | Also requires a CI half-width ≤ 0.05 R per break class, else INCONCLUSIVE (§19.2; VALIDATION P6-B1) |
| M-12 | M | **p₀ had no distance clamp.** It was evaluated at unclamped d, so an incumbent retained below 0.25 ATR (DOL AI-4) gives p₀ → 1 and an infinite logit in the Draw Score ring. | Both prior cells read d̃ = clamp(d, 0.25, 6), so p₀ ≤ 0.971 (§8.2; MATH F-28, F-33) |
| M-13 | M | **The coverage ring was one origin short at H = 40.** At H = 40, S = 3, a ring of round(25·H/S) = 333 origins gives n_eff 24.975 < 25, so the range check never leaves "calibrating" (FORECAST FI-2). | Ring of ⌈25·H/S⌉ origins (334 at H = 40) (§9.3, §6.4; MATH F-42; REGISTRY FC-06) |
| M-14 | L | **deff had no floor.** It could fall below 1 and loosen (a), (g) and the K4 interval (MATH AI-11). | deff = max(1, ·) (§10.5) |
| M-15 | L | **FQS used one n_eff symbol for two samples** (cone and coverage) (FORECAST FI-3). | Q_n reads n_eff,cone; ĉ_s reads n_eff,cov (§9.3; MATH F-43) |
| M-16 | L | **d_app values and status were off.** d_app(100) = 4.555 and d_app(120) = 5.054 were printed as 4.55 and 5.06. E6 fitted d50 on H ≤ 20 only. The lvr fallback for Approaching never binds (MATH AI-7). | 4.56 / 5.05, marked as extrapolated, with the fallback described as dead (§6.2, §8.3; DOL §8.5) |
| M-17 | L | **N11 printed a constant threshold.** "Needs ≤ 3.4" holds only at lvr 0; the threshold runs 3.02-3.81 for lvr from +0.3 to −0.3 (MATH AI-16). | Computed live (§12.3) |
| M-18 | L | **The weekend example was rounded down.** A weekend six bars after entry costs 0.139 R, not "≈ 0.13". | 0.14 R (0.139) (§11.2) |
| M-19 | L | **A DOL label prior was unreachable.** "Prior ≈0.59" for a 1.8-ATR PDH at H = 60 cannot occur: the RESEARCH curve gives 0.68-0.71 and p₀ gives 0.71. | DOL §10.5 table: prior ≈0.68, shift −0.05, reach ≈0.63 |
| M-20 | L | **The b > a property was overstated.** MATH F-60's "every marker has b > a" needs the stop pool to be a rankable candidate; a Touched pool or one inserted at t can break it. E[gross R] = 0 does not depend on it. | Condition stated (MATH F-60) |
| M-21 | L | **Availability arithmetic was missing.** Clause (c)'s n assume S = 0 exactly; a calibrated display passes with probability ½ only at 1,199 / 7,536 / 12,848. With per-cell equivalence, W_cal = 10,000 supports K4 only for deff ≲ 4.6 at ≈ 7 probes per issue bar (20,000: deff ≲ 8.3). The data-limitations table counted n once. | §10.4 and §10.5 notes; MATH B12.3, F-47 and EX-19; DATA_LIMITATIONS §6 row: ≈ 3,100 / 11,700 / 19,800 bars at deff 1 / 5 / 8 |
| M-22 | L | **VALIDATION text errors:** P6-S1 "11,573" is 10,573 after the skip plus the 1,000-bar skip; the VP-0e range EX-21 should be EX-30; the X-PATH U0 trigger was stale. | Corrected |

### Residual concerns (not fixed; owner in brackets)

1. **K4 will be rare, and that is now honest rather than optimistic.** Every cell must be certified on its own, so K4 needs W_cal above 10,000 once deff ≳ 4.6, and it is OFF in thin session buckets. Real deff is unknown. The simulation gives 2.2-3.8 for the probe layout alone (up- and down-side residuals of one path cancel) and 8.6-8.9 with a persistent regime-level bias. A regime-switching P6-P1 simulator, where ATR lags realised volatility, will produce per-tercile miscalibration of the regime-blind p₀ by itself. K4 may stay OFF on most charts [P6-P1; lead architect for the W_cal default].
2. **Clause (f) on the selected targets is still a fail-open "not proven" guard.** Role-1 probes are the lowest occupied bucket's, so their bias is largely the bucket's, which OE50 corrects, but not entirely. P6-P1 now reports a role-1 pattern; if it false-labels > 2%, (f) becomes an equivalence [P6-P1].
3. **The CS is only asymptotically anytime-valid.** V is estimated, and Bernoulli residuals are not exactly sub-Gaussian with variance V. The simulation shows V under-states Var(S) by 5-9% at W_blk 120-400 bars (CS ≈ 3-5% narrow). P6-P1 measures the resulting false-label rate [P6-P1].
4. **The on-chart verdict can almost never fire.** At 300 records per ledger the difference CS is ±0.26 R. The user guide must say it reads INCONCLUSIVE with its MDE, and that harm is judged offline (P6-M1). P6-M1 itself detects (80% power, the 0.02 R margin included) only harm of ≈ 0.25 / 0.15 / 0.09 R at 300 / 1,000 / 3,000 markers per ledger, not "≳ 0.1 R" as first written (corrected in RT_math pass 2) [user guide; Phase 6].
5. **DOL AI-11 is an evidence tension, not an arithmetic error.** The Approaching threshold under p₀ (0.4216·√H) and E6's d50 (0.33·H^0.57) differ by +0.07 to −0.44 ATR over H = 20-120, and both are extrapolations beyond H = 20. The only direct evidence is at H = 60, from E3 B.7 5m (3.40 vs p₀ 3.27), and it sides with E6. The threshold is a permission, not a displayed probability [lead architect; DOL-P2].
6. **Survival-weighted break costs (CRR′) use E12's per-position defaults g_j whatever the stop distance.** P_thr falls as b grows, so wide stops are over-charged and tight ones under-charged. P6-B1 now has a precision rule [P6-B1].
7. **Two things remain unvalidated:** √k interpolation (NOT RUN in E1; P6-F1), and the meaning of FQS (K1, FORECAST FI-15).
8. **Pending verifications** still behind the quoted numbers: [P-E2] (E2 has no written results section; its CI is trade-level), [P-E17] (T6 sentence, horizon rules, shock window; resolved 2026-12-05 after E17's R10: the T6 sentence now gives 22 of 32 and H = 40, the 1h usable set is 20-120, the shock window stays a permission resting on descriptive evidence), [P-E11], [P-E10], [P-E14], [NR-E13] (these four were resolved after this review: E10 and E11 VC on 2026-12-04; E14 VC in PineTS only, TradingView NOT RUN; E13 VC on DOL v2, not yet run on APEX; §1.3, §20.1). Nothing in this review depends on them, except the cell for the marker "Tested" text.

**Verdict: PASS WITH FIXES.** The mathematics of the priors, race, survival, cone and costs is correct and matches the evidence. Three high-severity defects are fixed in place:
- the K4 gate's fail-open cell clauses (it would have shown miscalibrated "%" labels);
- the fixed-contract cost bands (2.4× too lenient);
- the gap-window exclusion (a cone narrower than the tested one).

The validation plan is now internally consistent. Its kill rule is honest about its limited power.

### Second pass (RT_math, 2026-12-04)

- **Why there is a second pass:** this RT_math task was started three times. The first run wrote everything above. The second left `apex/APEX_TESTS/math/rt_math2_checks.py` (checks R2-1 to R2-9) but applied no edit. This pass re-ran that script, extended it (R2-10 to R2-14), checked each candidate against the text, and applied the fixes below. Output: `apex/APEX_TESTS/math/rt_math2_checks.out.txt` (fixed seeds; reproduces exactly).
- **Not run:** no experiment was re-run. Simulations are reduced models (zero drift, Brownian paths, iid residuals), not market evidence. `apex_math_reference.py` is unchanged, so MATH's SHA-256 prefixes stay valid. Every edit is tagged "RT_math pass 2".

| # | Sev. | Finding (with the arithmetic) | Fix (where) |
|---|---|---|---|
| M-23 | M | **The race display mixed a conditional and an unconditional number.** "▲ first ≈0.64 … neither ≈0.22" shows P↑ = Π↑/(Π↑ + Π↓), conditional on a decided race, beside the unconditional N. A reader infers ▼ first = 1 − 0.64 − 0.22 = 0.14; the truth is Π(b, a) = 0.281 (a = 3.226, b = 5.034, H = 60: Π↑ 0.499, Π↓ 0.281, N 0.220; R2-1). This breaks the typed-number rule for a K3 value | Display is the joint triple "▲ first ≈0.50 · ▼ first ≈0.28 · neither … ≈0.22", which sums to 1. P↑ appears only in Debug, labelled "of races decided" (§8.5; MATH F-34; DOL §11 row and reaction-odds rule; FORECAST display table; REGISTRY DOL-08) |
| M-24 | M | **The zero-edge drag counted gap risk as a cost.** drag_R = −CRR′ includes Σ N·g. But O7 fills a gap through T at the open, as it does a gap through I, so MATH §A3's optional-stopping result E[R_gross] = 0 holds with breaks in the horizon. Simulated with a 1.5-ATR gap at bar 6: E[gross R] = −0.0016 ± 0.0025, while the one-sided excess beyond the stop is 0.041 R (R2-2). E12 T3d validated the drag as −c/(S + c), with no break term (REGISTRY RSK-03). N13 said a POOR trade "loses ≈ 0.14 R to costs alone" even when the 0.14 was a weekend gap term | drag_R = −CRR. The break term is the separate readout gap_R = CRR′ − CRR, "gap risk beyond the stop (a tail, not an average cost)". The CRR′ **gate is unchanged**: E12 C5's tail-risk permission is kept as a declared choice (§11.2, §12.3 N13; MATH F-57, EX-10; REGISTRY RSK-07; VALIDATION VP-D8 now predicts −CRR; BUILD_PLAN S13 `gapR*`) |
| M-25 | M | **The placebo was not permission-matched, so the verdict leaned toward BEATS.** The placebo opened on every data-clean slot, while markers must pass CRR′ < 0.05. Under zero drift E[net R] = −CRR per record, so E[marker − placebo] = CRR̄_P − CRR̄_M > 0 with no directional content. A reduced model gives +0.012 R (identity +0.017 R; R2-10) against the 0.02 R materiality margin. The same bias pushes the offline KILL rule toward "not harmful", so a protective rule failed open | The placebo opens only where Q, V and both C checks hold for its own side and geometry (skipped slots counted). The verdict and P6-M1 compare **R before costs** (net R + CRR_i), which removes the cost mix exactly. Each ledger's net R stays on its own line; the cost-mix offset is a Debug readout (§12.8, §19.2; MATH F-65, F-67; VALIDATION P6-M1) |
| M-26 | M | **The MDEs omitted the 0.02 R margin, and the power claim was optimistic.** KILL needs Δ̂ < −0.02 − 1.96·SE, so its 80%-power MDE is 0.02 + 2.80·SE: 0.42 / 0.25 / 0.15 / 0.09 R at n_M = n_P = 100 / 300 / 1,000 / 3,000 (R2-11). The plan said "protects against harm ≳ 0.1 R", which needs ≈ 2,450 markers per ledger, more than D1-D3 yield per TF group at P6-M2's rates. The on-chart MDE is 0.02 + h + 0.84·√V̂ (EX-28: 0.32 R, not 0.30) | Formulas and statements corrected (VALIDATION P6-M1 verdict and power; MATH F-67, EX-28; §12.8; residual concern 4 above) |
| M-27 | L | **The anytime guarantee on sliding windows was unquantified.** 𝒲 and the 300-record ring slide. Under H₀, the chance of ever crossing rose from 1.8% over one 14,000-record window to 3.5% over four, against 1.8% for a cumulative sum (R2-8): still below α for ≤ 40,000-bar charts, but growing with length | Quantified as note (iii) in §10.5 and in §12.8. P6-P1 reports the false-label rate against windows elapsed (VALIDATION §5 item 5). Already listed as provisional in §19.1 |
| M-28 | L | **The NONE label overstated the wait for a band.** It printed 3·(10·H − size(R_{H,g_t})), the bars until the *current tercile* reaches PROVISIONAL. A U0 band appears at a pooled count of 10·H, i.e. after 10·H − Σ_g size bars: 100 vs 1,290 bars at H = 60 with 500 pooled and 170 in the tercile (R2-6) | NONE label uses 10·H − Σ_g size. The per-tercile count stays the N7 marker reason (§9.2; FORECAST §3.6) |
| M-29 | L | **A DATA_LIMITATIONS §6 row was stale.** The 2 pp-bias row still read "deff 1 only" in every column after the per-cell rule. 2,361 records per tercile need ≈ 5,630 bars, so a 5,000-bar chart cannot reach K4 (it would need deff ≲ 0.9), and the default window allows deff ≲ 1.8. The 5,000 column of the S = 0 row is deff ≲ 2.3, not "deff 1 only" (R2-14) | Both rows corrected |
| M-30 | L | **One cone-history figure was too high.** NORMAL at H = 20 is 76·20 + 500 = 2,020 bars, printed ≈ 2,100 (DATA_LIMITATIONS already had 2,020; R2-13) | ≈ 2,000 (§9.2) |
| M-31 | L | **A symbol collided across sections.** §10.5 defined V with "E_g" without saying it is a residual sum, two sections after §10.3's E_b = Σ p_prior. Read as expected hits, V measures block-size spread, not calibration error | Defined as E_g = Σ(y − p̂) = §10.4's S_g (§10.5) |

**Re-checked in this pass, and consistent (no change):**
- **Window sizing:** §10.4's per-cell W_cal figures: 11,100 / 19,200 (S = 0), 16,200 / 27,500 (even chance), deff ≲ 4.6 / 8.3. DATA_LIMITATIONS' 3,100 / 11,700 / 19,800 (clause (a)'s 500 issue bars bind at deff 1).
- **Coverage ring:** N_cov = 250 / 334 / 300 / 286 / 313 / 300 for H = 20 … 120. The Wilson detection limits at n_eff 25 and 50 are ≤ 0.643 / ≥ 0.957 and ≤ 0.689 / ≥ 0.911.
- **Mock-up intervals:** Wilson 11/26 [0.255, 0.611] and 12/31 [0.237, 0.562]; CS half-width 0.57 R at n 26.
- **Constants:** p₀ = 0.95 at d = 0.304 ATR (H = 60), which matches the f_pot tie note; survival N(24; 2, 2) = 0.0707, N(6) = 0.617, N(15; 1.8, 2.1) = 0.189.
- **P6-M1 arithmetic:** fixed-sample half-widths 0.160 / 0.088 / 0.051 R, KILL at Δ̂ < −0.11 R for n = 1,000, and ≈ 17,400 markers per ledger for a −0.05 R effect (this one already included the margin).
- **Learner and gate:** OE50 = the Beta-binomial posterior-mean shift; PAV on shifts gives a monotone p_disp; the slope band [0.8, 1.25] = [0.8, 1/0.8] with OFF at [0.75, 1/0.75]; the mixture CS boundary; EM_H fallback 0.42156·√H.

**Residual concerns added by this pass (owner in brackets):**
9. **CRR′ still gates on a tail whose expected cost is zero.** A weekend six bars into a = b = 2 ATR adds 0.139 to CRR′ (POOR), while the expected net R stays −CRR. That is E12 C5's deliberate tail-risk permission, now labelled as such. P6-B1 tests the tail's size. If the user wants permissions to depend on expected cost only, the gate becomes CRR [lead architect; user guide].
10. **"BEATS" now speaks about selection before costs.** The user guide must say that the verdict compares markers with random entries under the same permissions before costs, and that each ledger's net line carries the costs [user guide].
11. **The permission-matched placebo opens fewer records**, so n_P and the verdict's power fall further. P6-M1 reports n_P and the skipped slots [Phase 6].
12. **N7 can mislead in U0.** "not enough history for a range" also fires while a U0 band is drawn; "… for a regime-adjusted range" would be exact [FORECAST owner].
13. **The P6-M1 MDE stays large.** At the marker counts D1-D3 can yield, it is ≈ 0.15-0.4 R. The kill rule catches gross harm only; "INCONCLUSIVE (MDE x R)" is the expected Phase 6 result [Phase 6; user guide].

**Verdict after the second pass: PASS WITH FIXES.**
- The core mathematics (priors, race, survival, cone, gate arithmetic) stands.
- This pass fixed three medium defects of honesty or statistics:
  - a displayed race whose numbers implied a wrong third probability;
  - a gap tail presented as an expected cost;
  - a placebo comparison that leaned toward BEATS and failed open on the kill rule.
- It also put the materiality margin back into every MDE. None of these changes a user decision or a gate threshold.
