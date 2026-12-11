# D2 · APEX ∞ architecture draft, quant-first lens (R5 statistician + R8 forecasting/calibration engineer)

- **Status:** Phase 4 draft 2 of 3, for the judge panel. Written 2026-12-03. It is not the final `APEX_ARCHITECTURE.md`.
- **Binding input:** `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (236 rows, conflicts C-01 to C-31, the minimal-sufficient model in its Part 3). This draft follows it. Each place where it deviates is listed in Part 9 with the evidence that justifies it.
- **Governing specs:** APEX ∞ (`dev-notes/brief/APEX_INFINITY_SPEC.md`), Parts I, XIII-XVIII, XXV-XXVII, XXIX; APEX ULTIMATE where not overridden. Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.
- **Lens:** this draft covers all 26 modules of APEX ∞ §21 (Part 2). Its depth is in the mathematical spine (Parts 3-7):
  - the feature registry and the missing-data states;
  - group scores and the typed-number system;
  - the target-reach surface and its calibration gate;
  - the Draw Score, the draw side ("bias"), the regime engine and tradeability;
  - the one-path forecast with its cone;
  - the rare, qualified BUY/SELL gate.
- **Notation for evidence:** `[E3 B.7]` = experiment report and section; `[L147]` = ledger row; `[C-04]` = ledger conflict; `[A13 §3.18]` = knowledge atlas doc 13, section 3.18.
- **R10 status codes** as in the ledger: VC = verified with corrections; P = verification pending (provisional); A = atlas or study-level; NR = not run.

---

## Part 0 · What changed since the ledger was written, and what the spine may rely on

### 0.1 Verification status as read for this draft (2026-12-03, ~21:30 UTC)

| Exp | Ledger said | Now | Effect on this draft |
|---|---|---|---|
| E8 sessions, level types | P | **VC.** R10.6 "confirmed with corrections": Tokyo step +0.384 → +0.379; the cash-open "front-loading beyond the clock" claim is withdrawn; the P1a power claim is corrected. Per-type level effects of up to about 5-8 pp are not excluded. | Session templates, exactness test, level-type weight 0 and the open-volatility label are no longer provisional. "Type weight 0" now reads "no detected effect; effects below ~5-8 pp not excluded". |
| E2 BUY/SELL baselines | P | P. Its R10 scripts ran and `out/r10/adversarial.log` says "ALL R10 ADVERSARIAL TESTS PASS", but no written verdict exists. | The marker's static record text stays provisional (§7.6). |
| E10 volume | P | P | Volume keeps zero weight. Nothing here depends on a positive volume finding. |
| E11 MTF, intermarket | P | P | λ = 0 and the BALANCED full-opposition abstention stay provisional. The sister-swept term stays OFF. |
| E14 Pine prototypes | P | P. TradingView compile, Bar Replay and live alerts remain **NOT RUN**. | Pine mechanics (P2 rings, P3 queue, P4 state machine, P6 HTF read) are adopted, but every repaint claim is conditional. |
| E17 horizons, targets | P | P. No R10 section yet; TEST was evaluated twice (disclosed). | The per-H tables, horizon rules, invalidation rules and the 15m restriction are all provisional. |
| E13 stress suite | NR | NR | Release is blocked until it runs. |

### 0.2 The only information the spine may use (ledger Part 3, re-derived)

Out of sample, only four things carry measurable information:
1. **Distance to a level in ATR** carries information about whether the level is reached within H bars [E3 B.6-B.7; E15 D3.1; E17 T2].
2. **The volatility regime, lvr = ln(ATR14/ATR100),** carries information about the *level* of that reach probability, not the ranking [E3 B.6; E4 §6.2].
3. **Time of day on intraday charts** also carries level information only [E3 B.6 + R10; E4 R10.2]. This draft uses it only as a calibration audit clause, not as a model term (§5.6, deviation D-5).
4. **The horizon-specific spread of future moves** carries uncertainty, not direction [E1 §8, §11; E17 B1 T4-T5].

Everything else gets zero weight in every score, rank, direction, marker and probability [L Part 3.11]. That includes:
- structure, sweeps, sweep subtypes and lifecycle events;
- level type, age, touches, stack and confluence;
- trend, momentum and divergence;
- volume, VWAP and profile;
- HTF agreement and intermarket terms;
- all 20 setups, all abstention filters and every ML model.

Direction has no skill at any horizon: 0/99 path tests [E1], 0/160 direction tests [E17 T1], 0/12 [E15 (b)] and 0/64 [E2]. Costs are not information either. They only decide whether a move is worth trading [E12 C1].

### 0.3 Platform facts this draft is sized against (Pine v6 docs mirror, `writing_scripts/limitations.md`)

| Limit | Value | Used here |
|---|---|---|
| Unique `request.*()` calls | 40 (64 on Ultimate) | ≤ 8 by design (§2.4). The ledger's "≤ 5" [C-27] is a design budget, not a platform limit. DOL v2 already makes 7 `request.security` calls plus 1 `request.security_lower_tf` (lines 975-977, 1004, 1019-1020, 1066-1067); the ledger's "v2 already uses 5" is inaccurate. |
| Tuple elements across all requests | 127 | about 60 (§2.4) |
| Elements per array/map/matrix | 100,000 | largest array 84,000 (§5.4) |
| Loop time per bar | 500 ms | per-bar work is O(pools + probes) ≈ 200 iterations; sorting only on the last bar or on strides |
| Plot counts | 64 | ≤ 40 (data-window exports) |
| Lines / boxes / labels / polylines / tables | 500 / 500 / 500 / 100 / 9 | §2.4 |
| `xloc.bar_index` future reach | 500 bars | H ≤ 120 |
| Historical buffer | 5,000 bars for most series (10,000 for OHLC/time) | longest `[]` offset is H ≤ 120 |
| Compiled IL tokens | 100,256 | a risk: DOL v2 is 2,682 lines and APEX adds modules (Part 10, R-9) |

---

## Part 1 · Design principles of the spine (each traceable to evidence)

| # | Principle | Evidence |
|---|---|---|
| P1 | **One model of reachability, one calibrator, one gate.** No second K3 producer exists for the same outcome. | spec §21 ("avoid recalculating the same feature"); E4 §6.3; E15 D2 |
| P2 | **Distance ranks, calibration levels.** Ranking always uses the frozen prior; on-chart learning never reorders targets. | E3 B.7 ("ranking transfers; level does not") |
| P3 | **Horizon is part of every number's identity.** Every surface, band, gate and record is keyed by H. Nothing is rescaled by √H. | E17 B2 (5 → 60 transfer: −42 to −45 pp; bands cover 0.28-0.30) |
| P4 | **Zero drift everywhere.** The path median is the last confirmed close, and races use μ = 0. | E1 §10 (0/99); E15 HEUR0; L96, L189 |
| P5 | **Count in bars, not probes.** Every minimum sample is an effective count (n/deff or blocks). | E4 §5.4 + R10; E14 P3 (naive gate open on 73.8% of bars vs 2.1%) |
| P6 | **A percentage is earned.** "%" appears only for K4 (this chart's gate passed) or R (a realised rate with an interval). | user honesty rules; A13 §3.1, §3.18; C-05 |
| P7 | **Permission is not evidence.** Cost, volatility, data and event gates can only remove a marker. Nothing raises a score. | E12 C1; E16 B.6 |
| P8 | **NEUTRAL is the default output.** A marker is a qualified *state*, typed K2/L4, and carries its tested record. It is never an edge claim. | E16 D.4; E2; user decision 1; C-10 |
| P9 | **Bounded learning windows.** Every learned quantity uses a ring of fixed capacity, so two users with enough loaded history see identical numbers. n is shown with every learned number. | E14 E.3 (P3 counts 0% start-agreement; P2 h = 60 never converged) |
| P10 | **Confirmed-bar state only.** Every update runs under `barstate.isconfirmed`. Realtime ticks only re-render the last confirmed state. | spec §26; E14 P4/P5 (0 state churn on ticks) |

---

## Part 2 · The 26 modules: interfaces, state and a cycle-free dependency graph

### 2.1 Dependency rules

- **Same-bar edges must form a DAG.** A module may read another module's output for bar t only if that module runs earlier in the bar pipeline (§2.3).
- **Lagged edges are allowed:** a module reading its own or another module's confirmed state from bar t − 1 (`var` state, or `x[1]`). They are marked [t−1] below and break every apparent cycle:
  - the registry (M04) and the lifecycle (M06);
  - the calibrator (M21) and the ranking (M17);
  - the forecast (M20) and the signal engine (M23).
- **Constants are not edges.** The shipped coefficient tables θ live in M21's constant block. M17 reads them as compile-time constants, never M21's runtime state, so ranking cannot depend on learning (P2).
- **Single computation.** Each feature is computed once, by its owning module, and read through M15. The table in §2.2 names the owner.

### 2.2 Module table

Notation: A = ATR14, Ā = ATR100, lvr = ln(A/Ā), dq = data-quality state (§3.1), H = selected horizon.

| # | Module | Inputs (same bar unless [t−1]) | Outputs (owner of) | State (bounded) | Depends on |
|---|---|---|---|---|---|
| 01 | Data Integrity | OHLCV, `time`, `chart.is_standard`, `syminfo.type`, `timeframe`; TR, A from M02 | dq_t; flags NONSTD, DELAYED, GAP (abs(O_t − C_{t−1}) > 4·A_{t−1}), HOLE (> 4 h break inside an intraday session), ROLL (OPTIONAL-OFF, L14); warm-up flags (A valid, Ā valid, pct valid from bar 513); INTEGRITY_IN_H (any flag in the last H bars) | ring of the last 120 flag bars | M02 |
| 02 | Instrument Normalisation | OHLC, `syminfo.mintick`, `pointvalue`, `type`, `root` | TR, A, Ā, lvr, tick value TV = mintick·pointvalue, `d(P) = abs(P − C)/A`, `round_to_mintick`, asset class 𝒞, TF group 𝒢 (§4.1) | built-in RMA states | none |
| 03 | Market Structure | OHLC, A, dq | confirmed pivots with p = 3 (internal) and p = 5 (swing), leftmost-wins, knowable at i + p [E7 §E; C-23]; protected high/low; dealing range; close-rule BOS/CHoCH; structure state s_str ∈ {−1, 0, +1} (context only); EQH/EQL within 0.1·A; MSS; failed break | pivot arrays ≤ 50 per side | M01, M02 |
| 07 | Imbalance | OHLC, A_{t−1}, M03 events | FVG records (bounds, CE, formation A, age, mitigation), void-merged [L79]; iFVG (Classic preset); OB/breaker OPTIONAL-OFF | FVG arrays ≤ 30 | M01, M02, M03 |
| 12 | Session | `time`, `timeframe`, IANA session inputs [E8 D.2; C-24] | 30-minute home-zone slot id; membership with an exactness flag [L123]; session highs/lows, final at the bar containing the session end [L129]; opens; THIN_WINDOW (CME 16:00-18:00 ET) [E12 C3]; scheduled breaks inside (t, t + H] with their type; open-volatility window label [L126]; holiday and short-day flags | per-session trackers | M01 |
| 13 | HTF | `request.security(…, expr[1], lookahead_on)` tuples (§2.4); `f_tfSafe` | PDH/PDL, PWH/PWL, PMH/PML; row states s_k and quality q_k for the style's three rows; HTF FVG; new-period detection from the request's own `time[1]` [E14 P6] | last values | M01, M02 |
| 09 | Volatility (measurement) | TR, A, Ā, C (M02); slot (M12) | pct_raw (percentile of A/C over 500 bars) → cone tercile g ∈ {0, 1, 2} [E1 §11.4]; pct_ds (deseasonalised, charts ≤ 1h) [E4 §6.1]; SHOCK (TR ≥ 3·A_{t−1}) and bars since the last shock [E17 B3]; clock profile (OPTIONAL-OFF) | per-slot TR rings (≤ 48 slots × 20 sessions) | M02, M12 |
| 10 | Volume | `volume`, `syminfo.type`, `volumetype`, slot | trust weight wV and dq_vol [E10 G1]; RVOL; THIN (RVOL ≤ 0.3) | per-slot volume rings | M01, M12 |
| 04 | Liquidity Database | M03 pivots, M12 session levels, M13 PD/PW/PM and HTF FVG, M07 FVG bounds, M02; M06 states [t−1] | registry per side of `Level` records (§4.6 data model); merge within 0.10·A into a live same-side level [L53]; origin lockout (3 bars and 1·A) [L55]; budget 40 per side; ejection beyond 15·A [L56] | `var array<Level>` × 2 | M02, M03, M07, M12, M13; M06 [t−1] |
| 05 | Liquidity Clustering | M04 | price-region objects of bounded span with identifiable members; cluster id; confluence count (reason code only, weight 0) [L59-60] | region array ≤ 40 | M02, M04 |
| 06 | Liquidity Lifecycle | M04 registry (after this bar's inserts), OHLC, A_{t−1}, M01 GAP | 14-state machine per level [E6 Part D; C-15]: strict trade-through; WP/SR label at 0.33·A; reclaim N = 3; acceptance K = 3; failed-breakout window M = 11; consumed; gap-through; APPROACHING when d ≤ 0.33·10^0.57 ≈ 1.23·A (display horizon 10 bars) [E6 T7]; an unconfirmed intrabar tag for display only | states held in place in M04's records | M01, M02, M04 |
| 14 | Intermarket and Events | event text area (parsed once at `barstate.isfirst`) [E12 C5]; M12; OPTIONAL-OFF reference request | event windows by tier (A-FOMC, A, B); IN_EVENT(t), IN_EVENT(t + 1); EVENT_IN_H; list state {OK, EMPTY, STALE}. OFF: q_ref and sister-swept pool ages [E11 §9.4] | parsed event array ≤ 200 | M12; (OFF part) M04, M06 |
| 08 | Trend | C, A | ER20 hysteresis state (enter > 70th percentile, exit < 60th, dwell 5), context only [E4 §6.5]; drift ≡ 0 [L96] | state, dwell | M02 |
| 11 | Auction (OPTIONAL-OFF) | lower-TF request (OFF by default; saves budget, C-27) | VA/POC "estimate" context row | profile rows | M10, M12 |
| 15 | Feature Registry | outputs of M01-M14 | typed feature records (§3.2); group readouts (§3.4); the formatter `fmt()` and the evidence-level map (§3.5) | `array<Feat>` of about 40 entries | M01-M14 |
| 16 | Regime | pct_ds / pct_raw and SHOCK (M09), trend state (M08), THIN (M10), dq | Hys-B state ∈ {COMPRESSED, NORMAL, EXPANDED, WARMUP} and its dwell (§6.1); regime-change events; composite label (volatility × trend × abnormal); Q_reg for FQS | state, dwell | M01, M08, M09, M10, M15 |
| 17 | DOL Ranking | active pools (M04-M06), A and lvr (M02), θ constants; OFF: M14 sister shift | per candidate: d, p^prior (K3, §5.2), rank within its side (K2); the best target per side with a 2-bar challenger [L154]; Draw Score DS± (K2, §6.2); race prior P↑ and the "neither within H" share (§6.3); ETA50 (§6.2); reason codes; the probe set at the stride (§5.3) | DS reference ring (500 × 2); challenger state | M02, M04, M05, M06 |
| 21 | Calibration | probes and p^prior (M17); OHLC through `ta.highest/lowest(·, H)`; tercile (M09); session bucket (M12) | p^cal (OE50, §5.4); p^disp; gate state per (outcome, H, source) and the type tag K3/K4 (§5.5); the interval; the DRIFT flag; scorecards | pending queue ≤ 14·(⌈H/S_p⌉ + 1); resolved rings ≤ 84,000; block sums ≤ 100; OE50 sums | M09, M12, M17 |
| 18 | Directional | best targets and race prior (M17); race type and value (M21); row states (M13); s_str (M03); trend (M08); own state [t−1] | draw state B_t ∈ {BUY-SIDE, SELL-SIDE, NEUTRAL} (§6.4); directional score D_draw = 2·P↑ − 1 (typed); A_c toward the draw side (§6.5); structural bias (context, weight 0) | B state, dwell | M03, M08, M13, M17, M21 |
| 19 | Setup | events of M03, M06, M07, M12, M17 | recognised setup tags (context only, never BUY/SELL) [E16 D.2]; caution code "retest entries were worse than random on BTC 1h" [L179] | last-tag ring | M03, M06, M07, M12, M17 |
| 20 | Forecast | C, A (M02); g (M09); INTEGRITY_IN_H (M01); Q_reg (M16) | U3 cone quantiles at the anchors; n_eff; cone status {NORMAL, PROVISIONAL, NONE, U0-FALLBACK}; M_{H,g} = median abs(z_H); F̂_H; live coverage ĉ (overall and per tercile); FQS (K1); the flat Expected Path (§7) | 24 residual rings (8 anchors × 3 terciles, ≤ 33·H each); 3 sorted mirrors for k = H; coverage ring | M01, M02, M09, M16 |
| 22 | Risk Assessment | TV, A, mintick (M02); cost inputs and presets; best targets per side (M17); stop candidates I± (M03/M04); THIN_WINDOW and breaks (M12); events (M14); M_{H,g} (M20) | c; CRR±, CRR′± (§6.6); CMR; RR_net; BE_net; drag; break cost g_R; tradeability state per side ∈ {INCOMPLETE, POOR, MARGINAL, OK} with its reason; L_real | none (pure function of inputs) | M02, M03, M04, M12, M14, M17, M20 |
| 23 | Signal | M01, M16, M17, M18, M20, M21, M22; mode; own state [t−1] | qualified state Q±; marker events; NEUTRAL with reason codes; the active scenario record (s, T, I, t0, status); gates passed (K1, categorical); marker ledger O7/O4 and placebo ledger (R) (§7.7) | active record; cooldowns; fired-level set; ledger rings ≤ 2 × 300 | M01, M16, M17, M18, M20, M21, M22 |
| 24 | Alert | M06, M17, M20, M23 | `alert()` with `alert.freq_once_per_bar_close`, inside `barstate.isconfirmed`; the `alertcondition` set [L213-214] | dedup keys | M06, M17, M20, M23 |
| 25 | Visual | all typed outputs via M15 `fmt()` | marker labels; one path; cone; minimal DOL label; Classic preset (§8.3); tables | drawing pools (§2.4) | M07, M13, M15, M17, M18, M20, M21, M22, M23 |
| 26 | Debug and Diagnostics | everything | Debug dashboard (gate clauses, scorecards, reason codes, verdicts); data-window plots | none | all |

### 2.3 Bar pipeline (topological order) and execution phases

**Order on a confirmed bar** (numbering ≠ order):

M02 → M01 → M12 → M09 → M10 → M03 → M07 → M13 → M04 → M05 → M06 → M14 → M08 → M11 → M15 → M16 → M17 → M21 → M18 → M19 → M20 → M22 → M23 → M24 → M25 → M26.

This is a valid topological order: every same-bar dependency in §2.2 points to an earlier module. The only edges against the order are the lagged ones (M04 ← M06[t−1], plus self-edges).

**Phase A (every bar, global scope).** Every history-dependent built-in is called here, so none is called conditionally (CW10003; E14 E.4):
- `ta.atr(14)`, `ta.rma(tr, 100)`, `ta.percentrank(·, 500)`;
- `ta.highest(high, H)`, `ta.lowest(low, H)`;
- pivots;
- all `request.security` calls.

**Phase B (`if barstate.isconfirmed`).** Module updates run in the order above. This is the only place state changes.

**Phase C (`if barstate.islast`).** M25 and M26 render from the last confirmed state.
- On realtime ticks only Phase C reruns.
- An optional "live" readout is labelled "live (unconfirmed)" and never feeds state, gates or alerts [L224].

### 2.4 Resource budget (design targets, to be re-counted in Phase 5)

| Resource | Budget | Items |
|---|---|---|
| Unique requests | ≤ 8 of 40 | D tuple (PDH/PDL + D structure row); W (PWH/PWL); M (PMH/PML); 4H row (+ HTF FVG merged into the same tuple when tfH = 4H); 1H row; plus 3 OPTIONAL: reference symbol, lower-TF session fallback, profile feed. Default: 5 (counted in the sketch below) |
| Tuple elements | ≤ 90 of 127 | 3 structure rows × 14 = 42; levels 6; FVG 5; optional reference 6 |
| Labels | `max_labels_count` 500 | markers FIFO ≤ 50; DOL label 1; reason labels ≤ 10; ghost trail OFF |
| Boxes / lines | 500 / 500 | Classic zone 1 + glow 3; iFVG ≤ 20; tether 1; session lines (OFF) |
| Polylines | `max_polylines_count` 4 | path 1, cone 1 (closed) |
| Tables | ≤ 2 | Classic bias table (OFF by default); Debug |
| Plots | ≤ 40 | typed data-window exports |
| Arrays | each ≤ 100,000 | resolved-probe ring ≤ 84,000 (§5.4); cone rings ≤ 3,960 each (H = 120) |

---

## Part 3 · Feature registry, missing data, normalisation, group scores, typed numbers

### 3.1 Data-quality states (spec §22.3)

Every feature value carries `dq ∈ {OK, NEUTRAL, MISSING, WARMUP, INVALID, UNAVAILABLE}`:

| State | Meaning | Example |
|---|---|---|
| OK | valid observation | A_t on a normal bar |
| NEUTRAL | valid observation with no directional or level content | structure state 0; no event inside the window |
| MISSING | input absent on this bar | `request.security` returns na; volume na |
| WARMUP | insufficient history | bar_index < 513 for pct; fewer than 100 bars for Ā; a cone tercile with n_eff < 10 |
| INVALID | input present but outside its validity domain | A ≤ 0; non-standard chart type; HTF ≤ chart TF; a GAP/HOLE inside the window used |
| UNAVAILABLE | external data not supplied | no cost model for the symbol; empty event list; no reference symbol; no open interest |

**Propagation rules:**
- **R1.** No consumer maps a non-OK, non-NEUTRAL value to 0 or to a score. Unavailable information is never negative evidence [spec §22.3].
- **R2.** A gate whose required input is not OK evaluates to NOT-PASSED with that input's reason. A display shows "n/a: <reason>" and never a number.
- **R3.** All directional weights are zero (§3.4), so a missing feature can never shift direction.
- **R4.** Level terms fall back explicitly. If lvr is WARMUP, the reach prior falls back from θ to p₀ (§5.2), and the type tag records the source.
- **R5.** A source switch withdraws K4. The gate is scoped to one source (§5.5), so a fallback on the current bar shows K3 for that bar.
- **R6.** No `na` is replaced by a value that creates confidence. The one tested imputation is kept but quarantined: E4's deseasonaliser fills a slot ratio of 1.0 while that slot has fewer than 5 occurrences. pct_ds therefore stays WARMUP until every slot used in the last 500 bars has ≥ 20 sessions of history.

### 3.2 The feature registry (spec §22; 14 attributes; evidence-supported features only)

The registry holds only features that are CORE or needed for a permission gate or a mandated display [L decisions]. Excluded features are listed once in §3.3 rather than registered. Column key:
- **Cat** = category / group;
- **Win/WU** = lookback / warm-up;
- **Dir** = directional interpretation and weight;
- **Rel** = reliability (evidence level and R10 status);
- **Corr** = correlation with other features;
- **Val** = validation status.

| ID | Name | Cat | Formula | Inputs | Win / WU | Type, unit | Normalisation | Validity | Missing-data behaviour | Dir (weight) | Rel | Corr | Val |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F01 | True range TR_t | VOL | max(hi − lo, abs(hi − C_{t−1}), abs(lo − C_{t−1})) | OHLC | 1 / 2 bars | float, price | none (raw input to A) | chart TF | first bar: hi − lo | none (0) | L2, — | defines A | definitional |
| F02 | A_t = ATR14 | VOL | Wilder RMA(14) of TR | F01 | 14 / 14 | float, price | the unit for all distances | A > 0 | WARMUP for < 14 bars; INVALID if ≤ 0 | none (0) | L2, VC | ρ high with Ā | the unit of every tested coefficient [L7] |
| F03 | Ā_t = ATR100 | VOL | Wilder RMA(100) of TR | F01 | 100 / 100 | float, price | — | Ā > 0 | WARMUP < 100 bars | none (0) | L2, VC | — | [L8] |
| F04 | lvr_t | VOL | ln(A_t/Ā_t) | F02, F03 | 100 / 100 | float, log-ratio | bounded in practice (≈ ±1) | both valid | WARMUP → reach prior falls back to p₀ (R4) | none for direction; **level term β3** | L2, VC (CME 1h weight provisional) | monotone-related to F07 (both short-vs-long volatility); never in the same model | E3 B.6 (ΔBrier +57.8 / +31.2 ×1e-4) [L148] |
| F05 | d_i, distance to level i | LIQ | abs(P_i − C_t)/A_t | F02, level price | 0 / 14 | float, ATR | ATR units; clamped to [0.25, 6] in the model | candidates 0.25 ≤ d ≤ 6 | outside the domain: not a candidate | **none for direction**; the rank driver | L2, VC | — | E3, E15, E17 (BSS 0.08-0.26) [L147] |
| F06 | Level registry entry | LIQ | §4.6 record | M03, M07, M12, M13 | source-specific | record | price on the tick grid | Active and not in origin lockout | a source na → no insert | none (0); type is a reason code | L3, VC | merged duplicates (0.10·A) | E6 Part D [L52-56] |
| F07 | pct_raw_t and tercile g_t | VOL | percentrank(A/C, 500); g = 0 if < 33.33, 1 if < 66.67, else 2 | F02, C | 500 / 513 | float 0-100; int | rolling percentile | bar ≥ 513 | WARMUP → cone U0 fallback | none (0); conditions the cone | L2, VC | F04, F08 | E1 §8 (tercile spread 13-27 → 1-6 pp) [L192] |
| F08 | pct_ds_t | VOL | percentrank(RMA14(TR_t / mean_{20 sessions}(TR at the same 30-min slot; 60-min on 1h)), 500); slot in the exchange zone; mean needs ≥ 5 occurrences, else ratio 1.0 [E4 code `tod_deseason_atr`] | F01, slot | 20 sessions + 500 / see R6 | float 0-100 | deseasonalised rolling percentile | charts ≤ 1h (above 1h use percentrank(A, 500)) | WARMUP until slots are warm (R6) | none (0); feeds Hys-B | L2, VC | F07 | E4 §6.1 + R10 T1 [L97] |
| F09 | Hys-B regime state | VOL | §6.1 state machine on F08 | F08 | dwell 10 | enum | — | F08 OK | WARMUP state | none (0); permission G3 | L4, VC (E4) / P (E14) | — | E4 R1, P4 parity [L97] |
| F10 | SHOCK flag and bars since shock | VOL | TR_t ≥ 3·A_{t−1} | F01, F02 | 1 | bool, int | ATR multiple | A valid | WARMUP | none (0); permission G3 | L3, P | — | E17 B3 (descriptive) [L101] |
| F11 | Realised forward move z_{s,k} | VOL / forecast | (C_{s+k} − C_s)/A_s, stored at t = s + k | C, F02, F07 | 33·H per tercile | float, ATR | ATR at the origin | A_s valid, g_s valid, no GAP/HOLE in (s, s + k] | skipped (not appended) | none (0) | L2, VC / P | — | E1 §11.4; E17 B4 [L192] |
| F12 | Structural stop I± | STR / LIQ | nearest Active confirmed swing pool on the opposite side with b = d(I) ∈ [0.25, 8] (markers need b ≥ 0.5) [E17 A3; A12 §3.14] | M03, M04 | pivot p = 5 | price | ATR distance b | exists in range | none → tradeability INCOMPLETE (no stop) | none (0) | L3, VC | — | E12 B2 (median stop 1.7-2.3 A) [L208] |
| F13 | Round-trip cost c | RISK | c_ticks = s_RT·m + 2·ε·m + 2·F/TV; c = c_ticks·mintick (futures); c = C·(bp/10⁴) for percent-fee symbols | inputs, presets, M12 | — | float, price | ticks → price | preset or Manual | UNAVAILABLE → INCOMPLETE (never 0) | none (0) | L1/L2, VC | — | E12 C3 [L203] |
| F14 | CRR± and CRR′± | RISK | §6.6 | F12, F13, M12, M14 | — | float, R | R units (S) | S > 0 | INCOMPLETE | none (0); permission G4 | L2, VC | ρ(TQ, CRR) +0.56 to +0.82 (TQ excluded) | E12 B3, C1-C2 [L204] |
| F15 | Event-window state | INT | the bar interval overlaps [e − pre, e + post) by tier (E12 C5 table) | text input | — | enum | America/New_York | the list parses | EMPTY/STALE → "event risk unknown" | none (0); permission G4 | L1, VC | — | E12 C5 [L145] |
| F16 | Scheduled break in horizon | SES | daily halt / weekend / holiday within (t, t + H·Δ] | M12 calendar | — | enum + count | — | known session template | unknown template → gap risk INCOMPLETE | none (0); feeds g_R | L1, VC | — | E12 C5 [L209] |
| F17 | HTF row state s_k, quality q_k | HTF | close-rule structure state of the HTF row from `[1]` + `lookahead_on` | M13 | biasLen 3 | int, {0, 1} | — | HTF > chart TF | q_k = 0 (warm-up, na, stale, HTF ≤ chart TF) | **0 (λ = 0)**; BALANCED abstention only | L4, P | ρ priors 0.22 / 0.31 / 0.06 | E11 §9.2 [L132-134] |
| F18 | Data-quality state dq | DQ | §3.1 | M01 | 120-bar ring | enum | — | — | — | none (0); permission G0 | L1/L2 | — | design rule [L11] |
| F19 | Volume trust wV | VLM | E10 G1 rule (L Part 3.10) | volume, syminfo | 100 | float 0-1 | — | — | wV = 0 → volume readouts hidden | none (0) | L2, P | — | E10 G1 [L12] |
| F20 | Structure state s_str | STR | close-rule state (E7 §E) | M03 | p = 5 | int | — | pivots confirmed | 0 before the first break (NEUTRAL) | **0** (context: "structure state, not a forecast") | L4, VC | 20-bar hit 2.1-3.7 pp *below* the drift baseline | E7 Q6 [L25] |
| F21 | Trend state | TRD | ER20 hysteresis | C | 20 / 25 | enum | — | — | WARMUP | **0** | L4, VC | 22 trend/momentum features ≈ 2.6 dimensions | E9 D1; E4 R5 [L91, L93] |
| F22 | Session slot and THIN_WINDOW | SES | 30-minute slot in the home zone; CME 16:00-18:00 ET | `time` | — | int, bool | — | session template known | approximate-membership flag | none (0); cost multiplier m | L1, VC | — | E8 D.2; E12 C3 [L122] |
| F23 | (OPTIONAL-OFF) clock factor | SES | Σ_{k=1..H} P(slot(t + k)) / (H·mean P) | M09 | 20 sessions | float | ratio | intraday, ≤ 1h | WARMUP | 0 (no frozen coefficient) | L2, VC/P | collinear with ln d (r ≈ −0.9 for hz, E15) | E3 B.6; E15 D3.3 "not deployable" [L125] |
| F24 | (OPTIONAL-OFF) sister-swept age | INT | E11 §9.4 | reference request | 47 | int | — | q_ref = 1 | q_ref = 0 → contribution exactly 0 | 0 for direction; level +0.05 logit when ON | L4, P | — | E11 C2 [L142] |

### 3.2a Normalisation rules (spec §22.1)

| Quantity | Normalisation | Why | Never |
|---|---|---|---|
| Any price distance (levels, stops, targets, moves, cone residuals) | divide by A_t, the chart-TF ATR14 at the decision bar (cone: A_s at the origin) | ATR keeps exceedance at 7.8-12.3% across 34 roots, against a % threshold that keeps 21% of roots in band [KB 23 K4-T1; L6]; every tested coefficient is in this unit [L7] | fixed points or ticks; percentages of price; mixing ATR14 distances with blended-unit coefficients [C-22] |
| Costs | ticks → price via `mintick` and TV; percent-fee symbols in bp of price; then a ratio to the stop (CRR) or to the expected move (CMR) | the gate is a dimensionless drag in R [E12 C1] | raw dollars beside ATR quantities |
| Volatility state | rolling percentile over 500 bars (deseasonalised on ≤ 1h) | scale-free; persistent; Pine-parity tested [E4; E14 P4] | raw ATR thresholds; Bollinger bandwidth [L99] |
| Regime level term | log-ratio lvr = ln(A/Ā) | the form E3/E15 fitted | the label instead of the continuous value |
| Probabilities | logit inside models; clamp [0.01, 0.99] on display | additive level shifts and binned slopes are well defined on this scale | averaging probabilities with scores |
| Ranks | ECDF percentile in a bounded reference ring | K2 by definition | a rank formatted as "%" |
| Time | the bar's slot in the exchange's IANA zone; event times in America/New_York via `timestamp(zone, …)` | DST-safe [E8 VC; E12 C5] | the chart's or the user's local time [SPEC_RECONCILIATION §2, spec §14] |

There is no weighted equation that mixes units: the only weighted sum in the spine is the reach logit η (§5.1), and its inputs are ln d (ATR) and lvr (a log-ratio), both dimensionless.

### 3.3 Not registered (zero weight or excluded; computed only where a display or reason code needs them)

These come from the ledger's Part 3.11 zero-weight list:
- BOS/CHoCH, MSS, displacement, premium/discount and range breaks (labels and geometry only);
- sweep subtypes and `liqEvt`;
- level type and hierarchy; age, freshness, touches, stack, confluence and prior sweeps;
- every MA, oscillator, divergence and learned momentum weight;
- volume as a filter, VWAP features, profile path costs, delta and CVD;
- lead-lag, correlation and SMT;
- all 20 setups and the 7 abstention filters;
- ML models; TQ; the v2 pillars, the D vector, `f_calMult`, `f_raceAdj`, σ50 and drift `potMu`.

None of them has a registry row with a non-zero weight. Where one is displayed, M15 tags it CONTEXT-ONLY with its evidence citation.

### 3.4 Group scores (spec §22.2) with the evidence-mandated weights

The spec asks for group scores before the final decision. The honest implementation keeps the ten groups as the registry's grouping and redundancy control. Their **directional weights are all zero**, so the weighted directional composite is identically zero and is not computed. The groups' real roles are level terms in the reach model, permissions, or display.

| Group j | One representative per independent dimension | Directional weight w_j | Level role (reach logit) | Permission role | Evidence |
|---|---|---|---|---|---|
| STRUCTURE | s_str (F20); protected levels (F12) | **0** | none | invalidation geometry I; Classic table display | E7: 0/10 follow-through tests, state below the drift baseline; E15 contributes on 0-1 of 12 datasets |
| LIQUIDITY | d (F05), the registry (F06) | **0** (destination ≠ direction [E3 H1b: 49.4-53.0%]) | **backbone**: β1·ln d + β2·(ln d)² | G1 map; the race | E3 BSS +14.5-17.3%; E17 T2 |
| TREND | ER20 state (F21) | **0** | none | none | E9 0/38; E4 R5 |
| MOMENTUM | none (folded into TREND: 2.6 effective dimensions) | **0** | none | none | E9 B2-B7 (10 votes ≈ 1.9-2.0 effective) |
| VOLATILITY | lvr (F04); pct/tercile (F07); Hys-B (F09); SHOCK (F10) | **0** | **β3·lvr** | G3 | E3 B.6; E4; E1 §8 |
| VOLUME | wV (F19), RVOL, THIN | **0** | none | gates volume readouts only | E10 (all Q1-Q4 null) |
| AUCTION | (OPTIONAL-OFF) VA/POC | **0** | none | none | E10 Q3 |
| HTF | s_k, q_k (F17); A_c | **0** (λ = 0) | none | BALANCED abstention at A_c = −1 (product choice) | E11 §9.2 (P) |
| SESSION | slot, THIN_WINDOW (F22); breaks (F16); open window | **0** | clock OFF (F23); session-CITL gate clause (§5.5 clause e′) | G4 (cost multiplier m, break cost) | E3 B.6 + R10; E8 (VC); E12 C3/C5 |
| INTERMARKET | events (F15); sister-swept (F24, OFF) | **0** | +0.05·f_sisW·q_ref (OFF) | G4 events | E11 C2 (P); E12 C5 |

- **Group readouts** (Debug only), typed K1 or categorical. G_STR = s_str ∈ {−1, 0, +1}; G_VOL = pct_ds and the Hys-B state; G_HTF = (A_c, n_eff rows ≈ 2 of 3); and so on. Each carries its dq and the sentence "weight 0: no out-of-sample directional value (evidence)".
- **Redundancy control** [spec §22.2; prohibition 15]:
  - at most one representative per measured dimension;
  - correlated families (E9: dist20 ~ RSI 0.98, slope50 ~ MACD 0.98) are never registered side by side;
  - the cone tercile (F07) and lvr (F04) both describe short-vs-long volatility, so they sit in different modules with different validated roles and are never summed.

### 3.5 The typed-number system (APEX ∞ §17; L Part 0.2; A13 §3.1)

Every displayed number goes through one formatter, `fmt(x, τ, λ, meta)`. It takes a type τ ∈ {K1, K2, K3, K4, R} and an evidence level λ ∈ {L1, …, L4}. L5 is never displayed as fact. The grammar:

| Type | Meaning | Format (Clean / Detailed) | Allowed signs and words | Example |
|---|---|---|---|---|
| K1 | heuristic or feature score | integer 0-100 + "score", or categorical "a/b" | no "%"; never "probability" or "chance" | "Forecast quality 72 (score)"; "gates 5/6" |
| K2 | rank | "Draw Score n" (a percentile rank, §6.2) or "rank r of N" | no "%"; tooltip "rank, not a probability" | "Draw Score 74" |
| K3 | uncalibrated or research-calibrated model estimate | Detailed/Debug only: "model est. ≈0.62" (a **decimal, never %**) + source | "model", "estimate", "not calibrated on this chart" | "reach ≤ 60 bars: model est. ≈0.62 (prior: CME index 5m table; not yet calibrated here)" |
| K4 | calibrated probability (this chart's gate passed for this outcome, H and source) | "62% ±5" + "(calibrated here · O1 · H 60 · n_eff 412/538)" | "%" allowed | Classic label line 2: "PoT(60): 62% ±5" |
| R | realised rate | "51% [40-62] · n_eff 80" + baseline | "%" allowed with an interval and n | "range check: 77% inside the 80% band (last 25 horizons)" |

- **Transitions.** K3 → K4 only through the gate (§5.5) for the same (O-ID, H, source). K4 → K3 when the gate's off-hysteresis fires or the source changes. K1 and K2 never become K4.
- **Lint (red-team test).** Every "%" character in the script's strings must come from `fmt(·, K4 | R, …)`. There is also a forbidden-word grep: "accuracy", "win rate", "edge" (outside an R verdict), "high probability", "smart money", "institutional", "manipulation", "stop hunt", "absorption", "inducement" as intent [L223].
- **Evidence-level tag.** Every output carries λ (table below) in its tooltip, e.g. "[L4 · model-derived]".

| Output | τ | λ |
|---|---|---|
| Level price, session high/low, PDH/PDL | — | L1 |
| d in ATR, CRR, cone width, lvr | — | L2 |
| Sweep, reclaim, FVG, BOS-by-close (with confirmation time) | — | L3 |
| Draw Score | K2 | L4 |
| Reach estimate | K3 / K4 | L4 |
| Race "which side first" | K3 / K4 | L4 |
| Draw state, regime label, marker state | categorical | L4 |
| FQS | K1 | L4 |
| Cone coverage, marker record, scenario record | R | L2 (realised) |
| Zero-edge cost drag | — | L2 (arithmetic) |

---

## Part 4 · Units, symbols and the candidate data model

### 4.1 Symbols

- t: the last confirmed bar (decision bar). C_t, O_t, hi_t, lo_t: OHLC. Δ: bar duration.
- TR_t, A_t = ATR14 (Wilder RMA 14), Ā_t = ATR100, lvr_t = ln(A_t/Ā_t). Tick grid: `syminfo.mintick`.
- H ∈ 𝓗 = {5, 10, 20, 40, 60, 80, 100, 120}: the forecast horizon in chart bars.
  - The user input offers 20-120 with default 60 [spec §23.1; C-11]. Custom adds 5 and 10.
  - Every H uses its own tables (P3).
- σ ∈ {+1 (buy-side, above), −1 (sell-side, below)}: the side of a level. s: the side of a marker.
- **Asset class 𝒞**, from `syminfo`:
  - EQIDX: futures root ∈ {ES, MES, NQ, MNQ, YM, MYM, RTY, M2K};
  - ENERGY: {CL, MCL};
  - METALS: {GC, MGC, SI};
  - CRYPTO: type crypto;
  - OTHER: forex, stock, fund, index, cfd, unknown.
- **TF group 𝒢:**
  - G1 for ≤ 2m;
  - G5 for 3-10m;
  - G15 for 11-30m;
  - G60 for 31m-4h;
  - GHTF for > 4h (no shipped table: fallback prior only).
- g_t ∈ {0, 1, 2}: the cone volatility tercile (F07).

### 4.2 Outcome registry (the only events any probability may refer to) [A13 §3.2; E17 A4]

| ID | Event, decided at the close of t | Resolution | Hit rule | Who uses it |
|---|---|---|---|---|
| O1 | the selected target T is reached within H | at t + H (cohort-delayed, §5.3) | strict trade-through: hi > T (BSL), lo < T (SSL); exact equality is not a hit [E3 A.0] | Classic label (K3/K4) |
| O5 | every probed candidate is reached within H | at t + H | as O1 | the gate and OE50 (§5) |
| O2a | the up target is touched before the down target, given decided within H | at the first barrier or t + H | symmetric strict trade-through: hi > T↑ vs lo < T↓; a bar that trades through both is a tie, excluded from "decided" and counted (0.6-1.7% of trials [A13 §3.2]) | draw state (§6.4), marker race P_s (the marker's *record* uses O7) |
| O2b | the unconditional triple (up first, down first, neither) | as O2a | as O2a | Debug only (needs its own calibration [A13 §3.20]) |
| O6 | the close at t + k lies inside [q10, q90] | at t + k | — | cone self-check (§7.4) |
| O7 | the marker as a trade (net R after costs) | at the target, the stop or t + H | enter at O_{t+1} (BALANCED: O_{t+2}); stop at I by touch (gap-through fills at the open); target needs a 1-tick trade-through (gap fills at the open); same bar → stop; time exit at C_{t+H}; cost c charged once [E17 A4 T6] | marker record (R) |
| O4 | the scenario side is right at H | at t + H | s·(C_{t+H} − C_t) > ε, ε = max(1 tick, 0.01·A_t); ties excluded and counted | scenario record (R), vs the drift baseline [A12 §3.17] |

### 4.3 Candidate data model (M04 `Level`, extending v2 `type Level` lines 334-367) [spec §7.2; L52]

The record holds:
- `id`, `src` (swing p5 / internal p3 / PD / PW / PM / session / FVG bound / EQ cluster / range edge), `side σ`, `price` (tick grid), `top/bottom` for arrays;
- `bornBar` and `confirmBar` (the knowable-at bar: pivot i + p, session end bar, HTF `[1]`);
- `ageBars`, `touches`, `clusterId`;
- `dAtr` and `dTicks` at t;
- `htfTier` (reason code), `sweepCount`;
- `state` (14-state, M06), `invalidBar`, `expiryReason` (resource rule only).

The model reads only `price`, `side`, `state` and `dAtr`. Every other field is bookkeeping or a reason code (weight 0).

---

## Part 5 · The target-reach surface and its calibration (K3 → K4)

### 5.1 The model family (HEUR2-type, frozen offline) [E3 B.7; E15 D3.1; E17 L3]

For candidate i with distance d_i (F05) at bar t, for horizon H, asset class 𝒞 and TF group 𝒢:

```
d̃_i      = clamp(d_i, 0.25, 6)
η_i      = β0 + β1·ln d̃_i + β2·(ln d̃_i)² + β3·lvr_t            (side term fixed at 0 [C-03])
p^θ_i    = 1 / (1 + exp(−η_i))                                  θ = (β0, β1, β2, β3)[𝒞, 𝒢, H]
```

- **Domain and monotonicity.** dη/d(ln d) = β1 + 2·β2·ln d. With the published H = 60 values, the curve turns at d* = exp(−β1/(2β2)) = 0.14 ATR (1h-like) and 0.05 ATR (5m-like). It is therefore strictly decreasing on the whole candidate domain [0.25, 6] (computed here). Phase 5 must assert d* < 0.25 for every exported θ, else it rejects the export.
- **Published values** (E3 B.7, pooled in-sample fits whose OOS skill was checked; H = 60; d in chart ATR14):

  | Group | β0 | β1 | β2 | β3 (lvr) | side (set 0) | values at d = 0.5 / 1 / 2 / 4 (lvr 0) | at lvr +0.3 |
  |---|---|---|---|---|---|---|---|
  | 1h-like (≈ 78% BTC rows) | +1.494 | −1.019 | −0.259 | −1.341 | +0.110 → 0 | 0.889 / 0.817 / 0.660 / 0.397 | 0.842 / 0.749 / 0.565 / 0.306 |
  | 5m-like | +1.548 | −1.053 | −0.174 | −0.573 | −0.007 → 0 | 0.900 / 0.825 / 0.676 / 0.439 | 0.883 / 0.798 / 0.637 / 0.397 |

  The values were recomputed here from the coefficients and match E3's illustrative table.

- **Cell status.** Each (𝒞, 𝒢, H) cell is one of:
  - **VALIDATED:** exported and passed the acceptance gate below.
  - **RESEARCH:** coefficients exist but transfer was not shown, e.g. the 1h-like curve on CME 1h, which E3 B.7 leave-one-out shows under-predicting by 6.6-10.5 pp.
  - **NONE.**

  **Today the only RESEARCH-quality cell close to VALIDATED** is 5m-like × EQIDX/ENERGY × H = 60. Its leave-one-out level was within ±4.3 pp on 6 of 6 held-out instruments (ECE 0.02-0.05) [E3 B.7]. **No cell is VALIDATED yet.** Every chart therefore starts on the fallback prior (§5.2) until Phase 5 exports pass.
- **Export protocol** (Phase 5, offline, frozen and hashed; a fitted heuristic, not ML [E15 D2]):
  1. **Data.** Per 𝒞 × 𝒢: all repaired data-lab series of that class with a fit cutoff T_fit. The fresh period is after T_fit (CME after 2026-04-15; BTC after 2025-01-07, as E15 D3.3 proposes).
  2. **Rows.** Strict trade-through within H from the close of t, for untaken swing/session/PD/PW pools and FVG bounds at 0.25-6 ATR (the E3 candidate set), at every H ∈ 𝓗 (E17 L3 form).
  3. **Fit.** Logistic MLE with date-clustered SEs. The side term is not estimated.
  4. **Acceptance to VALIDATED, all of:**
     - on leave-one-instrument-out **and** on the fresh period: |CITL| ≤ 0.03, slope ∈ [0.8, 1.2], ECE ≤ 0.05 (E17 A7 "calibrated");
     - per instrument: |CITL| ≤ 0.05;
     - BSS vs climatology > 0 with a block CI excluding 0;
     - d* < 0.25.
  5. **Output.** A constant table `θ[𝒞][𝒢][H]` with a status code, written into M21's constant block, with the SHA-256 of the data and code recorded in `APEX_CHANGELOG.md`.
- **Never:** rescale a curve to another H by √H (E17 B2); reuse the 1h BTC-dominated curve for CME without the acceptance gate; show the raw analytic PoT with σ50 and drift (slope 0.51-0.73) [L161].

### 5.2 The prior hierarchy (one K3 producer per outcome) [E4 §6.3; deviation D-4]

```
p^prior_i = p^θ_i                                     if θ[𝒞, 𝒢, H] is VALIDATED and lvr_t is OK
          = p₀(d_i, H) = 2·Φ(−d_i / (0.625·√H))       otherwise (d in ATR14)
