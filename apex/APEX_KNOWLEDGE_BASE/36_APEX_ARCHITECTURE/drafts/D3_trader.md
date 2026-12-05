# D3 · APEX ∞ architecture draft, trader-UX lens (R1 professional futures trader + UX)

- **Status:** Phase 4 draft 3 of 3, for the judge panel. Written 2026-12-03. It is not the final `APEX_ARCHITECTURE.md`.
- **Binding input:** `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (236 rows, conflicts C-01 to C-31, Part 3 minimal-sufficient model, Part 3.12 marker rule). This draft follows it. Every place where it deviates is listed in Part 16 with the evidence that justifies the deviation.
- **Governing specs:** APEX ∞ (`dev-notes/brief/APEX_INFINITY_SPEC.md`), Parts I, XIII-XVIII, XXV-XXVII and XXIX; APEX ULTIMATE (`APEX_ULTIMATE_SPEC.md`) where not overridden, in particular its §13.3 (signal states), §14 (forward path), §17 (clean chart) and §18 (alerts). Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- **User decisions (2026-12-01, binding):**
  1. BUY/SELL markers are "rare + qualified". They appear only when the liquidity-draw, volatility and cost checks all line up. The chart is NEUTRAL most of the time. Each marker states its tested track record.
  2. The default chart is clean: one marker type, one forward path, minimal DOL information. The bias table is OFF. A one-click "Classic DOL look" preset restores the old look.
  3. Marker colours are green/red by default, with blue/red as a setting.
- **Lens:** what the trader sees and does. Part 2 covers all 26 modules of APEX ∞ §21 briefly (inputs, outputs, state, dependencies, and a cycle-free order). Parts 3-14 go deep on the trader-facing product: the Clean chart, the marker, the path, the minimal DOL information, the display modes, the Classic preset, FAST vs BALANCED, the style templates, alerts, abstention reasons, data-quality status and the typed-number grammar.
- **Other drafts:** D1 (Pine lens) and D2 (quant lens) exist in this folder. I read them after forming the trader design, to name agreements and disagreements. Where I agree, I say so briefly and do not repeat their engineering detail. Where I disagree, Part 16 says why.
- **Notation:** `[E12 C2]` = experiment report and section; `[L204]` = ledger row; `[C-08]` = ledger conflict; `[A12 §3.20]` = atlas doc 12, section 3.20; `[UX 1.11]` = `dev-notes/study/ux_design.final.md` §1.11; `[BEH 0.5]` = `dev-notes/study/x1_behavioral.md` §0 item 5; `[WI C4]` = `apex/research/WORKSPACE_INSPECTION.md` §6 conflict C4.
- **Verification status used here** (read 2026-12-03, about 22:00 UTC):

  | Exp | Status | What in this draft is provisional because of it |
  |---|---|---|
  | E1, E3, E4, E5, E6, E7, E9, E12, E15, E16 | R10 verified with corrections (VC) | — |
  | **E8** sessions | **VC** (R10.6 landed after the ledger was written: "no verdict changes"; Tokyo step +0.384 → +0.379; level-type effects below about 5-8 pp not excluded) | nothing; session templates are no longer provisional |
  | **E2** BUY/SELL baselines | **P** (R10 scripts ran, `out/r10/adversarial.log` says all adversarial tests pass; no written verdict) | the static track-record sentence on every marker (§3.2.6) |
  | **E10** volume | **P** | volume-trust chip wording (§11) |
  | **E11** MTF, intermarket | **P** | BALANCED abstention on full HTF opposition (§7); the "HTF opposed" reason code |
  | **E14** Pine prototypes | **P**; TradingView compile, Bar Replay and realtime alerts **NOT RUN** | every Pine mechanic behind the drawings and alerts (§3, §9) |
  | **E17** horizons, targets | **P** (TEST evaluated twice, disclosed) | horizon Auto rule, 15m restriction, per-H tables, invalidation rule (§3.3, §8) |
  | **E13** stress suite | **NOT RUN** | release; any "no repaint" wording shown to the user |

---

## 0. Summary: the product in twelve lines

1. **The default chart answers three questions at a glance.** Is there a qualified draw right now (almost always: no)? Where is the nearest liquidity above and below? How far can price plausibly go over the next H bars?
2. **Saturated green/red (or blue/red) means one thing only: a qualified draw state is live.** Everything else on the Clean chart is muted. A phone user who acts on colour sees colour only when all permission checks line up, and that state is labelled "not an edge".
3. **The marker** is a small "▲ BUY" / "▼ SELL" label at the close of the confirming bar. It never moves and is never backdated. It fires only on a transition into the qualified state, at most once per (side, liquidity level). Its tooltip and its alert carry the plan geometry (target, invalidation, costs, R:R, break-even rate), the tested record ("rules of this kind showed no edge after costs") and this chart's live record next to a placebo record.
4. **Every marker gets an outcome tag** where it resolved: ✓ target, ✕ invalidated, "EXP" expired, "↺" replaced. Misses are exactly as visible as hits.
5. **The one forward path** is the zero-drift median of this chart's own past H-bar moves (it sits at the last close), drawn dotted for H bars, with a light 80% range fan around it. It is grey in NEUTRAL and takes the marker colour while a qualified state is live. Its label reads "Scenario, not a forecast". When the scenario's boundary is traded through, the path turns grey and dashed and an "✕ invalidated" tag is printed at that bar.
6. **Minimal DOL information** is two quiet lines: the leading buy-side target and the leading sell-side target, each with its type, its distance in ATR and its Draw Score ("PDH ▲ 1.8 ATR · DS 74"). After this chart passes the calibration gate, the Draw Score is replaced by a calibrated probability ("PoT 60b 64% ±6").
7. **One status line** (the path label) states the state and, in NEUTRAL, the first reason no marker can appear: "NEUTRAL · cost POOR (CRR 0.14)". A data-quality chip appears in the corner **only when something is wrong**.
8. **Typography encodes the number type.** A "%" sign appears only on calibrated probabilities (K4) and realised records (R, always with n). Draw Scores (K2) are bare integers. Model estimates (K3) and feature scores (K1) never appear on the Clean chart. Every tooltip opens with its evidence level and number type.
9. **Detailed** adds both target zones, the top targets per side, the invalidation line, the gate checklist, regime, tradeability and event chips, session and HTF levels (toggles), the range self-check and the outcome traces. **Debug** adds the dashboard of gate clauses, scorecards, ledgers, the placebo comparison and resource counters.
10. **"Classic DOL look"** is one input. It turns on the "Timeframe | Bias" table, ONE dashed neon target zone with a glow core, the dashed tether to "Target: <type> / Draw Score n" (or the calibrated PoT after the gate), and the dark-green iFVG boxes. Markers and path keep their own switches.
11. **FAST vs BALANCED** differ in five concrete, evidence-backed ways (confirmation bar, HTF full-opposition abstention, MARGINAL cost, provisional range, target-switch hysteresis). Neither changes any probability and neither is called "more accurate".
12. **Alerts** follow APEX ULTIMATE §18 minus the STRONG tiers (no evidence for "strong"). They fire on confirmed transitions only, at most one bundled `alert()` per bar, de-duplicated by (class, side, level, scenario).

---

## 1. Trader-UX principles (each traced to evidence)

| # | Principle | Why (evidence) | Where it is applied |
|---|---|---|---|
| P1 | **Three questions at a glance:** qualified draw? liquidity up/down? plausible range? | These are the only things APEX can say honestly. Distance and volatility carry the reach information [L Part 3; E3; E15]; the range is the one forecast component estimable honestly [E1 §11]; direction has no skill [E1; E9; E15 (b); E17 T1]. | §3 |
| P2 | **Saturated colour = qualified state only.** Map elements are muted. | A unique-luminance target is found pre-attentively in about 200-250 ms; clutter slows search [UX 0.7]. False alarms reduce compliance ("cry wolf") [UX 1.11]. The user reads on a phone and acts on colour alone [WI §5.6]. | §3.1, §3.4, §13 |
| P3 | **The format of a number tells its type.** | Users read more decimals as more confidence [UX 1.10]; the spec requires every number to carry its kind [∞ §17; ∞ §1.3]; decision aids without reliability cues cause automation bias [BEH 0.6]. | §12 |
| P4 | **Silent when fine, loud when not.** The data-quality chip shows only when a subsystem is degraded or blocked. | Clean-chart rule (∞ §23, U §17) and the need to make missing data visible (∞ §22.3). | §11 |
| P5 | **Bar-close values only.** Nothing on the default chart moves tick by tick. | The live PoT moves a median 10.9 pp inside one bar and crosses 70% inside 27% of bars; frequent feedback lowers professionals' risk-taking quality [BEH 0.5]. Live sweeps close back inside 49-51% of the time [E6 B.4]. | §3, §7, §9 |
| P6 | **Misses as visible as hits.** | Outcome and hindsight bias make users overrate tools from what they remember seeing; v2 ghosted only hits [BEH 0.7; L221]. | §3.2.7 |
| P7 | **Every "no" has a reason.** | NEUTRAL is a first-class output (∞ §1.2, §19.3). A silent chart is read as broken (WI §5.6: the user "wants to always see where price is going"). | §10 |
| P8 | **Redundant encoding:** colour + glyph + word + position. | Red-green CVD affects about 8% of European men; dichromats see the v2 bias pair at ΔE 17 [UX 1.8]. Red means "up" in East-Asian convention [UX 1.7]. | §13 |
| P9 | **Phone-first.** The label text alone must be enough to act safely; the alert carries the record. | The user is often on a phone [WI §5.6]. Whether TradingView mobile shows label tooltips is **unverified**, so nothing honesty-critical lives only in a tooltip. | §3.2, §9 |
| P10 | **Settings change participation and geometry, never claimed accuracy.** | BALANCED only reduces participation (per-trade net R changes ≤ 0.05 R; waiting costs ≈ 0.4 R per confirmed trade mechanically) [E16 B.7]; spec: "do not assign invented probability percentages to these modes" (U §13.3). | §7, §8 |
| P11 | **The chart never tells the trader to enter.** It shows the map, the range, the plan geometry and the permission state. | No setup beats random after costs [E16]; destination ≠ direction ≠ entry [L159; ∞ §35.23]. | everywhere |

---

## 2. The 26 modules (APEX ∞ §21): contracts and a cycle-free order

The engineering detail (types, arrays, step order, request plan) is in D1 §2-6 and D2 Part 2, which I accept unless Part 16 says otherwise. This section fixes what each module owns and what it exposes to the trader.

### 2.1 Module contracts

Notation: "→" lists consumers. "Trader sees" names the visible or alertable output (C = Clean, D = Detailed, G = Debug, A = alert, W = data window).

| # | Module | Inputs (source) | Outputs (→ consumers) | State | Trader sees | Must not |
|---|---|---|---|---|---|---|
| 01 | Data Integrity | OHLCV, time, `syminfo.*`, `chart.is_standard`, M02 units, warm-up counters | `dq` per subsystem (OK / DEGRADED / BLOCKED / WARMING), gap-bar flag, volume trust wV, non-standard flag, delayed flag (realtime only), integrity-in-horizon flag → M03-M26 | warm-up counters, zero-volume run counters | the data-quality chip (C when not OK; D always), reason codes N0-N3 | treat missing as negative [L11] |
| 02 | Instrument Normalisation | OHLC, `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.type` | ATR14, ATR100, lvr, blended unit u, tick value, price↔ticks↔points↔ATR converters → all | none beyond the RMAs | distances in ATR and points; tooltips give ticks and cash per contract | fixed point thresholds [L6] |
| 03 | Market Structure | OHLC, M02, M13 HTF tuples | confirmed pivots (p = 3 internal, p = 5 swing, leftmost wins), BOS/CHoCH by close, protected/weak references, structure state per TF → M04, M18, M22, M25 | pivot rings, protected refs | Classic table rows; D structure labels (toggle); invalidation geometry | any directional weight [L25, L34] |
| 04 | Liquidity Database | M03 swings, M07 FVG edges, M12 session H/L, M13 PD/PW/PM and HTF swings, M02 | candidate records (id, source, side, price, bounds, formation and confirmation time, age, touches, region id, distance in ATR and ticks, state) → M05, M06, M17, M22 | bounded pool (40) + external registry (60) | the targets' type names and prices | type or tier weights [L36-L56] |
| 05 | Liquidity Clustering | M04 | price-region objects (one per price area; member list; confluence count at weight 0) → M17, M25 | region map | "PDH +2" type suffix; member list in tooltip | stack or confluence strength [L58, L60] |
| 06 | Liquidity Lifecycle | M04/M05, M02, M01 gap flag | 14-state machine per candidate (E6 Part D): touched, swept, rejected/reclaimed (N = 3), accepted (K = 3), failed breakout (M = 11), consumed, ejected; approaching band → M17, M19, M24, M25 | per-candidate state, bars-since | "✓ swept" state on target labels; sweep/reclaim alerts (opt-in) | reversal or continuation credit [L67, L68] |
| 07 | Imbalance Engine | OHLC, M02, M03 displacement attribute, M13 HTF FVG | FVG records (bounds, CE, mitigation), void merge, iFVG, optional OB/breaker → M04, M25 | zone pools | iFVG boxes (Classic), FVG/OB boxes (D toggles) | quality or ICT-time weights [L78, L88] |
| 08 | Trend Engine | M02 | one descriptive trend state (ER20 with hysteresis), stretch descriptor; drift = 0 → M16, M18, M26 | ER hysteresis state | D regime chip "trend: up (descriptive)" | votes, learned weights, drift [L89-L96] |
| 09 | Volatility Engine | M02, M12 time-of-day slots | ATR percentile (500 bars; TOD-deseasonalised on ≤ 1h), Hys-B state, tercile g, shock flag (TR ≥ 3 ATR) → M16, M17, M20, M23 | percentile ring, Hys-B state, dwell counter | D chip "VOL NORMAL (pct 54)"; reason codes N9-N10 | breakout bonuses, logic switching [L97-L107] |
| 10 | Volume Engine | volume, M01 wV, M12 slots | RVOL (same-slot median), THIN flag → M11, M22, M25 | slot medians | D context only (labelled "estimate"); THIN feeds the cost multiplier | any weight, order-flow claims [L108-L119] |
| 11 | Auction Engine | M10, M12, optional intrabars | optional VA/POC estimate rows → M25 | profile cache (OFF by default) | D optional context row | targets from POC/VA [L114-L116] |
| 12 | Session Engine | `time`, template (IANA zones), M01 | session windows with exactness flag, session H/L with confirmation time, scheduled breaks, thin windows, open-volatility window → M04, M09, M10, M22 | session trackers | session level lines (D toggle); "open volatility window" chip (D) | killzone affinity, hierarchy [L124, L128] |
| 13 | Higher-Timeframe Engine | `request.security(expr[1], lookahead_on)` tuples per context TF, auto-fit ladder | HTF structure state rows with q_k, PD/PW/PM levels, HTF swings and FVGs, MTF consensus A_c → M03, M04, M18, M23, M25 | last valid tuple per TF | Classic table; D HTF levels; reason code N12 | provisional reads in any decision [L136] |
| 14 | Intermarket Engine | optional reference symbol (OFF), event list text area | reference freshness q_ref (OFF by default), parsed event windows (tier A-FOMC / A / B) → M22, M23, M24, M25 | parsed event array | event chip; reason codes N4-N5; optional "event inside horizon" alert | direction terms [L140-L146] |
| 15 | Feature Registry | typed outputs of M01-M14 and M16 | one registry row per feature: value, type (L1-L5, K1-K4, R), dq state, warm-up, weight (0 for all directional groups) → M17-M26 | none (a typed view) | tooltip type tags; data-window titles | weighted directional sums [L236] |
| 16 | Regime Engine | M09, M08 | regime labels (descriptive) → M23 (EXPANDED gate only), M25, M26 | label hysteresis | D chip | switch any logic except the EXPANDED permission gate [L102-L103] |
| 17 | DOL Ranking Engine | M04-M06, M15 (d, lvr), M21 prior tables (static) and M21 learned shift **read from the previous confirmed bar** | per side: ranked candidates by K3 reach P(touch within H), leading target with 2-bar challenger (1 bar in FAST), Draw Score (K2), zero-drift race P(side first) (K3), "neither within H" → M18, M20, M22, M23, M24, M25 | leading-target ids, challenger counters, DS ring (500) | the two target lines and labels (C); top-N per side (D) | pillar scores, D vector, type weights [L150-L152] |
| 18 | Directional Engine | M03 state, M13 A_c, M17 race | descriptive states only: structure state, MTF consensus readout, first-touch geometry → M23 (A_c for BALANCED), M25, M26 | none | Classic table values; D "first-touch geometry ≈0.64 est." | any probability of direction [L177] |
| 19 | Setup Engine | M03, M06 events | recognised setup names as context with per-chart ledger → M25 (D), M26 | setup ledger ring | D reason codes ("sweep and reclaim of PDL") | BUY/SELL from setups [L178] |
| 20 | Forecast Engine | M02 ATR, M09 tercile, residual rings per anchor k and tercile (W_g = 33·H), M17 targets (for the in-range percentile) | zero-drift median path, q10/q50/q90 at anchors (√k interpolation, provisional), cone status (NORMAL / PROVISIONAL / NONE), live coverage, FQS (K1) → M23, M25, M26 | rings + sorted mirrors | the path and the 80% fan (C); coverage self-check (D) | drift, target-bent paths [L189-L202] |
| 21 | Calibration Engine | resolved reach probes from M17 (cohort-delayed at t + H), marker outcomes from M23, shipped prior tables | OE50 level shift per bucket, K4 gate status per outcome and H, intervals, scorecards → M17 and M23 **on the next bar** | bounded probe queue, bucket sums, gate clause states | the switch from "DS 74" to "PoT 60b 64% ±6"; D/G scorecards | isotonic recalibration, `f_calMult`, a % before the gate [L161-L176] |
| 22 | Risk Assessment Engine | M17 leading targets, M03/M04 structural stop, cost inputs/presets, M12 breaks and thin windows, M14 events | tradeability state (INCOMPLETE / POOR / MARGINAL / OK) per side with the worst reason, CRR, CMR, RR_net, BE_net, gap-risk flag → M23, M24, M25 | none (recomputed at each confirmed bar) | D tradeability chip; marker tooltip plan; reason codes N5-N8 | TQ, EV, Kelly on chart [L205, L210] |
| 23 | Signal Engine | M01 dq, M09/M16 state, M17, M18 A_c, M20 cone status, M22, own previous state | state machine NEUTRAL / QUAL_BUY / QUAL_SELL; transitions; scenario records (target, stop, start, H); outcome resolution; first failing gate (reason code); marker ledger and causal placebo ledger → M21, M24, M25 | `var` state, scenario record, cooldown counters, (side, level) marked set, ledgers | markers, outcome tags, path colour, status line | edge claims, STRONG tiers [L180-L188] |
| 24 | Alert Engine | M23 transitions, M17 target events, M06 lifecycle events, M14 event windows, M01 dq | at most one bundled `alert()` per confirmed bar + per-class `alertcondition()` booleans; dedupe keys → user | last key per class | alerts (A) | intrabar alerts by default [L213] |
| 25 | Visual Engine | everything above, read on the last bar | all drawings, tooltips, chips, table, data-window plots | object pools and handles | everything visible | L5 wording, live values in the default view [L223-L224] |
| 26 | Debug and Diagnostics | everything above | dashboard, candidate-pool lines, log trail, resource counters | log ring | G only | — |

### 2.2 Order of evaluation on a confirmed bar (a DAG)

```
M02 → M01 → {M12, M13, M14} → {M08, M09, M10} → M03 → M07 → M11 → M04 → M05 → M06
    → M16 → M15 → M17 → M18 → M19 → M20 → M22 → M23 → M21 (learn) → M24 → M26 log
