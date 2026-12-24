# APEX ∞ · Evidence Ledger (Phase 4, single source of truth)

- **Role:** evidence clerk for the Phase 4 lead architect. Written 2026-12-03.
- **R-106 (user decision 2026-12-16; ARCH §20.2 R-106):** BUY/SELL is removed completely and the chart default is the DOL only. The evidence rows stay as evidence. The design consequences drawn from them for M19, M22 and M23 (1O's setups and signals, 1Q's risk and tradeability, 3.8's tradeability permission, 3.12's marker rule) no longer bind the product. The ledger's limits on wording (no edge, win-rate or accuracy claim) still apply to every DOL text.
- **Governing specs:** `dev-notes/brief/APEX_INFINITY_SPEC.md` (APEX ∞, governs) and `dev-notes/brief/APEX_ULTIMATE_SPEC.md` (in force where not overridden). Control document: `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- **Production base:** `indicators/dol_engine.pine` (DOL Engine v2 after the 46-fix overhaul, 2,682 lines). Every "DOL v2" line reference below points to this file, not to the frozen pre-overhaul baseline that `WORKSPACE_INSPECTION.md` cites.
- **Sources read for this ledger (not re-run):**
  - experiments E1-E17 in `apex/research/experiments/`, plus E2's result files (`apex/validation/python/experiments/E2_signals/out/summary.md` and `out/r10/`), because the E2 report file holds only its pre-registration;
  - atlas docs 00-18 in `apex/MARKET_KNOWLEDGE_BASE/`;
  - KB docs 16, 17, 18, 19, 23 and 24 in `apex/APEX_KNOWLEDGE_BASE/`;
  - `apex/research/WORKSPACE_INSPECTION.md`, `DATA_CATALOG.md` and `prototypes/README.md`.
- **Rule used throughout:** every number is quoted from a report section that is named in the row. Where two sources disagree, both are given and the disagreement is listed in Part 2. Nothing here is a new result.
- **As of:** report states read on 2026-12-03. R10 verdicts for **E9** and **E12** (both "confirmed with corrections") and E11's addendum C6 landed while this ledger was being written; they are included. E8's R10 pass was still in progress (inline corrections only). Re-check the rows marked **P** against Part 5 when further verdicts land.

---

## 0. Conventions

### 0.1 Evidence levels (APEX ∞ §1.3)

| Level | Meaning | Examples in APEX |
|---|---|---|
| L1 | Directly observed | OHLC, volume, timestamp, session clock time |
| L2 | Mathematically derived | ATR, lvr, blended unit, distance in ATR, CRR, quantiles |
| L3 | Objectively defined event | confirmed pivot, strict trade-through, close-rule break, FVG, reclaim within N closes |
| L4 | Model-derived interpretation | Draw Score rank, reach estimate, regime label, bias state, marker state |
| L5 | Discretionary hypothesis | "institutional", inducement as intent, manipulation, stop hunt, absorption, smart money |

L5 items are never shown as fact. In this ledger an L5 concept is either EXCLUDE or renamed to its L3 geometry.

### 0.2 Number types (APEX ∞ §17; atlas 13 §0.1)

- **K1** feature or heuristic score.
- **K2** rank among candidates.
- **K3** uncalibrated (or research-calibrated) model estimate.
- **K4** calibrated probability for a registered outcome, stated horizon, on this chart's own resolved outcomes, after the label gate.
- **R** realised rate (a descriptive record of past outcomes, with n and interval).

### 0.3 Decision classes

| Decision | Meaning |
|---|---|
| **CORE** | Computed and used by the engine. Either it carries measured information, or it is required bookkeeping, normalisation, platform safety or a binding user/spec requirement. |
| **CONTEXT-ONLY** | Computed and shown as a label, readout or reason code, with **zero weight** in any score, rank, direction, marker or probability. |
| **OPTIONAL-OFF** | Available behind a setting, OFF by default, zero weight unless a later gate says otherwise. |
| **EXCLUDE** | Not built, or built only offline for research. Failed or untested-and-unjustified features, duplicates and L5 intent claims. |

### 0.4 R10 verification status codes

| Code | Meaning |
|---|---|
| **V** | R10 verified |
| **VC** | R10 verified with corrections (all corrections narrow claims; none reverses a headline) |
| **P** | R10 verification pending: the result is **provisional** and every decision that depends on it is flagged |
| **A** | Atlas or KB evidence: study-level or exploratory tests, red-team reviewed as text (atlas 00-17 carry R10 notes; atlas 18 and KB 18/19 do not), not re-run by R10 |
| **NR** | Not run / not testable with the data on hand |
| — | No test exists; the decision rests on the spec, the platform or a user decision |

### 0.5 Experiment status register (read from each report on 2026-12-03)

| Exp | Topic | Report state | R10 | Decisions that depend on it while pending |
|---|---|---|---|---|
| E1 | forecast paths, bands | complete | **VC** (3 passes, R.5 and R.6) | — |
| E2 | BUY/SELL logic vs baselines after costs | report file = pre-registration only; results in `out/summary.md` | **P** (R10 scripts ran, `out/r10/adversarial.log` "ALL R10 ADVERSARIAL TESTS PASS", `stats.txt`; no written verdict) | marker track-record text (rows 180-182) |
| E3 | DOL hypotheses H1-H6, compact curve | complete | **VC** (R10.4) | — |
| E4 | volatility regime, calibration | complete | **VC** (R10.5, two passes) | — |
| E5 | statistics library | complete | **VC** (R10.6) | — |
| E6 | sweep taxonomy, lifecycle | complete | **VC** (inline, status header) | — |
| E7 | structure rules | complete | **VC** (status header) | — |
| E8 | sessions, time, level types | complete | **P** (R10 in progress on 2026-12-03: inline corrections landed, e.g. Tokyo step +0.384 → +0.379 after a DST-class fix; no verdict yet) | session engine, level-type neutrality on more types, clock resolution |
| E9 | momentum factors | complete | **VC** (R10.6, landed 2026-12-03 while this ledger was written: 0/38 useful at both H unchanged; the CME 1h H = 60 reversion P-ICs fall to 0 under a calibrated null; T5 Wilson intervals 2.6-5.8× too narrow) | — |
| E10 | volume, VWAP, profile, delta | complete | **P** (`r10/` in progress) | volume gate, VWAP/profile decisions |
| E11 | MTF, intermarket | complete (resumed twice; addendum C6 SMT-at-sweep added 2026-12-03, not supported) | **P** (no R10 section yet) | MTF λ = 0, BALANCED abstention, sister-swept shift |
| E12 | tradeability, costs, events | complete | **VC** (landed 2026-12-03: gap/event rates are per position; overshoot is an upper bound on slippage; CRR assumes risk-based sizing; event test on decision *and* entry bar) | — |
| E13 | 60-test stress suite | **`RESULTS_PLACEHOLDER`: not run** | **NR** | release; repaint claims |
| E14 | Pine prototypes P1-P6 | complete (offline) | **P**; TradingView compile, Bar Replay and realtime alerts **NOT RUN** | Pine mechanics of cone, regime, alerts, HTF |
| E15 | ML vs heuristics, ablation | complete | **VC** (two passes) | — |
| E16 | 20 setups, abstention, FAST/BALANCED | complete | **VC** (R10.5) | — |
| E17 | horizons × targets, invalidation | complete (TEST evaluated twice, disclosed C1/C2) | **P** | per-H tables, default horizon, invalidation rules |

---

## 1. The ledger

Columns: **#** · **feature** · **spec §** (∞ = APEX ∞; U = APEX ULTIMATE) · **DOL v2 status** (`indicators/dol_engine.pine` lines) · **tested?** · **result** · **R10** · **L** · **DECISION** · **rationale**.

### 1A. Data integrity and instrument normalisation (Modules 01-02)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 1 | OHLC, volume, timestamp as base inputs | ∞1.3 | exists | — | — | — | L1 | **CORE** | Level-1 data. |
| 2 | Confirmed-bar engine gate (`barstate.isconfirmed` for every decision, transition, ledger update, signal) | ∞25.2, ∞26 | exists: engine L1644-1646; live readouts deliberately ungated L2273-2281 | E14 P5; WI P02 | Ungated `alertcondition()` control fired 10 intrabar events and duplicated 3 bars; the gated script fired 0 (E14 headline 2) | P | L2 | **CORE** | Non-repaint contract; the live PoT path must be brought under it (row 224). |
| 3 | HTF reads via `request.security(expr[1], lookahead_on)`; never below chart TF (`f_tfSafe`) | ∞25.3 | exists: L748 (pattern), L975-977, L1004, `f_tfSafe` L581 | E11 §6; E14 P6; WI P01 | Leaked HTF candle direction inflates accuracy +4.8 to +18.5 pp and flips the E11 A1/A3 nulls to "significant" (+3.1, +2.0 pp); P6 0 mismatches on 275 D checks; WI: a leaking daily read lifts a no-skill win rate 49.6% → 59.5% | P (E11, E14) | L2 | **CORE** | The leak manufactures fake edges; mandatory with a static lint. |
| 4 | New-HTF-period detection from the request's own `time[1]`, not `timeframe.change()` | ∞25.3 | partial: `timeframe.change` used for calendar trackers L1013-1014 | E14 P6 | At 240: `timeframe.change` vs request disagree on 1,693 of 1,699 checks; `time[1]` rule 0 of 1,634 (PineTS, CME session-anchored bars) | P | L2 | **CORE** | Replace `timeframe.change` where the period must match the requested bar. |
| 5 | HTF "fresh read" on the HTF-closing chart bar (`time_close == time_close(htf)`) | ∞25.3 | partial: bias table reads the requested bar's own bias on the closing chart bar L984-1002 | E11 §9.3; E14 R-12 | Causal in Python; Pine early-final test **NOT RUN** offline (PineTS returns the HTF bar's open for `time_close(htf)`, 274/276) | NR | L2 | **OPTIONAL-OFF** | Ship `[1]` + `lookahead_on` by default; enable only after a TradingView check. Conflict C-12. |
| 6 | Instrument normalisation: ticks, ATR units, mixed tolerance `max(k_t·tick, k_a·ATR)`, `round_to_mintick` | ∞24.1, ∞22.1 | partial: ATR units throughout; `syminfo.mintick` L1205-1328; no point value or cash units | KB 23 K4-T1/T2; KB 24; atlas 01 #1 | 1h ATR spans 5.7-556 ticks across 36 roots; a % threshold keeps only 21% of roots in band; one ATR multiple keeps all 34 roots at 7.8-12.3% exceedance (target 10%); FX: ATR exceedance error 0.37-0.88 pp vs fixed pips 3.9-5.9 pp | A | L2 | **CORE** | Spec forbids fixed point thresholds; ATR travels across instruments. |
| 7 | ATR = Wilder RMA(14) of true range on the chart TF | ∞9 | exists L926 (`ta.atr(atrLen)`, default 14 L100) | used by E3, E4, E6, E7, E12, E15 | The unit in which every tested coefficient is expressed | V/VC | L2 | **CORE** | Coefficients in Part 3 are only valid in this unit. |
| 8 | Slow ATR: ATR100 (for lvr and the blended unit); ATR200 floor for ejection | ∞9.2 | partial: ATR200 L927 and `atrE` L930; ATR100 missing | E3 B.6; E4 §6.2 | lvr = ln(ATR14/ATR100) is the second real factor (row 148) | VC | L2 | **CORE** | Add ATR100; keep ATR200 only as the ejection floor. |
| 9 | Blended unit u = √(ATR14·ATR100) | ∞9.2 | missing | E4 §5.2, §6.2 | Expansion-state calibration-in-the-large −5.6 / −6.3 / −8.3 pp (1h H20 / 1h H60 / 5m H60) → −2.0 / −3.2 / −3.5 pp; beats regime rows on 1h and BTC; loses to regime rows on 5m by 0.47-0.60% log loss; choosing it was post hoc | VC | L2 | **CORE** | Simplest unit that removes most of the ATR14 state bias; label the choice post hoc. |
| 10 | Forward-variance clock unit V(H) (intraday volatility seasonality) | ∞9.3, ∞14 | missing (early engine had `sfNow`, WI R15) | atlas 09 R1-R2; KB 17 Q6; E4 R10.2 (T1); E3 B.6; KB 23 Q9 | Clock beats non-clock QLIKE by −0.12 to −0.31 at H = 1 on 5/5 CME 1h series; 5m time-of-day table R² 0.271 vs volatility state 0.071; mean-of-squares clock stable on only 5/34 roots, median-based clock r 0.96-0.98 on index futures | A / VC | L2 | **CONTEXT-ONLY** (level term, provisional) | Real effect on the level of reach probabilities intraday; never a ranking input. Conflict C-02. |
| 11 | Data-quality states: valid neutral / missing / insufficient history / invalid / unavailable | ∞22.3 | partial: na guards, ledger warm-up L205; no explicit state | atlas 11 #14; atlas 18 R9-12; E10 G1 | — (design rule) | A | L2 | **CORE** | Missing data must never count as a negative score. |
| 12 | Volume-trust gate wV (futures 1.0 / crypto, stock 0.6 / tick, forex, cfd 0.4 / index 0) + NO-VOLUME, ZERO-HEAVY, CONSTANT rules | ∞12, ∞24.2 | missing (v2 silently fails on zero volume, WI P16) | E10 G1 (E4b, Q5) | 0% false flags on 9 clean feeds; ≥ 99.4% of natural zero runs flagged; tick volume fails RVOL classes at 5m on 6/6 symbols; two BTC venues disagree on 38.5% of RVOL classes. The 1.0/0.6/0.4/0 numbers are design values; E10 supports only their order | P | L2 | **CORE** | Gates every volume readout; volume has no directional weight anyway. |
| 13 | COLLAPSE gate (median RVOL < 0.2 over one session: contract switch) | ∞24.1 | missing | E10 X3 (exploratory) | 87-100% of contract-switch collapse bars flagged, 0% on clean feeds | P | L2 | **OPTIONAL-OFF** | Debug warning until validated in Phase 6. |
| 14 | Interleaved-contract / roll-bar detector | ∞24.1 | missing | E10 E4a; DATA_CATALOG §0 | Detector misses its specificity bound (YM 1h 2.08 per 1,000 vs ≤ 2); vendor switched index contracts 2-3 weeks before the volume roll; GC 1h 12.9% off-contract | P | L2 | **OPTIONAL-OFF** | Debug warning only. |
| 15 | Gap-bar detector and gap-through guard (no sweep evidence from a gap-through) | ∞7.4 | partial: sweep rule L653; no gap flag | E6 B.0/D.2; atlas 01 #3 | Gap-throughs are 1.1-1.3% of first trade-throughs and are excluded from every sweep statistic | VC | L3 | **CORE** | Keeps lifecycle labels honest. |
| 16 | Non-standard chart guard (`chart.is_standard`) | ∞25 | missing | atlas 18 R9-11 | — | A | L1 | **CORE** | Heikin Ashi or Renko OHLC would corrupt every level. |
| 17 | Delayed-feed detector | ∞24.2 | missing | atlas 02 #3; atlas 15 #3 | — | A | L1 | **CORE** | Header warning and alert suffix. |
| 18 | Warm-up and insufficient-history handling (500-bar percentile, ATR100, n_eff) | ∞22.3 | partial: ledger warm-up L205 | E4; E1 §11.5; E14 Addendum A | PineTS needs a `bar_index ≥ 513` guard for the 500-bar percentile | VC / P | L2 | **CORE** | Every dependent output shows "insufficient history" instead of a value. |
| 19 | Crypto weekend gating and 7-day clock | ∞24.2 | missing | atlas 01 #9; E11 C5 | NQ reference stale on 32.6% of BTC bars (96.6% at weekends) | P | L1 | **CORE** | Sessions and references must not assume a 5-day week. |

### 1B. Market structure (Module 03)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 20 | Fractal pivots, leftmost-wins tie rule; p = 3 internal, p = 5 swing | ∞5.1 | partial: `ta.pivothigh/low` L931-932 (`pivLen` 5), `f_structure` L751-752 (`biasLen` 3); tie rule undocumented | E7 Q1, S2 | Fractal levels are traded through 2.1-2.4 pp less often than a random level at the same ATR distance within 10 bars (F3 48.1% vs 50.3%, n 9,038 OOS), 0.9-1.7 pp beyond the sign-flip null. R10: carried by BTC (71% of pivots); each CME market lies inside its own null band | VC | L3 | **CORE** (geometry, no direction) | Level source for DOL and invalidation. Leftmost-wins is a deliberate departure from TradingView's newest-equal behaviour (atlas 03 Q6), document it. |
| 21 | "Fractal level holds" first-passage offset (−2 pp at ≤ 10 bars) | E7 S2 | missing | E7 Q1 | As row 20; significant on BTC 1h only | VC | L4 | **OPTIONAL-OFF** | Only if Phase 6 calibration confirms; not universal. |
| 22 | ATR-ZigZag legs (k = 3) | ∞5.1 | missing | E7 Q1, S3 | ZigZag levels show no hold effect beyond the null; raw-ATR ZigZag density depends on session (NQ 1h 7.9 Asia vs 29.9 NY per 100 bars) | VC | L3 | **OPTIONAL-OFF** | Display of major legs only; use a deseasonalised ATR if built. Conflict C-16. |
| 23 | BOS / CHoCH by **close** beyond the protected reference | ∞5.2-5.3 | exists: `f_structure` close rule L797-798, L810, L820 | E7 Q2; E3 H3 | 0/10 follow-through tests pass (OOS −0.07 to +0.08 ATR, every CI includes 0). Close vs wick: same follow-through (paired Δ within ±0.04 ATR); close rule has 21-23 pp fewer 5-bar false breaks and 36-59% fewer opposite breaks | VC | L3 | **CONTEXT-ONLY** | Label plus invalidation geometry, zero weight. |
| 24 | Wick-confirmed BOS | ∞5.2 | n/a | E7 Q2 | Same information as close, more flips | VC | L3 | **EXCLUDE** | Duplicate with worse stability. |
| 25 | Swing (external) / internal structure bias state | ∞5, U3 | exists: `f_structure` L750-835; bias table rows L984-1002 | E7 Q6; E7 A11.3 | Direction 0/4 tests; the state's 20-bar hit rate is **2.1-3.7 pp below** the drift baseline (outside the null; F3 negative in 6/6 markets, IS and OOS). Swing CHoCH continuation +2.0 pp [−1.6, +5.3], n 834; swing BOS −2.6 pp | VC | L4 | **CONTEXT-ONLY** | Show as "structure state, not a forecast"; never mapped to P(up). |
| 26 | MSS (raid of a swing, then close through the pre-run swing within 8 bars) | ∞5.3 | missing | E7 S10 (study ict_struct) | 49.4% follow-through, n 4,032 | VC (as cited) | L3 | **OPTIONAL-OFF** | Reason code only. |
| 27 | Failed breakout / breakdown (close back through within F = 5 bars) | ∞5, U3 | missing as an event | E7 S8, C | Base rate 49-58% of close breaks (the modal outcome); fails more than it extends by +4.8 to +7.7 pp vs the null mean, mostly BTC. R10 (post hoc, LOMO): CME 1h breaks followed by reversal −0.30 ATR, period-dependent | VC | L3 | **CONTEXT-ONLY** | Label; BTC asset note only. |
| 28 | Displacement (body ≥ k·ATR[1], body/range ≥ 0.6, two-candle leg) | ∞5.4, ∞6 | exists L949-957 (`dispMult` 1.2) | E7 Q3, C2, R10 | Engine rule DENG +0.13 ATR [−0.01, +0.28] (fail). DB2.0 +0.47 ATR at 20 bars (PASS) but BTC-only; R10: matched to bars with the same 1-bar return +0.17 [−0.11, +0.47] (BTC +0.11 [−0.24, +0.51]) | VC | L3 | **CONTEXT-ONLY** | Attribute (FVG/OB quality, reason code). A crypto continuation term keyed on the signed 1-bar return stays a Phase 6 candidate. |
| 29 | Structural quality score (spec §5.4 composite) | ∞5.4 | missing | E7 (every component); E15 ablation | No component carries direction; STRUCTURE group contributes on 0-1 of 12 datasets | VC | L4 | **EXCLUDE** (as a score) | Its parts survive as attributes; a composite would count one null several times. |
| 30 | HH/HL/LH/LL labels; EQH/EQL within 0.1·ATR14 | ∞5, ∞6 | partial: equal-high merging L1183-1233 (`eqTol` 0.10 L108) | E7 S4; E3 H5 | Not tested for direction; touch counts carry no OOS skill | VC | L3 | **CONTEXT-ONLY** | Labels; EQH/EQL feed pool sources (row 44). |
| 31 | Protected reference and dealing range [protected, weak] | ∞6.3 | partial: `f_structure` returns protected levels and dealing range (L746-748, `protH/protL` L758-759) | E7 S5, S13; atlas 04 #3 | Geometric "weak extreme first" readout: 65.3% observed vs 65.8% predicted, n 12,148 (study ict_struct) | VC / A | L3 | **CORE** (geometry) | Invalidation option; the weak extreme is a labelled DOL candidate. |
| 32 | Premium / discount / equilibrium | ∞6.3 | partial: equilibria used as confluence anchors L1045-1050 | E7 Q5 | 0/5 OOS; CME OOS reverts (−0.85 to −1.4 per dataset), BTC ≈ 0, BTC yearly slope falls from +0.7 to ≈ 0; sign depends on the period | VC | L4 | **CONTEXT-ONLY** | Display only; never direction. |
| 33 | Range box (NR7-seeded, 10-bar box, 7-bar hysteresis, 100-bar life) and range boundaries | ∞5, ∞7.1 | missing | E7 Q4, S15 | NR7 breaks follow the 20-bar trend 63.1% vs a geometric null of 67.8% (4.7 pp less: geometry, not continuation); follow-through n.s.; post-break expansion = ATR-unit artefact (+0.20 vs null +0.16 when decile-matched) | VC | L3 | **CONTEXT-ONLY** | Box edges are DOL levels; no breakout-direction or expansion bonus. |
| 34 | Structure-derived direction vote (`wS` 0.50 in D) and counter-draw ×0.5 | U13 | exists: `wS` L168, `ctrMult` L175 / L733 | E7 Q6; E2 C1; E15 (b); WI X04 | E2 C1 STRUCT_MOM: 0 PASS on 8 datasets × 2 modes; D called the first side right 47.4-52.7% on 8 markets; D-first selection loses 3.8-8.3 pp of first-touch accuracy | VC (E7, E15) / P (E2) | L4 | **EXCLUDE** | Coin-flip skill with a measurable cost. |
| 35 | HTF structure alignment (D/4H/1H agree) | ∞11, U11 | exists: bias table, D vector | E3 H3; E11 A1-A4 | E3: aligned-vs-counter coefficient −0.009 (1h, p 0.90), +0.064 (5m, p 0.34). E11: D/4H agreement on the 1H call −1.0 pp [−3.5, +1.6]; 1H/15m on 5m −1.3 pp [−2.6, −0.0] (wrong sign); DOL hit +3.7 pp [+0.5, +6.9] Holm 0.12, BTC-only | VC (E3) / P (E11) | L4 | **CONTEXT-ONLY** | Consensus readout; λ = 0 (row 133). |

### 1C. Liquidity database and sources (Module 04)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 36 | PDH / PDL | ∞7.1 | exists: key-level trackers L1009-1044, `f_rangeTrack` L859-885 | E3 H1; E8 P1a; E3 B.6 | Nearer PD extreme first 72-74% OOS vs a random pair at the same distances 69-76% (all edge CIs include 0, min Holm 0.70); toward-nearest travel 49.4-53.0%; 5m PD levels reached 5-9 pp **less** than the curve OOS (NQL 40.9% vs 46.3%, n 1,369; CME 39.6% vs 48.5%, n 472) | VC (E3) / P (E8) | L3 | **CORE** candidate; type weight 0 | Geometry carries the information; the label is a reason code. The 5m PD deficit is a pre-registration candidate, not a weight. |
| 37 | PWH / PWL | ∞7.1 | exists L1009-1044 | E8 P1b | Hierarchy PW > PD > session fails (1/3 and 0/3 TFs); on CME 1h OOS the weekly level is reached 14 pp less than the daily at equal distance; NQL PW − PD sign flips IS/OOS | P | L3 | **CORE** candidate; type weight 0 | As row 36. |
| 38 | PMH / PML (monthly) | ∞7.1, U4.1 | missing (from LFP, WI P15) | atlas 03 F01 | Not tested on data | A | L3 | **CORE** candidate; type weight 0 | Required by spec; geometry only. |
| 39 | Developing day/week high and low | ∞7.1 | missing as candidate | — | — | — | L3 | **CONTEXT-ONLY** | Provisional state; never a confirmed target. |
| 40 | Session highs/lows (Asia, London, NY AM, NY PM, custom) | ∞7.1, ∞14 | exists: `f_sessTrack` L887-916 (bar-open membership); inputs L117-121 | E8 H2a/H2b, P1a; E3 B.6 | Bar-open membership is exact only when both boundaries fall on the bar grid (0 errors in 148 such cells, 33,297 instances); otherwise wrong on 50-95%; on 1H the NY AM range is wrong on 80.2% of 764 NQL days. Session type 0/33 Holm | P | L3 | **CORE** candidate with exact membership (row 123); type weight 0 | — |
| 41 | Opening-range high/low (OR15/OR30) | ∞7.1, ∞14 | missing | E8 D.2.3; E16 EX_ORB | OR levels only from ≤ 15m data; EX_ORB as a signal dropped (no edge after costs) | P / VC | L3 | **OPTIONAL-OFF** | Pool source when ≤ 15m data exist. |
| 42 | Chart-swing BSL/SSL | ∞7.1 | exists L1914-1939 | E3 (SW pools); E7 Q1 | See rows 20 and 147 | VC | L3 | **CORE** | — |
| 43 | HTF/STF swing liquidity with external registry (eviction, re-entry) | ∞7.1 | exists L1940-2015, `f_pushExt` L1304-1336 | E3 H6 (hierarchy); WI P11 | Level-type hierarchy adds nothing OOS (row 128) | VC | L3 | **CORE** (registry mechanics); tier weight 0 | Keeps far pools without bloating the pool. |
| 44 | Equal-high/low clusters as pools ("EQ strength") | ∞7.1, ∞7.3 | partial: EQ merge counts L1197-1233 (outer branch dead, WI R06) | atlas 03 open Q1 | Conflicting study results: calib_ml +0.29 logit (Holm p 0.007, 1H) vs ict_liq +0.3 ± 1.8 pp (null); not in E3 | A | L3 | **CORE** candidate; EQ strength weight 0 | Pending LIQ-E3. Conflict C-19. |
| 45 | Chart FVG boundaries as targets | ∞6.1, ∞7.1 | exists L958-965, step 13 L2061-2084 (quality-gated) | E3 H4a | Edge vs random level +1.4 pp (1h OOS, CI −0.6/+3.2), −1.7 pp (5m OOS, CI −3.4/−0.1); IS −1.5 / −0.9 pp | VC | L3 | **CORE** candidate; type weight 0 | Behaves like a random level at the same distance. |
| 46 | HTF FVG targets | ∞6.1 | exists: `f_htfFvg` L837-849, step 12 L2016-2060 | E3 H4a; atlas 05 #5 | As row 45 | VC | L3 | **CORE** candidate; weight 0 | — |
| 47 | Order-block boundaries as targets | ∞6.2, ∞7.1 | exists: step 8 L1825-1913 | atlas 05 #11 | Reach −1.8 to +2.4 pp vs baseline (study) | A | L3 (definition) | **OPTIONAL-OFF** | Zero weight; labelled "last opposing candle before a BOS". "Institutional" wording is L5 and excluded. |
| 48 | Internal-range / retracement liquidity (IRL/ERL) | ∞7.1, U4.3 | partial: internal bias only | atlas 03 #13 | Research-only | A | L3 | **OPTIONAL-OFF** | — |
| 49 | Round numbers, historical refs, IPDA 20/40/60 names | ∞7.1 | missing | atlas 05 #15; atlas 03 F07/F08 | IPDA ±0.8 pp vs random (study) | A | L3 | **OPTIONAL-OFF** | Naming only. |
| 50 | Opening gaps (NDOG/NWOG ≥ 0.10·PDR, full-fill target) | ∞6 | missing | atlas 05 #12 | +7.4 pp (z 2.2, n 188) for large index-futures gaps; BTC weekend gaps continue; S&P cash result withdrawn | A | L3 | **OPTIONAL-OFF** | Futures/equities only; pending ICT-E12. |
| 51 | Midnight open and session opens as anchors | ∞14 | exists: input L235, `f_sessOpen` L850-856, anchors L1045-1050 | WI X08; atlas 05 #13 | Midnight open +0.3 ± 1.1 pp, 1,412 instrument-days | A | L3 | **OPTIONAL-OFF** | Display anchors, zero weight. |
| 52 | Candidate data model (id, source, side, price, bounds, formation and confirmation time, age, touches, cluster id, ATR and tick distance, HTF relevance, sweep count, state, invalidation, expiry) | ∞7.2 | partial: `type Level` L334-367, `f_newLevel` L1177 | E6 Part D; atlas 03 | Needed by the state table | VC | L2/L3 | **CORE** | Bookkeeping; tick distance and confirmation time must be added. |
| 53 | De-duplication at creation: merge within 0.10·A into a live same-side level (outer price, max tier) | ∞7.2-7.3 | exists: `f_findLiq`, `f_mergeAt`, `f_mergeLiq` L1183-1233 | E6 D.1 | 40.2 / 39.0 / 22.9% of candidates merge (1h / 15m / 5m); the 0.10 tolerance itself is not calibrated | VC | L2 | **CORE** | Spec: no duplicate candidates. |
| 54 | Exact anchoring on the printing candle (`f_anchorScan`, `f_barAtTime`, `f_x`) | ∞25.5 | exists L1234-1303, `f_x` L421, `max_bars_back(time, 5000)` L39 | WI P10 | — | — | L1 | **CORE** (display) | Preserve v2 logic. |
| 55 | Origin lockout (array not a target until price has left: 3 bars and 1 ATR) | ∞7.7 | exists: inputs L145-146, `evaluate` L696+ | atlas 05 #2; WI P22 | Median first touch 2 bars after formation (study) | A | L2 | **CORE** (bookkeeping) | Prevents self-targeting. |
| 56 | Pool budget and ejection (`poolMax` 40; far levels ejected) | ∞25.5 | exists L141-145, step 3 L1686-1721, step 18 L2152-2169 | E6 D.2 states 13-14 | Ejected 0.2-0.5% (1h), 1.8-3.0% (15m), 6.8-7.8% (5m) of candidates; no age at which a level behaves differently | VC | L2 | **CORE** (resource rule) | Expiry is a resource rule, not evidence. |

### 1D. Liquidity clustering (Module 05)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 57 | Bounded-span clustering with identifiable constituents | ∞7.3, U4.4 | partial: stack window `clusATR` 0.75 L110, `f_stackSide` L1337-1372 | atlas 03 #3; WI P14 (LFP) | Not calibrated by E6 | A | L3 | **CORE** (bookkeeping, display) | Spec requires identifiable members. |
| 58 | Stack strength ("outermost is the draw", inner ×0.70) | ∞7.3 | exists: step 16 L2106-2122 | E3 H6; WI R05 | Stack: 1h −1.90 [−4.59, +0.86], 5m +2.11 (Holm 0.088); 1h IS +0.097 is BTC (CME-only p 0.19) | VC | L4 | **EXCLUDE** (as weight) | Kept as an attribute. |
| 59 | Price-region object (one region per price area across pools, FVGs, OBs; confluence logged at zero weight; self-confluence excluded) | ∞7.3, ∞35.15 | missing | atlas 05 #1; atlas 00 MTH-1 | Raw/merged object ratio ≈ 1.97-2.0 (study) | A | L3 | **CORE** | Stops one impulse being counted as several confirmations. |
| 60 | Confluence pillar (`wConf` 15: overlap with PDH/PDL, PWH/PWL, opens, equilibria) | ∞7.7 | exists L157, anchors L1045-1050, `evaluate` L696-738 | E3 H6; atlas 03 #14 | Type and hierarchy add nothing OOS | VC | L4 | **EXCLUDE** | Count survives as a logged reason code. |

### 1E. Liquidity lifecycle and sweeps (Module 06)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 61 | 14-state liquidity machine (Discovered … Expired) | ∞7.4 | partial: track/sweep/partial/eject L680-691, steps 2-3 L1677-1721 | E6 Part D | Full transition table with observed shares (84,580 first trade-throughs, 126,853 placebos, 21 series; R10 BTC daylight-saving fix, no A.8 decision changed) | VC | L3 | **CORE** (bookkeeping, no direction) | Conflict C-15 (10 vs 14 states). |
| 62 | Sweep = strict trade-through (`high > P`); exact equal = "touched" | ∞7.4 | exists: `touched()` L653-655 | E3 A.0; E6 A.2 | Definition used by every reach test | VC | L3 | **CORE** | One sweep definition engine-wide. |
| 63 | Reclaim window N = 3 closes (incl. the sweep bar) | ∞7.4 | missing | E6 T3, D.1 | 83 / 80 / 80% of reclaims within 20 bars happen by the 3rd close; per dataset 4 for NQL 5m and 6B 5m (3-vs-4 moves coverage ≈ 3 pp) | VC | L3 | **CORE** | Universal across 5m-1h. |
| 64 | Acceptance K = 3 consecutive closes beyond | ∞7.4 | missing | E6 C9, D.1 | Pre-registered estimand not identified (rises to the grid edge, K = 6); real J = placebo J (−0.029 to +0.023); exploratory plateau from k = 2-5 | VC | L3 | **CORE** (convention, K = N) | Bookkeeping; acceptance is not level-specific. |
| 65 | Failed-breakout window M = 11 bars after acceptance | ∞7.4 | missing | E6 C9, D.1 | 11 [11, 12] (1h), 11 [10, 13] (15m), 11 [11, 12] (5m); OOS 12 / 11 / 11; hazard 5-7% → 2-3% per bar, equal to the placebo hazard | VC | L3 | **CORE** (bookkeeping) | Not a behavioural boundary. |
| 66 | Wick-probe vs sweep-and-reclaim boundary p = 0.33 ATR | U4.6 | missing | E6 T3 | p = 0.319 / 0.333 / 0.343 ATR; WP and SR behave identically; coin-flip penetration p50x ≈ 0.38 ATR | VC | L3 | **CONTEXT-ONLY** | Display label only. |
| 67 | Sweep subtypes (WP, SR, late reclaim, FB, accepted-and-held, acceptance) as directional evidence | U4.6, U4.8, ∞7.4 | exists as `liqEvt` raid lean L1663-1676 | E6 B.2; E3 H2; E16 B.9; E2 C2 | 0/42 subtype × TF × split real-minus-placebo tests pass (nearest miss 15m WP OOS +4.6 pp, Holm 0.084); E3 R3 reversal edge +1.2 pp 1h / −1.0 pp 5m (R3 − W +0.55 / −0.10); held vs rejected raids: no edge vs geometry-matched entries (E16); E2 C2: 0 PASS | VC (E2: P) | L3 | **CONTEXT-ONLY** (reason codes) / **EXCLUDE** (as direction) | Every subtype tracks the driftless race geometry within about ±5 pp. |
| 68 | `liqEvt` aggregation into D (`wL` 0.30, half-life 24) | U13 | exists L172-174, L1663-1676, step 14 L2085-2093 | E6 B.7 | Sum over-counts 1.15 / 1.10 / 1.10×; flips sign on ≈ 25% of raid bars; q99 one-bar ΔD 0.45 vs the 0.35 gate | VC | L4 | **EXCLUDE** (`wL` = 0) | One event per side per bar survives for reason codes. |
| 69 | Unconfirmed (intrabar) sweep flag | ∞7.4, ∞26 | exists: live sweep L1624-1643 | E6 B.4 | A live breach closes back inside 49-51% regardless of when in the bar; penetration < 0.1 A → 54 / 60 / 70%, ≥ 1 A → 36 / 33 / 26% (1h / 15m / 5m) | VC | L3 | **OPTIONAL-OFF** | Display-only transient tag; never scoring or confirmed alerts. |
| 70 | Approaching band d_app(H) = 0.33·H^0.57 ATR (≈ 1.22 at H = 10); "imminent" d80(3) ≈ 0.18 ATR | ∞7.4 | partial: test proximity `testATR` 0.30 L111 | E6 T7, D.1 | Universal across 5m-1h; √H rejected (β CIs 0.52-0.62); real levels are reached like random prices within ±2 pp beyond 1 ATR, 2-5 pp less under 1 ATR at H ≤ 5 | VC | L2 | **CORE** (state threshold) | Preferred form: P_reach(H) ≥ 0.5 from the reach model. |
| 71 | Touch counts / repeated tests as strength | ∞7.4, U4.4 | exists: tests and density L674-678, `testATR` L111 | E3 H5, H6 | Touch counts ΔBrier −0.16 / −0.27 OOS; break-after-touch flat in k; signs flip IS/OOS; touches ≥ 3 rare (n 20 / 16 IS) | VC | L4 | **EXCLUDE** (as weight) | Count kept as an attribute (spec §4.4). |
| 72 | Age / freshness / expiry | ∞7.2, ∞7.4 | exists: freshness pillar `wFresh` 10, `halfLife` 150 L150-156 | E3 H6; E6 B.6 | log age −1.19 [−2.14, −0.22], freshness −1.14 (1h, slightly hurt); no age from 0 to ≥ 10 trading days or 2,000 bars is reached differently from a random level at the same distance and hour; the one 15m hit was clock composition | VC | L4 | **EXCLUDE** (as weight) | Expiry = resource rule; optional "fresh" reason code (same-bar rejection +2-3 pp IS, n.s. OOS p 0.054). Conflict C-20. |
| 73 | Partial mitigation / partially consumed zone | ∞7.4 | exists: step 3 L1686-1721 | E6 (not calibrated for zones) | — | — | L3 | **CORE** (bookkeeping) | No weight. |
| 74 | Prior sweep count (24 bars) | ∞7.2 | partial | E3 H6 | 1h +1.53 [−2.72, +5.73], 5m +0.10; IS signs opposite by TF; CME-only n.s. | VC | L4 | **EXCLUDE** (as weight) | — |
| 75 | Post-sweep burst variance term | U4.6 | missing | atlas 03 F20; atlas 02 #6 | Study-level only | A | L2 | **OPTIONAL-OFF** | Pending LIQ-E11. |
| 76 | Live intrabar sweep alert | U18 | exists: `alert(sweepMsg, alert.freq_once_per_bar)` L2299 | E6 B.4; WI C13 | Coin flip at the moment it fires | VC | L3 | **OPTIONAL-OFF** | Opt-in "provisional" alert only. |

### 1F. Imbalance and ICT/SMC zones (Module 07)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 77 | FVG detection (3-bar gap ≥ k·ATR) with bounds, CE, formation ATR, age | ∞6.1 | exists L958-965 (`fvgMin` 0.15 ATR L127) | E3 (≥ 0.10 ATR definition); atlas 05 #5-7 | As candidates: row 45 | VC / A | L3 | **CORE** (geometry) | Spec requires the full FVG record. |
| 78 | FVG quality score | ∞6.1 | exists: `fvgQBase` L965, `fvgQMin` 0.45 L128 | atlas 05 #5 | Quality never improves reach (study ict_pd) | A | L4 | **CONTEXT-ONLY** | Clutter filter only. |
| 79 | Void merge of consecutive same-direction FVGs | ∞6.1 | missing | atlas 05 #6 | 15-22% of FVGs occur in runs; no edge either way | A | L3 | **CORE** (de-duplication) | Spec: adjacent FVGs from one impulse are not independent. |
| 80 | Mitigation tracking (touch / CE / full delivery) | ∞6.1 | exists: `delivIn` L136, delivery logic in step 3 | atlas 05 #7; WI P18 | Readout computed from the distance model (study) | A | L3 | **CORE** (bookkeeping) | — |
| 81 | iFVG (inversion on a full close through) | ∞6 | exists: step 5-6 L1729-1807; `showIFVG` default ON L209 | WI P19; atlas 05 #10 | First retest holds 49.1-50.2%, n 25,244 (study ict_pd) | A | L3 | **OPTIONAL-OFF** (ON in the Classic preset, dark-green boxes) | No reaction edge; user's look. |
| 82 | Order blocks | ∞6.2 | exists: step 8 L1825-1913 (`useOB` ON L130) | atlas 05 #11 | Reach −1.8 to +2.4 pp; no reaction edge in the study | A | L3 | **OPTIONAL-OFF** | Zero weight; spec: no random candle called "institutional". |
| 83 | Breaker blocks | U5 | exists: step 7 L1808-1824 (`useBRK` ON L134) | atlas 05 #9 | −5 to −9 pp reach on 1H; the v2 rule reproduces only 11-24% of template breakers | A | L3 | **OPTIONAL-OFF** | Corrected definition if kept. |
| 84 | Mitigation / rejection blocks, BPR, liquidity voids, OTE, CE as signals | ∞6, U5 | CE exists as a delivery level | atlas 05 #16-17; atlas 00 MTH-18 | Research-only or excluded | A | L3/L5 | **EXCLUDE** (from scoring; CE kept as attribute) | — |
| 85 | Opposing untouched FVGs as path barrier | ∞7.6 | missing (WI R02 proposed a path cost) | E3 H4b + R10 | Pooled 1h −0.105 logit per FVG (p 0.0014) comes from BTC only; CME 1h +0.053 (p 0.36); 5m −0.028 (p 0.32); OOS ΔBrier +0.58 [−3.42, +4.51] | VC | L4 | **CONTEXT-ONLY** (reason code); crypto ≥ 1h tiny weight −0.1 per FVG (cap 2) **OPTIONAL-OFF** | Conflict C-17. |
| 86 | Inducement density term | ∞6 | exists: `indScore` L943-946 in the density pillar | atlas 06 WYK-1; atlas 05 #17 | Removes up to 5.5 points from pools with no evidence; birth-value bug | A | L5 (as intent) | **EXCLUDE** | Keep only the L3 geometry ("internal pool swept"). |
| 87 | Coiling density term | ∞6 | exists: `coilScore` L938-942 | atlas 06 WYK-1 | No evidence | A | L4 | **EXCLUDE** | — |
| 88 | AMD / Judas / Power of 3, Silver Bullet, macros, session-manipulation hypotheses | ∞6 | killzones exist L1052-1062 | atlas 05 #17; atlas 00 MTH-18; WI X05 | Macro windows +0.6 ± 0.5 pp (61k windows) | A | L5 | **EXCLUDE** | Level-5 hypotheses; no measured effect. |

### 1G. Trend and momentum (Module 08)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 89 | Moving averages (EMA/SMA/WMA/HMA/KAMA/DEMA/TEMA), stacks, slopes, separations, crosses | ∞11, U8 | missing | E9 Q1-Q3; E2 B1; E16 B_TREND | 22 trend/momentum features hold ≈ 2.6 effective dimensions (PC1 55-59%); 0/38 signals useful at H = 20 and H = 60; EMA-cross baseline negative after costs in every TF | VC | L2 | **EXCLUDE** (as inputs/votes); one EMA200 line **OPTIONAL-OFF** | Redundant and uninformative. |
| 90 | RSI, Stoch, StochRSI, MACD, ROC, CCI, DMI/ADX, W%R, TSI | ∞11.1 | missing | E9 Q1, T5 | 68 of 231 pairs redundant (dist20~RSI 0.98, slope50~MACD 0.98, RSI~DI diff 0.93); 10 classic votes have mean ρ 0.43-0.48 → N_eff ≈ 1.9-2.0 of 10; all 10 agree on 24.5-29.6% of bars (76-144× independence); hit rate flat in vote count | VC | L2 | **EXCLUDE** | Spec: RSI and StochRSI are not two confirmations. |
| 91 | Consolidated factors TREND, MOMCHG (⊥), STRETCH | ∞11, ∞22.2 | missing | E9 D1; E15 ablation | 0 P-IC in 570 OOS tests at H = 20 (4.6% at abs z > 1.96 = null rate); 0/24 models add over TREND-only; 22-feature ridge loses 0.008-0.014 IC; TREND/MOMENTUM groups 0-1/12 datasets in E15 | VC | L2/L4 | **CONTEXT-ONLY** | One descriptive trend state; weight 0 in every regime. |
| 92 | Divergence (RSI regular/hidden, multi-swing) | ∞11.2 | missing | E9 Q4; E16 RV_DIVERG | 0/12 tests; CME confirmed-pivot divergences reverse first 50.5% vs 50.2% without divergence; BTC mixed sign | VC | L3 | **EXCLUDE** (as signal); label **OPTIONAL-OFF** | A warning label at most. |
| 93 | Trend efficiency ER20 (direction-free) | ∞13.1 | missing | E4 R5; atlas 09 #7 | Trend/range labels no more persistent than on direction-randomised data; ER hysteresis 0.46 enter / 0.36 exit cuts flips to 77-85 per 1,000 bars vs 248-261 naive | VC / A | L2 | **CONTEXT-ONLY** | Display and ledger stratification only. |
| 94 | "EXTENDED" stretch descriptor (abs(price − EMA20) ≥ 2·u_H) | ∞11 | missing | atlas 10 #5; E16 RV_EXHAUST | No reversal edge (setup dropped) | A / VC | L2 | **OPTIONAL-OFF** | Location context; no reversal claim. |
| 95 | Per-chart learned momentum weight (shrunk online logistic) | ∞22.4 | missing | atlas 10 #2 vs E9, E15 | E9: no regime gives any factor a reliable sign (5/240 Holm-significant differences = chance); E15 (b) 0/12 | VC | L4 | **EXCLUDE** | Conflict C-14. |
| 96 | Forecast drift from momentum / regression (v2 `potMu`, `driftW` 0.5) | ∞16.3 | exists: L967-969, used in `f_potModel` L1425 and live PoT L2280 | E1 §4-5; E15 HEUR0; study quant_pot | Regression extrapolation 7-118% worse than the random walk; engine-style momentum 6-23% worse; zero drift improves log loss +3.66% (CI +2.99 to +4.32, 326 symbol-days) | VC | L2 | **EXCLUDE** (drift = 0 everywhere) | Largest single probability error in v2. |

### 1H. Volatility and regime (Modules 09, 16)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 97 | Volatility regime: ATR14 percentile over 500 bars, Hys-B (COMPRESSED ≤ 15 / exit > 35; EXPANDED ≥ 85 / exit < 65; dwell 10); time-of-day-deseasonalised variant intraday | ∞9.1, ∞13 | missing (early engine `atrPct`) | E4 R1, §6.1, R10.2; E14 P4 | States last 1.6-3.9× shuffled data (deseasonalised 2.5-2.7×); Hys-B 17-22 switches per 1,000 bars; R10 T1: on 5m the raw state is mostly the session clock (0/8 cells survive, 6/8 seasonal); P4 Pine parity 0 mismatches | VC (E4) / P (E14) | L4 | **CONTEXT-ONLY** (label); the continuous percentile feeds calibration audits | Real, persistent, weakly informative. Conflict C-01. |
| 98 | Deseasonalised z-hysteresis volatility axis (z of ln L_f/L_s, ±0.43 / ±0.30, dwell 3) | ∞9.1 | missing | atlas 09 #4 (R6-T7) | κ at lag 12 +0.46 to +0.55 (5m), +0.24 to +0.33 (1H), +0.32 (BTC) vs +0.09 random walk; never compared with E4 (VOL-X11) | A | L4 | **EXCLUDE** (for now) | Phase 4 must ship one state. Conflict C-01. |
| 99 | Bollinger-bandwidth compression / squeeze / NR7 / raw ATR percentile as inputs | ∞9.1, U9 | missing | E4 R1; E7 Q4; atlas 09 #16 | BBW compression barely more persistent than chance and the least informative | VC | L2 | **EXCLUDE**; TTM squeeze-off alert **OPTIONAL-OFF** | — |
| 100 | Compression-breakout bonus / expansion-extension penalty | ∞9, U9 | missing | E4 R3; E7 Q4; E16 EX_COMPRESS | No OOS difference in failure rate or follow-through; BTC 20-bar breakouts fail more than they extend in every state (one asset) | VC | L4 | **EXCLUDE** (label only; BTC context note) | — |
| 101 | Volatility shock / abnormal-move flag (TR ≥ 3 ATR) | ∞9.3, ∞13 | missing (early engine spike detector, WI R20) | E17 B3; atlas 09 #5 | Cone coverage after shocks needs widening for ≈ H/4 bars (descriptive only); forward range +15 to +36% (5m, BTC, daily), +3 to +12% (1H); mean direction changes sign by TF | P / A | L3 | **CONTEXT-ONLY** | Widens the cone and feeds tradeability; never direction. |
| 102 | Trend / range / transition labels (spec's 10 market states) | ∞13 | missing | E4 R5; E16 AB_UNSTABLE; KB 17 Q10 | Labels' stability equals their window mechanics; Markov-switching labels flip every 4-6 bars | VC / A | L4 | **CONTEXT-ONLY** | Display; no logic switches on them. |
| 103 | Regime-adaptive weights (momentum in trend, mean reversion in balance) | ∞22.4 | missing | E9; E4 R5; atlas 00 MTH-3 | No regime gives a reliable sign (chance-level count) | VC | L4 | **EXCLUDE** | Spec says test, not assume; tested null. |
| 104 | Volatility estimators (GK+gap, Parkinson, RS, YZ, EWMA, GARCH) | ∞9 | missing: v2 uses σ50 = stdev of close changes L968 | atlas 09 #3; KB 17 Q5, Q7 | Pure intrabar estimators collapse on gappy data (+965% QLIKE on GC 5m); v2 σ50 below the median of 8-10 forecasts at H = 1 on all six 1h sets; GARCH sits on the integrated boundary | A | L2 | **OPTIONAL-OFF** (GK+gap level); GARCH in Pine **EXCLUDE** | ATR14 / blended unit stays the shipped unit. |
| 105 | Absolute-range forecast from the volatility state | ∞9.3 | missing | E4 R1, T1; KB 16 Q3 | State adds ≈ 0 beyond time of day except 1h H = 20 (+0.043 [0.000, 0.081], Holm 0.27); quantile regression on volatility lowers pinball at τ 0.9 by 5.6-15.3% | VC / A | L4 | **CONTEXT-ONLY** | Enters only through the cone quantiles (row 192). |
| 106 | HMM / GMM / ML regime engine | ∞13, ∞18 | missing | E15 D3.7; KB 19 §9 | HMM splits bars into "quiet" and "single large bar" | VC | L4 | **EXCLUDE** | — |
| 107 | Implied-volatility blend, vol-of-vol widening, HAR | ∞9 | missing | atlas 09 #11, #14, #15 | IV +0.3 to +1.6% intraday over the clock; vol-of-vol untested; HAR mixed (−6.7% SPX, +2.1% NDX) | A | L2 | **OPTIONAL-OFF** / research | — |

### 1I. Volume, auction, order flow (Modules 10, 11)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 108 | RVOL vs median same-slot baseline (N = 20 sessions, ≥ 10) | ∞12 | missing | E10 Q1, E5 (HF1-HF3), E4d | No follow-through information at breakouts or sweeps; the one pass (H1.4, Holm 0.045) is 91% Asia hours and failed the 21-instrument hold-out (−1.4 pp [−6.0, +3.2]); fixed cut-offs do not transfer (6/11 series outside ±3 pp) | P | L2 | **CONTEXT-ONLY** | Readout, normaliser and THIN input. |
| 109 | THIN / low-liquidity flag (RVOL ≤ 0.3) | ∞12, ∞20.3 | missing | atlas 08 #4; E12 B1 | Asian/thin hours cost 2.4-3.6× more per unit of movement | A / VC | L2 | **CORE** | Feeds tradeability and alert suppression. |
| 110 | Volume as breakout/sweep filter (stopping volume, effort vs result, climax) | ∞12, U4.6 | missing | E10 G3; atlas 06 WYK-3 | H1.1-H1.3 fail; breakout volume HF3 +4.2 pp [−0.4, +8.6] fails | P / A | L2/L5 | **EXCLUDE** | — |
| 111 | Session VWAP and distance in ATR | ∞12.2 | missing | E10 Q2; E16 RG_VWAP | No reversion or continuation edge at 5m or 1h; VWAP setup negative after costs | P / VC | L2 | **OPTIONAL-OFF** | Context; TWAP fallback labelled "no volume". |
| 112 | VWAP σ_u bands | ∞12.2 | missing | E10 E6 | Cover ≈ 65% (±1σ) and ≈ 97% (±2σ) of traded volume, not 68/95; σ_u stable from 1m to 1h, standard σ shrinks 8% on 1h | P | L2 | **OPTIONAL-OFF** (Detailed) | Never described as probability bands. |
| 113 | Anchored / rolling / multi-session VWAP; VWAP slope, cross, reclaim as features | ∞12.2 | missing | atlas 08 #9, #13 | — | A | L2/L3 | **OPTIONAL-OFF** (AVWAP display); **EXCLUDE** (as features) | — |
| 114 | Volume profile (session/composite) from intrabars: VA zone, POC band | ∞4.2 | exists: 1H OHLCV feed L1063-1102, `f_profile` L1506-1537 | E10 Q3, X1; atlas 07 | Naked POC and VA edges reached at the distance-matched rate; VA robust from coarse intrabars, POC only to ±1-3 rows | P | L2 | **OPTIONAL-OFF** | Labelled estimate; never targets. |
| 115 | LVN zones and profile path-cost multipliers (×1.10 / ×0.85) | ∞4.2, ∞7.6 | exists: inputs L216-221, `f_pathVol` L1539-1547, `usePathVP` ON L164 | E10 Q3; WI X06; atlas 07 AMT-1 | LVN shows no speed effect (secondary statistic opposite sign); v2 multipliers wrong-signed or null, 63-86% of "thin" are clamp artefacts | P / A | L2 | **EXCLUDE** (path cost); LVN display **OPTIONAL-OFF** | Conflict C-18. |
| 116 | Market Profile / AMT context (TPO, IB, value migration, acceptance/rejection, 80% rule) | ∞4, ∞4.1 | missing | atlas 07; E16 RG_VAROT | 80% rule setup dropped (no edge after costs) | A / VC | L3 | **OPTIONAL-OFF** (Detailed context row); 80% rule **EXCLUDE** | — |
| 117 | Candle delta, CVD, absorption, footprint, VPIN, iceberg detection | ∞3.4 | missing (early engine proxy, WI R21) | E10 Q4b/c, F2; atlas 02 #1, #12 | Bar-sign and close-location proxies add nothing beyond the bar's own return (ΔR² −0.020 to +0.018); vs true Binance aggressor flow, 1-minute intrabars agree 55-64% vs 62-66% for the hourly candle (ΔR² ≤ 0.009) | P / A | L2 (proxy) / L5 (absorption) | **EXCLUDE**; "estimated pressure (proxy)" **OPTIONAL-OFF**, weight 0 | Spec: never fabricate order flow. |
| 118 | Open interest | ∞12.1 | missing | DATA_CATALOG §0 | No OI data on disk | NR | L1 | **EXCLUDE** | Never substitute volume for OI. |
| 119 | Volume term in the range/volatility forecast | ∞9.3 | missing | E10 F3 (H9.1) | +0.0069 (5m) / +0.0055 (1h) OOS R² at H = 12, below the 0.02 materiality bar | P | L2 | **EXCLUDE** | — |
| 120 | Wyckoff phases, spring/UTAD, composite operator, accumulation/distribution | U6 | missing | atlas 06 | Exclusions recorded; raid-as-reversal already null (rows 67, 160) | A | L5 | **EXCLUDE**; "RANGE H / RANGE L" names **OPTIONAL-OFF** | — |
| 121 | Market-impact models (Kyle λ, square root, Almgren-Chriss, IS) | ∞3.3 | missing | atlas 02 #11; atlas 16 #13 | Not supportable from OHLCV | A | L4 | **EXCLUDE** (in Pine); square-root impact note with user size **OPTIONAL-OFF** | Spec: implement only what data supports. |

### 1J. Session and time (Module 12)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 122 | Session templates in home IANA zones, DST re-evaluated daily, configurable | ∞14 | partial: one zone input `tz` = America/New_York L234; Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-12:00 NY time L117-121 | E8 H2c, H2d, D.2 | London-open volume step follows London time (+0.559 [+0.384, +0.738]); Tokyo step follows Tokyo time (+0.379 [+0.288, +0.471] after an R10 DST-class fix, was +0.384); an ET-fixed London window differs on 83.3% of US/UK mismatch days | P | L1 | **CORE** | Spec: never hard-code one local clock. Conflict C-27. |
| 123 | Session-membership exactness test, lower-TF intrabar fallback, "approximate" flag | ∞14 | missing (bar-open `time()` L851, L888) | E8 H2a, H2b | See row 40: 80.2% of 1H NY AM days wrong with bar-open membership | P | L1 | **CORE** | — |
| 124 | Killzones, killzone affinity `f_kzAff`, off-killzone hysteresis ×2 | ∞14 | exists: `f_kzAff` L627-633 used at L2135; killzones L1052-1062; `kzHx` 2.0 L176 | WI X05; atlas 05 #8; E3 H6 | Macro windows +0.6 ± 0.5 pp (61k); session take rates within ±3 pp of the null | A / VC | L4 | **EXCLUDE** (affinity, hysteresis); killzone HUD label ≤ 1H **OPTIONAL-OFF** | — |
| 125 | Time-of-day volatility clock in the reach-probability **level** (intraday) | ∞14.1, ∞9.3 | missing | E3 B.6 + R10; E8 D.1.4; E15 D3.3; E4 §6.2 + R10 | E3 5m session ΔBrier +55.7 ×1e-4 [+37.8, +71.4], ΔAUC +0.018, Holm < 1e-4, the only secondary result that survives every R10 correction (1h +0.98, Holm 0.63). E8: clock must be at least hourly, half-hourly near 09:30 (a 3-hour clock leaves ±10 pp). E15: only recurring extra term, "not deployable on this evidence". E4: do not add (one-sided; on 5m the clock-only surface matches or beats regime rows) | VC (E3, E4, E15) / P (E8) | L2 | **CONTEXT-ONLY → CORE-provisional for the level only** | Changes all candidates' level together; cannot re-rank. Conflict C-02. |
| 126 | US cash-open volatility window (09:20-10:00 ET) | ∞14.1 | missing | E8 H3a-c | Pre-open range breaks +10.6 to +14.3 pp more than a clock-only null in each of 2023-2025; holdout +13.4 [+2.8, +24.0]; +6 to +8 pp under an exact two-barrier null; 20-minute variance ratio ≈ 1 (not a drive) | P | L3 | **CONTEXT-ONLY** | Label "open volatility window", no bias arrow. |
| 127 | CL 09:00 / GC 08:20 open analogues | ∞14.1 | missing | E8 H3e | +7.7 pp (Holm 0.11), +7.2 pp (Holm 0.25), ≈ 60 days | P | L3 | **EXCLUDE** (not shown) | Inconclusive. |
| 128 | Level hierarchy (PW > PD > session) / tier weights | ∞14, U4.7 | exists: `f_tierW` L523-534 | E8 P1b; E3 H6 | Hierarchy fails in both directions; level type 0/33 Holm (E8), kind slightly hurts on 1h (E3) | P / VC | L4 | **EXCLUDE** | — |
| 129 | Session-level confirmation timing (final at the close of the chart bar containing the session end) | ∞14, ∞26 | partial: `f_sessTrack` emits on the first bar after the session ends L886-916 | E8 D.2.3, D.4.7 | On 4h charts the lag can reach 180 minutes | P | L1 | **CORE** | Non-repaint. |
| 130 | Holiday, short-day and stub-day handling | ∞14 | missing | atlas 01 #4; E8 D.4.6 | — | A / P | L1 | **CORE** | No partial-day PD shown as complete. |

### 1K. Higher-timeframe engine (Module 13)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 131 | Mode templates (Scalping 1H/15m/5m, Day D/4H/1H, Swing W/D/4H, Custom) with auto-fit ladder | ∞24.3, ∞33 | exists L61-96 (`autoFit` L71-96) | atlas 14 F1; WI P23, C9 | — | A | L1 | **CORE** | Context TFs; rows renamed (HTF structure / context / confirmation). |
| 132 | Bias table "Timeframe \| Bias" D/4H/1H | ∞23.3 | exists: Clean table L2519-2540, `showTable` default ON L229 | E7 Q6; E11 A1/A3 | No directional value (rows 25, 35) | VC / P | L4 | **OPTIONAL-OFF** (ON in the Classic preset) | User decision 2; tooltip "confirmed structure state, not a forecast"; may read NEUTRAL. |
| 133 | MTF consensus A_c and effective rows n_eff | ∞11 | missing | E11 §9.2 | Measured accuracy-based reduction λ = 0 (chart call's own OOS excess is negative in all four cells); n_eff ≈ 2.1 / 2.0 of 3 | P | L4 | **CONTEXT-ONLY** | "Consensus over about 2 effective timeframes", never a %. Conflict C-12. |
| 134 | BALANCED abstention on full HTF opposition (A_c = −1) | ∞11, U11 | missing | E11 §9.2 | Removes 21-22% of chart-signal bars; OOS accuracy unchanged (OPPOSED −1.0 vs ALIGNED −2.9 pp DAY) | P | L4 | **CORE** (product choice) | Spec's "reduce confidence or stay neutral"; documented as not an edge. |
| 135 | Previous-HTF-candle race readout | ∞11 | missing | atlas 14 F9 | Zero-drift race (study) | A | L4 | **OPTIONAL-OFF** | Tooltip. |
| 136 | HTF developing (provisional) value | ∞26 | partial: bias table reads the requested bar's bias on its closing chart bar | E11 §6 (L′) | DEV − CONF ≈ 0 for structure (−0.1 to 0.0 pp); −1.2 to +0.7 pp for candle direction: no benefit, only repaint | P | L4 | **OPTIONAL-OFF** | Display "provisional"; never feeds scores or alerts. |
| 137 | Request budget (≤ 5 unique requests by default; merged tuples) | ∞25.6 | v2: three `f_structure` requests L975-977, HTF FVG L1004, 1H feed `request.security_lower_tf` L1067 | atlas 18 R9-07 | — | A | — | **CORE** (constraint) | Every new request (references, intrabars) needs budget. Conflict C-30. |

### 1L. Intermarket, macro and event risk (Module 14)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 138 | Reference symbols with freshness q_ref (ES↔NQ, YM→ES, RTY→ES, GC↔SI, 6E↔6B; none for CL, BTC) | ∞15 | missing | E11 §9.5, C5 | ES-NQ ρ 0.96 (p10 0.92 5m); missing ≤ 0.01% for same-complex index refs; BTC chart / NQ ref stale 32.6% | P | L1 | **OPTIONAL-OFF** | The indicator must work without it. |
| 139 | Rolling correlation and stability display | ∞15 | missing | E11 C4 | Window dispersion 2.6-3.9× iid; monthly ρ heterogeneous (Q p < 0.01 in 11/12 index cells); BTC-NQ quarterly 0.19 → 0.61; ES-CL and GC-CL opposite sign in 31-65% of windows | P | L2 | **OPTIONAL-OFF** | Display; no iid Fisher-z band (2-9× too narrow). |
| 140 | Lead-lag predictive term | ∞15 | missing | E11 C1 | 10 pairs × TF: OOS R²_rel −0.0012 to +0.0032; smallest Holm p 0.16 | P | L4 | **EXCLUDE** | — |
| 141 | Reference-symbol structure agreement | ∞15 | missing | E11 C3 | 1h −2.0 pp [−7.0, +3.1]; 5m +2.5 pp [−3.2, +8.7]; Holm 0.77 | P | L4 | **EXCLUDE** | — |
| 142 | Persistent sister-swept reach shift (PoT logit += β·f_sisW(age)·q_ref, β prior +0.05) | ∞15 | missing | E11 C2, §9.4 | OOS refit +0.138 logit [+0.058, +0.218] (n 168,321 pool-bars, 19,787 in state); placebo −0.035; IS-fitted model improves OOS log loss 0.115 milli-nats/row [0.038, 0.187] (≈ +1 pp); IS alone +0.047 [−0.030, +0.125] | P | L4 | **OPTIONAL-OFF** (provisional) | The only intermarket term that passed its pre-declared rule; target level only, never direction. Conflict C-13. |
| 143 | SMT divergence (at a sweep or as a reversal input) | ∞15 | missing | E11 C6 (addendum pre-registered 2026-12-03 10:07 UTC, before outcomes); atlas 15 #11 | Adjusted for overshoot and raid class, the OOS SMT coefficient is −0.074 [−0.182, +0.033] for the 1-ATR reversal race and −0.061 [−0.191, +0.068] for opposite-pool-first (Holm p 0.35, 13,448 / 10,295 events); raw OOS reversal rate 49.5% with SMT vs 51.0% without; the IS-fitted term makes OOS log loss worse | P | L4 | **EXCLUDE** (as an input); labelled event **OPTIONAL-OFF** | Both OOS signs negative; display only. |
| 144 | Macro relationships (DXY, yields, risk-on/off, curve, basis) | ∞15 | missing | atlas 15 #13-14; KB 16 Q8 | Index futures not demonstrably cointegrated (p 0.08-0.71) | A | L4 | **EXCLUDE** (display references **OPTIONAL-OFF**) | Spec: no permanent relationships. |
| 145 | Manual event windows (text area, tiers A-FOMC / A / B, America/New_York timestamps, empty by default, "unknown" when empty) | ∞15.1 | missing (early engine pre-filled dates, WI R19) | E12 C5, T4d-e | FOMC first-5-minute 1m range 3.7× [3.2, 4.3] other days (still ≥ 2.7× at +120 min); NFP proxy 2.7× [2.1, 3.3]; tier-B Thursday 1.7×; 5m structural stop hit within 30 min on 69% / 68% of positions on FOMC / first-Friday days (controls 28% / 45%; R10: per day, one side's stop is hit on 96% / 89%); the 1.3-1.6R overshoot is an upper bound on slippage (R10); first Friday dilutes NFP (R10: 8 of 36 were not NFP days); CPI NOT RUN | VC | L1 (input) | **CORE** | Feeds tradeability POOR/MARGINAL; never invents timestamps. R10 amendment (design, untested): test the window on the decision bar **and** the entry bar; an event inside the plan horizon → MARGINAL. |
| 146 | News/event detection from price; calendar claims without a feed | ∞15.1 | missing | spec prohibition | — | — | L5 | **EXCLUDE** | — |

### 1M. DOL ranking and target reach (Module 17)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 147 | Distance in ATR, concave in ln d, as the reach and ranking driver | ∞7.5, ∞7.7 | exists: Proximity pillar `wProx` 25 L154, `evaluate` L696-738 (blended with first-passage reach) | E3 B.6-B.7; E8 D.1; E15 ablation; E17 T2 | BASE vs per-dataset climatology Brier skill +17.3% (1h, ΔAUC +0.229) / +14.5% (5m, +0.207); distance dominates E15 permutation importance; E17 touch BSS 0.083-0.256 by H with ECE ≤ 0.027 | VC (E3, E15) / P (E8, E17) | L2 | **CORE** | The ranking information among simultaneous targets. |
| 148 | Volatility regime lvr = ln(ATR14/ATR100) in the reach level | ∞7.5, ∞9 | missing | E3 B.6, B.7, R10.2 #2; E15 HEUR2 | Coefficient −1.341 (1h) / −0.573 (5m); adding lvr to distance gives ΔBrier +57.8 (1h) / +31.2 (5m) ×1e-4; OOS gain by group: BTC +77.0, NQL +30.1, CME 5m +34.7, **CME 1h +16.3 [−33.9, +57.2] (n.s.)** | VC | L2 | **CORE** (CME 1h weight provisional) | High ATR14 relative to ATR100 → a target a fixed ATR14 away is reached less often (volatility mean-reverts). |
| 149 | Side term in the reach model | ∞7.7 | partial | E3 B.7, D.2; E15 HEUR2 | e = +0.110 (1h) / −0.007 (5m); E3: the 1h value is sample drift (BTC/index bull market), must not be hard-coded | VC | L2 | **EXCLUDE** (fixed e = 0) | Chart calibration-in-the-large absorbs drift. Conflict C-03. |
| 150 | Draw Score (K2 rank from the reach model) replacing the v2 five-pillar score | ∞7.7, U4.7 | exists: `evaluate` L696-738, weights L154-158, `minScore` 35 L159 | E3 Part D; E15 D3; WI R02 | v2 pillars beyond distance carry no OOS information (rows 58, 60, 71, 72, 151, 152) | VC | L4 | **CORE** | Rank from distance (+ level terms); displayed as K2 "Draw Score". Conflict C-07. |
| 151 | v2 Freshness, Confluence, Density, Draw pillars and multipliers (counter-draw, killzone affinity, VP path cost, `f_calMult`) | ∞7.7 | exists: L150-176, `evaluate` L696-738, step 17 L2123-2151 | E3 H5-H6; E6; E7; E9; E10; WI X04-X06, R12 | All null or wrong-signed (rows 58, 60, 68, 71, 72, 115, 124, 167) | VC | L4 | **EXCLUDE** | Remove; keep their raw values as reason codes. |
| 152 | Order-flow draw vector D (structure 0.5, displacement 0.2, liquidity events 0.3), direction gate 0.35, "Draw Direction Flip" alert | U13 | exists: L167-176, step 14 L2085-2093, alert L2301-2302, L2307 | E2 C3/C4; E6 B.7; E7 Q6; WI X04 | E2 C3 DOL_DIR and C4 COMPOSITE: 0 PASS; D first-side accuracy 47.4-52.7% on 8 markets | VC / P (E2) | L4 | **EXCLUDE** | No directional information; its alert goes too. |
| 153 | Best buy-side **and** best sell-side target, both always computed; NEUTRAL allowed | ∞7.7, ∞33, U4.7 | partial: two-stage draw-aligned selection step 19 L2170-2249; HTF objective L2378-2388 | atlas 03 #4; WI R03, C4 | — | A | L4 | **CORE** | Spec requires both rankings; avoids D-first selection. |
| 154 | Selection stability (2-bar challenger, hysteresis, optional lock-until-hit) | ∞7.7 | exists: `hyst` 4 pts L160, L2204-2211 | WI P21 | Stability only (no accuracy claim) | — | L4 | **CORE** (display stability) | Drop the killzone multiplier on hysteresis. |
| 155 | Competing targets / which side first (zero-drift race) | ∞7.6, ∞16.2 | exists: `f_race`, `f_raceH` L464-500 (called with drift) | E8 P1c, D.1.3; E3 H1a; WI P05 | Nearer level wins 66-70% of races; gambler's-ruin d_far/(d_near + d_far) within 2 pp at H = 60; understates the nearer level by 3-7 pp at H = 12; "neither within H" 18-41% at H = 12; study 65.3% vs 65.8% predicted, n 12,148 | P (E8) / VC (E3) | L4 | **CORE** (K3, zero drift) | Report "neither within H" as its own outcome. |
| 156 | Path resistance (opposing structure, FVGs, pools) separate from attractiveness | ∞7.6 | missing | E3 H4b, H6 (stack) | No OOS effect outside BTC | VC | L4 | **CONTEXT-ONLY** | Reason code "route contains opposing structure" (spec 7.7 wording), zero weight. |
| 157 | Expected time to target (ETA) | ∞7.7 | exists: ETA-given-hit in HUD (WI X02) | atlas 12/13; study skeptic | ETA-given-hit shows 9 bars at 2 ATR where the true median is 19-25 (survivorship) | A | L4 | **CONTEXT-ONLY** (unconditional ETA, "> H" allowed); ETA-given-hit **EXCLUDE** | — |
| 158 | Expected-reach objective d·PoT(d) (γ input) | atlas 03 F22 | missing | atlas 03 #4, open Q4 | UX decision; LIQ-E13 untested | A | L4 | **OPTIONAL-OFF** | Default rank = reach estimate. Conflict C-07. |
| 159 | DOL target as directional bias / entry | ∞7, ∞35.23 | partial: draw-aligned selection, colour by side | E3 H1b; E2 C3; E15 (c); E16 LQ_APPROACH | Toward-nearest travel 49.4-53.0%; E2 C3 pooled OOS net R FAST −0.086 [−0.146, −0.029], BALANCED −0.065 [−0.143, +0.011]; E15 (c) 0/12, TAKE-ALL net R < 0 on 9/12 | VC / P (E2) | L4 | **EXCLUDE** | Destination ≠ direction ≠ entry. |
| 160 | Post-target continuation vs reversal (REACT) | ∞7, U4.8 | exists: `liqEvt` mapping | E3 H2; E6 B.2; E16 B.9; atlas 00 MTH-4 | Post-sweep race 0.497-0.510 (study); fading a held raid negative in 5/6 cells (one CI excludes 0) | VC | L4 | **CONTEXT-ONLY** (geometry readout); per-chart REACT lifts **OPTIONAL-OFF** behind the gate | — |

### 1N. Probability and calibration (Module 21)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 161 | Raw driftless analytic PoT 2Φ(−d/(σ√H)) shown as "PoT: xx%" | ∞17 | exists: `f_pot` L451-463; label "PoT: xx%" L2449; live value L2280 (capped 0.95) | E15 B.2a, D3.1; WI C2 | HEUR0 (`f_pot`, μ = 0) calibration slope 0.51-0.73, in range on 0 of 12 datasets (over-confident); median −1.64% log loss vs Platt-recalibrated | VC | L4 | **EXCLUDE** (as a displayed number) | Kept only as the fallback prior (row 164). |
| 162 | Per-chart empirical first-passage surface (survival counts) | ∞17.1 | exists: surface L1152, `f_bump/f_surv/f_empPoT` L1387-1424, step 0 L1655 | WI P07; atlas 13 §0.1 | Slope 0.99, ECE 0.004 on ≈ 1.2 M 5-min rows (study quant_pot); slope 0.93-1.04, CITL −1.4 to +2.0 pp on 13 clean sets, 76,181 probes (study calib_ml) | A | L4 | **CORE** (K3 backbone) | Re-key by distance in the blended unit; overflow guard in `f_bump`. |
| 163 | Shipped offline prior per asset class × TF × H (E3 compact curve or E4 surface) | ∞17.1, ∞18.2 | missing | E3 B.7; E15 D3.1 + R10; E17 T2 | Leave-one-instrument-out AUC ≥ own model in 9/12, within 0.01 in the rest; level transfers within ±4.3 pp on 5m (ECE 0.02-0.05) but misses by 5-10 pp on 1h; a frozen pooled HEUR2 surface matches per-dataset HEUR2 in median (−0.02%, time-clean) | VC / P (E17) | L4 | **CORE** (K3 prior) | Ranking transfers; level needs the chart's own correction. |
| 164 | Brownian prior 2Φ(−d/(0.625·√H)), d in ATR14 (no validated surface) | ∞17 | partial: `f_pot` with σ50 | E4 R4, §6.3 | Within 1-6 pp of the truth before any learning; with blended-unit distances untested | VC | L4 | **CORE** (fallback prior only) | Never displayed as a probability. |
| 165 | On-chart level learner: shrunk observed-minus-expected shift per distance bucket (m = 50, 7 buckets, cohort-delayed at t + H) | ∞17.1 | missing (v2 has `f_calMult`, `f_raceAdj`) | E4 R4, §6.3; E15 D3.2; E3 D.5 | Test CITL positive for nearly every model (+0.06 to +0.09 logit) → the level must adapt; on CME with the shipped prior the shift costs 0.3-1.3% log loss → enable by default only without a validated surface or after the drift audit | VC | L4 | **CORE** (level learner) | Conflict C-06 (vs gated online Platt). |
| 166 | Online isotonic, 10-bin, Beta, temperature, SGD, naive-Bayes recalibration | ∞17.1 | missing (early engine SGD, WI X09) | E4 R4; atlas 13 #18 | Isotonic/binned worse than their prior in 48/48 comparisons (point estimates; 3 CIs include 0) | VC | L4 | **EXCLUDE** | — |
| 167 | `f_calMult` per-family score multiplier | U13.2 | exists: `f_calMult` L1498-1505, `useCal` ON L162, used L2129-2132 | WI R12 (study calib_ml) | Under a true null it sits ≥ 10% off 1 for 66% / 47% / 33% of families at n = 10 / 40 / 80 | A | L4 | **EXCLUDE** | Noise multiplier. |
| 168 | `f_raceAdj` ledger-corrected race | ∞17 | exists L1489-1497, used L2349 | atlas 13 #7 | — | A | L4 | **EXCLUDE** (replaced by the gated calibrator) | — |
| 169 | Probability-label gate (K3 → K4; else "Draw Score") | ∞17.1, U15 | missing (v2 always shows %) | E3 D.5; E4 §6.4; atlas 13 §3.18 (R8-G); E14 P3 | atlas 13 gate false-labels 1.0% of eligible checks vs 7.8% (36% of streams) for "n ≥ 200 and ECE ≤ 5 pp"; naive Wilson on raw probe counts opens the gate on 73.8% of bars vs 2.1% with n_eff = n/H (E14 P3); availability 100% of last 1,000 bars on 1h charts, 43% on 5,000-bar 5m charts | VC / A / P | L4 | **CORE** (compound gate, Part 3.4) | Conflict C-04. |
| 170 | Accuracy ledger (open trial, step, book; candle-colour intrabar order) | ∞19.1 (stage 8) | exists: L1157, `f_openTrial/f_step/f_book` L1548-1623, step 20 L2250 | WI P08, R11 | Leak-free (study skeptic); colour rule orders high/low right 88.1% vs 80.6% for TradingView's rule (≈ 140k CME bars) | A | R | **CORE** | Outcome tracking; verdict wording reworked (row 171). |
| 171 | "✓ EDGE / ✕ NO EDGE" verdict at z ≥ 2 | ∞17 | exists (Terminal panel) | study skeptic (WI X03); atlas 13 #6 | False "✓" at some point on 13.5% of 288 real no-skill paths (peeking) | A | R | **EXCLUDE** | Replace with the mirror-controlled anytime-valid three-way verdict (materiality 2 pp, MDE printed). |
| 172 | Candidate (shadow) ledger with roles (DOL, nearest, random, runner-up, mirror) and a causal placebo ledger | ∞19.1, ∞28.2 | missing | atlas 13 #4; E16 D.2 R10 note | Without a placebo ledger the words "not better than random entries" cannot be shown | A / VC | R | **CORE** | Required for the honest marker track record (row 180). |
| 173 | Scorecards (Brier, log loss, CITL, slope, per-state CITL); reliability diagram and ECE readout | ∞17.1 | partial: ledger panel L2541-2668 | E4 §6.4; atlas 13 #9, #14 | Calibration readout only with ≥ 2,000 resolved outcomes over ≥ 1,000 bars | VC / A | R | **CORE** (Debug); diagram **OPTIONAL-OFF** | — |
| 174 | Overlap-aware intervals (Beta-Binomial, design effect, n_eff) for every displayed rate; ± floored at 5 pp | ∞17.2 | partial: `f_wilson` L509-521 | E5 §0, §7; E4 §6.4 + R10; E14 P3 | First-passage hit rates over overlapping windows have design effects 4-28 (NQ/ES 1h); deff 2 only for sparse probing, 8 (H = 20) to 12 (H = 60) for a fixed-level ledger | VC / P | R | **CORE** | iid Wilson on overlapping outcomes is far too narrow. |
| 175 | Uncertainty taxonomy (model, data, parameter, regime, aleatoric, epistemic) | ∞17.2 | missing | E1 (aleatoric via cone); E4 (±3.6-7.5 pp stream-to-population spread at n_b = 400) | — | VC | L4 | **CORE** (documentation); on chart only as cone and ± intervals | — |
| 176 | Ensembles, stacking, Bayesian model averaging | ∞17.3 | missing | E15; atlas 12 #13 | No model beats HEUR2; nothing independent to combine | VC / A | L4 | **EXCLUDE** | Spec: combine only independently useful models. |

### 1O. Directional engine, setups and signals (Modules 18, 19, 23)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 177 | Directional Bias Score (composite of structure, momentum, DOL, HTF) | ∞33, U13 B | partial: D vector L2085-2093 | E2 C1-C4; E9; E15 (b); E17 T1; E1 §5 | E2: 0 of 64 candidate × dataset tests pass; C4 COMPOSITE FAST pooled OOS net −0.088 R [−0.151, −0.023]. E15 (b): 0/12 vs ZERO and TREND, ML worse than a coin. E17: direction BSS −0.020 to +0.004 in every cell, 0/160 tests, AUC 0.49-0.53. E1: no method beats 50% or always-up | VC / P (E2, E17) | L4 | **CONTEXT-ONLY** | Descriptive state; never a probability; no group weight. |
| 178 | Setup taxonomy (20 setups: trend continuation, reversal, range, expansion, liquidity destination) as BUY/SELL | ∞19 | missing (early engine trade modes, WI X14) | E16 B.1-B.4 + R10 | 59 setup × TF cells, 229,587 trades: 0 EMIT, 0 positive context, 1 inverse context, 57 dropped; 0/59 pass BH or Holm; max development DSR 0.0007; mean net R −0.091 (dev) / −0.105 (test); before costs every setup ≈ a random entry with the same geometry (MFE ≈ MAE ≈ 2.0 ATR) | VC | L4 | **EXCLUDE** (as BUY/SELL); recognition **CONTEXT-ONLY** with the per-chart ledger | — |
| 179 | TC_RETEST on 1h ("retest of a fresh break") | ∞19 | missing | E16 B.1 + R10.3 | Gross edge vs matched random −0.132 R [−0.192, −0.070] dev, −0.116 [−0.220, −0.010] test (n 2,559 / 1,052); R10: BTC 1h with the nearest-pool target (67% of trades); without BTC −0.067 [−0.248, +0.137]; with a 2R target −0.046 [−0.129, +0.038] | VC | L4 | **CONTEXT-ONLY** (caution reason code "BTC 1h") | Never scored as continuation confluence. |
| 180 | **Rare + qualified BUY/SELL marker** (user decision 1: draw, volatility and cost checks align; NEUTRAL most of the time; states its tested record) | ∞23.2, ∞33 | missing | closest tested rules: E2 C3 DOL_DIR (toward the nearer liquidity); E15 (c) (same idea, ML filters); E16 LQ_APPROACH; E12 CRR gate | E2 C3 pooled OOS: FAST −0.086 R [−0.146, −0.029] (n 9,932), BALANCED −0.065 R [−0.143, +0.011] (n 5,449); 0 PASS on 8 datasets. E15 (c): 0/12 filters, TAKE-ALL net R < 0 on 9/12. E16 LQ_APPROACH: no edge after costs. No tested rule with these components has a positive edge after costs | VC (E15, E16) / **P (E2)** | L4 | **CORE** (user-binding) as a **qualified state marker**, typed K2/R, with its track-record text; no edge claimed | The marker exists because the user decided it; the evidence forbids presenting it as an edge. Part 3.12; conflict C-10. |
| 181 | STRONG BUY / STRONG SELL tiers | U13.3 | missing | E2 A10 (H-STRONG) | STRONG − plain mean net R: C1 FAST +0.273 [−0.029, +0.558]; others −0.111 to +0.037, every CI includes 0 | P | L4 | **EXCLUDE** | No measured basis for "strong". |
| 182 | FAST vs BALANCED modes | ∞33, U13.3 | missing (early XAU presets, WI R23) | E16 B.7 + R10; E2 H-BAL | Confirmation only lowers the number of trades: per-trade net R changes ≤ 0.05 R (family means); waiting one bar costs 0.38-0.41 R per confirmed trade (mechanical); E2 BALANCED − FAST: all CIs include 0 | VC / P (E2) | L4 | **CORE** (participation presets) | BALANCED = "fewer, later markers, same expectancy per trade"; never "higher accuracy". Conflict C-21. |
| 183 | Signal persistence: emit on state transitions; cooldown; duplicate prevention | ∞19.2 | missing | E16 B.8; E14 P5 | A 6-bar cooldown removes 13-48% of raw triggers for state-type setups; transition-defined setups need none (0-6%) | VC / P | L3 | **CORE** | — |
| 184 | Abstention filters (conflicting evidence, unstable regime, poor R:R, short history, volatility anomaly, rolling track record) | ∞19.3 | missing | E16 B.6, X1, X2 | None adopted: AB_POOR_RR is inverse (a units artefact: kept events have tighter stops, higher cost per R); AB_TRACK passes on 1h only, driven by BTC (+0.079 [+0.018, +0.148] test) | VC | L4 | **EXCLUDE** (as quality filters); data, cost and event gates stay (rows 11, 204, 145) | No-trade wins by default because nothing has positive expectancy. |
| 185 | NEUTRAL as the default, first-class output | ∞1.2, ∞19.3 | missing (early engine "never leave the chart without a DOL", WI X11) | E16 D.4; E1; E9 | "No trade" dominates every setup and baseline on net R | VC | L4 | **CORE** | — |
| 186 | Signal invalidation and expiry | ∞19.1 | missing | E17 B3 | Hard invalidation = the boundary is touched; I1-I4 carry no information beyond geometry | P | L3 | **CORE** | — |
| 187 | Provisional (intrabar) signals | ∞26 | missing | E14 P5 | Must never trigger confirmed alerts | P | L3 | **OPTIONAL-OFF** | — |
| 188 | 8-stage signal architecture (context → hypothesis → setup → trigger → confirmation → emission → invalidation → outcome tracking) | ∞19.1 | missing | E16; atlas 13 | — | VC / A | L4 | **CORE** (pipeline) | Stage 2 receives no weight from untested features. |

### 1P. Forecast engine (Module 20)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 189 | Zero-drift Expected Path (the scored point forecast) | ∞16.3 | missing (v2 has no path) | E1 §4-§10; E17 Part D.4 | 0 of 99 pre-registered tests beat the zero-drift random walk (best MAE ratio 0.997, p 0.28); Kalman local trend, rolling regression (3-42% worse) and regime drift also fail at every H | VC (E1) / P (E17) | L4 | **CORE** (internal; the cone median) | — |
| 190 | One drawn forward path, green/red, default H = 60 (20-120) | ∞23.1, U14 | missing | E1 §11.2; atlas 12 #3 (R8-S descriptive) | No drift is detectable; a scenario path linear in bars to the conditional median move is descriptive only | VC / A | L4 | **CORE** (spec + user binding) as a labelled **scenario** | Conflict C-08. |
| 191 | Regression-line extension, EMA-momentum projection, path bent toward the DOL target, state-mean drift | ∞16.3 | none in v2 (early engine momentum style) | E1 §10 | Worse than the random walk out of sample: regression 7-118%, engine momentum 6-23%, target bridge 2-7% (significant in all 9 cells), state drift 1-5% (significant in 2/9) | VC | L4 | **EXCLUDE** | Spec: no target-perfect straight line. |
| 192 | U3 uncertainty cone: horizon-specific empirical residual quantiles, conditioned on the volatility tercile, W_g = 33·H, n_eff gates | ∞17.2, ∞23.1, U14.3 | partial: reach bands `f_reachD` L1447-1459, `showReach` OFF L186 | E1 §8, §11.4-11.5 + R10; E17 B4; E14 P2 | Coverage within ≈ 2-3 pp of nominal once n_eff = W/H ≥ 25 (window rule post hoc; CME 5m and BTC only for k ≥ 60); pooled TEST coverage 0.80-0.81 (1m, 5m), 0.77-0.79 (1h), 0.81-0.85 (15m); P2 Pine parity 0 mismatches | VC / P | L2/L4 | **CORE** (optional display, ON as the minimal cue) | The one forecast component that is estimable honestly. |
| 193 | Gaussian ±1.28σ, ATR·√k bands, single-anchor √H scaling | ∞17.2 | partial: analytic `f_pot` assumes √H | E1 §8.1 (U4, U1 fail); E17 B2 | A 5-bar band used at 60 bars covers 0.28-0.30 (nominal 0.80); width exponent α ranges 0.39-0.77 | VC / P | L2 | **EXCLUDE** | — |
| 194 | √k interpolation between cone anchors | ∞23.1 | missing | E1 (NOT RUN); atlas 12 R8-I (exploratory, post hoc) | — | NR | L2 | **CORE-provisional** | Phase 6 F1 must verify. |
| 195 | Cone re-anchored every bar; widened after a TR ≥ 3 ATR shock for ≈ H/4 bars | ∞16.4 | missing | E17 B3 | A cone frozen at the scenario origin loses 10-25 pp of coverage after I1-I3 events; widening supported descriptively only | P | L2 | **CORE** (re-anchor); shock widening **OPTIONAL-OFF** | — |
| 196 | Forecast invalidation on structure break, opposing sweep with displacement, volatility shock, regime change (I1-I4) | ∞16.4 | missing | E17 B3; atlas 12 #4 | On TEST none carries information beyond the current geometry | P | L3 | **CONTEXT-ONLY** (re-anchor only); hard invalidation (boundary touched) **CORE** | Conflict C-09. |
| 197 | Per-horizon surfaces and bands (5-120 bars) | ∞16.1 | missing | E17 B2 | Fitting at H = 5 and applying at H = 60: touch ECE 0.42-0.45 (under-predicts by 42-45 pp), BSS −0.65 to −0.76 | P | L4 | **CORE** | Spec: never transfer a 5-bar result to 60 bars. |
| 198 | Six separate forecast targets (direction, touch, first passage, magnitude, path, trade outcome) | ∞16.2 | missing | E17 T1-T6; E2; E16 | Direction: no skill (0/160). Touch: BSS 0.083-0.256. First passage (target before stop) native BSS 0.166-0.205 at H = 60, but as a "win probability" BSS −0.30 to −0.39 at H = 5. Magnitude: tercile quantiles add 2-6% pinball skill only on 1h/15m at H ≥ 40. Trade outcome: negative after costs | P / VC | L4 | **CORE** (outcome registry O1-O7) | Only touch and first passage may ever earn K4. |
| 199 | Forecast Quality Score (n_eff × live coverage × data quality × regime stability) | U13 F | missing | E1 §11.7; atlas 12 #7 | Must not use directional agreement (no directional skill) | VC / A | K1 | **CORE** | — |
| 200 | Live coverage self-check ("last 200 cones: 77% inside the 80% band") | U15 | missing | E1 §11.7; atlas 12 #6 | — | VC | R | **CORE** | — |
| 201 | Target percentile inside the cone (tooltip) | ∞16 | missing | E1 §11.3; atlas 12 #10 | End-of-horizon quantile, not a touch probability | VC | L4 | **OPTIONAL-OFF** | — |
| 202 | Horizon ranges per style (Scalping 1m 60-120; Day 5m 10-120; Day 15m 5-20; Swing 1h 10-120) | ∞33 | partial: v2 modes set TFs only | E17 B4 | Below these ranges a round trip exceeds 10% of the median move (e.g. 1m H = 5: 23-31%) | P | L2 | **CORE** | Default horizon: conflict C-11. |

### 1Q. Risk assessment and tradeability (Module 22)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 203 | Round-trip cost model c (ticks) = spread·m + 2·slip·m + 2·F/TV; LOW/BASE/STRESS; presets by `syminfo.root` labelled ESTIMATED; other symbols INCOMPLETE until the user enters costs | ∞20.3, U16 | missing (early engine hard-coded roots, WI R18) | E12 C3; atlas 17 #1-2 | BASE RT: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60 ticks; crypto 12.5 bp; m = 1.5 in thin windows (CME 16:00-18:00 ET). Spread and slippage are assumptions; fees partly verified | VC | L1/L2 | **CORE** | Spec §16: label incomplete estimates. |
| 204 | Cost-to-risk gate CRR = c/S (OK < 0.05, MARGINAL 0.05-0.10, POOR ≥ 0.10) | ∞1.2 Q15, ∞20 | missing | E12 B3, C1-C2 | Realised net R by NQ 1m OOS CRR quintile −0.030 / −0.060 / −0.079 / −0.133 / −0.266 vs predicted drag −0.021 / −0.045 / −0.075 / −0.125 / −0.278; ρ(−CRR, R_net) > 0 in 23/25 cells; fresh-data confirmation H3e met in 1 of 3 NQ cells (rule missed on power; direction consistent in every evaluable cell, 9/10 rows significant). R10 qualifier: the R-unit gate assumes risk-based sizing (contracts ∝ 1/S); with a fixed number of contracts the relevant ratio is CMR; given a zero gross edge, the reversal of TQ follows largely from arithmetic | VC | L2 | **CORE** (permission only) | Never raises a BUY/SELL score; POOR → NEUTRAL in BALANCED, warning in FAST. |
| 205 | TQ tradeability metric (min(D, EM) − c)/(S + c) | ∞20 | missing | E12 H3a | Holds in 0 of 25 P0 cells; reversed (CI excluding 0) in 14 of 25; ρ(TQ, CRR) +0.56 to +0.82 | VC | L4 | **EXCLUDE** | Ranks outcomes backwards. |
| 206 | Cost-to-move CMR = c/EM_H (context; OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135) | ∞20.3 | missing | E12 C1-C2 | Does not rank trades within a chart (ρ ≈ 0 in 22/25); bands derived from CRR ≈ 0.74·CMR, not separately tested | VC | L2 | **CONTEXT-ONLY** | Used when no structural stop exists. |
| 207 | Net R:R (D − c)/(S + c) and break-even win rate (1 + CRR)/(1 + RR) | ∞20 | exists: `showInv` OFF L185, `f_invalidation` L1465-1488 | E12 C1; E16 X1 | Median net R:R toward the nearest target 0.6-1.0 on futures, ≥ 1 on 36-51% of bars; a "poor R:R" filter removes the less-bad trades | VC | L2 | **CONTEXT-ONLY** | Display only; never feeds setup quality. |
| 208 | Structural stop / invalidation level (nearest opposing pool or protected swing) | ∞16.4, ∞20 | exists: `f_invalidation` L1465-1488 | E12 B2; atlas 12 #4 | Median structural stop 1.7-2.3 ATR; nearest DOL target 1.6-2.4 ATR | VC | L3 | **CORE** (geometry) | Needed by CRR, race and invalidation. |
| 209 | Gap-risk flag and realistic worst-case loss L_real = 1R + CRR + P_thr·E[excess] | ∞20.3 | missing | E12 B4, C5 | Weekend: a 1h structural stop opened beyond the stop on 13-16% of positions on E-minis 2025-26 (NQ 2023-25: 3.7%); R10: per weekend one side was gapped through on 24-30% in 2025-26 but on 1 of 101 NQ weekends in 2023-24 (regime-dependent; the 15% default is conservative); median overshoot 0.9-1.6R (an upper bound on slippage); daily halt 0-1.6%; defaults halt 2%/1R, weekend 15%/1.5R (+0.22R), RTH overnight 33%/1R | VC | L3 | **CORE** | A swing hold over a weekend is at least MARGINAL. |
| 210 | On-chart EV, win rate as edge, profit factor, Sharpe, Kelly, VaR/CVaR, risk of ruin | ∞20-20.1 | exists: EV readout (WI X02) | E2; E16; WI X02 (study skeptic) | v2 EV shows −0.62R to −0.97R where the martingale truth is 0; no signal has positive net expectancy | VC / A | R | **EXCLUDE** (on chart) | Offline validation metrics only. |
| 211 | Position sizing, daily loss limit, trade manager | ∞20.2 | missing (early engine, XAU) | WI C8 | — | — | L4 | **EXCLUDE** from default | Informational risk panel at most, OFF. |
| 212 | Execution timing contract (decide at close t, fill at O_{t+1}; trade-through limit fills; shortest-path intrabar rule; gaps settle at the open) | ∞20.3, ∞28 | partial: ledger records | atlas 16 #1-3; WI P29 | — | A | L1 | **CORE** | Used by the ledger and the strategy twin. |

### 1R. Alerts (Module 24)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 213 | Alerts only on confirmed transitions (`alert.freq_once_per_bar_close`), dedup by (class, entity), every `alertcondition` gated by `barstate.isconfirmed` | U18, ∞26 | partial: L2290-2307 (sweep alert uses `freq_once_per_bar`; `alertcondition` relies on gated booleans) | E14 P5 | Gated script: 0 alerts on unconfirmed ticks, 0 duplicates; ungated control: 10 intrabar events, 3 duplicated bars | P | L3 | **CORE** | — |
| 214 | Alert set: qualified BUY/SELL, NEUTRAL transition, new target, target reached, confirmed sweep, reclaim, forecast scenario changed, forecast invalidated | U18 | partial: new DOL, new iFVG, sweep, draw flip (L2293-2307) | E6; E16 | Events are state changes, not edges | VC | L3 | **CORE** | Draw-flip and STRONG alerts removed (rows 152, 181). |

### 1S. Visual engine and user preferences (Module 25)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 215 | Clean default: one marker type, one forward path, minimal DOL info; bias table OFF | ∞23, ∞33, user decision 2 | partial: v2 Clean style L179 with bias table ON L229, iFVG ON L209, no markers, no path | WI C1 | — | — | — | **CORE** | User-binding. |
| 216 | "Classic DOL look" 1-click preset: bias table D/4H/1H; ONE dashed neon target zone with a glow core; dashed tether to "Target: <type> / <Draw Score or calibrated PoT>"; dark-green iFVG boxes | user decision 2 | exists: DOL zone + glow + tether L2420-2474 (glow L2434-2455, tether L2459, label L2449), table L2519-2540, theme L243-299 | WI P24 | Reference look reproduced within ±1 RGB (core transparency 10 brings ΔE 6.7 → ≈ 0.9) | — | — | **CORE** (preset) | Line 2 of the label reads "Draw Score: n" until the label gate passes. Conflict C-26. |
| 217 | Marker colours green/red by default; blue/red as a setting | user decision 3, ∞23.2 | missing | WI C5 | — | — | — | **CORE** | — |
| 218 | Display modes Clean / Detailed / Debug | ∞23.4 | partial: Clean / Terminal L179 | — | — | — | — | **CORE** | — |
| 219 | Typed numbers (K1-K4, R) and evidence level (L1-L5) on every output | ∞1.3, ∞17 | missing | atlas 13 #1 | — | A | — | **CORE** | — |
| 220 | Reason codes, "why" tooltip, debug dashboard OFF by default | ∞23.3 | partial: Terminal HUD and panel L2420-2474, L2541-2668 | WI P26, R32 | — | — | — | **CORE** (Debug OFF) | — |
| 221 | Ghost trail of every outcome (including replaced targets) | ∞23 | exists: `f_ghost` L1373-1386, `showGhost` OFF L226 | WI R29 | v2 ghosts only hits (survivorship) | A | R | **OPTIONAL-OFF** | — |
| 222 | Secondary targets, candidate pool, HTF objective, reach-band displays | ∞23.3 | exists: `secN` 0 L182, `showPool`, `showObj` (HTF objective) L184, `showReach` L186 | WI X07 | HTF objective ranked without proximity (no test) | A | L4 | **OPTIONAL-OFF**; HTF objective **EXCLUDE** | Both best targets (row 153) replace it. |
| 223 | Level-5 intent wording (smart money, institutional, manipulation, stop hunt, absorption, accumulation) | ∞1.3, ∞35.4 | partial: tooltips and density wording ("inducement") | atlas 00 MTH-19; atlas 02 #1 | — | A | L5 | **EXCLUDE** | Forbidden-wording grep in the red team. |
| 224 | Live (unclosed-bar) PoT readout, tick by tick, capped at 95% | ∞26 | exists: L2273-2281 (uses drift `potMu`) | WI C2, C13; atlas 13 #11 | — | A | L4 | **EXCLUDE** (as default) | Anchor every displayed value to the bar close; a live value is labelled "live". |

### 1T. Platform, debug and validation (Module 26, Pine, Phase 6)

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 225 | Drawing-object lifecycle (capped FIFO pools; polylines ≤ 100, labels/lines/boxes ≤ 500; future x ≤ 500 bars with `xloc.bar_index`; render on the last bar) | ∞25.5 | exists: bounded arrays; rendering L2310-2513 on the last bar; `max_*_count = 500` L33-34 | E14 (docs + probes); atlas 18 R9-05 | PineTS returns na for `time(..., bars_back < 0)`, so use `xloc.bar_index` for the path | P | — | **CORE** | — |
| 226 | Repaint audit (PineTS prefix test, leak control, live tick-replay approximation; TradingView compile, Bar Replay) | ∞26.1 | v2: written non-repaint statement L27-31 | E14; E13 | All six prototypes IDENTICAL at 3 cuts; Python parity 0 mismatches; TradingView compile, Bar Replay and realtime alert delivery **NOT RUN**; E13 stress suite **not run** | P / NR | — | **CORE** (Phase 6) | A "no repaint" claim needs the method shown. |
| 227 | Static checks (validator, parser, lints) | ∞25 | v2 validates with 0 errors | E14 headline 5 | The static layer missed an undeclared identifier and a string + bool type error | P | — | **CORE** + user TradingView compile | — |
| 228 | 60 red-team tests (APEX ∞ §29) | ∞29 | — | E13 | `RESULTS_PLACEHOLDER` | NR | — | **CORE** (blocks release) | — |
| 229 | Validation statistics library (block bootstrap, DSR, PBO, Holm/BH, Diebold-Mariano) | ∞28 | — | E5 + R10 | 54/54 unit tests; R10 fixed D1-D4; the block bootstrap is anti-conservative at n ≈ 500 with strong autocorrelation (95% CI coverage 0.92) | VC | — | **CORE** (offline) | — |
| 230 | Data-window plots / export | ∞26 | exists L2669-2682 | — | — | — | — | **CORE** | Re-type exported numbers. |

### 1U. Machine learning, econometrics, information theory, registry

| # | Feature | Spec § | DOL v2 status | Tested? | Result (key numbers, n) | R10 | L | DECISION | Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 231 | ML models in Pine (LR15, GBM, kNN, trees, HMM, deep nets, RL) | ∞18 | missing (early engine logistic `lrW0`, WI X09) | E15 + R10; KB 19 | No model beats HEUR2 (best LR15 3/12; −0.32% over 47 walk-forward folds); direction 0/12; setup filter 0/12; LR15 fails coefficient sign stability (7/12, 8 required); no `deploy_candidate.json` | VC / A | L4 | **EXCLUDE** | Wording: "APEX contains no machine-learning model and no on-chart learner." |
| 232 | Frozen few-parameter offline maps (Platt or HEUR2-type spline + volatility) per asset class × TF | ∞18.2 | missing | E15 D3.1; KB 19 §9 | HEUR2 beats Platt-recalibrated HEUR1 on 9/12 datasets (median +3.76% log loss), median ECE 0.025 | VC | L4 | **CORE** (the K3 prior, row 163) | A fitted heuristic, not ML. |
| 233 | Mean-return regression, ARIMA, Kalman drift, cointegration trading | ∞8.6-8.7 | missing | KB 16 Q1-Q2, Q8; KB 17 Q2, Q8 | Logistic sign OOS worse than the base rate on 6/6 series (AUC 0.475-0.543); lag-1 return ACF within ±0.042 on 12/12 series | A (partly R10) | L4 | **EXCLUDE** | — |
| 234 | Complexity / entropy features (permutation entropy, Lempel-Ziv, ordinal persistence) | ∞8.8 | missing | KB 18 §0 | 528 pre-registered OOS tests all fail for both big-move and direction targets | A (no R10) | L2 | **EXCLUDE** | — |
| 235 | Feature registry (14 attributes, causality class, earliest valid bar, validation status) | ∞22 | missing | KB 19 §9; atlas 00 MTH-6, MTH-12 | — | A | — | **CORE** | This ledger feeds it. |
| 236 | Group scoring over 10 groups (structure, liquidity, trend, momentum, volatility, volume, auction, HTF, session, intermarket) | ∞22.2 | missing (v2 five pillars) | E15 ablation (27.3) | No feature group contributes on ≥ 7 of 12 datasets; STRUCTURE, TREND, MOMENTUM, VOLUME on 0-1 of 12 | VC | L4 | **CORE** as registry grouping and redundancy control; **EXCLUDE** as a weighted directional sum | Every directional group weight is 0. |

**Row count:** 236 (counted by script from this table). Decision tally by the first-listed class of each row: **CORE 106** (rows 148 and 194 explicitly provisional; row 125 is CONTEXT-ONLY with a provisional promotion to CORE for the level term), **CONTEXT-ONLY 32**, **OPTIONAL-OFF 37**, **EXCLUDE 61**. Many CORE rows are bookkeeping, normalisation, platform safety or user-binding display; the rows that carry *measured* predictive information are listed in Part 3.

**DOL v2 coverage of the 236 rows** (status column, counted by script): exists 70, partial 38, missing 119, not applicable 9. The production file already implements, at least partly, most of the bookkeeping CORE rows (pool registry, anchoring, de-duplication, sweeps, FVG/iFVG, HTF reads, empirical surface, ledger, the Classic look). What it lacks is exactly the evidence-backed core: ATR100/lvr, the blended unit, the volatility regime, the zero-drift cone, the cost/CRR gate, event windows, exact sessions, the label gate and typed numbers. What it has in excess is the evidence-free scoring layer (rows 34, 58, 60, 68, 71, 72, 86, 87, 96, 115, 124, 128, 151, 152, 161, 167, 168, 171, 224).

---

## 2. Conflicts between sources, with recommended resolutions

Each entry names the sources, states what they say, and gives the clerk's recommended resolution. "Provisional" means the resolution leans on a result whose R10 verification is pending; the lead architect should re-check it when that verification lands.

| ID | Topic | What the sources say | Recommended resolution | Status |
|---|---|---|---|---|
| **C-01** | **Volatility-state rule** | **E4 §6.1 (VC):** percentile of ATR14 over 500 bars, Hys-B (≤ 15 / > 35, ≥ 85 / < 65, dwell 10); intraday use the time-of-day-deseasonalised TR variant (R10: the raw 5m state is the session clock). Prototyped in Pine (P4, parity 0 mismatches). **Atlas 09 #4 (R6, study-level):** deseasonalised z of ln(L_f/L_s) with ±0.43 / ±0.30 hysteresis and dwell 3 (κ at lag 12 +0.46 to +0.55 on 5m). Atlas 09 open Q9 / VOL-X11: never compared; "Phase 4 must pick one, not ship both". | Ship **E4 Hys-B**: on charts ≤ 1h use the deseasonalised TR percentile (TR / mean TR of the same time-of-day slot over the last 20 sessions, RMA 14, percentile over 500); on ≥ 4h use the raw ATR14 percentile. Expose Hys-A (20/30, 80/70, dwell 5) as an input for 1h-like charts. The z-hysteresis axis goes to Phase 6 VOL-X11 only. Reason: pre-registered, R10-verified and already parity-tested in Pine; both states are display/audit states with no forecasting weight, so the choice carries little risk. | resolved |
| **C-02** | **Probability-surface keying: time-of-day rows or not** | **E3 B.6/D.1 (VC):** add a session clock to the probability *level* on intraday charts (5m ΔBrier +55.7e-4, Holm < 1e-4, the only secondary effect that survives every R10 correction); it must not re-rank. **E4 §6.2 (VC):** do not add the clock to the surface; but R10 notes this is one-sided: on 5m the clock-only surface matches or beats the regime rows, and regime rows add nothing on top of it. **E8 D.1.4 (P):** the clock must be at least hourly, half-hourly near 09:30. **E15 D3.3 (VC):** time of day is the only recurring extra term but "not deployable on this evidence". **Atlas 03 #1, 05 #3, 09 #2, 11 #10:** time-of-day keys or clock CORE (study-level). | Shipped prior: **no time-of-day rows and no regime rows** in the table (keyed by distance in the blended unit, per H). Intraday level: one **causal clock factor** (the chart's own 20-session median TR profile in 30-minute slots, summed over the H future slots) as a level-only term, ON only on charts ≤ 1h with H × TF < 1 trading day and ≥ 20 sessions of slot history; never in ranking. Never use clock and regime rows together intraday (R10: they capture the same effect). The chart label gate (C-04) protects honesty either way. | **provisional** (E8 pending; E15 follow-up test not yet run) |
| **C-03** | **E3 vs E15 coefficients** | **E3 B.7:** compact `logit p = a + b1·ln d + b2·(ln d)² + c·lvr + e·side`, pooled IS per TF group, H = 60, strict trade-through, d in chart ATR14, candidates SW/SES/PD/PW/FVG at 0.25-6 ATR; coefficients published (Part 3.2); side e must not be hard-coded (D.2). **E15 HEUR2:** natural cubic spline of ln d (4 df, knots at training quantiles) + lvr + side, fitted per dataset per fold, H = 20 primary (60 secondary), touch = level + 1 tick, candidates PDH/PDL + nearest swing H/L; **no coefficients published**; frozen pooled HEUR2 matches per-dataset HEUR2 (−0.02%). | Same model family, not a contradiction: E15 confirms E3's family is the best available and that a frozen pooled map is enough. **Ship E3 B.7 numbers for H = 60** (1h-like and 5m-like groups) with **e = 0** (≤ 0.11 logit, at most ≈ 2.8 pp of level, absorbed by the chart's level learner). For every other selectable H, Phase 5 must export frozen per-H tables from the E15/E17 code (E17's per-H isotonic surfaces); never rescale the 60-bar curve. CME 1h lvr weight stays provisional (CME-only OOS gain n.s.). | resolved; per-H export is a Phase 5 task |
| **C-04** | **Probability-label gate** | **E3 D.5:** ECE ≤ 0.05 and ≥ 200 resolved targets, rolling intercept, displayed rolling Brier/ECE. **E4 §6.4 (+R10):** n_b ≥ 150 per bucket, ≥ 500 distinct issue bars, ECE ≤ 6 pp over ≥ 1,000 outcomes; for a fixed-level ledger n_b ≥ 400 spanning ≥ 200 bars; calibration readout only with ≥ 2,000 outcomes over ≥ 1,000 bars. **Atlas 13 §3.18:** ≥ 100 effective events and ≥ 100 effective non-events, anytime-valid CITL inside ±5 pp, slope in [0.8, 1.25], ≥ 20 closed blocks and ≥ 1,000 bars; ECE must not be the gate (false-labels 7.8% of checks vs 1.0%). **E14 P3:** naive Wilson on raw probe counts opens the gate on 73.8% of bars; with n_eff = n/H on 2.1%. | **Compound gate, per outcome and per H:** all atlas 13 clauses **AND** the E4 sample clauses counted in bars (n_eff = n/H; ≥ 500 distinct issue bars; ≥ 150 effective per displayed bucket) **AND** ECE ≤ 6 pp over ≥ 1,000 resolved as an extra *veto* (it can only remove a label, so atlas 13's objection does not apply). Below the gate the label is "Draw Score". The parameters are partly exploratory (R8-G); Phase 6 test P1 confirms them. | resolved (parameters provisional) |
| **C-05** | **Shipped-surface "PoT ≈ xx% ±8 pp" before any chart learning** | **E4 §6.4:** allowed where a validated surface exists (CME index futures intraday). **Atlas 13 §0.1:** K4 only on this chart's own resolved outcomes. **E3 B.7:** level misses by 5-10 pp on unseen 1h instruments. **User honesty rule:** probability labels only after calibration gates pass. | No percentage on the chart before the chart's own gate passes. The shipped-surface value is **K3**, shown only in Detailed/Debug as "model estimate, research-calibrated on CME index futures 2025-26 (±8 pp), not yet calibrated on this chart". | resolved (user rule governs) |
| **C-06** | **On-chart calibrator** | **E4 R4 (VC):** OE50 shrunk observed-minus-expected shift per distance bucket; on CME with the shipped prior it costs 0.3-1.3% log loss, so default ON only without a validated surface or after the drift audit; isotonic/binned lose 48/48. **E15 D3.2 (VC):** keep the level adaptive with the E4 shift. **Atlas 11 #7, 13 #7:** gated online Platt (2-parameter ONS) as the single default learner (R8-G exploratory: ≤ 0.04% loss on clean sets, +5.6% on a roll-gapped chart). **E14 P3:** Beta-Binomial per bucket. **v2:** `f_calMult`, `f_raceAdj`. | One learner per outcome: **OE50** (pre-registered, R10-verified), ON by default only for asset classes without a validated surface or after the drift audit fires. Gated Platt is the Phase 6 challenger (atlas 13 P4 decides). Remove `f_calMult` and `f_raceAdj`. Replace P3's raw-count Wilson gate with the n_eff gate (C-04). | resolved |
| **C-07** | **Draw Score objective** | **E3 Part D, E8 D.1.2:** rank by the first-passage reach estimate (distance, side 0, level terms that do not reorder). **Atlas 03 #4 / F22:** expected reach d·PoT(d) with a γ input; changes the visible target (nearer pools win less often); untested (LIQ-E13). **v2:** five weighted pillars. | **Draw Score = K2 rank by P_reach(H)**, computed separately for the buy side and the sell side; across sides the same model applies (e = 0), so the nearer side ranks first. γ-weighted expected reach is OPTIONAL-OFF until LIQ-E13. | resolved |
| **C-08** | **The one forward path** | **Spec ∞23.1:** one prominent path, green bull / red bear, no fake target line, optional uncertainty. **User decision:** one forward path in the default chart. **E1 §11.2 (VC):** centre line = band median ≈ last close, cone coloured by the bias state, label "drift forecast: none detected". **Atlas 12 #3:** Scenario Path = bias-coloured bridge, linear in bars, to the median absolute move of the current tercile, labelled "Scenario" with its track record. **E17 D.4 (P):** zero-drift cone; DOL target as a separately labelled endpoint, not a drawn route. **E7/E9:** the bias state carries no directional skill. | Draw **one** path: the atlas 12 **Scenario Path** in the colour of the current marker/bias state when that state is not NEUTRAL; in NEUTRAL, the flat zero-drift median in grey. Mandatory label: "Scenario, not a forecast · drift forecast: none detected (0/99 tests) · R: scenario record n, share". The U3 cone stays ON as the minimal cue, so the flat median and the range are always visible. Only the flat Expected Path is scored. Whether a sloped scenario line is acceptable under "no fake target line" is the architect's judgement: its slope encodes no measured information. The conservative alternative is E1's flat centre line with a coloured cone. | **architect decision required** |
| **C-09** | **Forecast invalidation** | **Spec ∞16.4:** do not keep showing a forecast after its conditions fail (examples: structural break, opposing sweep with displacement, volatility shock, regime change). **Atlas 12 #4:** INVALIDATED on a confirmed close ≥ 0.5 ATR beyond the protected swing. **E17 B3 (P):** I1-I4 carry no information beyond geometry; only the boundary touch invalidates; re-anchor the cone every bar. | The scenario's **defining condition is its boundary** (the structural invalidation level, row 208). Invalidated = boundary traded through (confirmed). I1-I4 events re-anchor the cone, recompute reach from current geometry and appear as reason codes; they do not hide the scenario. | **provisional** (E17 pending) |
| **C-10** | **BUY/SELL markers** | **Spec ∞23:** clear BUY/SELL markers by default. **User decision 1:** rare + qualified markers; NEUTRAL most of the time; each states its tested track record; nothing claims an unmeasured edge. **E16 D.1, D.7 (VC):** emit none of the 20 setups; ship signals OFF by default. **E2 (P):** 0 of 64 pass; the nearer-liquidity rule C3 is significantly negative in FAST (−0.086 R). **E15 (c):** 0/12. | **Markers ON (user-binding), typed as a "qualified draw state" (K2, L4), not as a trade signal.** Qualification uses only permission gates (Part 3.12). Every marker's tooltip and alert carry the tested record ("rules of this kind showed no edge after costs: E2 C3 −0.09 R per trade FAST, n 9,932; E16 0 of 59 setups") and the live per-chart ledger with a placebo baseline. The words "edge", "high probability" and "win rate" never appear without a measured, gated value. | resolved; record text **provisional** until E2's R10 verdict is written |
| **C-11** | **Default horizon** | **Spec ∞23.1:** default 60, range ≈ 20-120. **E1:** H = 60, drift equally absent at 20/60/120. **E17 B4 (P):** frozen defaults 1m 60, 5m 10, 15m 5, 1h 20 (60 acceptable); "the default is a convention, not a quality ranking"; 15m bands fail beyond H = 20. | Keep **60** as the visible default (spec), each H using its own tables (C-03). Enforce E17's cost ranges per style; on 15m flag the cone "provisional" beyond 20 bars. | **provisional** (E17 pending) |
| **C-12** | **MTF agreement maths and HTF read** | **Atlas 14 F8 / #5:** agreement g = C·A^γ as a bounded confidence and abstention input; **F3 / #4:** fresh read on the HTF-closing bar CORE. **E11 §9.2-9.3 (P):** measured λ = 0 (no accuracy-based penalty); BALANCED NEUTRAL only on full opposition, labelled accuracy-neutral; ship `[1]` + `lookahead_on`; the fresh read only after a TradingView check (E14 could not test it). | Follow **E11**: λ = 0; consensus readout; BALANCED abstains on A_c = −1 as a declared product choice; `[1]` + `lookahead_on` default; fresh read OPTIONAL-OFF. | **provisional** (E11 pending) |
| **C-13** | **Sister-swept reach shift size** | **E11 C2, §9.4 (P):** prior β = +0.05 logit (the IS value whose OOS gain was validated), live estimate clamped [0, 0.15]. **Atlas 15 I8:** prior +0.08 logit. | **E11's +0.05**; OPTIONAL-OFF until E11's R10 verdict. | **provisional** |
| **C-14** | **Momentum weights** | **Atlas 10 #2:** momentum weights start at zero but are learned per chart (shrunk online logistic, gate z ≥ 2 after ≥ 200 events). **E9 (VC), E15 (VC), atlas 00 MTH-2:** weight 0 in every regime; no direction model beats zero. **KB 19:** "no on-chart learner". | **Weight 0 shipped; no on-chart directional learner** in v1. A per-chart directional record may be shown as R only. | resolved |
| **C-15** | **Lifecycle state count** | **APEX ULTIMATE §4.5, atlas 03 F18:** 10 states. **APEX ∞ §7.4:** 14 states. **E6 Part D:** the 14 states with the 10 names in brackets. | Adopt **E6 Part D (14 states)**; ULTIMATE names are aliases. | resolved |
| **C-16** | **Structure scales and ZigZag** | **Atlas 04 #1, #6:** fractal p = 3 on each requested TF; shared ATR-ZigZag leg engine k = 2 CORE. **E7 §E (VC):** p = 3 internal, p = 5 swing; ZigZag k = 3 display-only (no hold effect, session-dependent density). **v2:** `pivLen` 5 (chart), `biasLen` 3 (HTF). | **E7**: chart p = 3 internal / p = 5 swing; HTF bias p = 3 (v2); ZigZag OPTIONAL-OFF. Adopt atlas 04's defect fixes (FIX protected rule, leg-extreme BOS reference, `hValid` fix) as bug fixes; STR-X7 tests whipsaw. | resolved |
| **C-17** | **Opposing-FVG path cost** | **WI R02:** add an opposing-FVG path cost (study ict_liq −2.8 ± 0.8 pp at 1H, n 4,757). **E3 H4b + R10 (VC):** the effect is BTC-only (CME 1h +0.053, p 0.36), no OOS skill. **Atlas 03 #9:** −0.10 logit per zone, max 2, crypto ≥ 1H only. | **Reason code by default**; crypto ≥ 1h tiny weight OPTIONAL-OFF. | resolved |
| **C-18** | **Volume-profile path cost** | **v2:** ×1.10 thin / ×0.85 thick, ON by default. **Atlas 07 AMT-1:** neutral thick (×1.00), mild thin (×0.97). **E10 Q3 (P), WI X06:** LVN shows no speed effect (secondary statistic opposite sign); v2 multipliers wrong-signed or null. | **Neutral everywhere (×1.00) = EXCLUDE.** | resolved (E10 pending, direction of change unaffected) |
| **C-19** | **Equal highs/lows strength** | calib_ml +0.29 logit (Holm 0.007, 1H) vs ict_liq +0.3 ± 1.8 pp (null) (both study-level); E3 touch counts null. | EQ clusters are pool sources with **weight 0** until LIQ-E3. | resolved (pending a test) |
| **C-20** | **Staleness / age** | academic_sr: stale pools reached 8-14 pp less (not hour-matched). E3: log age and freshness slightly hurt on 1h. **E6 (VC):** no age effect when hour-matched; the one hit was clock composition. | **No stale penalty; expiry is a resource rule** (E6). | resolved |
| **C-21** | **FAST vs BALANCED meaning** | **Spec ∞33, U13.3:** FAST favours responsiveness; BALANCED stronger confirmation and evidence quality. **WI C7/R23:** thresholds to come from E2. **E2 (P):** BALANCED − FAST n.s.; no candidate passes, so E2 yields no thresholds. **E16 B.7 (VC):** confirmation only reduces participation; waiting costs ≈ 0.4 R per confirmed trade (mechanical). | **Participation presets**: BALANCED = 1-bar confirmation, abstain on full HTF opposition, POOR cost → NEUTRAL, longer cooldown; FAST = no confirmation, cost shown as a warning. Tooltip: "same expectancy per trade; BALANCED shows fewer, later markers". Thresholds are gate parameters, not edge thresholds. | resolved |
| **C-22** | **Distance unit for probabilities** | **v2:** σ50 = stdev of 50 close changes (`potSig`). **E3/E15:** ATR14 plus the lvr term. **E4:** one surface in the blended unit u = √(ATR14·ATR100). **Atlas 09 #1:** per-chart choice among {ATR14, blend, clock} by scorecard (offline upper bound). **KB 17 Q7:** σ50 is below the median of 8-10 volatility forecasts. | **Drop σ50.** E3's compact curve uses d in ATR14 with lvr; the per-chart empirical surface is keyed in u. These encode closely related information: d_u = D/√(ATR14·ATR100) = d·√(ATR14/ATR100) = d·exp(lvr/2), so ln d_u = ln d + lvr/2. Per-chart unit selection OPTIONAL-OFF. Never feed u-distances into E3's ATR14 coefficients. | resolved |
| **C-23** | **Pivot tie rule** | **E7 S2:** hand-coded leftmost-wins. **Atlas 03 Q6 (smc_impl, moderate):** TradingView `ta.pivothigh` appears to let the newest equal bar win. | Hand-code **leftmost-wins** and document the departure; STR-X12b measures the TradingView behaviour. | resolved |
| **C-24** | **Session definitions** | **v2:** Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-12:00, all America/New_York. **E3:** analysis buckets ASIA 18:00-02:00, LON 02:00-08:00, NY 08:00-18:00 ET. **E8 D.2 (P):** home IANA zones: Asia 09:00-13:00 Asia/Tokyo, London 07:00-10:00 Europe/London, NY AM 09:30-12:00 and NY PM 13:30-16:00 America/New_York; "London open" = 08:00 London. | **E8 templates as defaults**, user-configurable, with the exactness test and the "approximate" flag. E3's windows were analysis buckets, not product sessions. | **provisional** (E8 pending) |
| **C-25** | **Event windows** | **E12 C5 (VC):** tiers A-FOMC (pre 5 / post 120 min), A (5 / 45), B (2 / 15); CPI not measured. **Atlas 15 #5, WI R19:** empty by default, never pre-filled with unverified dates. **Early engine:** pre-filled FOMC dates. | **E12 tiers, empty by default**, "event risk unknown" when empty or stale; apply E12's R10 amendment (decision bar and entry bar; event inside horizon → MARGINAL). | resolved |
| **C-26** | **Classic-look label line 2** | **User (reference look):** "Target: BEFVG / PoT: 70.1%". **User decision 2:** "Target: <type> / <Draw Score or calibrated PoT>". **v2:** live PoT with drift, capped 95% (L2280, L2449). **Spec U4.7:** Draw Score until calibrated. | Line 2 = **"Draw Score: n"** (bar-close value) until the C-04 gate passes for that outcome and H; then "PoT(H bars): xx% ± yy (calibrated on this chart, n = …)". "Swept ✓" state kept. | resolved |
| **C-27** | **Request budget** | **Atlas 18 R9-07:** ≤ 5 unique requests by default. **Needs:** three HTF structure rows, HTF FVG, the 1H profile feed (v2 already uses 5), plus intrabar session fallback, an optional reference symbol, daily/weekly levels. | Merge each context into one tuple request; drop the 1H profile feed by default (profile OPTIONAL-OFF); reference symbol OFF by default; intrabar session fallback only when the exactness test fails. Re-count in Phase 5. | resolved (engineering check pending) |
| **C-28** | **CMR bands** | Doc 17 (old): 0.10 / 0.25. **E12 C2 (VC):** derived from CRR: OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135 (not separately tested). | **E12** values, CONTEXT-ONLY. | resolved |
| **C-29** | **Forecast Quality vs timeframe disagreement** | **WI C14, atlas 00 MTH-10:** disagreement across rows/horizons lowers the Forecast Quality score. **E11 (P):** disagreement has no accuracy effect (λ = 0). **E1, atlas 12 #7:** FQ from sample, coverage, data quality and stability, never from directional agreement. | FQ = n_eff × live coverage × data quality × regime stability; **MTF disagreement is a readout, not an FQ input.** | resolved |
| **C-30** | **User preferences vs spec** (WI §6, 15 conflicts, updated by the 2026-12-01 user decisions) | C1 default look; C2 PoT label; C3 HUD readouts; C4 "always a DOL"; C5 blue/red; C6 marker vs target colour; C7 hand-set FAST/BALANCED thresholds; C8 entry/SL/TP and sizing; C9 "Execution" row naming; C10 hard-coded instruments; C11 LFP up/down %; C12 win-rate goal; C13 live PoT and intrabar sweep alert; C14 "no lagging Neutral"; C15 "0 errors on TradingView". | **C1** resolved by user decision 2 (Clean default + "Classic DOL look" preset). **C2** = C-26. **C3** one Debug dashboard OFF, biased readouts dropped (rows 157, 171, 210). **C4** both best targets always computed; markers and path may be NEUTRAL. **C5** resolved by user decision 3. **C6** marker/path colour from the state, zone colour from the target side; tooltip explains disagreement. **C7** = C-21. **C8** invalidation, target, R:R and tradeability flag on the marker; sizing and daily limits out of the default (row 211). **C9** rows renamed, auto-fit kept. **C10** `syminfo` + inputs + presets labelled ESTIMATED. **C11** dropped. **C12** every rate with break-even, baseline, n and H. **C13** confirmed alerts; live sweep opt-in "provisional". **C14** the table may read NEUTRAL. **C15** offline checks; the TradingView compile is marked NOT RUN and done by the user. | resolved (C8 still needs the user's one-line confirmation per WI §6) |
| **C-31** | **Spec ∞23.1 "clearly identify bullish or bearish direction" vs evidence of no directional skill** | Spec and user want a coloured direction; E1, E9, E15 (b), E17 T1 find no directional skill at any horizon. | Colour = **descriptive state**, never a forecast; the path and markers say so in words (C-08, C-10). Direction is never given a probability (E1 §11.8; E17 D.3). | resolved |

---

## 3. The minimal-sufficient model: what actually carries information

Across E1-E17 only four things carry measurable, out-of-sample information:
1. **Distance to a level in ATR**, for whether the level is reached within H bars (E3, E8, E15, E17).
2. **The volatility regime** (lvr, or the blended unit), for the *level* of that reach probability (E3, E4, E15).
3. **Time of day on intraday charts**, also for the level only (E3 R10; E4 R10 T1).
4. **The horizon-specific spread of future moves**, i.e. uncertainty, not direction (E1, E17).

Costs are not information about direction. They decide whether any move is worth trading (E12). Everything else is geometry, bookkeeping or display. The sections below give the formulas with their sources; nothing in them was fitted for this ledger.

### 3.1 Units (E3 A.0; E4 §6.2)

- True range TR_t = max(H_t − L_t, abs(H_t − C_{t−1}), abs(L_t − C_{t−1})).
- A_t = ATR14_t = Wilder RMA(14) of TR on the chart TF. ATR100_t = Wilder RMA(100) of TR.
- Volatility regime **lvr_t = ln(ATR14_t / ATR100_t)**.
- Blended unit **u_t = √(ATR14_t · ATR100_t)**.
- Distance to a level P: **d = abs(P − C_t) / ATR14_t** (chart TF). In the blended unit d_u = d·exp(lvr/2).
- Ticks come from `syminfo.mintick`; tick value = `syminfo.mintick × syminfo.pointvalue` (E12 C3).

### 3.2 Target reach (K3): the only ranking information

- **Outcome** (E3 D.5): strict trade-through of the level price (`high > P` for highs, `low < P` for lows, on the tick grid) within bars t+1 … t+H, from the close of the decision bar t. An exact touch is not a hit.
- **Candidates:** active (untraded) pools at 0.25 ≤ d ≤ 6 ATR.
- **Compact curve** (E3 B.7, pooled in-sample fits whose out-of-sample skill was checked; H = 60 bars; standard errors in brackets):

  logit p = a + b1·ln d + b2·(ln d)² + c·lvr + e·side

  | TF group | a | b1 (ln d) | b2 (ln d)² | c (lvr) | e (side) |
  |---|---|---|---|---|---|
  | 1h-like (≈ 78% BTC rows) | +1.494 (0.038) | −1.019 (0.052) | −0.259 (0.031) | −1.341 (0.097) | +0.110 (0.037) → **set 0** |
  | 5m-like | +1.548 (0.037) | −1.053 (0.058) | −0.174 (0.032) | −0.573 (0.045) | −0.007 (0.035) → **set 0** |

  - Illustrative values (E3 B.7), side = 0, lvr = 0: 1h 0.89 / 0.82 / 0.66 / 0.40 and 5m 0.90 / 0.83 / 0.68 / 0.44 at d = 0.5 / 1 / 2 / 4 ATR. At lvr = +0.3 the 1h values become 0.84 / 0.75 / 0.57 / 0.31.
  - **Arithmetic cross-check (computed here, not a new result):** the Brownian prior below gives 0.92 / 0.84 / 0.68 / 0.41 at the same distances for H = 60, i.e. within ≈ 3 pp of the compact curve at lvr = 0.
  - Validity limits: H = 60 only; d in chart-TF ATR14; the CME 1h lvr weight is provisional (OOS gain n.s. on 13 months, E3 R10.2 #2); the 1h *level* misses unseen instruments by 5-10 pp, so the chart's own level correction (3.4) is mandatory (E3 B.7).
  - Other horizons need their own fitted tables (E17 B2: a 5-bar surface used at 60 bars under-predicts by 42-45 pp). Never rescale by √H (the width exponent is 0.39-0.77, E17 B4).
- **Fallback prior** where no validated table exists (E4 §6.3): **p₀(d) = 2·Φ(−d / (0.625·√H))**, d in ATR14, within 1-6 pp of the truth before learning.
- **Never displayed:** the engine's analytic PoT with σ50 and drift (`f_pot`/`f_potModel`): calibration slope 0.51-0.73, in range on 0 of 12 datasets (E15 D3.1).
- **Draw Score (K2)** = the rank of p among candidates, separately per side. lvr and the clock move all candidates' levels together and do not reorder them (E3 B.6), so within a side the rank is the distance order. Its only measured content is "nearer levels are reached more often". Level type, age, freshness, touches, stack, confluence, HTF alignment, momentum, prior sweeps and FVG type all get weight 0 (E3 D.2; E8 D.1; E15 D3.4).
- **Which side first** (E8 D.1.3): at long horizons P(upper first | resolved) ≈ d_dn / (d_up + d_dn) (within 2 pp at H = 60); at short horizons use the empirical race surface (the ratio understates the nearer level by 3-7 pp at H = 12). Report "neither within H" separately (18-41% at H = 12). The race uses zero drift (E1; E15).
- **Optional, provisional:** intraday clock factor on the level (C-02); sister-swept shift PoT_logit += 0.05·f_sisW(age)·q_ref, with f = 0 at ages 0-1, 1 at ages 2-31, a linear taper to 0 over 32-47, live β clamped to [0, 0.15], combined as β_live = (β_prior/0.04² + β̂/se²)/(1/0.04² + 1/se²) (E11 §9.4); crypto ≥ 1h opposing-FVG term −0.1 logit per FVG, cap 2 (E3 D.2).

### 3.3 Volatility regime (E4 §6.1; E14 P4)

- pct_t = percentile rank of ATR14 over 500 bars (`ta.percentrank(ta.atr(14), 500)`). On charts ≤ 1h, replace ATR14 by the deseasonalised series: TR_t divided by the mean TR of the same time-of-day slot over the last 20 sessions, smoothed by RMA 14.
- **Hys-B:** enter COMPRESSED at pct ≤ 15 and leave when pct > 35; enter EXPANDED at pct ≥ 85 and leave when pct < 65; minimum dwell 10 bars; otherwise NORMAL. Hys-A (20/30, 80/70, dwell 5) as an option for 1h-like charts.
- Feed the **continuous** pct, not the label, into anything quantitative. The label is display, ledger stratification and calibration audit only (conditional reliability table by state, E4 §6.2).
- No compression-breakout bonus, no expansion penalty (E4 R3). If a trend state is shown: ER20 with enter > 70th percentile, exit < 60th, dwell 5, and no forecasting claim (E4 §6.5).

### 3.4 Calibration and the label gate (E4 §6.3-6.4; atlas 13 §3.18; E14 P3; E15 D3.2)

- **Prior:** the shipped table (3.2) for the chart's asset class, TF group and H; else p₀(d).
- **Level learner (OE50):** p = p_prior(d) + (K_b − E_b)/(m + n_b), m = 50, seven distance buckets with edges 0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6 ATR. K_b and E_b are the observed and expected hits in bucket b. Each outcome is applied only at t + H, even after an early hit (cohort-delayed). At most one probe per bucket per bar; sample size counted in bars, n_eff = resolved outcomes ÷ levels tracked per bar. Default ON only where no validated table exists, or after the drift audit fires (it costs 0.3-1.3% log loss on CME with the shipped prior).
- **Excluded learners:** online isotonic or 10-bin recalibration (worse than the prior in 48/48), unregularised SGD, naive-Bayes lifts, `f_calMult`.
- **Gate from K3 to K4** (all clauses, per outcome and per H; C-04):
  1. ≥ 100 effective events and ≥ 100 effective non-events resolved;
  2. anytime-valid confidence sequence for calibration-in-the-large inside ±5 pp;
  3. calibration slope in [0.8, 1.25];
  4. ≥ 20 closed blocks and ≥ 1,000 bars of resolved span;
  5. ≥ 500 distinct issue bars, and ≥ 150 effective outcomes in any bucket whose value is displayed (≥ 400 spanning ≥ 200 bars for a fixed-level ledger);
  6. veto: ECE ≤ 6 pp over the last ≥ 1,000 resolved outcomes.
- **Interval next to any %:** ±1.96·√(deff·p(1 − p)/n_b), floored at ±5 pp; deff = 2 for sparse probing, about 8 (H = 20) and 12 (H = 60) for a fixed-level ledger.
- **Calibration readout** ("calibrated: ECE x pp") only with ≥ 2,000 resolved outcomes over ≥ 1,000 bars.
- Availability to expect: on 1h charts the gate was open on 100% of the last 1,000 bars; on 5,000-bar 5m charts on 43% (atlas 13, exploratory).

### 3.5 Liquidity lifecycle (E6 Part D; universal across 5m-1h)

- A = ATR14 at the previous close; P = level price; ts = the first bar with `high > P` (BSL shown; SSL mirrored).
- **Gap-through:** `open[ts] > P` → flag GAP, no sweep evidence (1.1-1.3%).
- **Rejected:** `close[ts] ≤ P` (label WP if penetration < 0.33·A, else SR).
- **Reclaimed:** first close ≤ P at k = 1 or 2 (N = 3 closes including ts).
- **Accepted beyond:** closes > P at k = 0, 1, 2 (K = 3). **Failed breakout:** a close ≤ P within M = 11 bars after the acceptance bar; otherwise **Consumed** after 11 bars.
- **Approaching:** P_reach(H) ≥ 0.5 from 3.2, or the constant d ≤ 0.33·H^0.57 ATR (≈ 1.22 at H = 10). Optional "imminent": d ≤ 0.18 ATR (d80 at H = 3).
- **Unconfirmed (intrabar) sweep:** display-only tag; never in scoring or alerts (closes back inside 49-51%).
- **Invariants:** merge candidates within 0.10·A of a live same-side level at creation; a pool's first trade-through ends its life; one event per side per bar in any aggregate; no transition carries directional weight; no evidence-based expiry (resource rules: pool budget 40, ejection beyond 15 ATR).

### 3.6 Structure geometry (E7 §E)

- Confirmed pivot (leftmost wins): H_i > max(H_{i−p … i−1}) and H_i ≥ max(H_{i+1 … i+p}); p = 3 internal, p = 5 swing; knowable at bar i + p.
- BOS/CHoCH = **close** beyond the protected reference; failed break = re-close through within 5 bars; MSS = raid then close through the pre-run swing within 8 bars; EQH/EQL within 0.1·ATR14.
- HTF state only from `request.security(sym, htf, expr[1], lookahead = barmerge.lookahead_on)`; new HTF period from the request's own `time[1]` (E14 P6).
- All of it: weight 0 for direction. The geometry feeds levels, invalidation and reason codes.

### 3.7 Uncertainty cone (E1 §11.4-11.5; E17 B4, D.5)

- At each origin s and anchor horizon j, store **z_j(s) = (C_{s+j} − C_s) / ATR14_s** once realised (s + j ≤ t), tagged with the volatility tercile g(s): the percentile rank of ATR14/close over the trailing 500 bars, cut at 1/3 and 2/3.
- **Band:** C_t + ATR14_t × quantile_{10, 50, 90}(z_k given g(t)) at anchors k ∈ {H/6, H/3, H/2, 2H/3, 5H/6, H} (atlas 12 adds k = 1 and 3), interpolated in √k between anchors (**not yet tested**).
- **Window:** W_g = 33·H realised origins per tercile (1,980 at H = 60).
- **Display rule:** n_eff = W_g/H ≥ 25 → normal; 10-25 → dashed "provisional"; < 10 → no band, "not enough history for a range". U0 (unconditional) fallback labelled "not regime-adjusted".
- Re-anchor every bar; never a frozen fan. Wording: "80% of closes at H bars", not "the path stays inside" (only 17-59% of paths stay entirely inside, E17 D.5).
- **Expected Path** = the band median ≈ C_t (zero drift; E1 §11.1). At H = 60 the 80% band is ≈ 14-16 ATR wide (E1 §11.2), so the cone is visible without inventing drift.
- Live self-check: realised coverage of past cones ("last 200 cones: 77% inside the 80% band").
- Forecast Quality score (K1) = sample (n_eff) × live coverage × data quality × regime stability; never directional agreement.

### 3.8 Tradeability (E12 C1-C5): permission only

- c = round-trip cost; S = abs(entry − structural stop); D = abs(target − entry); EM_H = ATR14 × m_h(H) (rolling per-hour median, prior 1.4 until a slot has ≥ 20 windows).
- **CRR = c/S** (the gate); zero-edge drag in R = −c/(S + c) = −CRR/(1 + CRR).
- CMR = c/EM_H (context when no stop exists); RR_net = (D − c)/(S + c) (display); BE_net = (1 + CRR)/(1 + RR) (display).
- **States**, worst reason wins, recomputed only at a confirming bar: INCOMPLETE (no cost model) → POOR (inside a tier-A event window [e − pre, e + 15 min]) → POOR (CRR ≥ 0.10) → INCOMPLETE (no structural stop) → MARGINAL (0.05 ≤ CRR < 0.10, a tier-B window, the rest of a tier-A window, or a scheduled break inside the horizon) → OK (CRR < 0.05).
- **Cost:** c_ticks = s_RT·m + 2·ε·m + 2·F/TV, m = 1.5 in thin windows (CME 16:00-18:00 ET) else 1.0; presets by `syminfo.root` labelled ESTIMATED (BASE RT ticks: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60; crypto 12.5 bp); any other symbol INCOMPLETE until the user enters costs.
- **Gap risk:** L_real = 1R + CRR + P_thr·E[excess]; defaults daily halt 2% / 1R, weekend 15% / 1.5R, RTH-only overnight 33% / 1R.
- **Event windows** (manual input, America/New_York, empty by default): A-FOMC pre 5 / post 120 min; A (NFP, CPI, tier-1) pre 5 / post 45; B pre 2 / post 15 (MARGINAL only).
- BALANCED: POOR → NEUTRAL. FAST: the marker stays with a POOR warning. Good tradeability never raises any score.
- **E12 R10 qualifiers (2026-12-03):** CRR in R units assumes risk-based sizing; with a fixed contract count, show CMR. Test event windows on the decision bar and on the entry bar, and treat an event inside the plan horizon as MARGINAL (design amendment, untested). Gap and event rates are per position; the quoted overshoots are upper bounds on slippage.

### 3.9 MTF consensus (E11 §9.2; provisional)

- Rows k with states s_k ∈ {−1, 0, +1} from confirmed reads only; data quality q_k ∈ {0, 1} (0 while warming up, when HTF ≤ chart TF, when the request returns na, or when the value is older than one HTF bar); equal weights w_k.
- **A_c = c · Σ w_k q_k s_k / Σ w_k q_k** ∈ [−1, 1] toward the chart call c.
- n_eff = (Σ w_k q_k)² / Σ_j Σ_k w_j q_j w_k q_k ρ_jk, with ρ priors 0.22 / 0.31 / 0.06 (Day) and 0.25 / 0.36 / 0.08 (Scalp) → ≈ 2.0-2.1 of 3.
- **m_MTF = 1 + λ·A_c with λ = 0.** BALANCED emits NEUTRAL when A_c = −1 (a declared product choice, accuracy-neutral). FAST ignores MTF.

### 3.10 Volume trust (E10 G1; provisional)

- wFeed = 1.0 (`syminfo.type == "futures"`); 0.4 (`volumetype == "tick"`, forex, cfd); 0 (index); 0.6 (crypto, stock, fund, dr, unknown).
- wV = 0 if `math.sum(nz(volume), 50) == 0` or volume is constant (stdev over 100 = 0, or ≥ 20 identical values); else wFeed × (0.5 if the zero-volume share over 100 bars > 10% else 1).
- Volume has zero weight in every score. wV only controls whether volume readouts are shown and how they are labelled.

### 3.11 Zero-weight list (computed or not, never in any score, rank, direction or probability)

Structure state, BOS/CHoCH, MSS, displacement, premium/discount, range breaks (E7); every sweep subtype and `liqEvt` (E6, E3 H2, E16); level type, hierarchy, age, freshness, touches, stack, confluence, prior sweeps, FVG type (E3, E8); momentum, trend, stretch, divergence, MA stacks (E9, E15); volume, RVOL, VWAP, profile levels, candle delta (E10); HTF agreement, lead-lag, correlation, reference structure (E11); all 20 setups and all abstention filters (E16); ML models (E15); direction at any horizon (E1, E9, E15, E17); time of day for *ranking* (E3).

### 3.12 The evidence-compatible marker rule (user decision 1 implemented without claiming an edge)

The user requires rare, qualified BUY/SELL markers. The evidence offers **no rule with a positive edge after costs**, and the rule closest to "move toward the liquidity draw" is the one E2 tested as C3 (nearer liquidity). C3 is significantly negative in FAST: −0.086 R per trade [−0.146, −0.029], n 9,932. E15 (c) and E16 LQ_APPROACH found no edge either. So the marker can only be a **qualified state**, defined by permission gates, and it must say so. At a confirmed bar t, emit only on a transition into the state, and only when all of these hold:

1. **Draw:** a best target exists on side s, Active, with 0.25 ≤ d ≤ 6 ATR (E3 band), and the reach model is out of warm-up.
2. **Volatility:** regime not EXPANDED, no TR ≥ 3 ATR shock within the last H/4 bars, and cone n_eff ≥ 25 (a range can be shown honestly).
3. **Cost:** tradeability OK (CRR < 0.05 with a structural stop), no tier-A event window, no scheduled break inside the horizon.
4. **Data:** cost model not INCOMPLETE; non-standard chart guard passed; delayed-feed guard passed.
5. **Mode:** BALANCED also requires 1-bar confirmation and A_c ≠ −1; FAST does not.
6. **Persistence:** at least 6 bars since the last marker on that side; invalidated when the structural stop boundary is traded through.

- **Typing:** K2/L4 "qualified draw state". The tooltip and alert state:
  - the side and target;
  - the invalidation level, CRR and R:R;
  - the tested record ("rules of this kind showed no edge after costs: E2 C3 FAST −0.09 R per trade, n 9,932; E16 0 of 59 setups qualified");
  - the live per-chart ledger (n, share reaching the target before the stop, mean net R with CI, and the same for the placebo ledger once it exists).
- **Expected rarity:** at the stop itself, CRR is POOR on 51-80% of 1m E-mini bars, 22-49% of 5m bars, 10-27% of 15m bars and 2-14% of 1h bars (E12 C2). The OK share is smaller still, so on 1m-5m charts NEUTRAL dominates by construction.
- **Provisional:** E2's R10 verdict is not written. (E12's R10 landed on 2026-12-03 as "confirmed with corrections"; its qualifier applies: the CRR gate assumes risk-based sizing.)

---

## 4. What APEX can honestly claim, and what it cannot

### 4.1 Can claim (each with its evidence and type)

| # | Claim (wording to use) | Evidence | Type / level |
|---|---|---|---|
| 1 | "Levels nearer in ATR are reached more often within H bars than farther ones, as any price at that distance would be; the Draw Score ranks targets by that distance." *(reworded by ARCH §20.2 R-109, 2026-12-17; see the note below the table)* | E3 B.6 (Brier skill +14-17% vs climatology, ΔAUC ≈ +0.21-0.23); E15 HEUR2 beats Platt-recalibrated PoT on 9/12; E17 touch BSS 0.083-0.256, ECE ≤ 0.027; E3's RAND line (a distance-matched random level differs from BASEown by −0.0035 to +0.0076 Brier: "Pools behave like random levels at the same distance"); E6 (0 of 42 real-minus-placebo tests pass) | K2 rank, L4 |
| 2 | "When short-term volatility is high relative to its longer average, a target a fixed number of ATR away is reached less often." | E3 lvr −1.34 (1h) / −0.57 (5m); OOS gain on 5m and BTC 1h (CME 1h not yet confirmed) | K3, L2 |
| 3 | "On this chart, target-reach estimates are calibrated: ECE x pp over n resolved targets at H bars" (only after the gate). | E4, atlas 13 gate; E3 transfer | K4, L4 |
| 4 | "80% of closes H bars ahead fell inside this range" (a range, not a direction), with live coverage shown. | E1 U3 (within ≈ 2-3 pp of nominal at n_eff ≥ 25); E17 TEST coverage 0.77-0.85 | R / K3, L2 |
| 5 | "No drift forecast is detectable; the path is a scenario." | E1 (0/99); E17 (0/160 direction tests) | statement of a null |
| 6 | "Volatility regime: compressed / normal / expanded" (descriptive, persistent). | E4 R1 (2.5-2.7× the shuffled persistence, deseasonalised) | L4 label |
| 7 | "Cost uses x% of your risk (CRR); at POOR, a zero-edge trade loses about y R per trade to costs." | E12 (realised net R tracks the drag across CRR quintiles) | L2, arithmetic + R |
| 8 | "A scheduled event or weekend lies inside your horizon; stops are gapped or overshot more often there." | E12 C5 + R10 (weekend gap-through on 13-16% of positions 2025-26, regime-dependent; FOMC first-5-min range 3.7×) | R, L3 |
| 9 | Geometric facts: "level swept (closed back inside within 3 closes)", "accepted beyond", "BOS by close", "FVG", "session high" with their confirmation time. | E6, E7 (definitions; knowable-at stamps; prefix-tested) | L3 events |
| 10 | "Which side is likely first, from distance alone" (race geometry), with "neither within H" shown separately. | E8 P1c (within 2 pp at H = 60); study 65.3% vs 65.8%, n 12,148 | K3, L4 |
| 11 | "This marker's historical class showed no edge after costs; here is its live record on this chart." | E2, E15 (c), E16 | R |
| 12 | "APEX contains no machine-learning model and no on-chart learner; its numbers come from fixed, offline-fitted heuristic maps monitored on the chart." | E15 D2; KB 19 §9 | statement |
| 13 | "Confirmed values do not change on later bars" (only after the Phase 6 repaint audit passes; today: offline prefix tests on prototypes only). | E14 (prototypes IDENTICAL at 3 cuts); TradingView compile and Bar Replay NOT RUN | process claim, conditional |

*Note on claim 1 (ARCH §20.2 R-109, 2026-12-17).* The earlier wording was "Nearer liquidity levels, measured in ATR, are reached more often within H bars than farther ones; the Draw Score ranks targets by that." It read as an effect of liquidity, and E3 (RAND) and E6 (placebo) show that the evidence supports distance only. VALIDATION_PLAN §6.2 still quotes the earlier wording in its frozen prefix; the VP owner amends it by a DEV entry.

### 4.2 Cannot claim (forbidden wording and why)

| # | Must not claim | Why |
|---|---|---|
| 1 | Any directional probability or accuracy ("70% bullish", "BUY accuracy x%") | No directional skill at any horizon (E1 §5; E9; E15 (b); E17 T1: 0/160) |
| 2 | That BUY/SELL markers, setups or modes have an edge, a high win rate or positive expectancy | E2 0/64; E16 0/59 (net R −0.09 to −0.11); E15 (c) 0/12 |
| 3 | That the drawn path is a forecast of where price will go, or that price "must" reach the target | E1 (target-bent and drift paths are worse than flat); E17 |
| 4 | "PoT xx%" before the chart's calibration gate passes; any % from the raw analytic PoT | E15 HEUR0 slope 0.51-0.73; E3 level transfer error 5-10 pp on 1h; atlas 13 |
| 5 | That BALANCED is "more accurate" than FAST | E16 B.7 (same expectancy; waiting costs ≈ 0.4 R); E2 H-BAL n.s. |
| 6 | That sweeps, reclaims, CHoCH/MSS, failed breaks or rejected raids signal reversal (or acceptance signals continuation) | E3 H2; E6 B.2 (0/42); E7 Q2/Q6; E16 B.9 |
| 7 | That higher-timeframe alignment improves the odds | E3 H3; E11 A1-A4 (alignment slightly *worse* on 5m) |
| 8 | That level type matters (weekly > daily > session), or that fresh, untouched, stacked or "strong" pools are better targets | E3 H5/H6; E6 B.6; E8 P1a/P1b |
| 9 | That volume, RVOL, VWAP, POC/VA/LVN or candle "delta" reveal buying/selling, absorption or order flow | E10 (Q1-Q4; delta = a re-expression of the price path) |
| 10 | Institutional intent: smart money, manipulation, stop hunts, inducement as intent, accumulation/distribution, "institutional order blocks" | Level 5 (APEX ∞ §1.3, §35.4); no test can observe intent |
| 11 | That momentum/oscillator agreement or divergence confirms direction | E9 (N_eff ≈ 2 of 10 votes; 0/38 useful; divergence 0/12) |
| 12 | That a compression breakout is more likely to run, or that regime labels tell when to fade or follow | E4 R3, R5; E7 Q4 |
| 13 | That event times are known without the user's input, or that news is detected | E12 C5; spec §15.1 |
| 14 | That intermarket correlation or lead-lag predicts the chart | E11 C1, C3, C4 |
| 15 | That uncertainty bands are Gaussian "68/95%" bands, or that a 5-bar result holds at 60 bars | E1 U1/U4 fail; E17 B2 (transfer 42-45 pp off); E10 (VWAP bands ≈ 65/97% of volume) |
| 16 | Validated behaviour on equities, ETFs, options, spot FX intraday, or open interest | DATA_CATALOG §0: no such data; FX evidence is KB-level only |
| 17 | "Compiles with 0 errors on TradingView" or "verified non-repainting in Bar Replay" | Not run (no TradingView access); E13 suite not run |

---

## 5. Pending verifications and the decisions that hang on them

| Pending item | Decisions marked provisional | What would change them |
|---|---|---|
| **E2** R10 verdict not written (checks ran: `out/r10/`) | marker record text (rows 180-182; C-10, C-21) | a reversal of the E2 nulls (unlikely: R10 adversarial tests pass and E15/E16 agree) |
| **E8** R10 in progress (inline corrections landing; no verdict) | session templates and exactness test (rows 40, 122-123, 129; C-24); level-type neutrality for PW/OR/ON types (rows 37, 128); clock resolution (row 125; C-02); cash-open window (row 126) | session-membership or hierarchy results failing to reproduce |
| ~~E9~~ **verified 2026-12-03 (VC)** | zero momentum weight (rows 89-92, 95, 103; C-14) now rests on verified evidence | — (R10 re-judging removed even the CME 1h H = 60 P-ICs under a calibrated null) |
| **E10** R10 in progress | volume-trust gate (row 12), VWAP/profile decisions (rows 108-119; C-18) | gate false-flag rates; none of the "exclude" rows depends on a positive finding |
| **E11** R10 pending (C2 scripts modified in the working tree) | λ = 0, BALANCED abstention (rows 133-134; C-12); sister-swept shift (row 142; C-13); reference defaults (row 138) | the C2 sister-swept sign not holding OOS → drop row 142 |
| ~~E12~~ **verified 2026-12-03 (VC)** | CRR gate, presets, gap and event defaults (rows 145, 203-209; Part 3.8; gate 3.12) now verified; apply its corrections (per-position rates, upper-bound overshoot, risk-based sizing qualifier, decision + entry bar event test) | — |
| **E13** not run | every "no repaint" and stress claim (rows 226-228; Part 4.1 #13) | — (must run before release) |
| **E14** R10 pending; TradingView compile, Bar Replay and realtime alerts NOT RUN | Pine mechanics (rows 2-5, 97, 192, 213, 225-227) | a TradingView compile error or a Bar Replay difference |
| **E17** R10 pending; TEST evaluated twice (disclosed) | per-H tables, horizon ranges, default 60 (rows 197-198, 202; C-11); invalidation rules (rows 186, 195-196; C-09) | per-H calibration not reproducing |
| **CME 1h lvr weight** (E3 R10.2 #2, verified as "not established") | row 148 on CME 1h | Phase 6 data after 2026-04-15 |
| **√k cone interpolation** NOT RUN in E1 (atlas 12 R8-I exploratory) | row 194 | Phase 6 F1 |
| **Label-gate parameters** (atlas 13 R8-G exploratory) | row 169; C-04 | Phase 6 P1 |
| **Atlas/KB study-level items** (A in the R10 column) | all OPTIONAL-OFF research rows; rows 44, 47, 50, 162 | the named LIQ-, ICT-, VOL-, STR- experiments in atlas §8 |

**Phase 6 tests this ledger relies on** (already pre-registered in the atlas):
- VOL-X11 (volatility-state choice, C-01);
- LIQ-E3 (EQ, C-19);
- LIQ-E13 (Draw Score objective, C-07);
- LIQ-E12 (opposing FVG beyond crypto, C-17);
- F1 (cone with √k interpolation);
- P1 (label gate);
- P3/P4 (calibrator winner, C-06);
- STR-X7 / STR-X12b (structure fixes, ties);
- E15 D3.3 (HEUR2 + session on fresh data, C-02);
- E13 (all 60 red-team tests).

---

## 6. Module view (APEX ∞ §21): what each of the 26 modules may carry, by evidence

| Module | Ledger rows | Evidence-backed role | Must not do |
|---|---|---|---|
| 01 Data Integrity | 2, 11-19, 225-227 | quality states, gates, guards | treat missing as negative |
| 02 Instrument Normalisation | 6-10 | ATR14, ATR100, lvr, u, ticks, cost units | fixed point / % thresholds |
| 03 Market Structure | 20-35 | pivots, close-rule events, protected/weak geometry, labels | any directional weight |
| 04 Liquidity Database | 36-56 | candidates, de-dup, anchoring, registry, budget | type/tier weights |
| 05 Liquidity Clustering | 57-60 | bounded clusters, price-region object | stack or confluence strength |
| 06 Liquidity Lifecycle | 61-76 | 14-state bookkeeping, N = K = 3, M = 11, d_app | reversal/continuation credit |
| 07 Imbalance Engine | 77-88 | FVG geometry, void merge, mitigation, optional iFVG/OB/breaker display | quality or ICT-time weights |
| 08 Trend Engine | 89-96 | one descriptive trend state; drift = 0 | votes, learned weights, drift |
| 09 Volatility Engine | 97-107, 10 | Hys-B state, continuous percentile, shock flag, clock factor | breakout bonuses, regime switching |
| 10 Volume Engine | 12-13, 108-119 | trust gate, RVOL/THIN, optional VWAP/profile displays | any score weight, order-flow claims |
| 11 Auction Engine | 114-116 | optional context row | targets from POC/VA, 80% rule |
| 12 Session Engine | 122-130 | IANA templates, exactness test, confirmation timing, open-volatility label | killzone affinity, hierarchy |
| 13 HTF Engine | 3-5, 131-137 | `[1]` + `lookahead_on`, templates, consensus readout | provisional reads in scores |
| 14 Intermarket Engine | 138-146 | optional references; event-window input | direction terms (except the optional sister-swept level shift) |
| 15 Feature Registry | 235-236 | typed, grouped, causal registry | weighted directional sums |
| 16 Regime Engine | 97, 102-103, 106 | descriptive regime labels | logic switches, HMM |
| 17 DOL Ranking Engine | 147-160 | reach-model rank per side, race geometry, reason codes | pillar scores, D vector |
| 18 Directional Engine | 177, 34, 152 | descriptive state only | probabilities, votes |
| 19 Setup Engine | 178-179, 184 | setup recognition as context with ledger | BUY/SELL from setups |
| 20 Forecast Engine | 189-202 | flat Expected Path, U3 cone, scenario path, per-H tables | drift, target-bent paths |
| 21 Calibration Engine | 161-176, 232 | shipped prior, OE50, compound gate, ledgers | online isotonic, `f_calMult`, % before the gate |
| 22 Risk Assessment Engine | 203-212 | cost model, CRR gate, gap/event flags, invalidation geometry | TQ, EV/Kelly on chart |
| 23 Signal Engine | 180-188 | qualified state markers, NEUTRAL default, transitions | edge claims, STRONG tiers |
| 24 Alert Engine | 213-214 | confirmed transition alerts with record text | intrabar alerts by default |
| 25 Visual Engine | 215-224 | Clean default, Classic preset, colours, typed labels | L5 wording, live PoT |
| 26 Debug and Diagnostics | 170-174, 220, 229-230 | scorecards, ledgers, reason codes, prequential monitor | — |