```

- **p₀ is the zero-drift reflection formula** with a per-bar sd of A/1.6 [E4 R4]. It is within 1-6 pp of the truth before learning [E4 §5.4]. Its known biases:
  - it over-predicts by +4-6 pp at H ≤ 20 [E17 T2 L1];
  - it under-predicts by 2-3× beyond 3.5 ATR at H = 20 on demo levels [E14 P3].

  OE50 (§5.4) exists to repair exactly these biases. p₀ is regime-blind (no lvr), and its K3 tooltip says so: "regime-blind prior".
- **Values of p₀** (computed here), at d = 0.5 / 1 / 2 / 4:

  | H | p₀ |
  |---|---|
  | 20 | 0.858 / 0.721 / 0.474 / 0.152 |
  | 60 | 0.918 / 0.836 / 0.680 / 0.409 |
  | 120 | 0.942 / 0.884 / 0.770 / 0.559 |

- **The per-chart empirical survival surface** (v2 `f_bump/f_surv/f_empPoT`, lines 1387-1424) is **not** a second K3 producer. It is OPTIONAL-OFF in Debug as a cross-check (D-4).

### 5.3 Probe design and cohort-delayed resolution (M17 → M21) [E4 §6.3-6.4; A13 §3.5]

- **Stride.** S_p = max(1, round(H/12)), giving 5 bars at H = 60 and 10 at H = 120.
- **Issue.** On confirmed bars with (bar_index mod S_p = 0), M17 issues for each side σ and each distance bucket b (§5.4) **at most one probe**: the nearest Active candidate in bucket b on side σ. That is at most 14 probes per issue bar.
- **Probe record.** Each probe freezes (σ, b, level id, price P, d, p^prior, p^disp, issue bar, tercile g, session bucket, source tag, role).
  - role 1 = it is that side's selected best target (§6.2); role 0 otherwise.
  - The selected target is always the nearest candidate in the lowest occupied bucket, so it is always among the probes, and clause (f) can read the role-1 subset.
- **Resolution (cohort-delayed).** Every probe resolves at exactly t_i + H, even after an early hit [E4 BB50c].
  - y_i = 1{ta.highest(high, H) at t_i + H > P_i} for σ = +1; y_i = 1{ta.lowest(low, H) at t_i + H < P_i} for σ = −1.
  - Because the max/min over (t_i, t_i + H] equals `ta.highest(high, H)` on bar t_i + H, resolution costs O(1) per probe and needs no per-bar tracking.
- **Queue bound.** Pending probes ≤ 14·(⌈H/S_p⌉ + 1) = 182 at H = 60 (P3's bound was 2(H + 1) = 42 for 2 probes per bar [E14 P3]).
- **Race probes (O2a).** At each issue bar where both sides have a best target, freeze (a↑, a↓, P↑^prior, source). They resolve at the first barrier or at t_i + H, and are counted as decided or undecided.

### 5.4 The on-chart level learner OE50 (M21) [E4 §5.4, §6.3; L165]

Distance buckets b = 1..7 with edges {0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6} ATR. These are E4's edges with the first edge moved from 0.30 to 0.25 to cover the E3 candidate domain (a negligible deviation, D-17). Over the sliding window 𝒲 (below), for each bucket and each source:

```
n_b = #resolved probes in bucket b,   K_b = Σ y_i,   E_b = Σ p^prior_i
shift_b = (K_b − E_b) / (m + n_b),    m = 50
p^cal_i = clamp(p^prior_i + shift_{b(i)}, 0.01, 0.99)
```

- **Monotone projection** (untested design detail, D-15). Evaluate p^cal at the 7 bucket midpoints, apply a 7-point pool-adjacent-violators step so the values are non-increasing in d, and re-derive the shifts.
  - This is a structural constraint ("farther is never more reachable"), not an isotonic *recalibration*: no map from p to y is fitted.
  - Without it, a display could show the rank-1 target with a lower % than the rank-2 target on the same side.
- **When OE50 is ON** [E4 §6.3]:
  - always for cells using p₀;
  - for VALIDATED θ cells **only after the drift audit fires**, because on CME with a good prior the shift costs +0.3-1.3% log loss [E4 R4 #4].
- **Drift audit** (on prior-only residuals, computed whether or not OE50 is displayed):
  - S₀ = Σ(y_i − p^prior_i) over 𝒲.
  - It **fires** when the anytime confidence sequence of §5.5 on S₀ excludes 0.
  - It **clears** when abs(S₀/n) < 0.01 (a product parameter, flagged).
- **Sliding window 𝒲.** Resolved probes with resolution bar in (t − W_cal, t]:
  - W_cal = min(10,000 bars, 6,000·S_p bars) (input 3,000-20,000);
  - record capacity 84,000 (≤ 14 × 6,000) < the 100,000-element limit.
  - Reason: E14 E.3 showed cumulative counts never converge across chart start points (0% agreement). With a bounded window, two users with ≥ W_cal + H + 513 bars loaded see identical p^cal and identical gate states (P9).
  - On shorter charts the window is all available bars, and the tooltip prints n.
- **Excluded learners** [E4 R4 #2; L166-168]: online isotonic and 10-bin recalibration (worse than their prior in 48/48 comparisons), Beta, temperature, SGD, naive-Bayes lifts, `f_calMult`, `f_raceAdj`.

### 5.5 The probability-label gate (K3 → K4) [C-04; A13 §3.17-3.18; E4 §6.4 + R10]

**Scope.** One gate per (O-ID ∈ {O1/O5 touch, O2a race}, H, source ∈ {θ, θ + OE50, p₀ + OE50}), evaluated on confirmed bars over 𝒲, on the **frozen displayed values** p̂_i = p^disp_i at issue (uncapped).

**Statistics:**

```
n = #records,  k = Σ y_i,  S = Σ (y_i − p̂_i)
blocks keyed by issue bar, width W_blk = max(2H, min(max(4H, bars_per_day), W_cal/25)),  G = #closed blocks
E_g = Σ_{i∈g}(y_i − p̂_i),  N_g = #records in block g,  ē = S/n
V = G/(G−1) · Σ_g (E_g − N_g·ē)²,   deff = V / Σ_i p̂_i(1 − p̂_i)
u(v) = √((v + ρ)·ln((v + ρ)/(ρ·α²))),   ρ = 10,  α = 0.05   (normal-mixture confidence sequence, Howard et al. 2021 eq. 14 via A13 §3.17)
```

**K4 switches ON when all of these hold:**
- **(a) Sample.** k/deff ≥ 100 and (n − k)/deff ≥ 100; G ≥ 20; resolved span ≥ 1,000 bars; ≥ 500 distinct issue bars [A13 (a); E4 §6.4].
- **(b) Frozen.** The displayed number is the graded function: the bar-close value, uncapped.
- **(c) Calibration in the large, as an equivalence.** abs(S)/n + u(V)/n ≤ δ_on = 0.05.
- **(d) Weak calibration.** The slope b̂ ∈ [0.8, 1.25].
  - b̂ comes from a logistic fit of y on logit p̂, computed on 20 logit-bins of sufficient statistics (n, k, mean logit) every 50 bars, so the cost is O(20).
  - It is a point estimate, not anytime-valid [A13 R10].
- **(e) No proven volatility-state bias.** For the current tercile g_t: not (abs(CITL_g) − u(V_g)/n_g > δ_on) [A13 (e); E4 §6.2 conditional reliability].
- **(e′) No proven session bias** (intraday charts ≤ 1h, deviation D-5). For the current session bucket (Asia / London / NY by E8 home zones), not (abs(CITL_s) − u(V_s)/n_s > δ_on).
  - Reason: E3's only robust secondary effect is the 5m session term (ΔBrier +55.7e-4), and E8 shows a coarse clock leaves ±10 pp. A K4 label that is right on average but 10 pp wrong at the NY open would be dishonest.
- **(f) The selected targets are not proven miscalibrated.** Once N_sel/deff ≥ 30 for role-1 probes: not (abs(CITL_sel) − u(V_sel)/N_sel > δ_on) [A13 (f)].
- **(g) The displayed bucket has enough data.** n_b/deff ≥ 150 effective for the bucket of the displayed target [E4 §6.4]. The overall deff is used, a simplification that is flagged.
- **(h) ECE veto, adjusted for its noise floor** (deviation D-2). Over all resolved records in the last ≥ 1,000 bars, with 10 equal-frequency bins:
  ```
  ECE = Σ_k (n_k/n)·abs(ȳ_k − p̄_k)
  ECE_floor = Σ_k (n_k/n)·√(2/π)·√(deff·p̄_k(1 − p̄_k)/n_k)    (expected ECE of a perfectly calibrated forecast)
  veto if ECE − ECE_floor > 0.03
  ```
  A fixed 6 pp veto would reject a perfect forecast under grid-like probing. The floor is 7.6 pp at n = 1,000 with deff = 5 (computed here), consistent with E4 R10's grid-design medians of 5.5-8.7 pp.

**K4 switches OFF** (hysteresis, untested [A13]) when:
- (c) fails at δ_off = 0.06; or
- b̂ ∉ [0.75, 1.33]; or
- (a) fails (for example after a reload with fewer bars); or
- the source changes; or
- (e), (e′) or (h) fail.

**Interval next to a K4 number:** max(5 pp, 1.96·√(deff·p(1 − p)/n_b)). It is never narrower than the gate's certified in-the-large tolerance, and wider when the displayed bucket is thin [E4 §6.4; A13 §3.18].

**Other displays:**
- R rates need n_eff ≥ 30; verdict words also need G ≥ 20.
- A calibration readout ("calibrated: ECE x pp") needs ≥ 2,000 resolved records over ≥ 1,000 bars [E4 §6.4].
- A directional probability is **never** shown [A13 §3.21].

**What availability to expect** (arithmetic here, assuming a perfectly calibrated display, p(1 − p) ≈ 0.21). Clause (c) alone needs:
- n ≥ 790 resolved records at deff = 1;
- n ≥ 5,180 at deff = 5;
- n ≥ 8,950 at deff = 8.

With a true CITL of 2 pp it needs 2,400 / 15,650 / 26,950. With W_cal = 10,000 bars at H = 60 (S_p = 5), up to 2,000 issue bars × ≤ 14 probes are available. So K4 is reachable on long charts with a well-calibrated display, and a 2 pp bias keeps the label at "Draw Score" for a long time. That is intended: it is the gate doing its job. Atlas 13's exploratory availability was 100% of the last 1,000 bars on 1h streams and 43% on 5,000-bar 5m charts [A13 §3.18]. Phase 6 P1 measures the real number for this window design.

### 5.6 What the calibration engine never does

- It never re-ranks targets (P2).
- It never learns a direction or any feature lift [C-14].
- It never displays a % before K4.
- It never reuses an H's table or gate at another H.
- It never counts probes as independent.

---

## Part 6 · Draw Score, the draw side ("bias"), regime and tradeability

### 6.1 Regime engine (M16): E4 Hys-B, exactly as tested [E4 §6.1, code `e4lib.classify`; E14 P4; C-01]

- **Input:** π_t = pct_ds (F08) on charts ≤ 1h; π_t = percentrank(A, 500) on charts > 1h. The percentile excludes the current value (Pine `ta.percentrank`).
- **Parameters, Hys-B (default):** lo_in 15, lo_out 35, hi_in 85, hi_out 65, dwell D = 10. Hys-A (20/30, 80/70, D = 5) is offered as an input for 1h-like charts.
- **State machine** (st ∈ {C, N, E}; dw = the dwell counter; updated only on confirmed bars):

```
if st undefined:   st = C if π ≤ lo_in, E if π ≥ hi_in, else N;  dw = 0
elif dw < D:       dw += 1                                       (no transition is evaluated)
else:
   N: π ≤ lo_in → C;  π ≥ hi_in → E
   C: π ≥ hi_in → E;  π > lo_out → N
   E: π ≤ lo_in → C;  π < hi_out → N
   on a change: dw = 0, else dw += 1