Last bar only: M25 (draw), M26 (dashboard)
```

- **M01 after M02:** the gap-bar and integrity flags need ATR, so the raw checks that need no ATR (chart type, volume trust, warm-up) run in M01's first half and the ATR-based flags in its second half. Neither half reads anything downstream.
- **Apparent cycles and how they are broken** (the same approach as D1 §2.3):
  1. M17 ↔ M21: M17 reads the learned shift and the gate state that M21 wrote on the **previous** confirmed bar. M21 learns after M23 on the current bar.
  2. M23 ↔ M21: marker outcomes enter M21 only when they resolve, which is always on a later bar than the marker.
  3. M23 → M20 colour: M20 computes geometry only. The colour is decided in M25 from M23's state. M20 never reads M23.
  4. M23 → M23: the state machine reads its own previous state (`var`), which is not a cycle.
- **No feature is computed twice** (∞ §21): ATR14, ATR100, lvr and u live in M02; the tercile in M09; distance in M17 from M02 units; structural stop geometry in M03/M04, read by M22 and M23.

---

## 3. The default Clean chart (what the trader sees on first install)

### 3.1 Screen inventory

A dark chart, MNQ1! 5m, Day Trading, BALANCED, H = 60, in the usual NEUTRAL state:

```
                                                        ┄┄┄┄┄┄┄┄┄┄┄┄┄┄  PDH ▲ 1.8 ATR · DS 74
       │                                         ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
     │ ││   │                              ░░░░░░
   │ │  │ │ ││ │                     ░░░░░
  ││         ││││  │ │  · · · · · · · · · · · · · · · · · · · · · · · · · · ·  NEUTRAL · 60 bars
 ││              │ │      ░░░░░                                               cost POOR (CRR 0.14)
 ▲BUY                         ░░░░░░
                    ✓                    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
                                                        ┄┄┄┄┄┄┄┄┄┄┄┄┄┄  ASIA L ▼ 1.1 ATR · DS 88
                                                                         [◐ costs ESTIMATED]
```

| Element | Object | Default | Colour and style | Why it is there |
|---|---|---|---|---|
| Markers | label (pool of 50, FIFO) | ON | solid green #00C853 / red #FF1744 (blue #2962FF / red as a setting); text "▲ BUY" / "▼ SELL"; `size.small` | user decision 1; ∞ §23.2 |
| Outcome tags | tiny label at the resolution bar (pool of 50) | ON | grey text: "✓", "✕", "EXP", "↺" | P6 |
| Forward path | 1 polyline, H + 1 points | ON | dotted, width 2; grey #8A8F98 in NEUTRAL; marker colour while a qualified state is live | ∞ §23.1; U §14 |
| 80% range fan | 1 closed polyline with fill | ON | fill at 90% transparency in the path colour; no border | E1 §11.2; ∞ §23.1 "optional uncertainty" (Part 16, D-T6) |
| Status line (path label) | 1 label at the path's label position | ON | text in the path colour on a dark translucent box; two short lines | P7 |
| Leading buy-side target | 1 line + 1 label (setters) | ON | thin dashed line, buy-side tint at 55% transparency; text at 30% | user decision 2: minimal DOL info |
| Leading sell-side target | 1 line + 1 label (setters) | ON | as above, sell-side tint | same |
| Active plan lines | target emphasis + invalidation line + label | only while a qualified state is live | target line goes solid in the marker colour; invalidation line dashed grey with "INVALIDATION 21,346.25" | U §14 Q4; ∞ §16.4 |
| Data-quality chip | 1-cell table, bottom right | only when dq ≠ OK | amber ◐ for DEGRADED, red ● for BLOCKED, grey ○ for WARMING | P4; ∞ §33 "data-quality status" |
| Bias table, iFVG, FVG/OB, sessions, structure | — | OFF | — | user decision 2; U §17 |

The legend (status line under the symbol) shows only the indicator's short name: every input uses `display = display.none` and every exported plot uses `display = display.data_window` [UX 0.2].

### 3.2 The rare BUY/SELL marker

#### 3.2.1 What the marker is, in the trader's words

"APEX shows a BUY marker when the nearest liquidity is above price and reachable within your horizon, volatility is normal, costs are small relative to the stop, the data is complete, and (in BALANCED) one more bar has confirmed. It is a qualified state, not a trade signal. Rules of this kind have shown no edge after costs in testing. The marker tells you the conditions you asked for are present; it does not tell you to enter."

Typing: K2 · L4 "qualified draw state" [L180; C-10].

#### 3.2.2 When it appears (the gate)

The marker is emitted at the close of a confirmed bar t, only on a **transition** of the state machine into QUAL_BUY or QUAL_SELL. For side s (BUY shown; SELL mirrors), the state holds when all five checks pass. The first failing check becomes the NEUTRAL reason code (§10).

| Check | Condition | Evidence for the condition (none of it is an edge claim) |
|---|---|---|
| **D · Draw** | (a) a leading target T exists on side s, Active, 0.25 ≤ d(T) ≤ 6 ATR, out of origin lockout; (b) side s is the **leading destination**: the best side-s target has the higher reach estimate of the two sides (with e = 0 this is the nearer target in volatility-adjusted units), after the 2-bar challenger rule (1 bar in FAST); (c) T is **approaching**: its reach estimate within H is ≥ 0.5 (K3, or K4 after the gate); at lvr = 0 this is close to d ≤ d_app(H) = 0.33·H^0.57 ATR (≈ 1.8 / 2.7 / 3.4 / 4.0 / 4.6 / 5.0 ATR at H = 20 / 40 / 60 / 80 / 100 / 120); (d) a structural stop I exists on the opposite side with d(I) ≥ 0.5 ATR | (a) E3 candidate band [L147]; (b) user decision 1 "the liquidity draw lines up" = the draw points to side s; distance is the only ranking information [E3 B.6; L Part 3.2]; (c) E6 T7 d50, universal across 5m-1h [L70]; the compact curve gives p = 0.5 near 3.1 ATR (1h-like) and 3.4 ATR (5m-like) at H = 60, so the two forms agree; (d) A12 §3.14 0.5-ATR floor keeps the boundary out of noise |
| **V · Volatility** | Hys-B state ≠ EXPANDED and not warming up; no shock bar (TR ≥ 3 ATR) in the last ⌈H/4⌉ bars; range status NORMAL (n_eff ≥ 25). FAST also accepts PROVISIONAL (10 ≤ n_eff < 25), labelled | E4 §6.1 [L97]; E17 B3 (cones under-cover after shocks for about H/4 bars) [L101, L195]; E1 §11.5 n_eff rules [L192]; FAST exception: Part 16 D-T2 |
| **C · Cost** | tradeability(s) = OK: CRR = c/S < 0.05 with the structural stop, no tier-A event window on the decision bar or the next bar, no registered event inside the horizon, cost model not INCOMPLETE. Under the "Fixed contracts" sizing basis the ratio is CMR = c/EM_H with OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135 (derived from the CRR bands, not separately tested). FAST also accepts MARGINAL (0.05 ≤ CRR < 0.10, tier-B window, event or scheduled break inside the horizon), labelled. POOR and tier-A windows block both modes | E12 C1-C5 + R10 amendment and sizing qualifier [L204, L206, L145]; user decision 1; FAST exception: Part 16 D-T2 |
| **Q · Data** | dq not BLOCKED and not WARMING: standard chart type; ≥ 513 bars; ATR100 valid; no integrity flag (gap-through, roll or interleaved bar, a hole > 4 h) inside the horizon; HTF rows valid | ∞ §22.3; L11-L19; E14 Addendum A (bar ≥ 513 guard) |
| **M · Mode** | BALANCED: the state held on the previous confirmed bar (the qualifying bar) and still holds now, the current bar closed beyond the qualifying bar's close in the side-s direction without touching T or I (one-bar confirmation), and MTF consensus A_c ≠ −1. FAST: nothing | E16 A.6/B.7 [L182]; E11 §9.2 [L134] (P) |

**Persistence and rarity rules** (outcome-free; ∞ §19.2; E16 B.8; E14 P5):
- **One marker per (side, target level id).** A level that already produced a side-s marker never produces another one. This is the main rarity rule. E16 B.8 found that a transition-defined signal needs almost no cooldown (0-6% duplicates), so the per-level rule does most of the work.
- **Cooldown:** at least 6 bars since the last marker on the same side [E16 B.8].
- **No marker while a scenario on the same side is live.**
- **The opposite side's marker** ends the live scenario as REPLACED (§3.3.5).
- **The delayed-feed check is not a gate.** `timenow` exists only in realtime, so a gate on it would make live markers differ from historical ones (∞ §26.1). It is a chip warning and an alert suffix instead (same as D1 D-1; Part 16 D-T4).
- **An empty event list does not block** but is disclosed on every marker ("event risk unknown") (Part 16 D-T5).

**How rare is "rare"?** It is not guaranteed by evidence, only by the conjunction of gates. Expected order of magnitude from measured shares:
- On 1m E-mini charts the stop is POOR for costs on 51-80% of bars; on 5m 22-49%; 15m 10-27%; 1h 2-14% [E12 C2]. OK is rarer still. On 1m-5m micro futures, costs dominate and markers will be scarce.
- On 1h charts costs rarely bind, so the per-level rule, the approaching clause and the volatility gate carry the rarity.
- The marker rate per 1,000 bars, per TF, is a **Phase 6 acceptance measurement** with a target of ≤ 10 per side per 1,000 bars and ≥ 1 per side per 2,000 bars on 5m-1h CME charts (open question Q9).

#### 3.2.3 How it looks

| Property | Value | Reason |
|---|---|---|
| Object | `label.new` at `bar_index` of the confirming bar, `yloc = yloc.belowbar` (BUY) / `yloc.abovebar` (SELL) | properly located, never overlapping its candle (∞ §23.2) |
| Text | "▲ BUY" / "▼ SELL" | glyph + word = redundant encoding (P8) |
| Size | `size.small` (≈ 10 pt) | "not excessively large" (∞ §23.2) |
| Colour | green #00C853 / red #FF1744 by default; "Blue / Red" setting: #2962FF / #FF1744 (the early engine's phone palette [WI §5.2]); white text on both | user decisions 1 and 3; blue/red also improves CVD separation [UX 1.8] |
| Light charts | the same hues, darker ink for any thin stroke; the label body stays solid | `chart.bg_color` adaptivity [UX 0.3] |
| FAST MARGINAL or PROVISIONAL marker | the same marker with a hollow style (`color.new(c, 70)` body, solid text) and a "·" suffix: "▲ BUY·" | the warning is visible without opening the tooltip (P9) |
| Overlap | at most one marker per bar (the leading side is unique); outcome tags sit at their own bars | ∞ §23.2 "avoid overlapping signals and labels" |
| History | markers are never moved, restyled or deleted except by the FIFO cap (the chart shows the last 50; the record covers the last 200) | ∞ §26 |

#### 3.2.4 Plan lines while a qualified state is live

While QUAL_BUY or QUAL_SELL is live, the chart shows the plan geometry the trader asked for in the past (EE, XAU, ORB: entry, stop and target on the label [WI §5.6, C8]), without sizing and without "enter":
- the target line of side s becomes solid in the marker colour, and its label adds "← target of BUY state";
- the **invalidation line** at I: dashed grey, label "INVALIDATION 21,346.25 · 2.1 ATR";
- the reference price is the marker bar's close (shown in the tooltip, not drawn).

They disappear when the scenario resolves, and the outcome tag stays.

#### 3.2.5 The marker tooltip (frozen at creation, never edited)

```
QUALIFIED BUY STATE: not a trade signal   [L4 model · K2 state]
Draw     toward PDH 21,450.25   +1.8 ATR (+48.00 pts)   Draw Score 74 [K2]
Stop     INVALIDATION 21,346.25   −2.1 ATR (−56.00 pts, structural swing low) [L3]
Costs    CRR 0.03 OK   est. MNQ BASE 6.14 ticks/RT   zero-edge drag −0.03 R [L2]
Geometry R:R net 0.81   break-even hit rate 57% [L2 arithmetic]
Range    80% of closes in 60 bars: 21,180 – 21,620   (target at the 62nd pct) [L2, n_eff 31]
Tested   Rules of this kind showed NO edge after costs:
         toward-nearer-liquidity −0.09 R/trade (n 9,932) [E2 C3, provisional];
         the same target/stop geometry negative in 32 of 32 horizon cells [E17 T6];
         0 of 59 setup types qualified [E16].