```

  The minimum completed run is 11 bars (E14 P4: E4's counter allows a switch one bar after reaching D).
- **Outputs:** the state; the regime-change event; Q_reg for FQS (1 if the tercile g has been unchanged for ≥ H/6 bars, else 0.8 [A12 §3.19]).
- **Composite display label:** "Volatility: compressed / normal / expanded · Trend state: … · [abnormal]". "Abnormal" means SHOCK within H/4 bars or a data flag. Every label says "description, not a forecast" [E4 R5: trend/range label persistence equals window mechanics].
- **Uses:**
  - display;
  - ledger stratification;
  - the calibration-audit clause (e) (by tercile);
  - **one permission** (no marker in EXPANDED, G3).

  It switches **no** model logic and adds no breakout or expansion bonus [E4 R3; L100, L103]. Anything quantitative reads the continuous percentile, not the label.

### 6.2 Ranking, Draw Score and ETA (M17)

- **Within-side ranking (K2).** Order the Active candidates on side σ by p^prior descending. lvr and the clock are common to all candidates at a bar, and the curve is monotone on the domain, so this is the distance order: the nearest first [E3 B.6]. Rank 1 is the side's **best target** T_σ.
- **Display stability.** A challenger replaces the incumbent only after leading for 2 confirmed bars, or immediately when the incumbent is consumed [L154; v2 lines 2204-2211, minus the killzone multiplier].
- **Draw Score DS_σ (K2, L4), per side** (deviation D-9 specifies the ledger's "K2 rank"):

```
η*_σ,t = logit p^prior(T_σ) at bar t
𝓡 = ring of η*_{+1,u} and η*_{−1,u} for u ∈ (t − 500, t]   (both sides, best targets only, existing values)
DS_σ = round(100 · #{x ∈ 𝓡 : x ≤ η*_σ,t} / #𝓡)
```

  - It reads "this target is easier to reach (by distance and volatility regime) than DS% of this chart's best targets over the last 500 bars".
  - It is an order statistic, **not** an outcome frequency, so a near target in a quiet regime scores ≈ 95+ while its K3 estimate may be 0.85.
  - It is the only number on the Clean label until K4 ("Draw Score 74").
  - The ring is bounded (P9). The ECDF is computed on the last bar only (O(1,000 log 1,000)).
- **Required internal outputs** [spec §33]: the buy-side ranking and the sell-side ranking (lists of (id, d, p^prior, rank)) live in M17 and are shown in Debug.
- **ETA50** (context only, unconditional; replaces v2's survivor-biased ETA|hit [L157]): ETA50(d) = min{H′ ∈ 𝓗 : p^prior(d, H′) ≥ 0.5}, else "> 120 bars". It is coarse, needs no new state, and is labelled "model, unconditional".

### 6.3 Which side first: the zero-drift race (O2a) (M17 prior, M21 gate)

For the up best target at distance a = d(T↑) and the down best target at distance b = d(T↓):

- **Prior (F3-type, if a VALIDATED race table exists for (𝒞, 𝒢, H))** [E17 T3 F3: calibrated in 31/32 family × H cells, P]:
  logit P↑ = φ0 + φ1·logit(b/(a + b)) + φ2·ln((a + b)/√H) + φ3·lvr.
- **Otherwise, the analytic zero-drift two-barrier race** (v2 `f_raceH` with μ = 0) [E17 T3 F2; A12 §3.15]. With per-bar sd σ1 in ATR units (σ1 = 0.625, or the chart's rolling sd of (C_{u+1} − C_u)/A_u over 500 bars), L = a + b:

```
Π(a, b) = b/L − Σ_{n≥1} [2(−1)^{n+1}/(nπ)] · sin(nπb/L) · exp(−n²π²σ1²H/(2L²))     (hit +a before −b, by H)
P↑ = Π(a, b) / (Π(a, b) + Π(b, a));     N = 1 − Π(a, b) − Π(b, a)  ("neither within H")
```

  - Checked here against a Monte Carlo (a = 1, b = 2, H = 20): series 0.659 / 0.326 vs MC 0.648 / 0.329 (the gap is discrete monitoring).
  - The limit H → ∞ gives b/(a + b) [E8 P1c: within 2 pp at H = 60].
  - F2 over-predicts P(decided) by 4-6 pp at short H [E17 T3], so N and the unconditional triple are Debug-only (O2b).
- **Typing:** K3 until the O2a gate (§5.5) passes for that H and source. The race has **no on-chart learner** (no tested design exists; open question Q4).

### 6.4 The draw side: what "bias" can honestly mean (M18) [E3 H1; E7 Q6; E9; E16; E1 R10]

The evidence leaves exactly one directional statement with measured, calibratable content: **which liquidity is likely touched first.** The nearer level wins 66-70% of races, within 2 pp of geometry [E8 P1c; E3 H1a]. It does **not** say where price will be after H bars:
- toward-nearest *travel* is 49.4-53.0% [E3 H1b];
- trading toward the nearer liquidity lost −0.086 R per trade after costs [E2 C3, P];
- the structure-state colour pointed the wrong way more often than not on the CME 1h holdout (hit 0.430 vs always-up 0.537) [E1 R.7].

The structure state also misses: its 20-bar hit rate is 2.1-3.7 pp below the drift baseline [E7 Q6]. So:

- **Draw state B_t** ∈ {BUY-SIDE, SELL-SIDE, NEUTRAL}, updated on confirmed bars with hysteresis:
  - enter BUY-SIDE when P↑ ≥ 0.60;
  - enter SELL-SIDE when P↑ ≤ 0.40;
  - leave when P↑ < 0.55 (respectively > 0.45);
  - minimum dwell 3 bars.
  - NEUTRAL when either side has no best target ("one-sided liquidity map"), when dq ≠ OK, or inside the band.
  - The thresholds are **display-stability parameters, not evidence**; Phase 6 measures the flip rate.
  - At long H, P↑ ≥ 0.60 means a ≤ (2/3)·b.
- **Directional score** (required internal output [spec §33]): D_draw = 2·P↑ − 1 ∈ [−1, 1], typed like P↑ (K3/K4). Its name in the UI is "first-touch tilt". Its tooltip: "which side's liquidity is nearer in volatility terms; not a forecast of where price will be after H bars (toward-nearest travel 49-53%, E3)".
- **Structural bias** (required internal output): s_str, context, weight 0, with "structure state, not a forecast".
- **What colours the chart.** The marker and path colours come from the **qualified marker state** (§7.6), not from B_t or s_str. B_t is non-neutral on a large share of bars, and colouring by it would make the chart directional most of the time, against user decision 1 ("NEUTRAL most of the time") and prohibition 16. The Classic table keeps the per-row structure state (user decision 2), labelled "confirmed structure state, not a forecast" (§8.3).

### 6.5 MTF consensus as a permission only (M18) [E11 §9.2, P]

- A_c = s·Σ_k q_k·s_k / Σ_k q_k over the style's HTF rows, computed toward the marker side s with equal weights.
- Display "consensus over about 2 effective timeframes" (n_eff ≈ 2.0-2.1 of 3), never a %.
- λ = 0: A_c enters no score or probability.
- BALANCED abstains when A_c = −1 (every available row opposes), a **declared product choice** that removes 21-22% of chart-signal bars with no accuracy change. A_c is undefined when Σ q_k = 0, and then there is no abstention.

### 6.6 Tradeability (M22): CRR as a permission [E12 C1-C5, VC]

Per side σ, at the confirming bar, with entry proxy C_t, stop I_{−σ} (F12; the stop for a move toward σ lies on the opposite side) and target T_σ:

```
S  = abs(C_t − I),   D = abs(T_σ − C_t),   c from F13 (ticks·mintick, or C·bp/10⁴)
m  = 1.5 if THIN_WINDOW else 1.0              (inside c)
CRR      = c / S                                                     the gate (risk-based sizing)
g_R      = Σ_{breaks in (t, t+H·Δ]} P_thr · E[excess]               break cost in R (E12 C5 defaults)
             daily halt 0.02·1R, weekend 0.15·1.5R = 0.225R, RTH-only overnight 0.33·1R
CRR′     = CRR + g_R                                                 (deviation D-6)
drag_R   = −CRR′/(1 + CRR′)                                          zero-edge expected net R per trade
EM_H     = A_t · M_{H,g}  (median abs(z_H) from the M20 cone ring; deviation D-12)
CMR      = c / EM_H                       context; the gate under "fixed contracts" sizing (E12 R10)
RR_net   = (D − c)/(S + c);   BE_net = (1 + CRR)/(1 + RR)         display only
L_real   = 1R + CRR + Σ P_thr·E[excess]                              worst-case loss readout
```

**State per side, worst reason wins** [E12 C1 + R10 amendment]:
1. INCOMPLETE: no cost model (UNAVAILABLE) → "n/a: enter costs".
2. POOR: a tier-A event window overlaps the decision bar **or the entry bar t + 1**.
3. POOR: CRR′ ≥ 0.10 (CMR ≥ 0.135 under fixed-contract sizing).
4. INCOMPLETE: no structural stop (show CMR).
5. MARGINAL: 0.05 ≤ CRR′ < 0.10, **or** a tier-B window, **or** the rest of a tier-A window, **or** a registered event inside (t, t + H·Δ].
6. OK: CRR′ < 0.05.

**Notes:**
- Presets come from `syminfo.root`, labelled ESTIMATED (BASE RT ticks: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60; crypto 12.5 bp). Any other symbol is INCOMPLETE until the user enters costs.
- **Sizing input** "risk-based (default) | fixed contracts" switches the gate ratio between CRR and CMR [E12 R10].
- Good tradeability never raises any score (P7).
- An empty event list means "event risk unknown": it does not block and is shown in the tooltip, because the system never implies "no event" [E12 C4.6].
- **Horizon usability** [E17 A7 (c); B4]. H is flagged "too short for costs" when CMR_H > 0.10. This computes E17's "round trip / median move ≤ 10%" rule live from the chart's own cone and costs, replacing hard-coded per-style ranges.

---

## Part 7 · The forecast: one path, the U3 cone, the self-check, invalidation, and the qualified marker

### 7.1 Expected Path (the scored forecast) [E1 §11.1; E17 D.4; L189]

- P^E_t(k) = C_t for k = 0..H: zero drift, the cone median ≈ the last close.
- It is the only forecast scored against the random walk. While it equals the random walk, the MAE-ratio row is hidden ("Expected path = random walk") [A12 §3.16].
- The directional tilt π̃ of A12 §3.11 is **excluded in v1** (D-16): 0 of 99 / 160 / 12 directional tests, and its safety test F5 is NOT RUN.

### 7.2 The one drawn path (resolves C-08 on the conservative side; deviation D-11)

| State | Drawn path (one `polyline`, `xloc.bar_index`, anchored at the last confirmed bar, re-anchored every confirmed bar) | Colour | Mandatory label |
|---|---|---|---|
| No ACTIVE qualified marker (most bars) | flat Expected Path P^E_t(k) = C_t | neutral grey | "No directional scenario · drift forecast: none detected (0/99 tests)" |
| ACTIVE marker on side s (§7.6) | **Scenario Path** P^S_t(k) = C_t + s·A_t·M_{H,g_t}·(k/H) | green/red by default; blue/red by setting (user decision 3) | "Scenario if the buy-side draw plays out · not a forecast · R: scenario record n_eff, share [CI] vs drift baseline" |

- **Magnitude:** M_{H,g} = median{abs(z) : z ∈ R_{H,g}} from the k = H cone ring (so no extra state). Typical values at H = 60 are 3.2-3.6 ATR [A12 §3.10].
- **Shape:** linear in k. The conditional mean ratio lies within ±0.02 of k/H [A12 R8-S, descriptive].
- The path is never bent toward the target [E1 f: 2-7% worse]. Where it crosses T, the tooltip says "if the scenario plays out, the target is typically reached near bar k_x = H·a/M".
- The marker gate requires cone n_eff ≥ 25 (§7.6 G3), so the measured M always exists while the Scenario Path is drawn. The placeholder 0.674·√H/κ is never needed.
- **Why the slope appears only with a marker.** A sloped line encodes no measured directional information [E1; E17 T5]. Showing it only while the rare, permission-qualified state is active keeps the default chart NEUTRAL most of the time (user decision 1; prohibition 16). It still meets spec §23.1's green/red path whenever there is a qualified state, and states its record every time it appears. The architect may instead choose "always flat" (E1 §11.2: a flat centre with a coloured cone). The maths is identical; only the presentation differs (Q1).

### 7.3 The U3 uncertainty cone (M20) [E1 §11.4-11.5; A12 §3.12-3.13; E14 P2]

- **Anchors:** K = {1, 3, ⌊H/6⌉, ⌊H/3⌉, ⌊H/2⌉, ⌊2H/3⌉, ⌊5H/6⌉, H}, de-duplicated.
- **Residual rings:** R_{k,g} for k ∈ K and g ∈ {0, 1, 2}, each with capacity W_g = 33·H.
  - On each confirmed bar and each k: s = t − k; skip if A_s ≤ 0 or na, if g_s is na, or if a GAP/HOLE lies in (s, t].
  - Otherwise append z = (C_t − C_s)/A_s to R_{k,g_s}, using `close[k]`, `atr[k]` and `g[k]`, which need no queue [E14 P2].
  - Grow with `array.push` up to W_g, then overwrite cyclically (no na pre-fill [A12 R10]).
- **Quantiles:** Q̂_{k,g}(τ) for τ ∈ {0.10, 0.50, 0.90}.
  - For the k = H anchor, a sorted mirror per tercile gives O(1) Hazen quantiles every bar. These feed the self-check, M_{H,g}, EM_H and F̂_H.
  - The other anchors are sorted on the last bar only. This keeps the per-bar cost bounded at H = 120 (24 rings ≤ 3,960 each).
- **Interpolation** between adjacent anchors, linear in √k:
  Q̃_k = Q̂_{k_a} + (Q̂_{k_b} − Q̂_{k_a})·(√k − √k_a)/(√k_b − √k_a).
  This was **NOT RUN in E1**. With 8 anchors the exploratory check was within ≤ 0.6 pp (H = 60) and ≤ 1.0 pp (H = 120) [A12 R8-I]. Phase 6 F1 confirms.
- **Cone:**
  - lower(k) = C_t + A_t·Q̃_{k,g_t}(0.10);
  - upper(k) = C_t + A_t·Q̃_{k,g_t}(0.90);
  - drawn as one closed polyline;
  - re-anchored every confirmed bar, never a frozen fan [E17 B3: −10 to −25 pp coverage if frozen].
- **Display rule** (n_eff = count(R_{H,g_t})/H):
  - n_eff ≥ 25 → NORMAL;
  - 10 ≤ n_eff < 25 → PROVISIONAL, dashed (expected coverage 0.74-0.80);
  - n_eff < 10 → no band, "not enough history for a range";
  - U0 fallback (pooled over terciles) labelled "not regime-adjusted", with the same thresholds on the pooled count [E1 §11.5].
  - On G15 with H > 20 the band is always PROVISIONAL [E17 B4 TEST tercile miscoverage; P].
- **History needed:** H = 60 needs about 5,100 bars for NORMAL in a tercile; H = 120 needs about 9,600 [A12 §3.12].
- **Wording:** "80% of closes at H bars fell inside this range". Never "the path stays inside": only 17-59% of paths stay inside throughout [E17 B1 T5].
- **Optional (OFF):** widening for ⌈H/4⌉ bars after SHOCK (descriptive only [E17 B3]); 5/95% "outside expected range" flag (untested [A12 §3.14]).

### 7.4 Live coverage self-check and Forecast Quality Score (M20) [E1 §11.7; A12 §3.18-3.19]

- **Origins:** every S = max(1, ⌊H/12⌉) bars, freeze (q10, q90) at k = H and g_t. At t + H, score cover = 1{q10 ≤ z ≤ q90}, below and above.
- **Ring:** the last 25·H/S scored origins (about 25 independent horizons). ĉ is shown overall and per tercile, with a Wilson interval on n_eff = count·S/H.
- **Display** (Detailed): "range check: 77% inside the 80% band (last 25 horizons)" when n_eff ≥ 25, else "range check: calibrating". Typed R, L2.
- **FQS (K1, Debug and tooltip):** FQS = 100·Q_n·Q_cov·Q_data·Q_reg, where:
  - Q_n = min(1, n_eff/25);
  - ĉ_s = (n_eff·ĉ + 25·0.80)/(n_eff + 25), the A12 R10 shrinkage, because Q_cov is mostly noise at small n_eff;
  - Q_cov = max(0, 1 − abs(ĉ_s − 0.80)/0.10);
  - Q_data = 1 − (the share of the last H bars with an integrity flag);
  - Q_reg as in §6.1.

  It never uses directional agreement [C-29]. The spec's "Forecast score" output is this FQS.

### 7.5 Scenario lifecycle and invalidation [E17 B3-B4, D.7 (P); C-09]

- The scenario exists only while a marker record is ACTIVE.
- **Its defining condition is its boundary I.** It resolves on confirmed bars, under the O7 rules:
  - TARGET: hi ≥ T + 1 tick first;
  - **INVALIDATED:** lo ≤ I first, or a gap through I, or both on the same bar;
  - EXPIRED: t0 + H;
  - REPLACED: an opposite marker is emitted.
- **On INVALIDATED**, the Scenario Path is deleted and not recreated (its signature carries the flag [E14 F.1]). An "✕ scenario invalidated" label stays 10 bars, and the path returns to the flat grey Expected Path. The alert "Forecast invalidated" fires once.
- **I1-I4** (structure break, opposing sweep with displacement, shock, regime change) **do not withdraw** the scenario. On TEST none carries information beyond current geometry: O1 0/16 at H = 60; O2 0/48 [E17 B3].
  - They appear as reason codes.
  - The cone is re-anchored anyway (every bar).
  - SHOCK closes the marker gate for ⌈H/4⌉ bars (G3).
  - Reach and race are recomputed every bar from current geometry, which already absorbs the lower reach.

### 7.6 The rare + qualified BUY/SELL gate (M23), exact conditions (user decision 1; L Part 3.12; C-10)

At a confirmed bar t, for side s (BUY = +1 shown; SELL mirrors). The qualified state Q_s,t = G0 ∧ G1 ∧ G2 ∧ G3 ∧ G4:

| Gate | Condition (all must hold) | Why it exists (not an edge claim) |
|---|---|---|
| **G0 Data** | dq_t = OK; `chart.is_standard`; not DELAYED; bar ≥ 513 with Ā valid; INTEGRITY_IN_H = false; the active θ/p₀ source is not in fallback because of a missing input | every displayed number must be computable honestly (spec §22.3) |
| **G1 Map** | T = T_s (best target on side s) is Active, with a = d(T) ∈ [0.25, 6]; the stop I = I_{−s} exists with b = d(I) ∈ [0.5, 8]; T is not inside the origin lockout | E3 candidate band; A12 §3.14's 0.5 ATR floor keeps the stop out of noise (a 1-ATR touch within 60 bars has p ≈ 0.84) |
| **G2 Draw** | B_t = BUY-SIDE (§6.4); the marker race P_s = race(a, b, H) ≥ 0.60 (§6.3); the reach prior p^prior(T, H) ≥ 0.50 | the liquidity-draw check: the target is the nearer barrier and is reachable within the horizon by the reach model; geometry only |
| **G3 Volatility** | Hys-B ≠ EXPANDED and ≠ WARMUP; no SHOCK in (t − ⌈H/4⌉, t]; cone status NORMAL (n_eff ≥ 25, not provisional) | the reach level is worst-calibrated in expansion (CITL −2 to −3.5 pp even with the blended unit [E4 §6.2]); cones under-cover after shocks [E17 B3]; the range must be honestly showable |
| **G4 Cost** | tradeability(s) = OK (§6.6: CRR′ < 0.05, no tier-A window on the decision or entry bar, no registered event inside the horizon); cost model not INCOMPLETE | the cost check; user decision 1 makes it binding in **both** modes (deviation D-7) |

**Emission** (persistence; spec §19.2; E16 B.8):
- **FAST:** emit BUY at t when Q_s,t ∧ ¬Q_s,t−1 (a transition), with:
  - (i) no ACTIVE marker record on side s;
  - (ii) no earlier marker on side s for this target level id (**one marker per (side, level)**);
  - (iii) at least C_cool = max(6, ⌈H/4⌉) bars since the last marker on side s.
- **BALANCED (default):** the same transition at t, then **confirmation** at t + 1. Emit at t + 1 if:
  - C_{t+1} > C_t, lo_{t+1} > I and hi_{t+1} ≤ T (not touched) [E16 A.6];
  - Q_s,t+1 still holds;
  - A_c ≠ −1 (§6.5);
  - C_cool doubled.
- Emission, records, alerts and drawings happen only on confirmed bars. A provisional (intrabar) marker is OPTIONAL-OFF and never alerts [L187].

**NEUTRAL** is the output on every other bar. Its reason code names the first failing gate, e.g.:
- "N-G4: cost/risk MARGINAL (CRR′ 0.07)";
- "N-G2: draw balanced (first-touch 0.54)";
- "N-G3: range not yet reliable (n_eff 14)".

The spec's "Setup score" output is the categorical K1 "gates passed a/5" (Debug only), never a 0-100 score.

**What every marker states** (tooltip and alert text; typed):
1. side, target (type as a reason code, price, a in ATR), stop I (b in ATR), RR_net, CRR′ and the tradeability state;
2. the race P_s typed K3 ("model est. ≈0.64") or K4 ("64% ±5, calibrated here");
3. **zero-edge cost drag** drag_R = −CRR′/(1 + CRR′) ("if there is no edge, costs alone cost about 0.03 R per marker"), L2 arithmetic [E12 C1];
4. **tested record (static, provisional until E2's R10 verdict):** "Rules of this kind showed no edge after costs: trading toward the nearer liquidity −0.086 R per trade (FAST, n 9,932, CI −0.146 … −0.029) [E2 C3]; the same target/stop geometry −0.005 to −0.135 R in all 32 horizon cells [E17 T6]; 0 of 59 setups qualified [E16]. No edge is claimed.";
5. **live record (R):** this chart's markers (n, share target-before-stop with Wilson on n_eff, mean net R with a block CI) and the **placebo ledger** beside it (§7.7). The record carries no verdict words until n_eff ≥ 30 and G ≥ 20, and only via the three-way verdict of A13 §3.17 (BEATS / WORSE / NO MATERIAL EDGE (< 2 pp) / INCONCLUSIVE with MDE). It never says "NO EDGE" or "EDGE".

**Rarity.** It is not guaranteed by evidence; it comes from the conjunction of gates and from one marker per (side, level).
- On 1m-5m charts the cost gate dominates: at the stop itself, CRR is POOR on 51-80% of 1m and 22-49% of 5m E-mini bars [E12 C2].
- On 1h charts cost rarely binds (POOR on 2-14% of bars). There rarity comes from G2 (a ≤ 2/3·b and p^prior ≥ 0.5), G3 and the per-level rule.
- The marker rate per 1,000 bars by TF is a Phase 6 measurement (Q2).

### 7.7 Marker ledger and causal placebo ledger (M23) [A13 §3.5; E16 D.2 R10 feasibility note]

- **Marker ledger (O7, R).** Each marker opens a record frozen at emission: (s, T, I, a, b, CRR′, P_s with its type, g, entry bar). It resolves by the O7 rules and records net R and the O4 direction-at-H outcome. Ring of 300 per side.
- **Placebo ledger (R).** Every H bars a placebo record opens in a deterministic pseudo-random direction (hash of bar_index). Its geometry copies the median a/A and b/A of this chart's last 30 markers (until 30 exist, the E12 medians: S ≈ 1.9 A, D ≈ 2.0 A). It is resolved by the same engine with the same costs.
  - This is what makes "not better than random entries" sayable at all [E16 R10].
  - Cost: one record per H bars, ring of 300.
- **Verdict on the marker record:** mirror-controlled anytime confidence sequence on the paired difference (marker net R − placebo net R), materiality 0.02 R in the verdict text, with the MDE printed [A13 §3.17]. Debug and tooltip only.

### 7.8 Alerts (M24) [L213-214; E14 P5]

The alerts are:
- qualified BUY;
- qualified SELL;
- NEUTRAL transition (OFF by default);
- new best target;
- target reached;
- confirmed sweep (OFF);
- reclaim (OFF);
- scenario started;
- scenario invalidated;
- scenario expired.

Rules:
- All are emitted inside `barstate.isconfirmed`, with `alert.freq_once_per_bar_close`.
- `alertcondition` booleans are computed only from confirmed state.
- Duplicates are suppressed by key (class, side, level id, bar).
- Every marker alert carries items 1-5 of §7.6 in short form.
- The draw-flip and STRONG alerts of v2 are removed [L152, L181].

---

## Part 8 · Modes, styles, presets and what the chart shows

### 8.1 FAST vs BALANCED (spec §33; C-21)

| | FAST | BALANCED (default) |
|---|---|---|
| Confirmation | none (emit at t) | 1 bar (§7.6) |
| HTF full opposition | ignored | NEUTRAL when A_c = −1 (product choice; E11, P) |
| Cooldown | max(6, ⌈H/4⌉) | 2 × that |
| Cost gate | OK required (user decision 1) | OK required |
| Data safeguards | identical | identical |
| Honest description | "earlier markers" | "fewer, later markers with the same expectancy per trade; waiting costs ≈ 0.4 R per confirmed trade mechanically" [E16 B.7] |

Neither mode changes a probability. Neither is described as "more accurate".

### 8.2 Styles (spec §33: not cosmetic)

| Style | Typical chart | HTF rows (v2 templates, auto-fit) | H default / allowed | Horizon usability | Notes |
|---|---|---|---|---|---|
| Scalping | 1m-3m | 1H / 15m / 5m | 60 / 60-120 | CMR_H ≤ 0.10 (E17: H ≤ 40 fails on 1m) | thin-window cost m = 1.5 |
| Day Trading | 5m-30m | D / 4H / 1H | 60 / 10-120 (G15: H ≤ 20 for markers) | CMR_H ≤ 0.10 | E17's 5m default of 10 is a convention; 60 is used for spec compliance |
| Swing | 1h-4h | W / D / 4H | 60 / 10-120 | CMR_H ≤ 0.10 | weekend break cost 0.225 R → a hold over a weekend is rarely OK |
| Custom | any | user | user, from 𝓗 | same rule | GHTF uses p₀ only |

The cone, the θ table, the gate and the records are all keyed by the chosen H. Changing H switches to that H's tables and buffers. Pine recomputes from history on input change, so no stale state is carried over.

### 8.3 Display modes and the Classic preset (user decision 2)

- **Clean (default):**
  - one marker type (BUY/SELL, green/red or blue/red), rare;
  - one path (§7.2);
  - the cone (light fill, ON as the minimal uncertainty cue [C-08]);
  - one minimal DOL label at the best target of the marker side, or of the draw side when there is no marker: "Target: <type> · Draw Score n", becoming "PoT(H): xx% ±yy" only at K4;
  - bias table OFF.
- **Detailed:** adds both best targets with DS, K3 estimates (decimals), range check (R), regime label, tradeability, event state and reason codes.
- **Debug:** the dashboard of gate clauses, scorecards, the drift audit, the OE50 shifts, the rankings and the placebo comparison.
- **"Classic DOL look" (one click):**
  - the "Timeframe | Bias" table for D/4H/1H showing the per-row **structure state**, which may read NEUTRAL, with the tooltip "confirmed structure state, not a forecast";
  - ONE dashed neon target zone with a glow core (v2 lines 2420-2474);
  - a dashed tether to the label "Target: <type> / Draw Score: n", or "PoT(H): xx% ±yy" after K4 [C-26];
  - dark-green iFVG boxes (iFVG ON in this preset only).
  - If the table and a marker disagree, the tooltip explains that the table describes structure while the marker describes a qualified liquidity draw (C-30 C6).

### 8.4 Spec §33 required outputs: where each one lives and what it honestly is

| Spec output | Module | Definition here | Type / level |
|---|---|---|---|
| BUY / SELL | M23 | qualified draw state (§7.6), rare | categorical, L4, with R record |
| One forward projection (configurable H) | M20 / M25 | flat Expected Path, or the Scenario Path while a marker is ACTIVE (§7.2) | L4 scenario, labelled |
| Optional target visualisation | M25 | best target of the marker side (else the draw side), DS or K4 | K2 / K4, L4 |
| Market regime | M16 | Hys-B volatility state + trend state + abnormal flag | categorical, L4 |
| Structural bias | M18 (from M03) | s_str, "structure state, not a forecast", weight 0 | categorical, L4 |
| Directional score | M18 | D_draw = 2·P↑ − 1, the first-touch tilt (§6.4) | K3 / K4, L4 |
| Buy-side / sell-side target ranking | M17 | ranked lists by p^prior; DS± | K2, L4 |
| Setup score | M23 | gates passed a/5 (Debug) | K1 categorical |
| Forecast score | M20 | FQS (§7.4) | K1, L4 |
| Data-quality status | M01 / M15 | dq enum (§3.1) | L1/L2 |
| Model uncertainty | M20 / M21 | U3 cone with its status; K4 interval; gate clause state; n with every learned number | R / K-typed |
| Invalidation conditions | M22 / M23 | stop I (b in ATR), the scenario lifecycle rules (§7.5) | L3 |

---

## Part 9 · Deviations from the evidence ledger (each with its justification)

| # | Ledger says | This draft | Evidence / reason |
|---|---|---|---|
| D-1 | C-27 "≤ 5 unique requests"; "v2 already uses 5" | the platform limit is 40 (64 Ultimate) unique calls and 127 tuple elements; budget ≤ 8; v2 makes 7 + 1 | docs `limitations.md` §request calls; `indicators/dol_engine.pine` lines 975-977, 1004, 1019-1020, 1066-1067 |
| D-2 | C-04 veto "ECE ≤ 6 pp over ≥ 1,000 resolved" | veto when ECE − ECE_floor > 3 pp (noise-floor adjusted) | E4 R10: a perfect forecast under grid probing shows a median ECE of 5.5-8.7 pp at 1,000 outcomes; computed floor 7.6 pp at deff 5. A fixed 6 pp veto would block calibrated displays about half the time |
| D-3 | gate on cumulative sums | gate and OE50 over a bounded window W_cal; the CS evaluated inside the window | E14 E.3 (learned state never converges across start points: P3 0% agreement). The cost is that the anytime guarantee becomes approximate (open question Q3) |
| D-4 | L162: per-chart survival surface = CORE K3 backbone | prior hierarchy θ → p₀ (+ OE50); survival surface OPTIONAL-OFF (Debug cross-check) | E4 §6.3 (VC) specifies exactly this hierarchy; one K3 producer per outcome (spec §21); the surface's evidence is study-level (A) and adds start-dependent state |
| D-5 | L125 / C-02: clock factor CORE-provisional in the level | clock term OFF (no frozen coefficient); replaced by gate clause (e′), "no proven session bias" | E15 D3.3 "not deployable on this evidence"; no exported κ exists; E3/E8 show the effect is real, so the gate guards the label instead of the model absorbing it |
| D-6 | E12: "scheduled break inside the horizon → MARGINAL" | break cost folded into CRR′ = CRR + Σ P_thr·E[excess] | E12 C5's own numbers: a daily halt adds 0.02 R (< 0.05), a weekend 0.225 R (POOR). A blanket MARGINAL would block every 1h chart at H = 60 (every horizon crosses a halt). Untested; Phase 6 |
| D-7 | E12: FAST keeps POOR markers with a warning | the cost gate (OK) is binding in both modes | user decision 1 ("markers appear only when … cost checks all line up") overrides |
| D-8 | L Part 3.12: invalidated when the stop is "traded through" | the marker's stop by **touch** (lo ≤ I), its target by a 1-tick trade-through; the probability race O2a stays symmetric (strict trade-through on both sides) | E17 T6 trade convention (conservative fills); keeps O7 and the scenario lifecycle on one rule, while the draw-state race is not biased toward either side |
| D-9 | Draw Score = "K2 rank" (unspecified) | DS = percentile of the best target's reach logit among this chart's best targets over the last 500 bars | a K2 order statistic comparable across sides and time; it cannot be misread as a hit frequency the way 100·p would be |
| D-10 | C-08: colour by "marker/bias state" | colour only by the qualified marker state; B_t = first-touch side (not structure) | E1 R.7 (structure colour wrong-way on CME 1h); E7 Q6; user decision 1 (NEUTRAL most of the time) |
| D-11 | C-08: architect decision required | sloped Scenario Path only while a marker is ACTIVE; otherwise the flat grey Expected Path; cone always (NORMAL/PROVISIONAL rules) | §7.2; the alternative "always flat" is listed as Q1 |
| D-12 | E12 EM_H = A·m_h (per-hour median) | EM_H = A·M_{H,g} from the cone ring | one distribution, no duplicate state (spec §21); CMR is CONTEXT-ONLY, so the risk is low |
| D-13 | L192: cone CORE everywhere | G15 with H > 20 → PROVISIONAL → no markers | E17 B4 (TEST tercile miscoverage; single dataset; P) |
| D-14 | E8 status P | E8 VC | E8 R10.6 landed |
| D-15 | E4 OE50 per bucket | plus a 7-point monotone projection of the shifts | structural constraint for display consistency; untested; cheap and deterministic |
| D-16 | A12 §3.11 Expected-Path tilt π̃ INCLUDE-CORE | excluded in v1 (π̃ ≡ 0.5) | no directional skill anywhere; F5 NOT RUN; identical output while π̃ = 0.5 |
| D-17 | E4 bucket edges start at 0.30 | first edge 0.25 | covers the E3 candidate domain; negligible |

---

## Part 10 · Risks

| # | Risk | Consequence | Mitigation in this design | Residual |
|---|---|---|---|---|
| R-1 | **Over-gating.** Markers almost never appear: G3 needs about 5,100 bars at H = 60; costs block 1m-5m; per-level de-duplication. | The user sees an indicator that "does nothing". | Reason codes in Clean on hover ("why NEUTRAL"); FAST mode; H choice; a notice "markers need ≥ N bars for an honest range". | product risk; Q2 |
| R-2 | **Under-gating on 1h.** Cost rarely binds, so markers may be frequent. | Not "rare". | per-(side, level) rule; C_cool; draw hysteresis. | measure in Phase 6 (Q2) |
| R-3 | **Nearest-pool geometry may be worse than random.** E17 T6 1h: scenario trades were worse than geometry-matched random entries at several H; E16 R10 X3: nearest-pool targets reached less often than random targets at the same distance (BTC). | Marker records come out negative beyond the cost drag. | The placebo ledger shows it on the chart; the static record already says "no edge". | **Design-falsifying if confirmed on CME (Part 12)** |
| R-4 | θ tables do not pass the export acceptance for most classes. | Everything runs on p₀ + OE50 (regime-blind level until learned). | the fallback is the R10-verified E4 design; the K3 tooltip says "regime-blind prior". | lower K3 quality for ~200-600 bars |
| R-5 | Gate too loose or too strict under the bounded window and grid probing. | False K4 labels, or K4 never available. | conservative CS; hysteresis; noise-floor ECE veto; Phase 6 P1. | parameters partly exploratory (A13 R8-G) |
| R-6 | Pending verifications reverse (E17 per-H tables; E11 abstention; E2 record text; E14 Pine mechanics). | Provisional pieces change. | each is marked; Part 0.1. | — |
| R-7 | Roll gaps and interleaved contracts contaminate the cone rings and the OE50 sums. | Mis-sized cones; level bias. | GAP/HOLE skip rule; INTEGRITY_IN_H; ROLL detector OPTIONAL-OFF (misses its specificity bound). | roll jumps below 4 ATR pass undetected |
| R-8 | Pine performance: sorting cone rings, probe bookkeeping, IRLS. | Timeouts on 20k-bar charts. | sorted mirrors only at k = H; other anchors sorted on the last bar; binned IRLS; O(1) probe resolution via `ta.highest`. | needs a TradingView run (NOT RUN offline) |
| R-9 | Compiled-token limit (100,256) with v2 plus the new modules. | Compile failure. | drop v2's dead scoring layer (pillars, D vector, `f_calMult`, live PoT, OB/breaker by default); Phase 5 size check. | unknown until compiled |
| R-10 | Users read "Draw Score 74" as 74%. | Misplaced confidence. | K2 tooltip; no "%" before K4; DS deliberately ≠ 100·p. | UX risk |
| R-11 | The Classic table (structure state) contradicts the marker (draw state). | Confusion. | the tooltip explains (C-30 C6). | UX risk |
| R-12 | Reproducibility below W_cal: users with fewer loaded bars see different K3/K4. | Two users disagree. | n is printed with every learned number; the window is bounded. | inherent to Pine history limits |
| R-13 | Sample-period narrowness: CME 3-13 months, BTC one asset, no FX/equity data. | Universality is unproven. | OTHER asset class always on p₀ + OE50 with "unvalidated market" in K3 tooltips; Part 4.2 #16 of the ledger forbids validity claims. | evidence gap |

---

## Part 11 · Open questions (for the judge panel, the lead architect or the user)

1. **Q1 · Path presentation (C-08).** Should the sloped Scenario Path appear only while a marker is ACTIVE (this draft), or should the path always be flat with a coloured cone (E1 §11.2)? The maths is the same. The choice is about how strongly the chart suggests direction.
2. **Q2 · Marker rate target.** What counts as "rare"? Proposed acceptance: ≤ 10 markers per side per 1,000 bars on every TF, measured in Phase 6 on the data-lab series. If 1h exceeds it, raise C_cool or tighten G2 (a ≤ 0.5·b).
3. **Q3 · Anytime validity inside a sliding window.** The CS guarantee is for a growing sample. Re-evaluating it over a moving window is an approximation. Phase 6 P1 should measure the false-label rate of this exact implementation on null and miscalibrated streams. Pass: ≤ 2% "ever" false-label rate.
4. **Q4 · Race calibration.** O2a has no on-chart learner (none was tested). Is K3 (F2/F3 prior) plus the gate enough, or should an OE-style race shift be pre-registered?
5. **Q5 · W_cal.** 10,000 bars trades availability against reproducibility. Should it be 5,000 (more users reach K4 sooner, but the gate's block clause needs ≥ 4,000 bars at H = 60)?
6. **Q6 · Short histories.** Should FAST allow a PROVISIONAL cone (n_eff 10-25) for markers, labelled, so 5m charts with ~2,000-5,000 bars can show markers at H = 60? This draft says no.
7. **Q7 · Event list empty.** "Event risk unknown" does not block a marker in this draft. Should BALANCED require a non-empty, fresh event list?
8. **Q8 · Clock term.** Pre-register E15 D3.3 (HEUR2 + session, fresh data) before Phase 5 freezes θ. If it passes, add κ·clk to η for intraday cells and drop clause (e′) to a readout.
9. **Q9 · Sister-swept term.** It stays OFF until E11's R10 verdict.
10. **Q10 · θ export.** Which (𝒞, 𝒢, H) cells will pass §5.1? CME EQIDX 5m at H = 60 is the likely first one. CME 1h needs a CME-only fit, not the BTC-dominated pooled curve.
11. **Q11 · Default sizing assumption.** Risk-based (CRR) vs fixed contracts (CMR) as the default [E12 R10].
12. **Q12 · Draw-state hysteresis parameters** (0.60/0.40 enter, 0.55/0.45 exit, dwell 3). Phase 6 should report the flip rate per 1,000 bars and choose by stability only.

---

## Part 12 · What would make this design wrong (pre-stated falsifiers)

Each falsifier names a test that could show the design is wrong, and the design change it would force.

| # | If Phase 6 / fresh data shows … | then … |
|---|---|---|
| W1 | the exported θ fails leave-one-instrument-out or fresh-period calibration in most classes (abs(CITL) > 5 pp) | "ranking transfers, level does not" holds even more strongly. Ship no θ; use p₀ + OE50 everywhere. The spine survives, but the K3 prior is weak. |
| W2 | E17's R10 finds the per-H touch/first-passage calibration does not reproduce | per-H tables are not trustworthy. Restrict 𝓗 to the horizons that reproduce. |
| W3 | the compound gate false-labels > 2% of checks on miscalibrated streams, or never opens on calibrated 1h streams with ≥ 10,000 bars | the gate parameters are wrong; re-tune them in a pre-registered P1, not by eye. |
| W4 | live cone coverage at n_eff ≥ 25 is < 0.74 on fresh data in a pool | the U3 + W ≥ 25·H rule fails there. Label that pool's cones "≈ x% observed", or widen them by a documented factor. |
| W5 | marker records are significantly worse than the placebo ledger beyond the cost drag on CME data (paired CS excludes 0 on the negative side) | the nearest-pool / nearest-swing-stop geometry subtracts value (R-3). The marker definition must change: e.g. a random-distance target set, or no stop-based gate, then re-test. Markers must not ship as defined. |
| W6 | E2's R10 verdict reverses the C3 null (a positive edge after costs) | the static record text is wrong. A positive record must then pass E16's A.10 gate on new data before any wording changes. |
| W7 | the draw state flips more than ~30 times per 1,000 bars, or its first-touch calibration slope on fresh data lies outside [0.8, 1.25] | "bias = first-touch side" is not even a stable description. Fall back to NEUTRAL-only plus the race readout. |
| W8 | the TradingView compile, Bar Replay or realtime alerts show any confirmed marker, probe resolution or gate state changing after the fact | the non-repaint contract fails. Fix it before release; no "no repaint" claim is allowed until then (ledger Part 4.2 #17). |
| W9 | two users with ≥ W_cal + H + 513 bars see different p^cal or K4 states on the same symbol and TF | the bounded-window implementation is wrong (P9). |
| W10 | the intraday session-CITL clause (e′) is almost always the failing clause | the time-of-day level effect is too large to leave out of the model. Promote the clock term (Q8) through a pre-registered test. |

---

## Part 13 · DOL v2 code: what the spine preserves, reworks and drops (summary; full list in `DOL_V2_MIGRATION.md`)

| v2 element (lines in `indicators/dol_engine.pine`) | Spine decision |
|---|---|
| `f_erfc`, `f_phi`, `f_expPhi`, `f_pot` (425-463) | **Preserve** as the p₀ implementation with μ = 0. The σ50 input is replaced by A/1.6. |
| `f_race`, `f_raceH` (464-500) | **Preserve** with μ = 0 as the F2 race prior (§6.3). |
| `f_wilson` (509-521) | **Preserve**, called with (k/deff, n/deff) only. |
| `type Level`, `f_newLevel`, `f_findLiq/f_mergeAt/f_mergeLiq`, `f_anchorScan`, `f_pushExt`, `touched()` (334-367, 653-655, 1177-1336) | **Preserve** (registry, merge, anchoring, strict trade-through); add `confirmBar` and `dTicks`. |
| `type Trial`, `f_openTrial/f_step/f_book` (392-416, 1548-1623) | **Rework** into the O7 marker ledger and the placebo ledger, with the stop-by-touch / target-by-tick conventions and the candle-colour intrabar order kept. |
| `f_structure` (750-835), `f_htfFvg` (837-849) | **Preserve** inside the `[1]` + `lookahead_on` requests; add new-period detection from `time[1]`. |
| `evaluate()` pillars, `wProx/wFresh/wConf/wDens/wDraw`, `minScore`, `f_tierW`, `f_kzAff`, `f_pathVol`, `f_calMult`, `f_raceAdj`, D vector, `liqEvt`, `potMu`, `potSig`, live PoT (696-738, 150-176, 523-534, 627-633, 1489-1505, 1539-1547, 2085-2093, 2273-2281) | **Drop** from scoring. Raw values survive only as reason codes where listed. |
| `f_empPoT`, `f_surv`, `f_bump`, `f_reachD` (1387-1459) | **OPTIONAL-OFF** (Debug cross-check; D-4). |
| `f_invalidation` (1465-1488) | **Rework** into F12 (nearest opposing swing pool with b ∈ [0.5, 8]). |
| Classic look: zone, glow, tether, label, table, theme (2420-2474, 2519-2540, 243-299) | **Preserve** as the one-click preset. Label line 2 is typed (C-26). |
| "✓ EDGE / ✕ NO EDGE" panel verdict | **Drop**. Replaced by the three-way anytime verdict (A13 §3.17) in Debug. |

---

*End of D2_quant. Every number above is quoted from the cited report sections or recomputed from published coefficients (marked "computed here"). No new experimental result is claimed.*