Here     last 200 markers: n 14 · target before stop 6/14 [24 – 66%] · mean −0.04 R [−0.31, +0.22] [R]
Placebo  same geometry, random side: 7/15 · −0.06 R [R]
Context  BALANCED · Day · H 60 · events: unknown (no list) · confirmed 14:35 ET bar close
```

Rules for the tooltip text:
- the first line always states the type and evidence level and "not a trade signal";
- the "Tested" block is static text, marked provisional until E2's R10 verdict is written (C-10);
- the "Here" block reads "record: collecting (n = k)" below 20 resolved markers, and never carries verdict words ("edge", "beats", "works") until the three-way anytime-valid verdict of A13 §3.17 has enough data (D2 §7.7 defines it; I adopt it);
- the "Placebo" line exists only if the causal placebo ledger is built (E16 R10 feasibility note). Without it the tooltip must not compare against random entries;
- every rate shows k/n and an overlap-aware interval [L174];
- break-even hit rate = (1 + CRR)/(1 + RR) [E12 C1], printed beside the R:R so a high-hit-rate geometry is visibly paid for by a low R:R (the nearer-target clause makes R:R < 1 common).

#### 3.2.6 What the marker label itself says (phone-safe)

The tooltip may not be reachable on a phone (unverified, P9), so the honesty-critical words also appear in always-visible text:
- the marker text is only "▲ BUY";
- the status line (path label, §3.3.4) says "▲ BUY STATE · not an edge" for as long as the state is live;
- the alert carries the plan and the record (§9.3).

#### 3.2.7 Outcome tags (the visible record)

When a scenario resolves on a confirmed bar, a tiny grey tag is placed **at that bar** (never at the marker bar, so nothing is backdated):

| Resolution (first event on a confirmed bar) | Tag | Rule |
|---|---|---|
| TARGET | "✓" at the target price | strict trade-through of T (`high > T` for BUY) [L62] |
| INVALIDATED | "✕" at the stop price | trade-through of I (`low < I` for BUY); a gap through I counts; if T and I are both traded on the same bar, it is INVALIDATED (conservative) |
| EXPIRED | "EXP" at the close | H bars passed with neither |
| REPLACED | "↺" at the close | an opposite marker was emitted |

- Detailed mode adds a faint dotted trace from the marker to its tag.
- The tag's tooltip: "BUY state from 14:35 resolved TARGET after 23 bars · net −0.04 R after estimated costs [R]".
- Target and invalidation use the same strict trade-through rule as every reach statistic, so the chart, the ledger and the K3/K4 models count the same event (one definition engine-wide [L62]).

### 3.3 The one forward path

#### 3.3.1 Decision (C-08)

**The drawn path is the zero-drift median of this chart's own past H-bar moves, with the 80% range fan around it. It is coloured by the qualified state, not by structure.** The sloped atlas-12 Scenario Path is available as an OPTIONAL-OFF style ("Scenario bridge", Detailed only).

Why, from the trader's chair:
1. **It is the only path with evidence behind it.** 0 of 99 tests beat the zero-drift random walk; regression, momentum, target-bent and state-drift paths are all worse out of sample [E1 §4-§10; L189-L191]. E17 confirms at every horizon [E17 D.4].
2. **A sloped green line is read as "price goes there".** The user acts on colour from a phone [WI §5.6]; automation bias makes users follow aids without reliability cues [BEH 0.6]. The structure-bias colour pointed the wrong way more often than not on the CME 1h holdout (Mincer-Zarnowitz slope −0.90 [−1.48, −0.31]; bias hit rate 0.430 vs 0.537 for always-up) [E1 §11.2 R10]. A slope carrying no information would be a "fake target-perfect straight line" in all but name (∞ §23.1).
3. **It is not "an insignificant continuation of the last candle"** (U §14) because the fan makes it large: at H = 60 the 80% band spans about 14-16 ATR [E1 §11.2], and it is the most useful forward fact a trader can get: how far price usually travels in H bars on this chart, in this volatility tercile.
4. **It answers the user's old wish honestly.** The user "wants to always see where price is going" [WI §5.6; C4]. The honest answer is the range and where the liquidity sits inside it, and both are always visible.

This agrees with D1 §12.4. D2 §7.2 draws a sloped Scenario Path while a marker is active; I keep that only as the opt-in "Scenario bridge" (Part 16 D-T1).

#### 3.3.2 Geometry

- Origin: the last **confirmed** close C_t, at x0 = the last confirmed bar (E14 P1). On an open realtime bar the path stays anchored at the previous close and does not move tick by tick (P5).
- Median: P(k) = C_t + ATR14_t · q50(z_k | g_t) at the cone anchors k ∈ {1, 3, H/6, H/3, H/2, 2H/3, 5H/6, H}, interpolated in √k between anchors (√k interpolation is NOT RUN in E1; Phase 6 F1 tests it [L194]). Empirically q50 ≈ 0, so the line is nearly flat; it is drawn as computed, not forced flat.
- Fan: q10 and q90 at the same anchors, one closed polyline (upper k = 0..H, lower k = H..0), `fill_color` at 90% transparency, no outline.
- Length: H bars (§3.3.6), `xloc.bar_index`, so x0 + H ≤ x0 + 120 < the 500-bar forward limit [E14].
- Style: dotted, width 2 (NEUTRAL) or width 3 (qualified state), `curved = false` (no spline overshoot [A12 §3.20]).
- Rebuild: only when its signature (x0, H, colour state, rounded quantiles) changes, on `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` (polylines have no setters [E14]).

#### 3.3.3 Colour and state

| State | Path | Fan | Status line, line 1 |
|---|---|---|---|
| NEUTRAL (normal) | grey dotted, width 2 | grey, 92% transparency | "NEUTRAL · 60 bars" |
| QUAL_BUY / QUAL_SELL live | marker colour, dotted, width 3 | marker colour, 90% | "▲ BUY STATE · not an edge" |
| PROVISIONAL range (10 ≤ n_eff < 25) | as above, 50% more transparent | dashed outline instead of fill | "… · range provisional (n_eff 14)" |
| No range (n_eff < 10) | grey dotted median only | none | "… · not enough history for a range (needs 1,240 more bars)" |
| INVALIDATED (for ⌈H/6⌉ bars after) | grey **dashed** | grey | "✕ BUY state invalidated at 21,346.25" |
| Data BLOCKED | no path | none | "APEX paused · <reason>" |

The DOL target lines keep their own side tint. When the path colour and a target's side differ (for example a SELL state while the nearer target is buy-side, which cannot happen under the D-check but can happen in the Classic zone when the lead flips), the tooltip explains: "target above; the state describes the qualified draw, the zone describes the side" [WI C6].

#### 3.3.4 The status line (path label)

It sits at x0 + min(H, L_x) with L_x = 15 bars by default ("Label position" input: "near price (+15 bars)" | "path end"), so it stays visible with TradingView's default right margin. Two lines at most:

- Line 1: state and horizon (table above).
- Line 2: in NEUTRAL, the first failing check in short form (§10); in a live state, "stop 21,346 · CRR 0.03 · 80% range 21,180-21,620"; after invalidation, the bar time.

Tooltip (typed):
```
Scenario, not a forecast  [L4 · path = K3 zero-drift median; range = L2 empirical quantiles]
Drift forecast: none detected (0 of 99 tests, E1). Colour = qualified draw state, not a predicted direction.
80% of closes 60 bars ahead fell inside the fan on this chart's own history (tercile: mid, n_eff 31).
Range check, last 200 fans: 77% inside the 80% band [R]. Paths are not confined to the fan: only 17-59% stay fully inside (E17).
Why NEUTRAL: D ✓  V ✓  C ✕ (CRR 0.14 POOR: costs take 14% of the stop)  Q ✓  M ✓
```

#### 3.3.5 Scenario lifecycle and visible invalidation (∞ §16.4, §23.1)

A **scenario** exists only while a qualified state is live. Its defining condition is its boundary I [C-09; E17 B3 rule 1]:

| Event (confirmed bar) | What the trader sees | Alert |
|---|---|---|
| Marker emitted | marker, coloured path and fan, plan lines, status line "▲ BUY STATE" | Qualified BUY |
| I traded through | "✕" tag at I; path and fan turn grey, path dashed for ⌈H/6⌉ bars; status line "✕ BUY state invalidated at 21,346.25"; plan lines removed | Scenario invalidated (and NEUTRAL) |
| T traded through | "✓" tag at T; path grey; target label "PDH ✓ swept"; the next leading target appears after the challenger rule | Target reached (and NEUTRAL) |
| H bars elapsed | "EXP" tag; path grey | Scenario expired (and NEUTRAL) |
| Opposite marker | "↺" tag; the new state takes over | Scenario side changed |
| Structure break, opposing sweep with displacement, volatility shock, regime change (I1-I4) | **no withdrawal**; a reason code in the tooltip ("structure broke against the scenario: no measured effect beyond geometry, E17 B3"); the fan re-anchors every bar anyway | none |
| Data turns DEGRADED mid-scenario (an event window opens, costs switch to INCOMPLETE) | scenario stays; amber "⚠ event window now" on the status line | optional "event inside horizon" |

Why I1-I4 do not withdraw: on TEST none carries information beyond current geometry (0 of 16 O1 tests at H = 60); I1 alone fires on 72-76% of pending scenarios within 30 bars and would blank most scenarios with no information gain [E17 B3]. **Provisional** until E17's R10 verdict.

#### 3.3.6 Length (horizon)

- Input "Horizon": **Auto** (default) | 20 | 40 | 60 | 80 | 100 | 120 bars. Only values on E17's fitted grid are offered, because each H needs its own reach table and its own range rings; a 5-bar result used at 60 bars under-predicts touches by 42-45 pp [E17 B2; L197].
- **Auto** = 60 bars on every chart TF, except 15m-30m charts, where it is 20. E17 B4: on 15m only H = 5, 10 and 20 passed on TEST (the low-volatility tercile over-covers by 9-10 pp beyond 20); single dataset, provisional. Everywhere else 60 is inside the usable set (1m 60-120; 5m 10-120; 1h 10-120, with 60 passing on TEST).
- **Horizon cost check:** if the round trip exceeds 10% of the median |H-bar move| on this chart (CMR_H > 0.10), the status line adds "H too short for costs" and the C-check treats the horizon as MARGINAL [E17 A7 (c); B4: 1m at H ≤ 40 fails]. This computes E17's rule live instead of hard-coding per-style ranges (same idea as D2 §6.6).
- Manual values outside the evidence (for example 60 on a 15m chart) are allowed, with the amber note "range provisional beyond 20 bars on 15m (E17)".

**History needed before the range is NORMAL** (n_eff ≥ 25 in the current tercile; W_g = 33·H; ≈ 500 + H + 75·H bars, rounded):

| H | 20 | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|---|
| NORMAL (n_eff ≥ 25) | ≈ 2,100 | ≈ 3,500 | ≈ 5,100 | ≈ 6,600 | ≈ 8,100 | ≈ 9,600 |
| PROVISIONAL (n_eff ≥ 10) | ≈ 1,100 | ≈ 1,700 | ≈ 2,400 | ≈ 3,000 | ≈ 3,600 | ≈ 4,200 |

The number of bars TradingView loads depends on the user's plan (not verified here). At H = 60 a 5,000-bar chart sits on the edge of NORMAL. This is the main "dead indicator" risk for BALANCED (Part 20, R-1).

#### 3.3.7 Optional "Scenario bridge" (OPTIONAL-OFF, Detailed only)

For a trader who wants "if the draw plays out, typically how far and how fast": while a qualified state is live, a second, thinner dashed line P^S(k) = C_t + s·ATR14_t·M_{H,g}·(k/H), where M_{H,g} is the median |z_H| of the current tercile [A12 §3.10]. Its label is mandatory: "If the draw plays out: typical move 3.4 ATR in 60 bars. Scenarios like this ended on this side 49% of the time here (n 41) [R]." It is never bent toward the target, never shown in NEUTRAL and never shown in Clean. The default path stays the median.

### 3.4 Minimal DOL information: the two leading targets

#### 3.4.1 What is shown

One quiet line and one compact label per side:
- the line runs from the current bar to x0 + H at the target price (so the trader sees where the target sits inside the fan), dashed, width 1, side tint at 55% transparency;
- the label sits at x0 + L_x: **"<type> <glyph> <distance> · <number>"**, for example "PDH ▲ 1.8 ATR · DS 74" or "ASIA L ▼ 1.1 ATR · PoT 60b 71% ±6".

| Field | Content | Type / level |
|---|---|---|
| Type | the short code of the region's primary member (PDH, PWL, PMH, ASIA H, LDN L, NY AM H, 4H BSL, BSL, EQH, BEFVG, D BUFVG, RANGE H, OR H …); "+n" when the price region holds n more sources | L3 label; type carries no weight [L36-L50] |
| Glyph | ▲ above price (buy-side), ▼ below (sell-side) | L1 position |
| Distance | ATR units by default; input "Distance unit": ATR, points, ticks or % | L2 |
| Number | Draw Score "DS 74" until this chart passes the K4 gate for that outcome and H; then "PoT 60b 71% ±6" | K2 → K4 |

The tooltip adds the price, points, ticks and cash per contract, the K3 model estimate in words ("model estimate ≈0.62 that it trades within 60 bars; research-calibrated on CME index futures, not yet calibrated on this chart"), the region's members, its age and touches as plain facts ("these carry no measured effect on reach"), the lifecycle state, and the target's percentile inside the fan.

#### 3.4.2 The Draw Score (K2) in one sentence

"DS 74 means this target is easier to reach within H bars, judged by its distance and the current volatility, than 74% of the leading targets this chart has shown over the last 500 bars. It is a rank, not a probability."

- Definition: DS = 100 × the percentile rank of the target's K3 reach logit among the leading targets (both sides) recorded at confirmed bars over the last 500 bars (adopting D2's D-9). A rank among the current candidates would always read "#1" for the leading target and tell the trader nothing (Part 16 D-T9).
- Below 100 recorded values: "DS —" with "ranking warms up".
- Never printed with "%", never with decimals (P3).

#### 3.4.3 Selection and stability

- Leading target per side = the highest K3 reach among Active candidates in 0.25-6 ATR on that side (= the nearest in volatility-adjusted units, because lvr and the clock move all candidates together [E3 B.6]).
- A challenger must lead for 2 consecutive confirmed bars (1 in FAST) to replace the incumbent: display stability only, no accuracy claim [L154]. A flickering target reads as a false alarm [UX 1.11].
- When the leading target is swept: its label shows "PDH ✓ swept" for 3 bars, then the next leading target appears. In Detailed a ghost stays (outcome-symmetric, [BEH 0.7]).
- No target in band on a side: no line; the label at the fan edge reads "▲ no target within 6 ATR" in muted text (nearest beyond in the tooltip). The chart never invents a fallback target [WI C4].
- Both sides are always computed and shown with equal weight. Which side is nearer is visible from the distances; APEX does not tint either as "the draw" in Clean outside a qualified state.

### 3.5 What the Clean chart deliberately does not show

No bias table, no BUY/SELL "strength", no win rate or EV, no ETA-given-hit (survivorship-biased: 9 bars shown where the truth was 19-25 [L157]), no live PoT, no killzone shading, no EMA lines, no oscillator pane, no background fills, no structure labels, no FVG/OB boxes, no session lines (U §17; L157, L171, L210, L224).

---

## 4. Detailed mode

Detailed keeps everything in Clean and adds, each with its own toggle (default ON in Detailed unless stated):

| Layer | What the trader learns | Type / level |
|---|---|---|
| **Gate checklist chip** (1×5 table, top right): "D ✓ V ✓ C ✕ Q ✓ M ✓"; cell tooltips give the values | exactly why there is or is not a marker | L2/L3/L4 per cell |
| **Target zones**: both leading targets as boxes (depth 0.20 ATR beyond the level, v2 `zoneATR`) instead of lines | the zone where resting orders sit | L3 |
| **Top 3 targets per side** (input 0-5) with DS | the wider liquidity map | K2 |
| **Invalidation line** for the leading side, even in NEUTRAL | where the scenario would be wrong | L3 |
| **Regime chip**: "VOL NORMAL (pct 54) · trend up (ER 0.52), descriptive" | the volatility context that gates markers | L4 label, L2 percentile |
| **Tradeability chip**: "CRR 0.04 OK · MNQ BASE 6.14 t ESTIMATED · drag −0.04 R" (or CMR under fixed-contract sizing) | whether costs are small relative to the stop | L2 |
| **Event chip**: "next: FOMC 14:00 ET (A) in 2 h 10" or "event risk unknown (list empty)" | event risk | L1 (user input) |
| **Range self-check**: "last 200 fans: 77% inside the 80% band" on the status line, per tercile in the tooltip | whether the fan is honest on this chart | R |
| **Outcome traces**: dotted line from each marker to its tag | the record at a glance | R |
| **Ghosts** of swept, replaced and ejected leading targets (pool of 12) | outcome-symmetric target history | R |
| **K3 estimates in tooltips**, decimals with "≈" and "est." | the model's raw view | K3 |
| **First-touch geometry** in the status tooltip: "▲ first ≈0.64 est. (distance race, zero drift); neither within 60 bars ≈0.22" | which side is nearer in race terms, with "neither" shown separately | K3, L4 [L155] |
| Session levels (Asia, London, NY AM, NY PM in home zones; "approximate" flag when membership is inexact) | session references | L3 |
| HTF levels (PDH/PDL, PWH/PWL, PMH/PML) | calendar references | L3 |
| Structure labels (BOS/CHoCH by close, EQH/EQL), OFF by default | structure geometry | L3 |
| FVG / OB boxes, OFF by default; iFVG, OFF by default | imbalance geometry; zero weight | L3 |
| Volume context (RVOL, THIN) only when wV > 0, labelled "estimate" | liquidity of the session | L2 |
| "Open volatility window" chip on index futures 09:20-10:00 ET, no direction | when ranges widen | L3 [L126] |
| Recognised setups as reason codes with their per-chart record | context, never an entry | R [L178] |
| Scenario bridge (OFF) | §3.3.7 | L4 |

Detailed never shows EV, Kelly, VaR, an "EDGE" verdict, ETA-given-hit or a live PoT.

---

## 5. Debug mode

Debug adds a dashboard table (right side, 2 columns × up to 24 rows, `size.small`), candidate-pool lines and a log trail. It exists to answer "why didn't it fire?" (a request the user made in the past [WI §5.6]) and to show the honesty machinery.

| Block | Rows |
|---|---|
| Gate clauses | each D/V/C/Q/M sub-clause with its value and threshold (e.g. "d_app(60) 3.41 · d 2.10 ✓"; "CRR 0.14 ≥ 0.10 ✕") |
| Data quality | each subsystem's dq state and reason; bars loaded; warm-up remaining; request count; HTF row q_k |
| Calibration (per outcome, per H) | the six K4 gate clauses (effective events and non-events; CITL confidence sequence; slope; blocks and bars; issue bars and per-bucket n; ECE veto) with ✓/✕; OE50 bucket shifts; Brier, log loss, CITL, slope |
| Range | n_eff per tercile; coverage per tercile; FQS (K1) and its factors |
| Marker ledger | n, k/n target-before-stop, mean net R with block CI, per side; placebo ledger beside it; the three-way verdict or "INCONCLUSIVE (MDE x R)" |
| Resources | live objects per type vs caps; pool sizes; last-bar loop estimate |
| Log trail | the last 10 state transitions and NEUTRAL reasons with bar times |

Candidate-pool lines show every Active candidate with its DS and lifecycle state. Debug never shows an "EDGE ✓" verdict (it falsely fired on 13.5% of no-skill paths [L171]).

---

## 6. The "Classic DOL look" preset (user decision 2)

### 6.1 One input, one click

`Look: APEX (default) | Classic DOL look`. Inputs cannot set other inputs, so the preset is a dominant switch resolved once (D1 §10.2 mechanics). The individual toggles it overrides are greyed with `active = look != Classic`.

### 6.2 What it restores, element by element (v2 line references)

| Element | Specification | v2 source |
|---|---|---|
| **"Timeframe \| Bias" table** | top right, 2 columns, header "Timeframe" / "Bias" (#25272C header, #1B1F24 body, #3A3C43 grid, #303136 frame), `size.small`; rows = the style's three context TFs after auto-fit (D / 4H / 1H in Day Trading); values BULLISH (#00C864) / BEARISH (#E63C3C) / **NEUTRAL** (grey) from the confirmed `[1]` + `lookahead_on` swing structure state (internal state while the swing is undecided); "N/A" when a row cannot be read safely | L2519-2540 (`f_cellC`, `f_biasCol`), table colours L309-314 |
| **ONE dashed neon target zone** | box from the target's printing candle (anchored left) to x0 + extension (default 20 bars), dashed border at 75% transparency, fill at 92%; side colour #39FF14 above / #FF1744 below | L2438-2439 |
| **Glow core** | five co-linear lines at the level price: widths 10/7/4/2 at transparency 90/80/60/30 in the side colour, plus a white core of width 1 at transparency **10** (not v2's 15; ΔE 6.7 → 0.9 against the reference) | L2437, L2440-2445; [UX 0.1] |
| **Dashed tether** | from the last confirmed close to the label, side colour at 30% | L2446 |
| **Label** | `style_label_left`, dark box `cLblBg`, side-coloured text, `size.normal`, centred, two lines: "Target: <type>" / "Draw Score: 74"; after the K4 gate "PoT 60b: 71.0% ±6"; after a sweep "Swept ✓" | L2447-2451 |
| **Dark-green iFVG boxes** | bullish iFVG #00B478, border 50, fill 75; bearish #E63C3C; max 3 active; overlapping same-direction inversions merge; candles draw over them (`behind_chart` default) | L1736-1745 |
| Light charts | darker ink for strokes, solid core (v2 `lightBg` logic) | L316, L2435-2437 |

### 6.3 Which target the single zone shows

The Classic look shows ONE zone (the reference shows one). Rule:
1. while a qualified state is live: that scenario's target;
2. otherwise: the **leading destination** (the side whose best target has the higher reach estimate, i.e. the nearer one), with the 2-bar challenger rule so the zone does not hop between sides on every bar.

The second side remains available on hover in the table's "Target" row tooltip. This replaces v2's draw-vector-aligned selection, which picked the first side right only 47.4-52.7% of the time and cost 3.8-8.3 pp of first-touch accuracy [L34, L152].

### 6.4 Honesty inside the Classic look

- Line 2 of the label reads "Draw Score" until the K4 gate passes for that outcome and H [C-26]. The old "PoT: 70.1%" never returns as an uncalibrated number.
- The table cells' tooltips say: "Confirmed swing structure on 4H: BULLISH. Structure state, not a forecast. Structure states showed no directional skill in testing (E7: the state's 20-bar hit rate was 2.1-3.7 pp below a drift baseline) [L4]." The table may read NEUTRAL [WI C14].
- If the table and a marker disagree (for example 4H BEARISH and a BUY state), the marker tooltip says: "the table describes structure; the marker describes a qualified liquidity draw; neither predicts direction" [WI C6].
- Values are the bar-close values; nothing ticks live.

### 6.5 What the preset does not change

Markers, the path and the fan keep their own toggles, default ON. My recommendation is to keep them ON in the Classic look, because they are the spec's required visible outputs (∞ §23, §33) and markers are rare anyway. The user's words "restores the old look" could also mean "hide markers and path". That is open question Q1. If the user says "exactly the old look", the preset adds "markers OFF, path OFF" and the status line moves into the table's last row.

---

## 7. FAST vs BALANCED (∞ §33; U §13.3; C-21)

Both modes run one engine, the same data-integrity safeguards, the same reach model, the same costs and the same probabilities. They differ in **when** a qualified state is allowed to show, never in what any number means.

| # | Difference | FAST | BALANCED (default) | Evidence |
|---|---|---|---|---|
| 1 | Confirmation | emit at the qualifying bar's close | the next bar must close in the marker direction without touching T or I, and the state must still hold; the marker sits on the confirming bar | E16 B.7: 40% / 40% / 35% of signals confirm at k = 1 on 5m / 15m / 1h, so BALANCED shows roughly 60-65% fewer markers; per-trade net R changes ≤ 0.05 R; waiting costs ≈ 0.38-0.41 R per confirmed trade mechanically [L182] |
| 2 | HTF full opposition (A_c = −1) | ignored | NEUTRAL, reason "higher timeframes fully opposed" | E11 §9.2: removes 21-22% of chart-signal bars with unchanged OOS accuracy; a declared product choice, not an edge [L134] (**P**) |
| 3 | Cost MARGINAL (0.05 ≤ CRR < 0.10; tier-B window; event or break inside the horizon) | allowed, hollow marker "▲ BUY·", "COST MARGINAL" in the status line | blocked | E12 C2: the MARGINAL drag is 0.048-0.091 R per trade; E12 C1's own design keeps FAST signals with warnings; POOR and tier-A windows block both modes (user decision 1). Part 16 D-T2 |
| 4 | Range PROVISIONAL (10 ≤ n_eff < 25) | allowed, hollow marker, "range provisional" | blocked (needs NORMAL) | E1 §11.5: provisional coverage ≈ 0.74-0.80, still roughly honest when labelled; lets 5m charts with 2,400-5,000 bars show markers at H = 60. Part 16 D-T2 |
| 5 | Target-switch hysteresis | 1-bar challenger | 2-bar challenger | display stability only [L154]; FAST "prioritises responsiveness" (∞ §33) |
| 6 | Provisional intrabar preview (OPTIONAL-OFF) | available: a grey outlined "BUY?" on the open bar when every gate would pass at the current tick; vanishes if not confirmed; never alerts | not available | ∞ §26 "keep provisional functionality optional; never let it trigger confirmed alerts"; a live breach closes back inside 49-51% of the time [E6 B.4] |

**What does not differ:** the D, V-shock, Q and persistence checks; the per-level rule; the 6-bar cooldown (E16 B.8 gives no basis for different cooldowns); every probability, Draw Score and record; every alert rule.

**Wording shown to the user** (mode tooltip): "FAST shows earlier markers and accepts marginal costs and a provisional range, clearly marked. BALANCED shows fewer, later markers with the same expected result per trade; in testing, waiting one bar cost about 0.4 R per confirmed trade. Neither mode is more accurate." [E16 B.7; L Part 4.2 #5]

---

## 8. Trading-style templates (∞ §33; U §11; spec §24.3)

### 8.1 What a template changes

A template is data, not a code path (E8 B.4 design). It sets the context TFs, the liquidity sources, the session template, the horizon rule and the cost context. The universal parameters are not changed by style, because the evidence says they are universal across 5m-1h:
- pivots p = 3 internal / p = 5 swing [E7 §E];
- reclaim N = 3, acceptance K = 3, failed-break window M = 11, approach d_app(H) = 0.33·H^0.57 ATR [E6 D.1];
- ATR14 / ATR100, the 500-bar percentile and Hys-B [E4 §6.1];
- W_g = 33·H for the range [E1 §11.4];
- the 0.25-6 ATR candidate band [E3].

Stating this openly answers "do not make the modes cosmetic": the style changes what the engine looks at and over what horizon; it does not pretend that a pivot means something different at 1m.

### 8.2 The templates

| | **Scalping** | **Day Trading** (default) | **Swing** | **Custom** |
|---|---|---|---|---|
| Typical chart | 1m-3m (works to 5m) | 5m-15m (works 1m-1h) | 1h-4h | any |
| Context TFs (HTF / primary / confirmation), auto-fit ladder | 1H / 15m / 5m | D / 4H / 1H | W / D / 4H | user (default 4H / 1H / 15m) |
| Execution TF | the chart | the chart | the chart | the chart |
| Liquidity sources ON | chart swings, session H/L (Asia, London, NY AM, NY PM), PDH/PDL, OR15/30 when ≤ 15m data exist, EQH/EQL regions, chart FVG edges | chart and HTF swings, PDH/PDL, PWH/PWL, session H/L, EQH/EQL, chart and HTF FVG edges, range edges | HTF swings, PDH/PDL, PWH/PWL, PMH/PML, EQH/EQL, HTF FVG edges, range edges; session H/L hidden above 1h unless computed from intrabars | user |
| Session template | CME/FX/crypto/equity templates in home IANA zones [E8 B.4]; exactness test per TF | same | sessions used only for scheduled breaks and gap risk | user |
| Horizon (Auto) | 60 (E17: 1m usable 60-120; H ≤ 40 fails the cost rule) | 60 on 5m (usable 10-120); 20 on 15m-30m (only ≤ 20 passed on TEST) | 60 on 1h (usable 10-120; 60 passed on TEST); 60 on 4h, labelled "TF not tested" | user, from the list |
| Bars needed for a NORMAL range at the Auto H | ≈ 5,100 | ≈ 5,100 (5m) / ≈ 2,100 (15m) | ≈ 5,100 | per §3.3.6 |
| Cost context | thin-window multiplier m = 1.5 matters most (CME 16:00-18:00 ET); MNQ BASE 6.14 ticks/RT, MES 3.46 [E12 C3] | as Scalping | weekend inside the horizon adds ≈ 0.22 R expected loss → at least MARGINAL [E12 C5]; daily halt adds ≈ 0.02 R | user |
| Event windows | tier A and B matter on every bar | tier A, B | tier A inside the horizon → MARGINAL | user |
| MTF consensus ρ priors (n_eff readout) | 0.25 / 0.36 / 0.08 | 0.22 / 0.31 / 0.06 | Day values (untested on Swing) | Day values |

Notes:
- **Auto-fit stays** (v2 L71-96): a 4H chart in Day mode steps the context ladder up instead of printing a warning row [WI C9].
- **Timeframe roles are separate** (spec §24.3): feature TF = chart; context TFs = the three rows; confirmation = the chart bar close (+ 1 bar in BALANCED); execution = the chart; horizon = H chart bars.
- **The user's instruments.** On MNQ/MES 1m-5m (the user's prop trading [WI §5.4]) costs will block many markers; the chart will say so ("cost POOR"). On GC 5m (the reference screenshot) the stop is POOR on about 7% of bars [E12 C2]. XAUUSD spot/CFD and MGC have no verified preset: costs are INCOMPLETE until the user enters them, and the chip says how.

---

## 9. Alerts (U §18; L213-L214)

### 9.1 The alert set

| # | U §18 item | APEX alert | Trigger (confirmed bar only) | Dedupe key | Default |
|---|---|---|---|---|---|
| 1 | BUY | Qualified BUY state | NEUTRAL → QUAL_BUY (or SELL → BUY) | (BUY, level id, scenario id) | ON |
| 2 | SELL | Qualified SELL state | mirror | (SELL, level id, scenario id) | ON |
| 3 | STRONG BUY | **not provided** | — | — | — |
| 4 | STRONG SELL | **not provided** | — | — | — |
| 5 | Neutral-state transition | Back to NEUTRAL | QUAL_* → NEUTRAL, with the reason (target reached / invalidated / expired) | (NEUTRAL, scenario id) | OFF (rows 7-8 and 12 already cover it) |
| 6 | New liquidity target | New leading target ▲ / ▼ | the leading target of a side changes after the challenger rule | (NEWTGT, side, level id) | OFF |
| 7 | Target reached | Target reached | the live scenario's T traded through (ON); any leading target traded through (OFF, separate toggle) | (TGT, level id) | ON / OFF |
| 8 | Liquidity sweep | Liquidity sweep (confirmed) | a leading target is traded through and the bar closes back inside (lifecycle: rejected) | (SWEEP, level id) | OFF |
| 9 | Confirmed reclaim | Reclaim | a swept leading target is reclaimed within N = 3 closes | (RECLAIM, level id) | OFF |
| 10 | Forecast direction changed | Scenario side changed | QUAL_BUY ↔ QUAL_SELL directly (the path colour flips) | (FLIP, new scenario id) | ON |
| 11 | Forecast invalidated | Scenario invalidated | the live scenario's I traded through | (INV, scenario id) | ON |
| 12 | — | Scenario expired | H bars with neither | (EXP, scenario id) | OFF |
| 13 | — | Event window ahead (tier A) | the first confirmed bar within 30 min of a registered tier-A event | (EVT, event id) | OFF |
| 14 | — | Data quality changed | dq of any subsystem changes to BLOCKED (e.g. costs INCOMPLETE after a symbol change; delayed feed) | (DQ, subsystem, state) | OFF |
| 15 | — | Provisional sweep (intrabar) | opt-in; `alert.freq_once_per_bar`; the message starts with "PROVISIONAL" | (PSWEEP, level id, bar) | OFF |

- **STRONG tiers are removed.** There is no measured basis for "strong": the STRONG minus plain difference in mean net R has a CI that includes 0 in every candidate and mode (the largest, C1 FAST, is +0.273 R [−0.029, +0.558]) [E2 A10; L181]. A "STRONG BUY" alert would claim a strength that was not measured (∞ §35.6, user honesty rule). Part 16 D-T7.
- **"Forecast direction changed"** is mapped to "Scenario side changed", because the path's colour is the qualified state. A change from NEUTRAL to a side is already alert 1 or 2.
- **v2's "Draw Direction Flip" is removed** (the D vector has no directional information [L152]). v2's "New iFVG" alert stays available in the Classic look (OFF).

### 9.2 Mechanics and de-duplication

- Every class fires only from flags set inside `barstate.isconfirmed`, with `alert.freq_once_per_bar_close` (E14 P5: gated script 0 intrabar alerts and 0 duplicates; ungated control 10 intrabar events and 3 duplicated bars). Only class 15 is intrabar and opt-in.
- **One bundled `alert()` per confirmed bar.** All events of the bar that are enabled are joined into one message, in priority order (invalidated, target reached, side changed, qualified BUY/SELL, expired, NEUTRAL, new target, sweep, reclaim, event, data). A user who creates one "Any alert() function call" alert gets at most one notification per bar. This limits alert fatigue (cry-wolf, [UX 1.11]) and keeps phone notifications readable.
- **Dedupe:** a `var` map of the last key per class; an event fires only if its key differs from the last fired key of that class. The scenario id is the marker bar's time, so a re-evaluation of the same state never re-fires.
- **Per-class `alertcondition()`s** exist for users who want selective alerts (constant messages with `{{plot("…")}}` placeholders, because `alertcondition` messages must be constant). The user guide must say: use either the bundled alert or individual conditions, never both, or the same bar fires twice (A18 F17).
- **Server copies:** an alert keeps the inputs it was created with. After changing settings, the alert must be re-created. The user guide says this in its first lines.

### 9.3 Message templates (the record travels with the alert)

Phone notifications truncate, so the decisive words come first.

```
APEX ▲ QUALIFIED BUY STATE (not an edge) · MNQ1! 5m · 21,402.25
→ PDH 21,450.25 (+1.8 ATR) · stop 21,346.25 (−2.1 ATR) · CRR 0.03 OK (est.) · R:R 0.81 · BE 57%
Tested: rules of this kind −0.09 R/trade after costs (n 9,932). This chart: 6/14 target first, −0.04 R.
Range 60b: 21,180–21,620. Events: unknown (no list). BALANCED H60.
```

```
APEX ✕ SCENARIO INVALIDATED · MNQ1! 5m · BUY state from 14:35 · stop 21,346.25 traded at 15:20 bar · net −1.04 R (est.)
```

```
APEX ✓ TARGET REACHED · MNQ1! 5m · PDH 21,450.25 · BUY state from 14:35 · 23 bars · net +0.81 R (est.)
```

Every price uses `format.mintick`; every message ends with " · data: <dq suffix>" when dq ≠ OK ("costs ESTIMATED", "feed delayed").

---

## 10. Abstention: the reasons the trader sees

NEUTRAL is the normal state (∞ §1.2, §19.3; E16 D.4: "no trade" dominates every setup and baseline). The trader always sees **one** reason: the first failing check in the order below (data first, then permission, then mode). The full checklist is in the status tooltip (Clean) and the gate chip (Detailed).

| Code | Short text (status line, line 2) | Full text (tooltip) | Check |
|---|---|---|---|
| N0 | warming up 412/600 | "Warming up: 412 of 600 bars needed for volatility and ranking." | Q |
| N1 | non-standard chart | "Heikin Ashi, Renko and similar charts change OHLC; levels and markers are disabled." | Q |
| N2 | costs unknown: enter costs | "No cost preset for this symbol. Enter spread, slippage and fees (Settings → Costs) to enable markers." | C |
| N3 | data gap in horizon | "A roll, interleaved-contract bar or hole > 4 h lies inside the horizon; numbers would be unreliable." | Q |
| N4 | event: FOMC +38 min (A) | "Inside a tier-A event window (FOMC 14:00 ET, until 16:00). Release-minute ranges were 3.7× normal (E12)." | C |
| N5 | cost POOR (CRR 0.14) | "Costs would take 14% of the stop. At this level a zero-edge trade loses ≈ 0.12 R to costs alone." | C |
| N6 | cost MARGINAL (CRR 0.07) | "Costs take 7% of the stop. BALANCED waits for < 5%; FAST shows a marked marker." | C (BALANCED) |
| N7 | no structural stop | "No protected swing or opposing pool at ≥ 0.5 ATR; the plan has no defined invalidation." | D/C |
| N8 | weekend in horizon | "A weekend lies inside the 60-bar horizon: stops were gapped through on 13-16% of positions in 2025-26 (E12, regime-dependent)." | C (BALANCED) |
| N9 | volatility expanded (pct 91) | "Volatility is in its top range; reach estimates are least reliable here (E4)." | V |
| N10 | shock 7 bars ago | "A bar of 3.4 ATR range 7 bars ago; ranges under-cover for about H/4 bars after shocks (E17)." | V |
| N11 | range provisional (n_eff 14) / not enough history | "The 80% range has 14 independent horizons of history (needs 25)." | V |
| N12 | no target in range | "No buy-side or sell-side target within 0.25-6 ATR." | D |
| N13 | target not yet approaching | "Nearest target 4.2 ATR away; within 60 bars it is less likely than not to trade (needs ≤ 3.4 ATR)." | D |
| N14 | target already marked | "This level already produced a BUY state; one marker per level." | persistence |
| N15 | cooldown 4 bars | "A BUY state ended 2 bars ago; markers on one side are at least 6 bars apart." | persistence |
| N16 | HTF fully opposed | "All three context timeframes show the opposite structure (BALANCED abstains; this is a product choice, not an edge)." | M (BALANCED) |
| N17 | confirming (1 bar) | "Qualified at 14:30; BALANCED confirms at the next close." | M (BALANCED) |
| N18 | no qualified draw | every check passes but the state did not change (e.g. a scenario is live, or no transition) | — |

Wording rules: plain trader words; numbers with their unit; no "wait for a better setup" moralising; no implication that NEUTRAL bars are "bad" or that a marker would have been "good".

---

## 11. Data-quality status (∞ §22.3, §33)

### 11.1 States per subsystem

| Subsystem | OK | DEGRADED (amber ◐, markers still possible unless stated) | BLOCKED (red ●, markers off) | WARMING (grey ○) |
|---|---|---|---|---|
| Chart type | standard | — | Heikin Ashi, Renko, Kagi, P&F, Range, Line Break | — |
| History | ≥ 513 bars and ATR100 valid | range PROVISIONAL (markers in FAST only) | < 513 bars | counting up |
| Costs | Manual costs entered | preset ESTIMATED (spread and slippage are assumptions) | INCOMPLETE (no preset, no manual costs) | — |
| Events | list present and covering the horizon | "event risk unknown" (empty or older than the last bar) | — | — |
| Sessions | exact membership | "approximate" membership (session levels flagged); unknown template (gap risk INCOMPLETE) | — | — |
| HTF rows | all q_k = 1 | one row na (consensus over the rest) | context TF ≤ chart TF after auto-fit fails | HTF warm-up |
| Volume | wV = 1 (futures) | wV 0.4-0.6 (tick / forex / crypto / stock): volume readouts labelled "estimate" | wV = 0 → volume readouts hidden (nothing else changes; volume has no weight) | — |
| Feed | real-time | **delayed** (realtime only; never a gate, see D-T4) | — | — |
| Integrity | no flags in horizon | a gap-through bar (sweep evidence ignored) | roll / interleaved bar / hole > 4 h inside the horizon | — |

### 11.2 How it is shown

- **Clean:** a one-cell table in the bottom-right corner **only when some subsystem is not OK**. It shows the worst state and its short reason ("◐ costs ESTIMATED", "● costs unknown: enter costs", "○ warming 412/600"). The cell tooltip lists every subsystem's state. When everything is OK, nothing is drawn.
- **Detailed:** the chip is always present, with "● OK" in grey when all is well.
- **Debug:** one row per subsystem.
- **Alerts:** a dq suffix on every message; optional alert 14 on changes to BLOCKED.
- **Never:** a missing input counted as a negative score; an `na` replaced by a value that creates confidence (∞ §22.3).

---

## 12. Typed numbers and evidence levels without clutter

### 12.1 The grammar: the format is the type

| Type | Format rule | Example | Clean? | Detailed? | Debug? |
|---|---|---|---|---|---|
| L1/L2 measurement | number + unit | "1.8 ATR", "+48.00 pts", "CRR 0.03" | yes | yes | yes |
| K1 feature score | "name n/100" | "FQ 62/100" | no | tooltip | yes |
| K2 rank | "DS n" (integer, no %, no /100) | "DS 74" | yes | yes | yes |
| K3 model estimate | "≈0.64 est." (decimal, "≈", never %) | "reach ≈0.64 est." | no (tooltip text in words only) | tooltip | yes |
| K4 calibrated probability | "n% ±m" + horizon, after the gate only | "PoT 60b 71% ±6" | yes | yes | yes |
| R realised | "k/n" or "n% [lo-hi]" always with n | "6/14 [24-66%]", "77% inside (last 200)" | tooltip, status line | yes | yes |

The rule a trader can learn in one sentence: **"A % sign means either a calibrated probability (it always shows ±) or a past record (it always shows n). Anything else is a rank or a measurement."**

Each tooltip opens with a bracket that names the evidence level and type: `[L2 measured]`, `[L3 event]`, `[L4 model · K2 rank]`, `[R record]`. No output is ever L5; L5 words (smart money, institutional, manipulation, stop hunt, inducement as intent, absorption, accumulation) are banned from every string (a red-team grep, L223).

### 12.2 Every number the trader can see

| Number | Where | Type · level | Tooltip wording (short) |
|---|---|---|---|
| Distance to target | target labels | L2 | "price distance divided by ATR(14)" |
| Draw Score | target labels, Classic label | K2 · L4 | "rank vs this chart's recent targets by distance and volatility; not a probability" |
| PoT(H) | target labels, Classic label (after the gate only) | K4 · L4 | "calibrated on this chart: n resolved, ECE x pp, horizon H; event = strict trade-through" |
| Reach estimate | tooltips (D/G) | K3 · L4 | "model estimate; research-calibrated on <class>; not yet calibrated here" |
| 80% range bounds | status line, marker tooltip | L2 (empirical quantiles of this chart) | "80% of past H-bar closes in this volatility tercile fell inside" |
| Range coverage | status tooltip (C), status line (D) | R | "last 200 fans: x% inside" |
| CRR / CMR | marker tooltip, D chip | L2 | "costs ÷ stop distance; costs ESTIMATED / MANUAL" |
| R:R net, break-even | marker tooltip | L2 arithmetic | "(D − c)/(S + c); break-even = (1 + CRR)/(1 + RR)" |
| Zero-edge drag | marker tooltip, N5 | L2 arithmetic | "what costs alone take per trade if there is no edge" |
| Marker record | marker tooltip, alert | R | "k/n target before stop; mean net R with a block CI" |
| Placebo record | marker tooltip | R | "same geometry, deterministic random side" |
| Tested record | marker tooltip, alert | R (offline, static) | "experiments E2, E16, E17; provisional until E2's R10" |
| Volatility percentile | D chip | L2 | "ATR percentile over 500 bars (time-of-day adjusted ≤ 1h)" |
| Regime label | D chip | L4 label | "descriptive; gates markers only in EXPANDED" |
| First-touch geometry | D tooltip | K3 · L4 | "distance race with zero drift; 'neither' shown separately" |
| FQS | D tooltip, G | K1 | "sample × coverage × data quality × regime stability; not directional" |
| Gate clauses | D chip, G | L2/L3 | values and thresholds |

### 12.3 The data window

Every exported series uses `display = display.data_window` and carries its type in the (constant) plot title, for example `"Draw Score ▲ [K2]"`, `"Draw Score ▼ [K2]"`, `"Target ▲ price [L3]"`, `"Target ▼ price [L3]"`, `"Dist ▲ ATR [L2]"`, `"Dist ▼ ATR [L2]"`, `"PoT ▲ H [K4, na until calibrated]"`, `"PoT ▼ H [K4, na until calibrated]"`, `"State −1/0/+1 [L4]"`, `"Invalidation [L3]"`, `"CRR [L2]"`, `"Range q10 at H [L2]"`, `"Range q90 at H [L2]"`, `"Range coverage [R]"`, `"Vol percentile [L2]"`. Fifteen plots, plus the alertcondition plots, stay far under the 64-plot limit. The legend stays clean because nothing uses `display.status_line`.

---

## 13. Accessibility, phones and themes

| Concern | Design | Evidence |
|---|---|---|
| Colour vision | marker text "BUY"/"SELL" + ▲/▼ + below/above the bar; the Blue/Red marker palette is recommended for CVD users in its tooltip | [UX 1.8]: deuteranopes see the v2 bias pair at ΔE 17 |
| East-Asian convention | theme option "Up colour: green (Western) / red (East Asian)"; it swaps only colours, never words or glyphs | [UX 1.7] |
| Light chart backgrounds | two colour roles: darker ink for strokes on the chart, neon kept only on dark label and table backgrounds; `chart.bg_color` triggers a reload when changed | [UX 0.3]: every v2 Clean element sat at 1.04-1.37:1 contrast on white |
| Phone reading | honesty-critical words in always-visible text (status line) and alerts; label sizes small/normal; the fan's fill is light so candles stay readable | P9; tooltip support on mobile **unverified** |
| Text sizes | labels `size.small` (≈ 10 pt) for markers and targets, `size.normal` (12 pt) for the Classic label; one "Text size" input (tiny / small / normal / large) for 4K screens and phones | [UX 1.9] |
| Right edge | labels at x0 + 15 bars by default, so they are visible with the default right margin; the path and fan run to x0 + H; the user guide shows how to widen the right margin | [UX 1.13] |
| Label collisions | if two right-edge labels are closer than 0.5 ATR in price, the lower-priority one shifts 10 bars right (priority: status line > live target > other target > chips) | [UX 1.13] |
| Z-order | boxes draw above lines in Pine; target lines are therefore never placed under iFVG/FVG boxes without an offset, and the Classic zone's glow lines sit inside its own low-alpha box | [UX 0.4] |
| Legend | all inputs `display.none`; the legend shows only "APEX" | [UX 0.2] |

---

## 14. Inputs (what the trader configures)

Target: about 90 inputs, of which the first group is enough for first use. Every non-bool input uses `display = display.none`; dependent inputs use `active =`.

| Group | Inputs (default) |
|---|---|
| ① Quick setup | Operating mode (**BALANCED** / FAST); Trading style (**Day Trading** / Scalping / Swing / Custom); Display (**Clean** / Detailed / Debug); Look (**APEX** / Classic DOL look); Horizon (**Auto** / 20 / 40 / 60 / 80 / 100 / 120); Marker colours (**Green / Red** / Blue / Red); Sizing basis (**Risk-based** / Fixed contracts) |
| ② Show | Markers (ON); Outcome tags (ON); Forward path (ON); 80% range fan (ON); Buy-side and sell-side targets (ON); Label position (**near price +15 bars** / path end); Distance unit (**ATR** / points / ticks / %) |
| ③ Costs | Cost source (**Auto preset** / Manual); scenario (LOW / **BASE** / STRESS); spread RT (ticks); slippage per side (ticks); fees per side (cash); fee per side (% for percent-fee symbols); thin-window multiplier (1.5) |
| ④ Events | Event list (`input.text_area`, **empty**; one line per event "YYYY-MM-DD HH:MM T" with tier T = A or B, America/New_York); FOMC tier marker; optional recurring 08:30 "possible" (OFF) |
| ⑤ Sessions | template (**Auto** from `syminfo.type`: CME / FX / crypto / equity); Asia 09:00-13:00 Asia/Tokyo; London 07:00-10:00 Europe/London; NY AM 09:30-12:00 and NY PM 13:30-16:00 America/New_York; custom session (OFF) [E8 B.4] |
| ⑥ Liquidity sources | availability switches per source (style defaults); all have weight 0 |
| ⑦ Custom timeframes | HTF / primary / confirmation (4H / 1H / 15m), `active` only in Custom; auto-fit (ON) |
| ⑧ Detailed layers | top-N per side (3); invalidation line; regime / tradeability / event chips; session levels; HTF levels; structure labels (OFF); FVG / OB / iFVG boxes (OFF); ghosts; outcome traces; scenario bridge (OFF) |
| ⑨ Alerts | one toggle per class (§9.1 defaults) |
| ⑩ Theme and accessibility | up colour convention; text size; custom colours |
| ⑪ Advanced / research | provisional intrabar preview (FAST only, OFF); provisional sweep alert (OFF); level learner (Auto); clock level term (Auto, provisional); sister-swept shift (OFF, E11 pending); fresh HTF read (OFF); pool and registry caps; marker cap (50) |

First-run behaviour: on a symbol without a cost preset, the chip says "● costs unknown: enter costs (Settings → Costs)". On a preset symbol, "◐ costs ESTIMATED" until the user switches to Manual. The event list is empty, so every marker and alert says "events: unknown" until the user pastes a list.

---

## 15. Non-repaint behaviour the trader can observe

- A marker appears at the close of its confirming bar and never moves, changes or disappears (except the FIFO cap of 50, which deletes the oldest).
- In BALANCED the marker sits on the confirmation bar, one bar after the qualifying bar. It is never backdated to the qualifying bar (∞ §26 "use the actual confirmation time").
- Outcome tags sit at the resolution bar.
- Pivots, sessions and HTF values appear when they are knowable: a pivot p bars after the pivot bar; a session high at the close of the bar containing the session end; an HTF state from the previous completed HTF bar (`[1]` + `lookahead_on`).
- On an open realtime bar, nothing on the default chart changes. The path, fan, targets, Draw Scores and status line are anchored to the last confirmed bar. The only exceptions are opt-in and labelled ("BUY?" preview in FAST; provisional sweep alert).
- After a reload or symbol change, history recomputes. Learned state (Draw Score ring, OE50 shifts, ledgers, range rings) depends on how many bars are loaded; every learned number shows its n [E14 recommendation 7].
- The user guide must say what has not been tested: TradingView compile, Bar Replay and realtime alert delivery are NOT RUN until Phase 6; E13's stress suite has not run. The product does not say "non-repainting" until the Phase 6 repaint audit passes [L Part 4.1 #13].

---

## 16. Deviations from the evidence ledger (each justified)

| # | Ledger says | This draft | Evidence / reason |
|---|---|---|---|
| D-T1 | C-08: draw the atlas-12 Scenario Path (sloped, coloured by marker/bias state); "architect decision required" | the drawn path is the zero-drift q50 curve with the fan, coloured by the qualified state; the sloped bridge is OPTIONAL-OFF in Detailed only | E1 §11.2 R10 (structure colour wrong-way on CME 1h, MZ −0.90 [−1.48, −0.31]); E1 0/99; ∞ §23.1 "no fake target-perfect straight line"; automation bias with colour-only phone reading [BEH 0.6; WI §5.6]. Same as D1 §12.4; differs from D2 §7.2 |
| D-T2 | Part 3.12: cost OK and range n_eff ≥ 25 in both modes | FAST accepts MARGINAL cost and a PROVISIONAL range, with a hollow marker and words; BALANCED keeps the strict rule; POOR and tier-A windows block both | ∞ §33 FAST "shorter validation paths"; E12 C1 keeps FAST signals with warnings; E1 §11.5 provisional coverage 0.74-0.80; user decision 1 is honoured where it binds (POOR, events); flagged as Q2. D1 and D2 require OK in both modes |
| D-T3 | Part 3.12 draw clause: a best target in 0.25-6 ATR | adds "leading destination" and "approaching" (reach ≥ 0.5 within H, close to d ≤ 0.33·H^0.57 ATR at lvr = 0) | user decision 1 ("the liquidity draw lines up") needs a side and a reachable target; the threshold is E6's measured d50, not a new number. D2 uses a race ≥ 0.60 instead; I avoid a race threshold because it has no measured basis and selects R:R < 0.67 by construction |
| D-T4 | Part 3.12 data clause includes the delayed-feed guard | not a gate; chip and alert suffix | `timenow` is realtime-only; a gate would break historical/live equivalence (∞ §26.1). Same as D1 D-1 |
| D-T5 | Part 3.12 cost clause: "no tier-A event window" | an empty or stale event list does not block, but "events: unknown" is printed on every marker, alert and chip | E12 C4.6 "never imply no event"; blocking would silence markers for every user who has not pasted a list. Flagged as Q3 |
| D-T6 | row 192: cone ON as the minimal cue (U §17 lists "forecast uncertainty display" as optional and OFF) | fan ON in Clean, with its own toggle | ∞ governs ("provide optional uncertainty display", no default); U §14 forbids "an insignificant continuation of the last candle", which a flat line alone would be; uncertainty displays improve decisions and trust [UX 1.11]. Agrees with the ledger; recorded because it departs from U §17's letter |
| D-T7 | U §13.3 and §18 require STRONG BUY/SELL states and alerts | not provided | ledger row 181 EXCLUDE (E2 A10); ∞ §35.6 |
| D-T8 | row 216: the Classic preset restores four elements | it also keeps markers and path ON | ∞ §23/§33 required visible outputs; user wording ambiguous → Q1 |
| D-T9 | C-07: Draw Score = K2 rank by P_reach(H) | displayed DS = percentile rank vs the chart's leading targets over 500 bars | a within-side rank always reads "#1" for the leading target; the percentile carries the same K2 information in a form a trader can compare across sides and time. Same as D2 D-9 |
| D-T10 | C-11: visible default 60 | default "Auto": 60, except 20 on 15m-30m | E17 B4 (15m fails beyond 20 on TEST, P); ∞ §23.4 "defaults must make sense on first installation"; the user can still choose 60 |
| D-T11 | row 213: alerts per class | one bundled `alert()` per confirmed bar + per-class `alertcondition`s | alert fatigue [UX 1.11]; phone notifications |
| D-T12 | row 222: secondary targets OPTIONAL-OFF | the sell-side and buy-side leading targets are both in Clean | user decision 2 (as worded by the task: "the leading buy-side and sell-side target"); spec §7.7/§33 requires both rankings [L153] |

---

## 17. The twenty questions of ∞ §1.2: where the trader finds each answer

| # | Question | Answer on the chart | Honest status |
|---|---|---|---|
| 1-2 | Market type; trending, ranging, compressing, expanding, transitioning | D regime chip | descriptive (L4); no logic switches on it [L102] |
| 3 | Structural condition | Classic table; D structure labels | geometry (L3), no direction |
| 4-6 | Liquidity levels; still available; swept or invalidated | the two target lines (C); top-N, ghosts, lifecycle states (D) | L3 bookkeeping |
| 7 | Most relevant destination | leading target per side with DS / PoT | K2 / K4; distance + volatility only |
| 8-9 | What drives the move; supported by volume, volatility, momentum, structure | regime chip; volume context when trusted | no directional content measured [E7, E9, E10] |
| 10 | Approaching a decision area? | "approaching" clause; target distance | L2 / E6 d50 |
| 11-13 | Continue, exhaustion, reversal? | not answered as a prediction; first-touch geometry in D | no skill [E1, E9, E16, E17] |
| 14 | Enough confluence for a setup? | gate checklist; setups as reason codes in D | confluence carries zero weight [L60] |
| 15 | Attractive after costs? | C-check, CRR, drag, break-even | L2 arithmetic + E12 |
| 16 | What invalidates the scenario? | invalidation line and price | L3 |
| 17 | Expected path over H | zero-drift median + fan | "drift forecast: none detected" |
| 18 | How uncertain? | 80% fan; live coverage | L2 + R |
| 19 | Demonstrated predictive value? | marker tooltip: tested record + live record vs placebo; K4 only after the gate | R |
| 20 | Stay neutral? | NEUTRAL with its reason, most of the time | first-class output |

---

## 18. The user-preference conflicts (WI §6, C1-C15): how this design resolves each

| WI | Earlier preference | Resolution here | Where |
|---|---|---|---|
| C1 | reference look as default (table, iFVG, no markers, no path) | Clean default per user decision 2; Classic look one click away | §3, §6 |
| C2 | "PoT: 70.1%" live, capped 95% | "Draw Score" until the K4 gate; bar-close values; "Swept ✓" kept | §3.4, §6.4 |
| C3 | Terminal HUD with R:R, WIN≤H, EV, ETA, EDGE verdict | Detailed chips and Debug dashboard; EV, ETA-given-hit and the EDGE verdict dropped | §4, §5 |
| C4 | "always see where price is going"; never WAIT | both targets always shown, the range always shown; the state may be NEUTRAL with its reason | §3.3, §3.4, §10 |
| C5 | blue = BUY on a phone | green/red default, Blue/Red setting (user decision 3) | §3.2.3 |
| C6 | DOL colour = target side even against a signal | marker and path colour = state; target colour = side; tooltips explain disagreement | §3.3.3, §6.4 |
| C7 | hand-set FAST/BALANCED thresholds | five evidence-backed differences; no accuracy claim | §7 |
| C8 | entry/SL/TP, sizing, daily limits | plan geometry (target, invalidation, R:R, break-even, CRR) on the marker; sizing and limits out (Q4) | §3.2.4-3.2.5 |
| C9 | "Execution" row and chart ≤ exec warning | rows are context TFs; the chart is execution; auto-fit replaces the warning | §8 |
| C10 | hard-coded instruments, hours, costs | `syminfo` + presets labelled ESTIMATED + manual costs; INCOMPLETE otherwise | §8, §11 |
| C11 | "UP xx% / DOWN yy%" | dropped; first-touch geometry only as K3 in Detailed | §4 |
| C12 | high win rate as a goal | every rate with n, interval, break-even and placebo | §3.2.5, §12 |
| C13 | live PoT, intrabar sweep alert | confirmed alerts; provisional sweep opt-in and labelled | §9 |
| C14 | "no lagging Neutral" in the table | the table may read NEUTRAL | §6.4 |
| C15 | "0 errors on TradingView" | offline checks only; the TradingView compile is NOT RUN until the user runs it | §15 |

---

## 19. DOL v2 visual elements → APEX (summary; the full map is `DOL_V2_MIGRATION.md`)

| v2 element (lines) | Decision | APEX form |
|---|---|---|
| Clean style: zone + 5-line glow + tether + "Target / PoT" label (L2420-2474) | **Keep (Classic preset)** | §6, with core transparency 10 and "Draw Score" until K4 |
| Clean "Timeframe \| Bias" table, default ON (L229, L2519-2540) | **Keep, default OFF** | §6.2; NEUTRAL allowed; tooltips |
| iFVG boxes, default ON (L209, L1736-1745) | **Keep, default OFF** (ON in Classic) | §6.2 |
| Terminal HUD (score meter, DRAW, killzone, EV, ETA, WIN≤H) (L2456-2474) | **Remove** | replaced by Detailed chips and the Debug dashboard; EV, ETA-given-hit and draw vector dropped [L157, L171, L210] |
| Terminal accuracy panel with "EDGE / NO EDGE" verdict | **Replace** | Debug ledger block with the three-way verdict [L171] |
| Live PoT readout capped at 95% (L2273-2281) | **Remove** | bar-close K2/K4 values [L224] |
| Secondary targets with "score · PoT%" (L2405-2409) | **Replace** | top-N per side with DS (D) |
| Reach bands (L2411-2418) | **Replace** | the 80% fan from U3 quantiles [L192] |
| Invalidation + R:R (L1465-1488, L2427-2430) | **Improve** | plan lines while a state is live; R:R net and break-even in the tooltip |
| Ghost trail of hits only (L1373-1386) | **Improve** | outcome tags for every marker; ghosts for swept, replaced and ejected targets [L221] |
| LVN zones (L2476-2505) | **Remove from default** | OPTIONAL-OFF display only; path cost removed [L115] |
| Themes Neon / Matrix / Ice / Mono (L243-316) | **Drop** (keep Classic and Custom, plus the light-background ink) | §13 |
| Alerts: New DOL Target, New iFVG, live sweep, Draw Direction Flip (L2290-2307) | **Replace** | §9 set; draw flip removed; live sweep opt-in "provisional" |

---

## 20. Risks

| # | Risk | Consequence | Mitigation | Residual |
|---|---|---|---|---|
| R-1 | **Over-gating: the "dead indicator".** BALANCED at H = 60 needs ≈ 5,100 bars for a NORMAL range; 1m-5m costs block many bars; most symbols outside the preset list are INCOMPLETE; the per-level rule is strict. | The user sees a grey chart for days and abandons the tool, or switches to FAST and reads hollow markers as normal ones. | Reason code always visible; FAST provisions (D-T2); Auto horizon; first-run chip tells the user how to enable markers; Phase 6 measures the marker rate. | product risk; Q9 |
| R-2 | **Under-gating on 1h**, where costs rarely bind. | Not "rare". | per-level rule, approaching clause, cooldown; Phase 6 rate check. | measurement pending |
| R-3 | **Green still reads as "buy".** The marker is labelled "not an edge" but the colour and word "BUY" invite action. | Users trade every marker; the measured class expectancy is negative after costs (E2 C3 FAST −0.086 R; E17 T6 negative in 32/32 cells). | status line "not an edge"; alert first words; visible outcome tags; live record next to the placebo. | inherent to user decision 1; the honest record is the only defence |
| R-4 | **Nearest-pool geometry may be worse than random.** E17 T6: on 1h the scenario trade was worse than geometry-matched random entries at several H; E16 TC_RETEST 1h (BTC). | Marker records come out below the placebo. | placebo ledger shows it; the static record already says "no edge". | design-falsifying if confirmed on CME (W3) |
| R-5 | DS read as a percentage. | Misplaced confidence. | no "%", the grammar rule, tooltip first line. | UX risk |
| R-6 | Classic table contradicts the marker. | Confusion. | tooltips on both explain; table is structure, marker is draw. | UX risk |
| R-7 | Tooltips not reachable on mobile (unverified). | Phone users never see the record. | status line + alerts carry it (P9). | verify in Phase 6 on a phone |
| R-8 | Right-margin clipping: a 60-bar path and its labels sit off-screen with the default margin. | "No path". | labels at +15 bars; user-guide step. | partial |
| R-9 | Alert fatigue if users enable every class. | Ignored alerts. | defaults ON only for 1, 2, 7 (scenario target), 10, 11; one bundle per bar. | user choice |
| R-10 | Pending verifications reverse (E2 record text; E11 BALANCED abstention; E14 Pine mechanics; E17 horizons and invalidation). | Text and gates change. | each is marked provisional; nothing structural depends on a positive finding. | — |
| R-11 | Object and time budgets (50 markers + 50 tags + traces + Classic zone + chips). | Garbage collection deletes active objects or the script times out. | caps at ≤ 80% of declared limits; setters for fixed objects; polylines rebuilt only on signature change (D1 §12). | needs a TradingView run |
| R-12 | Learned numbers differ between users with different loaded history. | Two users see different DS / records. | n printed everywhere; bounded windows. | inherent to Pine history limits |

---

## 21. Open questions (for the judge panel, the lead architect or the user)

1. **Q1 (user) · Classic preset scope.** Keep markers and path ON in the Classic look (this draft), or restore the old look exactly (markers and path OFF)?
2. **Q2 (user) · FAST leniency.** May FAST show marked markers at MARGINAL cost and with a provisional range (D-T2), or must every mode require OK cost and a NORMAL range?
3. **Q3 (user) · Empty event list.** Warn only (this draft) or block markers until the user pastes a current list?
4. **Q4 (user, WI C8) · Trade management.** Position sizing, daily loss limits and "one trade at a time" stay out of the indicator. The user used them in earlier projects. Confirm.
5. **Q5 (user) · Sizing basis default.** Risk-based (CRR gate) or fixed contracts (CMR context)? Prop traders on micros often trade a fixed contract count, which E12 R10 says changes the relevant ratio.
6. **Q6 · Distance unit default.** ATR (this draft) or points? Futures traders think in points; ATR is what the evidence uses.
7. **Q7 · Scenario bridge.** Offer the sloped "if the draw plays out" line at all (OPTIONAL-OFF here), or drop it to keep one mental model?
8. **Q8 · "New leading target" alert default.** v2 had "New DOL Target Active" ON. This draft sets it OFF to avoid alert fatigue.
9. **Q9 · Marker rate acceptance.** Proposed: ≤ 10 per side per 1,000 bars and ≥ 1 per side per 2,000 bars on 5m-1h CME charts in BALANCED, measured in Phase 6. If 1m-5m falls below the floor, is that acceptable (costs are real) or should FAST be the default for Scalping?
10. **Q10 · Mobile tooltips.** Someone with TradingView mobile must check whether label and table-cell tooltips open on tap.

---

## 22. What would make this design wrong

| # | If Phase 6 (or the user) shows … | then … |
|---|---|---|
| W1 | BALANCED emits ~0 markers per 2,000 bars on 5m-15m CME charts with typical history, or FAST markers are mostly hollow | the gate is too strict for the product the user asked for. Lower the range requirement to PROVISIONAL in BALANCED, or change the Auto horizon to the E17 per-TF defaults (10 on 5m), and re-measure. |
| W2 | users read the grey, nearly flat path as "broken" and turn it off, or ask for a sloped path | the trader-UX premise "range beats slope" failed in practice. Promote the scenario bridge to the default **only while a marker is live** (D2's design), keeping the fan. |
| W3 | the marker ledger is below the placebo ledger beyond the cost drag on CME data (not only BTC) | markers subtract value. They must say "worse than random entries so far" or default to OFF, and the user must be told before release. |
| W4 | the K4 gate almost never opens on 5,000-bar charts | the Classic label stays "Draw Score" forever. Either the gate is too strict or the history too short; revisit with Phase 6 P1, never by relaxing honesty. |
| W5 | TradingView mobile shows no label tooltips | the marker record must move into visible text (a second marker line or a compact record row on the status line). |
| W6 | E2's R10 verdict reverses the C3 null, or E17's per-H results fail R10 | the tested-record sentence and the horizon Auto rule change. |
| W7 | the CRR gate is irrelevant to how the user sizes (fixed contracts) | the cost check must switch to CMR by default, and the marker rate changes. |
| W8 | traders use outcome tags to cherry-pick ("it worked last time") | the record display needs the aggregate first ("6/14") and the individual tags dimmer. |
| W9 | label collisions or object caps make the right edge unreadable on phones | reduce Clean to one combined label (targets + status) at the right edge. |
